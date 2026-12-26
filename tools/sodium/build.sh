#!/bin/bash
set -euo pipefail
tools="$(cd "$(dirname "$0")" && pwd)"
src=${1:?Pass the Sodium 0.9.4 source tree}
task="$src/common/src/main/java/net/caffeinemc/mods/sodium/client/render/chunk/compile/tasks/ChunkBuilderMeshingTask.java"
jar=base/mods/sodium-fabric-0.9.4+mc26.4.jar
echo "bc0ba7ee823b83b141064d7cc6a6c4ad1c364675ca9004d0bfa39dcb3e1004ce  $jar" | sha256sum -c -
echo "0890e5b95775f5e11a822881f40f161c7bfc6a3950fe8bf0ffeb6bcada2e4b9a  $task" | sha256sum -c -
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
patch -o "$work/ChunkBuilderMeshingTask.java" "$task" < "$tools/terrain.patch"
cp="$(find -H shared -name '*.jar' | paste -sd:):$jar:annotations.jar"
javac -proc:none --release 25 -cp "$cp" -d "$work/classes" "$work/ChunkBuilderMeshingTask.java" "$tools/SharedTerrain.java"
test ! -e sodium-lab.jar
cp "$jar" sodium-lab.jar
jar uf sodium-lab.jar -C "$work/classes" .
