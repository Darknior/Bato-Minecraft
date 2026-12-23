"""Overlay only compiled changes on the matching Fabric releases."""
from pathlib import Path
import json
import sys
import zipfile

repos, sodium = map(Path, sys.argv[1:])
resources = repos / 'CouchcraftOmegaIris/src/main/resources'


def files(root, pattern):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob(pattern) if p.is_file()}


def build(source, name, version, changes, repo):
    with zipfile.ZipFile(source) as jar:
        content = {key: jar.read(key) for key in jar.namelist()}
    content.update(changes)
    meta = json.loads(content['fabric.mod.json'])
    meta['version'] = version
    meta.setdefault('contact', {})['sources'] = 'https://github.com/Darknior/' + repo
    if name == 'couchcraft-omega':
        meta['name'] = 'CouchcraftOmegaIris'
        meta.pop('breaks', None)
    if name == 'sodium-fabric':
        meta['name'] = 'Sodium (Bato Minecraft terrain patch)'
    content['fabric.mod.json'] = json.dumps(meta, indent=2).encode()
    filename = name + '-' + version.replace('+', '_') + '.jar'
    with zipfile.ZipFile(Path('out') / filename, 'x') as out:
        for key in sorted(content):
            out.writestr(zipfile.ZipInfo(key), content[key], zipfile.ZIP_DEFLATED)


cc = files(Path('out/cc'), '*.class')
for resource in ('couchcraft.mixins.json', 'assets/couchcraft/lang/fr_fr.json'):
    cc[resource] = (resources / resource).read_bytes()
build('original/omega.jar', 'couchcraft-omega', '0.2.0+lab.3', cc, 'CouchcraftOmegaIris')
build('original/iris.jar', 'iris', '1.12.3+mc26.3.lab.2', files(Path('out/ir'), '*.class'), 'Iris')
notices = {'META-INF/sodium/' + key: data for key, data in files(sodium / 'thirdparty', '*').items()}
notices['META-INF/sodium/LICENSE.md'] = (sodium / 'LICENSE.md').read_bytes()
build('sodium-lab.jar', 'sodium-fabric', '0.9.4+mc26.3.lab.2', notices, 'Bato-Minecraft')
