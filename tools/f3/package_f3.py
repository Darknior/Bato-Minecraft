import sys
import json,zipfile
from pathlib import Path
def files(d):
    return {f.relative_to(d).as_posix():f.read_bytes() for f in Path(d).rglob('*.class')}
classes=files(Path(sys.argv[2])/'classes')
for profile in ('coop','iris-coop','solo'):
    if profile=='solo':
        data=files(Path(sys.argv[2])/'solo')
        hud='dev/couchcraft/render/CompactDebug.class'
        data[hud]=classes[hud]
        data['fabric.mod.json']=json.dumps(dict(schemaVersion=1,id='lab_f3',version='1.0.0',name='Minecraft Lab F3',environment='client',mixins=['lab_f3.mixins.json'],depends={'minecraft':'26.3'}))
        data['lab_f3.mixins.json']=json.dumps(dict(required=True,package='dev.couchcraft.mixin',compatibilityLevel='JAVA_25',client=['KeyboardHandlerMixin','SoloHudMixin']))
    else:
        with zipfile.ZipFile(profile+'-base.jar') as z:
            data={n:z.read(n) for n in z.namelist()}
        data.update(classes)
        name='couchcraft.mixins.json'
        mix=json.loads(data[name])
        for key in json.loads((Path(sys.argv[1])/name).read_text())['client']:
            if 'dev/couchcraft/mixin/'+key.replace('.', '/')+'.class' in classes and key not in mix['client']:
                mix['client'].append(key)
        lang="assets/couchcraft/lang/fr_fr.json"
        data[lang]=json.dumps({**json.loads(data.get(lang,"{}")),**json.loads((Path(sys.argv[1])/lang).read_text())})
        data[name]=json.dumps(mix)
    with zipfile.ZipFile(profile+'-f3.jar','w',zipfile.ZIP_DEFLATED) as z:
        for name,value in data.items():z.writestr(name,value)
