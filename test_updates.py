"""Lancer avec python3 -m unittest -v test_updates dans une copie de travail."""
import hashlib,io,json,shutil,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
import updates as u

class TestUpdates(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        store=self.root/'backups/updates'
        p=patch.multiple(u,ROOT=self.root,STORE=store,LAST=store/'last.json',JOURNAL=store/'pending.json')
        p.start();self.addCleanup(p.stop)
        self.payload={}
        for k,(_,_,folder,prefix,modes) in u.COMP.items():
            for m in modes:
                path=self.root/m/folder/(prefix+'1.0.0'+u.ext(k))
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(self.blob(k,'1.0.0'))
        (self.root/'worlds').mkdir()
        (self.root/'worlds/level.dat').write_bytes(b'monde')
        (self.root/'solo/config').mkdir()
        (self.root/'solo/config/iris.properties').write_text('shaderPack=ComplementaryUnbound_r1.0.0.zip\n')
        p=patch.object(u,'fetch',lambda url,*args:self.payload[url])
        p.start();self.addCleanup(p.stop)
    def blob(self,k,v,req=None):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:
            z.writestr('fabric.mod.json',json.dumps(dict(id=k,version=v,depends=req or {})))
            z.writestr('shaders/shaders.properties','test')
            z.writestr('pack.mcmeta','{"pack":{"min_format":97,"max_format":97}}')
            z.writestr(u.HUD,b'changed')
        return data.getvalue()
    def entry(self,k,req=None):
        data=self.blob(k,'1.1.0',req)
        self.payload[k]=data
        return ('1.1.0',u.COMP[k][3]+'1.1.0'+u.ext(k),k,'sha512',hashlib.sha512(data).hexdigest())
    def test_batch_and_restore(self):
        old=u.installed()
        v=u.apply({k:self.entry(k) for k in ['shader','iris','sodium']})
        self.assertEqual(v['sodium'],'1.1.0')
        options=self.root/'solo/config/iris.properties'
        self.assertIn('1.1.0',options.read_text())
        with options.open('a') as f:f.write('enableShaders=false\n')
        (self.root/'worlds/level.dat').write_bytes(b'progression')
        self.assertEqual(u.rollback(),old)
        self.assertIn('1.0.0',options.read_text())
        self.assertIn('enableShaders=false',options.read_text())
        self.assertEqual((self.root/'worlds/level.dat').read_bytes(),b'progression')
        self.assertEqual(u.rollback(),v)
    def test_bad_checksum(self):
        item=self.entry('iris');self.payload['iris']=b'bad'
        with self.assertRaises(ValueError):u.apply({'iris':item})
        self.assertFalse(u.LAST.exists())
    def test_dependency(self):
        with self.assertRaises(ValueError):u.apply({'iris':self.entry('iris',{'sodium':'>=1.1.0'})})
        self.assertEqual(u.installed()['iris'],'1.0.0')
    def test_unknown_patches(self):
        for k in ['couchcraft_omega','vb']:
            with self.assertRaises(ValueError):u.apply({k:self.entry(k)})
        self.assertFalse(u.LAST.exists())
    def test_interrupt(self):
        orig=u.installed()
        def interruption(changes):
            u.safe(next(iter(changes))).unlink()
            raise KeyboardInterrupt
        with patch.object(u,'write_changes',interruption):
            with self.assertRaises(KeyboardInterrupt):u.apply({'sodium':self.entry('sodium')})
        self.assertTrue(u.JOURNAL.exists())
        u.recover()
        self.assertEqual(u.installed(),orig)
        self.assertFalse(u.JOURNAL.exists())
    def test_paths(self):
        for p in ['worlds/x','solo/saves/x','../test','coop/mods/../../worlds/file']:
            with self.assertRaises(ValueError):u.safe(p)
    def test_partial(self):
        def fake(k):
            if k=='iris':raise OSError()
            return self.entry(k)
        with patch.object(u,'latest',fake):
            pending,failed=u.check()
        self.assertEqual(failed,['iris'])
        self.assertEqual(len(pending),7)
