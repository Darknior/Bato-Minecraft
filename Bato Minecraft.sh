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
