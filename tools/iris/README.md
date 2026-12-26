# Rebuild the Minecraft 26.4.1 test set

Use sibling checkouts of Bato-Minecraft and CouchcraftOmegaIris on `feature/minecraft-26.4.1`, Iris on `port/26.4.1` and Sodium at `mc26.4-0.9.4`. Start in an empty build directory with a JDK targeting Java 25, Bash, patch, unzip and Python 3.

| Input | Contents |
| --- | --- |
| original/iris.jar | Upstream Iris 1.12.5 for 26.4.1 |
| base/mods/sodium-fabric-0.9.4+mc26.4.jar | Official Fabric build |
| shared/client.jar | Minecraft 26.4.1 client from your installation |
| shared/lib/ | Client libraries, Fabric Loader 0.20.1, Mixin and ASM |
| annotations.jar | JetBrains annotations |

Run `bash /path/to/Bato-Minecraft/tools/iris/build.sh /path/to/sodium`. The scripts verify the client, upstream mod archives and Sodium input source. Widen.java exposes three GL classes to the compiler following the Iris access rules. The temporary client classes stay outside the mod archives.

Install only the three lab JARs under `out/`. Compare their SHA-256 digests with install-lock.json before staging them in the TEST launcher's packages directory. The optional enclosed views module builds separately with `bash /path/to/CouchcraftOmegaIris/addons/enclosed-views/build.sh`. Keep the upstream notices and [Sodium terms](https://polyformproject.org/licenses/shield/1.0.0/).
