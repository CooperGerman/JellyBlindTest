# Installation

## Requirements

- Jellyfin 12.1.x on .NET 10.
- File Transformation and Jellyfin Enhanced, as described in the README.

## Install from the Jellyfin catalog

1. In Jellyfin, open **Dashboard → Plugins → Repositories** (or **Manage
   repositories**) and add:

   `https://raw.githubusercontent.com/CooperGerman/JellyBlindTest/main/manifest.json`

2. Save the repository, open **Catalog**, and install **JellyBlindTest**.
3. Restart Jellyfin, then refresh the web app and open **Blind Test**.

## Manual installation

1. Build with `make package`, or download `JellyBlindTest.zip` from a plugin
   catalog.
2. Extract the ZIP into a folder named `JellyBlindTest_<version>` in Jellyfin's
   plugins directory, using the version in the ZIP's `meta.json`.
3. Restart Jellyfin and open **Blind Test** from the main menu.

The folder name must match the version in `meta.json`. The game only selects
tracks visible to the current Jellyfin user.