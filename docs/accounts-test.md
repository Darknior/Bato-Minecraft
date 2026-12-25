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

The dedicated Bato-TEST instance uses the installed Minecraft and Fabric Loader versions. Prism resolves its own metadata, libraries and client. It can reuse content-addressed asset objects as described below. Its minecraft directory is a link to the existing TEST game directory. **Do not remove the instance or edit its files through Prism.** Mods, shaders, packs, graphics settings and test worlds are shared with the local TEST mode. The normal launcher stays separate.

The instance uses the bundled Java, heap sizes and JVM options. Its wrapper preserves Prism's Java input stream and delegates controller shortcuts, session reporting and GPU selection to the local launcher. Use the Bato menu for module updates. This is a private prototype, not a drop-in stable update. The public installer remains pinned to 0.3.5.

## Single-window account setup

On the TEST TV and VM, a device-local `prism-runtime/` next to the AppImage provides Xvfb, bin/xauth, bin/openbox, its configuration under etc/xdg/openbox, themes and dependencies. These Linux binaries are not distributed in the launcher ZIP. Without the runtime the launcher retains direct Qt display. A VM affected by the vmwgfx bug needs the runtime before trying Prism.

Prism uses a private X display with a temporary cookie and TCP disabled. Bato displays one full-screen surface on black using the menu's Wayland/X11 selection. Frames stay in memory. The bridge restores the original display for Java. Only Prism manages account credentials. Multiple accounts may be stored per device. Choose the active account in Prism, as the Bato menu only selects local or online mode. The menu status is based on the last Prism log, not a live authentication check.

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
