"""One-time Patrix migration with isolated, offline fixtures."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import updates as u


class Migration(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        store = root/'backups/updates'
        self.enterContext(patch.multiple(u, ROOT=root, STORE=store,
            JOURNAL=store/'pending.json', LAST=store/'last.json'))
        self.opts = root/'game/options.txt'
        self.events = []
        self.raw = b'texture'
        self.files = {name: ('https://example.invalid/'+Path(name).name,
                             len(self.raw), u.sha(self.raw)) for name in u.PATRIX}
        self.enterContext(patch.dict(u.REALISM, self.files))
        self.private = self.enterContext(patch.object(u, 'private_open',
            side_effect=lambda *args: io.BytesIO(self.raw)))
        self.public = self.enterContext(patch.object(u.urllib.request, 'urlopen',
            side_effect=lambda *args, **kw: io.BytesIO(self.raw)))

    def profile(self, size):
        files = ['vanilla', f'file/Patrix_26.3_{size}x_basic.zip',
                 'file/Patrix_26.3_models.zip', 'file/custom.zip']
        u.atomic(self.opts, ('fov:0.6\nresourcePacks:' + json.dumps(files) +
                            '\nincompatibleResourcePacks:' + json.dumps(files[1:3]) + '\n').encode())

    def test_public_mini_once(self):
        self.profile(32)
        self.assertTrue(u.texture_update_pending(u.ROOT))
        u.migrate_textures(self.events.append)
        self.assertFalse(u.texture_update_pending(u.ROOT))
        self.assertIn('file/custom.zip', self.opts.read_text())
        self.assertIn('fov:0.6', self.opts.read_text())
        self.assertNotIn('Patrix_26.3_', self.opts.read_text())
        self.assertEqual(self.events[-1][:2], (28, 28))
        u.migrate_textures(self.events.append)
        self.assertEqual(self.public.call_count, 4)
        self.private.assert_not_called()

    def test_active_hd_only(self):
        self.profile(128)
        u.atomic(u.ROOT/u.PRIVATE_KEY, b'a'*64)
        specs = {k: (len(self.raw), u.sha(self.raw)) for k in u.PATRIX_HD[128]}
        with patch.dict(u.PATRIX_HD, {128: specs}):
            u.migrate_textures(self.events.append)
        self.public.assert_not_called()
        self.assertEqual(self.private.call_count, 9)
        self.assertEqual(u.active_patrix(u.ROOT), 128)
        self.assertFalse(any((u.ROOT/k).exists() for k in u.PATRIX_HD[256]))

    def test_interrupted_transfer_resumes(self):
        self.profile(32)
        old = self.opts.read_bytes()
        self.public.side_effect = [io.BytesIO(self.raw), io.BytesIO(b'invalid')]
        with self.assertRaises(ValueError):
            u.migrate_textures(self.events.append)
        self.assertEqual(self.opts.read_bytes(), old)
        self.assertTrue(u.texture_update_pending(u.ROOT))
        self.public.side_effect = lambda *a, **kw: io.BytesIO(self.raw)
        u.migrate_textures(self.events.append)
        self.assertEqual(self.public.call_count, 5)

    def test_unrelated_profile(self):
        u.atomic(self.opts, b'resourcePacks:["vanilla"]\n')
        u.migrate_textures(self.events.append)
        self.assertEqual(self.events, [])
        self.public.assert_not_called()
        self.private.assert_not_called()

    def test_custom_file_not_replaced(self):
        self.profile(32)
        path = u.ROOT/u.PATRIX[0]
        u.atomic(path, b'changed')
        with self.assertRaises(ValueError):
            u.migrate_textures(self.events.append)
        self.assertEqual(path.read_bytes(), b'changed')
        self.assertTrue(u.texture_update_pending(u.ROOT))

    def test_givre_contents(self):
        for size in u.GIVRE_HASHES:
            path = Path(__file__).parent/'textures'/f'Bato-Givre-Village-{size}x.zip'
            self.assertEqual(u.sha(path.read_bytes()), u.GIVRE_HASHES[size])
            with zipfile.ZipFile(path) as z:
                self.assertIsNone(z.testzip())
                self.assertIn('assets/minecraft/textures/entity/villager/villager.png', z.namelist())
                self.assertIn('assets/minecraft/textures/entity/zombie/frostbite.png', z.namelist())
                self.assertFalse(any('/block/' in k or '/ctm/' in k for k in z.namelist()))
