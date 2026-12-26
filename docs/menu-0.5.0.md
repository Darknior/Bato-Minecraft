# Bato Minecraft 0.5.0

[Gallery](interface/README.md) · [Installation](../README.md#install-from-ports) · [Online play](accounts.md) · [Translations](../langues/README.md)

![Main menu with the local profile selected](interface/launcher.png)

The home screen shows the game version on Play and the launcher version at the bottom left. The footer identifies the active profile. Separate rows show controller or keyboard shortcuts for the game and for menu navigation.

## What changed

- The launcher reads the installed game’s panorama and music. A still background works during first setup. Music follows the EmulationStation music settings and falls back to a local copy after successful playback.
- The nine translations cover the menu, account dialogs and loading screen. Chinese and Japanese use heavier glyphs. [Contribute a translation](../langues/README.md).
- The launcher draws its own pixel icons. Reconnecting a controller refreshes the hints. Existing Batocera shortcut permissions still apply.
- Prism sign-in shows a moving activity bar. The [pairing example](interface/microsoft-pairing.png) points to this repository. Only scan the code on your own console to sign in.
- [Compatible updates](interface/compatible-updates.png) can be installed together. Prism and Java require a separate manual choice. An untested combination opens a [warning](interface/compatibility.png) with Cancel selected. The original executable remains available locally.

## Menu timing

A synchronous controller scan took about 593 ms on the TV machine and 93 ms in VirtualBox every two seconds. Discovery now runs on a worker at startup and on controller changes. The renderer reuses two projected samples and blends them between positions. A single draw follows each batch of input events.

| Host | Panorama before | Panorama after | Full draw before | Full draw after |
| --- | ---: | ---: | ---: | ---: |
| Batocera 44 PC | 6.56 ms | 1.06 ms | 8.90 ms | 2.85 ms |
| Batocera 45 beta VM | 11.44 ms | 1.60 ms | 15.43 ms | 5.86 ms |

We timed 60 calls after five warm-up calls on a 1280 × 720 private X display, before and after commit `410521e`. Full draw includes the panorama. Controller discovery was measured separately. In a subsequent 320-frame menu loop, four simulated navigation events reached the expected rows on both machines. Mean cadence was 61.4 FPS on the PC and 46.8 FPS in the VM. We excluded the interval used to save a screenshot. The VM still had a 102 ms outlier. These are short launcher measurements with silent audio. Physical display latency and Minecraft gameplay are outside this test.

## Upgrade notes

Start the existing Ports entry after release. The launcher checks its own archive before checking game components. The installer refuses to overwrite an existing installation. Use the existing update path to retain worlds, settings and account selections. The ZIP keeps the original bootstrap layout. On first start it expands the interface, previews and translations locally. The package excludes the game, downloaded music, account files and worlds.
