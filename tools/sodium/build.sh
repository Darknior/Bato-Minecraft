#!/bin/bash
set -euo pipefail
tools="$(cd "$(dirname "$0")" && pwd)"
src=${1:?Pass the Sodium 0.9.4 source tree}
task="$src/common/src/main/java/net/caffeinemc/mods/sodium/client/render/chunk/compile/tasks/ChunkBuilderMeshingTask.java"
jar=base/mods/sodium-fabric-0.9.4+mc26.3.jar
echo "eaabe835d00c45d27fecdaeb41f4a1d8b2152882619f8732b0f4a8c79667462f  $jar" | sha256sum -c -
echo "6884c304f4d8cbc7e0f6bd3b29002484e9e43180658296b66fb975b99ec272b7  $task" | sha256sum -c -
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
patch -o "$work/ChunkBuilderMeshingTask.java" "$task" < "$tools/terrain.patch"
cp="$(find -H shared -name '*.jar' | paste -sd:):$jar:annotations.jar"
javac -proc:none --release 25 -cp "$cp" -d "$work/classes" "$work/ChunkBuilderMeshingTask.java" "$tools/SharedTerrain.java"
test ! -e sodium-lab.jar
cp "$jar" sodium-lab.jar
jar uf sodium-lab.jar -C "$work/classes" .
