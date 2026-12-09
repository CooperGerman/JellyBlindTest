import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_release.py"
SPEC = importlib.util.spec_from_file_location("prepare_release", SCRIPT)
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


class PrepareReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "plugin/source").mkdir(parents=True)
        self.metadata = {"guid": "test-guid", "version": "0.1.45.0", "targetAbi": "12.1.0.0"}
        metadata = json.dumps(self.metadata, indent=2) + "\n"
        (self.root / "plugin/meta.json").write_text(metadata, encoding="utf-8")
        (self.root / "plugin/source/meta.json").write_text(metadata, encoding="utf-8")
        (self.root / "plugin/source/JellyBlindTest.csproj").write_text(
            "<Version>0.1.45.0</Version>\n"
            "<AssemblyVersion>0.1.45.0</AssemblyVersion>\n"
            "<FileVersion>0.1.45.0</FileVersion>\n",
            encoding="utf-8",
        )
        (self.root / "plugin/source/build.yaml").write_text('version: "0.1.45.0"\n', encoding="utf-8")
        self.old_zip = b"previous catalog package"
        (self.root / "plugin/JellyBlindTest.zip").write_bytes(self.old_zip)
        manifest = [{
            "guid": "test-guid",
            "versions": [{
                "version": "0.1.45.0",
                "targetAbi": "12.1.0.0",
                "sourceUrl": release.DOWNLOAD_BASE + "JellyBlindTest.zip",
                "checksum": hashlib.md5(self.old_zip).hexdigest(),
            }],
        }]
        (self.root / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_bumps_version_and_preserves_previous_download(self):
        self.assertEqual(release.prepare_release(self.root, "Improve the game"), "0.1.46.0")
        for path in ("plugin/meta.json", "plugin/source/meta.json"):
            self.assertEqual(json.loads((self.root / path).read_text())["version"], "0.1.46.0")
        self.assertIn("<AssemblyVersion>0.1.46.0</AssemblyVersion>",
                      (self.root / "plugin/source/JellyBlindTest.csproj").read_text())
        versions = json.loads((self.root / "manifest.json").read_text())[0]["versions"]
        self.assertEqual(versions[0]["changelog"], "- Improve the game")
        self.assertTrue(versions[0]["sourceUrl"].endswith("/JellyBlindTest-0.1.46.0.zip"))
        self.assertTrue(versions[1]["sourceUrl"].endswith("/JellyBlindTest-0.1.45.0.zip"))
        self.assertEqual((self.root / "plugin/releases/JellyBlindTest-0.1.45.0.zip").read_bytes(),
                         self.old_zip)

    def test_refuses_inconsistent_versions_before_writing(self):
        path = self.root / "plugin/source/build.yaml"
        path.write_text('version: "0.1.44.0"\n', encoding="utf-8")
        before = (self.root / "plugin/meta.json").read_text()
        with self.assertRaises(ValueError):
            release.prepare_release(self.root, "Improve the game")
        self.assertEqual((self.root / "plugin/meta.json").read_text(), before)
        self.assertFalse((self.root / "plugin/releases").exists())

    def test_refuses_to_archive_a_mismatched_download(self):
        (self.root / "plugin/JellyBlindTest.zip").write_bytes(b"wrong package")
        with self.assertRaisesRegex(ValueError, "checksum"):
            release.prepare_release(self.root, "Improve the game")
        self.assertEqual(json.loads((self.root / "plugin/meta.json").read_text())["version"], "0.1.45.0")

    def test_subsequent_release_requires_previous_versioned_archive(self):
        release.prepare_release(self.root, "First release")
        manifest_path = self.root / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest[0]["versions"][0]["checksum"] = hashlib.md5(b"new package").hexdigest()
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing or does not match"):
            release.prepare_release(self.root, "Second release")
        (self.root / "plugin/releases/JellyBlindTest-0.1.46.0.zip").write_bytes(b"new package")
        self.assertEqual(release.prepare_release(self.root, "Second release"), "0.1.47.0")


if __name__ == "__main__":
    unittest.main()
