"""Validate and stage pinned Java and Prism releases for the pack manager."""
import hashlib
import io
import os
from pathlib import Path
import re
import tarfile
import tempfile


def folder(key, root, home):
    return home/'versions' if key == 'prism' else root/'runtime/java/versions'


def active(base):
    try:
        version = (base/'selected').read_text().strip()
    except FileNotFoundError:
        return None
    if not re.fullmatch(r'\d+(?:\.\d+){1,4}',version):
        raise ValueError('Invalid runtime version')
    return version


def java(root):
    base = root/'runtime/java/versions'
    version = active(base)
    return base/version if version else root/'runtime/java/current'


def prism(home, default_digest):
    base = home/'versions'
    version = active(base)
    if not version:
        return home/'Prism.AppImage', default_digest
    path = base/version
    if path.resolve() != path or path.stat().st_mode & 0o077:
        raise ValueError('Unsafe runtime path')
    return path/'Prism.AppImage', (path/'sha256').read_text().strip()


def java_version(path):
    return re.search(r'JAVA_VERSION="([^"]+)', (path/'release').read_text())[1]


def activate(item, root, home, fetch, atomic):
    key, v = item['key'], item['version']
    base = folder(key,root,home)
    if key == 'prism' and (not (home/'Prism.AppImage').is_file() or home.resolve()!=home
                          or home.stat().st_uid!=os.getuid() or home.stat().st_mode & 0o077):
        raise ValueError('Unsafe Prism directory')
    if not re.fullmatch(r'\d+(?:\.\d+){1,4}',v) or base.is_symlink():
        raise ValueError('Invalid runtime path')
    base.mkdir(mode=0o700,parents=True,exist_ok=True)
    target = base/v
    if not item.get('local'):
        raw = fetch(item['url'], 200*1024**2, 90)
        if hashlib.sha256(raw).hexdigest()!=item['digest']:
            raise ValueError('SHA-256')
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            work = Path(tmp)/'stage'
            if key=='prism':
                work.mkdir(mode=0o700)
                app=work/'Prism.AppImage'
                if not raw.startswith(b'\x7fELF') or raw[8:11]!=b'AI\x02':
                    raise ValueError('Invalid AppImage')
                app.write_bytes(raw)
                app.chmod(0o700)
            else:
                with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as archive:
                    archive.extractall(tmp,filter='data')
                work, = Path(tmp).iterdir()
                if not work.is_dir() or work.is_symlink() or java_version(work)!=v or not os.access(work/'bin/java',os.X_OK):
                    raise ValueError('Java incomplet')
            (work/'sha256').write_text(item['digest'])
            work.rename(target)
    if key == 'prism':
        app = target/'Prism.AppImage'
        if app.is_symlink() or not os.access(app, os.X_OK) or hashlib.sha256(app.read_bytes()).hexdigest() != item['digest']:
            raise ValueError('Prism checksum')
    elif java_version(target) != v or not os.access(target/'bin/java', os.X_OK):
        raise ValueError('Java incomplet')
    atomic(base/'selected', v.encode())
