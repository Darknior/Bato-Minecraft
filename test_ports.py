import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import launch


class Ports(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / 'game').mkdir()
        self.saves = self.root / 'saves/ports/bato-minecraft'
        override = patch.object(launch, 'default_worlds', return_value=self.saves)
        override.start()
        self.addCleanup(override.stop)

    def test_batocera_layout(self):
        launch.setup_worlds(self.root)
        self.assertEqual((self.root / 'game/saves').resolve(), self.saves)
        self.saves.rmdir()
        with self.assertRaises(FileNotFoundError):
            launch.setup_worlds(self.root)
        self.assertFalse(self.saves.exists())

    def test_keep_existing_local_worlds(self):
        (self.root / 'worlds').mkdir()
        launch.setup_worlds(self.root)
        self.assertEqual((self.root / 'game/saves').resolve(), self.root / 'worlds')

    def test_exit_permissions(self):
        from hotkey import exit_enabled
        pads = ['/dev/input/event25', '/dev/input/event21', '/dev/input/event23', '/dev/input/event24']
        mapping = json.dumps({'actions':[{'type':'key','trigger':['hotkey','start'],'target':['KEY_EXIT']}]})
        def allowed():
            return [exit_enabled(path, pads[1], self.root) for path in pads]
        def assign(path):
            (self.root / (Path(path).name + '.json')).write_text(mapping)
        assign(pads[0])
        self.assertEqual(allowed(), [True, False, False, False])
        for path in pads:
            assign(path)
        self.assertEqual(allowed(), [True] * 4)
        (self.root / 'event25.json').write_text('{}')
        self.assertFalse(allowed()[0])
        pads[0] = '/dev/input/event29'
        assign(pads[0])
        self.assertTrue(allowed()[0])
