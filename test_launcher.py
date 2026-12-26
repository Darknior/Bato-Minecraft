import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import bootstrap
import package_ports
import updates as u


class Launcher(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.version = (package_ports.ROOT / 'VERSION').read_text().strip()
        path = Path(tmp.name) / f'Bato-Minecraft-{self.version}.zip'
        package_ports.package(path)
        with zipfile.ZipFile(path) as z:
            z.extractall(tmp.name)
        self.root = path.parent / '.bato-minecraft'
        override = patch.object(u, 'ROOT', self.root)
        override.start()
        self.addCleanup(override.stop)
        self.data = path.read_bytes()
        (self.root / 'VERSION').write_text('0.3.0')
        url = 'https://github.com/Darknior/Bato-Minecraft/releases/download/v' + self.version + '/' + path.name
        self.asset = dict(name=path.name, browser_download_url=url, digest='sha256:' + u.sha(self.data))
        self.release = dict(tag_name='v' + self.version, assets=[self.asset], draft=False, prerelease=False)

    def update(self):
        with patch.object(u, 'fetch', side_effect=[json.dumps(self.release), self.data]):
            return u.launcher_update(lambda msg: None)

    def test_035_archive_contract(self):
        expected = set(bootstrap.FILES) | {"bootstrap.py", "java.template", "Bato Minecraft.sh"}
        with zipfile.ZipFile(io.BytesIO(self.data)) as archive:
            self.assertEqual({Path(n).name for n in archive.namelist()}, expected)
        self.assertEqual(u.sha((self.root / "bootstrap.py").read_bytes()),
                         "0709b899fef4e4b85728546a4596e0cd6bdf78848e4cc0a3581ccbd324e0d02e")

    def test_interrupted_restart(self):
        for name in ['java.template','player.json','menu.py']:
            (self.root / name).write_text('custom')
        self.assertTrue(self.update())
        self.assertEqual((self.root / 'VERSION').read_text().strip(), self.version)
        self.assertNotEqual((self.root / 'menu.py').read_text(), 'custom')
        for name in ['java.template','player.json']:
            self.assertEqual((self.root / name).read_text(), 'custom')
        self.assertTrue(bootstrap.recover(self.root))
        self.assertEqual((self.root / 'menu.py').read_text(), 'custom')
        self.assertFalse(bootstrap.recover(self.root))

    def test_no_downgrade_or_preview(self):
        self.release['prerelease'] = True
        self.assertFalse(self.update())
        self.release['prerelease'] = False
        (self.root / 'VERSION').write_text('99.0.0')
        self.assertFalse(self.update())

    def test_invalid_archive(self):
        self.data += b'changed'
        with self.assertRaisesRegex(ValueError, 'Empreinte'):
            self.update()
        out = io.BytesIO(self.data)
        with zipfile.ZipFile(out, 'a') as z:
            z.writestr('../player.json', b'invalid')
        self.data = out.getvalue()
        self.asset['digest'] = 'sha256:' + u.sha(self.data)
        with self.assertRaisesRegex(ValueError, 'Archive'):
            self.update()
        self.assertFalse((self.root / 'backups').exists())

    def test_modal_filters_conflicts(self):
        catalog = {k: [dict(key=k, version='2', preview=False)] for k in ('iris','texture','shader')}
        with patch.object(u, 'prepare', return_value=(None, None, ['conflict'])), \
             patch.object(u, 'compatibility', return_value=[]):
            offers = u.compatible_updates(catalog, dict.fromkeys(catalog, '1'))
        self.assertEqual(offers, catalog['texture'])
        self.assertTrue(catalog['iris'][0]['conflicts'])
        self.assertTrue(catalog['shader'][0]['conflicts'])

    def test_installed_is_not_an_update(self):
        from menu import version_status, update_summary
        entries = [dict(version=v, preview=False) for v in ('1.5.2.7', '1.5.2.6')]
        self.assertEqual(version_status(entries, '1.5.2.7'), 'À jour')
        self.assertEqual(version_status([], '1'), 'Aucune mise à jour listée')
        entries.append(dict(version='2', preview=True))
        self.assertEqual(version_status(entries, '1.5.2.7'), 'À jour')
        mc = dict(version='26.4.1', preview=False, conflicts=True)
        self.assertEqual(version_status([mc], '26.3'), '26.4.1 · conflit')
        catalog = dict(minecraft=[mc], texture=entries)
        current = dict(minecraft='26.3', texture='1.5.2.7')
        self.assertEqual(update_summary(catalog, current, [], set()), 'Aucune mise à jour compatible · 1 conflit')
        self.assertIn('incomplète', update_summary(catalog, current, [], {'iris'}))
        current['texture'] = '1.5.2.6'
        self.assertEqual(update_summary(catalog, current, [entries[0]], set()), '1 mise à jour compatible · 1 conflit')
