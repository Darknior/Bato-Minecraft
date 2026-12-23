# Split-screen contributions

The optional [Enclosed views add-on](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/addons/enclosed-views) passed a local play test with Complementary Unbound 5.10.1. It reduces solar work separately for each enclosed camera. The original shader remains available. The add-on and its generated pack are version-specific and independent of standard launcher updates.

[Uncapped retest of all twelve stages](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/docs/uncapped) · Same world, 32 chunks, HIGH, VSync off. The candidate averaged 51.31 FPS on OpenGL through XWayland and 61.09 FPS on native Vulkan Wayland over 60 seconds with four moving players. Each figure is one sample. Differences include the display path.

> [!IMPORTANT]
> Historical measurements below describe the original display configuration. VSync-limited runs document frame pacing at a 60 Hz target. Do not rank Vulkan against OpenGL or infer native Wayland headroom from these runs. The 11 development steps used OpenGL. All 14 timeline and nine Iris comparison logs report SDL x11. See the [display audit and retest plan](display/README.md).

Local review branches for Minecraft 26.3. No upstream submission yet.
Couchcraft Omega targets the installed 0.2.0 release (46cffb8). Each branch
merges cleanly into local main (41dee20). The four branches also merged
together in a disposable checkout. Recheck upstream before submitting.

## Iris — isolate rendering state for local camera views

Iris `codex/couchcraft-views` (ffea550 on a396565). Select a pipeline
and captured rendering state per view so temporal effects do not reuse
another camera's history. Release the slot on disconnect. Review the
selectView/releaseView API with Iris maintainers first. Check single-view
behavior, repeated joins, dimension changes and resource reloads.

## Couchcraft — enable the multi-view Iris build

`codex/iris-compat-pr` (8692ece). Bind each player scope to its Iris
view, restore the previous view on exit and keep same-dimension guest
pipeline rebuilds local. Global reloads must still reach every view.
Depends on the Iris branch above when shaders are installed. Stock Iris
lacks the API. Agree on a compatible version guard before publishing.
Check two to four cameras facing the same direction, then rotate just one.
The lab cursor fix, login guard and measurement hooks stay out of this PR.

## Couchcraft — smooth local guest joins

`codex/coop-performance-pr` works independently of Iris.

1. 1cf4d81 divides Sodium terrain concurrency by the active view count,
   rounded to the nearest worker with a minimum of one. Park excess workers
   and wake them when a player leaves or the queue shuts down.
2. 21c108b limits initial chunk delivery on the integrated server. Only a
   recognized local guest gets a ramp, keyed by connection. The host,
   simulation distance, client options and shader quality are unchanged.

Start at min(8, target). Add four chunks after 550 ms with a smoothed
frame time up to 21 ms and server tick time up to 38 ms. Allow 950 ms at
34/48 ms and 1900 ms under heavier load. These are pressure indicators,
not CPU utilization measurements. Restore the target on the next tracking
update after 12 s or immediately if the requested distance changes.
Delivery and meshing can finish later. Vanilla computes the difference
between tracking areas. No renderer restart or per-profile distance option.

Run the standalone JoinDistanceTest with Java 25 from Couchcraft.

```sh
out=$(mktemp -d)
javac -proc:none --release 25 -d "$out" src/main/java/dev/couchcraft/context/JoinDistance.java src/test/java/dev/couchcraft/context/JoinDistanceTest.java
java -cp "$out" dev.couchcraft.context.JoinDistanceTest
```

For diagnosis only, set `-Dcouchcraft.traceJoins=true`. Inspect the
server tracking radius while guests join at rest. Test a departure during
the ramp, rejoin, respawn, portal travel and a manual distance change.
Review Sodium internal hooks on each upgrade. Shared terrain geometry is
deferred until the cost and ownership of invalidation are understood.

## Couchcraft — compact performance display

`codex/compact-f3-pr` (3c43ba7). Cycle compact, full and hidden debug
displays. Full debug defaults to the primary view. Enable debugPerPlayer
for each player's coordinates. Check F3 combinations and crosshairs.
Controller shortcuts belong to the Batocera launcher.

## Couchcraft — persist field of view per profile

`codex/profile-fov-pr` (5d9b14f). Reuse the vanilla slider in guest
scope, keeping host options intact. Verify two distinct values after
rejoining in reverse order and loading profiles without a saved value.

## Integration measurements

Tested on Batocera with the packaged overlays from CouchcraftOmegaIris
753217f, Sodium 0.9.4 and the lab Iris build. The virtual display ran
Vulkan at 1080p, 60 Hz with VSync and Complementary Unbound HIGH.
Automated joins were 18 seconds apart in copies of the same world.
The probe primed the Iris dimension to emulate menu entry. Players
were stationary. Counts below cover the first two seconds after each
join request. The baseline already includes worker budgeting and
scoped Iris reloads.

| Run | J2 FPS | J3 FPS | Longest frame over 18 s, J2 / J3 |
| --- | ---: | ---: | ---: |
| D1 fixed 32 | 16.5 | 22.5 | 462 / 221 ms |
| E1 staged | 27.0 | 29.5 | 179 / 112 ms |
| E2 staged, packaged | 33.5 | 35.5 | 158 / 120 ms |

