"""One portable installation. Use pinned sources for launcher, module and texture updates."""
from pathlib import Path
from threading import Event
import concurrent.futures as futures
import shlex
import hashlib, io, json, os, re, shutil, tempfile, time, urllib.request, zipfile
from packaging.version import Version
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parent
PACK = json.loads((ROOT / 'install-lock.json').read_bytes())['pack']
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


def fabric_migration():
    """Accept minimal and full Fabric profiles for the locked 26.3 loader."""
    rel = f'shared/loaders/{PACK["fabricloader"]}/loader.json'
    path = safe(rel)
    if not path.is_file():
        return {}
    meta = read(path)
    if meta.get('inheritsFrom') != '26.3' or PACK['minecraft'] == '26.3':
        return {}
    lock = read(ROOT/'install-lock.json')['fabric']
    libraries = meta.get('libraries')
    error = 'Profil Fabric personnalisé à vérifier'
    old_id = f'fabric-loader-{PACK["fabricloader"]}-26.3'
    require(meta.get('id', old_id) == old_id, error)
    client = 'net.fabricmc.loader.impl.launch.knot.KnotClient'
    require(meta.get('mainClass', client) == client, error)
    require(isinstance(libraries, list) and len(libraries) == len(lock), error)
    for lib, name in zip(libraries, lock, strict=True):
        require(isinstance(lib, dict) and lib.get('name') == name, error)
        require(lib.keys() <= {'name','url','size','sha1','sha256','sha512','md5'}, error)
        require(lib.get('url', 'https://maven.fabricmc.net/') == 'https://maven.fabricmc.net/'
                and lib.get('sha256', lock[name]) == lock[name], error)
    if 'id' in meta:
        meta['id'] = f'fabric-loader-{PACK["fabricloader"]}-{PACK["minecraft"]}'
    meta['inheritsFrom'] = PACK['minecraft']
    return {rel: json.dumps(meta).encode()}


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


def mod_inventory():
    """Read each top-level Fabric manifest once per snapshot."""
    jars, metadata = {}, {}
    for path in (ROOT / 'game/mods').glob('*.jar'):
        meta = modmeta(path)
        key = meta['id']
        require(key not in jars, 'Mod en double : ' + key)
        jars[key], metadata[key] = path, meta
    return jars, metadata


def paths():
    return mod_inventory()[0]


TEXTURE_PREFIX = 'Default HD 512x Demo '


def texture_name(version):
    return TEXTURE_PREFIX + version_id(version) + '.zip'


def texture_version():
    version = PACK['texture']
    return version if (ROOT / 'game/resourcepacks' / texture_name(version)).is_file() else '0'


