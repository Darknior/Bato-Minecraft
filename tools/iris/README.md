# Rebuild the Lab 0.3.0 set

Place the three checkouts next to one another. Use Bato-Minecraft at v0.3.0, CouchcraftOmegaIris at lab-v0.3.0 and Iris at lab-v0.2.0. Use a fresh build directory outside the checkouts, JDK 27 targeting Java 25, Bash, patch, unzip and Python 3.

| Input | Contents |
| --- | --- |
| original/omega.jar | Upstream Couchcraft Omega 0.2.0 Fabric JAR |
| original/iris.jar | Upstream Iris 1.12.3 for Minecraft 26.3 |
| base/mods/sodium-fabric-0.9.4+mc26.3.jar | Original Fabric release |
| shared/ | Local client 26.3, libraries and Fabric Loader 0.20.1 JARs |
| annotations.jar | JetBrains annotations 26.0.2 |

Run `bash /path/to/Bato-Minecraft/tools/iris/build.sh /path/to/sodium-26.3-stable`. The scripts check the three input JARs and the Sodium source being patched. The build recompiles the changed classes and overlays them on the upstream releases. OpenGL uses the nested resource class only because the parent requires access widening. The Couchcraft lab.3 and Iris and Sodium lab.2 JARs under `out/` form the installable set. Never install extras.jar, intermediate files or duplicate versions. The Sodium build includes the upstream notices and [PolyForm Shield terms](https://polyformproject.org/licenses/shield/1.0.0/).

The launcher package contains no client files, shaders, game data or Java binaries. The installation lock pins the separately published JARs by SHA-256.

After the main build, run `bash /path/to/CouchcraftOmegaIris/addons/enclosed-views/build.sh` from the same directory to build the optional module separately. The optional [Enclosed views add-on](https://github.com/Darknior/CouchcraftOmegaIris/tree/lab-v0.3.0/addons/enclosed-views) passed a local play test with Complementary Unbound 5.10.1. It reduces solar work separately for each enclosed camera. The original shader remains available. The add-on and its generated pack are version-specific and independent of standard launcher updates.
