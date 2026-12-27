# Minecraft Java 26.4.1 on Batocera

Development build 0.6.0 runs in a separate TEST installation. Keep a copy of 26.3 worlds before opening them. The public installer still points to stable. This branch expects three locally built JARs in `packages/` matching [install-lock.json](../install-lock.json). See [build instructions](../tools/iris/README.md).

## Changes

- Couchcraft Omega lab.9 adapts the GUI, controller, cursor and network APIs and queues split-screen logins so multiple guests cannot configure the same Fabric connection registry at once.
- Iris 1.12.5 lab.1 keeps a separate pipeline per view on both backends. Sodium 0.9.4 lab.1 uses the 26.4 terrain implementation. Fabric API is 0.170.1+26.4.1 and Loader stays at 0.20.1.
- Ultra Realistic uses 32 native chunks and 12 simulation chunks without Distant Horizons. It loads [Patrix 32× release 93](https://modrinth.com/resourcepack/patrix-32x/version/93) in ascending priority order, Basic, Addon, Bonus and Models. The author targets **26.3**. This is experimental compatibility. The launcher checks the pinned archives and generates a local particle override. It leaves the original ZIPs intact. Switching presets turns off the extra packs.
- The same preset uses Continuity, Lithium, ETF, EMF and Physics Mod. The public path uses Physics 3.2.8. Users with a private Fabric v190b build for 26.4 can supply it locally. Neither Pro nor any Minecraft client files are included here.

## TV measurements

Batocera, RX 9070 XT, 1920 × 1080, VSync off, requested limit 120 FPS. Each cell represents one 12-second frame count after 14 seconds of warm-up with stationary spectator cameras. Guest count varies between rows. Compare backends within a row. These samples do not measure travelling, frame pacing or the cost of joining.

| Preset | Players | OpenGL FPS | Vulkan FPS |
| --- | ---: | ---: | ---: |
| Essential | 4 | 119.9 | 120.0 |
| Horizon | 4 | 120.0 | 119.8 |
| HD detail | 2 | 120.0 | 119.9 |
| Lighting | 3 | 100.2 | 76.0 |
| Ultra | 4 | 43.6 | 44.1 |
| Ultra Realistic with Pro and all four packs | 4 | 16.0 | 14.4 |
| Ultra Realistic with Pro and Basic only | 4 | 14.0 | 10.5 |

The Basic-only run gave no evidence of a speedup. Single passes cannot isolate the cost of each pack. With public Physics and Derivative the solo OpenGL sample reached 110.6 FPS. Pro uses a different shader variant, so the difference cannot be attributed to physics alone.

Reproduce on a disposable copy with seed `8617240589667383073`, daylight 8000, player one at `625.5 93 790.5`, yaw −25°, pitch 19°, FOV 75°. Check the resource reload log for all four ZIPs and verify water in every viewport. Do not include the measurement mod in the launcher.

Microsoft sign-in, external servers and multi-machine LAN still need separate checks on this build. The local profile produces a Realms authentication warning. The TV lacks the Flite narrator library.

## Final integration

The final local build includes CouchcraftOmegaIris `446b940` and Iris `4bd7b7326`. With enclosed views 0.1.1 installed, Ultra reached 42.6 FPS on OpenGL and 43.7 FPS on Vulkan with four players outdoors. Ultra Realistic with Pro reached 77.3 FPS solo on OpenGL. This checks coexistence outdoors. It does not measure underground transitions.

Continuity reports 3.0.1+26.3. Iris warns about a duplicate sunPosition uniform in Derivative. Water was visible in the captured views, but the shots cannot establish that all weather and lighting effects are correct.

## Lab.10 follow-up

Physics Pro v190b compares Vulkan workgroup counts against minimums as signed Java integers. The RX 9070 XT exposes 4,294,967,295 groups on X, which becomes −1. A conditional Couchcraft mixin saturates unsigned counts above Integer.MAX_VALUE only during the FFT availability check. All minimum checks remain in place. The Pro archive stays unchanged.

| Two views, Ultra Realistic | Classic ocean | FFT ocean |
| --- | ---: | ---: |
| Vulkan | 30.2 FPS | 24.4 FPS |
| OpenGL | 31.3 FPS | 28.5 FPS |

Same static scene and sampling method as above. Water was visible in both views after a fresh start with FFT selected. Switching modes during gameplay still needs verification. Classic remains the default.

TEST checks the client, libraries and pinned mod dependencies before dispatching either launch path. An incompatible package is backed up and replaced only when the replacement matches the locked digest and Minecraft version. On the lab VM, retire stale local copies before mounting the NAS overlay. Keep video settings and Microsoft profiles local.

## Lab.11 online protocol selection

The TEST installation pins [ViaFabricPlus 5.2.2](https://modrinth.com/mod/viafabricplus/version/LtfhykQz) for Java 26.4.1. In Play Online, green indicates a native protocol match. Yellow identifies a recognized older Java protocol (47 or later) that ViaFabricPlus can try. Red indicates a mismatch with no automatic selection. Gray indicates no response. A proxy's displayed version range is descriptive. Selection uses the numeric protocol from the status response.

Couchcraft sets the version on a temporary connection entry, retaining the resource pack preference and leaving saved favorites and LAN alone. Direct addresses without a status response use normal connection behavior. The optional integration falls back to native connections without ViaFabricPlus.

A loopback listener received protocol 767 with translation and 779 without it. The test stopped at the handshake. Authentication and public server policies were outside its scope. Split-screen smoke tests passed on Vulkan with two players and OpenGL with four.