def validate_texture(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require('pack.mcmeta' in z.namelist() and z.getinfo('pack.mcmeta').file_size < MiB
                and 'pack' in json.loads(z.read('pack.mcmeta'))
                and any(n.startswith('assets/minecraft/textures/') for n in z.namelist()),
                'Pack de textures incorrect')


def check_test_runtime():
    """A local overlay can hide newer JARs in the shared TEST installation."""
    if not (ROOT / 'run-dev').is_file() or not (ROOT / 'packages').is_dir():
        return
    mc, loader = base()
    mods, metadata = mod_inventory()
    changes = {}
    for key, spec in read(ROOT / 'install-lock.json')['files'].items():
        if 'package' not in spec:
            continue
        require(key in mods, 'Module absent · ' + key)
        rel = str(mods[key].relative_to(ROOT))
        target = safe(rel)
        if sha(target.read_bytes()) == spec['digest']:
            continue
        current = metadata[key]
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
        apply_changes(changes)
        log('TEST · ' + ', '.join(changes))
    if set(meta) == {'inheritsFrom', 'libraries'} and meta['inheritsFrom'] != mc:
        meta['inheritsFrom'] = mc
        atomic(path, json.dumps(meta).encode())


def installed(mods=None):
    import runtimes
    mc, loader = base()
    result = {'minecraft': mc, 'fabricloader': loader}
    if mods is None:
        _, mods = mod_inventory()
    for key, meta in mods.items():
        result[key] = meta['version']
    result['texture'] = texture_version()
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


MANIFEST = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'


def latest_minecraft():
    manifest = json.loads(fetch(MANIFEST, 8 * MiB))
    latest = version_id(manifest['latest']['release'])
    require(any(ref['id'] == latest and ref['type'] == 'release'
                for ref in manifest['versions']), 'Version Mojang absente')
    return latest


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


def newer(v, old):
    try:
        return Version(v) > Version(old)
    except ValueError:
        return v != old


def matches(v, rule):
    if isinstance(rule, list): return any(matches(v, r) for r in rule)
    if rule == '*': return True
    for part in rule.split():
        # Fabric ignores build metadata for ordering and accepts a single '='.
        part = part.split('+', 1)[0].rstrip('-')
        require(part, 'Règle Fabric vide')
        if part.startswith('=') and not part.startswith('=='):
            part = '=' + part
        if part.startswith('~'): part = '~=' + part[1:] + ('.0' if part.count('.') == 1 else '')
        if part.startswith('^'):
            nums = list(Version(part[1:]).release)
            i = next((i for i, n in enumerate(nums) if n), len(nums) - 1)
            part = '>=' + part[1:] + ',<' + '.'.join(map(str, nums[:i] + [nums[i] + 1]))
        if part[0].isdigit(): part = '==' + part.replace('.x', '.*')
        if not SpecifierSet(part).contains(v.split('+')[0], prereleases=True): return False
    return True


def nested_versions(archive, ids, metadata=None):
    if metadata is None:
        metadata = fabric_metadata(archive)
    for entry in metadata.get('jars', []):
        with zipfile.ZipFile(io.BytesIO(archive.read(entry['file']))) as nested:
            if 'fabric.mod.json' in nested.namelist():
                meta = fabric_metadata(nested)
                ids.setdefault(meta['id'], meta['version'])


def compatibility(*, restoring=False):
    # Check installed Fabric dependencies, including nested JARs.
    jars, mods = mod_inventory()
    ids = installed(mods)
    issues = []
    for key, path in jars.items():
        m = mods[key]
        for alias in m.get('provides', []):
            ids[alias] = ids[key]
        if m.get('jars'):
            with zipfile.ZipFile(path) as z:
                nested_versions(z, ids, m)
    loader = version_id(ids['fabricloader'])
    folder = ROOT / 'shared/loaders' / loader / 'libraries/net/fabricmc/fabric-loader' / loader
    loader_jar = folder / f'fabric-loader-{loader}.jar'
    if loader_jar.is_file():
        with zipfile.ZipFile(loader_jar) as z:
            nested_versions(z, ids)
    for m in mods.values():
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
    mc = ids['minecraft']
    if ids.get('texture', '0') != '0' and mc not in ('26.3', PACK['minecraft']):
        issues.append('Default HD ' + ids['texture'] + ' validé sur Minecraft 26.3 et ' + PACK['minecraft'])
    profile = ROOT / 'shared/loaders' / loader / 'loader.json'
    if profile.is_file():
        target = read(profile).get('inheritsFrom')
        if target and target != mc and not (restoring and target == '26.3' and mc == PACK['minecraft']):
            issues.append('Profil Fabric prévu pour Minecraft ' + target)
    metadata = ROOT / 'shared/versions' / mc / (mc + '.json')
    if metadata.is_file():
        need = read(metadata).get('javaVersion', {}).get('majorVersion')
        if need and int(ids['java'].split('.')[0]) < need:
            issues.append('Java ' + str(need) + ' requis')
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
    if str(p) == 'prism-runtime-selection':
        # Only the version pointer belongs to this transaction, never accounts.
        import accounts
        return under(accounts.HOME, 'versions/selected')
    require(
        str(p) == f'shared/loaders/{PACK["fabricloader"]}/loader.json'
        or str(p) == 'game/mods/cave-preview.jar.disabled'
        or str(p) in ('runtime/java/versions/selected','pack-state.json', 'visuals/trial-ec.jar')
        or str(p) in {'visuals/'+Path(name).name for name in REALISM if name.endswith('.jar')}
        or (str(p).startswith('shared/loaders/') and str(p) in {f'shared/loaders/{PACK["fabricloader"]}/libraries/{name}' for name in
                      loader_files({'libraries':[{'name': k} for k in read(ROOT/'install-lock.json')['fabric']]})})
        or str(p) in {name.replace('Patrix_26.4_', 'Patrix_26.3_') for name in PATRIX}
        or str(p) in REALISM or str(p) in (TRIAL_STATE, GIVRE, ALPINE, PHYSICS_CONFIG, PARTICLES, 'game/shaderpacks/Derivative.zip.txt', 'game/shaderpacks/Derivative-Pro.zip.txt', 'game/shaderpacks/Bato-Relief.zip.txt', 'base.json', 'game/config/iris.properties', 'game/options.txt')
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


def discard_snapshot(name):
    if re.fullmatch(r'\d{8}-\d{6}-[a-z0-9_]+', name):
        shutil.rmtree(under(STORE, name), ignore_errors=True)


def recover():
    if JOURNAL.exists():
        j = json.loads(JOURNAL.read_text())
        write_changes(contents(j['before']))
        if j['prior'] is None: LAST.unlink(missing_ok=True)
        else: atomic(LAST, json.dumps(j['prior']).encode())
        JOURNAL.unlink()
        discard_snapshot(j['before'])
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

PHYSICS = 'game/mods/bato-physics.jar'
PHYSICS_CONFIG = 'game/config/physicsmod/physics_client_config.json'
PRO_FILE = 'physics-mod-pro-v190b-fabric-mc-26.4.jar'
PRO_SIZE = 96098246
PRO_SHA256 = '16e8bc785408f3c189268569517bbdc1d0e37c8e02b53d774b58a5247dec8736'
PATRIX = tuple(rel for rel in PACK['visuals'] if Path(rel).name.startswith('Patrix_'))
PATRIX_HD = {int(size): {rel: tuple(spec) for rel, spec in files.items()}
             for size, files in PACK['patrix_hd'].items()}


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


EC_URL = PACK['entityculling'][0]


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
    download_textures(missing_hd(choice), progress)
    resolution = HD_TARGET.get(choice, choice)
    if resolution in PATRIX_HD and hd_memory():
        require(hd_complete(resolution), 'Pack HD incomplet')


def download_textures(files, progress):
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
        elif rel in PATRIX and not private_folder():
            stream = urllib.request.urlopen(REALISM[rel][0], timeout=45)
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


REALISM = {path: tuple(spec) for path, spec in PACK['visuals'].items()}


GIVRE_VERSION = '32x'
GIVRE_SOURCE = f'textures/Bato-Givre-Village-{GIVRE_VERSION}.zip'
GIVRE = 'game/resourcepacks/Bato-Givre-Village.zip'
GIVRE_HASHES = PACK['givre']
GIVRE_SHA = GIVRE_HASHES['32']
GIVRE_URL = PACK['givre_url']


def reduce_givre(data, size):
    """Reuse the pinned original without re-encoding a single player texture."""
    require(sha(data) == PACK['legacy_givre'][size], 'Givre & Village modifié')
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(out, 'w') as new:
        for name in sorted(old.namelist()):
            if (name == 'pack.mcmeta' or '/entity/' in name or '/particle/' in name
                    or '/mob_effect/' in name or '/item/frostbite_spawn_egg' in name):
                new.writestr(zipfile.ZipInfo(name), old.read(name))
    return out.getvalue()


def givre_data(size):
    digest = GIVRE_HASHES[size]
    source = under(ROOT, f'textures/Bato-Givre-Village-{size}x.zip')
    cache = under(ROOT, f'textures/Bato-Givre-Village-26.4-{size}x.zip')
    for path in (cache, source, safe(GIVRE)):
        if not path.is_file():
            continue
        data = path.read_bytes()
        current = sha(data)
        if current == digest:
            return data
        if current == PACK['legacy_givre'][size]:
            data = reduce_givre(data, size)
            break
        require(path == safe(GIVRE), 'Givre & Village modifié')
    else:
        if size == '32':
            return None
        if private_folder():
            with private_open(private_folder(), cache.name) as response:
                data = read_download(response, PACK['givre_bytes'][size])
        else:
            # Manual HD installations can still use the published original.
            data = reduce_givre(fetch(GIVRE_URL + source.name, 80 * MiB, 120), size)
    require(sha(data) == digest, 'Givre & Village modifié')
    atomic(cache, data)
    return data


def add_givre(packs, changes, resolution=32):
    data = givre_data(str(resolution))
    if data is None:
        return
    target = safe(GIVRE)
    if not target.is_file() or target.read_bytes() != data:
        changes[GIVRE] = data
    packs.append('file/' + target.name)


# Keep the bundled archive for repairs of existing Alpine installations.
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
                    if any(f'Patrix_{version}_{size}x_basic.zip' in line for version in ('26.4', '26.3')):
                        return size
    return None


def texture_update_pending(root):
    """A completed switch leaves no old active names. No network probe on restart."""
    options = root / 'game/options.txt'
    if options.is_file() and active_patrix(root) in (32, 128, 256):
        return any(line.startswith('resourcePacks:') and
                   re.search(r'file/Patrix_26[.]3_(32|128|256)x_basic[.]zip"', line)
                   for line in options.read_text().splitlines())
    # The public base pack was preinstalled even when Ultra was not active.
    return ((root / 'game/resourcepacks/Patrix_26.3_32x_basic.zip').is_file()
            and any(not (root / rel).is_file() for rel in PATRIX))


def migrate_textures(progress):
    """Stage versioned ZIPs first. Only the small active files need journal rollback."""
    if not texture_update_pending(ROOT):
        return
    size = active_patrix(ROOT)
    active = size in (32, 128, 256)
    files = {rel: REALISM[rel][1:] for rel in PATRIX}
    files.update(PATRIX_HD.get(size, {}))
    pending = {}
    progress((0, sum(n for n, _ in files.values()), 'Patrix 26.4'))
    for rel, (length, digest) in files.items():
        path = under(ROOT, rel)
        if not path.exists():
            pending[rel] = length, digest
            continue
        require(path.is_file() and path.stat().st_size == length, 'Vérifier ' + path.name)
        with path.open('rb') as stream:
            require(hashlib.file_digest(stream, 'sha256').hexdigest() == digest,
                    'Vérifier ' + path.name)
    if pending:
        download_textures(pending, progress)
    else:
        progress((1, 1, 'Patrix 26.4'))
    if not active:
        return
    options = safe('game/options.txt')
    values = {}
    names = {Path(rel).name for rel in files}
    for line in options.read_text().splitlines():
        key, _, raw = line.partition(':')
        if key not in ('resourcePacks', 'incompatibleResourcePacks'):
            continue
        entries = json.loads(raw)
        require(isinstance(entries, list), 'Profil Ultra inconnu')
        values[key] = [entry.replace('Patrix_26.3_', 'Patrix_26.4_', 1)
                       if isinstance(entry, str) and entry.startswith('file/Patrix_26.3_')
                       and entry[5:].replace('26.3_', '26.4_', 1) in names else entry
                       for entry in entries]
    packs = values['resourcePacks']
    require(f'file/Patrix_26.4_{size}x_basic.zip' in packs, 'Profil Ultra inconnu')
    changes = {}
    if 'file/Bato-Givre-Village.zip' in packs:
        target = safe(GIVRE)
        if target.is_file():
            require(sha(target.read_bytes()) in (GIVRE_HASHES[str(size)], PACK['legacy_givre'][str(size)]),
                    'Givre & Village modifié')
        add_givre([], changes, size)
        require(GIVRE in changes or target.is_file(), 'Givre & Village absent')
    if 'file/' + Path(PARTICLES).name in packs:
        layers = (*PATRIX_HD[size], PATRIX[-1]) if size in PATRIX_HD else PATRIX
        particle_layer(changes, layers)
    changes['game/options.txt'] = edited(options, ':', {
        key: json.dumps(entries, separators=(',', ':')) for key, entries in values.items()})
    apply_changes(changes)


# Keep the on-disk filenames from earlier Ultra profiles for migration and recovery.
TRIAL_STATE = 'game/config/bato-trial.json'
TRIAL_MOD = 'game/mods/bato-trial-entityculling.jar'
TRIAL_SHA = PACK['entityculling'][1]
def trial_enabled(root):
    return (root/'visuals/trial-ec.jar').is_file() and (
        (root/'DEVELOPMENT.txt').is_file() or
        ((root/'base.json').is_file() and read(root/'base.json').get('minecraft') == '26.4.1'))


# Only the three shipping presets may select an Ultra profile.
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
    return None


def active_graphics(root):
    """Read the applied profile, including installs predating the menu indicator."""
    def fields(path, sep):
        return dict(line.split(sep, 1) for line in (root/path).read_text().splitlines()
                    if sep in line and not line.startswith('#'))
    try:
        if active_patrix(root):
            return 5, selected_trial(root)
        opts = fields('game/options.txt', ':')
        iris = fields('game/config/iris.properties', '=')
        actual = (int(opts['renderDistance']), int(opts['simulationDistance']),
                  TEXTURE_PREFIX in opts.get('resourcePacks', ''), iris['enableShaders'] == 'true')
        for index, preset in enumerate(PRESETS[:5]):
            if preset[1:5] == actual:
                return index, None
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    return None, None


# Restore these fields when leaving a legacy volumetric smoke profile.
LEGACY_SMOKE_FIELDS = ('smokeVolumeShadow', 'smokeVolumeQuality2',
                       'particleLifetimeSmokeVolumetric')
SMOKE = dict(smokePhysicsRange=24., smokeParticleLimit=1600, smokeDensity=1.15,
             smokeColorRed=.72, smokeColorGreen=.72, smokeColorBlue=.72, smokeCampfire=.45)


def trial_changes(index, choice):
    key = choice if index == 5 and choice in TIERS else None
    if index == 5:
        require(key or choice == 32 or choice in PATRIX_HD, 'Profil Ultra inconnu')
    if safe(TRIAL_MOD).exists():
        require(sha(safe(TRIAL_MOD).read_bytes()) == TRIAL_SHA, 'EntityCulling modifié')
    if key:
        for path in (ROOT/'game/mods').glob('*.jar'):
            if path != safe(TRIAL_MOD) and modmeta(path).get('id') == 'entityculling':
                raise ValueError('EntityCulling déjà présent · ' + path.name)
        require(trial_enabled(ROOT), 'Composants Ultra absents')
    state = read(safe(TRIAL_STATE)) if safe(TRIAL_STATE).exists() else {}
    size = tier_size(key) if key else choice
    changes = graphics_changes(index, size)
    if key:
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
        require(f'file/Patrix_26.4_{size}x_basic.zip' in setting('resourcePacks'), f'Patrix {size}× invalide')
    current = read(safe(PHYSICS_CONFIG)) if safe(PHYSICS_CONFIG).exists() else {}
    config = json.loads(changes[PHYSICS_CONFIG]) if PHYSICS_CONFIG in changes else current.copy()
    fields = ('smokeMode', 'bannerPhysics', 'bannerPhysicsRange')
    if not state:
        state = dict(backend=setting('preferredGraphicsBackend'), original={k:current.get(k) for k in fields})
    # Migrate existing trials once. Restore every field before changing modes.
    for name in (*SMOKE, *LEGACY_SMOKE_FIELDS):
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
    backend = json.dumps('vulkan') if key else state['backend']
    raw = [s for s in raw if not s.startswith('preferredGraphicsBackend:')]
    if backend is not None:
        raw.append('preferredGraphicsBackend:' + backend)
    changes[opts] = ('\n'.join(raw)+'\n').encode()
    if key:
        config.update(**SMOKE, smokeMode='PIXELATED',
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
    return args


def realism_changes(enabled):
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
        jar = rel.endswith('.jar')
        if not (enabled or jar):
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
        if not enabled:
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


# Local TEST overlay. Never bundle private Patrix or Physics resources.
RELIEF_PACKS = {
    128: '9d6418df8111439a54f60fa208af90954d2064e1af2366f0dcd573f4e4901e6f',
    256: '9b7eb2b9b08a2881fd6347cfeb9dccdfccd1dc0e0ea832608e97b6d4841813b0'}


def relief_pack(resolution):
    if resolution not in RELIEF_PACKS:
        return None
    name = f'Bato-Relief-{resolution}.zip'
    path = under(ROOT, 'game/resourcepacks/' + name)
    shader = safe('game/shaderpacks/Bato-Relief.zip')
    if not path.is_file() or not shader.is_file():
        return None
    require(sha(path.read_bytes()) == RELIEF_PACKS[resolution], 'Pack relief endommagé')
    return 'file/' + name


def graphics_changes(index, resolution=32):
    _, view, sim, hd, light, _ = PRESETS[index]
    packs = ['vanilla']
    changes = realism_changes(index == 5)
    if index == 5:
        layers = PATRIX
        if resolution in PATRIX_HD:
            require(hd_complete(resolution, verify=True), 'Pack HD incomplet ou modifié')
            layers = (*PATRIX_HD[resolution], PATRIX[-1])
        packs.extend('file/' + Path(path).name for path in layers)
        add_givre(packs, changes, resolution)
        pro = pro_available()
        relief = relief_pack(resolution) if pro else None
        if relief:
            packs.append(relief)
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
        if relief:
            iris['shaderPack'] = 'Bato-Relief.zip'
        else:
            iris['shaderPack'] = pro_shader(changes) if pro else 'Derivative.zip'
        config = 'game/shaderpacks/' + iris['shaderPack'] + '.txt'
        source = safe(config)
        if relief and not source.is_file():
            source = safe('game/shaderpacks/Derivative-Pro.zip.txt')
        if not source.is_file():
            source = safe('game/shaderpacks/Derivative.zip.txt')
        params = dict(NORMAL_MAP='true', SPECULAR_MAP='true', REFLECTION_FILTER='false',
                      PARALLAX='false', VOLUMETRIC_FOG_DENSITY='1.0', BLOOM_AMOUNT='0.3',
                      AUTO_EXPOSURE_BIAS='-0.5', SPECULAR_HIGHLIGHT_BRIGHTNESS='0.25')
        if relief:
            params.update(PARALLAX='true', PARALLAX_SHADOW='true', PARALLAX_DEPTH='0.2',
                          PARALLAX_SAMPLES='150', DOF_ENABLED='false')
        changes[config] = edited(source, '=', params)
    elif light:
        pack = 'ComplementaryUnbound_r' + PACK['shader'] + '.zip'
        require(safe('game/shaderpacks/' + pack).is_file(), 'Installez Complementary Unbound.')
        iris['shaderPack'] = pack
    return changes | {path: edited(safe(path), sep, values) for path, sep, values in (
        ('game/options.txt', ':', settings), ('game/config/iris.properties', '=', iris))}


def apply_graphics(index, resolution=32):
    require(not JOURNAL.exists(), 'Restauration nécessaire')
    apply_changes(trial_changes(index, resolution))


def apply_changes(changes):
    require(not JOURNAL.exists(), 'Restauration nécessaire')
    before = snapshot(changes)
    atomic(JOURNAL, json.dumps(dict(before=before, prior=read(LAST) if LAST.exists() else None)).encode())
    try:
        write_changes(changes)
        require(all((not safe(k).exists() if v is None else safe(k).read_bytes() == v) for k, v in changes.items()), 'Échec de vérification')
        JOURNAL.unlink()
        discard_snapshot(before)
    except Exception:
        recover()
        raise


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
            shutil.rmtree(old.parent, ignore_errors=True)
        else:
            folder.rename(dst)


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
