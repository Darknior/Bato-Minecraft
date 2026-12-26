import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

import runtimes as rt
import updates


class ManualRuntimeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root/'prism'
        self.home.mkdir(mode=0o700)

    def test_auto_excludes_tools(self):
        self.assertTrue(rt.NAMES.keys().isdisjoint(updates.COMP))
        self.assertEqual(updates.compatible_updates({'java':[{}],'prism':[{}]},{}),[])
        with self.assertRaisesRegex(ValueError,rt.MISSING):
            rt.choices('prism',self.root,self.home,None)

    def test_combination(self):
        item = {'key':'prism','version':rt.PRISM}
        self.assertFalse(rt.inspect(item,'26.3',25,rt.JAVA)[2])
        self.assertTrue(rt.inspect(item,'26.4',25,rt.JAVA)[2])
        self.assertTrue(rt.inspect(item,'26.3',25,'25.0.4')[2])
        with self.assertRaises(ValueError):
            rt.inspect(dict(key='java',version=rt.JAVA),'26.4',26,rt.JAVA)

    def switch(self,key,version,data,digest):
        item = dict(key=key,version=version,url='mock',digest=hashlib.sha256(data).hexdigest())
        args = self.root,self.home,lambda *_:data,updates.atomic,digest
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            rt.activate(dict(item,digest='0'*64),*args)
        rt.activate(item,*args)
        self.assertEqual(rt.active(rt.folder(key,self.root,self.home)),version)
        def offline(*_):
            raise OSError()
        options,failed = rt.choices(key,self.root,self.home,offline)
        self.assertTrue(failed)
        self.assertEqual(len(options),2)
        rt.activate(next(o for o in options if o.get('original')),*args)
        self.assertIsNone(rt.active(rt.folder(key,self.root,self.home)))

    def test_prism_rollback(self):
        app = self.home/'Prism.AppImage'
        app.write_bytes(b'original')
        app.chmod(0o700)
        digest = hashlib.sha256(app.read_bytes()).hexdigest()
        self.switch('prism','13.0.0',b'\x7fELF0000AI\x02',digest)
        self.assertEqual(rt.prism(self.home,digest),(app,digest))
        self.assertEqual(app.read_bytes(),b'original')

    def test_java_rollback(self):
        java = rt.java(self.root)
        (java/'bin').mkdir(parents=True)
        (java/'release').write_text('JAVA_VERSION="25.0.5.1"')
        (java/'bin/java').touch(mode=0o700)
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode='w:gz') as archive:
            for name,raw in [('release',b'JAVA_VERSION="25.0.6"'),('bin/java',b'java')]:
                info=tarfile.TarInfo('jre/'+name)
                info.mode=0o755
                info.size=len(raw)
                archive.addfile(info,io.BytesIO(raw))
        self.switch('java','25.0.6',buf.getvalue(),None)
        self.assertEqual(rt.java(self.root),java)

    def test_new_runtime_is_flagged_even_if_releases_are_unordered(self):
        items = [{'version':v} for v in ('12.0.0','12.0.10','12.0.9')]
        self.assertIn('12.0.10 · à vérifier',rt.status(items,'12.0.9'))
        self.assertIn('Manuel uniquement',rt.status(items,'12.0.10'))

    def test_game_legends(self):
        from ui.controls import game_keys
        self.assertEqual(game_keys(None),(('key_f3',),('key_alt','+','key_f4')))
        self.assertEqual(game_keys((316,315,314)),(('button_hotkey','+','select'),('button_hotkey','+','start')))
        self.assertEqual(game_keys((310,311,317)),(('L1','+','L3'),('L1','+','R1')))
        self.assertEqual(game_keys((314,315,314))[0],('key_f3',))
