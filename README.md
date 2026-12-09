# JellyBlindTest

A Jellyfin plugin that adds a **Blind Test** native Home tab and a separate
Dashboard settings page. It chooses local library tracks, plays a short preview,
and asks the player to type the song title.

## Install

1. In Jellyfin, open **Dashboard → Plugins → Repositories** (or **Manage
   repositories**) and add:

   `https://raw.githubusercontent.com/CooperGerman/JellyBlindTest/main/manifest.json`

2. Save, open **Catalog**, and install **JellyBlindTest**.
3. Restart Jellyfin and refresh the web app.

Install the required dependencies below as well.

## Dependencies

- **File Transformation** is required to inject the Home-tab registration script
  without modifying Jellyfin Web files. Install it from the [File Transformation
  repository](https://github.com/IAmParadox27/jellyfin-plugin-file-transformation).
- **Jellyfin Enhanced** is required for its Jellyfin 12 native Home-tab registry.
  Install it from the [Jellyfin Enhanced repository](https://github.com/n00bcodr/Jellyfin-Enhanced).
- **Music Discovery** is optional. Install the [CooperGerman fork](https://github.com/CooperGerman/JellyMusicDiscovery)
  at a version newer than `0.1.15.0` to enable ranked-song modes. Those modes use
  the cached Deezer popularity index; library and playlist modes work without it.

## First version

- Administrators can open **Settings** from the game page to configure rounds,
  preview duration, answer time, and the post-answer playback interval.
- Random tracks are selected from the signed-in user's accessible Jellyfin
  Audio library.
- Tracks do not repeat within a game when enough tracks are available.
- Starting a round immediately plays a preview for the configured duration.
- An answer countdown opens after the preview; unanswered rounds are revealed
  automatically when time expires.
- After reveal, playback continues for the configured interval before the next
  round starts automatically.
- The answer is checked without case, accent, or punctuation differences.
- The song, artist, and album artwork are revealed after each answer when
  artwork is available.

## Games and challenges

The game remembers selected songs separately for each Jellyfin user in the
current browser tab, including across page reloads. It prefers songs not yet
selected in that tab and warns when there are too few; if necessary, songs can
repeat. Closing the tab clears this history.

Completed games are saved on the server and appear in the leaderboard, ranked
by games played. After a game, **Challenge your friends** publishes its songs,
order, timing, and scoring mode for other Jellyfin users. A player must have
access to every song to play a challenge. The challenge list shows each player's
best score. Only games completed after this feature is installed are counted.
Scores are reported by the game client and are not protected against cheating.

The menu icon's editable SVG source is in `plugin/source/Web/blindtest-icon.svg`.

## Build

Requires the .NET 10 SDK.

```bash
make package
```

The installable ZIP is written to `plugin/JellyBlindTest.zip`. The packaging
target also updates the checksum and timestamp in `manifest.json`.

## Manual installation

Extract `plugin/JellyBlindTest.zip` into a folder named
`JellyBlindTest_<version>` in Jellyfin's plugins directory, using the version in
`meta.json`, then restart Jellyfin.

## Releases

Pushes to `main` automatically create the next patch version, build the plugin,
and commit the ZIP and updated manifest. Each new version has its own catalog
ZIP. The workflow can also be run manually from GitHub Actions to retry a
failed release; a successful manual run publishes a new version.