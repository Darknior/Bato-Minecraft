"""Build the portable launcher from a strict list, even after playing locally."""
from pathlib import Path
import base64
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
FILES = ('bootstrap.py', 'VERSION', 'menu.py', 'launch.py', 'updates.py', 'first_run.py', 'install-lock.json',
         'hotkey.py', 'java.template', 'background.png', 'README.md')


def package(destination):
    with zipfile.ZipFile(destination, 'x', zipfile.ZIP_DEFLATED) as archive:
        script = zipfile.ZipInfo('Bato Minecraft.sh')
        script.create_system = 3
        script.external_attr = 0o100755 << 16
        archive.writestr(script, (ROOT / script.filename).read_bytes())
        for name in FILES:
            entry = zipfile.ZipInfo('.bato-minecraft/' + name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            data = (ROOT / name).read_bytes()
            if name == 'menu.py':
                # Older launchers accept only the original file list.
                shots = tuple(base64.b64encode((ROOT / 'previews' / f'{i}.jpg').read_bytes())
                              for i in range(1, 6))
                data = data.replace(b'PREVIEWS = ()', b'PREVIEWS = ' + repr(shots).encode(), 1)
            archive.writestr(entry, data, zipfile.ZIP_DEFLATED)


if __name__ == '__main__':
    package(sys.argv[1] if len(sys.argv) > 1 else 'Bato-Minecraft-Ports.zip')
