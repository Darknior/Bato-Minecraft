# Contributing to Bato Minecraft

[Translation guide](langues/README.md) · [Menu gallery](docs/interface/README.md) · [Launcher development](README.md#development)

## Release documentation checklist

1. Capture the new English home screen with the release version visible. Replace `docs/interface/launcher.png` and update its description in the README. Use a clean test profile without personal data.
2. Refresh the [gallery](docs/interface/README.md) when the menus or graphics previews change. Keep the same landscape and viewpoint for preset comparisons.
3. Add a row at the top of [Release history](README.md#release-history) for each published release. Link its notes, relevant changes, pull requests and test results. Keep earlier rows available.
4. Verify the supported Batocera versions and distinguish VM checks from hardware benchmarks. Check the [performance table](README.md#four-player-performance) against the original measurements and link the latest charts.
5. Check documentation links before packaging. The launcher ZIP includes README.md, so changing it changes the SHA-256. Verify the downloaded release against the installer checksum. Keep published ZIPs unchanged for documentation-only revisions.
