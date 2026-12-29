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

TEXTURE = '1.5.2.7'
MC, LOADER = '26.4.1', '0.20.1'
PACK = 'ComplementaryUnbound_r5.10.1.zip'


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


def install(report):
    root = u.ROOT
    u.require(platform.system() == 'Linux' and platform.machine() == 'x86_64', 'Linux x86_64 requis')
    if (root / 'base.json').exists():
        version, loader = u.base()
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
    marker.unlink(missing_ok=True)
