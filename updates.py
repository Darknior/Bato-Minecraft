"""One portable installation. Use pinned sources for launcher, module and texture updates."""
from pathlib import Path
from threading import Event
import concurrent.futures as futures
import shlex
import hashlib, io, json, os, re, shutil, tempfile, time, urllib.request, zipfile
from packaging.version import Version
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parent
LAB = 'Bato-Minecraft'
COMP = {
    'minecraft': ('Minecraft', LAB, r'minecraft-(.+)\.json'),
    'fabricloader': ('Fabric Loader', LAB, r'fabric-loader-(.+)\.zip'),
    'fabric-api': ('Fabric API', LAB, r'fabric-api-(.+)\.jar'),
    'couchcraft_omega': ('CouchcraftOmegaIris', 'CouchcraftOmegaIris', r'couchcraft[-_]omega-(.+)\.jar'),
    'sodium': ('Sodium', LAB, r'sodium(?:-fabric)?-(.+)\.jar'),
    'iris': ('Iris', 'Iris', r'iris(?:-fabric)?-(.+)\.jar'),
    'texture': ('Default HD 512× Demo', 'Modrinth', r'Default HD 512x Demo (.+)\.zip'),
    'shader': ('Complementary Unbound', LAB, r'ComplementaryUnbound_r(.+)\.zip'),
}
MODS = ('fabric-api', 'couchcraft_omega', 'sodium', 'iris', 'viafabricplus')
STORE = ROOT / 'backups/updates'
JOURNAL = STORE / 'pending.json'
LAST = STORE / 'last.json'
MiB = 1024**2


def require(ok, msg):
    if not ok: raise ValueError(msg)


def log(s):
    with (ROOT / 'logs/updates.log').open('a') as f:
        print(time.ctime(), s, file=f)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def version_id(s):
    require(isinstance(s, str) and re.fullmatch(r'[0-9][A-Za-z0-9._+-]{0,80}', s), 'Version invalide')
    return s


def base():
    d = read(ROOT / 'base.json')
    return version_id(d['minecraft']), version_id(d['fabricloader'])


def allowed(lib):
    if 'rules' not in lib: return True
    allow = False
    for rule in lib['rules']:
        osrule = rule.get('os', {})
        if osrule.get('name', 'linux') == 'linux' and osrule.get(
                'arch', 'amd64') in ('amd64', 'x86_64') and not rule.get('features'):
            allow = rule['action'] == 'allow'
    return allow


def under(parent, rel):
    path = parent / rel
    require(not Path(rel).is_absolute() and '..' not in Path(rel).parts and path.resolve() == path,
            'Chemin invalide')
    return path


def loader_files(meta):
    for lib in meta['libraries']:
        group, artifact, version = lib['name'].split(':')
        yield f"{group.replace('.','/')}/{artifact}/{version}/{artifact}-{version}.jar"


def classpath(mc, loader):
    shared = ROOT / 'shared'
    game = shared / 'versions' / mc
    meta = read(game / (mc + '.json'))
    engine = shared / 'loaders' / loader
    paths = [under(engine / 'libraries', p) for p in loader_files(read(engine / 'loader.json'))]
    paths.extend(
        under(game / 'libraries', lib['downloads']['artifact']['path']) for lib in meta['libraries']
        if allowed(lib))
    paths.append(game / (mc + '.jar'))
    for p in paths:
        require(p.is_file(), 'Absent : ' + p.name)
    with zipfile.ZipFile(paths[-1]) as client:
        require(json.loads(client.read('version.json'))['id'] == mc, 'Client Minecraft incorrect')
    require(meta['id'] == mc and (shared / 'assets/indexes' / (meta['assetIndex']['id'] + '.json')).is_file(),
            'Minecraft incomplet')
    return meta, paths


def fabric_metadata(jar):
    # ETF ships literal newlines inside the description accepted by Fabric.
    return json.loads(jar.read('fabric.mod.json'), strict=False)


def modmeta(data):
    with zipfile.ZipFile(data if isinstance(data, Path) else io.BytesIO(data)) as z:
        return fabric_metadata(z)


def paths():
    found = {}
    for p in (ROOT / 'game/mods').glob('*.jar'):
        k = modmeta(p)['id']
        require(k not in found, 'Mod en double : ' + k)
        found[k] = p
    return found


def shader():
    return next((ROOT / 'game/shaderpacks').glob('ComplementaryUnbound_r*.zip'))


TEXTURE_PREFIX = 'Default HD 512x Demo '
TEXTURE_PROJECT = 'Vo7pxueF'


def texture_name(version):
    return TEXTURE_PREFIX + version_id(version) + '.zip'


def texture_version():
    folder = ROOT / 'game/resourcepacks'
    versions = [v for p in folder.glob(TEXTURE_PREFIX + '*.zip')
                if (v := p.stem[len(TEXTURE_PREFIX):]) and re.fullmatch(r'\d+(?:\.\d+)+', v)]
    return max(versions, key=Version, default='0')


def texture_options(old, new):
    cfg = ROOT / 'game/options.txt'
    data = cfg.read_bytes() if cfg.exists() else b''
    line = re.search(rb'^resourcePacks:([^\r\n]*)', data, re.M)
    packs = json.loads(line[1]) if line else ['vanilla']
    require(isinstance(packs, list) and all(isinstance(x, str) for x in packs), 'Liste des packs invalide')
    current = 'file/' + texture_name(new)
    if old == '0':
        if current not in packs:
            packs.append(current)
    else:
        previous = 'file/' + texture_name(old)
        if previous not in packs:
            return data
        packs = [current if p == previous else p for p in packs]
    encoded = json.dumps(packs, separators=(',', ':')).encode()
    if line:
        return data[:line.start(1)] + encoded + data[line.end(1):]
    return data + (b'\n' if data and not data.endswith(b'\n') else b'') + b'resourcePacks:' + encoded + b'\n'


