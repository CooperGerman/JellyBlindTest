from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOWNLOAD_BASE = "https://raw.githubusercontent.com/CooperGerman/JellyBlindTest/main/plugin/"


def replace_once(text: str, old: str, new: str, path: Path) -> str:
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one {old!r} in {path}")
    return text.replace(old, new, 1)


def prepare_release(root: Path, changelog: str) -> str:
    source_metadata = root / "plugin/source/meta.json"
    root_metadata = root / "plugin/meta.json"
    project = root / "plugin/source/JellyBlindTest.csproj"
    build = root / "plugin/source/build.yaml"
    manifest_path = root / "manifest.json"

    metadata = json.loads(source_metadata.read_text(encoding="utf-8"))
    other_metadata = json.loads(root_metadata.read_text(encoding="utf-8"))
    version = metadata["version"]
    if any(other_metadata[key] != metadata[key] for key in ("version", "guid", "targetAbi")):
        raise ValueError("Plugin metadata files do not match")
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)\.0", version)
    if not match or int(match[3]) >= 65534:
        raise ValueError(f"Unsupported plugin version: {version}")
    next_version = f"{match[1]}.{match[2]}.{int(match[3]) + 1}.0"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    plugin = next((entry for entry in manifest if entry["guid"] == metadata["guid"]), None)
    if plugin is None or not plugin["versions"] or plugin["versions"][0]["version"] != version:
        raise ValueError("The latest manifest version does not match the plugin metadata")
    if plugin["versions"][0]["targetAbi"] != metadata["targetAbi"]:
        raise ValueError("The manifest target ABI does not match the plugin metadata")
    if any(entry["version"] == next_version for entry in plugin["versions"]):
        raise ValueError(f"Version {next_version} already exists in the manifest")
    if not changelog.strip():
        raise ValueError("A release changelog is required")

    changes: dict[Path, str] = {}
    for path in (source_metadata, root_metadata):
        changes[path] = replace_once(
            path.read_text(encoding="utf-8"),
            f'"version": "{version}"',
            f'"version": "{next_version}"',
            path,
        )

    project_text = project.read_text(encoding="utf-8")
    for element in ("Version", "AssemblyVersion", "FileVersion"):
        project_text = replace_once(
            project_text,
            f"<{element}>{version}</{element}>",
            f"<{element}>{next_version}</{element}>",
            project,
        )
    changes[project] = project_text
    changes[build] = replace_once(
        build.read_text(encoding="utf-8"),
        f'version: "{version}"',
        f'version: "{next_version}"',
        build,
    )

    latest = plugin["versions"][0]
    archive_path = root / f"plugin/releases/JellyBlindTest-{version}.zip"
    previous_archive = None
    if latest["sourceUrl"] == DOWNLOAD_BASE + "JellyBlindTest.zip":
        previous_archive = (root / "plugin/JellyBlindTest.zip").read_bytes()
        if hashlib.md5(previous_archive).hexdigest() != latest["checksum"]:
            raise ValueError("The current catalog ZIP does not match its manifest checksum")
        if archive_path.exists() and archive_path.read_bytes() != previous_archive:
            raise ValueError(f"The existing archive for {version} does not match")
        latest["sourceUrl"] = DOWNLOAD_BASE + f"releases/JellyBlindTest-{version}.zip"
    elif latest["sourceUrl"] == DOWNLOAD_BASE + f"releases/JellyBlindTest-{version}.zip":
        if not archive_path.is_file() or hashlib.md5(archive_path.read_bytes()).hexdigest() != latest["checksum"]:
            raise ValueError(f"The archive for {version} is missing or does not match its checksum")
    else:
        raise ValueError(f"Unexpected catalog URL for {version}")

    plugin["versions"].insert(0, {
        "version": next_version,
        "changelog": f"- {changelog.strip()}",
        "targetAbi": metadata["targetAbi"],
        "sourceUrl": DOWNLOAD_BASE + f"releases/JellyBlindTest-{next_version}.zip",
        "checksum": "",
        "timestamp": "",
    })
    changes[manifest_path] = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"

    if previous_archive is not None:
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(previous_archive)
    for path, contents in changes.items():
        path.write_text(contents, encoding="utf-8")
    return next_version


def main() -> None:
    changelog = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    print(prepare_release(ROOT, changelog))


if __name__ == "__main__":
    main()
