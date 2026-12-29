> **0.6.0 · Minecraft Java 26.4.1** — [TV measurements](docs/port-26.4.1.md) · [Local builds](tools/iris/README.md) · [Avatar gallery](docs/test-264/test-264-package.md)

<p align="center">
  <img src="ui/assets/title.png" width="900" alt="Bato Minecraft • Java Edition">
</p>

<p align="center">
  <strong>Tested on <a href="https://github.com/batocera-linux/batocera.linux">Batocera</a> v44 stable and v45 beta</strong><br>
  Linux x86-64 · EmulationStation → Ports
</p>

<p align="center">
  <strong><a href="#the-new-menu">Menu</a> · <a href="https://github.com/Darknior/Bato-Minecraft/releases/latest">Download</a> ·
  <a href="#install-from-ports">Install</a> ·
  <a href="#release-history">Releases</a> ·
  <a href="#compare-six-graphics-profiles">Graphics</a> ·
  <a href="docs/givre-village/">Givre &amp; Village</a> · <a href="docs/givre-village/decors.md">Blocks</a> · <a href="textures/">Texture packs</a> ·
  <a href="#four-player-performance">Benchmarks</a> ·
  <a href="#menu-language">Languages</a> ·
  <a href="#contribute">Contribute</a></strong>
</p>

<p align="center">
  <strong><a href="https://github.com/Darknior/CouchcraftOmegaIris">CouchcraftOmegaIris</a></strong> · Split-screen co-op &nbsp; | &nbsp;
  <strong><a href="https://github.com/Darknior/Iris">Iris</a></strong> · Per-player shaders &nbsp; | &nbsp;
  <strong><a href="tools/sodium/README.md">Sodium</a></strong> · Terrain patch
</p>

Bato Minecraft starts one native Java installation for one to four local players. Select **Play Minecraft** and open a world. Use SELECT to assign player one and START to join. HOTKEY + SELECT cycles F3. HOTKEY + START requests a normal shutdown. Both shortcuts follow the exit permissions assigned by Batocera through evmapy. Only player one has access by default. Independent shadows remain enabled.

![Bato Minecraft 0.5.0 home screen with graphics presets, accounts, updates and language selection](docs/interface/launcher.png)

![Four local players sharing one Minecraft world with Iris shaders](docs/interface/four-players.png)

