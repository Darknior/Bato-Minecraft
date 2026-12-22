# Split-screen contributions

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
