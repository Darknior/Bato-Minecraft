"""Offline stock installer and migration tests. Never use live Ports or Prism."""
from pathlib import Path
import tempfile
import unittest
import fcntl
import subprocess

ROOT = Path(__file__).resolve().parent
SHELL = 'Bato Minecraft.sh'


class Visible(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ports = Path(tmp.name)
        self.old = self.ports / '.bato-minecraft'
        self.new = self.ports / 'Bato Minecraft'
        self.old.mkdir()
        (self.old/'bootstrap.py').touch()
        (self.old/'menu.py').touch()
        (self.old/'worlds').mkdir()
        (self.old/'worlds/save').write_bytes(b'world')
        self.prism = self.ports/'prism'
        self.prism.mkdir()
        (self.prism/'bridge.py').symlink_to(self.old/'accounts.py')
        shell = (ROOT/SHELL).read_text()
        self.assertIn("<<'LAUNCHER'\n"+shell+"LAUNCHER\n", (ROOT/'install.sh').read_text())
        (self.ports/SHELL).write_text(shell.replace('/userdata/system/configs/bato-minecraft/prism', str(self.prism)))

    def migrate(self):
        return subprocess.run(['sh', SHELL, '--migrate-only'], cwd=self.ports, capture_output=True).returncode

    def test_move_once(self):
        self.assertEqual(self.migrate(), 0)
        self.assertEqual(self.migrate(), 0)
        self.assertFalse(self.old.exists())
        self.assertEqual((self.new/'worlds/save').read_bytes(), b'world')
        self.assertEqual((self.prism/'bridge.py').readlink(), self.new/'accounts.py')

    def test_no_merge(self):
        self.new.mkdir()
        self.assertNotEqual(self.migrate(), 0)
        self.assertTrue((self.old/'worlds/save').is_file())
        self.assertFalse(list(self.new.iterdir()))

    def test_session_lock(self):
        (self.old/'logs').mkdir()
        with (self.old/'logs/session.lock').open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assertNotEqual(self.migrate(), 0)
            self.assertFalse(self.new.exists())