def validate_texture(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require('pack.mcmeta' in z.namelist() and z.getinfo('pack.mcmeta').file_size < MiB
                and 'pack' in json.loads(z.read('pack.mcmeta'))
                and any(n.startswith('assets/minecraft/textures/') for n in z.namelist()),
                'Pack de textures incorrect')


def texture_catalog():
    mc = base()[0]
    url = f'https://api.modrinth.com/v2/project/{TEXTURE_PROJECT}/version'
    entries = []
    for r in json.loads(fetch(url, 8 * MiB, 6)):
        if r['project_id'] != TEXTURE_PROJECT or mc not in r['game_versions']:
            continue
        v = r['version_number']
        if not re.fullmatch(r'\d+(?:\.\d+)+', v):
            continue
        for f in r['files']:
            if f['primary'] and f['filename'] == texture_name(v):
                entries.append(dict(key='texture', version=v, url=f['url'], digest=f['hashes']['sha512'],
                                    tag=mc, preview=r['version_type'] != 'release'))
    return sorted(entries, key=lambda x: Version(x['version']), reverse=True)


def check_test_runtime():
    """A local overlay can hide newer JARs in the shared TEST installation."""
    if not (ROOT / 'run-dev').is_file() or not (ROOT / 'packages').is_dir():
        return
    mc, loader = base()
    mods = paths()
    changes = {}
    for key, spec in read(ROOT / 'install-lock.json')['files'].items():
        if 'package' not in spec:
            continue
        require(key in mods, 'Module absent · ' + key)
        rel = str(mods[key].relative_to(ROOT))
        target = safe(rel)
        if sha(target.read_bytes()) == spec['digest']:
            continue
        current = modmeta(target)
        rule = current.get('depends', {}).get('minecraft', '*')
        if matches(mc, rule):
            continue
        source = under(ROOT / 'packages', spec['package'])
        data = source.read_bytes()
        require(sha(data) == spec['digest'], 'Empreinte invalide · ' + key)
        replacement = modmeta(data)
        require(replacement['id'] == key and matches(mc, replacement['depends']['minecraft']),
                'Module incompatible · ' + key)
        changes[rel] = data
    path = under(ROOT, f'shared/loaders/{loader}/loader.json')
    meta = read(path)
    classpath(mc, loader)
    if changes:
        snapshot(changes)
        write_changes(changes)
        log('TEST · ' + ', '.join(changes))
    if set(meta) == {'inheritsFrom', 'libraries'} and meta['inheritsFrom'] != mc:
        meta['inheritsFrom'] = mc
        atomic(path, json.dumps(meta).encode())


def installed():
    import runtimes
    mc, loader = base()
    result = {'minecraft': mc, 'fabricloader': loader}
    for k, p in paths().items():
        result[k] = modmeta(p)['version']
    result['texture'] = texture_version()
    result['shader'] = shader().stem.split('_r')[-1]
    result['java'] = runtimes.java_version(runtimes.java(ROOT))
    return result


stop_install = Event()


def checkpoint():
    if stop_install.is_set():
        raise futures.CancelledError()


def read_download(response, limit):
    data = bytearray()
    while len(data) <= limit:
        checkpoint()
        block = response.read(min(128 * 1024, limit + 1 - len(data)))
        if not block:
            break
        data.extend(block)
    require(len(data) <= limit, 'Fichier trop volumineux')
    return bytes(data)


def fetch(url, limit, timeout=8):
    checkpoint()
    req = urllib.request.Request(url, headers={'User-Agent': 'Bato-Minecraft/0.3.2'})
    with urllib.request.urlopen(req, timeout=timeout) as f:
        require(f.geturl().startswith('https://'), 'Redirection non sécurisée')
        return read_download(f, limit)


def release_items(repo, r):
    if r['draft']: return
    for a in r['assets']:
        for k, (_, source, pattern) in COMP.items():
            if source != repo: continue
            match = re.fullmatch(pattern, a['name'], re.I)
            if not match or re.search(r'-(sources|dev|javadoc)\.jar$', a['name']): continue
            if not match[1][0].isdigit(): continue
            # Release filenames encode the build separator as an underscore.
            v = version_id(match[1].replace('_', '+', 1) if k in ('iris', 'couchcraft_omega', 'sodium') else match[1])
            url = a['browser_download_url']
            require(url.startswith('https://github.com/Darknior/' + repo + '/releases/download/'),
                    'Source inattendue')
            digest = (a.get('digest') or '').removeprefix('sha256:')
            yield dict(key=k, version=v, url=url, digest=digest, tag=r['tag_name'], preview=r['prerelease'])


def catalog(repo):
    items = []
    for page in range(1, 11):
        url = f'https://api.github.com/repos/Darknior/{repo}/releases?per_page=100&page={page}'
        releases = json.loads(fetch(url, 12 * MiB, 5))
        for r in releases:
            items.extend(release_items(repo, r))
        if len(releases) < 100: break
    return items


MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'


def minecraft_catalog():
    manifest = json.loads(fetch(MANIFEST, 8 * MiB))
    latest = manifest['latest']['release']
    items = []
    for ref in manifest['versions']:
        if ref['type'] != 'release' or ref['id'] not in (latest, '26.4.1', '26.3'):
            continue
        v = version_id(ref['id'])
        items.append(dict(key='minecraft', version=v, tag=v, preview=False,
                          mojang=True, url=ref['url'], digest=ref['sha1']))
    require(any(x['version'] == latest for x in items), 'Version Mojang absente')
    return sorted(items, key=lambda x: x['version'] != latest)


def client_ready(v):
    folder = ROOT / 'shared/versions' / v
    try:
        meta = read(folder / (v + '.json'))
        jar = folder / (v + '.jar')
        with jar.open('rb') as f:
            if hashlib.file_digest(f, 'sha1').hexdigest() != meta['downloads']['client']['sha1']:
                return False
        index = ROOT / 'shared/assets/indexes' / (meta['assetIndex']['id'] + '.json')
        return (meta['id'] == v and index.is_file() and all(
            under(folder / 'libraries', lib['downloads']['artifact']['path']).is_file()
            for lib in meta['libraries'] if allowed(lib)))
    except (OSError, KeyError, TypeError, ValueError):
        return False


def check():
    result = {k: [] for k in COMP}
    failed = set()
    with futures.ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {repo: pool.submit(catalog, repo) for repo in {v[1] for v in COMP.values()} - {'Modrinth'}}
        jobs['Modrinth'] = pool.submit(texture_catalog)
        jobs['Mojang'] = pool.submit(minecraft_catalog)
        for repo, job in jobs.items():
            try:
                for item in job.result():
                    if repo == 'Mojang' or item['key'] != 'minecraft':
                        result[item['key']].append(item)
            except Exception as e:
                if repo == 'Mojang': failed.add('minecraft')
                else: failed.update(k for k, v in COMP.items() if v[1] == repo and k != 'minecraft')
                log(f'{repo} {e!r}')
    return result, failed


def newer(v, old):
    try:
        return Version(v) > Version(old)
    except ValueError:
        return v != old


def matches(v, rule):
    if isinstance(rule, list): return any(matches(v, r) for r in rule)
    if rule == '*': return True
    for part in rule.split():
        part = part.rstrip('-')
        if part.startswith('~'): part = '~=' + part[1:] + ('.0' if part.count('.') == 1 else '')
        if part.startswith('^'):
            nums = list(Version(part[1:]).release)
            i = next((i for i, n in enumerate(nums) if n), len(nums) - 1)
            part = '>=' + part[1:] + ',<' + '.'.join(map(str, nums[:i] + [nums[i] + 1]))
        if part[0].isdigit(): part = '==' + part.replace('.x', '.*')
        if not SpecifierSet(part).contains(v.split('+')[0], prereleases=True): return False
    return True


def nested_versions(archive, ids):
    for entry in fabric_metadata(archive).get('jars', []):
        with zipfile.ZipFile(io.BytesIO(archive.read(entry['file']))) as nested:
            if 'fabric.mod.json' in nested.namelist():
                meta = fabric_metadata(nested)
                ids.setdefault(meta['id'], meta['version'])


def compatibility(k, v, raw=None):
    ids = installed()
    ids[k] = v
    metas = []
    issues = []
    for key, p in paths().items():
        data = raw if key == k and raw is not None else p
        m = modmeta(data)
        if key == k and raw is not None:
            require(m['id'] == k and m['version'] == v, 'Identité ou version du mod incorrecte')
        metas.append(m)
        for alias in m.get('provides', []):
            ids[alias] = ids[key]
        with zipfile.ZipFile(data if isinstance(data, Path) else io.BytesIO(data)) as z:
            nested_versions(z, ids)
    loader = version_id(ids['fabricloader'])
    folder = ROOT / 'shared/loaders' / loader / 'libraries/net/fabricmc/fabric-loader' / loader
    loader_jar = folder / f'fabric-loader-{loader}.jar'
    if loader_jar.is_file():
        with zipfile.ZipFile(loader_jar) as z:
            nested_versions(z, ids)
    for m in metas:
        for field in ('depends', 'breaks', 'conflicts'):
            for dep, rule in m.get(field, {}).items():
                try:
                    ok = dep in ids and matches(ids[dep], rule)
                except ValueError:
                    issues.append('Règle inconnue : ' + dep + ' ' + str(rule))
                    continue
                if ok != (field == 'depends'):
                    verb = ' requiert ' if field == 'depends' else ' exclut '
                    issues.append(m['id'] + verb + dep + ' ' + str(rule))
    if k == 'minecraft' and ids.get('texture', '0') != '0' and v not in ('26.3', '26.4.1'):
        issues.append('Default HD ' + ids['texture'] + ' validé sur Minecraft 26.3 et 26.4.1')
    if k == 'texture' and ids['minecraft'] not in ('26.3', '26.4.1'):
        issues.append('Default HD validé sur Minecraft 26.3 et 26.4.1')
    if k == 'minecraft' and raw:
        loader_path = ROOT / 'shared/loaders' / ids['fabricloader'] / 'loader.json'
        if loader_path.is_file():
            target = read(loader_path).get('inheritsFrom')
            if target and target != v:
                issues.append('Profil Fabric prévu pour Minecraft ' + target)
        if v not in ('26.3', '26.4.1'):
            issues.append('Version non testée avec CouchcraftOmegaIris et Iris')
        need = json.loads(raw)['javaVersion']['majorVersion']
        if int(ids['java'].split('.')[0]) < need: issues.append('Java ' + str(need) + ' requis')
    if k in ('iris', 'couchcraft_omega', 'sodium') and raw:
        marker = {
            'iris': 'net/irisshaders/iris/pipeline/PipelineManager.class',
            'couchcraft_omega': 'dev/couchcraft/context/IrisViews.class',
            'sodium': 'net/caffeinemc/mods/sodium/client/render/chunk/compile/tasks/SharedTerrain.class'
        }[k]
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            if marker not in z.namelist() or (k == 'iris' and b'selectView' not in z.read(marker)):
                issues.append('Extension multijoueur Lab non détectée')
    if k == 'fabricloader' and raw:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            target = json.loads(z.read('loader.json')).get('inheritsFrom')
            if target and target != ids['minecraft']: issues.append('Profil Fabric prévu pour Minecraft ' + target)
    if k == 'texture' and raw:
        validate_texture(raw)
    if k == 'shader': issues.append('Compatibilité du shader à tester en jeu')
    return issues


def atomic(p, data, *, durable=True):
    p.parent.mkdir(parents=True, exist_ok=True)
    f = tempfile.NamedTemporaryFile(dir=p.parent, delete=False)
    try:
        with f:
            f.write(data)
            if durable:
                f.flush()
                os.fsync(f.fileno())
        os.replace(f.name, p)
    except BaseException:
        Path(f.name).unlink(missing_ok=True)
        raise
    if durable:
        fd = os.open(p.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def safe(rel):
    p = Path(rel)
    require(
        str(p) in REALISM or str(p) in (TRIAL_STATE, GIVRE, ALPINE, PHYSICS_CONFIG, PARTICLES, 'game/shaderpacks/Derivative.zip.txt', 'game/shaderpacks/Derivative-Pro.zip.txt', 'base.json', 'game/config/iris.properties', 'game/options.txt')
        or (p.parent == Path('game/resourcepacks') and re.fullmatch(r'Default HD 512x Demo [0-9.]+\.zip', p.name))
        or (p.parent == Path('game/mods') and p.suffix == '.jar')
        or (p.parent == Path('game/shaderpacks') and p.suffix == '.zip'), 'Fichier non géré')
    return under(ROOT, rel)


def snapshot(paths):
    STORE.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=time.strftime('%Y%m%d-%H%M%S-'), dir=STORE))
    state = {}
    for rel in paths:
        p = safe(rel)
        state[rel] = None
        if p.exists():
            data = p.read_bytes()
            digest = sha(data)
            linked = False
            pro = rel == PHYSICS and digest == PRO_SHA256
            if pro or (rel in REALISM and rel.endswith('.jar') and digest == REALISM[rel][2]):
                cache = under(ROOT, 'visuals/' + (PRO_FILE if pro else p.name))
                if cache.exists() and sha(cache.read_bytes()) == digest:
                    (folder / rel).parent.mkdir(parents=True, exist_ok=True)
                    try:
                        os.link(cache, folder / rel)
                        linked = True
                    except OSError:
                        pass
            if not linked:
                atomic(folder / rel, data)
            state[rel] = digest
    atomic(folder / 'manifest.json', json.dumps(state, indent=2).encode())
    return folder.name


