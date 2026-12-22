#!/bin/bash
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
i=$(cd "$tools/../../../Iris/common/src/main/java/net/irisshaders/iris" && pwd)
echo '8af70268ea75bc6dc113323ddb50aa5439b79e28e31a8a48dd07910feabf3ab3  live.jar' | sha256sum -c -
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp="$(find -H shared -name '*.jar' | paste -sd:):base/mods/sodium-fabric-0.9.4+mc26.3.jar:annotations.jar:live.jar"
# Compile-only signature matching Iris's Fabric access widener. Never package the stub.
javac -proc:none --release 25 -cp "$cp" -d "$work/stub" "$tools/BlockEntityRenderState.java"
javac -proc:none --release 25 -cp "$work/stub:$cp" -d "$work/out" "$i"/{pipeline/PipelineManager,uniforms/SystemTimeUniforms,shadows/ShadowRenderer,shadows/TerrainShadows,uniforms/CapturedRenderingState}.java
test ! -e iris-shadow.jar
cp live.jar iris-shadow.jar
jar uf iris-shadow.jar -C "$work/out" .
