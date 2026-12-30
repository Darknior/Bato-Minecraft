"""Pack operations in temporary launchers only. No real accounts, network or game."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pack_manager as pack
import updates as u
from tools import watch_pack as watch


class Pack(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        store = root/'backups/updates'
        self.enterContext(patch.multiple(u, ROOT=root, STORE=store,
            JOURNAL=store/'pending.json', LAST=store/'last.json'))
        self.enterContext(patch.object(u,'client_ready',return_value=True))
        self.enterContext(patch.object(u,'classpath'))
        self.check = self.enterContext(patch.object(u,'compatibility',return_value=[]))
        self.enterContext(patch.object(pack,'pending_engines',return_value=[]))
        self.enterContext(patch.object(pack,'advice',return_value=(8,'Horizon',32,False)))
        u.atomic(root/'base.json',json.dumps(dict(minecraft='26.4.1',fabricloader='0.20.1')).encode())
        u.atomic(root/'logs/updates.log',b'')
        u.atomic(root/'worlds/world/level.dat',b'world')
        self.jar = 'game/mods/iris.jar'
        self.other = 'game/mods/custom.jar'
        u.atomic(u.safe(self.jar),b'original')
        u.atomic(u.safe(self.other),b'untouched')
        self.specs = {self.jar:dict(url='example',digest=u.sha(b'new'))}
        self.enterContext(patch.object(pack,'files',return_value=self.specs))
        self.download = self.enterContext(patch.object(u,'fetch',return_value=b'new'))

    def test_old_preview(self):
        path = u.safe(pack.CAVE_PREVIEW)
        disabled = u.safe(pack.CAVE_PREVIEW+'.disabled')
        u.atomic(path,b'preview')
        with patch.object(pack,'CAVE_DIGESTS',{u.sha(b'preview')}):
            self.check.return_value = ['conflict']
            with self.assertRaisesRegex(ValueError,'conflict'):
                pack.apply('update',str)
            self.assertFalse(disabled.exists())
            self.assertEqual(path.read_bytes(),b'preview')
            self.check.return_value = []
            pack.apply('update',str)
            self.assertFalse(path.exists())
            self.assertEqual(disabled.read_bytes(),b'preview')
            u.atomic(path,b'personal')
            pack.apply('repair',str)
            self.assertEqual(path.read_bytes(),b'personal')

    def test_batch_cleanup(self):
        self.assertEqual(pack.apply('update',str)['missing'],[])
        self.assertEqual(pack.state()['version'],u.PACK['version'])
        pack.apply('repair',str)
        self.download.assert_called_once()
        self.assertEqual(list(u.STORE.iterdir()),[])
        self.assertEqual(u.safe(self.jar).read_bytes(),b'new')
        self.assertEqual((u.ROOT/'worlds/world/level.dat').read_bytes(),b'world')
        self.assertEqual(u.safe(self.other).read_bytes(),b'untouched')

    def test_cache_and_active_only_download_once(self):
        self.specs['game/mods/other.jar'] = dict(self.specs[self.jar])
        pack.apply('update',str)
        self.download.assert_called_once()
        self.assertEqual(u.safe('game/mods/other.jar').read_bytes(),b'new')

    def test_retire_only_unchanged_owned_files(self):
        for name in ('old','edited'):
            self.specs['game/mods/'+name+'.jar'] = dict(self.specs[self.jar])
        pack.apply('update',str)
        u.atomic(u.safe('game/mods/edited.jar'),b'user')
        for name in ('old','edited'):
            del self.specs['game/mods/'+name+'.jar']
        self.assertEqual(pack.inspect_local()['missing'],['game/mods/old.jar'])
        pack.apply('repair',str)
        self.assertFalse(u.safe('game/mods/old.jar').exists())
        self.assertEqual(u.safe('game/mods/edited.jar').read_bytes(),b'user')
        self.assertEqual(u.safe(self.other).read_bytes(),b'untouched')

    def test_interruption(self):
        with patch.object(u,'write_changes',side_effect=KeyboardInterrupt),self.assertRaises(KeyboardInterrupt):
            pack.apply('update',str)
        u.atomic(u.safe(self.jar),b'partial')
        u.recover()
        self.assertEqual(u.safe(self.jar).read_bytes(),b'original')
        self.assertFalse(u.JOURNAL.exists())

    def test_conflict_rolls_back(self):
        self.check.return_value = ['Fabric conflict']
        with self.assertRaisesRegex(ValueError,'Fabric conflict'):
            pack.apply('update',str)
        self.assertEqual(u.safe(self.jar).read_bytes(),b'original')
        self.assertFalse(u.safe(pack.STATE).exists())

    def test_network_digest_space(self):
        self.specs['game/mods/test.jar'] = dict(url='second',digest=u.sha(b'second'))
        for data in ([b'new',OSError('offline')],[b'new',b'bad']):
            self.download.side_effect = data
            with self.assertRaises((OSError,ValueError)):
                pack.apply('update',str)
            self.assertEqual(u.safe(self.jar).read_bytes(),b'original')
        self.download.side_effect = [b'new',b'second']
        with patch.object(pack.shutil,'disk_usage') as disk:
            disk.return_value.free = 0
            with self.assertRaisesRegex(ValueError,'disque'):
                pack.apply('update',str)
        self.assertFalse(u.JOURNAL.exists())

    def test_mojang_outage(self):
        with patch.object(u,'latest_minecraft',side_effect=OSError):
            result = pack.check()
        self.assertIsNone(result['latest'])
        self.assertEqual(result['missing'],[self.jar])

    def test_ram_is_advice(self):
        with patch.object(pack,'memory',return_value=8),patch.object(u,'hd_memory',return_value=False):
            self.assertEqual(u.tier_size('R3'),32)


class Watch(unittest.TestCase):
    def test_watch_matches_distribution(self):
        watch_config = u.read(watch.ROOT/'tools/pack-watch.json')
        for field in ('version', 'minecraft'):
            self.assertEqual(watch_config[field], u.PACK[field])


    def test_independent_release(self):
        config = dict(minecraft='26.4.1',version='0.6.0',
                      sources={'Physics':['mod','mod','a','Water']})
        def get(url):
            if url == watch.MOJANG:
                return {'latest':{'release':'26.4.1'}}
            return [dict(id=i,version_number=i,version_type='release',date_published=i,
                         loaders=['fabric'],game_versions=['26.4.1']) for i in 'ab']
        with patch.object(watch,'get',get):
            _,changes,errors = watch.report(config)
        self.assertEqual((changes,errors),(['Physics'],[]))

    def test_minecraft_alert_and_offline(self):
        config = dict(minecraft='26.4.1',version='0.6.0',
                      sources={'Iris':['mod','mod','a','Shader']})
        with patch.object(watch,'get',side_effect=[{'latest':{'release':'26.5'}},OSError('offline')]):
            _,changes,errors = watch.report(config)
        self.assertEqual(changes,['Minecraft'])
        self.assertIn('Iris',errors[0])