def contents(name):
    require(bool(re.fullmatch(r'\d{8}-\d{6}-[a-z0-9_]+', name)), "Sauvegarde inconnue")
    d = STORE / name
    out = {}
    for rel, h in json.loads((d / 'manifest.json').read_text()).items():
        safe(rel)
        out[rel] = None if h is None else (d / rel).read_bytes()
        require(h is None or sha(out[rel]) == h, "Sauvegarde endommagée")
    return out


def write_changes(changes):
    for rel, data in changes.items():
        if data is not None: atomic(safe(rel), data)
    for rel, data in changes.items():
        if data is None: safe(rel).unlink(missing_ok=True)


def recover():
    if JOURNAL.exists():
        j = json.loads(JOURNAL.read_text())
        write_changes(contents(j['before']))
        if j['prior'] is None: LAST.unlink(missing_ok=True)
        else: atomic(LAST, json.dumps(j['prior']).encode())
        JOURNAL.unlink()
        log('Opération interrompue annulée')


# Name, render distance, simulation distance, HD textures, shaders, description.
PRESETS = (
    ('Essentiel', 12, 12, False, False, 'Le rendu classique pour les petits PC et les VM.'),
    ('Horizon', 16, 12, False, False, 'Plus de paysage, avec les textures d’origine.'),
    ('Détails HD', 20, 12, True, False, 'Des blocs plus fins, sans le coût des shaders.'),
    ('Lumière', 24, 16, False, True, 'Reflets et ombres avec les textures d’origine.'),
    ('Ultra', 32, 32, True, True, 'Longue distance, textures HD et éclairage avancé.'),
    ('Ultra réaliste', 32, 12, False, True, 'Matériaux en relief, eau et lumières réalistes.'),
)

VISUAL_VERSIONS = (('Patrix Basic 32×', '26.3'), ('Patrix Addon', '26.3'),
                   ('Patrix Bonus', '26.3'), ('Patrix Models', '26.3'), ('Derivative', '26.5'),
                   ('Continuity', '3.0.1'), ('Lithium', '0.27.1'), ('Physics Mod', '3.2.8'),
                   ('Entity Texture Features', '7.2.11'), ('Entity Model Features', '3.3.17'))

PHYSICS = 'game/mods/bato-physics.jar'
PHYSICS_CONFIG = 'game/config/physicsmod/physics_client_config.json'
PRO_FILE = 'physics-mod-pro-v190b-fabric-mc-26.4.jar'
PRO_SIZE = 96098246
PRO_SHA256 = '16e8bc785408f3c189268569517bbdc1d0e37c8e02b53d774b58a5247dec8736'
PATRIX = (
    'game/resourcepacks/Patrix_26.3_32x_basic.zip',
    'game/resourcepacks/Patrix_26.3_32x_addon.zip',
    'game/resourcepacks/Patrix_26.3_32x_bonus.zip',
    'game/resourcepacks/Patrix_26.3_models.zip',
)

PATRIX_HD = {
    128: {
        'game/resourcepacks/Patrix_26.3_128x_basic.zip': (502345938, 'adfa7bf8ee5db62420bd4b69b89cf885cc77eeac5f58c91d7deaadcf50385050'),
        'game/resourcepacks/Patrix_26.3_128x_addon.zip': (106660794, 'bae9adf578096cdcfde33c29021c80f2a9563f6205d48bc7f4619d8b652a6483'),
        'game/resourcepacks/Patrix_26.3_128x_bonus.zip': (30556637, '24c1aefce0be12014cb71546ab192ac9b29418091e011054ff32820e7335c501'),
        'game/resourcepacks/Patrix_26.3_128x_items.zip': (29072391, '7761e00623f524ddb90e6459e9684c165f00483aee5cfddf3a73195fa7068e38'),
        'game/resourcepacks/Patrix_26.3_128x_mobs.zip': (150128209, '95e11d39c41c469ee5b7d31fdbe6e97b4329b1609e5d3f8b87e01d068602c6aa'),
    },
    256: {
        'game/resourcepacks/Patrix_26.3_256x_basic.zip': (1751247287, '99dbaaf070e1c0f07664a2775d7f13a1675a9d2de5b5aa32036b257d1ce3061d'),
        'game/resourcepacks/Patrix_26.3_256x_addon.zip': (375993438, '7cadd5a6c2d446e2906160ee7f539194733ceb63226282ca4073d927006109c3'),
        'game/resourcepacks/Patrix_26.3_256x_bonus.zip': (111411832, '33d2ce0ebbdadfd1fa815582511b9c5ebd0102f9fc4ffba90fe56348e33cb081'),
        'game/resourcepacks/Patrix_26.3_256x_items.zip': (96018863, '31761cb769a45054989bf0bcd2bd83da7c9e1a0a15a9f3949d7f70202759604f'),
        'game/resourcepacks/Patrix_26.3_256x_mobs.zip': (516865253, '2c09a3c738daaacb5e2da52d2959865b5d29b3db9f4feb4197766077ab1c85c3'),
    },
}


def hd_memory():
    try:
        return os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') >= 24 * 1024 * MiB
    except (ValueError, OSError, AttributeError):
        return False


HD_TARGET = {'R1': 32, 'R2': 128, 'R3': 256}
PRIVATE_ROOT = 'https://files.forgez.com/private/Minecraft/'
PRIVATE_KEY = 'private-resources.key'


def private_folder():
    path = under(ROOT, PRIVATE_KEY)
    if path.is_file():
        value = path.read_text().strip()
        if re.fullmatch('[a-f0-9]{64}', value):
            return value
    return ''


class DirectOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('Redirection du serveur privé refusée')


def private_open(folder, name):
    require(re.fullmatch('[a-f0-9]{64}', folder), 'Code privé requis')
    require(re.fullmatch('[a-zA-Z0-9_.-]+', name), 'Nom de ressource invalide')
    try:
        return urllib.request.build_opener(DirectOnly).open(
            PRIVATE_ROOT + folder + '/' + name, timeout=45)
    except OSError:
        raise ValueError('Code incorrect ou serveur privé indisponible') from None


def activate_private(code):
    value = code.strip().replace('-', '').upper()
    require(re.fullmatch('[0-9A-Z]{8,32}', value), '8 à 32 lettres ou chiffres')
    folder = sha(('bato-minecraft-v1:' + value).encode())
    with private_open(folder, 'ready.txt') as response:
        require(response.read(64) == b'Bato-Minecraft-v1\n', 'Code incorrect')
    atomic(under(ROOT, PRIVATE_KEY), folder.encode())


