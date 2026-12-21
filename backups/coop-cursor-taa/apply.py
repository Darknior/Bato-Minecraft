from pathlib import Path as P
import hashlib,json,zipfile,os
b=P(__file__).resolve().parent
r=b.parent.parent
jar=next(b.glob("couchcraft*.jar"))
pack=next(b.glob("visual*.zip"))
assert hashlib.sha256(jar.read_bytes()).hexdigest()=="68048ba2956269f876e6df09e698eb292aca2199317a080157719a5056e64508"
def patch(src,entry,change,out):
    dest=r/'coop'/out/src.name
    assert dest.read_bytes()==src.read_bytes()
    tmp=dest.with_suffix('.tmp')
    with zipfile.ZipFile(src) as z,zipfile.ZipFile(tmp,'w') as w:
        assert entry in z.namelist()
        for i in z.infolist():
            d=z.read(i)
            w.writestr(i,change(d) if i.filename==entry else d)
    with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
    tmp.replace(dest)
def hud(d):
    # Omega 0.2.0: draw the internal pointer for all assigned controllers, including P1.
    old=bytes.fromhex('2b b4 00 32 9a 00 3d 2c b4 00 6f')
    new=bytes.fromhex('2b b4 00 5a c6 00 3d 2c b4 00 6f')
    assert d.count(old)==1
    return d.replace(old,new)
def temporal(d):
    j=json.loads(d);passes=j['passes']
    assert [a['fragment_shader'] for a in passes[-4:]]==['vb:post/taa','vb:post/camera_store','vb:post/copy_history','vb:post/copy_history']
    assert passes[-5]['output']=='composited' and passes[-1]['output']=='minecraft:main'
    passes[-1]['inputs'][0]['target']='composited'
    del passes[-4:-1]
    for k in ('history','previous_camera'):del j['targets'][k]
    return json.dumps(j,indent=2).encode()
patch(jar,'dev/couchcraft/render/CouchHud.class',hud,'mods')
patch(pack,'assets/minecraft/post_effect/end_of_frame.json',temporal,'resourcepacks')
