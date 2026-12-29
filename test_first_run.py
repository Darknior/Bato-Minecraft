import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import first_run as first
import package_ports
import updates as u


class FirstRun(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'Bato Minecraft'
        self.root.mkdir()
        worlds = patch('launch.default_worlds', return_value=self.root / 'worlds')
        worlds.start()
        self.addCleanup(worlds.stop)
        patcher = patch.object(u, 'ROOT', self.root)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_existing_game_is_untouched(self):
        (self.root / 'game').mkdir()
        with self.assertRaisesRegex(ValueError, 'vierge'):
            first.install(print)
        self.assertFalse((self.root / '.installing').exists())

    def test_resume_and_preserve_profile(self):
        (self.root / "install-lock.json").write_bytes((package_ports.ROOT / "install-lock.json").read_bytes())
        (self.root / 'player.json').write_text('{"nickname":"Alex"}')
        def dependencies(root, report):
            packs = root / 'game/resourcepacks'
            packs.mkdir(parents=True, exist_ok=True)
            (packs / u.texture_name(first.TEXTURE)).touch()
        version = {'id': first.MC, 'type': 'release', 'url': 'sample', 'sha1': 'sample'}
        with patch.object(first, 'dependencies', dependencies), \
             patch.object(u, 'fetch', return_value=json.dumps({'versions':[version]})), \
             patch.object(u, 'official', return_value=b'{}'), \
             patch.object(u, 'minecraft', side_effect=[OSError('offline'), None]), \
             patch.object(u, 'classpath'), patch.object(u, 'paths', return_value=u.MODS):
            with self.assertRaises(OSError):
                first.install(lambda _: None)
            self.assertFalse((self.root / 'base.json').exists())
            first.install(lambda _: None)
        self.assertEqual(u.base(), (first.MC, '0.20.1'))
        self.assertEqual(u.read(self.root / 'player.json')['nickname'], 'Alex')
        self.assertEqual((self.root / 'game/saves').resolve(), self.root / 'worlds')
        self.assertFalse((self.root / '.installing').exists())

        options = self.root / 'game/options.txt'
        iris = self.root / 'game/config/iris.properties'
        self.assertEqual(options.read_text().splitlines(), ['fullscreen:true', 'resourcePacks:["vanilla"]'])
        self.assertIn('enableShaders=false', iris.read_text().splitlines())

    def test_bad_digest(self):
        with patch.object(u, 'fetch', return_value=b'wrong'), self.assertRaises(ValueError):
            first.checked('https://example.org/', '0'*64)

    def test_local_package_requires_pinned_digest(self):
        local = self.root / 'mod.jar'
        data = b'expected'
        with patch.object(u, 'fetch', return_value=data) as fetch:
            self.assertEqual(first.checked('sample', u.sha(data), local), data)
            local.write_bytes(data)
            self.assertEqual(first.checked('sample', u.sha(data), local), data)
            local.write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'Empreinte'):
                first.checked('sample', u.sha(data), local)
            fetch.assert_called_once()

    def test_public_dependencies(self):
        lock = u.read(package_ports.ROOT / 'install-lock.json')
        for key in u.MODS:
            self.assertTrue(lock['files'][key]['url'].startswith('https://'))
            self.assertNotIn('package', lock['files'][key])

    def test_migration_rejects_bad_download_before_switch(self):
        original = b'{"minecraft":"26.3","fabricloader":"0.20.1"}'
        (self.root / 'base.json').write_bytes(original)
        (self.root / 'install-lock.json').write_bytes((package_ports.ROOT / 'install-lock.json').read_bytes())
        with patch.object(u, 'fetch', return_value=b'damaged'), self.assertRaisesRegex(ValueError, 'Empreinte'):
            first.install(lambda message: None)
        self.assertEqual((self.root / 'base.json').read_bytes(), original)
        self.assertFalse((self.root / 'game/mods').exists())

    def test_ports_archive(self):
        output = self.root / 'ports.zip'
        package_ports.package(output)
        other = self.root / 'repeat.zip'
        package_ports.package(other)
        self.assertEqual(output.read_bytes(), other.read_bytes())
        with zipfile.ZipFile(output) as z:
            self.assertIsNone(z.testzip())
            self.assertIn('.bato-minecraft/first_run.py', z.namelist())
            self.assertTrue(z.getinfo('Bato Minecraft.sh').external_attr >> 16 & 0o100)
            self.assertFalse(any(n.endswith(('.jar', '.zip', 'player.json')) for n in z.namelist()))