def private_files(choice):
    size = HD_TARGET.get(choice, choice)
    if not private_folder() or size == 'alpine':
        return {}
    files = {'visuals/' + PRO_FILE: (PRO_SIZE, PRO_SHA256)}
    for rel in PATRIX:
        _, length, digest = REALISM[rel]
        files[rel] = length, digest
    return {rel: spec for rel, spec in files.items() if not under(ROOT, rel).is_file()}


EC_URL = 'https://cdn.modrinth.com/data/NNAgCjsB/versions/kPeEL9g4/entityculling-fabric-1.12.3-mc26.4.jar'


def missing_hd(choice):
    size = HD_TARGET.get(choice, choice)
    result = private_files(choice)
    if size not in PATRIX_HD or not hd_memory():
        return result
    for rel, spec in PATRIX_HD[size].items():
        path = under(ROOT, rel)
        if path.exists():
            require(path.is_file() and path.stat().st_size == spec[0], 'Vérifier ' + path.name)
        else:
            result[rel] = spec
    return result


def install_hd(choice, progress):
    files = missing_hd(choice)
    total = sum(size for size, _ in files.values())
    require(shutil.disk_usage(ROOT).free >= total + 128*MiB, 'Espace disque insuffisant')
    done = 0
    for rel, (size, digest) in files.items():
        dest = under(ROOT, rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        progress((done, total, dest.name))
        local = under(ROOT, 'visuals/' + dest.name)
        if local != dest and local.is_file():
            stream = local.open('rb')
        else:
            stream = private_open(private_folder(), dest.name)
        with stream, tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            part = Path(tmp)/'download'
            check = hashlib.sha256()
            written = 0
            with part.open('xb') as out:
                while chunk := stream.read(MiB):
                    written += len(chunk)
                    require(written <= size, 'Taille incorrecte · ' + dest.name)
                    out.write(chunk)
                    check.update(chunk)
                    progress((done + written, total, dest.name))
                out.flush()
                os.fsync(out.fileno())
            require(written == size and check.hexdigest() == digest, 'ZIP invalide · ' + dest.name)
            require(not dest.exists(), 'Déjà installé · ' + dest.name)
            os.replace(part, dest)
            done += written
    resolution = HD_TARGET.get(choice, choice)
    if resolution in PATRIX_HD and hd_memory():
        require(hd_complete(resolution), 'Pack HD incomplet')


def install_visual_base(root, report):
    # The five HD files per tier are deliberately absent from the initial install.
    for rel in PATRIX:
        url, size, digest = REALISM[rel]
        path = under(root, rel)
        report(path.name)
        checkpoint()
        if path.exists():
            require(sha(path.read_bytes()) == digest, 'Fichier modifié · ' + path.name)
        else:
            data = fetch(url, size+1, 90)
            require(len(data) == size and sha(data) == digest, 'Pack invalide · ' + path.name)
            atomic(path, data)
    ec = under(root, 'visuals/trial-ec.jar')
    if not ec.exists():
        report('EntityCulling')
        data = fetch(EC_URL, 2*MiB, 60)
        require(sha(data) == TRIAL_SHA, 'EntityCulling invalide')
        atomic(ec, data)


def pro_available():
    path = under(ROOT, 'visuals/' + PRO_FILE)
    return path.is_file() and path.stat().st_size == PRO_SIZE


def tier_warning(key):
    """Check local files without hashing gigabytes on the menu thread."""
    if key not in ('R2', 'R3'):
        return None
    size = HD_TARGET[key]
    textures = hd_present(size)
    physics = pro_available()
    if not (textures and physics):
        return size, textures, physics, tier_size(key)


def hd_complete(resolution, verify=False):
    return hd_memory() and hd_present(resolution, verify)


def hd_present(resolution, verify=False):
    if resolution not in PATRIX_HD:
        return False
    for rel, (size, digest) in PATRIX_HD[resolution].items():
        path = under(ROOT, rel)
        if not path.is_file() or path.stat().st_size != size:
            return False
        if verify:
            with path.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                    return False
    return True


REALISM = {
    PATRIX[0]: ('https://cdn.modrinth.com/data/olO1TaXd/versions/V9k0Ak3w/Patrix_26.3_32x_basic.zip', 76017425, 'da9e9e17ec3a2808dd1440d45d37f85a65191a3d921a47bcb15050fd501df9bc'),
    PATRIX[1]: ('https://cdn.modrinth.com/data/olO1TaXd/versions/V9k0Ak3w/Patrix_26.3_32x_addon.zip', 17507922, 'e30f911706d2007c3edf6dd9a0f98d7ff76478e325be375a674f05720991ceab'),
    PATRIX[2]: ('https://cdn.modrinth.com/data/olO1TaXd/versions/V9k0Ak3w/Patrix_26.3_32x_bonus.zip', 3675259, '887bafb564fb5c932925305f1bf5fc2c3ae61d5454436d6f4d7b0ab899daf89c'),
    PATRIX[3]: ('https://cdn.modrinth.com/data/olO1TaXd/versions/V9k0Ak3w/Patrix_26.3_models.zip', 66914, '27113e4f01658bb1d1cccb87329ffed87f7c26220aa95abf86fcdf20ca14f40d'),
    'game/shaderpacks/Derivative.zip': ('https://edge.forgecdn.net/files/10283/166/4lDerivative_26.5.zip', 18401718, '9e6f7f632a804fc2464dec7c9afe29275d720fc6d9791415dc3dca96c9a9cd8e'),
    'game/mods/bato-continuity.jar': ('https://cdn.modrinth.com/data/1IjD5062/versions/Jt2sCWTQ/continuity-3.0.1%2B26.3.jar', 1002033, '429fb0946118e86cce8ace8b57d07e1971088fb3f8115439bb0f2f12df14f511'),
    'game/mods/bato-lithium.jar': ('https://cdn.modrinth.com/data/gvQqBUqZ/versions/8yeb3Imo/lithium-fabric-0.27.1%2Bmc26.4.jar', 926695, 'bacc39d892276ee41d9936f1eb6b192a7c47bb430ff35eefa1cc6b05d270e927'),
    PHYSICS: ('https://cdn.modrinth.com/data/Xy8aRQKS/versions/HzTxkaTH/physics-mod-3.2.8-mc-26.4-fabric.jar', 96052294, '474994bade0f2f5cff4658428970dc2fdbb5e9e6c0a53fa5aa8e42cff95ad4bd'),
    'game/mods/bato-etf.jar': ('https://cdn.modrinth.com/data/BVzZfTc1/versions/swntgaHk/entity_texture_features-7.2.11-26.4-fabric.jar', 835529, '8c16ad215063de54e333af6e66fb52e5be275cdaddc2611915fa0214c03ce966'),
    'game/mods/bato-emf.jar': ('https://cdn.modrinth.com/data/4I1XuqiY/versions/wSFU6tGo/entity_model_features-3.3.17-26.4-fabric.jar', 689746, 'd7ab8682ea421655dbc0b9b636b85b6472f368223e73de744ea55faa3c77a023'),
}


GIVRE_VERSION = '32x'
GIVRE_SOURCE = f'textures/Bato-Givre-Village-{GIVRE_VERSION}.zip'
GIVRE = 'game/resourcepacks/Bato-Givre-Village.zip'
GIVRE_HASHES = {
    "32": "e5fb8ff0092bf6dcd7fc578ef29733119dc48a90613ba6b3ea81bd6728f21a11",
    "64": "3cc6bdcc7b7e88624588f83d6b87feb0e1a3759c2397151c9dc8ff18b07a7698",
    "128": "1bc1b5dd4126a5598818d11d9fee8ff196b89a332b21b75581c4e36568e24dc1",
    "256": "7b2bdfcbf612d9c66bfe7376226203772bd94c4b6d9742457fba6971c3fc4f58"
}
GIVRE_SHA = GIVRE_HASHES['32']
GIVRE_URL = 'https://raw.githubusercontent.com/Darknior/Bato-Minecraft/f4c04f372d6129d772ff344af99ed05bd6c73be4/textures/'


def add_givre(packs, changes, resolution=32):
    size = str(resolution)
    digest = GIVRE_HASHES[size]
    target = safe(GIVRE)
    source = under(ROOT, f'textures/Bato-Givre-Village-{size}x.zip')
    if source.is_file():
        data = source.read_bytes()
    elif target.is_file() and sha(target.read_bytes()) == digest:
        data = target.read_bytes()
    elif size == '32':
        return
    else:
        data = fetch(GIVRE_URL + source.name, 80 * MiB, 120)
    require(sha(data) == digest, 'Givre & Village modifié')
    if not target.is_file() or target.read_bytes() != data:
        changes[GIVRE] = data
    # Resource packs are listed from lowest to highest priority.
    packs.append('file/' + target.name)


def visual_status():
    state = 'Absent'
    if under(ROOT,GIVRE_SOURCE).is_file():
        state = 'Disponible'
    version = GIVRE_VERSION
    if safe(GIVRE).is_file():
        digest = sha(safe(GIVRE).read_bytes())
        for size, expected in GIVRE_HASHES.items():
            if digest == expected:
                state, version = 'Installé', size + 'x'
    yield 'Bato · Givre & Village', version + ' · ' + state
    for resolution, files in PATRIX_HD.items():
        yield f'Patrix {resolution}×', 'Patreon · Import ou téléchargement sur demande · Mini 32×'
        for rel, (size, _) in files.items():
            path = under(ROOT, rel)
            state = 'Non installé' if not path.is_file() else 'Installé' if path.stat().st_size == size else 'à vérifier'
            layer = path.stem.split('_')[-1].title()
            yield f'Patrix {layer} {resolution}×', '26.3 · ' + state
    if not hd_memory():
        yield 'Patrix HD RAM', '24 GiB · Repli gratuit 32×'
    yield 'Patrix HD et Physics Pro', 'Installation manuelle · Accès privé facultatif'
    for (name, version), (rel, (_, size, _)) in zip(VISUAL_VERSIONS, REALISM.items(), strict=True):
        target = safe(rel)
        cache = under(ROOT, 'visuals/' + target.name)
        if rel == PHYSICS:
            local = under(ROOT, 'visuals/' + PRO_FILE)
            if (target.is_file() and target.stat().st_size == PRO_SIZE) or (not target.exists() and local.is_file()):
                name, version, size, cache = 'Physics Mod Pro', 'v190b', PRO_SIZE, local
        if target.is_file():
            state = 'Installé' if target.stat().st_size == size else 'à vérifier'
        elif cache.is_file() and cache.stat().st_size == size:
            state = 'Copie locale'
        else:
            state = 'Non installé'
        yield name, version + ' · ' + state


ALPINE = 'game/resourcepacks/Bato-Alpine.zip'
ALPINE_SOURCE = 'ui/assets/Bato-Alpine.zip'


def active_patrix(root):
    opts = root / 'game/options.txt'
    if opts.is_file():
        for line in opts.read_text().splitlines():
            if line.startswith('resourcePacks:'):
                if 'file/Bato-Alpine.zip' in line:
                    return 'alpine'
                for size in (32, *PATRIX_HD):
                    if f'Patrix_26.3_{size}x_basic.zip' in line:
                        return size
    return None


# Temporary TEST profiles. Keys are stable across launches and both login modes.
TRIAL_STATE = 'game/config/bato-trial.json'
TRIAL_MOD = 'game/mods/bato-trial-entityculling.jar'
TRIAL_SHA = 'ce40ab8cf4142025e9fcfcb37e3e1f1d6610173c9ad8a2fa12e9ca71467c09b4'
TRIAL_NAMES = ('Optimisé', 'EntityCulling activé', 'Bannières fixes 12 blocs',
               'Cadres en détail complet', 'Fumée volumétrique', 'Référence')
TRIALS = {api+str(i): ('Vulkan' if api == 'V' else 'OpenGL') + ' · ' + name
          for api in 'VG' for i, name in enumerate(TRIAL_NAMES, 1)}


def trial_enabled(root):
    return (root/'visuals/trial-ec.jar').is_file() and (
        (root/'DEVELOPMENT.txt').is_file() or
        ((root/'base.json').is_file() and read(root/'base.json').get('minecraft') == '26.4.1'))


# Keep the old identifiers readable to migrate existing TEST installs.
TIERS = {'R1': ('1 · Mini', 12, 6), 'R2': ('2 · Équilibré', 16, 8), 'R3': ('3 · Max', 32, 12)}


def tier_size(key):
    sizes = {'R1': (), 'R2': (128,), 'R3': (256, 128)}
    return next((n for n in sizes[key] if hd_complete(n)), 32)


def selected_trial(root):
    path = root / TRIAL_STATE
    if trial_enabled(root) and path.is_file():
        key = read(path).get('id')
        if key in TIERS and active_patrix(root) == read(path).get('size'):
            return key
        if key in TRIALS and active_patrix(root) == 128:
            return key
    return None


def trial_flags(key):
    return [arg for numbers, arg in [('36', '-Dcouchcraft.fixedCloth=true'),
                                     ('46', '-Dcouchcraft.fullFrames=true')] if key in TRIALS and key[1] in numbers]


def smoke_budget(key):
    # V6 remains the unmodified high-cost comparison.
    if key[1] == '6':
        return {}
    if key[1] == '5':
        return dict(smokePhysicsRange=12., smokeParticleLimit=700,
                    smokeVolumeShadow=False, smokeVolumeQuality2=1,
                    particleLifetimeSmokeVolumetric=30.)
    return dict(smokePhysicsRange=24., smokeParticleLimit=1600, smokeDensity=1.15,
                smokeColorRed=.72, smokeColorGreen=.72, smokeColorBlue=.72, smokeCampfire=.45)


def trial_changes(index, choice):
    key = choice if index == 5 and (choice in TRIALS or choice in TIERS) else None
    # V2/G2 are legacy A/B probes, never offered in the preset menu.
    enable_ec = key in TIERS or key in ('V2', 'G2')
    if safe(TRIAL_MOD).exists():
        require(sha(safe(TRIAL_MOD).read_bytes()) == TRIAL_SHA, 'EntityCulling modifié')
    if enable_ec:
        for path in (ROOT/'game/mods').glob('*.jar'):
            if path != safe(TRIAL_MOD) and modmeta(path).get('id') == 'entityculling':
                raise ValueError('EntityCulling déjà présent · ' + path.name)
    if key:
        require(trial_enabled(ROOT), 'Composants Ultra absents')
    state = read(safe(TRIAL_STATE)) if safe(TRIAL_STATE).exists() else {}
    size = tier_size(key) if key in TIERS else 128
    if key and key not in TIERS:
        require(hd_complete(128), 'Patrix 128× requis')
        require(pro_available(), 'Physics Pro requis')
    changes = graphics_changes(index, size if key else choice)
    if enable_ec:
        data = under(ROOT, 'visuals/trial-ec.jar').read_bytes()
        require(sha(data) == TRIAL_SHA, 'EntityCulling invalide')
        if not safe(TRIAL_MOD).exists():
            changes[TRIAL_MOD] = data
    elif safe(TRIAL_MOD).exists():
        changes[TRIAL_MOD] = None
    if not key and not state:
        return changes
    opts = 'game/options.txt'
    raw = changes[opts].decode().splitlines()
    def setting(name):
        return next((s.split(':',1)[1] for s in raw if s.startswith(name+':')), None)
    if key:
        require(f'file/Patrix_26.3_{size}x_basic.zip' in setting('resourcePacks'), f'Patrix {size}× invalide')
    current = read(safe(PHYSICS_CONFIG)) if safe(PHYSICS_CONFIG).exists() else {}
    config = json.loads(changes[PHYSICS_CONFIG]) if PHYSICS_CONFIG in changes else current.copy()
    fields = ('smokeMode', 'bannerPhysics', 'bannerPhysicsRange')
    if not state:
        state = dict(backend=setting('preferredGraphicsBackend'), original={k:current.get(k) for k in fields})
    # Migrate existing trials once. Restore every field before changing modes.
    for name in sorted(smoke_budget('V1').keys() | smoke_budget('V5').keys()):
        value = state['original'].setdefault(name, current.get(name))
        if value is None:
            config.pop(name, None)
        else:
            config[name] = value
    for name in ('oceanPhysics', 'oceanRainDropParticles','oceanRenderer'):
        if name in state['original'] or key in TIERS:
            value = state['original'].setdefault(name,current.get(name))
            if value is None:
                config.pop(name, None)
            else:
                config[name] = value
    if key in TIERS:
        _, view, sim = TIERS[key]
        raw = [v for v in raw if not v.startswith(('renderDistance:', 'simulationDistance:'))]
        raw += [f'renderDistance:{view}', f'simulationDistance:{sim}']
        waves = key != 'R1' and pro_available()
        config.update(oceanPhysics=waves, oceanRainDropParticles=waves, oceanRenderer=1 if key=='R3' and waves else 0)
        state['size'] = size
    backend = json.dumps('vulkan' if key[0] in 'VR' else 'opengl') if key else state['backend']
    raw = [s for s in raw if not s.startswith('preferredGraphicsBackend:')]
    if backend is not None:
        raw.append('preferredGraphicsBackend:' + backend)
    changes[opts] = ('\n'.join(raw)+'\n').encode()
    if key:
        config.update(**smoke_budget(key), smokeMode='VOLUMETRIC' if key[1] in '56' else 'PIXELATED',
                      bannerPhysics=True, bannerPhysicsRange=12.0)
        if key == 'R1':
            config.update(smokePhysicsRange=12., smokeParticleLimit=800, bannerPhysicsRange=6.)
        state['id'] = key
        changes[TRIAL_STATE] = json.dumps(state).encode()
    else:
        for name in fields:
            value = state['original'].get(name)
            if value is None:
                config.pop(name, None)
            else:
                config[name] = value
        changes[TRIAL_STATE] = None
    changes[PHYSICS_CONFIG] = json.dumps(config, indent=2).encode()
    return changes


def java_options(root):
    args = shlex.split((root / 'java.template').read_text())
    if hd_memory() and active_patrix(root) in PATRIX_HD:
        args = ['-Xmx10240M' if arg in ('-Xmx4096M', '-Xmx4G') else arg for arg in args]
    return args + trial_flags(selected_trial(root))


def realism_changes(enabled, patrix=True):
    changes = {}
    if enabled:
        require(base()[0] == '26.4.1', 'Minecraft 26.4.1 requis')
        for path in (ROOT / 'game/mods').glob('*.jar'):
            if 'game/mods/' + path.name not in REALISM:
                with zipfile.ZipFile(path) as jar:
                    if 'fabric.mod.json' in jar.namelist():
                        mod = fabric_metadata(jar).get('id')
                        require(mod not in ('continuity', 'lithium', 'physicsmod', 'entity_texture_features', 'entity_model_features'), f'{mod} · doublon')
    for rel, (url, size, digest) in REALISM.items():
        if not patrix and rel in PATRIX:
            continue
        jar = rel.endswith('.jar')
        use = enabled
        if not (use or jar):
            continue
        path = safe(rel)
        # Keep the 26.3 cache intact for players who roll back.
        cache = under(ROOT, 'visuals/' + path.name)
        if jar and cache.is_file() and sha(cache.read_bytes()) != digest:
            cache = under(ROOT, 'visuals/26.4.1/' + path.name)
        if path.exists():
            current = sha(path.read_bytes())
            require(current == digest or (rel == PHYSICS and current == PRO_SHA256),
                    'Fichier modifié · ' + path.name)
        else:
            current = None
        if not use:
            if current is not None:
                changes[rel] = None
            continue
        if rel == PHYSICS:
            local = under(ROOT, 'visuals/' + PRO_FILE)
            if pro_available():
                cache, size, digest = local, PRO_SIZE, PRO_SHA256
                url = None
                config = safe(PHYSICS_CONFIG)
                settings = read(config) if config.exists() else {}
                desired = dict(oceanPhysics=True, oceanRainDropParticles=True, bannerPhysicsRange=12.0)
                options = safe('game/options.txt')
                if options.is_file():
                    values = dict(line.split(':', 1) for line in options.read_text().splitlines() if ':' in line)
                    backend = values.get('preferredGraphicsBackend', 'default').strip().strip('"')
                    if backend != 'opengl' and settings.get('smokeMode', 'VOLUMETRIC') == 'VOLUMETRIC':
                        desired['smokeMode'] = 'PIXELATED'
                if any(settings.get(k) != v for k, v in desired.items()):
                    settings.update(desired)
                    changes[PHYSICS_CONFIG] = json.dumps(settings, indent=2).encode()
        if current == digest:
            continue
        require(url or cache.is_file(), 'Fichier absent · ' + cache.name)
        data = fetch(url, size+1, 60) if url and not cache.is_file() else cache.read_bytes()
        require(len(data) == size and sha(data) == digest, 'Fichier invalide · ' + cache.name)
        if jar and not cache.exists():
            atomic(cache, data)
        changes[rel] = data
    return changes


def edited(path, sep, values):
    lines = path.read_text().splitlines() if path.exists() else []
    remaining = dict(values)
    for i, line in enumerate(lines):
        key = line.partition(sep)[0].strip()
        if key in values:
            lines[i] = key + sep + values[key]
            remaining.pop(key, None)
    lines.extend(key + sep + value for key, value in remaining.items())
    return ('\n'.join(lines) + '\n').encode()


def derivative_ocean(source):
    """Build the private shader variant from the verified Derivative 26.5 archive."""
    rules = {
        'shaders/program/Gbuffers/Water.vert': (
            b'viewPos = gl_ModelViewMatrix * gl_Vertex;',
            b"""
#ifdef PHYSICS_OCEAN_V3
    viewPos = gl_ModelViewMatrix * physics_oceanVertex(gl_Vertex);
#else
    viewPos = gl_ModelViewMatrix * gl_Vertex;
#endif"""),
        'shaders/program/Gbuffers/Water.frag': (
            b'if (materialIDs == 17u) normalData = FixWaterNormal',
            b"""
#ifdef PHYSICS_OCEAN_V3
    PhysicsOceanData ocean = physics_oceanFragment();
    normalData = normalize(mat3(gbufferModelView) * ocean.normal);
    albedo.rgb = mix(albedo.rgb, vec3(1.0), clamp(ocean.foam, 0.0, 1.0));
#endif
    if (materialIDs == 17u) normalData = FixWaterNormal"""),
    }
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(source)) as src, zipfile.ZipFile(out, 'w') as dst:
        for entry in src.infolist():
            data = src.read(entry)
            if entry.filename in rules:
                old, new = rules.pop(entry.filename)
                require(data.count(old) == 1, 'Derivative · ' + entry.filename)
                data = data.replace(old, new)
            dst.writestr(entry, data)
        require(not rules, 'Derivative 26.5 requis')
        dst.comment = b'Bato Minecraft Physics Ocean V3'
    return out.getvalue()


