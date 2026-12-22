#!/bin/bash
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
exec 9>>logs/session.lock
flock -n 9 || { echo "Quit Minecraft Lab first"; exit 1; }
if pgrep -x java >/dev/null; then echo "Java active"; exit 1; fi
sodium=iris-coop/mods/sodium-fabric-0.9.4+mc26.3.jar
iris=iris-coop/mods/iris.jar
(cd "$here" && sha256sum -c SHA256SUMS)
for mod in "$sodium" "$iris"; do
  test -f "$mod" && test ! -L "$mod" || exit 1
  cmp -s "$mod" "$here/original/${mod##*/}" || cmp -s "$mod" "$here/candidate/${mod##*/}" || exit 1
done
case ${1:-} in
  original) s=original; i=original ;;
  geometry) s=candidate; i=original ;;
  shadows) s=candidate; i=candidate ;;
  *) echo "Use original, geometry or shadows"; exit 2 ;;
esac
install_one() {
  local src="$here/$1/${2##*/}" file="$2" tmp
  if cmp -s "$file" "$src"; then return; fi
  tmp=$(mktemp "$file.XXXXXX")
  cp -p "$src" "$tmp"
  cmp "$src" "$tmp"
  mv -f "$tmp" "$file"
}
install_one "$s" "$sodium"
install_one "$i" "$iris"
sha256sum "$sodium" "$iris"
