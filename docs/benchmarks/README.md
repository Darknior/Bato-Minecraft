# Bato Minecraft performance evidence

[Uncapped retest of all twelve stages](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/docs/uncapped) · Same world, 32 chunks, HIGH, VSync off. The candidate averaged 51.31 FPS on OpenGL through XWayland and 61.09 FPS on native Vulkan Wayland over 60 seconds with four moving players. Each figure is one sample. Differences include the display path.

> [!IMPORTANT]
> Historical measurements below describe the original display configuration. VSync-limited runs document frame pacing at a 60 Hz target. Do not rank Vulkan against OpenGL or infer native Wayland headroom from these runs. The 11 development steps used OpenGL. All 14 timeline and nine Iris comparison logs report SDL x11. See the [display audit and retest plan](../display/README.md).

![Four-player terrain comparison](terrain.png)

The installed Coop Iris build combines Couchcraft Omega 7d0d1cf, Iris 3da1567 and the Sodium 0.9.4 patch d77d202. Use codex/adaptive-views for the first two projects and codex/shared-terrain for the lab. Experimental shadows stay on codex/terrain-shadows.

## Change index

| Work | Local commits | Test material |
| --- | --- | --- |
| Lab launcher, updates, Iris profile and shared worlds | d524ed2, 7cdf332, b553c31 | [Setup](../../README.md) |
| View isolation | Omega 1e65c8f, Iris ffea550 | [Integration notes](../upstream.md) |
| Compact HUD, full F3 scope and per-profile FOV | Omega 75afe5d, dbd8c1a, e4baf14 and Lab dde5a48, 47cfbef, bac0a4f | Manual controller and four-view checks. No isolated FPS comparison. |
| Worker limits and renderer reload scope | Omega 1aa42ef, edb9153 and Lab 4a7fdd5 | [Initial tests](performance.html), [comparison](avant-apres.html) |
| Progressive terrain delivery | Omega 753217f and Lab 6e7a4a9, 92f4987 | [Join traces](chargement-progressif.html) |
| Adaptive scheduling, Vulkan allocations and staged pipeline preparation | Omega e708843, c383351, 7d0d1cf, Iris 10a1d5e, ff96ea5, 3da1567 and Lab 4d331cb | [Adaptive tests](vues-adaptatives.html), [profiling](../upstream.md) |
| TV recording and idle detection | Lab 2fcb9b4, eb88ec7, 936999f | [Earlier walks](tv/rapport.html), [120 FPS limit](tv120/rapport.html), [VSync trials](vsync/bilan.txt) |
| Local CPU mesh reuse | Lab d77d202 | [Patch](../../tools/sodium/README.md), [block changes](verification-blocs.txt) |

## TV measurements

Same four dry routes on disposable world copies, Radeon RX 9070 XT, Complementary Unbound 5.10.1 HIGH, VSync on. One run per build. Average FPS rose slightly while the longest frame increased. More repetitions are needed to establish a consistent improvement.

| Run | Mean FPS | 99th percentile ms | Worst ms | Frames above 50 ms |
| --- | ---: | ---: | ---: | ---: |
| [Reference](tv-active/timing.txt) | 58.75 | 26.8 | 42.0 | 0 |
| [Terrain reuse](geoTV/timing.txt) | 59.35 | 26.5 | 46.9 | 0 |

The final reuse sample counted 315 hits across 2,176 eligible lookups. A separate verification run compared 450 hits without a recorded mismatch while switching a block between stone, glowstone, glass and air. GPU buffers remain separate.

Run `python3 plot.py` with matplotlib. Frame logs use elapsed milliseconds and frame microseconds in columns one and two. The chart bins the first 120 seconds. Means cover the whole 121-second walk. Join minima use one-second HUD samples in consecutive 18-second windows beginning 64 seconds before walking. They do not measure individual frame stalls. Historical HTML reports are in French and can be opened locally. Videos stay outside Git.

## Targeted follow-up without VSync

| Trial | OpenGL FPS | Vulkan FPS |
|---|---:|---:|
| Fixed → adaptive worker limit |57.93 → 58.03|64.24 → 63.77|
| Independent → shared shadow maps |44.70 → 42.81|54.06 → 50.50|
| EntityCulling off → on |51.73 → 52.99|57.41 → 56.18|

[Scene definitions, areas of uncertainty and timings](https://github.com/Darknior/CouchcraftOmegaIris/blob/lab-v0.3.0/docs/uncapped/targeted.md). The CPU, shadow and visibility trials use different routes and durations. Compare across a row only.
