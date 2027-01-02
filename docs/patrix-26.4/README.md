# Patrix 26.4 · one-time texture update

The first launch of this build checks for the previous 26.3 texture filenames. The check is separate from the optional pack notification. No confirmation is needed. The launch screen shows the filename, transferred bytes and percentage. A successful switch prevents another download on startup.

![Transfer of the free 32× pack on a temporary French profile](progress-fr.png)

This capture used the actual menu and original local ZIPs, with the read speed limited for the screenshot.

| Existing installation | Files requested if none are cached | Transfer |
| --- | --- | ---: |
| Public base or Mini | Three 32× archives and shared models | 93.5 MiB |
| Balanced | Public base plus five 128× archives | 880.4 MiB |
| Max | Public base plus five 256× archives | 2,834.4 MiB |

The public files come from [Patrix 32× release 94](https://modrinth.com/resourcepack/patrix-32x/version/BkgJcEEf). A private installation can use its existing code. Manual HD installations require the original 26.4 archives in the same resolution. Copy those files to the launcher’s `visuals/` directory and restart. Missing files for other resolutions are handled when that preset is selected.

The launcher verifies archive sizes and SHA-256 before switching. It preserves the previous ZIPs, other resource packs and user settings. If a download fails, the old profile stays selected. Restart to retry. Completed ZIPs are reused. The progress bar covers the Patrix transfers. The final application step also refreshes the particle fix and the matching [Givre & Village](../../textures/) layer when active.

The optional component is independent of the launcher version. Existing 0.6.2 launchers pin the previous file names and checksums. They need a newer launcher build to perform this migration. Server files alone do not trigger it.
