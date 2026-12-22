"""Finish the multi-view Omega build produced by tools/iris."""
import json
from pathlib import Path
import sys
import zipfile

resources = Path(sys.argv[1])
classes = Path(sys.argv[2]) / 'classes'
with zipfile.ZipFile('omega.jar') as source:
    data = {n: source.read(n) for n in source.namelist()}
data.update({p.relative_to(classes).as_posix(): p.read_bytes() for p in classes.rglob('*.class')})
name = 'couchcraft.mixins.json'
mix = json.loads(data[name])
for key in json.loads((resources / name).read_text())['client']:
    if 'dev/couchcraft/mixin/' + key.replace('.', '/') + '.class' in data and key not in mix['client']:
        mix['client'].append(key)
data[name] = json.dumps(mix)
lang = 'assets/couchcraft/lang/fr_fr.json'
data[lang] = json.dumps({**json.loads(data.get(lang, '{}')), **json.loads((resources / lang).read_text())})
with zipfile.ZipFile('couchcraft-omega-' + json.loads(data['fabric.mod.json'])['version'] + '.jar',
                     'w', zipfile.ZIP_DEFLATED) as out:
    for name, value in data.items():
        out.writestr(name, value)
