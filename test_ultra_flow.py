"""Exercise the actual preset menu offline without launching Minecraft."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import menu
import updates as up

try:
    import pygame as p
except ImportError:
    p = None


@unittest.skipUnless(p, 'pygame required for menu simulation')
class UltraFlow(unittest.TestCase):
    def test_profile_access(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        root = Path(tmp)
        for name in ('static-menu', 'mute-menu', 'updates-disabled', 'visuals/trial-ec.jar'):
            up.atomic(root/name, b'')
        up.atomic(root/'VERSION', b'0.6.1')
        up.atomic(root/'base.json', b'{"minecraft":"26.4.1","fabricloader":"0.20.1"}')
        for name in ('background.png', 'ui'):
            (root/name).symlink_to(menu.root/name)
        self.enterContext(patch.dict(os.environ, SDL_VIDEODRIVER='dummy'))
        def replace(obj, name, value):
            self.enterContext(patch.object(obj, name, value))
        replace(menu, 'root', root)
        replace(up, 'ROOT', root)
        replace(menu.accounts, 'profiles', lambda: [])
        replace(menu.accounts, 'active', lambda entries: None)
        replace(menu.media, 'play', lambda *args: None)
        replace(menu, 'open_menu_display', lambda pg: pg.display.set_mode((1280,720)))
        self.addCleanup(p.display.quit)
        replace(up, 'hd_memory', lambda: True)
        replace(up, 'PRO_SIZE', 1)
        replace(up, 'PATRIX_HD', {n: {k: (1,'') for k in files} for n,files in up.PATRIX_HD.items()})
        applied, downloads = [], []
        def install(tier, progress):
            assert up.private_folder()
            downloads.append(tier)
            up.atomic(root/'visuals'/up.PRO_FILE, b'p')
            for rel in up.PATRIX_HD[up.HD_TARGET[tier]]:
                up.atomic(root/rel, b'p')
        def authorize(code):
            if code != '00000000':
                raise ValueError()
            up.atomic(root/up.PRIVATE_KEY, b'a'*64)
        replace(up, 'activate_private', authorize)
        replace(up, 'install_hd', install)
        replace(up, 'apply_graphics', lambda idx, tier: applied.append((idx,tier)))
        class Immediate:
            def __init__(self, target, **kwargs):
                self.start = target
        replace(menu, 'Thread', Immediate)
        # Cancel at QR, cancel at keypad, then validate by controller.
        # Repeat Balanced with files present, use saved access for Max, select Mini.
        events = iter([(380,365),(115,467),(105,206),(220,630),
                       (105,286),(845,634),(735,485),(105,206),14,0,
                       *([0]*8),7,None,None,(105,206),None,
                       (105,286),(845,634),7,None,None,(105,130),None,1,1,1])
        def next_event():
            key = next(events, 'end')
            if key == 'end':
                return [p.event.Event(p.QUIT)]
            if key is None:
                return []
            if isinstance(key, tuple):
                return [p.event.Event(p.MOUSEBUTTONDOWN, button=1, pos=key)]
            return [p.event.Event(p.JOYBUTTONDOWN, button=key)]
        replace(p.event, 'get', next_event)
        menu.show(None, lambda: None)
        self.assertEqual(downloads, ['R2', 'R3'])
        self.assertEqual(applied, [(5,'R2'), (5,'R2'), (5,'R3'), (5,'R1')])
