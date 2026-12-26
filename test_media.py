import tempfile
import unittest
from pathlib import Path

from ui.media import music_volume


class MusicVolumeTests(unittest.TestCase):
    def test_es_mixer_curve_and_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            es, conf = Path(tmp)/'es_settings.cfg', Path(tmp)/'batocera.conf'
            self.assertEqual(music_volume(es,conf),1)
            conf.write_text('audio.volume=55\naudio.bgmusic=1\n')
            for level,expected in [(0,0),(60,12),(80,40),(100,128),(128,128)]:
                es.write_text(f'<config><int name="MusicVolume" value="{level}"/></config>')
                self.assertEqual(music_volume(es,conf),expected/128)
            conf.write_text('audio.bgmusic=0\n')
            self.assertEqual(music_volume(es,conf),0)
            es.write_text('<invalid')
            self.assertEqual(music_volume(es,conf),0)