J4 reached a death screen in these runs and is excluded from the FPS
comparison. Cache warmth and run order can affect these short samples.
No sustained performance improvement is assumed.

Both coop modes completed 1–2–3–4–3–2–1 at five-second intervals.
Worker limits were 10–5–3–3–3–5–10 per view. Visual Brilliance logged
a Vulkan end_of_frame fence warning at four views. Investigate separately.
The original render/simulation distances remained 32/32 with Iris and
32/12 with Visual Brilliance.

In a separate functional run (E3), a fresh J4 joined on a disposable
world copy. Server tracking progressed through 8, 12, 16, 20, 24, 28
and 32 chunks for all guests in approximately 6, 7 and 8 seconds
respectively. This measures the server radius, not completion of GPU work.

## Adaptive views follow-up

Local integration branch `codex/adaptive-views` in all three repositories.
Couchcraft e708843 and c383351 cover scheduling. Iris 10a1d5e and
ff96ea5 cover allocations. Couchcraft 7d0d1cf and Iris 3da1567 add
optional preparation. Keep these changes separate from the earlier
review branches pending hardware feedback.

Every 220 ms, use submissions and outstanding estimated CPU time to
distribute the worker pool. Give each view two workers when capacity
allows, otherwise at least one. Share Sodium's normal upload estimates
(time and bytes) before submitting work. The time estimate starts at up
to 8 ms for the group. Each view retains a minimum allowance, so this is
a soft budget. Blocking and immediate tasks still use Sodium's priority
rules. The solo path retains the original upload budget.

While choosing a profile, prepare one guest pipeline on the render thread
using the host dimension. Wait for connected guests to have players,
full tracking radius for 750 ms and quiet terrain queues for 660 ms.
Skip speculative work above 40 ms per frame or while host terrain is busy.
This is a readiness heuristic. A quick confirmation still allows normal
login without waiting. Shader creation itself remains synchronous.
A guest in another dimension may need another pipeline after joining.

The Vulkan binding plan stores alias indices per shader. It refreshes
texture handles every draw. Each world pass uses its own reusable
uniform table. No shared meshes, shadows or camera state.

### Batocera measurements

One automated 18 s interval per guest, 2.2 s in profile selection,
fresh J4 and identical disposable world copies, 1080p60 Vulkan HIGH.
JFR profile active in both runs. FPS covers six seconds after confirmation.
Slow frames and peak frame duration cover the full 18 s interval.

| Guest | Eselect FPS | Jadaptive FPS | Peak ms | Frames over 50 ms |
| --- | ---: | ---: | ---: | ---: |
| 2 | 43.5 | 42.7 | 156 → 82 | 3 → 5 |
| 3 | 32.8 | 31.8 | 139 → 65 | 6 → 14 |
| 4 | 27.8 | 28.5 | 104 → 79 | 8 → 9 |

The candidate prioritizes the worst stalls and accounts for queued work.
The submission-only prototype Iplan had better mean FPS in these runs.
Repeat while moving before drawing conclusions. Preparation took 57,
47 and 42 ms. Estimated cumulative JFR allocation samples fell from
54.86 to 51.17 GB across the whole run. GC pauses totaled 1.08 and
1.09 seconds respectively. This is allocation traffic, not resident RAM.

Rebuild Iris first, then apply the F3 overlays as described in tools/f3.
The native Ports launcher uses a single game directory. Use the update
menu to restore individual components from the local history. The tests
above include historical profiles that are no longer installed.

[Performance evidence and graphs](docs/benchmarks/README.md)

## Review addendum for Lab 0.3.0

| Earlier proposal | Evidence retained | Follow-up |
|---|---|---|
| Iris camera isolation and bindings | Resource lifetime tests, 32 sampler keys and 500 four-view lifecycles | See the uncapped minute-long measurements for stages 9–11 |
| Guest joins and terrain | OpenGL P4 join 5.86 → 34.83 and 42.69 FPS across cumulative builds | Repeat each change separately before attributing the gain |
| Compact HUD and profile FOV | Functional checks only | Confirm F3 and controller ownership on both session types |
| Adaptive scheduling | OpenGL walking 53.60 → 53.16 and 58.31 FPS | No sustained gain established |
| Menu scheduling | OpenGL with three inventories 55.7 → 113.3 FPS | Native Vulkan reached 175.5 FPS with three inventories. Recheck real combat and resize |
| Shared shadows | Earlier negative result remains archived | Keep separate from underground pass suppression |

Do not extrapolate the indoor display result to these older trials. The initial VSync captures, terrain reuse, entity culling and CPU policy experiments used different protocols. Runs without an actual SDL log are historical observations only. The new launcher and mod have independent review branches. Use tools/iris for the integrated build.

The playable extension is optional. Select the stock shader in Iris to restore the normal rendering path. The earlier failed shared-shadow experiment remains separate.
