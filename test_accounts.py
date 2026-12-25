import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import accounts as a


class PrismTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = root = Path(tmp.name)/'Bato Minecraft TEST'
        self.home = Path(tmp.name)/'private'
        self.home.mkdir(mode=0o700)
        (root/'worlds').mkdir(parents=True)
        (root/'game/mods').mkdir(parents=True)
        (root/'game/saves').symlink_to('../worlds')
        java = root/'runtime/java/current/bin/java'
        java.parent.mkdir(parents=True)
        java.touch(mode=0o700)
        (root/'base.json').write_text('{"minecraft":"26.3","fabricloader":"0.20.1"}')
        (root/'java.template').write_text('-Xms512M -Xmx4G -XX:+UseG1GC')
        for k,v in [('HOME',self.home),('ROOT',root)]:
            p = patch.object(a,k,v)
            p.start()
            self.addCleanup(p.stop)

    def test_share_only_game(self):
        instance = a.prepare(self.root,self.home,'fr')
        self.assertTrue((instance/'minecraft/mods').samefile(self.root/'game/mods'))
        self.assertTrue((instance/'minecraft/saves').samefile(self.root/'worlds'))
        cfg = (instance/'instance.cfg').read_text()
        self.assertIn('MaxMemAlloc=4096',cfg)
        self.assertIn('WrapperCommand=',cfg)
        self.assertIn('JvmArgs=-XX:+UseG1GC',cfg)
        self.assertIn('Language=fr',(self.home/'prismlauncher.cfg').read_text())

    def test_refresh(self):
        a.prepare(self.root,self.home,'en')
        (self.home/'prismlauncher.cfg').write_text('keep')
        (self.root/'base.json').write_text('{"minecraft":"26.4","fabricloader":"0.21"}')
        inst = a.prepare(self.root,self.home,'fr')
        self.assertEqual((self.home/'prismlauncher.cfg').read_text(),'keep')
        versions = json.loads((inst/'mmc-pack.json').read_text())['components']
        self.assertEqual([x['version'] for x in versions],['26.4','0.21'])

    def test_wrong_game(self):
        inst = self.home/'instances'/a.INSTANCE
        (inst/'minecraft').mkdir(parents=True)
        with self.assertRaises(ValueError):
            a.prepare(self.root,self.home,'en')

    def test_missing_app(self):
        with self.assertRaises(ValueError):
            a.select(True)
        self.assertFalse(a.online())

    def test_modified_app(self):
        (self.home/'Prism.AppImage').touch(mode=0o700)
        with self.assertRaises(ValueError):
            a.verify(self.home)

    @patch.object(a,'verify',return_value='/test/Prism.AppImage')
    def test_online_and_local(self, verify):
        a.select(True)
        self.assertTrue(a.online())
        self.assertEqual(a.command(False,'en')[-2:], ['--launch',a.INSTANCE])
        self.assertNotIn('--launch',a.command(True,'en'))
        a.select(False)
        self.assertFalse(a.online())

    def test_wrapper_rejects_unexpected_java(self):
        with self.assertRaises(ValueError):
            a.bridge('/bin/false')

    def test_controller_target(self):
        from evdev import ecodes as e
        from types import SimpleNamespace
        event = SimpleNamespace(type=e.EV_KEY, code=e.BTN_SOUTH, value=1)
        proc = SimpleNamespace(pid=150)
        with patch.object(a.subprocess,'check_output',side_effect=[b'11',b'151',b'12',b'150']), patch.object(a.subprocess,'run') as send:
            a.navigate(proc,event)
            send.assert_not_called()
            a.navigate(proc,event)
            send.assert_called_once_with(['xdotool','key','--window','12','Return'],timeout=1)

    def test_account_events(self):
        (self.home/'logs').mkdir()
        log = self.home/'logs/PrismLauncher-0.log'
        self.assertEqual(a.profile_status(), ('Connexion requise', False))
        log.write_text('Inserting account at index 0\n')
        self.assertFalse(a.profile_status()[1])
        with log.open('a') as f:
            f.write('Saved account list to file\n')
        self.assertEqual(a.profile_status(), ('Profil enregistré', True))
        log.write_text('Queued default account\nProcessing account "TestUser" with internal ID\n'
                       'Saved account list to file\nBackground account refresh succeeded\n')
        self.assertEqual(a.profile_status(), ('Profil vérifié · TestUser', False))
        with log.open('a') as f:
            f.write('Background account refresh failed\n')
        self.assertEqual(a.profile_status(), ('Connexion à vérifier', False))

    def test_only_close_focused_prism_main(self):
        for pid,title,expected in [(b'55',b'Prism Launcher 12.0.0',False),
                                   (b'44',b'Microsoft',False),
                                   (b'44',b'Prism Launcher 12.0.0',True)]:
            with patch.object(a.subprocess,'check_output',side_effect=[b'11',pid,title,b'']) as run:
                self.assertEqual(a.close_main(44),expected)
                self.assertEqual(any('ctrl+q' in c.args[0] for c in run.call_args_list),expected)

    def test_isolated_display(self):
        import prism_display as screen
        self.assertEqual(screen.viewport(1280,720), (0,0,1280,720))
        self.assertEqual(screen.viewport(1920,1080), (0,0,1920,1080))
        self.assertEqual(screen.viewport(1280,800), (0,40,1280,720))
        with screen.session(self.home) as view:
            self.assertIsNone(view)
        env = dict(DISPLAY=':86', XAUTHORITY='nested', BATO_REAL_DISPLAY=':0',
                   BATO_REAL_XAUTHORITY='original', WAYLAND_DISPLAY='wayland-0')
        screen.restore_display(env)
        self.assertEqual(env,dict(DISPLAY=':0',XAUTHORITY='original',WAYLAND_DISPLAY='wayland-0'))

    def test_asset_layer_fallback_preserves_local_cache(self):
        src = self.root/'shared/assets/objects'
        src.mkdir(parents=True)
        cache = self.home/'assets/objects'
        cache.mkdir(parents=True)
        (cache/'local').write_text('kept')
        with patch.object(a.os,'geteuid',return_value=0), patch.object(a.subprocess,'run',side_effect=OSError):
            with a.shared_objects(self.home,src):
                self.assertEqual((cache/'local').read_text(),'kept')

    def test_asset_layer_lifetime(self):
        src = self.root/'shared/assets/objects'
        src.mkdir(parents=True)
        with patch.object(a.os,'geteuid',return_value=0), patch.object(a.subprocess,'run') as command:
            with a.shared_objects(self.home,src):
                self.assertIn('lowerdir='+str(src), command.call_args.args[0][-2])
            self.assertEqual(command.call_args.args[0][0],'umount')

class ProfileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        for obj in [patch.object(a, 'HOME', home), patch.object(a, 'verify', return_value='app')]:
            obj.start()
            self.addCleanup(obj.stop)
        self.file = home/'accounts.json'
        self.file.write_text(json.dumps({'accounts':[
            {'type':'MSA','active':i == 1,'profile':{'id':str(i)*32,'name':'Player'+str(i)}}
            for i in (1,2)]}))

    def test_select_and_remove(self):
        first, second = a.profiles()
        a.select(True)
        self.assertEqual(a.active(a.profiles()),first)
        a.activate(second)
        self.assertEqual(a.active(a.profiles()),second)
        a.forget(second)
        self.assertEqual(a.profiles(),[first])
        self.assertFalse(a.online())
        a.activate(first)
        a.forget(first)
        self.assertEqual(a.profiles(),[])
        self.assertFalse(a.online())

    def test_stale_selection(self):
        first = a.profiles()[0]
        self.file.write_text('{"accounts":[]}')
        with self.assertRaises(ValueError):
            a.forget(first)
        self.assertTrue(self.file.exists())

    def test_slot_switch(self):
        slot = a.HOME/'profiles/slot-01'
        slot.mkdir(parents=True)
        (slot/'accounts.json').write_text(json.dumps({'accounts':[
            {'type':'MSA','profile':{'name':'Guest','id':'a'*32}}]}))
        guest = a.profiles()[-1]
        a.activate(guest)
        with patch.object(a,'prepare'):
            self.assertEqual(a.command(False,'fr'),['app','--dir',str(slot),'--launch',a.INSTANCE,'--profile','Guest'])
        a.activate(None)
        self.assertEqual(len(a.profiles()),3)
        a.forget(guest)
        self.assertEqual(len(a.profiles()),2)