def pro_shader(changes):
    original = 'game/shaderpacks/Derivative.zip'
    name = 'Derivative-Pro.zip'
    rel = 'game/shaderpacks/' + name
    path = safe(rel)
    source = changes.get(original) or safe(original).read_bytes()
    data = derivative_ocean(source)
    if path.exists():
        if path.read_bytes() == data:
            return name
        with zipfile.ZipFile(path) as old:
            require(old.comment == b'Bato Minecraft Physics Ocean V3', 'Fichier modifié · ' + name)
    changes[rel] = data
    return name


PARTICLES = 'game/resourcepacks/Bato-Particles-26.4.1.zip'


def particle_layer(changes, layers):
    # Only override Patrix models with missing particle references on 26.4.1.
    rules = {
        r'block/(?:andesite|diorite|granite|netherrack|stone)[23]': 'all',
        r'block/(?:deepslate_)?(?:diamond|redstone|emerald)_ore[234]': 'crystal',
        r'block/nether_quartz_ore[23]': 'ore',
        r'block/(?:template_chiseled_bookshelf_slot_.*|bamboo_fence_side|custom_fence_inventory)': 'texture',
        r'block/redstone_dust_(?:side(?:_alt)?|up)(?:_2)?': 'line',
        r'block/grass_extra1[ab]': 'extra',
        r'block/calibrated_sculk_sensor_(?:in)?active': 'tendrils',
        r'item/spyglass_in_hand': 'spyglass',
    }
    prefix = 'assets/minecraft/models/'
    models = {}
    for rel in layers:
        with zipfile.ZipFile(io.BytesIO(changes[rel]) if rel in changes else under(ROOT, rel)) as src:
            for name in src.namelist():
                if not name.startswith(prefix) or not name.endswith('.json'):
                    continue
                key = next((v for pattern, v in rules.items() if re.fullmatch(pattern, name[len(prefix):-5])), None)
                if key:
                    model = json.loads(src.read(name))
                    model.setdefault('textures', {}).setdefault('particle', '#' + key)
                    models[name] = model
    models['pack.mcmeta'] = {'pack': {'min_format': 104, 'max_format': 104, 'description': 'Patrix particles for 26.4.1'}}
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as dst:
        dst.comment = b'Bato Minecraft particles'
        for name, model in sorted(models.items()):
            dst.writestr(zipfile.ZipInfo(name), json.dumps(model), zipfile.ZIP_DEFLATED)
    path = safe(PARTICLES)
    if path.exists():
        if path.read_bytes() == stream.getvalue():
            return
        with zipfile.ZipFile(path) as old:
            require(old.comment == b'Bato Minecraft particles', 'Fichier modifié · ' + path.name)
    changes[PARTICLES] = stream.getvalue()


