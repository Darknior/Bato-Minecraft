# Ultra Realistic for Minecraft Java 26.3

![Village and lake rendered with Patrix and Derivative](../ui/previews/6.jpg)

Choose **Graphics presets → Ultra Realistic** and confirm before launching the game. Allow time for the first download. The launcher checks the pinned files by SHA-256 and caches them for later use. The Updates page groups these components under one entry and shows their local status.

## What changes in 0.5.1

* Minecraft renders the terrain at **32 native chunks** with simulation at **12**. The first five profiles keep their distances. The experimental distant terrain renderer and its database are no longer used.
* Patrix uses [EMF 3.3.17](https://modrinth.com/mod/entity-model-features/version/UUP6jAsn) for complete animal models and ETF for texture variants. Only the glass pane fix from Continuity is selected.
* Derivative uses normal maps, lower bloom and reduced exposure. Specular maps and parallax stay off to avoid bright red artifacts.
* The public Physics Mod is the default. Owners of Physics Pro can place the verified Fabric build at `visuals/physics-mod-pro-v190b-fabric-mc-26.3.jar` before applying this preset. Bato generates `Derivative-Pro.zip` locally for Ocean V3. The original shader stays intact. CouchcraftOmegaIris Lab 0.4.4 suppresses ocean physics with the unmodified Derivative pack to keep water visible.
* On Wayland, Derivative can use native OpenGL. The preset preserves your selected graphics backend. The first five captures use Vulkan. Ultra uses the local Complementary cave variant. Ultra Realistic uses OpenGL and the optional Pro build.

Choose another profile to unload the managed mods. No game files, third-party packs or Physics Pro binaries ship in the launcher ZIP.

## Components

- [Patrix 32×](https://www.curseforge.com/minecraft/texture-packs/patrix-32x/files/9400829) and [Derivative 26.5](https://www.curseforge.com/minecraft/shaders/derivative-remastered/files/10283166)
- [Continuity 3.0.1](https://modrinth.com/mod/continuity/version/Jt2sCWTQ), [Lithium 0.26.6](https://modrinth.com/mod/lithium/version/W9og9eYF) and [Physics Mod 3.2.8](https://modrinth.com/mod/physicsmod/version/jTBmURC6) (public edition)

- [ETF 7.2.11](https://modrinth.com/mod/entitytexturefeatures/version/Zr5HBjAL)

## Reproduce the six previews

Use a disposable copy of the village save in the Overworld, seed `8617240589667383073`. Buildings and player edits depend on the save. Use spectator mode, 1920 × 1080, FOV 75°, hidden HUD and clear daylight. Run these commands on the copy, once per capture.

```text
/gamemode spectator
/gamerule minecraft:advance_time false
/time set 8000
/weather clear
/tp @s 625.5 93 790.5 -25 19
/kill @e[tag=batoPreview]
/summon minecraft:bee 632.2 90.5 796.2 {NoAI:1b,NoGravity:1b,Silent:1b,PersistenceRequired:1b,Tags:["batoPreview"]}
```

Yaw is −25° and pitch is +19°. Wait for terrain and shaders to settle before capturing. Clouds, water and foliage can move between frames.

[Compare all six profiles](interface/README.md#six-graphics-presets)
