"""Install the pinned Linux profile locally. No game files ship in the archive."""
import hashlib
import io
import json
import platform
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path

import updates as u
from launch import setup_worlds

TEXTURE = u.PACK['texture']
MC, LOADER = u.PACK['minecraft'], u.PACK['fabricloader']
PACK = 'ComplementaryUnbound_r'+u.PACK['shader']+'.zip'


def checked(url, digest, local=None):
    if local is not None and local.is_file():
        u.require(local.stat().st_size <= 160 * u.MiB, 'Fichier trop volumineux')
        data = local.read_bytes()
    else:
        data = u.fetch(url, 160 * u.MiB, 90)
    algorithm = {64: 'sha256', 128: 'sha512'}[len(digest)]
    u.require(hashlib.new(algorithm, data).hexdigest() == digest, 'Empreinte invalide')
    return data


def dependencies(root, report):
    lock = u.read(root / 'install-lock.json')
    java = root / 'runtime/java/current'
    if not java.exists():
        report('Java 25')
        data = checked(**lock['files']['java'])
        java.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=java.parent) as tmp:
            with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
                archive.extractall(tmp, filter='data')
            folder, = Path(tmp).iterdir()
            u.require((folder / 'bin/java').is_file(), 'Java incomplet')
            folder.rename(java)
    report('Fabric Loader ' + LOADER)
    engine = root / 'shared/loaders' / LOADER
    meta = {'inheritsFrom': MC, 'libraries': [{'name': k} for k in lock['fabric']]}
    for rel, digest in zip(u.loader_files(meta), lock['fabric'].values(), strict=True):
        u.checkpoint()
        dst = u.under(engine / 'libraries', rel)
        if not dst.exists() or u.sha(dst.read_bytes()) != digest:
            u.atomic(dst, checked('https://maven.fabricmc.net/' + rel, digest))
    u.atomic(engine / 'loader.json', json.dumps(meta).encode())
    for key, spec in lock['files'].items():
        u.checkpoint()
        if key == 'java':
            continue
        report(key)
        pack = key == 'complementary-unbound'
        if key == 'default-hd':
            dst = root / 'game/resourcepacks' / u.texture_name(TEXTURE)
        else:
            dst = root / 'game' / ('shaderpacks/' + PACK if pack else 'mods/' + key + '.jar')
        if dst.exists():
            digest = spec['digest']
            algorithm = 'sha512' if len(digest) == 128 else 'sha256'
            u.require(hashlib.new(algorithm, dst.read_bytes()).hexdigest() == digest,
                      'Fichier existant différent : ' + dst.name)
            continue
        if 'package' in spec:
            local = u.under(root / 'packages', spec['package'])
            u.require(local.is_file(), 'Fichier absent · ' + local.name)
            data = checked(None, spec['digest'], local)
        else:
            data = checked(**spec)
        if key == 'default-hd':
            u.validate_texture(data)
        elif pack:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                u.require(any(n.startswith('shaders/') for n in z.namelist()), 'Shader invalide')
        else:
            u.require(u.modmeta(data)['id'] == key, 'Mod incorrect : ' + key)
        u.atomic(dst, data)
    u.install_visual_base(root, report)


def install_client(version, report):
    report('Minecraft Java ' + version + ' · ressources et bibliothèques')
    (u.ROOT / 'shared/versions').mkdir(exist_ok=True, parents=True)
    manifest = json.loads(u.fetch(u.MANIFEST, 8*u.MiB))
    ref = next(x for x in manifest['versions'] if x['type'] == 'release' and x['id'] == version)
    data = u.official(ref['url'], 'piston-meta.mojang.com', ref['sha1'], 8*u.MiB)
    u.minecraft(version, data, report)


LEGACY_VISUALS = {
    "game/mods/bato-continuity.jar": "429fb0946118e86cce8ace8b57d07e1971088fb3f8115439bb0f2f12df14f511",
    "game/mods/bato-lithium.jar": "1105ac94bed633f32e5d79de00139dd2425dca322ba6da74550aceaa889695af",
    "game/mods/bato-physics.jar": "f4bdcdb66dc49bc31b8ffa69ea9732fcfa909bfdbe961e67dc20e87bc949bbf6",
    "game/mods/bato-etf.jar": "ed840e36d6135f2d62dfbe19c3c68bd02287aef6805d19ed370bfd7636e54233",
    "game/mods/bato-emf.jar": "d4e78270aedaf20fe8756f43533f6c768f08de4b41b9be8d5855a75a3c191bbd"
}


