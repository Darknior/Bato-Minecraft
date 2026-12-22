set -eu
g="$(cd "$(dirname "$0")/../../.." && pwd)"
tools="$(cd "$(dirname "$0")" && pwd)"
test ! -e out
c=$g/CouchcraftOmegaIris/src/main/java/dev/couchcraft
i=$g/Iris/common/src/main/java/net/irisshaders/iris
cp="$(find -H shared -name '*.jar' | paste -sd:):original/iris.jar:original/omega.jar:annotations.jar"
mkdir -p out/{cc,ir}
javac -proc:none --release 25 -cp "$cp" -d out/cc "$c/context/Couch.java" "$c/render/Compositor.java" "$c/render/CouchHud.java" "$c/render/CompactDebug.java" "$c/CouchConfig.java" "$c"/context/Iris*.java
javac -proc:none --release 25 -cp "$cp" -d out/ir "$i/pipeline/PipelineManager.java" "$i/uniforms/CapturedRenderingState.java" "$i/pipeline/WorldRenderPass.java" "$i"/vulkan/{VulkanPackResources,VulkanShaderBindings}.java
python3 "$tools/bundle.py"
