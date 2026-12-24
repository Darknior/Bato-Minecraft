import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock
import threading
import uuid

import accounts as a


class ProfilesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.client = str(uuid.uuid4())
        self.uid = uuid.uuid4().hex
        self.store = a.Profiles(self.root)
        self.stop = threading.Event()
        self.notify = Mock()

    def register(self):
        (self.root/'client-id.txt').write_text(self.client)

    def simulate(self, uid='', **kwargs):
        self.register()
        chain = [{'access_token':'microsoft', 'refresh_token':'private-refresh'},
                 {'Token':'xbox'},
                 {'Token':'xsts', 'DisplayClaims':{'xui':[{'uhs':'u','xid':'987'}]}},
                 {'access_token':'private-game'},
                 {'items':kwargs.get('items',[{'name':'game_minecraft'}])},
                 {'name':'TestP1', 'id':self.uid}]
        if not uid:
            chain[:0] = [{'device_code':'temporary','user_code':'ABCD-EFGH',
                          'verification_uri':a.LOGIN_URL,'expires_in':900},
                         {'error':'authorization_pending'}, {'error':'slow_down'}]
        with patch.object(a,'api',side_effect=chain), patch.object(self.stop,'wait',return_value=False):
            return self.store.authenticate(uid,self.notify,self.stop)

    def test_device_login_switch_refresh_and_remove(self):
        result = self.simulate()
        self.notify.assert_any_call((a.LOGIN_URL,'ABCD-EFGH'))
        self.assertNotIn('private-game',repr(result[0]))
        self.store.commit(self.uid,add=result)
        self.assertEqual(a.Profiles(self.root).active,self.uid)
        self.assertEqual(self.simulate(self.uid)[0],result[0])
        self.store.commit(self.uid,auto=False)
        self.assertEqual(self.store.active,self.uid)
        self.assertEqual(a.Profiles(self.root).active,'')
        self.store.commit()
        self.assertIn(self.uid,a.Profiles(self.root).saved)
        for f in (self.root/'device.key', self.root/'profiles.bin'):
            self.assertNotIn(b'private-',f.read_bytes())
            self.assertEqual(f.stat().st_mode & 0o777,0o600)
        self.store.commit(remove=self.uid)
        self.assertEqual(a.Profiles(self.root).saved,{})

    def test_missing_id(self):
        with patch.object(a,'api') as request, self.assertRaises(a.Failure):
            self.store.authenticate('',self.notify,self.stop)
        request.assert_not_called()

    def test_license(self):
        with self.assertRaisesRegex(a.Failure,'Licence'):
            self.simulate(items=[])
        self.assertFalse(self.store.saved)

    def test_different_profile(self):
        uid = self.uid
        self.store.commit(uid,add=self.simulate())
        self.uid = uuid.uuid4().hex
        with self.assertRaises(a.Failure):
            self.simulate(uid)
        self.assertEqual(self.store.active,uid)

    def test_cancel(self):
        self.register()
        self.stop.set()
        device = dict(user_code='ABCD',verification_uri=a.LOGIN_URL,expires_in=900)
        with patch.object(a,'api',return_value=device) as req, self.assertRaises(a.Failure):
            self.store.authenticate('', self.notify,self.stop)
        self.assertEqual(req.call_count,1)
        self.assertFalse(self.store.saved)

    def test_reject_phishing_url(self):
        self.register()
        device = dict(user_code='ABCD',verification_uri='https://example.org')
        with patch.object(a,'api',return_value=device), self.assertRaises(a.Failure):
            self.store.authenticate('',self.notify,self.stop)
        self.notify.assert_not_called()

    def test_tampering(self):
        self.store.commit(self.uid,add=self.simulate())
        (self.root/'profiles.bin').write_bytes(b'bad')
        self.assertTrue(a.Profiles(self.root).problem)

    def test_no_token_in_process_arguments(self):
        import hotkey
        def probe(command, **kw):
            self.assertNotIn('private-game',str(command))
            self.assertNotIn('private-game',str(kw['env']))
            self.assertIn(b'private-game',os.read(kw['pass_fds'][0],1024))
        with patch.object(hotkey.subprocess,'Popen',side_effect=probe):
            hotkey.spawn_java('java',['Main','--accessToken','private-game'],{})

    def test_multiple_users(self):
        uid = self.uid
        self.store.commit(uid,add=self.simulate())
        self.uid = uuid.uuid4().hex
        self.store.commit(self.uid,add=self.simulate())
        self.assertEqual(len(a.Profiles(self.root).saved),2)
        self.store.commit(remove=self.uid)
        self.assertEqual(list(a.Profiles(self.root).saved),[uid])

    def test_untrusted_skin(self):
        with patch.object(a.request,'build_opener') as opener:
            self.assertEqual(a.avatar({'skins':[dict(state='ACTIVE',url='https://example.org')]}),'')
            opener.assert_not_called()
