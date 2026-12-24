# Microsoft accounts · TEST only

This branch is for Bato Minecraft TEST on Batocera. The stable launcher stays separate. The TEST shell starts the current menu and skips launcher self-updates. Keep the existing module and world configuration. Do not publish this archive as a stable update. The extra Python module changes the bootstrap file list. The public shell installer still targets 0.3.5.

## Developer setup

1. Register a **public client** for Bato Minecraft with Microsoft Entra, allow personal Microsoft accounts and enable [device code sign-in](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-device-code). Use the app's public Application (client) ID. Never supply a license key, receipt, password, client secret or another launcher's ID.
2. Check [Mojang's application review requirements](https://help.minecraft.net/hc/en-us/articles/16254801392141-New-Java-Edition-Game-Service-API-Review-or-Application-Process). A successful Microsoft sign-in alone does not grant Minecraft Services access.
3. On each test device, place the public ID alone in `/userdata/system/configs/bato-minecraft-test/client-id.txt`. The launcher creates this local directory with mode 0700. Python cryptography and qrcode are available on the two test devices. Do not put accounts on shared storage.
4. In **Microsoft account**, choose **Sign in with Microsoft**. Scan the Microsoft URL, verify the app name and enter only the code on your own screen. B or Escape cancels. Xbox, Java ownership and the Minecraft profile are checked before selection. Select Play to launch using the active profile. A failed refresh never falls back to local play.
5. Select **Local profile** to keep saved accounts without using them. Turn off automatic sign-in to start locally next time. Remove the active profile to forget it on this device. This does not revoke Microsoft permissions on other devices.

## Data and testing

The local profile uses the original nickname and offline UUID. Online profiles use the official UUID. Inventories, positions, advancements and permissions may differ. Never migrate player files automatically. Use a disposable world to test. OAuth refresh tokens are encrypted with Fernet and kept on local storage with the key in a separate owner-only file. An administrator with access to both can still read them. Trust the launcher, mods and NAS before signing in. The game receives a temporary Minecraft token through an in-memory Java argument file. Do not share JVM diagnostics, crash reports or logs.

- Run `python3 -B -m unittest discover` with packaging, evdev and cryptography installed. Authentication tests use synthetic responses and disposable profiles.
- Verify login, automatic renewal, cancellation, local switching, account removal and a restart on each device. Confirm that the original local UUID and saves remain unchanged.
- For LAN, open a disposable world to LAN. Use two distinct licensed profiles for concurrent authenticated players and a reachable network path. The current VM uses NAT, which can prevent multicast discovery. Try direct connection to the host IP and advertised port. Do not change firewall or VM networking without review.
- For public servers, use Minecraft Java's Multiplayer → Add Server with a trusted, compatible address. The game stores favorites. An authenticated profile does not populate a public directory or override account restrictions. Couchcraft guests still require the integrated server.

## Verification record

- 49 automated tests passed locally, including offline mock responses for account selection, missing configuration, missing entitlement, cancellation, profile mismatch and encrypted profile storage.
- The TEST installation on NAS was checked through both the TV and VM with hidden SDL windows. Missing application configuration, simulated QR presentation and cancellation were exercised without accessing any personal account. Both Java runtimes accepted a synthetic credential and a path with spaces. The local menu harness also exercised online selection, switching back to local, reselecting a saved account and removing it.
- Pending a registered application and account consent, no real sign-in, entitlement, server connection or online gameplay has been verified. This is not a public release.
