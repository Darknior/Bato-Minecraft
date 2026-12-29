# Minecraft Java 26.4.1 on Batocera

Development build 0.6.0 runs in a separate TEST installation. Keep a copy of 26.3 worlds before opening them. The public installer still points to stable. This branch expects three locally built JARs in `packages/` matching [install-lock.json](../install-lock.json). See [build instructions](../tools/iris/README.md).

## Changes

- Couchcraft Omega lab.9 adapts the GUI, controller, cursor and network APIs and queues split-screen logins so multiple guests cannot configure the same Fabric connection registry at once.
- Iris 1.12.5 lab.1 keeps a separate pipeline per view on both backends. Sodium 0.9.4 lab.1 uses the 26.4 terrain implementation. Fabric API is 0.170.1+26.4.1 and Loader stays at 0.20.1.
- Ultra Realistic uses native chunks without Distant Horizons. It loads [Patrix 32× release 93](https://modrinth.com/resourcepack/patrix-32x/version/93) in ascending priority order, Basic, Addon, Bonus and Models. The author targets **26.3**. This is experimental compatibility. The launcher checks the pinned archives and generates a local particle override. It leaves the original ZIPs intact. Switching presets turns off the extra packs.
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

## Patrix resolution and shared shader data

Ultra Realistic opens three presets. Mini uses the free Patrix 32× set and 12 chunks, Balanced 128× and 16 chunks, Max 256× and 32 chunks. The two HD presets require 24 GiB of system RAM. The launcher shows the fallback on smaller machines.

The base install fetches the four official 32× ZIPs, including shared models. For optional HD, place the original [Patrix ZIPs](https://www.patreon.com/patrix) in `visuals/` to import or `game/resourcepacks/` if already installed. Use `Patrix_26.3_128x_basic.zip` and the matching addon, bonus, items and mobs ZIPs. Replace 128 with 256 for Max. Keep the original ZIPs intact. The launcher asks before importing or downloading missing files. It checks size and SHA-256, preserves completed files on interruption and leaves the active profile unchanged if transfer fails. No HD assets are bundled. The reserved GitHub release tag `patrix-26.3` has no public files at the time of this build.

**Bato Givre & Village** ships as an independent versioned ZIP in `textures/`. To update, refresh the ZIP, version and SHA-256 in updates.py. Reapplying a realistic preset installs this layer below the official ZIPs. The separate particle fix only supplies missing references. No Patrix file needs rebuilding.

Static images of 128×128 or larger keep their CPU mip copies for 120 seconds after upload. The render thread then retires them in batches. Animated sprites, source images and GPU atlas levels stay available. Moving the camera back to an ore requires no CPU conversion. This reduces native RAM after loading, without lowering peak atlas allocation. Use `-Dcouchcraft.keepMips=true` to disable reclamation and `-Dcouchcraft.mipStats=true` to record bytes released.

- [Physics Mod](https://minecraftphysicsmod.com/) is a separate choice. Install Pro manually in `visuals/` as `physics-mod-pro-v190b-fabric-mc-26.4.jar` or leave it absent for the free edition.
- Couchcraft lab.13 reduces 128× and 256× Patrix connected variants to 64× at load time. Full-size connected tiles overflowed the block atlas and Minecraft dropped the packs. Base textures stay at their supplied resolution. Iris matches normal and specular maps to the resulting tile dimensions.
- Derivative 26.5 uses normal and specular mapping with reflection filtering off. Disabling only the compute pass left red speckles on stone and brick. The full filter bypass cleared the test wall. This is a preset workaround, not an upstream shader fix.
- Iris lab.2 reuses immutable raw shader textures by descriptor and device until the last view releases them. Derivative's three tables total about 16.5 MiB. Four views avoid three extra copies, about 49.5 MiB of payload before driver overhead. Logs confirmed four users and matching releases. Terrain atlases were already shared. Camera-dependent buffers stay separate.

### Patrix demonstration map

One player in spectator mode on a fresh SSD copy of the author's 26.3 test world per run. RX 9070 XT, 1920 × 1080, 120 FPS cap, VSync off, Derivative 26.5, 32 native chunks, 12 simulation chunks and a 10 GiB heap. Java Flight Recorder was active. Each cell is mean FPS from one fixed view over about eight seconds. Camera positions and yaw/pitch follow in column order.

- Aerial view (838.5, 91, 717.5), −15° / 29°
- Temporary wall (851.3, 96, 752.7), 12° / 10°
- Item gallery (639.5, 66, 541.5), 180° / 13°
- Banner hall (729, 71, 1071), 0° / 20°

| API | Textures / single change | Aerial | Wall | Items | Banners |
| --- | --- | ---: | ---: | ---: | ---: |
| OpenGL | Stock 16× | 103.8 | 77.1 | 73.7 | 1.0 |
| OpenGL | 32× | 91.5 | 65.4 | 44.6 | 1.0 |
| OpenGL | 64× | 87.0 | 63.6 | 27.3 | 1.0 |
| OpenGL | 128× | 80.2 | 57.6 | 14.5 | 0.9 |
| OpenGL | 256× | 75.1 | 57.6 | 9.0 | 1.0 |
| OpenGL | 256× entities 50% | 107.3 | 96.8 | 9.2 | 1.0 |
| OpenGL | 256× EntityCulling 1.12.3 | 85.7 | 82.8 | 8.0 | 29.0 |
| OpenGL | 256× banner range 12 | 73.3 | 60.5 | 8.6 | 45.3 |
| OpenGL | 256× banner physics off | 72.9 | 58.3 | 8.1 | 65.2 |
| OpenGL | 256× Physics Pro removed | 96.9 | 80.1 | 9.1 | 86.5 |
| Vulkan | Stock 16× | 46.7 | 36.6 | 71.7 | 1.1 |
| Vulkan | 32× | 34.3 | 30.4 | 46.7 | 1.0 |
| Vulkan | 64× | 33.6 | 29.6 | 29.6 | 1.1 |
| Vulkan | 128× | 33.2 | 29.1 | 18.3 | 1.1 |
| Vulkan | 256× | 31.8 | 28.5 | 8.9 | 1.0 |
| Vulkan | 256× entities 50% | 42.5 | 40.1 | 9.1 | 1.0 |
| Vulkan | 256× EntityCulling 1.12.3 | 32.9 | 36.2 | 9.2 | 31.3 |
| Vulkan | 256× banner range 12 | 30.5 | 29.8 | 8.8 | 45.8 |
| Vulkan | 256× banner physics off | 31.3 | 29.2 | 8.7 | 62.1 |
| Vulkan | 256× Physics Pro removed | 85.7 | 73.6 | 7.4 | 84.0 |

Physics Pro simulates banners within 48 blocks in the baseline. This brought both renderers down to about 1 FPS even with stock textures. A 12-block range retained nearby physics at about 45 FPS. In the Vulkan 256× run, 77 of 152 main-thread samples included the cloth simulation. The item gallery has a different bottleneck. 645 of 768 samples included item preparation, and lowering item resolution was much more effective than disabling physics. The high-load experiments did not change the default physics configuration.

The first Vulkan 128× attempt failed atlas stitching and silently reverted to stock resources. Its data was excluded. All 20 reported runs completed with their expected packs. These are isolated samples, not sustained gameplay averages.

### Earlier TV spot checks

RX 9070 XT, 1920 × 1080, VSync off, 120 FPS cap. One nine-second sample per fixed scene after warm-up. The peak covers the whole GPU sampled every 250 ms. Guest orientations varied between runs. These are diagnostic samples, not matched performance comparisons.

| Backend | Players | Patrix | Landscape FPS | Wall FPS | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OpenGL | 1 | 256× | 81.2 | 106.7 | 11.03 |
| Vulkan | 1 | 256× | 72.5 | 102.9 | 12.63 |
| OpenGL | 4 | 256× | 15.4 | 18.8 | 15.65 |
| Vulkan | 4 | 256× | 28.9 | 16.9 | 15.83 |
| Vulkan | 4 | 32× | 14.3 | 18.1 | 10.47 |

## Split-screen stress tests · lab.14

The 64× measurements below describe a historical build. This preset is no longer offered.


- **Bato Minecraft** sets Physics Pro's banner radius to 12 when applying this preset. For Vulkan and the automatic backend, volumetric smoke changes to pixelated smoke. Explicit OpenGL keeps the current setting. Smoke set to off stays off. Selecting OpenGL later does not restore volumetric smoke automatically.
- **Couchcraft** counts distinct nearby banner positions over half-second windows. The budget starts at 32 divided by the number of views. Above one, two or four times the budget, the simulation radius falls to seven, four or two blocks respectively. This affects the optional Physics Pro cloth pass. Normal flags remain visible.
- **Item frames** retain full detail within six blocks. In the distance the renderer keeps the front and back of eligible generated sprites and omits the narrow edge strips. The silhouette can appear thinner at grazing angles. The bounded cache uses model identity across views. New baked models after a reload get new entries. Each camera still submits its own position, lighting and glint. Iris processes fewer vertices without a change to its shader code.
- **Vulkan** retains its submission fences. In the solo landscape test the original configuration had 109 of 382 sampled render stacks in the semaphore wait. Pixelated smoke with the ocean enabled had 0 of 566. Sampling does not establish exact GPU stall duration. The two smoke modes differ in appearance.

### Bato Alpine preview

Choose **Bato Alpine 128×** on the same row for a standalone pack. It needs no Patrix files. It supplies 26 terrain materials with normal and specular maps, ice and record artwork, and three adult coat overlays. The rest falls back to the installed game. This preview does not cover every block, entity or profession.

Rebuild from the project root with `python3 tools/alpine.py` using NumPy and Pillow. No source artwork or network connection is needed. The launcher embeds one ZIP and activates it separately from Patrix. Four mip levels let Minecraft sample a 128-pixel material at 64, 32, 16 or 8 pixels as its projected size decreases. These levels still consume memory. They do not stream tiles on demand.

### Co-op results with Patrix 64×

RX 9070 XT, 1920 × 1080, 120 FPS cap, VSync off, 32 native chunks, 12 simulation chunks and Derivative Pro. Each entry is mean FPS from one seven-second sample after warm-up in a fresh copy of the demo world. Cameras were clustered together in spectator mode. Compare rows within each backend. These stress scenes do not predict typical gameplay.

| Backend | Players | Build | Landscape | Close wall | Frames | Banners |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Vulkan | 2 | lab.13 | 19.8 | 19.3 | 12.0 | 7.9 |
| Vulkan | 2 | lab.14 | 31.3 | 30.3 | 32.5 | 25.7 |
| Vulkan | 4 | lab.13 | 9.7 | 9.1 | 6.2 | 0.68 |
| Vulkan | 4 | lab.14 | 11.9 | 10.9 | 16.1 | 10.1 |
| OpenGL | 2 | lab.13 | 29.0 | 27.4 | 13.4 | 6.8 |
| OpenGL | 2 | lab.14 | 30.0 | 27.2 | 33.1 | 24.7 |
| OpenGL | 4 | lab.13 | 10.7 | 10.0 | 6.5 | 0.64 |
| OpenGL | 4 | lab.14 | 10.5 | 9.8 | 14.7 | 10.5 |

Both builds use a maximum banner radius of 12. The two-player Vulkan gallery p95 frame time fell from 87.5 to 35.0 ms. Item preparation appeared in 417/661 sampled render stacks before and 153/629 after. The Iris vertex hook appeared in 195/661 and 78/629 respectively. In the landscape the Vulkan semaphore wait appeared in 79/510 and 0/589 samples. Each full-build comparison combines changes. Small differences require repeated measurements.

Locations (X, Y, Z, yaw, pitch) were (838.5, 91, 717.5, -15, 29), (851.3, 96, 752.7, 12, 10), (639.5, 66, 541.5, 180, 13) and (729, 71, 1071, 0, 20). The close wall is a temporary construction in the benchmark copy.

EntityCulling 1.12.3 was evaluated separately. At four players on Vulkan it increased the banner result from 10.1 to 14.5 FPS while the gallery changed from 16.1 to 15.0 FPS. Its culling task tracks one camera at a time. This test does not verify visibility for widely separated players. These were the lab.14 results. Lab.20 enables the mod only for the three Ultra Realistic presets (Mini, Balanced and Max). Selecting any of the five standard presets removes the managed mod from the active folder.

### Alpine preview measurements

On the same landscape at two players the Vulkan run used 4.98 GiB peak whole-card VRAM with Alpine and 7.90 GiB with Patrix 64×. OpenGL used 4.33 and 6.79 GiB respectively. The Alpine sample averaged 35.6 FPS on Vulkan and 37.5 FPS on OpenGL. Alpine covers fewer materials and uses the game's own models. This comparison cannot isolate the cost of texture resolution.