def graphics_changes(index, resolution=32):
    _, view, sim, hd, light, _ = PRESETS[index]
    packs = ['vanilla']
    alpine = index == 5 and resolution == 'alpine'
    changes = realism_changes(index == 5, patrix=not alpine)
    if alpine:
        data = under(ROOT, ALPINE_SOURCE).read_bytes()
        if not safe(ALPINE).exists() or safe(ALPINE).read_bytes() != data:
            changes[ALPINE] = data
        packs.extend(['file/' + Path(ALPINE).name, 'continuity:glass_pane_culling_fix'])
    elif index == 5:
        layers = PATRIX
        if resolution in PATRIX_HD:
            require(hd_complete(resolution, verify=True), 'Pack HD incomplet ou modifié')
            layers = (*PATRIX_HD[resolution], PATRIX[-1])
        packs.extend('file/' + Path(path).name for path in layers)
        add_givre(packs, changes, resolution)
        particle_layer(changes, layers)
        packs.extend(['file/' + Path(PARTICLES).name, 'continuity:glass_pane_culling_fix'])
    if hd:
        version = texture_version()
        require(version != '0', 'Installez Default HD depuis Mises à jour.')
        packs.append('file/' + texture_name(version))
    settings = dict(renderDistance=str(view), simulationDistance=str(sim),
                    entityDistanceScaling='1.25' if index == 4 else '1.0',
                    resourcePacks=json.dumps(packs, separators=(',', ':')),
                    incompatibleResourcePacks=json.dumps([p for p in packs if p.startswith('file/Patrix_')], separators=(',', ':')),
                    ao='true', biomeBlendRadius='2', entityShadows='true', mipmapLevels='4',
                    textureFiltering='2' if index == 4 else '0', maxAnisotropyBit='2',
                    particles='0', renderClouds='"true"')
    iris = dict(enableShaders='true' if light else 'false')
    if index == 5:
        pro = pro_available()
        iris['shaderPack'] = pro_shader(changes) if pro else 'Derivative.zip'
        config = 'game/shaderpacks/' + iris['shaderPack'] + '.txt'
        source = safe(config) if safe(config).exists() else safe('game/shaderpacks/Derivative.zip.txt')
        changes[config] = edited(source, '=', dict(
            NORMAL_MAP='true', SPECULAR_MAP='true', REFLECTION_FILTER='false', PARALLAX='false',
            VOLUMETRIC_FOG_DENSITY='1.0',
            BLOOM_AMOUNT='0.3', AUTO_EXPOSURE_BIAS='-0.5', SPECULAR_HIGHLIGHT_BRIGHTNESS='0.25'))
    elif light:
        cave = ROOT / 'game/shaderpacks/Cave-TEST.zip'
        if index == 4 and cave.is_file() and (ROOT / 'game/mods/cave-preview.jar').is_file():
            iris['shaderPack'] = cave.name
        else:
            pack = next((ROOT / 'game/shaderpacks').glob('ComplementaryUnbound_r*.zip'), None)
            require(pack is not None, 'Installez Complementary Unbound.')
            iris['shaderPack'] = pack.name
    return changes | {path: edited(safe(path), sep, values) for path, sep, values in (
        ('game/options.txt', ':', settings), ('game/config/iris.properties', '=', iris))}


