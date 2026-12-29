#!/usr/bin/env bash
# Install the launcher only. Minecraft is downloaded from Mojang on first use.
set -euo pipefail

install_bato_minecraft() (
    local ports=/userdata/roms/ports
    local url=https://github.com/Darknior/Bato-Minecraft/releases/download/v0.6.1/Bato-Minecraft-0.6.1.zip
    local sha256=3f3511c0efa3565bda4febb60735576b0ca90cab70263d458ccb2650f12bfeeb
    local dir="$ports/Bato Minecraft" legacy="$ports/.bato-minecraft" launcher="$ports/Bato Minecraft.sh"
    local path tmp
    [[ -d "$ports" && -w "$ports" && $(uname -m) == x86_64 ]] || {
        echo 'A writable Batocera x86-64 Ports directory is required.' >&2
        exit 1
    }
    tmp=$(mktemp -d "$ports/.bato-install.XXXXXXXX")
    trap 'rm -rf -- "$tmp"' EXIT
    cat > "$tmp/entry" <<'LAUNCHER'
#!/bin/sh
set -eu
cd "$(dirname "$0")"
if [ -f .bato-minecraft/bootstrap.py ] && [ ! -L .bato-minecraft ]; then
    # Move only between launches, never while the game holds its session lock.
    /usr/bin/python3 -I - <<'PY'
import fcntl
import os
from pathlib import Path
import subprocess
import tempfile

old = Path.cwd() / '.bato-minecraft'
new = old.with_name('Bato Minecraft')
if new.exists() or new.is_symlink():
    raise SystemExit('Both Bato Minecraft folders exist. No migration performed.')
(old / 'logs').mkdir(exist_ok=True)
with (old / 'logs/session.lock').open('a') as lock:
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit('Close Bato Minecraft before migration.')
    subprocess.run(['mv', '-Tn', str(old), str(new)], check=True)
    if old.exists():
        raise SystemExit('Migration cancelled. Destination already exists.')
    # Prism stores absolute links outside the game folder. Only retarget ours.
    prism = Path('/userdata/system/configs/bato-minecraft/prism')
    changed = []
    def relink(link, target):
        with tempfile.TemporaryDirectory(dir=link.parent) as tmp:
            fresh = Path(tmp) / 'link'
            fresh.symlink_to(target)
            os.replace(fresh, link)
    try:
        for home in [prism, *(prism/'profiles').glob('slot-*')]:
            for rel, target in [('bridge.py', 'accounts.py'), ('instances/Bato-Minecraft/minecraft', 'game')]:
                link = home / rel
                if link.is_symlink() and link.readlink() == old / target:
                    relink(link, new / target)
                    changed.append((link, target))
    except OSError:
        new.rename(old)
        for link, target in changed:
            relink(link, old / target)
        raise
PY
fi
if [ -f 'Bato Minecraft/bootstrap.py' ]; then
    cd 'Bato Minecraft'
elif [ -f .bato-minecraft/bootstrap.py ]; then
    cd .bato-minecraft
fi
if [ "${1:-}" = --migrate-only ]; then exit 0; fi
mkdir -p logs home/tmp
exec /usr/bin/python3 -B -E -s ./bootstrap.py >>logs/launcher.log 2>&1
LAUNCHER
    chmod 755 "$tmp/entry"
    if [[ -d "$legacy" && ! -L "$legacy" && -f "$legacy/bootstrap.py" && -f "$legacy/menu.py" &&
          ! -e "$dir" && ! -L "$dir" && -f "$launcher" && ! -L "$launcher" ]] &&
       { cmp -s "$tmp/entry" "$launcher" || [[ $(sha256sum "$launcher") == ac965bee9d99a0c67600d51a54e48d49b9bd6c92cbd8d0da5ab8c8726f1073ac\ * ]]; }; then
        mv -T "$tmp/entry" "$launcher"
        /bin/sh "$launcher" --migrate-only
        echo "Migrated to $dir. Game version unchanged."
        exit 0
    fi
    for path in "$launcher" "$dir" "$legacy"; do
        if [[ -e "$path" || -L "$path" ]]; then
            echo "Already present: $path. Existing installation left untouched." >&2
            exit 1
        fi
    done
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
    mv -T "$tmp/entry" "$tmp/Bato Minecraft.sh"
    mv -Tn "$tmp/.bato-minecraft" "$dir"
    [[ ! -d "$tmp/.bato-minecraft" ]] || exit 1
    if ! mv -Tn "$tmp/Bato Minecraft.sh" "$launcher" || [[ -e "$tmp/Bato Minecraft.sh" ]]; then
        mv -T "$dir" "$tmp/.bato-minecraft"
        exit 1
    fi
    echo 'Refresh the game lists in EmulationStation, then open Ports > Bato Minecraft.'
)
install_bato_minecraft
