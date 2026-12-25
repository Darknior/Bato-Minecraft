"""Stable Ports entry point. Recover interrupted updates before importing the menu."""
import fcntl
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FILES = ('menu.py', 'accounts.py', 'prism_display.py', 'launch.py', 'updates.py', 'first_run.py', 'hotkey.py',
         'install-lock.json', 'background.png', 'README.md', 'VERSION')
SHELL = 'Bato Minecraft.sh'


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)
    fd = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def recover(root):
    pending = root / 'backups/launcher/pending'
    if not pending.exists():
        return False
    saved = pending.read_text()
    if not saved.startswith('before-') or Path(saved).name != saved:
        raise ValueError('Invalid launcher backup')
    for name in FILES:
        source = pending.parent / saved / name
        if name == 'prism_display.py' and not source.exists():
            (root / name).unlink(missing_ok=True)
        else:
            replace(root / name, source.read_bytes())
    pending.unlink()
    return True


def install(root, payload):
    store = root / 'backups/launcher'
    store.mkdir(parents=True, exist_ok=True)
    backup = Path(tempfile.mkdtemp(prefix='before-', dir=store))
    for name in FILES:
        if name != 'prism_display.py' or (root / name).exists():
            replace(backup / name, (root / name).read_bytes())
    replace(store / 'pending', backup.name.encode())
    try:
        for name in FILES:
            replace(root / name, payload[name])
    except Exception:
        recover(root)
        raise


def main():
    os.chdir(ROOT)
    restarting = len(sys.argv) == 3 and sys.argv[1] == '--restart'
    if restarting:
        lock = os.fdopen(int(sys.argv[2]), 'a')
    else:
        lock = open('logs/session.lock', 'a')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return

    def restart():
        os.set_inheritable(lock.fileno(), True)
        os.execv(sys.executable, [sys.executable, '-B', '-E', '-s', str(ROOT / 'bootstrap.py'),
                                  '--restart', str(lock.fileno())])

    def ready():
        (ROOT / 'backups/launcher/pending').unlink(missing_ok=True)

    restored = not restarting and recover(ROOT)
    try:
        import menu
        menu.main(None if restarting or restored else restart, ready)
    except Exception:
        if recover(ROOT):
            import traceback
            traceback.print_exc()
            restart()
        raise


if __name__ == '__main__':
    main()
