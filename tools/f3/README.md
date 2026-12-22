# Single-profile Omega overlay

After building the pair in [tools/iris](../iris/README.md), run `bash /path/to/tools/f3/build.sh /path/to/CouchcraftOmegaIris` from the same directory. This adds the UI, profile FOV, progressive joins and adaptive scheduling to omega.jar and writes a single versioned JAR. Use this file with the matching Iris build.

F3 cycles through the compact overlay, full debug and no overlay. The full view defaults to player one. Per-player debug and each guest’s FOV are stored under game/config. Controller shortcuts are handled by hotkey.py.
