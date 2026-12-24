# Prism Launcher integration · TEST only

This branch uses the unmodified upstream [Prism Launcher 12.0.0 Linux x86-64 AppImage](https://github.com/PrismLauncher/PrismLauncher/releases/tag/12.0.0). Bato Minecraft never opens the Prism account database, handles a Microsoft password or requests a copy of Prism's tokens. Prism handles sign-in, license checks and the online Java launch. No separate Microsoft application registration is used here.

## Test setup

On each device, install the official AppImage as `/userdata/system/configs/bato-minecraft-test/prism/Prism.AppImage`. Use a private local directory with mode 0700, owned by the Batocera user. The expected SHA-256 is `272c0a3278a8035dd3fcee9dc124783cc27d4c8b9f820684704034b0786b6863`. The launcher verifies it before starting Prism. Keep this directory off the NAS and out of shared backups. The TEST package does not redistribute Prism or Minecraft.

From EmulationStation, start **Ports → Bato Minecraft TEST**.

1. Choose **Microsoft account → Online · Prism Launcher**, then **Play Minecraft**.
2. On first launch choose **Add Microsoft account** in Prism. Follow the Microsoft sign-in prompt on your own phone. Only approve a login you started. A licensed Java account is required.
3. For account changes, use **Manage accounts**. Choose the active account in Prism and close its window to return to the menu. Prism's first-time dialogs may require a mouse and keyboard. D-pad, A/B and shoulder buttons send arrow keys, Enter/Escape and Tab navigation to a focused Prism window.
4. Choose **Local profile** to return to the original local launch path. Account selection is per device. A different UUID can change inventory, achievements and position. Use a disposable world.
5. In Minecraft, use **Multiplayer → Add Server** for a compatible Java server. LAN discovery may fail across VM NAT. Two concurrent online clients require distinct accounts. Couchcraft guests still use the integrated server.

## How it works

The dedicated Bato-TEST instance uses the installed Minecraft and Fabric Loader versions. Prism resolves its own metadata and may download libraries, assets and the client again. Its minecraft directory is a link to the existing TEST game directory. **Do not remove the instance or edit its files through Prism.** Mods, shaders, packs, graphics settings and test worlds are shared with the local TEST mode. The normal launcher stays separate.

The instance uses the bundled Java, heap sizes and JVM options. Its wrapper preserves Prism's Java input stream and delegates controller shortcuts, session reporting and GPU selection to the local launcher. Use the Bato menu for module updates. This is a private prototype, not a drop-in stable update. The public installer remains pinned to 0.3.5.

## Verification

- All 47 automated tests passed. Both devices reached the Microsoft QR prompt through EmulationStation. The TV test used French and simulated controller events.
- On the TV, switching back to local mode opened the Minecraft 26.3 title screen with CouchcraftOmegaIris, Sodium and Iris. Closing the game returned to EmulationStation.
- A separate Java 25 smoke test verified wrapper input and access to the TEST files. SDL3 and OpenAL loaded outside the AppImage.
- The VM graphics driver stalled after the sign-in prompt. Disabling VirtualBox 3D prevented normal EmulationStation startup. Restoring 3D brought it back. The software Qt workaround still needs a full VM retest.
- Account approval, authenticated launch, physical controller input and multiplayer remain unverified.
