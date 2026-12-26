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
