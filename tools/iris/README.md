# Rebuild the Minecraft 26.4.1 test set

Use sibling checkouts of Bato-Minecraft on `release-060` and CouchcraftOmegaIris on `coop-264-avatars`, Iris on `port/26.4.1` and Sodium at `mc26.4-0.9.4`. Start in an empty build directory with a JDK targeting Java 25, Bash, patch, unzip and Python 3.

| Input | Contents |
| --- | --- |
| original/iris.jar | Upstream Iris 1.12.5 for 26.4.1 |
| base/mods/sodium-fabric-0.9.4+mc26.4.jar | Official Fabric build |
| shared/client.jar | Minecraft 26.4.1 client from your installation |
| shared/lib/ | Client libraries, Fabric Loader 0.20.1, Mixin and ASM |
| annotations.jar | JetBrains annotations |

Run `bash /path/to/Bato-Minecraft/tools/iris/build.sh /path/to/sodium`. The scripts verify the client, upstream mod archives and Sodium input source. Widen.java exposes three GL classes to the compiler following the Iris access rules. The temporary client classes stay outside the mod archives.

The stable installer fetches the three JARs from the Bato-Minecraft v0.6.0 release. To reproduce them locally, compare the outputs under `out/` with the digests in install-lock.json.
