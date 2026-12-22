set -eu
c=$1/src/main/java/dev/couchcraft
tools=$(cd "$(dirname "$0")" && pwd)
cp="$(find -H shared -name '*.jar' | paste -sd:):original/omega.jar:extras.jar"
unzip -p "$(find -H shared -name 'fabric-loader*.jar'|head -1)" 'META-INF/jars/mixinextras*.jar' >extras.jar
mkdir -p classes solo
javac -proc:none --release 25 -cp "$cp" -d classes "$c"/{CouchConfig,render/CouchHud,render/CompactDebug,gui/CouchScreen,mixin/KeyboardHandlerMixin,mixin/DebugScreenOverlayMixin,mixin/DebugCrosshairMixin,mixin/ProfileFovMixin,profile/Profile,profile/Profiles,context/ViewWork,mixin/LevelExtractorMixin,mixin/IrisViewReloadMixin,mixin/SodiumBuilderMixin,mixin/SodiumQueueMixin,mixin/ViewCountMixin}.java
sed '/import dev.couchcraft.CouchConfig;/d;s/CouchConfig.get().compactDebug/true/' "$c/mixin/KeyboardHandlerMixin.java" >KeyboardHandlerMixin.java
javac -proc:none --release 25 -cp "$cp:classes" -d solo KeyboardHandlerMixin.java "$tools/SoloHudMixin.java"
python3 "$tools/package_f3.py" "$1/src/main/resources"
