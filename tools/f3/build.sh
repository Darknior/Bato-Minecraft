set -eu
c=$1/src/main/java/dev/couchcraft
tools=$(cd "$(dirname "$0")" && pwd)
cp="$(find -H shared -name '*.jar' | paste -sd:):original/omega.jar:extras.jar"
unzip -p "$(find -H shared -name 'fabric-loader*.jar'|head -1)" 'META-INF/jars/mixinextras*.jar' >extras.jar
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
sources=(
    CouchConfig render/{CouchHud,CompactDebug} gui/CouchScreen profile/{Profile,Profiles}
    context/{GuestPreparation,ViewWork,IrisRebuild,JoinDistance,JoinLoad}
    mixin/{KeyboardHandler,DebugScreenOverlay,DebugCrosshair,ProfileFov}Mixin
    mixin/{LevelExtractor,IrisViewReload,SodiumBuilder,SodiumQueue,SodiumUpload,ViewCount}Mixin
    mixin/{GuestTracking,GuestPreparation,JoinFrame}Mixin
)
sources=("${sources[@]/#/$c/}")
javac -proc:none --release 25 -cp "$cp" -d "$out/classes" "${sources[@]/%/.java}"
sed '/import dev.couchcraft.CouchConfig;/d;s/CouchConfig.get().compactDebug/true/' "$c/mixin/KeyboardHandlerMixin.java" >KeyboardHandlerMixin.java
javac -proc:none --release 25 -cp "$cp:$out/classes" -d "$out/solo" KeyboardHandlerMixin.java "$tools/SoloHudMixin.java"
python3 "$tools/package_f3.py" "$1/src/main/resources" "$out"
