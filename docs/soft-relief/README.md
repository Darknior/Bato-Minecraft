# Local soft relief for Ultra Realistic

[Launcher guide](../../README.md#graphics-on-first-launch) · [Published 0.6.2 notes](../0.6.2/README.md)

Launcher 0.6.3 recognises an existing local setup for three floor materials. Select **Graphics presets → Ultra Realistic** and choose Balanced or Max. Mini and the other presets keep their existing rendering paths.

| Tier | Required local layer in game/resourcepacks |
| --- | --- |
| Balanced · 128× | `Bato-Relief-128.zip` |
| Max · 256× | `Bato-Relief-256.zip` |

Both tiers also require their usual HD pack, Physics Pro and the local shader `game/shaderpacks/Bato-Relief.zip`. These private assets are not included. The launcher generates no height maps and does not download the relief files.

If a relief file is missing, the usual Derivative or Derivative Pro selection applies. If the matching layer fails the pinned SHA-256 check with the shader present, the launcher stops before applying the profile. Move that layer out of the resource pack folder and reapply the preset to use the standard shader.

## Close-up reference

These existing single-player captures show the Balanced profile on an isolated test installation with an eight-chunk view distance. They illustrate the local files, not a default installation. Click a picture for the original resolution.

| Bricks | Cobblestone | Paving slabs |
| --- | --- | --- |
| [![Brick joints](v1J-briques.png)](v1J-briques.png) | [![Cobblestone](v1J-galets.png)](v1J-galets.png) | [![Paving slab edges](v1J-paves.png)](v1J-paves.png) |

The shader uses parallax shadows, depth 0.2 and 150 samples with depth of field disabled. A slight step can remain at slab intersections at grazing angles. The launcher selects one matching layer above Givre & Village. Its shader settings live in a separate sidecar file, leaving standard Derivative settings intact.

## Launcher changes

Fabric checks reuse each top-level manifest within an inventory scan. Only archives declaring nested JARs need to be reopened for those dependencies. The menu keeps its text and button surface caches local to each scene. The launcher also skips rebuilding Derivative Pro when the local relief shader is selected.

Offline tests cover missing and mismatched layers, resolution selection, standard fallback, Wayland selection, Fabric version rules and manifest reads. No new hardware performance measurements were taken.
