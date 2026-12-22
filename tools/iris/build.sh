#!/usr/bin/env bash
# Run in a fresh directory with original JARs, annotations and the client classpath.
set -euo pipefail
tools=$(cd "$(dirname "$0")" && pwd)
repos=$(cd "$tools/../../.." && pwd)
sodium=${1:?Pass the Sodium source directory}
test ! -e out
test ! -e sodium-lab.jar
sha256sum -c <<'HASH'
68048ba2956269f876e6df09e698eb292aca2199317a080157719a5056e64508  original/omega.jar
b05f37e8820296bdfcedd79951bc2ed47703289a9c6752d41ec2b533423b15b9  original/iris.jar
HASH
mkdir -p out/{cc,ir}
loader=$(find -H shared -name 'fabric-loader*.jar' -print -quit)
unzip -p "$loader" 'META-INF/jars/mixinextras*.jar' >out/extras.jar
cp="$(find -H shared -name '*.jar' | paste -sd:):original/omega.jar:base/mods/sodium-fabric-0.9.4+mc26.3.jar:original/iris.jar:annotations.jar:out/extras.jar"
sources=()
while IFS= read -r src; do sources+=("$repos/$src"); done <"$tools/sources.txt"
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
