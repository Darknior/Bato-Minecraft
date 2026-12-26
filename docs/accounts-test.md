# Prism Launcher integration · TEST only

This branch uses the unmodified upstream [Prism Launcher 12.0.0 Linux x86-64 AppImage](https://github.com/PrismLauncher/PrismLauncher/releases/tag/12.0.0). Bato reads the device-local Prism registry to list Java profile names and IDs. It never prompts for Microsoft passwords. Prism handles sign-in, license checks and the online Java launch. No separate Microsoft application registration is used here.

## Test setup

On each device, install the official AppImage as `/userdata/system/configs/bato-minecraft-test/prism/Prism.AppImage`. Use a private local directory with mode 0700, owned by the Batocera user. The expected SHA-256 is `272c0a3278a8035dd3fcee9dc124783cc27d4c8b9f820684704034b0786b6863`. The launcher verifies it before starting Prism. Keep this directory off the NAS and out of shared backups. The TEST package does not redistribute Prism or Minecraft.

From EmulationStation, start **Ports → Bato Minecraft TEST**.

1. Choose **Microsoft account → Add account**. Scan the QR code on your own device. Only confirm sign-ins you started. A licensed Java account is required.
2. Press **B** in the QR dialog to cancel. A completed sign-in automatically selects the saved profile. Press **A** on any saved name to switch.
3. Press **B** to go back. Press **X** or **Delete** on a saved account to remove it from this device. The confirmation defaults to Cancel. Removing the active profile selects local play. This leaves Microsoft, worlds and other devices untouched.
4. Choose **Local profile** to return to the original local launch path. Account selection is per device. A different UUID can change inventory, achievements and position. Use a disposable world.
5. In Minecraft, use **Multiplayer → Add Server** for a compatible Java server. LAN discovery may fail across VM NAT. Two concurrent online clients require distinct accounts. Couchcraft guests still use the integrated server.

![Local and saved Microsoft profiles on Batocera 45](interface/microsoft-accounts.png)

*The green dot marks the active profile. The highlighted row shows which profile you can select or remove. Both names are examples.*

![Microsoft account pairing dialog in French on the Batocera 45 VM](interface/microsoft-pairing.png)

*This screenshot uses a sample profile and a demonstration QR code that opens the project repository. To sign in, scan only the code displayed on your own device after you select **Add account**.*

## How it works

The dedicated Bato-TEST instance uses the installed Minecraft and Fabric Loader versions. Prism resolves its own metadata, libraries and client. It can reuse content-addressed asset objects as described below. Its minecraft directory is a link to the existing TEST game directory. **Do not remove the instance or edit its files through Prism.** Mods, shaders, packs, graphics settings and test worlds are shared with the local TEST mode. The normal launcher stays separate.

The instance uses the bundled Java, heap sizes and JVM options. Its wrapper preserves Prism's Java input stream and delegates controller shortcuts, session reporting and GPU selection to the local launcher. Use the Bato menu for module updates. This is a private prototype, not a drop-in stable update. The public installer remains pinned to 0.3.5.

## Single-window account setup

On the TEST TV and VM, a device-local `prism-runtime/` next to the AppImage provides Xvfb, bin/xauth, bin/openbox, its configuration under etc/xdg/openbox, themes and dependencies. These Linux binaries are not distributed in the launcher ZIP. Adding accounts requires this runtime, xdotool and Pillow with XCB support.

Prism runs the wizard in a private display with TCP disabled and a temporary X cookie. Only the QR bitmap crosses an anonymous pipe into the menu. Never record the sign-in dialog. The wizard uses the pinned Prism 12 layout. If its layout changes, retest the dialog before upgrading.

Each addition uses a temporary private directory on the device. After Prism saves a licensed profile, the launcher moves its account file into a private slot. Existing accounts remain in their original directory. Selecting a profile passes its Java name via Prism's --profile option. The green dot indicates the selected saved account. Prism verifies the session at launch. Removing a profile deletes its local registry entry after confirmation. The launcher never sends the registry to the NAS.

## Assets

On Batocera, overlayfs exposes the installed shared/assets/objects directory as a read-only lower layer. Unique downloads are kept under the device's prism/asset-cache/extra. The mount only lasts for the Prism session. On a mount failure, the launcher falls back to Prism's own files. A pre-existing cache is retained as the upper layer. The TEST installations were separately deduplicated after byte-count and hash checks. Never remove shared assets when clearing a Prism cache.

## Verification

- 52 automated tests passed, including display restoration, scaling and mount fallback.
- The VM reproduced a vmwgfx kernel fault while waiting for device authorization, including with software Qt and XCB shared memory disabled. Disabling VirtualBox 3D previously prevented normal ES startup.
- With the private display, account setup returned to the menu automatically. Prism refreshed the selected account. Minecraft 26.3 reached Couchcraft initialization with the controller detected. The second launch using the shared layer reached Java in roughly five seconds. This is not a full startup benchmark.
- VM asset index 34 matched all 5,149 objects. On the TV, 5,130 objects matched and 19 stayed local. Both merged views passed the index size checks.
- The TV viewer ran on an isolated 1920×1080 display. Live TV sign-in with the new viewer, multiple-account switching, and server admission remain unverified. Keep QR codes and account screens out of issue reports.

### Playing with a saved account

During startup the private Prism display stays hidden behind a black screen with a localized loading label. F1 reveals Prism if a prompt needs attention. Account management and recognized sign-in or error dialogs remain visible. The viewer closes when the Java bridge starts.

The launcher passes the EmulationStation language to the in-game server browser independently of menu overrides. Existing Minecraft language selections are preserved.
