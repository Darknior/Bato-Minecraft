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
    content = {}
    if source:
        with zipfile.ZipFile(source) as jar:
            content = {key: jar.read(key) for key in jar.namelist()}
    content.update(changes)
    meta = json.loads(content['fabric.mod.json'])
    meta['version'] = version
    meta.setdefault('contact', {})['sources'] = 'https://github.com/Darknior/' + repo
    if name == 'couchcraft-omega':
        meta['name'] = 'CouchcraftOmegaIris'
        meta['contact']['issues'] = meta['contact']['sources'] + '/issues'
    if name == 'iris':
        meta['depends']['minecraft'] = '26.4.1'
    if name == 'sodium-fabric':
        meta['name'] = 'Sodium (Bato Minecraft terrain patch)'
    content['fabric.mod.json'] = json.dumps(meta, indent=2).encode()
    filename = name + '-' + version.replace('+', '_') + '.jar'
    with zipfile.ZipFile(Path('out') / filename, 'x') as out:
        for key in sorted(content):
            out.writestr(zipfile.ZipInfo(key), content[key], zipfile.ZIP_DEFLATED)


def check_languages(root):
    languages = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in root.glob("*.json")}
    expected = set("ar_sa de_de en_gb en_us es_es es_mx fr_ca fr_fr it_it ja_jp pt_br pt_pt zh_cn".split())
    missing = expected - languages.keys()
    if missing:
        raise ValueError(f"Missing language files: {sorted(missing)}")
    for language, messages in languages.items():
        for key, source in languages["en_us"].items():
            value = messages.get(key)
            if not value or not value.strip() or value.count("%s") != source.count("%s"):
                raise ValueError(f"Missing or invalid translation: {language} / {key}")


check_languages(resources / "assets/couchcraft/lang")
cc = files(Path('out/cc'), '*.class')
cc.update(files(resources, '*'))
cc['LICENSE'] = (repos / 'CouchcraftOmegaIris/LICENSE').read_bytes()
build(None, 'couchcraft-omega', '0.2.0+lab.26', cc, 'CouchcraftOmegaIris')
build('original/iris.jar', 'iris', '1.12.5+mc26.4.1.lab.3', files(Path('out/ir'), '*.class'), 'Iris')
notices = {'META-INF/sodium/' + key: data for key, data in files(sodium / 'thirdparty', '*').items()}
notices['META-INF/sodium/LICENSE.md'] = (sodium / 'LICENSE.md').read_bytes()
build('sodium-lab.jar', 'sodium-fabric', '0.9.4+mc26.4.lab.1', notices, 'Bato-Minecraft')
