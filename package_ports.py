"""Build the portable launcher from a strict list, even after playing locally."""
from pathlib import Path
import base64
import re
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
                # Older updaters install menu.py but skip the outer shell script.
                data = data.replace(b"PORT_ENTRY = b''", b"PORT_ENTRY = " + repr(
                    (ROOT / 'Bato Minecraft.sh').read_bytes()).encode(), 1)
                # Older launchers accept only the original file list.
                languages = {f.stem: f.read_bytes() for f in sorted((ROOT / 'langues').glob('*.json'))
                             if re.fullmatch(r'[a-z]{2,3}(?:_[A-Za-z0-9]{2,4})*', f.stem)}
                helpers = {n: (ROOT / n).read_bytes() for n in ('pack_manager.py', 'accounts.py', 'prism_display.py', 'prism_setup.py', 'runtimes.py',
                    'ui/__init__.py', 'ui/controls.py', 'ui/scenery.py', 'ui/media.py', 'ui/assets/Bato-Alpine.zip')}
                from updates import GIVRE_SOURCE
                helpers[GIVRE_SOURCE] = (ROOT / GIVRE_SOURCE).read_bytes()
                helpers.update({f"ui/previews/{key}.jpg": (ROOT / "ui/previews" / f"{key}.jpg").read_bytes() for key in ("R1","R2","R3")})
                data = data.replace(b'BUNDLED_HELPERS = {}', b'BUNDLED_HELPERS = ' + repr(helpers).encode(), 1)
                data = data.replace(b'BUNDLED_LANGUAGES = {}',
                                    b'BUNDLED_LANGUAGES = ' + repr(languages).encode(), 1)
                title = base64.b64encode((ROOT / 'ui/assets/title.png').read_bytes())
                data = data.replace(b"TITLE_PNG = b''", b"TITLE_PNG = " + repr(title).encode(), 1)
                shots = tuple(base64.b64encode((ROOT / 'ui/previews' / f'{i}.jpg').read_bytes())
                              for i in range(1, 7))
                data = data.replace(b'PREVIEWS = ()', b'PREVIEWS = ' + repr(shots).encode(), 1)
            archive.writestr(entry, data, zipfile.ZIP_DEFLATED)


if __name__ == '__main__':
    package(sys.argv[1] if len(sys.argv) > 1 else 'Bato-Minecraft-Ports.zip')
