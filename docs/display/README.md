# Vulkan presentation audit

The optional [Enclosed views add-on](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/addons/enclosed-views) passed a local play test with Complementary Unbound 5.10.1. It reduces solar work separately for each enclosed camera. The original shader remains available. The add-on and its generated pack are version-specific and independent of standard launcher updates.

[Uncapped retest of all twelve stages](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/docs/uncapped) · Same world, 32 chunks, HIGH, VSync off. The candidate averaged 51.31 FPS on OpenGL through XWayland and 61.09 FPS on native Vulkan Wayland over 60 seconds with four moving players. Each figure is one sample. Differences include the display path.

![Throughput and CPU wait for each SDL driver](display.png)

All four cameras ran in one Minecraft 26.3 process on a Radeon RX 9070 XT, Complementary Unbound 5.10.1 HIGH, 32 chunks, VSync off and unlimited FPS. The compositor was labwc. SDL x11 used XWayland. Native Wayland changed the presentation path while keeping Iris fixed.

| Indoor scene | SDL path | FPS | Acquire ms | Present ms | Mean P95 ms |
|---|---|---:|---:|---:|---:|
| Walk | XWayland | 59.6 | 5.160 | 0.023 | 22.3 |
| Walk | Wayland | 93.6 | 0.041 | 0.030 | 17.3 |
| Ore | XWayland | 60.0 | 8.182 | 0.019 | 21.1 |
| Ore | Wayland | 127.1 | 0.032 | 0.023 | 11.0 |

Two six-second walks and two four-second ore samples per path. Values are arithmetic means of the two runs, including their individual frame-time percentiles. Acquire and present are CPU wall times inside VulkanGpuSurface. The wait fell most during image acquisition. This does not isolate a particular driver or compositor defect. Rendered FPS cannot measure TV refresh or image quality.

Run `python3 chart.py` here with Matplotlib to regenerate [all 12 rows](display.csv) from 24 samples. The mailbox override was requested on X11. The actual driver mode was not queried. Rows marked * use an experimental indoor shader path outside the release. They cannot be attributed to the launcher. Each pair of experimental runs sat between two controls.

## Additional controls before ranking renderers

1. Use identical disposable world copies, fixed time, weather and routes. Record game and mod hashes, compositor, actual SDL driver from the client log, resolution, VSync and frame cap.
2. Repeat the historical 120 FPS OpenGL/X11 route first. Separately test uncapped OpenGL/X11, Vulkan/XWayland and Vulkan/Wayland in alternating order. Keep a native X11 session as a distinct control.
3. Run at least three balanced pairs per change with the same warm-up. Measure P1–P4 joins separately from 60 seconds of movement. Keep cold shader loads separate.
4. Repeat menu, resource pooling, terrain and cave scenes. Report per-run FPS, P95/P99, frames over 50 ms, acquisition wait and GPU load. Check water, light leaks, hotkeys and window closure. Keep raw samples and report variation before claiming a gain.
