"""Optional, explicitly selected launcher runtimes. Never part of the automatic module catalog."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tarfile
import tempfile

NAMES = {'prism':'Prism Launcher', 'java':'Java · Temurin'}
SOURCES = {'prism':'PrismLauncher/PrismLauncher', 'java':'adoptium/temurin25-binaries'}
PRISM = '12.0.0'
JAVA = '25.0.5.1'
UNTESTED = 'Version non testée avec cette configuration'
MISSING = 'Ajoutez un compte pour installer Prism'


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


def prism_version(home):
    return (active(home/'versions') or PRISM) if (home/'Prism.AppImage').is_file() else '0'


def java_version(path):
    return re.search(r'JAVA_VERSION="([^"]+)', (path/'release').read_text())[1]


def releases(key, fetch):
    repo = SOURCES[key]
    result = []
    for rel in json.loads(fetch(f'https://api.github.com/repos/{repo}/releases?per_page=12', 12*1024**2, 15)):
        if rel['draft'] or rel['prerelease']:
            continue
        tag = rel['tag_name']
        if key == 'java':
            match = re.fullmatch(r'jdk-(25(?:\.\d+){1,4})\+(\d+)',tag)
            if not match: continue
            version, build = match.groups()
            name = f'OpenJDK25U-jre_x64_linux_hotspot_{version}_{build}.tar.gz'
        else:
            if not re.fullmatch(r'\d+\.\d+\.\d+',tag): continue
            version, name = tag, 'PrismLauncher-Linux-x86_64.AppImage'
        for asset in rel['assets']:
            digest = asset.get('digest') or ''
            if asset['name'] != name or not re.fullmatch('sha256:[0-9a-f]{64}', digest):
                continue
            url = f'https://github.com/{repo}/releases/download/{tag.replace("+","%2B")}/{name}'
            if url != asset['browser_download_url']: continue
            result.append(dict(key=key, version=version, tag=tag, digest=digest[7:], url=url))
    return result


def choices(key, root, home, fetch):
    if key == 'prism' and prism_version(home) == '0':
        raise ValueError(MISSING)
    base = folder(key, root, home)
    original = PRISM if key=='prism' else java_version(root/'runtime/java/current')
    options = {original:dict(key=key,version=original,local=True,original=True)}
    for entry in base.glob('*/sha256'):
        v = entry.parent.name
        if re.fullmatch(r'\d+(?:\.\d+){1,4}',v):
            options[v] = dict(key=key,version=v,local=True)
    try:
        for item in releases(key,fetch):
            options.setdefault(item['version'],item)
    except (OSError,ValueError,RuntimeError,KeyError):
        return list(options.values()), True
    return sorted(options.values(),key=lambda i:tuple(map(int,i['version'].split('.'))),reverse=True),False


def inspect(item, mc, required_java, current_java):
    key, v = item['key'], item['version']
    if key == 'java' and int(v.split('.')[0]) < required_java:
        raise ValueError('Java ' + str(required_java) + ' requis')
    tested = (key == 'prism' and v == PRISM and current_java == JAVA or key == 'java' and v == JAVA) and (mc == '26.3' or (key == 'java' and mc == '26.4.1'))
    return item, None, [] if tested else [UNTESTED]


def activate(item, root, home, fetch, atomic, default_digest):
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
    original = item.get('original')
    if key=='prism':
        app = (home if original else target)/'Prism.AppImage'
        digest = default_digest if original else (target/'sha256').read_text().strip()
        if app.is_symlink() or not os.access(app, os.X_OK) or hashlib.sha256(app.read_bytes()).hexdigest()!=digest:
            raise ValueError('Prism checksum')
    else:
        path = root/'runtime/java/current' if original else target
        if java_version(path)!=v or not os.access(path/'bin/java',os.X_OK):
            raise ValueError('Java incomplet')
    if original:
        (base/'selected').unlink(missing_ok=True)
    else:
        atomic(base/'selected',v.encode())


def status(versions, installed):
    def number(v):
        return tuple(map(int,v.split('.')))
    latest = max((item['version'] for item in versions),key=number)
    if number(latest)>number(installed):
        return '→ '+latest+' · à vérifier'
    return 'À jour · Manuel uniquement'
