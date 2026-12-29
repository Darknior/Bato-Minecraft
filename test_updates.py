"""Offline release and recovery tests. No network or player data."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import updates as u


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for path, value in files.items():
            z.writestr(path, value if isinstance(value, bytes) else json.dumps(value))
    return stream.getvalue()


def mod(k, v, mc='26.3.x'):
    return archive({
        'fabric.mod.json': {
            'id': k,
            'version': v,
            'depends': {
                'minecraft': mc
            }
        },
        'net/irisshaders/iris/pipeline/PipelineManager.class': b'selectView'
    })


class Updates(unittest.TestCase):
    def test_test_overlay_repair(self):
        (self.root / 'run-dev').touch()
        key = 'couchcraft_omega'
        target = self.root / 'game/mods/omega.jar'
        (target.parent / (key + '.jar')).rename(target)
        good = target.read_bytes()
        stale = mod(key, '0.2.0+lab.8', '~26.2')
        u.atomic(target, stale)
        pkg = self.root / 'packages/omega.jar'
        u.atomic(pkg, stale)
        spec = {'package': pkg.name, 'digest': u.sha(good)}
        u.atomic(self.root / 'install-lock.json', json.dumps({'files': {key: spec}}).encode())
        with self.assertRaises(ValueError):
            u.check_test_runtime()
        self.assertEqual(target.read_bytes(), stale)
        u.atomic(pkg, good)
        u.check_test_runtime()
        self.assertEqual(target.read_bytes(), good)
        u.check_test_runtime()
        self.assertEqual(len(list(u.STORE.glob('*/manifest.json'))), 1)

    def test_texture_install_update_restore(self):
        pack = archive({'pack.mcmeta': {'pack': {}}, 'assets/minecraft/textures/block/test.png': b'test'})
        cfg = self.root / 'game/options.txt'
        cfg.write_text('fov:0.6\nresourcePacks:["vanilla","file/custom.zip"]\n')
        item = dict(key='texture', version='1.5', digest=hashlib.sha512(pack).hexdigest(),
                    url=f'https://cdn.modrinth.com/data/{u.TEXTURE_PROJECT}/versions/example/pack.zip')
        with patch.object(u, 'fetch', return_value=pack):
            with self.assertRaises(ValueError):
                u.prepare(dict(item, digest='bad'))
            u.apply(u.prepare(item))
            original = cfg.read_text()
            self.assertIn('file/custom.zip', original)
            self.assertIn(u.texture_name('1.5'), original)
            u.apply(u.prepare(dict(item, version='1.6')))
            self.assertIn(u.texture_name('1.6'), cfg.read_text())
            u.apply(u.prepare(u.history('texture')[0]))
            self.assertEqual(cfg.read_text(), original)
            cfg.write_text('resourcePacks:["vanilla"]\n')
            u.apply(u.prepare(dict(item, version='1.7')))
            self.assertEqual(cfg.read_text(), 'resourcePacks:["vanilla"]\n')

    def test_release_build_metadata(self):
        for repo, name, version in [('Iris', 'iris-1.12.3_mc26.3.lab.1.jar', '1.12.3+mc26.3.lab.1'),
                                    ('Bato-Minecraft', 'sodium-fabric-0.9.4_mc26.3.lab.2.jar', '0.9.4+mc26.3.lab.2'),
                                    ('CouchcraftOmegaIris', 'couchcraft-omega-0.2.0_lab.1.jar', '0.2.0+lab.1')]:
            url = f'https://github.com/Darknior/{repo}/releases/download/lab-v0.1.0/{name}'
            release = dict(draft=False, prerelease=False, tag_name='lab-v0.1.0',
                           assets=[dict(name=name, browser_download_url=url)])
            self.assertEqual(next(u.release_items(repo, release))['version'], version)


    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        store = self.root / 'backups/updates'
        env = patch.multiple(u,
                             ROOT=self.root,
                             STORE=store,
                             LAST=store / 'last.json',
                             JOURNAL=store / 'pending.json')
        env.start()
        self.addCleanup(env.stop)
        for k in u.MODS:
            u.atomic(self.root / f'game/mods/{k}.jar', mod(k, '1.0'))
        for p, data in {
                'base.json': {
                    'minecraft': '26.3',
                    'fabricloader': '0.20.1'
                },
                'shared/versions/26.3/26.3.json': {
                    'id': '26.3',
                    'type': 'release',
                    'assetIndex': {
                        'id': '34'
                    },
                    'libraries': [],
                    'javaVersion': {
                        'majorVersion': 25
                    }
                },
                'shared/loaders/0.20.1/loader.json': {
                    'libraries': []
                },
                'shared/versions/26.3/26.3.jar': {},
                'shared/assets/indexes/34.json': {}
        }.items():
            u.atomic(self.root / p, json.dumps(data).encode())
        u.atomic(self.root / 'shared/versions/26.3/26.3.jar', archive({'version.json': {'id': '26.3'}}))
        u.atomic(self.root / 'runtime/java/current/release', b'JAVA_VERSION="25.0.5"')
        u.atomic(self.root / 'game/shaderpacks/ComplementaryUnbound_r1.0.zip', archive({'shaders/file': b'x'}))
        u.atomic(self.root / 'game/config/iris.properties', b'shaderPack=ComplementaryUnbound_r1.0.zip')
        u.atomic(self.root / 'worlds/original/level.dat', b'original')
        (self.root / 'logs').mkdir()

    def prepare(self, k, data, name):
        repo = u.COMP[k][1]
        url = f'https://github.com/Darknior/{repo}/releases/download/v2/{name}'
        asset = dict(name=name, browser_download_url=url, digest='sha256:' + u.sha(data))
        release = dict(tag_name='v2', prerelease=False, draft=False, assets=[asset])
        with patch.object(u, 'fetch', return_value=data):
            return u.prepare(next(u.release_items(repo, release)))

    def test_alpine_standalone(self):
        self.enterContext(patch.object(u, "base", return_value=("26.4.1", "0.20.1")))
        data = (Path(__file__).parent / u.ALPINE_SOURCE).read_bytes()
        u.atomic(self.root / u.ALPINE_SOURCE, data)
        for rel in u.REALISM:
            if rel not in u.PATRIX:
                self.enterContext(patch.dict(u.REALISM, {rel: (None, 4, u.sha(b'test'))}))
                u.atomic(self.root / 'visuals' / Path(rel).name, b'test')
        with patch.object(u, 'fetch', side_effect=AssertionError):
            u.apply_graphics(5, 'alpine')
        self.assertEqual((self.root / u.ALPINE).read_bytes(), data)
        self.assertEqual(u.active_patrix(self.root), 'alpine')
        self.assertNotIn('Patrix', (self.root / 'game/options.txt').read_text())
        self.assertFalse(any((self.root / p).exists() for p in u.PATRIX))

    def test_independent_givre(self):
        data = (Path(__file__).parent / u.GIVRE_SOURCE).read_bytes()
        u.atomic(self.root / u.GIVRE_SOURCE, data)
        self.assertEqual(u.sha(data), u.GIVRE_SHA)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertIsNone(z.testzip())
            self.assertTrue(all(n in ('pack.mcmeta', 'assets/minecraft/models/block/jukebox.json') or n.startswith(('assets/minecraft/textures/', 'assets/minecraft/optifine/ctm/givre/', 'assets/minecraft/optifine/random/entity/villager/'))
                                for n in z.namelist()))
        changes = {}
        packs = ['vanilla']
        u.add_givre(packs, changes)
        self.assertEqual(packs, ['vanilla','file/Bato-Givre-Village.zip'])
        self.assertEqual(changes, {u.GIVRE:data})
        u.write_changes(changes)
        self.assertIn(u.GIVRE_VERSION,dict(u.visual_status())['Bato · Givre & Village'])
        u.atomic(self.root / u.GIVRE_SOURCE, b'invalid')
        with self.assertRaises(ValueError):
            u.add_givre([], {})
        self.assertEqual(u.safe(u.GIVRE).read_bytes(),data)

    def test_base_presets_remove_culling(self):
        for name in ('DEVELOPMENT.txt', 'visuals/trial-ec.jar'):
            u.atomic(self.root/name, b'fixture')
        with patch.object(u, 'TRIAL_SHA', u.sha(b'fixture')), patch.object(u, 'graphics_changes', side_effect=lambda *a: {}):
            for index in range(5):
                with self.subTest(preset=u.PRESETS[index][0]):
                    u.atomic(u.safe(u.TRIAL_MOD), b'fixture')
                    u.apply_graphics(index)
                    self.assertFalse(u.safe(u.TRIAL_MOD).exists())
                    self.assertFalse(u.safe(u.TRIAL_STATE).exists())
                    self.assertTrue((self.root/'visuals/trial-ec.jar').is_file())

    def test_optional_private_code(self):
        key = self.root / u.PRIVATE_KEY
        self.assertFalse(u.private_folder())
        with patch.object(u, 'private_open', return_value=io.BytesIO(b'Bato-Minecraft-v1\n')):
            u.activate_private('abcd-EFGH')
        self.assertEqual(u.private_folder(), u.sha(b'bato-minecraft-v1:ABCDEFGH'))
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        saved = key.read_bytes()
        with patch.object(u, 'private_open', return_value=io.BytesIO(b'<html>')):
            with self.assertRaises(ValueError):
                u.activate_private('ABCDE1234567')
        self.assertEqual(key.read_bytes(), saved)
        with self.assertRaises(ValueError):
            u.activate_private('1234567')
        with self.assertRaises(ValueError):
            u.DirectOnly().redirect_request(None)
        with self.assertRaises(ValueError):
            u.private_open(u.private_folder(), '../outside')

    def test_pro_install_and_cache(self):
        pro = b'private build'
        self.enterContext(patch.object(u, 'PRO_SHA256', u.sha(pro)))
        self.enterContext(patch.object(u, 'PRO_SIZE', len(pro)))
        self.enterContext(patch.object(u, 'hd_memory', return_value=False))
        self.assertFalse(u.missing_hd('R2'))
        u.atomic(self.root / u.PRIVATE_KEY, b'a'*64)
        for name in u.PATRIX:
            u.atomic(self.root / name, b'installed')
        with patch.object(u, 'private_open', return_value=io.BytesIO(pro)) as fetch:
            u.install_hd('R2',lambda event:None)
            u.install_hd('R2',lambda event:None)
            fetch.assert_called_once_with('a'*64, u.PRO_FILE)
        self.assertEqual((self.root/'visuals'/u.PRO_FILE).read_bytes(), pro)

    def test_on_demand(self):
        self.assertEqual(set(u.PATRIX_HD), {128, 256})
        self.assertEqual([sum(n for n, _ in files.values()) for files in u.PATRIX_HD.values()],
                         [818763969, 2851536673])
        raw = b'x'*(u.MiB+1)
        files = {path:(len(raw),u.sha(raw)) for path in u.PATRIX_HD[128]}
        self.enterContext(patch.object(u, 'PATRIX_HD', {128:files}))
        self.enterContext(patch.object(u, 'hd_memory', return_value=True))
        requests, events = [], []
        def fetch(folder, name):
            requests.append(name)
            return io.BytesIO(raw)
        self.enterContext(patch.object(u, 'private_open', fetch))
        self.assertFalse(u.missing_hd('R1'))
        self.assertEqual(len(u.missing_hd('R2')),5)
        self.assertFalse(requests)
        first, second, *_ = files
        u.atomic(self.root / first,raw)
        u.atomic(self.root / 'visuals' / Path(second).name,raw)
        u.install_hd('R2',events.append)
        self.assertEqual(len(requests),3)
        self.assertTrue(all('128x' in url for url in requests))
        self.assertFalse(u.missing_hd('R2'))
        self.assertEqual(events[-1][:2],(4*len(raw),4*len(raw)))
        self.assertEqual([v[0] for v in events],sorted(v[0] for v in events))
        self.assertTrue(u.hd_complete(128,verify=True))

    def test_failed_hd(self):
        path = next(iter(u.PATRIX_HD[256]))
        self.enterContext(patch.object(u, 'PATRIX_HD', {256:{path:(2,u.sha(b'ab'))}}))
        with patch.object(u, 'hd_memory', return_value=False):
            self.assertFalse(u.missing_hd('R3'))
        self.enterContext(patch.object(u, 'hd_memory', return_value=True))
        for bad in (b'a', b'xx', b'abc'):
            with patch.object(u, 'private_open',return_value=io.BytesIO(bad)):
                with self.assertRaises(ValueError):
                    u.install_hd('R3',lambda event:None)
            self.assertFalse((self.root/path).exists())
        with patch.object(u.urllib.request,'urlopen',side_effect=OSError):
            with self.assertRaisesRegex(ValueError,'Code privé requis'):
                u.install_hd('R3',lambda event:None)
        self.assertFalse((self.root/path).exists())

    def test_visual_base(self):
        raw = b'fixture'
        with patch.dict(u.REALISM,{path:(path,len(raw),u.sha(raw)) for path in u.PATRIX}), \
             patch.object(u,'TRIAL_SHA',u.sha(raw)),patch.object(u,'fetch',return_value=raw) as fetch:
            u.install_visual_base(self.root,lambda msg:None)
            self.assertEqual([c.args[0] for c in fetch.call_args_list],[*u.PATRIX,u.EC_URL])
            u.install_visual_base(self.root,lambda msg:None)
            self.assertEqual(fetch.call_count,5)

    def test_tier_warning(self):
        self.enterContext(patch.object(u, 'PRO_SIZE', 3))
        self.enterContext(patch.object(u, 'hd_memory', return_value=True))
        self.enterContext(patch.dict(u.PATRIX_HD, {128: {'pack.zip': (1, '')}}))
        self.assertIsNone(u.tier_warning('R1'))
        self.assertEqual(u.tier_warning('R2'), (128, False, False, 32))
        u.atomic(self.root/'pack.zip', b'x')
        self.assertEqual(u.tier_warning('R2'), (128, True, False, 128))
        u.atomic(self.root/'visuals'/u.PRO_FILE, b'pro')
        self.assertIsNone(u.tier_warning('R2'))
        self.assertEqual(u.tier_warning('R3'), (256, False, True, 128))
        u.hd_memory.return_value = False
        self.assertIsNone(u.tier_warning('R2'))
        self.assertEqual(u.tier_warning('R3'), (256, False, True, 32))

    def test_named_tiers(self):
        for name in ('run-dev', 'DEVELOPMENT.txt', 'java.template', 'visuals/trial-ec.jar'):
            u.atomic(self.root/name, b'fixture')
        self.enterContext(patch.object(u, 'TRIAL_SHA', u.sha(b'fixture')))
        self.enterContext(patch.object(u, 'hd_complete', return_value=True))
        self.enterContext(patch.object(u, 'graphics_changes', return_value={}))
        self.enterContext(patch.object(u, 'PRO_SIZE', 3))
        u.atomic(self.root/'visuals'/u.PRO_FILE, b'pro')
        u.atomic(self.root/u.PHYSICS_CONFIG, b'{"bannerPhysics":false,"smokeMode":"OFF"}')
        def options(index, size):
            return {'game/options.txt': f'preferredGraphicsBackend:"default"\nresourcePacks:["file/Patrix_26.3_{size}x_basic.zip"]\n'.encode()}
        u.graphics_changes.side_effect = options

        for key, n in zip(u.TIERS, (32,128,256)):
            u.apply_graphics(5, key)
            self.assertEqual(u.selected_trial(self.root), key)
            self.assertEqual(u.active_patrix(self.root), n)
            self.assertTrue(u.safe(u.TRIAL_MOD).exists())
            cfg = u.read(u.safe(u.PHYSICS_CONFIG))
            self.assertEqual(cfg['oceanRenderer'], int(key == "R3"))
            self.assertEqual(cfg['oceanPhysics'], key != "R1")
            self.assertIn(f"renderDistance:{u.TIERS[key][1]}", u.safe("game/options.txt").read_text().splitlines())
        u.apply_graphics(0)
        self.assertFalse(u.safe(u.TRIAL_MOD).exists())
        self.assertFalse(u.safe(u.TRIAL_STATE).exists())
        u.hd_complete.side_effect = lambda n: n == 128
        self.assertEqual(u.tier_size("R2"), 128)
        u.hd_complete.side_effect = lambda n: False
        self.assertEqual(u.tier_size("R3"), 32)

    def test_temporary_profiles(self):
        for name in ('run-dev', 'DEVELOPMENT.txt', 'java.template', 'visuals/trial-ec.jar'):
            u.atomic(self.root/name, b'fixture')
        self.enterContext(patch.object(u, 'TRIAL_SHA', u.sha(b'fixture')))
        self.enterContext(patch.object(u, 'hd_complete', return_value=True))
        self.enterContext(patch.object(u, 'graphics_changes', return_value={}))
        self.enterContext(patch.object(u, 'PRO_SIZE', 3))
        u.atomic(self.root/'visuals'/u.PRO_FILE, b'pro')
        u.atomic(self.root/u.PHYSICS_CONFIG, b'{"bannerPhysics":false,"smokeMode":"OFF"}')
        def options(index, size):
            return {'game/options.txt': b'preferredGraphicsBackend:"default"\nresourcePacks:["file/Patrix_26.3_128x_basic.zip"]\n'}
        u.graphics_changes.side_effect = options
        for key in u.TRIALS:
            u.apply_graphics(5, key)
            self.assertEqual(u.selected_trial(self.root), key)
            cfg = u.read(u.safe(u.PHYSICS_CONFIG))
            self.assertEqual(cfg.get('smokeParticleLimit'), {'5':700,'6':None}.get(key[1],1600))
            self.assertEqual(cfg.get('smokeVolumeShadow'), False if key[1]=='5' else None)
            self.assertEqual(cfg.get('smokeDensity'), None if key[1] in '56' else 1.15)
            self.assertEqual(u.safe(u.TRIAL_MOD).exists(), key[1]=='2')
            self.assertEqual('-Dcouchcraft.fixedCloth=true' in u.java_options(self.root),key[1] in '36')
            self.assertEqual('-Dcouchcraft.fullFrames=true' in u.java_options(self.root),key[1] in '46')
            self.assertEqual(u.read(u.safe(u.PHYSICS_CONFIG))['smokeMode'],
                             'VOLUMETRIC' if key[1] in '56' else 'PIXELATED')
        u.apply_graphics(5, 128)
        self.assertIsNone(u.selected_trial(self.root))
        self.assertEqual(u.read(u.safe(u.PHYSICS_CONFIG)), dict(bannerPhysics=False, smokeMode='OFF'))

    def test_graphics_profiles(self):
        self.enterContext(patch.object(u, "base", return_value=("26.4.1", "0.20.1")))
        opts = self.root / 'game/options.txt'
        iris = self.root / 'game/config/iris.properties'
        opts.write_text('fov:0.7\npreferredGraphicsBackend:"opengl"\nrenderDistance:9\n')
        u.atomic(self.root / 'game/resourcepacks' / u.texture_name('1.5.2.7'), b'pack')
        for rel, (_, _, digest) in u.REALISM.items():
            raw = archive({'assets/minecraft/models/block/granite2.json': {'textures': {'all':'block/granite'}}}) if rel in u.PATRIX else b'fixture'
            self.enterContext(patch.dict(u.REALISM, {rel: ('https://example.invalid', len(raw), u.sha(raw))}))
            u.atomic(self.root / 'visuals' / Path(rel).name, raw)
        for index, (_, view, sim, hd, light, _) in enumerate(u.PRESETS):
            u.apply_graphics(index)
            text = opts.read_text()
            self.assertEqual(text.count('renderDistance:'), 1)
            self.assertIn(f'renderDistance:{view}\n', text)
            self.assertIn(f'simulationDistance:{sim}\n', text)
            self.assertEqual('Default HD' in text, hd)
            self.assertIn('enableShaders=' + str(light).lower(), iris.read_text())
            self.assertIn('fov:0.7\npreferredGraphicsBackend:"opengl"', text)
            self.assertFalse(u.JOURNAL.exists())
        self.assertEqual((self.root / 'worlds/original/level.dat').read_bytes(), b'original')

        self.assertIn('renderDistance:32\n', opts.read_text())
        values = dict(line.split(':', 1) for line in opts.read_text().splitlines())
        layers = ['file/' + Path(x).name for x in u.PATRIX]
        self.assertEqual(len(layers), 4)
        self.assertEqual(json.loads(values['resourcePacks']), ['vanilla', *layers, 'file/' + Path(u.PARTICLES).name, 'continuity:glass_pane_culling_fix'])
        self.assertEqual(json.loads(values['incompatibleResourcePacks']), layers)
        self.assertTrue((self.root / 'game/mods/bato-emf.jar').exists())
        self.assertIn('NORMAL_MAP=true', (self.root/'game/shaderpacks/Derivative.zip.txt').read_text())
        config = (self.root/'game/shaderpacks/Derivative.zip.txt').read_text()
        self.assertIn('SPECULAR_MAP=true', config)
        self.assertIn('REFLECTION_FILTER=false', config)
        with zipfile.ZipFile(self.root / u.PARTICLES) as z:
            self.assertEqual(json.loads(z.read('assets/minecraft/models/block/granite2.json'))['textures']['particle'], '#all')
        self.assertIn('simulationDistance:12\n', opts.read_text())
        self.assertIn('Derivative.zip', iris.read_text())
        managed = [self.root / p for p in u.REALISM if p.endswith('.jar')]
        self.assertTrue(all(p.exists() for p in managed))
        raw = archive({})
        sets = {n: dict.fromkeys(files, (len(raw), u.sha(raw))) for n, files in u.PATRIX_HD.items()}
        for size in sets:
            name = f'textures/Bato-Givre-Village-{size}x.zip'
            u.atomic(self.root / name, (Path(__file__).parent / name).read_bytes())
        with patch.object(u, 'hd_memory', return_value=True), patch.object(u, 'PATRIX_HD', sets):
            for n, files in sets.items():
                for rel in files:
                    u.atomic(self.root / rel, raw)
                u.apply_graphics(5, n)
                active = json.loads(dict(line.split(':', 1) for line in opts.read_text().splitlines())['resourcePacks'])
                self.assertEqual(active[1:-3], ['file/' + Path(x).name for x in (*files, u.PATRIX[-1])])
                self.assertEqual(active[-3], 'file/Bato-Givre-Village.zip')
                self.assertEqual(u.sha(u.safe(u.GIVRE).read_bytes()), u.GIVRE_HASHES[str(n)])
                self.assertEqual(u.active_patrix(self.root), n)
                u.atomic(self.root / rel, b'x' * len(raw))
                before = opts.read_bytes()
                with self.assertRaisesRegex(ValueError,'modifié'):
                    u.apply_graphics(5, n)
                self.assertEqual(opts.read_bytes(), before)
                self.assertEqual((self.root / rel).read_bytes(), b'x' * len(raw))
        u.apply_graphics(1)
        self.assertFalse(any(p.exists() for p in managed))
        self.assertNotIn('Patrix', opts.read_text())
        self.assertTrue((self.root / 'game/mods/iris.jar').exists())

    def test_private_texture_set(self):
        raw = archive({})
        (self.root/'java.template').write_text('-Xmx4096M')
        self.enterContext(patch.object(u, 'hd_memory', return_value=True))
        self.enterContext(patch.object(u, 'PATRIX_HD', {n: dict.fromkeys(files, (len(raw), u.sha(raw))) for n, files in u.PATRIX_HD.items()}))
        for n, files in u.PATRIX_HD.items():
            self.assertEqual(len(files), 5)
            for rel in files:
                self.assertFalse(u.hd_complete(n))
                u.atomic(self.root / rel, raw)
            self.assertTrue(u.hd_complete(n, verify=True))
            self.assertIn('Patreon', dict(u.visual_status())[f'Patrix {n}×'])
            u.atomic(self.root / rel, b'x' * len(raw))
            self.assertFalse(u.hd_complete(n, verify=True))
        for size, heap in [(32, 4096), (128, 10240), (256, 10240)]:
            (self.root/'game/options.txt').write_text(f'resourcePacks:["file/Patrix_26.3_{size}x_basic.zip"]')
            self.assertEqual(u.active_patrix(self.root), size)
            self.assertEqual(u.java_options(self.root), [f'-Xmx{heap}M'])
        with patch.object(u, 'hd_memory', return_value=False):
            self.assertFalse(u.hd_complete(256))
            self.assertEqual(u.java_options(self.root), ['-Xmx4096M'])

    def test_loader_supplies_mixinextras(self):
        u.atomic(self.root / 'game/mods/lithium.jar', archive({'fabric.mod.json': {
            'id': 'lithium', 'version': '1.0', 'depends': {'mixinextras': '>=0.5.5'}}}))
        self.assertTrue(any('mixinextras' in m for m in u.compatibility('texture', '1.0')))
        nested = 'META-INF/jars/mixinextras.jar'
        v = u.base()[1]
        loader = self.root / f'shared/loaders/{v}/libraries/net/fabricmc/fabric-loader/{v}/fabric-loader-{v}.jar'
        u.atomic(loader, archive({'fabric.mod.json': {'jars': [{'file': nested}]}, nested: mod('mixinextras','0.5.5')}))
        self.assertFalse(any('mixinextras' in m for m in u.compatibility('texture', '1.0')))

    def test_etf_multiline_description(self):
        file = archive({'fabric.mod.json': b'{"id":"entity_texture_features","description":"one\ntwo"}'})
        self.assertEqual(u.modmeta(file)['id'], 'entity_texture_features')

    def test_unknown_derivative_layout(self):
        with self.assertRaises(ValueError):
            u.derivative_ocean(archive({'shaders/program/Gbuffers/Water.vert': b'unexpected'}))

    def test_local_physics_pro(self):
        self.enterContext(patch.object(u, "base", return_value=("26.4.1", "0.20.1")))
        for rel in u.REALISM:
            data = archive({}) if rel in u.PATRIX else b'lite'
            self.enterContext(patch.dict(u.REALISM, {rel: ('unused', len(data), u.sha(data))}))
            u.atomic(self.root / 'visuals' / Path(rel).name, data)
        shader = 'game/shaderpacks/Derivative.zip'
        raw = archive({'shaders/program/Gbuffers/Water.vert': b'viewPos = gl_ModelViewMatrix * gl_Vertex;',
                       'shaders/program/Gbuffers/Water.frag': b'if (materialIDs == 17u) normalData = FixWaterNormal'})
        self.enterContext(patch.dict(u.REALISM, {shader: ('unused', len(raw), u.sha(raw))}))
        u.atomic(self.root / 'visuals/Derivative.zip', raw)
        active = self.root / u.PHYSICS
        local = self.root / 'visuals' / u.PRO_FILE
        with patch.object(u, 'PRO_SIZE', 3), patch.object(u, 'PRO_SHA256', u.sha(b'pro')), \
                patch.object(u, 'fetch', side_effect=AssertionError):
            u.apply_graphics(5)
            u.atomic(local, b'bad')
            with self.assertRaises(ValueError):
                u.apply_graphics(5)
            self.assertEqual(active.read_bytes(), b'lite')
            config = self.root / u.PHYSICS_CONFIG
            u.atomic(config, b'{"oceanPhysics":true,"other":2}')
            u.atomic(local, b'pro')
            u.apply_graphics(5)
            self.assertEqual(u.read(config), {'oceanPhysics': True, 'oceanRainDropParticles': True, 'bannerPhysicsRange': 12, 'other': 2, 'smokeMode': 'PIXELATED'})
            for backend, source, expected in [('opengl','VOLUMETRIC','VOLUMETRIC'),
                                              ('vulkan','VOLUMETRIC','PIXELATED'),
                                              ('vulkan','OFF','OFF')]:
                u.atomic(config, json.dumps(dict(bannerPhysics=False, smokeMode=source)).encode())
                u.atomic(self.root/'game/options.txt', f'preferredGraphicsBackend:"{backend}"'.encode())
                u.apply_graphics(5)
                self.assertEqual(u.read(config)['smokeMode'], expected)
                self.assertFalse(u.read(config)['bannerPhysics'])
            self.assertEqual((self.root / shader).read_bytes(), raw)
            self.assertIn('Derivative-Pro.zip', (self.root/'game/config/iris.properties').read_text())
            with zipfile.ZipFile(self.root/'game/shaderpacks/Derivative-Pro.zip') as z:
                self.assertIn(b'physics_oceanVertex', z.read('shaders/program/Gbuffers/Water.vert'))
                self.assertIn(b'physics_oceanFragment', z.read('shaders/program/Gbuffers/Water.frag'))
            self.assertIn('Physics Mod Pro', dict(u.visual_status()))
            u.apply_graphics(1)
            self.assertFalse(active.exists())
            u.apply_graphics(5)
            self.assertEqual(active.read_bytes(), b'pro')
            local.unlink()
            u.apply_graphics(5)
            self.assertEqual(active.read_bytes(), b'lite')

    def test_realism_integrity(self):
        self.enterContext(patch.object(u, 'base', return_value=('26.4.1', '0.20.1')))
        with patch.object(u, 'fetch', return_value=b'bad'), self.assertRaises(ValueError):
            u.apply_graphics(5)
        self.assertFalse(any((self.root / p).exists() for p in u.REALISM))
        path = self.root / 'game/mods/bato-lithium.jar'
        u.atomic(path, b'custom')
        with self.assertRaises(ValueError):
            u.apply_graphics(0)
        self.assertEqual(path.read_bytes(), b'custom')

    def test_graphics_missing_pack_and_rollback(self):
        opts = self.root / 'game/options.txt'
        opts.write_text('renderDistance:9\n')
        with self.assertRaises(ValueError):
            u.apply_graphics(4)
        write = u.write_changes
        def fail_once(changes):
            if opts.read_text() == 'renderDistance:9\n':
                opts.write_text('partial')
                raise OSError()
            write(changes)
        with patch.object(u, 'write_changes', fail_once), self.assertRaises(OSError):
            u.apply_graphics(0)
        self.assertEqual(opts.read_text(), 'renderDistance:9\n')
        self.assertFalse(u.JOURNAL.exists())

    def test_texture_version_warning(self):
        pack = self.root / 'game/resourcepacks' / u.texture_name('1.5.2.7')
        u.atomic(pack, b'pack')
        self.assertFalse(any('Default HD' in issue for issue in u.compatibility('minecraft', '26.4.1')))
        issues = u.compatibility('minecraft', '26.5')
        self.assertTrue(any('Default HD' in issue for issue in issues))
        self.assertFalse(u.compatibility('texture', '1.5.2.7'))

    def test_change_and_revert(self):
        ready = self.prepare('iris', mod('iris', '2.0'), 'iris-2.0.jar')
        self.assertFalse(ready[2])
        self.assertEqual(u.apply(ready)['iris'], '2.0')
        self.assertEqual(u.apply(u.prepare(u.history('iris')[0]))['iris'], '1.0')

    def test_batch_rechecks_conflicts_and_continues(self):
        offers = [dict(key=k, version='2.0') for k in
                  ('iris', 'sodium', 'shader', 'texture', 'fabric-api')]
        calls = []

        def payload(item):
            key = item['key']
            if key == 'texture':
                raise OSError('Interrupted download')
            if key == 'shader':
                return archive({'shaders/test.fsh': b''})
            if key == 'sodium':
                self.assertEqual(u.installed()['iris'], '2.0')
            return mod(key, '2.0')

        with patch.object(u, 'download', side_effect=payload):
            result, skipped = u.apply_compatible(offers, calls.append)
        self.assertEqual(len(calls), 5)
        self.assertEqual(skipped, [u.COMP[k][0] for k in ('sodium', 'shader', 'texture')])
        self.assertEqual(result['iris'], '2.0')
        self.assertEqual(result['fabric-api'], '2.0')
        self.assertEqual(result['sodium'], '1.0')
        self.assertEqual(len(u.history('iris')), 1)

    def test_single_offer(self):
        with patch.object(u, 'download', return_value=mod('iris', '2.0')):
            current, skipped = u.apply_compatible([dict(key='iris', version='2.0')], lambda _: None)
        self.assertEqual(current['iris'], '2.0')
        self.assertFalse(skipped)

    def test_force(self):
        ready = self.prepare('iris', mod('iris', '2.0', '>=27'), 'iris-2.0.jar')
        self.assertTrue(ready[2])
        with self.assertRaises(ValueError):
            u.apply(ready)
        self.assertEqual(u.installed()['iris'], '1.0')
        self.assertEqual(u.apply(ready, True)['iris'], '2.0')

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            self.prepare('iris', mod('sodium', '2.0'), 'iris-2.0.jar')
        with self.assertRaises(ValueError):
            u.safe('game/mods/../../base.json')
        with self.assertRaises(ValueError):
            u.download(dict(key='iris', url='https://invalid/', digest=''))

    def test_failed_install(self):
        ready = self.prepare('iris', mod('iris', '2.0'), 'iris-2.0.jar')
        with patch.object(u, 'classpath', side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                u.apply(ready)
        self.assertEqual(u.installed()['iris'], '1.0')
        self.assertFalse(u.JOURNAL.exists())

    def test_power_loss(self):
        rel = 'game/mods/iris.jar'
        before = u.snapshot([rel])
        u.atomic(u.JOURNAL, json.dumps(dict(before=before, prior=None)).encode())
        u.atomic(self.root / rel, b'broken')
        u.recover()
        self.assertEqual(u.installed()['iris'], '1.0')

    def test_shader(self):
        ready = self.prepare('shader', archive({'shaders/file': b'x'}), 'ComplementaryUnbound_r2.0.zip')
        self.assertTrue(ready[2])
        self.assertEqual(u.apply(ready, True)['shader'], '2.0')
        self.assertEqual(u.apply(u.prepare(u.history('shader')[0]), True)['shader'], '1.0')
        self.assertIn(b'1.0.zip', (self.root / 'game/config/iris.properties').read_bytes())

    def test_loader(self):
        data = archive({
            'loader.json': {
                'libraries': [{
                    'name': 'net.fabricmc:fabric-loader:0.21'
                }]
            },
            'libraries/net/fabricmc/fabric-loader/0.21/fabric-loader-0.21.jar': b'test'
        })
        ready = self.prepare('fabricloader', data, 'fabric-loader-0.21.zip')
        self.assertEqual(u.apply(ready)['fabricloader'], '0.21')
        self.assertEqual(u.apply(u.prepare(u.history('fabricloader')[0]))['fabricloader'], '0.20.1')

    def test_mojang_stable_only(self):
        versions = [dict(id=v, type=t, url='url', sha1='abc') for v, t in [
            ('26.5', 'snapshot'), ('26.4.1', 'release'), ('26.3', 'release')]]
        manifest = dict(latest={'release':'26.4.1'}, versions=versions)
        with patch.object(u, 'fetch', return_value=json.dumps(manifest)):
            self.assertEqual([x['version'] for x in u.minecraft_catalog()], ['26.4.1', '26.3'])

    def test_cancel_download_and_resume(self):
        class Stream(io.BytesIO):
            def read(self, size):
                u.stop_install.set()
                return super().read(size)
        data = b'x' * 200000
        self.addCleanup(u.stop_install.clear)
        with self.assertRaises(u.futures.CancelledError):
            u.read_download(Stream(data), len(data))
        with self.assertRaises(u.futures.CancelledError):
            u.populate_cache([(self.root/'file', 'https://example.org/a', '0'*40, 100)], 'example.org')
        self.assertFalse((self.root/'file').exists())
        u.stop_install.clear()
        self.assertEqual(u.read_download(io.BytesIO(data), len(data)), data)
        with self.assertRaises(ValueError):
            u.read_download(io.BytesIO(data), len(data)-1)

    def test_cache_integrity_and_resume(self):
        import sys
        data = b'verified'
        path = self.root / 'cache/asset'
        item = path, 'https://example.org/item', hashlib.sha1(data).hexdigest(), 64
        with patch.dict(sys.modules, {'urllib3': None}), patch.object(u, 'fetch', return_value=data) as get:
            with patch.object(u.os, 'fsync') as sync:
                u.populate_cache([item], 'example.org')
                sync.assert_not_called()
            self.assertEqual(path.read_bytes(), data)
            u.populate_cache([item], 'example.org')
            get.assert_called_once()
            path.write_bytes(b'wrong')
            get.return_value = b'bad download'
            with self.assertRaises(ValueError):
                u.populate_cache([item], 'example.org')
            self.assertEqual(path.read_bytes(), b'wrong')
            get.return_value = data
            u.populate_cache([item], 'example.org')
            self.assertEqual(path.read_bytes(), data)
            with self.assertRaises(ValueError):
                u.populate_cache([item], 'invalid.example.org')

    def test_cache_write_failure(self):
        path = self.root / 'cache/asset'
        with patch.object(u.os, 'replace', side_effect=OSError), self.assertRaises(OSError):
            u.atomic(path, b'data', durable=False)
        self.assertFalse(list(path.parent.iterdir()))
        with patch.object(u.os, 'fsync') as sync:
            u.atomic(path, b'data')
            self.assertEqual(sync.call_count, 2)

    def test_game(self):
        jar = archive({'version.json': {'id': '26.4'}})
        index = json.dumps({'objects': {}}).encode()

        def info(host, content):
            return dict(url='https://' + host + '/test', sha1=hashlib.sha1(content).hexdigest())

        meta = dict(id='26.4',
                    type='release',
                    javaVersion={'majorVersion': 25},
                    libraries=[],
                    downloads={'client': info('piston-data.mojang.com', jar)},
                    assetIndex=dict(id='35', **info('piston-meta.mojang.com', index)))
        raw = json.dumps(meta).encode()
        ready = self.prepare('minecraft', raw, 'minecraft-26.4.json')
        self.assertTrue(ready[2])
        manifest = json.dumps({
            'versions': [dict(id='26.4', type='release', sha1=hashlib.sha1(raw).hexdigest())]
        }).encode()
        with self.assertRaisesRegex(ValueError, 'Confirmation'):
            u.apply(ready)
        self.assertEqual(u.base()[0], '26.3')
        with patch.object(u, 'fetch', side_effect=[manifest, index, jar]):
            self.assertEqual(u.apply(ready, True)['minecraft'], '26.4')
        self.assertTrue(u.client_ready('26.4'))
        client = self.root / 'shared/versions/26.4/26.4.jar'
        client.write_bytes(b'broken')
        self.assertFalse(u.client_ready('26.4'))
        with patch.object(u, 'fetch', side_effect=[manifest, index, jar]):
            u.minecraft('26.4', raw)
        self.assertTrue(u.client_ready('26.4'))
        self.assertEqual(u.apply(u.prepare(u.history('minecraft')[0]))['minecraft'], '26.3')
        self.assertEqual(
            next((self.root / 'backups').glob('worlds-*/saves/original/level.dat')).read_bytes(), b'original')


if __name__ == '__main__': unittest.main()