def apply_graphics(index, resolution=32):
    require(not JOURNAL.exists(), 'Restauration nécessaire')
    changes = trial_changes(index, resolution)
    before = snapshot(changes)
    atomic(JOURNAL, json.dumps(dict(before=before, prior=read(LAST) if LAST.exists() else None)).encode())
    try:
        write_changes(changes)
        require(all((not safe(k).exists() if v is None else safe(k).read_bytes() == v) for k, v in changes.items()), 'Échec de vérification')
        JOURNAL.unlink()
    except Exception:
        recover()
        raise


def history(k):
    if not STORE.exists(): return []
    entries = []
    for f in sorted(STORE.glob('*/version.json'), key=lambda f: f.stat().st_mtime, reverse=True):
        info = read(f)
        if info['key'] == k and not (k == 'texture' and info['version'] == '0'):
            entries.append(dict(key=k, version=info['version'], local=f.parent.name, tag=f.parent.name[:15]))
    return entries


def transaction(changes, k, v):
    require(not JOURNAL.exists(), 'Restauration nécessaire')
    old = installed()[k]
    before = snapshot(changes)
    j = dict(before=before, prior=read(LAST) if LAST.exists() else None)
    atomic(JOURNAL, json.dumps(j).encode())
    try:
        write_changes(changes)
        for rel, data in changes.items():
            p = safe(rel)
            require((not p.exists()) if data is None else p.read_bytes() == data, 'Échec de vérification')
        result = installed()
        require(result[k] == v, 'Version installée incohérente')
        classpath(*base())
        atomic(STORE / before / 'version.json', json.dumps(dict(key=k, version=old)).encode())
        atomic(LAST, json.dumps(dict(before=before, key=k, version=old)).encode())
        JOURNAL.unlink()
    except Exception:
        recover()
        raise
    log(f'{k} {old} → {v}, sauvegarde {before}')
    return result


def download(item):
    k = item['key']
    if k == 'texture':
        require(item['url'].startswith(f'https://cdn.modrinth.com/data/{TEXTURE_PROJECT}/versions/'),
                'Source Default HD inattendue')
        data = fetch(item['url'], 128 * MiB, 60)
        require(hashlib.sha512(data).hexdigest() == item['digest'], 'Empreinte Default HD invalide')
        return data
    require(item['url'].startswith('https://github.com/Darknior/' + COMP[k][1] + '/releases/download/'),
            'Dépôt inattendu')
    require(re.fullmatch('[a-f0-9]{64}', item['digest']), 'Empreinte GitHub absente')
    data = fetch(item['url'], 128 * MiB, 45)
    require(sha(data) == item['digest'], 'Téléchargement corrompu')
    return data


def prepare(item):
    k, v = item['key'], version_id(item['version'])
    if 'local' in item:
        saved = contents(item['local'])
        if k in MODS: data = saved[str(paths()[k].relative_to(ROOT))]
        elif k == 'texture': data = saved['game/resourcepacks/' + texture_name(v)]
        elif k == 'shader': data = saved[f'game/shaderpacks/ComplementaryUnbound_r{v}.zip']
        elif k == 'minecraft': data = (ROOT / f'shared/versions/{v}/{v}.json').read_bytes()
        else: data = None
    elif k == 'minecraft' and item.get('mojang'):
        data = official(item['url'], 'piston-meta.mojang.com', item['digest'], 8 * MiB)
    else: data = download(item)
    if k == 'minecraft':
        meta = json.loads(data)
        require(meta['id'] == v and meta['type'] == 'release', 'Version Minecraft invalide')
    elif k == 'fabricloader' and data:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            meta = json.loads(z.read('loader.json'))
            require(f'net.fabricmc:fabric-loader:{v}' in [l['name'] for l in meta['libraries']],
                    'Chargeur inattendu')
            require(all('libraries/' + p in z.namelist() for p in loader_files(meta)),
                    'Bibliothèques Fabric absentes')
    elif k == 'shader':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            require(any(n.startswith('shaders/') for n in z.namelist()), 'Pack de shaders incorrect')
    return item, data, compatibility(k, v, data)


def official(url, host, digest, limit):
    require(url.startswith('https://' + host + '/'), 'Hôte Minecraft inattendu')
    data = fetch(url, limit, 60)
    require(hashlib.sha1(data).hexdigest() == digest, 'Fichier Minecraft incorrect')
    return data


def populate_cache(jobs, host, report=None):
    """Reuse HTTPS connections for immutable objects and publish each verified file atomically."""
    if not jobs:
        return
    try:
        import urllib3
        http = urllib3.HTTPSConnectionPool(host, maxsize=5, block=True, timeout=30)
    except ImportError:
        http = None

    def download(job):
        checkpoint()
        path, url, digest, limit = job
        require(url.startswith('https://' + host + '/'), 'Hôte inattendu')
        if path.is_file() and hashlib.sha1(path.read_bytes()).hexdigest() == digest:
            return
        if http is None:
            data = official(url, host, digest, limit)
        else:
            response = http.request('GET', url[len('https://' + host):], redirect=False,
                                    retries=2, preload_content=False)
            try:
                require(response.status == 200, f'{host} HTTP {response.status}')
                data = read_download(response, limit)
                require(len(data) <= limit and hashlib.sha1(data).hexdigest() == digest,
                        'Ressource Minecraft incorrecte')
            finally:
                response.close()
                response.release_conn()
        checkpoint()
        atomic(path, data, durable=False)

    try:
        with futures.ThreadPoolExecutor(5) as pool:
            pending = [pool.submit(download, job) for job in jobs]
            try:
                for n, result in enumerate(futures.as_completed(pending), 1):
                    result.result()
                    if report and (n == 1 or n % 50 == 0 or n == len(pending)):
                        report(n, len(pending))
            finally:
                for result in pending:
                    result.cancel()
    finally:
        if http is not None:
            http.close()