*Four views on one display with [CouchcraftOmegaIris](https://github.com/Darknior/CouchcraftOmegaIris), [Iris](https://github.com/Darknior/Iris) and Complementary Unbound.*

## The new menu

**Bato Minecraft 0.5.0** puts the active profile in the footer and separates menu controls from in-game shortcuts. Connect a controller to see the configured Batocera buttons. Disconnect it to see [keyboard controls](docs/interface/keyboard.png). The launcher draws its own pixel icons, including the Hotkey, Select and Start symbols.

| [Local and Microsoft profiles](docs/accounts.md) | [Graphics presets](#compare-six-graphics-profiles) |
| --- | --- |
| [![Profile picker](docs/interface/microsoft-accounts.png)](docs/interface/microsoft-accounts.png) | [![Lighting preset](docs/interface/graphics.png)](docs/interface/graphics.png) |

**Picture and sound.** The panorama uses the six faces from your installed game. The menu plays *Minecraft* from the same installation and reads EmulationStation’s music level and frontend music switch at startup. Batocera controls master volume. Neither the track nor the panorama files ship in the ZIP.

- Before installation or if the panorama cannot load, the menu uses a still frame captured from the launcher panorama. Create an empty `static-menu` file beside `menu.py` to keep that background.
- After playback starts, a local fallback is saved in `home/menu/music.ogg`. If both sources are missing, the menu stays silent. Create `mute-menu` beside `menu.py` to mute only this launcher.

**Responsiveness.** Controller detection runs in the background. The renderer reuses two panorama samples and blends them as the camera moves. See the [menu measurements and test conditions](docs/menu-0.5.0.md) and [full interface gallery](docs/interface/README.md).

## Release history

| Launcher | Highlights | Explore |
| --- | --- | --- |
| 0.6.0 | Local parties, controller guide, progression, avatar editor and Ultra Realistic tiers | [Co-op](https://github.com/Darknior/CouchcraftOmegaIris/pull/6) · [Graphics](docs/test-264/test-264-graphics.md) |
| [0.5.1](docs/ultra-realism.md) | Ultra Realistic, native 32-chunk terrain, animal models and water fixes | [Six views](#compare-six-graphics-profiles) |
| [0.5.0](docs/menu-0.5.0.md) | Animated menu, local music, adaptive controls and manual runtime updates | [Gallery](docs/interface/README.md) · [Runtime safety](#prism-and-java) · [Translations](langues/README.md) |
| [0.4.1](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.4.1) | One-click compatible updates and server resource pack preferences | [Updates](#updates) · [Pack settings](https://github.com/Darknior/CouchcraftOmegaIris/blob/lab-v0.4.1/docs/network/README.md#server-resource-packs) |
| [0.4.0](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.4.0) | Switch profiles, pair by QR code and play online with Couchcraft lab.4 | [Accounts and screenshots](docs/accounts.md) · [Network guide](https://github.com/Darknior/CouchcraftOmegaIris/blob/lab-v0.4.0/docs/network/README.md) |
| [0.3.5](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.3.5) | Nine languages, five graphics presets, resumable downloads and automatic launcher updates | [Menu gallery](docs/interface/README.md) · [Translate](langues/README.md) · [Update guide](#updates) |
| [0.3.0](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.3.0) | Default HD textures and Batocera stop requests | [Four-player results](#four-player-performance) · [Menu and cave tests](https://github.com/Darknior/CouchcraftOmegaIris/blob/HEAD/docs/uncapped/targeted.md) |
| [0.2.0](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.2.0) | Ports installer and shared terrain work | [Sodium patch](tools/sodium/README.md) · [Iris resource tests](https://github.com/Darknior/Iris/tree/HEAD/docs/multiview) |
| [0.1.1](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.1.1) | Bato Minecraft name and component update checks | [Version notes](https://github.com/Darknior/Bato-Minecraft/blob/v0.1.1/README.md) |
| [Lab 0.1.0](https://github.com/Darknior/Bato-Minecraft/releases/tag/lab-v0.1.0) | First native Ports launcher for Minecraft Lab | [Original documentation](https://github.com/Darknior/Bato-Minecraft/blob/lab-v0.1.0/README.md) |

## Install from Ports

> [!IMPORTANT]
> **You need a licensed copy of Minecraft Java Edition.** Local play is the default. The optional Microsoft profile delegates sign-in and online launches to the official Prism Launcher. The game, accounts and worlds are excluded from this repository and its launcher packages. See the [official Minecraft download page](https://www.minecraft.net/en-us/download) and [Minecraft EULA](https://www.minecraft.net/en-us/eula).

### Shell installation on Batocera

Open an SSH session on Batocera and run the following command. The script runs from the pipe, downloads the pinned Ports ZIP into a temporary directory, verifies its SHA-256 and installs only the launcher. New installations use `/userdata/roms/ports/Bato Minecraft/`. To migrate the old hidden folder, close the game and run the same command again. It moves the existing installation without downloading the game or changing versions. Custom scripts, existing visible folders and conflicting installations are left alone. You can [inspect the installer](install.sh) before running it.

```bash
curl -fsSL https://raw.githubusercontent.com/Darknior/Bato-Minecraft/codex/shared-terrain/install.sh | bash
```

### Manual installation

1. Download the versioned **Bato-Minecraft-*.zip** asset from the [latest published release](https://github.com/Darknior/Bato-Minecraft/releases/latest). Extract it into `/userdata/roms/ports/`, including the hidden directory. The two entries are `Bato Minecraft.sh` and `.bato-minecraft/`. Keep both together. After extraction, run the shell command above once to migrate older launchers before playing. Never extract over an existing installation. Use a writable Linux filesystem with executable files, symbolic links and at least 2 GiB free, plus space for worlds.
2. Make `Bato Minecraft.sh` executable if needed.

### First launch with either method

![First launch before Minecraft assets are available](docs/interface/first-launch.png)

Refresh the game lists in EmulationStation, open **Ports → Bato Minecraft** and select **Install Minecraft Java 26.4.1**. The first run requires Internet access. During installation, press **B** or **Escape**, or choose **Cancel and quit**. At the next launch, choose **Resume installation**. The installer checks cached resources and downloads missing or damaged objects.
Wait for **Play Minecraft 26.4.1**, then open a world. After checking the launcher, the menu verifies the selected client, asset index and game libraries before checking modules. If the client is missing or damaged, choose **Repair** to fetch the selected version again.

The menu selects **release 26.4.1** from [Mojang's version manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json). It verifies downloads and places the client at `shared/versions/26.4.1/26.4.1.jar` alongside its JSON and libraries. It also downloads the matching assets. There is no manual JAR copy. In the official launcher, the equivalent selection is **Java Edition → Installations → New installation → release 26.4.1**.

### Menu language

Select **Languages** on the home screen, or use it before installing Minecraft. **Auto** reads EmulationStation’s language at startup. The launcher tries the exact locale first, then its base language and finally English. Choose a language to switch immediately. The choice is saved in `language.txt` alongside the launcher and does not change Minecraft or your worlds.

![Language picker with automatic detection and nine choices](docs/interface/languages.png)

[Explore the four menu screens in each language](docs/interface/README.md) · [See the language picker](docs/interface/languages.png)

The launcher includes Arabic, English, French, German, Italian, Japanese, Portuguese, Simplified Chinese and Spanish. To correct a translation or add a language, [edit a JSON file in langues](langues/README.md). No Python changes are required.

### What gets installed

| Component | Source |
| --- | --- |
| Java 25 for Linux x64 | [Eclipse Temurin](https://adoptium.net/temurin/releases/?version=25) |
| Fabric Loader 0.20.1 | [Fabric](https://fabricmc.net/) |
| Fabric API 0.170.1 | [Fabric API](https://modrinth.com/mod/fabric-api) on Modrinth |
| Sodium 0.9.4 lab.1, Couchcraft lab.24 and Iris 1.12.5 lab.3 | [Verified release files](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.0) |
| ViaFabricPlus 5.2.2 | [Modrinth](https://modrinth.com/mod/viafabricplus) |
| Default HD 512× Demo 1.5.2.7 | [Modrinth](https://modrinth.com/resourcepack/default-hd-512x) |
| Complementary Unbound r5.10.1 | [Modrinth](https://modrinth.com/shader/complementary-unbound) |

**Upgrading from 0.5.1.** Start Ports, let the launcher restart and choose the Minecraft 26.3 → 26.4.1 update. Keep enough space for a full copy of your worlds. The launcher backs them up under `backups/worlds-*` and updates the client and mods together. Reapply your Ultra Realistic preset to load the new optional mods. Restore the saved world copy before opening an upgraded world in 26.3.

## Graphics on first launch

A fresh installation starts in full screen with Minecraft’s built-in textures and shaders off. Minecraft chooses its normal render and simulation distances. The 12 chunks shown below are from our test VM. The launcher does not impose a distance or a frame limit. Existing settings survive launcher updates.

Both optional packs are downloaded and verified during installation. On a small PC or a virtual machine, try the default look first. Enable one pack at a time so you can check its effect on performance.

### Compare six graphics profiles

Open **Graphics presets** before launching Minecraft. Moving through the list previews the same solo landscape on the TV. Press **A** or **Enter** to save a profile for the next launch. **B** or **Escape** goes back. Browsing alone changes nothing.

| Profile | Render / simulation (chunks) | Textures | Shaders |
| --- | --- | --- | --- |
| Essential | 12 / 12 | Minecraft | Off |
| Horizon | 16 / 12 | Minecraft | Off |
| HD detail | 20 / 12 | Default HD 512× | Off |
| Lighting | 24 / 16 | Minecraft | Complementary Unbound |
| Ultra | 32 / 32 | Default HD 512× | Complementary Unbound |
| [Ultra Realistic](docs/port-26.4.1.md#patrix-resolution-and-shared-shader-data) | 12 / 6 · 16 / 8 · 32 / 12 | Patrix 32× · 128× · 256× | Derivative 26.5 |

The 26.4.1 development launcher installs the free 32× set. HD packs are optional and require their original ZIPs. [Bato Givre & Village](textures/Bato-Givre-Village-1.0.0.zip) is a separate add-on.

| Essential | Horizon | HD detail |
| --- | --- | --- |
| [![Essential](ui/previews/1.jpg)](ui/previews/1.jpg) | [![Horizon](ui/previews/2.jpg)](ui/previews/2.jpg) | [![HD detail](ui/previews/3.jpg)](ui/previews/3.jpg) |
| **Lighting** | **Ultra** | **Ultra Realistic** |
| [![Lighting](ui/previews/4.jpg)](ui/previews/4.jpg) | [![Ultra](ui/previews/5.jpg)](ui/previews/5.jpg) | [![Ultra Realistic](ui/previews/6.jpg)](ui/previews/6.jpg) |

[Ultra Realistic setup and camera coordinates](docs/ultra-realism.md) · [Compare the full-size landscape captures](docs/interface/README.md#six-graphics-presets)

Essential reproduces the distances observed in our VM. Try Horizon for longer views, HD detail for sharper blocks, or Lighting for shadows and reflections. Ultra uses our TV distances and increases entity distance to 125%. On the test TV it uses the local cave shader variant when the companion mod is present. A standard installation uses the installed Complementary Unbound pack.

Applying a profile replaces the active texture selection and resets common visual effects. It leaves the graphics backend, screen mode, frame limit, FOV, controls and worlds alone. The launcher backs up the previous options and Iris settings under `backups/updates/` before writing either file. These settings are local to the installation even when worlds live on a shared drive.

**Missing resources (0.6.1).** Confirming Balanced (128×) or Max (256×) shows two offline QR codes if either resource is missing. Place the five [Patrix](https://www.patreon.com/patrix) 26.3 ZIPs (basic, addon, bonus, items, mobs) in `roms/ports/Bato Minecraft/game/resourcepacks/` without extracting them and the [Physics Mod Pro](https://www.patreon.com/Haubna) Fabric v190b JAR for 26.4 in `roms/ports/Bato Minecraft/visuals/`. For renamed or TEST installations, follow the paths shown in the menu. Return cancels. Continue applies the displayed available settings without a password.

**Optional private access (0.6.1).** Patrix 32× and public Physics work without a password. Install licensed HD packs and Physics Pro manually, or choose **Forcer l’installation Pro** under Ultra Realistic if you have a private code. Select the tier with Left or Right and enter the code once per device. Use X or Delete on this row to replace or forget access. Treat the derived key and private URLs as confidential.

### Activate a pack manually

1. **HD textures** — Open **Options → Resource Packs**. Hover over **Default HD 512× Demo** and click the arrow to move it from **Available** to **Selected**. Choose **Done**. Move it back to restore the original textures.

   ![Default HD available with only the built-in textures selected](docs/interface/resource-packs.png)

2. **Shaders** — Open **Options → Video Settings**. Under **Iris**, select **Shader Packs**.

   ![Video settings with the Iris Shader Packs entry on the left](docs/interface/video-settings.png)

   Select **ComplementaryUnbound_r5.10.1.zip**, switch **Shaders** to **Enabled**, then choose **Apply → Done**. To turn shaders off, switch back to **Disabled** and apply.

   ![Complementary Unbound installed with shaders disabled](docs/interface/shader-packs.png)

## Four-player performance

[Join charts](https://github.com/Darknior/CouchcraftOmegaIris#joining-the-world) · [Walking charts](https://github.com/Darknior/CouchcraftOmegaIris#four-players-walking) · [All 12 stages](https://github.com/Darknior/CouchcraftOmegaIris/tree/HEAD/docs/uncapped) · [18 targeted tests](https://github.com/Darknior/CouchcraftOmegaIris/blob/HEAD/docs/uncapped/targeted.md) · [Raw CSV](https://github.com/Darknior/CouchcraftOmegaIris/blob/HEAD/docs/uncapped/measurements.csv)

The largest improvement came when the fourth player joined. Average FPS during movement rose more modestly, but far fewer frames took longer than 50 ms.

| Uncapped retest | OpenGL · baseline | OpenGL · stage 12 | Vulkan · baseline | Vulkan · stage 12 |
| --- | ---: | ---: | ---: | ---: |
| Fourth player joining · average FPS | 4.44 | **33.53** | 6.41 | **43.98** |
| Four players moving for 60 s · average FPS | 49.50 | **51.31** | 58.87 | **61.09** |
| Frames over 50 ms during movement · fewer is better | 23 | **2** | 14 | **0** |

These are single runs on the test PC with 32 chunks, HIGH shaders, VSync off and no frame cap. OpenGL used XWayland and Vulkan used native Wayland. Compare progress within each column pair. The display paths differ, and these figures do not represent VM performance.

[Iris resource tests](https://github.com/Darknior/Iris/tree/HEAD/docs/multiview) · [Shadow experiment](https://github.com/Darknior/CouchcraftOmegaIris#shadow-experiment) · [Earlier display audit](docs/display/README.md)

## Portable folder

Launcher paths are relative to the directory containing `menu.py`. Move the entire folder while the game is closed and back up your worlds separately. To launch outside Ports on a compatible Linux x86-64 system, run `./Bato Minecraft.sh` from its own directory. The launcher expects Python 3.12+, pygame, packaging, evdev and X11 or XWayland. The launcher draws its own pixel controls. Mouse control and hotkeys integrate with Batocera.

When you select Vulkan in Minecraft, the launcher uses native Wayland in a Batocera Wayland session if the compositor socket, `wlrctl` and `wtype` are available. SDL can fall back to X11. OpenGL keeps its X11 path. The Python menu follows the Batocera session type (X11 or Wayland). If the session type is missing, it checks WAYLAND_DISPLAY. It falls back to X11 if Wayland cannot open the window. The launcher leaves the frame limit and VSync settings alone. Set `BATO_MINECRAFT_X11=1` for the launcher process to force X11 while troubleshooting.

- `runtime/` and `shared/` hold Java, the game files, Fabric and assets.
- Launch **Bato Minecraft** through **EmulationStation → Ports** for Batocera and Foclabroc Remote to track and close the game. Starting Java directly over SSH bypasses this tracking. The first lines of `logs/minecraft.log` record the session name and process IDs.
- `game/` holds local settings, mods, textures and shader packs. On Batocera new installations store worlds in `/userdata/saves/ports/bato-minecraft/` via `game/saves → ../worlds`. Batocera controls the underlying storage, including network mounts. Standalone Linux uses a local `worlds/` folder. Existing world folders stay in place.
- `player.json` contains the local nickname. Close the game before editing it. Keep your profile private.
- `logs/updates.log` records setup failures. `logs/minecraft.log` records game startup.

For a minimal Ports package, run `python3 package_ports.py` from the source directory. Extract the resulting ZIP into Ports, including its hidden `.bato-minecraft` directory. The archive keeps this name for compatibility with older updaters. The new launcher moves it to `Bato Minecraft/` on first launch. The packager only includes launcher files and documentation.

## Updates

![Update menu showing installed component versions, startup checks and available releases](docs/interface/updates.png)

*Example catalog. Select a row to browse available versions. Yellow entries need review. The live catalog changes over time.*

**Launcher first.** Starting with 0.3.2, the Ports entry checks the latest stable [Bato Minecraft release](https://github.com/Darknior/Bato-Minecraft/releases/latest) on every launch. A slow check or download shows a progress dialog. The launcher checks GitHub’s SHA-256, the archive contents and the version before replacing its own files. It restarts once and keeps the previous files in `backups/launcher`. If startup fails before the new menu appears, the entry point restores the previous files. The shell entry, bootstrap, JVM settings, game files, profiles and worlds stay in place. Offline checks leave the current version usable. For installations older than 0.3.2, back up your launcher first and manually upgrade to the latest release.

**Modules second.** Choose **Update** once to install all compatible stable releases listed at startup. The launcher checks each download and its dependencies again before installing, saves a backup per component and returns to the main menu. If an update fails or becomes incompatible, the launcher lists the skipped modules and continues when safe. **Later** dismisses the prompt. Open **Updates** for manual selection, rollback or conflict review.

**Default HD 512× Demo.** The launcher filters Modrinth releases by the installed Minecraft version. We validated 1.5.2.7 with Minecraft 26.3. Switching to another Minecraft version with the pack installed raises a compatibility warning.

Select a component and a published version, including older builds, or a previous local copy. The menu checks the selected download before asking for confirmation. Declared Fabric requirements and conflicts are checked against the installed versions. A missing compatibility marker or unverified shader requires **Force**. This does not bypass identity, integrity or file checks. Declared compatibility cannot guarantee runtime behavior.

Minecraft updates use the latest stable release from Mojang and offer the tested 26.3 version for rollback. The menu flags declared mod conflicts before installation. **Cancel** is selected by default. **Force** can leave the game unable to start. Mod and loader updates use releases published by Darknior. Source branches and tags alone cannot be installed. Assets require a SHA-256 digest from GitHub. Include the exact internal version in each name.

| Repository | Release asset |
| --- | --- |
| CouchcraftOmegaIris | couchcraft-omega-VERSION.jar |
| Iris | iris-VERSION.jar |
| Bato-Minecraft | sodium-fabric-VERSION.jar or fabric-api-VERSION.jar |
| Bato-Minecraft | ComplementaryUnbound_rVERSION.zip |
| Bato-Minecraft | fabric-loader-VERSION.zip containing loader.json and its libraries/ tree |

Only distribute assets with permission. Minecraft binaries, libraries and assets come from Mojang after checking the selected metadata against its official manifest. Java is checked separately and remains locally managed. Changing Minecraft creates a local world backup. Restoring a game version does not downgrade worlds. Restore an appropriate copy separately before opening a newer save in an older game.

Each successful switch keeps the previous component under backups/updates. The transaction journal recovers interrupted writes on startup. Game and module changes always require confirmation.

### Prism and Java

**Prism is optional for online play.** Its loading screen explains Microsoft sign-in. The moving bar shows activity. Press F1 to reveal Prism for troubleshooting. The first local installation downloads its own Java runtime.

| Online launch | Manual compatibility warning |
| --- | --- |
| ![Prism sign-in screen](docs/interface/prism-loading.png) | ![Unverified Prism version with Cancel selected](docs/interface/compatibility.png) |

**Updates → Check now** also checks installed Prism and Temurin 25 versions. Neither is included in the [one-click update](docs/interface/compatible-updates.png). The tested combination is Minecraft 26.3, Prism 12.0.0 and Java 25.0.5.1. Keep these versions unless troubleshooting. Selecting another build can prevent launch or sign-in. **Cancel** is selected by default.

Choose the original local version to switch back offline. This restores the executable only. Account data and worlds stay in place.

## Contribute

- **Translate the menu.** [Edit or add a language file](langues/README.md) and attach a screenshot of the result. [Browse all nine translations](docs/interface/README.md).
- **Report a problem.** [Open a launcher issue](https://github.com/Darknior/Bato-Minecraft/issues) with your Batocera version, graphics preset, player count and steps to reproduce it.
- **Compare performance.** Follow the [capture protocol](docs/capture.md) and include the display driver, renderer, frame cap and render distance.
- **Review or propose code.** Browse pull requests for [Bato Minecraft](https://github.com/Darknior/Bato-Minecraft/pulls), [CouchcraftOmegaIris](https://github.com/Darknior/CouchcraftOmegaIris/pulls) and [Iris](https://github.com/Darknior/Iris/pulls).

### Development

Run `python3 -B -m unittest -v` with packaging and evdev installed. Tests use disposable installations. See the [release checklist](CONTRIBUTING.md), [integration notes](docs/upstream.md), the [Sodium patch](tools/sodium/README.md) and [capture protocol](docs/capture.md).


## Credits

- [Thomson67](https://github.com/Thomson67/minecraft-couchcraft-batocera) for the idea of bringing Couchcraft to Batocera and for the original shell installation approach.
- [Zortos](https://github.com/zortos293/Couchcraft) for Couchcraft and [Vasissualiyp](https://github.com/Vasissualiyp/CouchcraftOmega) for Couchcraft Omega and its work with Sodium.
- The [Iris](https://github.com/IrisShaders/Iris) and [Sodium](https://github.com/CaffeineMC/sodium) developers for the rendering code we forked or modified. Thanks also to [Fabric](https://fabricmc.net/), [Eclipse Adoptium](https://adoptium.net/) and [Complementary](https://www.complementary.dev/) for the loader, runtime and shaders.
- The [Batocera team](https://github.com/batocera-linux/batocera.linux) for creating an excellent operating system for playing together.
- [Mojang Studios](https://www.minecraft.net/) for creating Minecraft.
