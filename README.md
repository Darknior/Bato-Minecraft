> **Development branch for Minecraft 26.4.1.** See the [TV test report](docs/port-26.4.1.md) and [local build instructions](tools/iris/README.md). The public installer below still targets the stable release.

<p align="center">
  <img src="ui/assets/title.png" width="900" alt="Bato Minecraft • Java Edition">
</p>

<p align="center">
  <strong><a href="https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.3">Bato Minecraft 0.6.3</a> · Minecraft Java 26.4.1 · Fabric Loader 0.20.1 · Couchcraft lab.31</strong><br>
  <strong>Tested on <a href="https://github.com/batocera-linux/batocera.linux">Batocera</a> v44 stable and v45 beta</strong><br>
  Linux x86-64 · EmulationStation → Ports
</p>

<p align="center">
  <strong><a href="#updates">Updates</a> · <a href="#the-new-menu">Menu</a> · <a href="https://github.com/Darknior/Bato-Minecraft/releases/latest">Download</a> ·
  <a href="#install-from-ports">Install</a> ·
  <a href="#release-history">Releases</a> ·
  <a href="#compare-six-graphics-profiles">Graphics</a> ·
  <a href="https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/givre-village/README.md">Givre &amp; Village</a> · <a href="https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/givre-village/decors.md">Blocks</a> · <a href="https://github.com/Darknior/Bato-Minecraft/tree/v0.6.3/textures">Texture packs</a> ·
  <a href="#four-player-performance">Benchmarks</a> ·
  <a href="#menu-language">Languages</a> ·
  <a href="#contribute">Contribute</a></strong>
</p>

<p align="center">
  <strong><a href="https://github.com/Darknior/CouchcraftOmegaIris">CouchcraftOmegaIris</a></strong> · Split-screen co-op &nbsp; | &nbsp;
  <strong><a href="https://github.com/Darknior/Iris">Iris</a></strong> · Per-player shaders &nbsp; | &nbsp;
  <strong><a href="tools/sodium/README.md">Sodium</a></strong> · Terrain patch
</p>

