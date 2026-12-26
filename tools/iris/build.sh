#!/usr/bin/env bash
# Run in a fresh directory with original JARs, annotations and the client classpath.
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
repos=$(cd "$tools/../../.." && pwd)
sodium=${1:?Pass the Sodium source directory}
test ! -e out
test ! -e sodium-lab.jar
sha256sum -c <<'HASH'
86b1bc1c18d1ea41d2a752a35ec1f1b4bf2fc0f5c957fda5895ba1fcc247f51d  original/iris.jar
32a48281531d930e37901a7dda4bfa945f4ad92cbd3bd00308bfcc63a52809a1  shared/client.jar
HASH
mkdir -p out/{cc,ir}
loader=$(find -H shared -name 'fabric-loader*.jar' -print -quit)
unzip -p "$loader" 'META-INF/jars/mixinextras*.jar' >out/extras.jar
cp="$(find -H shared -name '*.jar' | paste -sd:):base/mods/sodium-fabric-0.9.4+mc26.4.jar:original/iris.jar:annotations.jar:out/extras.jar"
java -cp "$cp" "$tools/Widen.java"
cp="widened:$cp"
mapfile -t sources < <(find "$repos/CouchcraftOmegaIris/src/main/java" -name '*.java' | sort)
javac -proc:none --release 25 -cp "$cp" -d out/cc "${sources[@]}"
i="$repos/Iris/common/src/main/java/net/irisshaders/iris"
# The outer backend requires Loom access widening. Only replace its resource class.
sed '/^public .*class GlRenderBackend /,/public static class GlPackResources/{ /public static class GlPackResources/!d; }' "$i/opengl/GlRenderBackend.java" |
    sed '/public static class GlPackResources/i public class GlRenderBackend {' >out/GlRenderBackend.java
javac -proc:none --release 25 -cp "$cp" -d out/ir "$i"/{pipeline/{PipelineManager,WorldRenderPass,CustomTextureManager},uniforms/CapturedRenderingState,vulkan/{VulkanPackResources,VulkanShaderBindings,VulkanSamplerHeap},backend/SharedResources,opengl/GlShaderBindings}.java out/GlRenderBackend.java
mv out/ir/net/irisshaders/iris/opengl/GlRenderBackend.class out/
test -s 'out/ir/net/irisshaders/iris/opengl/GlRenderBackend$GlPackResources.class'
bash "$tools/../sodium/build.sh" "$sodium"
python3 "$tools/bundle.py" "$repos" "$sodium"
