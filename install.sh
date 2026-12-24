#!/usr/bin/env bash
# Install the launcher only. Minecraft is downloaded from Mojang on first use.
set -euo pipefail

install_bato_minecraft() (
    local ports=/userdata/roms/ports
    local url=https://github.com/Darknior/Bato-Minecraft/releases/download/v0.3.1/Bato-Minecraft-0.3.1.zip
    local sha256=1b2856b6f04cc4cfa4ce3ccfc4b6393a49da9219a6eb2749b7882b20777043ad
    local dir="$ports/.bato-minecraft" launcher="$ports/Bato Minecraft.sh"
    local path tmp
    [[ -d "$ports" && -w "$ports" && $(uname -m) == x86_64 ]] || {
        echo 'A writable Batocera x86-64 Ports directory is required.' >&2
        exit 1
    }
    for path in "$launcher" "$dir" "$ports/Bato Minecraft"; do
        if [[ -e "$path" || -L "$path" ]]; then
            echo "Already present: $path. Existing installation left untouched." >&2
            exit 1
        fi
    done
    tmp=$(mktemp -d "$ports/.bato-install.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    curl -fsSL --retry 2 --connect-timeout 15 --max-time 180 \
        --proto '=https' --proto-redir '=https' "$url" -o "$tmp/launcher.zip"
    python3 -I - "$tmp" "$sha256" <<'PY'
import hashlib
from pathlib import Path
import sys
import zipfile

root = Path(sys.argv[1])
archive = root / 'launcher.zip'
if hashlib.sha256(archive.read_bytes()).hexdigest() != sys.argv[2]:
    sys.exit('Launcher checksum mismatch.')
folder = '.bato-minecraft'
entries = {'Bato Minecraft.sh'} | {folder + '/' + name for name in (
    'bootstrap.py', 'VERSION', 'menu.py', 'launch.py', 'hotkey.py', 'first_run.py', 'updates.py',
    'install-lock.json', 'background.png', 'java.template', 'README.md')}
with zipfile.ZipFile(archive) as z:
    if set(z.namelist()) != entries or len(z.namelist()) != len(entries):
        sys.exit('Unexpected launcher contents.')
    (root / folder).mkdir()
    for name in entries:
        (root / name).write_bytes(z.read(name))
PY
    chmod 755 "$tmp/Bato Minecraft.sh"
    mv -Tn "$tmp/.bato-minecraft" "$dir"
    [[ ! -d "$tmp/.bato-minecraft" ]] || exit 1
    if ! mv -Tn "$tmp/Bato Minecraft.sh" "$launcher" || [[ -e "$tmp/Bato Minecraft.sh" ]]; then
        mv -T "$dir" "$tmp/.bato-minecraft"
        exit 1
    fi
    echo 'Refresh the game lists in EmulationStation, then open Ports > Bato Minecraft.'
)
install_bato_minecraft