def migrate_263(report):
    """Prepare a matched client and mod set before touching the active profile."""
    root = u.ROOT
    u.require(u.base() == ('26.3', LOADER), 'Profil de départ incompatible')
    lock = u.read(root / 'install-lock.json')['files']
    mods = u.paths()
    changes = {}
    for key in u.MODS:
        report(key)
        data = checked(**lock[key])
        u.require(u.modmeta(data)['id'] == key, 'Mod incorrect · ' + key)
        dest = mods.get(key, root / 'game/mods' / (key + '.jar'))
        u.require(key in mods or not dest.exists(), 'Fichier déjà utilisé · ' + dest.name)
        changes[str(dest.relative_to(root))] = data
    # Legacy installations could skip the HD demo. Bring the free pack along.
    demo = 'game/resourcepacks/'+u.texture_name(TEXTURE)
    if not u.safe(demo).exists():
        data = checked(**lock['default-hd'])
        u.validate_texture(data)
        changes[demo] = data
    # Retire only known 26.3 add-ons. Leave private archives in the backup.
    for rel, digest in LEGACY_VISUALS.items():
        path = u.safe(rel)
        if path.exists():
            u.require(u.sha(path.read_bytes()) == digest, 'Extension personnalisée · ' + path.name)
            changes[rel] = None
    if not u.client_ready(MC):
        install_client(MC, report)
    u.classpath(MC, LOADER)
    u.install_visual_base(root, report)
    changes.update(u.fabric_migration())
    report('Sauvegarde des mondes')
    saves = (root / 'worlds').resolve(strict=True)
    backup = root / 'backups'
    u.require(saves.is_dir() and not backup.resolve().is_relative_to(saves), 'Mondes indisponibles')
    backup.mkdir(exist_ok=True)
    dest = Path(tempfile.mkdtemp(dir=backup, prefix='worlds-'))
    shutil.copytree(saves, dest / 'saves', symlinks=True)
    meta = u.read(root / 'base.json')
    meta['minecraft'] = MC
    changes['pack-state.json'] = json.dumps({'version': u.PACK['version']}).encode()
    changes['base.json'] = json.dumps(meta).encode()
    u.checkpoint()
    u.transaction(changes, 'minecraft', MC)


def install(report):
    root = u.ROOT
    u.require(platform.system() == 'Linux' and platform.machine() == 'x86_64', 'Linux x86_64 requis')
    if (root / 'base.json').exists():
        version, loader = u.base()
        if version == '26.3':
            return migrate_263(report)
        u.require(not u.client_ready(version), 'Profil déjà installé')
        install_client(version, report)
        u.classpath(version, loader)
        return
    marker = root / '.installing'
    if not marker.exists():
        u.require(not any((root / k).exists() for k in ('shared', 'game', 'runtime')),
                  'Utilisez un dossier vierge pour cette installation')
        marker.touch()
    u.require(shutil.disk_usage(root).free > 2048 * u.MiB, '2 Gio libres requis')
    dependencies(root, report)
    install_client(MC, report)
    u.classpath(MC, LOADER)
    u.require(set(u.paths()) == set(u.MODS), 'Mods incomplets')
    u.checkpoint()
    setup_worlds(root)
    for path, content in [('player.json', '{"nickname":"Player"}'),
                          ('game/options.txt', 'fullscreen:true\nresourcePacks:["vanilla"]\n'),
                          ('game/config/iris.properties', f'enableShaders=false\nshaderPack={PACK}\n')]:
        if not (root / path).exists():
            u.atomic(root / path, content.encode())
    u.atomic(root / 'base.json', json.dumps(dict(minecraft=MC, fabricloader=LOADER)).encode())
    import pack_manager
    managed = pack_manager.inventory(pack_manager.files())
    u.atomic(root/'pack-state.json', json.dumps(dict(version=u.PACK['version'], managed=managed)).encode())
    marker.unlink(missing_ok=True)
