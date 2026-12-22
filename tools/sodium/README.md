# Local terrain reuse experiment

Run build.sh with the unpacked Sodium source directory from the lab build workspace. The script pins the input JAR and task source. It produces a separate test JAR. Keep the unmodified upstream file for rollback.

Cache only nearby section meshes with identical serialized block, biome and light neighborhoods, face order, render options and integrated server scope across different client levels. Skip block entities, custom appenders and translucent meshes. Each upload owns fresh native memory. This saves CPU mesh construction on hits. GPU buffers and visibility decisions remain local.

Use -Domega.verifyMeshes=true for a dry run. This rebuilds every candidate and compares vertex data, face segments, sprites, visibility and flags. MESH logs are periodic samples. The 128 MiB eviction budget counts encoded inputs and vertices conservatively. JVM overhead, temporary storage and weak snapshot keys are separate. Limited to the tested lab mod set. Resource changes and third-party model extensions require more coverage before wider use.
