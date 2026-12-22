# Minecraft Lab · Batocera Ports

[Omega with Iris](https://github.com/Darknior/CouchcraftOmega) · [Iris](https://github.com/Darknior/Iris) · [Benchmark data](docs/benchmarks/README.md) · [Experimental shadows](https://github.com/Darknior/minecraft-lab-batocera/tree/codex/terrain-shadows/docs/benchmarks)

Minecraft Lab starts one native Java installation for one to four local players. Select **Lancer Minecraft** and open a world. Use SELECT to assign player one and START to join. HOTKEY + SELECT cycles F3. HOTKEY + START requests a normal shutdown. Independent shadows remain enabled.

![Launcher background](background.png)

## Lab 0.1.0

[Download the Ports launcher](https://github.com/Darknior/minecraft-lab-batocera/releases/tag/lab-v0.1.0). This archive updates an existing Lab installation. Back up the launcher, then extract into Ports including the hidden directory. If .minecraft-lab is a symbolic link, copy the contents into its target. Keep the existing runtime, game data and profiles.

## Layout

Install `Minecraft Lab.sh` under Ports. Its sibling `.minecraft-lab` can be a directory or a link to the installation on the SSD. The script starts menu.py. Keep launch.py, updates.py, hotkey.py, background.png and java.template beside it in the installation. Use an existing licensed Minecraft installation. This repository contains no game, JRE, profiles or worlds.

- `base.json` selects minecraft and fabricloader versions. The launcher builds the classpath from their metadata.
- `shared/versions/<version>` holds the Minecraft JAR, JSON and Linux libraries. The assets live in shared/assets.
- `shared/loaders/<version>` contains loader.json and libraries. Java runs from runtime/java/current.
- `game/` contains the four Fabric mods, graphics options, shader pack and player settings. game/saves points to ../worlds, which can resolve to the Batocera Minecraft saves directory.
- `player.json` contains the local nickname. Keep it private.

## Updates

The startup check only lists available releases. Toggle it under **Mises à jour** or use **Vérifier maintenant**. Select a component and a published version, including older builds, or a previous local copy. The menu checks the selected download before asking for confirmation. Declared Fabric requirements and conflicts are checked against the installed versions. A missing compatibility marker or unverified shader requires **Forcer**. This does not bypass identity, integrity or file checks. Declared compatibility cannot guarantee runtime behavior.

Only releases published by Darknior are listed. Source branches and tags alone cannot be installed. Assets require a SHA-256 digest from GitHub. Include the exact internal version in each name.

| Repository | Release asset |
| --- | --- |
| CouchcraftOmega | couchcraft-omega-VERSION.jar |
| Iris | iris-VERSION.jar |
| minecraft-lab-batocera | sodium-fabric-VERSION.jar or fabric-api-VERSION.jar |
| minecraft-lab-batocera | ComplementaryUnbound_rVERSION.zip |
| minecraft-lab-batocera | fabric-loader-VERSION.zip containing loader.json and its libraries/ tree |
| minecraft-lab-batocera | minecraft-VERSION.json matching the official release manifest byte for byte |

Only distribute assets with permission. Minecraft binaries, libraries and assets come from Mojang after checking the selected metadata against its official manifest. Java is checked separately and remains locally managed. Changing Minecraft creates a local world backup. Restoring a game version does not downgrade worlds. Restore an appropriate copy separately before opening a newer save in an older game.

Each successful switch keeps the previous component under backups/updates. The transaction journal recovers interrupted writes on startup. The launcher never installs releases automatically.

## Development

Run `python3 -B -m unittest -v test_updates` with packaging installed. Tests use disposable installations. See [integration notes](docs/upstream.md), the [Sodium patch](tools/sodium/README.md) and [capture protocol](docs/capture.md).