def minecraft(v, data, report=None):
    manifest = json.loads(fetch(MANIFEST, 8 * MiB))
    ref = next((x for x in manifest['versions'] if x['id'] == v and x['type'] == 'release'), None)
    require(ref and hashlib.sha1(data).hexdigest() == ref['sha1'], 'Manifeste différent de Mojang')
    meta = json.loads(data)
    shared = ROOT / 'shared'
    dst = under(shared / 'versions', v)
    if dst.exists() and client_ready(v):
        require(json.loads(data) == read(dst / (v + '.json')), 'Version déjà installée différente')
        return
    index = meta['assetIndex']
    index_data = official(index['url'], 'piston-meta.mojang.com', index['sha1'], 16 * MiB)
    index_file = under(shared / 'assets/indexes', index['id'] + '.json')
    require(not index_file.exists() or index_file.read_bytes() == index_data, 'Index local différent')

    objects = {}
    host = 'resources.download.minecraft.net'
    for info in json.loads(index_data)['objects'].values():
        h = info['hash']
        require(re.fullmatch('[a-f0-9]{40}', h), 'Ressource invalide')
        key = h[:2] + '/' + h
        objects[h] = (under(shared / 'assets/objects', key), f'https://{host}/{key}', h, 128 * MiB)
    populate_cache(objects.values(), host,
                   lambda n, total: report and report(f'Ressources Mojang · {n} / {total}'))
    checkpoint()
    atomic(index_file, index_data)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        folder = Path(tmp) / v
        if report: report('Client Minecraft ' + v)
        client = meta['downloads']['client']
        atomic(folder / (v + '.jar'), official(client['url'], 'piston-data.mojang.com', client['sha1'], 200 * MiB))
        libraries = []
        for lib in meta['libraries']:
            if not allowed(lib): continue
            info = lib['downloads']['artifact']
            libraries.append((under(folder / 'libraries', info['path']), info['url'], info['sha1'], 150 * MiB))
        populate_cache(libraries, 'libraries.minecraft.net',
                       lambda n, total: report and report(f'Bibliothèques Mojang · {n} / {total}'))
        checkpoint()
        atomic(folder / (v + '.json'), data)
        if dst.exists():
            backup = ROOT / 'backups'
            backup.mkdir(exist_ok=True)
            old = Path(tempfile.mkdtemp(prefix='client-', dir=backup)) / v
            dst.rename(old)
            try:
                folder.rename(dst)
            except OSError:
                old.rename(dst)
                raise
        else:
            folder.rename(dst)


def loader(v, data):
    dst = under(ROOT / 'shared/loaders', v)
    if dst.exists():
        require((dst / 'loader.json').read_bytes() == zipfile.ZipFile(io.BytesIO(data)).read('loader.json'),
                'Chargeur déjà installé différent')
        return
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp, zipfile.ZipFile(io.BytesIO(data)) as z:
        folder = Path(tmp) / v
        require(sum(x.file_size for x in z.infolist()) < 128 * MiB, 'Archive trop grande')
        atomic(folder / 'loader.json', z.read('loader.json'))
        for p in loader_files(read(folder / 'loader.json')):
            atomic(under(folder / 'libraries', p), z.read('libraries/' + p))
        folder.rename(dst)


def apply(prepared, force=False):
    item, data, issues = prepared
    k, v = item['key'], item['version']
    require(force or not issues, 'Confirmation explicite requise')
    if k in MODS:
        changes = {str(paths()[k].relative_to(ROOT)): data}
    elif k == 'texture':
        old = texture_version()
        changes = {}
        if old != '0':
            changes['game/resourcepacks/' + texture_name(old)] = None
        changes['game/resourcepacks/' + texture_name(v)] = data
        options = texture_options(old, v)
        cfg = ROOT / 'game/options.txt'
        if not cfg.exists() or cfg.read_bytes() != options:
            changes['game/options.txt'] = options
    elif k == 'shader':
        old = shader()
        dest = 'ComplementaryUnbound_r' + v + '.zip'
        cfg = 'game/config/iris.properties'
        changes = {
            str(old.relative_to(ROOT)): None,
            'game/shaderpacks/' + dest: data,
            cfg: safe(cfg).read_bytes().replace(old.name.encode(), dest.encode())
        }
    else:
        if 'local' not in item:
            (minecraft if k == 'minecraft' else loader)(v, data)
        if k == 'minecraft' and v != installed()[k]:
            classpath(v, base()[1])
            saves = (ROOT / 'worlds').resolve(strict=True)
            require(saves.is_dir() and not STORE.resolve().is_relative_to(saves), 'Mondes indisponibles')
            (ROOT / 'backups').mkdir(exist_ok=True)
            dest = Path(tempfile.mkdtemp(dir=ROOT / 'backups', prefix='worlds-'))
            shutil.copytree(saves, dest / 'saves', symlinks=True)
        meta = read(ROOT / 'base.json')
        meta[k] = v
        changes = {'base.json': json.dumps(meta).encode()}
        if k == 'minecraft' and 'local' in item:
            # A profile migration snapshots the matching mods with the version.
            saved = contents(item['local'])
            if 'base.json' in saved and json.loads(saved['base.json'])['minecraft'] == v:
                changes.update({path: content for path, content in saved.items()
                                if path.startswith('game/mods/')})
    return transaction(changes, k, v)


def launcher_update(report):
    import bootstrap
    version = (ROOT / 'VERSION').read_text().strip()
    release = json.loads(fetch('https://api.github.com/repos/Darknior/Bato-Minecraft/releases/latest',
                               2 * MiB, 3))
    tag = release['tag_name']
    if (release['draft'] or release['prerelease'] or not re.fullmatch(r'v\d+\.\d+\.\d+', tag)
            or Version(tag[1:]) <= Version(version)):
        return False
    target = tag[1:]
    name = f'Bato-Minecraft-{target}.zip'
    asset, = [a for a in release['assets'] if a['name'] == name]
    url = f'https://github.com/Darknior/Bato-Minecraft/releases/download/{tag}/{name}'
    require(asset['browser_download_url'] == url, 'Adresse du lanceur inattendue')
    report(f'Mise à jour de Bato Minecraft   {version} → {target}')
    data = fetch(url, 16 * MiB, 20)
    require(asset['digest'] == 'sha256:' + sha(data), 'Empreinte du lanceur invalide')
    prefix = '.bato-minecraft/'
    expected = {prefix + f for f in (*bootstrap.FILES, 'bootstrap.py', 'java.template')} | {bootstrap.SHELL}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(set(z.namelist()) == expected and len(z.namelist()) == len(expected)
                and sum(i.file_size for i in z.infolist()) <= 32 * MiB, 'Archive du lanceur incorrecte')
        require(z.read(prefix + 'bootstrap.py') == (ROOT / 'bootstrap.py').read_bytes(),
                'Nouvel amorçage requis, installation manuelle')
        payload = {f: z.read(prefix + f) for f in bootstrap.FILES}
    require(payload['VERSION'].decode().strip() == target, 'Version du lanceur incohérente')
    for path, content in payload.items():
        if path.endswith('.py'):
            compile(content, path, 'exec')
    json.loads(payload['install-lock.json'])
    bootstrap.install(ROOT, payload)
    return True


def latest(items, installed_version):
    candidates = [i for i in items if not i['preview'] and newer(i['version'], installed_version)]
    return max(candidates, key=lambda x: Version(x['version']), default=None)


def compatible_updates(catalog, current):
    offers = []
    for key, items in catalog.items():
        if key not in COMP: continue
        candidate = latest(items, current[key])
        if not candidate:
            continue
        try:
            if key == 'texture':
                issues = compatibility(key, candidate['version'])
            elif key == 'shader':
                issues = ['Vérification manuelle']
            else:
                _, _, issues = prepare(candidate)
            candidate['conflicts'] = bool(issues)
            if not issues:
                offers.append(candidate)
        except Exception as error:
            candidate['unverified'] = True
            log(f'{key} {error!r}')
    return offers


def apply_compatible(offers, report):
    current = installed()
    skipped = []
    for index, item in enumerate(offers, 1):
        key = item['key']
        report(f'{index}/{len(offers)}  ·  {COMP[key][0]}  {item["version"]}')
        if not newer(item['version'], current[key]):
            continue
        try:
            require(not (item.get('preview') or item.get('conflicts') or item.get('unverified')),
                    'Version non validée')
            # Earlier installs may have changed the dependencies of this candidate.
            prepared = prepare(item)
            if prepared[2]:
                item['conflicts'] = True
                raise ValueError(', '.join(prepared[2]))
            current = apply(prepared)
        except Exception as error:
            log(f'{key} {error!r}')
            if JOURNAL.exists():
                raise
            skipped.append(COMP[key][0])
            current = installed()
    return current, skipped
