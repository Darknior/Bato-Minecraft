# Bato Minecraft · Batocera Ports

[CouchcraftOmegaIris](https://github.com/Darknior/CouchcraftOmegaIris) · [Iris](https://github.com/Darknior/Iris) · [Benchmark data](docs/benchmarks/README.md) · [Experimental shadows](https://github.com/Darknior/Bato-Minecraft/tree/codex/terrain-shadows/docs/benchmarks)

**Tested on [Batocera v44 stable](https://github.com/batocera-linux/batocera.linux) · Linux x86-64 · EmulationStation → Ports**

Bato Minecraft starts one native Java installation for one to four local players. Select **Lancer Minecraft** and open a world. Use SELECT to assign player one and START to join. HOTKEY + SELECT cycles F3. HOTKEY + START requests a normal shutdown for player one by default. Batocera controls which additional pads may exit through its per-device evmapy assignments. HOTKEY + SELECT remains available to every player. Independent shadows remain enabled.

![Bato Minecraft home screen with the installed game version and controller and keyboard shortcuts](docs/interface/launcher.png)

![Four local players sharing one Minecraft world with Iris shaders](docs/interface/four-players.png)

*Four views on one display with [CouchcraftOmegaIris](https://github.com/Darknior/CouchcraftOmegaIris), [Iris](https://github.com/Darknior/Iris) and Complementary Unbound.*

## Install from Ports

> [!IMPORTANT]
> **You need a licensed copy of Minecraft Java Edition.** This unofficial launcher uses a local player profile for couch co-op. It does not sign in to Microsoft or support authenticated online play. The game, accounts and worlds are excluded from this repository and its launcher packages. See the [official Minecraft download page](https://www.minecraft.net/en-us/download) and [Minecraft EULA](https://www.minecraft.net/en-us/eula).

> [!NOTE]
> **Use the [current source ZIP](https://github.com/Darknior/Bato-Minecraft/archive/refs/heads/codex/shared-terrain.zip) for first-time setup.** The 0.1.0 and 0.1.1 release ZIPs only update existing installations. The new installer has been tested separately on Linux. A fresh setup through EmulationStation on v44 still needs validation.

1. Extract the source ZIP. Leave out `tools/` so its build scripts stay out of Ports. Copy the remaining folder to `/userdata/roms/ports/Bato Minecraft/` on Batocera. The folder should directly contain `Bato Minecraft.sh` and `menu.py`. Use a writable Linux filesystem with executable files, symbolic links and at least 2 GiB free, plus space for worlds.
2. Make `Bato Minecraft.sh` executable if needed. Refresh the game lists in EmulationStation, open **Ports → Bato Minecraft** and select **Installer Minecraft Java 26.3**. The first run requires Internet access. Select **Reprendre** to retry after an interruption.
3. Wait for **Lancer Minecraft 26.3**, then open a world. At startup the menu checks the selected client, asset index and game libraries before looking for updates. If the client is missing or damaged, choose **Réparer** to fetch the selected version again.

The menu selects **release 26.3** from [Mojang's version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json). It verifies downloads and places the client at `shared/versions/26.3/26.3.jar` alongside its JSON and libraries. It also downloads the matching assets. There is no manual JAR copy. In the official launcher, the equivalent selection is **Java Edition → Installations → New installation → release 26.3**.

### What gets installed

| Component | Source |
| --- | --- |
| Java 25 for Linux x64 | [Eclipse Temurin](https://adoptium.net/temurin/releases/?version=25) |
| Fabric Loader 0.20.1 | [Fabric](https://fabricmc.net/) |
| Fabric API 0.170.0, Sodium 0.9.4 | [Fabric API](https://modrinth.com/mod/fabric-api) and [Sodium](https://modrinth.com/mod/sodium) on Modrinth |
| CouchcraftOmegaIris and Iris | [Couchcraft build](https://github.com/Darknior/CouchcraftOmegaIris/releases/tag/lab-v0.1.0) and [Iris build](https://github.com/Darknior/Iris/releases/tag/lab-v0.1.0) |
| Complementary Unbound r5.10.1 | [Modrinth](https://modrinth.com/shader/complementary-unbound) |

First-time setup uses upstream Sodium. The optional [terrain reuse experiment](tools/sodium/README.md) used for some benchmarks is separate.

## Portable folder

Launcher paths are relative to the directory containing `menu.py`. Move the entire folder while the game is closed and back up your worlds separately. To launch outside Ports on a compatible Linux x86-64 system, run `./Bato Minecraft.sh` from its own directory. The launcher expects Python 3.12+, pygame, packaging, evdev and X11 or XWayland. Theme icons, mouse control and hotkeys integrate with Batocera.

- `runtime/` and `shared/` hold Java, the game files, Fabric and assets.
- `game/` holds local settings, mods and shader packs. On Batocera new installations store worlds in `/userdata/saves/ports/bato-minecraft/` via `game/saves → ../worlds`. Batocera controls the underlying storage, including network mounts. Standalone Linux uses a local `worlds/` folder. Existing world folders stay in place.
- `player.json` contains the local nickname. Close the game before editing it. Keep your profile private.
- `logs/updates.log` records setup failures. `logs/minecraft.log` records game startup.

For a minimal Ports package, run `python3 package_ports.py` from the source directory. Extract the resulting ZIP into Ports, including its hidden `.bato-minecraft` directory. This layout places the single launch script beside the hidden directory. The packager only includes launcher files and documentation.

## Updates

![Update menu showing installed component versions, startup checks and available releases](docs/interface/updates.png)

*In this example, CouchcraftOmegaIris and Iris have published builds. Select either row to browse versions, even when the current build is up to date.*

The startup check only lists available releases. Toggle it under **Mises à jour** or use **Vérifier maintenant**. Select a component and a published version, including older builds, or a previous local copy. The menu checks the selected download before asking for confirmation. Declared Fabric requirements and conflicts are checked against the installed versions. A missing compatibility marker or unverified shader requires **Forcer**. This does not bypass identity, integrity or file checks. Declared compatibility cannot guarantee runtime behavior.

Minecraft updates use the latest stable release from Mojang and offer the tested 26.3 version for rollback. The menu flags declared mod conflicts before installation. **Annuler** is selected by default. **Forcer** can leave the game unable to start. Other components use releases published by Darknior. Source branches and tags alone cannot be installed. Assets require a SHA-256 digest from GitHub. Include the exact internal version in each name.

| Repository | Release asset |
| --- | --- |
| CouchcraftOmegaIris | couchcraft-omega-VERSION.jar |
| Iris | iris-VERSION.jar |
| Bato-Minecraft | sodium-fabric-VERSION.jar or fabric-api-VERSION.jar |
| Bato-Minecraft | ComplementaryUnbound_rVERSION.zip |
| Bato-Minecraft | fabric-loader-VERSION.zip containing loader.json and its libraries/ tree |

Only distribute assets with permission. Minecraft binaries, libraries and assets come from Mojang after checking the selected metadata against its official manifest. Java is checked separately and remains locally managed. Changing Minecraft creates a local world backup. Restoring a game version does not downgrade worlds. Restore an appropriate copy separately before opening a newer save in an older game.

Each successful switch keeps the previous component under backups/updates. The transaction journal recovers interrupted writes on startup. The launcher never installs releases automatically.

## Development

Run `python3 -B -m unittest -v` with packaging and evdev installed. Tests use disposable installations. See [integration notes](docs/upstream.md), the [Sodium patch](tools/sodium/README.md) and [capture protocol](docs/capture.md).