Play Minecraft Java with up to four people on one Batocera display. [Install from Ports](#install-from-ports) for a new setup. **Already installed?** Close Minecraft, then open **Ports → Bato Minecraft** online. The launcher handles the texture update automatically. Keep the port open until the progress bar finishes.

![Bato Minecraft 0.6.3 home screen](docs/interface/launcher.png)

## Updates

### Bato Minecraft 0.6.3 · Patrix 26.4

The free 32× pack and the selected Ultra Realistic tier update once. Completed files are verified and reused if a transfer stops. Givre & Village keeps the villagers and Frostbite while Patrix supplies the new blocks and items. The game pack stays at 0.6.2 with Couchcraft lab.31.

![One-time texture update with progress](docs/0.6.3/progress.png)

[Download 0.6.3](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.3) · [Transfer sizes and validation](docs/0.6.3/README.md) · [Texture guide](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/patrix-26.4/README.md)

### Bato Minecraft 0.6.2 · Minecraft Java 26.4.1 · Couchcraft lab.31

For installations with a game pack older than 0.6.2, accept the pack update or choose **Updates → Check now → Continue**. If the launcher asks you to restart, reopen it once more.

| Area | Changes |
| --- | --- |
| Upgrade from 26.3 | The updater recognises the original Fabric profile after checking its seven libraries. It disables known obsolete builds of the cave preview mod. Custom profiles still require review. |
| Graphics | A green check at the right of the button identifies the selected graphics profile and Ultra tier. |
| Split screen | Couchcraft now handles enclosed views per player. With supported Derivative shaders it skips the sunlight shadow pass in sealed rooms and leaves shader ZIPs intact. |
| Avatars | Cycle through 2–4 colours for skin, hair, jackets and trousers, and 2–3 for shoes. The number depends on the selected style. Bald characters skip hair colours. Existing avatars keep their settings. |

![Active graphics profile and Ultra tier in the test menu](docs/0.6.2/profiles.jpg)

### How pack updates work

The launcher updates itself first. The game pack has its own confirmation so you can finish a session on the installed version. On the first restart, the old hidden folder moves to `roms/ports/Bato Minecraft/` if the destination is free. Keep your existing installation and reopen the port if prompted.

| Check installed versions | Confirm the pack update |
| --- | --- |
| [![Pack version, Minecraft, Fabric, memory and profile guidance](docs/0.6.1/updates.png)](docs/0.6.1/updates.png) | [![Upgrade from 0.6.0 to 0.6.1 or postpone](docs/0.6.1/confirm.png)](docs/0.6.1/confirm.png) |

*Launcher screenshots use local test profiles. The update prompt illustrates an upgrade from 0.6.0.*

| What you see | What to do |
| --- | --- |
| A newer Bato pack | Choose **Continue** to install it or **Later** to postpone. |
| A newer Minecraft release | Wait for a compatible Bato pack. The version notice alone does not install a new client. |
| Missing or damaged files | Choose **Check now** and confirm the repair. Retry after a failed download. |
| Reduced graphics quality | Check the memory recommendation and installed texture resolution before selecting a larger profile. |

The updater verifies downloads and removes obsolete tracked files only if they still match their recorded versions. Temporary recovery copies are discarded after a successful switch. World backups for major migrations are kept separately.

### Ultra Realistic

**Mini (32×)** uses the free assets. **Balanced (128×)** and **Max (256×)** check for optional files when selected. The missing resources screen gives the creator links and the folders for your installation. [See the graphics guide](#compare-six-graphics-profiles) for file names and memory limits.

| Three graphics tiers | Optional files and QR codes |
| --- | --- |
| [![Mini, Balanced and Max](docs/0.6.1/ultra.png)](docs/0.6.1/ultra.png) | [![Missing Patrix and Physics Pro resources on a test installation](docs/0.6.1/qr.png)](docs/0.6.1/qr.png) |

### Local co-op and FPS

At the party screen, guests press **A** to join and **B** to leave. **X** creates a profile, **Y** edits the avatar and **START** on player one opens world selection. Choose colours for the jacket, trousers, shoes and their details. When the wheel closes, camera movement resumes when the right stick centres or after one second.

**Hotkey + Select** cycles the debug display. The first line reads the active renderer, with OpenGL in blue and Vulkan in red. The examples below use sample values. **Hotkey + Start** requests a normal shutdown. Both shortcuts follow Batocera’s exit permissions.

![Example FPS lines for OpenGL and Vulkan](docs/0.6.1/renderer.svg)

![Four local players sharing one Minecraft world with Iris shaders](docs/interface/four-players.png)

[Controller and avatar gallery](https://github.com/Darknior/CouchcraftOmegaIris#play) · [TV measurements](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/port-26.4.1.md) · [0.6.3 source](https://github.com/Darknior/Bato-Minecraft/tree/v0.6.3)

### Givre & Village

The comparison below documents the earlier block textures. Patrix 26.4 now supplies those materials.

| Original blocks | HD ice, calcite and snow |
| --- | --- |
| [![Original wall](docs/0.6.1/beforeWALL.webp)](docs/0.6.1/beforeWALL.webp) | [![HD wall](docs/0.6.1/afterWALL.webp)](docs/0.6.1/afterWALL.webp) |

[Compare 30 characters](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/givre-village/README.md) · [Compare blocks and cracked ice](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/givre-village/decors.md) · [Texture packs](https://github.com/Darknior/Bato-Minecraft/tree/v0.6.3/textures)

## The new menu

**Bato Minecraft** puts the active profile in the footer and separates menu controls from in-game shortcuts. Connect a controller to see the configured Batocera buttons. Disconnect it to see [keyboard controls](docs/interface/keyboard.png). The launcher draws its own pixel icons, including the Hotkey, Select and Start symbols.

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
| [0.6.3](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.3) | One-time Patrix 26.4 migration and updated Givre & Village | [Guide and tests](docs/0.6.3/README.md) |
| [0.6.2](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.2) | Fabric migration, selected graphics profile, enclosed views and up to four avatar colours | [Update guide](#updates) |
| [0.6.1](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.1) | Pack checks and repair, visible install folder, two colours per garment, wheel fix and renderer labels | [Updates](#updates) · [Graphics](#compare-six-graphics-profiles) · [Monitoring](tools/VEILLE.md) |
| [0.6.0](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.0) | Local parties, controller guide, progression, avatar editor and Ultra Realistic tiers | [Co-op](https://github.com/Darknior/CouchcraftOmegaIris/pull/6) · [Graphics](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.1/docs/test-264/test-264-graphics.md) |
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

1. Download the versioned **Bato-Minecraft-*.zip** asset from the [latest published release](https://github.com/Darknior/Bato-Minecraft/releases/latest). Extract it into `/userdata/roms/ports/`, including the hidden directory. The two entries are `Bato Minecraft.sh` and `.bato-minecraft/`. Keep both together. The launcher moves the hidden folder on first launch. Never extract over an existing installation. Use a writable Linux filesystem with executable files, symbolic links and at least 2 GiB free, plus space for worlds.
2. Make `Bato Minecraft.sh` executable if needed.

### First launch with either method

![First launch before Minecraft assets are available](docs/interface/first-launch.png)

Refresh the game lists in EmulationStation, open **Ports → Bato Minecraft** and select **Install Minecraft Java 26.4.1**. The first run requires Internet access. During installation, press **B** or **Escape**, or choose **Cancel and quit**. At the next launch, choose **Resume installation**. The installer checks cached resources and downloads missing or damaged objects.
Wait for **Play Minecraft 26.4.1**, then open a world. After checking the launcher, the menu verifies the selected client, asset index and game libraries before checking modules. If the client is missing or damaged, choose **Updates → Check now** and confirm the proposed repair.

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
| Sodium 0.9.4 lab.1, Couchcraft lab.31 and Iris 1.12.5 lab.3 | [Couchcraft](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.2) · [Sodium and Iris](https://github.com/Darknior/Bato-Minecraft/releases/tag/v0.6.0) |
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
| [Ultra Realistic](https://github.com/Darknior/Bato-Minecraft/blob/v0.6.3/docs/port-26.4.1.md#patrix-resolution-and-shared-shader-data) | 12 / 6 · 16 / 8 · 32 / 12 | Patrix 32× · 128× · 256× | Derivative 26.5 |

The 26.4.1 launcher installs the free 32× set. HD packs are optional and require their original ZIPs. [Bato Givre & Village](https://github.com/Darknior/Bato-Minecraft/tree/v0.6.3/textures) is a separate add-on.

| Essential | Horizon | HD detail |
| --- | --- | --- |
| [![Essential](ui/previews/1.jpg)](ui/previews/1.jpg) | [![Horizon](ui/previews/2.jpg)](ui/previews/2.jpg) | [![HD detail](ui/previews/3.jpg)](ui/previews/3.jpg) |
| **Lighting** | **Ultra** | **Ultra Realistic** |
| [![Lighting](ui/previews/4.jpg)](ui/previews/4.jpg) | [![Ultra](ui/previews/5.jpg)](ui/previews/5.jpg) | [![Ultra Realistic](ui/previews/6.jpg)](ui/previews/6.jpg) |

[Ultra Realistic setup and camera coordinates](docs/ultra-realism.md) · [Compare the full-size landscape captures](docs/interface/README.md#six-graphics-presets)

Essential reproduces the distances observed in our VM. Try Horizon for longer views, HD detail for sharper blocks, or Lighting for shadows and reflections. Ultra uses our TV distances and increases entity distance to 125%. Lighting and Ultra use the Complementary Unbound version specified by the pack.

Applying a profile replaces the active texture selection and resets common visual effects. Ultra Realistic selects Vulkan. Leaving it restores your previous graphics backend. Screen mode, frame limit, FOV, controls and worlds are preserved. The launcher temporarily backs up the previous options and Iris settings under `backups/updates/` before writing either file. These settings are local to the installation even when worlds live on a shared drive.

**Missing resources (0.6.1).** Confirming Balanced (128×) or Max (256×) shows two offline QR codes if either resource is missing. Place the five [Patrix](https://www.patreon.com/patrix) 26.4 ZIPs (basic, addon, bonus, items, mobs) in `roms/ports/Bato Minecraft/game/resourcepacks/` without extracting them and the [Physics Mod Pro](https://www.patreon.com/Haubna) Fabric v190b JAR for 26.4 in `roms/ports/Bato Minecraft/visuals/`. For renamed or TEST installations, follow the paths shown in the menu. Return cancels without changing profiles. If both resources are present, the profile applies directly.

**Optional private access (0.6.1).** Mini (32×) and public Physics work without a password. For Balanced or Max, choose **Continuer** on the missing resources screen, then enter your private code and select **Valider** to download missing files and apply the profile. **Annuler** leaves the profile unchanged. You can reuse a saved code, replace it or choose **Oublier** on the keypad. Treat the derived key and private URLs as confidential. Below 24 GiB the launcher keeps 32× textures.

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

From the [0.6.3 source tree](https://github.com/Darknior/Bato-Minecraft/tree/v0.6.3), run `python3 package_ports.py` from the source directory. Extract the resulting ZIP into Ports, including its hidden `.bato-minecraft` directory. The archive keeps this name for compatibility with older updaters. The new launcher moves it to `Bato Minecraft/` on first launch. The packager only includes launcher files and documentation.

## Pack maintenance

[Daily upstream monitoring](tools/VEILLE.md) reviews new Minecraft, Fabric, mod, texture and shader releases for maintainers. To publish an independent resource update, update the approved file and its hash, advance the pack version, validate the profiles and ship the new recipe with the next launcher. A launcher-only release can keep the same pack version.

### Prism and Java

The pack manager stages the approved Java runtime and, if already installed, Prism Launcher. It switches the active versions together with the other pack files. An interrupted transaction restores the previous selection. Local players do not need a Prism account.

## Contribute

- **Translate the menu.** [Edit or add a language file](langues/README.md) and attach a screenshot of the result. [Browse all nine translations](docs/interface/README.md).
- **Report a problem.** [Open a launcher issue](https://github.com/Darknior/Bato-Minecraft/issues) with your Batocera version, graphics preset, player count and steps to reproduce it.
- **Compare performance.** Follow the [capture protocol](docs/capture.md) and include the display driver, renderer, frame cap and render distance.
- **Review or propose code.** Browse pull requests for [Bato Minecraft](https://github.com/Darknior/Bato-Minecraft/pulls), [CouchcraftOmegaIris](https://github.com/Darknior/CouchcraftOmegaIris/pulls) and [Iris](https://github.com/Darknior/Iris/pulls).

### Development

Run `python3 -B -m unittest -v` with packaging, evdev and pygame installed. Tests use disposable installations. See the [release checklist](CONTRIBUTING.md), [integration notes](docs/upstream.md), the [Sodium patch](tools/sodium/README.md) and [capture protocol](docs/capture.md).


## Credits

- [Thomson67](https://github.com/Thomson67/minecraft-couchcraft-batocera) for the idea of bringing Couchcraft to Batocera and for the original shell installation approach.
- [Zortos](https://github.com/zortos293/Couchcraft) for Couchcraft and [Vasissualiyp](https://github.com/Vasissualiyp/CouchcraftOmega) for Couchcraft Omega and its work with Sodium.
- The [Iris](https://github.com/IrisShaders/Iris) and [Sodium](https://github.com/CaffeineMC/sodium) developers for the rendering code we forked or modified. Thanks also to [Fabric](https://fabricmc.net/), [Eclipse Adoptium](https://adoptium.net/) and [Complementary](https://www.complementary.dev/) for the loader, runtime and shaders.
- The [Batocera team](https://github.com/batocera-linux/batocera.linux) for creating an excellent operating system for playing together.
- [Mojang Studios](https://www.minecraft.net/) for creating Minecraft.
