"""One reviewed pack, independent of the menu version. No remote code catalogue."""
import hashlib
import re
import json
import os
from pathlib import Path
import shutil
import zipfile

import first_run
import updates as u
import runtimes

STATE = 'pack-state.json'
# Untracked preview from the 26.3 launcher. Never disable a user replacement.
CAVE_PREVIEW = 'game/mods/cave-preview.jar'
CAVE_DIGESTS = {
    '601b48ea790ef4b0edceb284475a9d87c6677481697a32c3daedb87bbf3f8c56',
    'c18152228c3c53331e22133b08d6ec20b49f38a23931badba26212fb40f14893',
    'a56956c40d9c510bef9d1878c6837dd31a3d84ebf728ee02d49e5e9325727167',
}


def state():
    path = u.safe(STATE)
    if path.exists():
        try:
            data = u.read(path)
            if isinstance(data, dict) and re.fullmatch(r'\d+\.\d+\.\d+', str(data.get('version'))):
                return data
        except (OSError,ValueError):
            pass
        return {'version':'0.0.0'}
    # Before pack tracking the 26.4.1 distribution was shipped in 0.6.0.
    return {'version': {'26.4.1':'0.6.0','26.3':'0.5.1'}.get(u.base()[0],'0.0.0')}


def memory():
    try:
        return round(os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / (1024*u.MiB))
    except (OSError, ValueError, AttributeError):
        return 0


def advice():
    ram = memory()
    preset = ('Essentiel' if ram < 8 else 'Horizon' if ram < 16 else
              'Ultra réaliste · Mini' if not u.hd_memory() else 'Ultra réaliste · Équilibré' if ram < 32 else 'Ultra réaliste · Max')
    hd = u.tier_size('R3')
    return ram, preset, hd, u.pro_available()


def files():
    lock = u.read(u.ROOT/'install-lock.json')
    specs = {}
    mods = {}
    for path in (u.ROOT/'game/mods').glob('*.jar'):
        try:
            key = u.modmeta(path)['id']
        except (ValueError, KeyError, zipfile.BadZipFile):
            continue
        if key in u.MODS:
            u.require(key not in mods, 'Mod en double · '+key)
            mods[key] = str(path.relative_to(u.ROOT))
    for k in u.MODS:
        rel = mods.get(k, 'game/mods/'+k+'.jar')
        if k not in mods and u.safe(rel).exists():
            try:
                other = u.modmeta(u.safe(rel)).get('id')
            except (ValueError, KeyError, zipfile.BadZipFile):
                other = None
            u.require(not other, 'Mod personnalisé · '+rel)
        specs[rel] = lock['files'][k]
    specs['game/resourcepacks/'+u.texture_name(first_run.TEXTURE)] = lock['files']['default-hd']
    specs['game/shaderpacks/'+first_run.PACK] = lock['files']['complementary-unbound']
    meta = {'libraries':[{'name': k} for k in lock['fabric']]}
    for rel, digest in zip(u.loader_files(meta), lock['fabric'].values(), strict=True):
        specs[f'shared/loaders/{first_run.LOADER}/libraries/{rel}'] = dict(
            url='https://maven.fabricmc.net/'+rel, digest=digest)
    ec = dict(url=u.EC_URL, digest=u.TRIAL_SHA)
    specs['visuals/trial-ec.jar'] = ec
    if u.safe(u.TRIAL_MOD).exists() or u.selected_trial(u.ROOT) in u.TIERS:
        specs[u.TRIAL_MOD] = ec
    ultra = u.safe(u.TRIAL_STATE).exists() or any(
        u.safe(p).is_file() for p in u.REALISM if p.endswith('.jar'))
    for rel,(url,_,digest) in u.REALISM.items():
        path = u.safe(rel)
        if rel == u.PHYSICS and path.is_file() and (path.stat().st_size == u.PRO_SIZE or
                (u.pro_available() and not matches(path,digest))):
            # Never replace or redistribute a licensed module.
            u.require(matches(path,u.PRO_SHA256), 'Physics Pro à vérifier')
            continue
        spec = dict(url=url,digest=digest)
        if rel in u.PATRIX or path.exists() or ultra:
            specs[rel] = spec
        if rel.endswith('.jar'):
            cache = 'visuals/'+path.name
            if u.safe(cache).exists():
                specs[cache] = spec
    options = u.safe('game/options.txt')
    enabled = options.read_text() if options.is_file() else ''
    if 'file/Bato-Givre-Village.zip' in enabled:
        size = str(u.active_patrix(u.ROOT) or 32)
        if size in u.GIVRE_HASHES:
            specs[u.GIVRE] = dict(givre=size, digest=u.GIVRE_HASHES[size])
    if 'file/Bato-Alpine.zip' in enabled:
        bundled = u.under(u.ROOT,u.ALPINE_SOURCE)
        specs[u.ALPINE] = dict(local=bundled,digest=u.sha(bundled.read_bytes()),url=None)
    return specs


def matches(path, digest):
    if not path.is_file():
        return False
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha512' if len(digest)==128 else 'sha256').hexdigest()==digest


def pending_engines():
    import accounts
    java = runtimes.java(u.ROOT)
    try:
        version = runtimes.java_version(java)
    except (OSError, TypeError):
        version = '0'
    if version != u.PACK['java'] or not os.access(java/'bin/java', os.X_OK):
        yield 'java', 'runtime/java/versions/selected', u.read(u.ROOT/'install-lock.json')['files']['java']
    if (accounts.HOME/'Prism.AppImage').is_file():
        path,_ = runtimes.prism(accounts.HOME,accounts.APP_HASH)
        if not matches(path,u.PACK['prism_app']['digest']):
            yield 'prism', 'prism-runtime-selection', u.PACK['prism_app']


def stage_engines(changes, progress):
    import accounts
    for key, rel, spec in pending_engines():
        progress('Java' if key=='java' else 'Prism Launcher')
        version = u.PACK[key]
        target = runtimes.folder(key,u.ROOT,accounts.HOME)/version
        item = dict(key=key,version=version,**spec)
        if target.exists():
            u.require((target/'sha256').read_text().strip()==spec['digest'], 'Version locale différente')
            item['local'] = True
        # Unpack to an inactive slot. The journal switches it with the other files.
        def select(path, data, destination=rel):
            u.require(path == u.safe(destination), 'Sélection incorrecte')
            changes[destination] = data
        runtimes.activate(item,u.ROOT,accounts.HOME,u.fetch,select)


def inspect_local():
    report = dict(version=state()['version'], target=u.PACK['version'], issues=[], missing=[],
                  advice=advice())
    try:
        specs = files()
        report['missing'] = [p for p,s in specs.items() if not matches(u.safe(p),s['digest'])]
        report['missing'].extend(obsolete(state(),specs))
        if report['version']=='0.0.0':
            report['issues'].append('Version du pack inconnue')
        if u.base() != (first_run.MC,first_run.LOADER):
            report['issues'].append('Version du jeu ou de Fabric différente')
        if not u.client_ready(u.base()[0]):
            report['issues'].append('Minecraft incomplet')
        u.classpath(*u.base())
        report['issues'].extend(u.compatibility())
        report['missing'].extend(key for key,_,_ in pending_engines())
    except Exception as exc:
        report['issues'].append(str(exc)[:96])
    return report


def check():
    result = inspect_local()
    try:
        result['latest'] = u.latest_minecraft()
    except Exception as exc:
        u.log('Mojang '+repr(exc))
        result['latest'] = None
    if (result['version']==result['target'] and not result['missing'] and not result['issues']
            and 'managed' not in state()):
        # Adopt pre-inventory installations only after a successful integrity check.
        u.atomic(u.safe(STATE),json.dumps(dict(version=result['version'],managed=inventory(files()))).encode())
    return result


def permanent(rel):
    path = Path(rel)
    return (path.parent in (Path('game/mods'), Path('game/shaderpacks'))
            or rel.startswith('game/resourcepacks/Default HD ')) and rel not in u.REALISM and rel != u.TRIAL_MOD


def inventory(specs):
    # Profiles can disable optional resources independently of pack updates.
    return {rel:spec['digest'] for rel,spec in specs.items() if permanent(rel)}


def obsolete(old, specs):
    for rel,digest in old.get('managed',{}).items():
        if rel in specs or not permanent(rel):
            continue
        path = u.safe(rel)
        if matches(path,digest):
            yield rel


def commit(changes, managed):
    """Keep the recovery copy only until the entire batch has been verified."""
    u.require(not u.JOURNAL.exists(), 'Restauration nécessaire')
    needed = sum(len(data or b'') + (u.safe(k).stat().st_size if u.safe(k).is_file() else 0)
                 for k,data in changes.items())
    u.require(shutil.disk_usage(u.ROOT).free > needed + 64*u.MiB, 'Espace disque insuffisant')
    before = u.snapshot([*changes, STATE])
    marker = dict(version=u.PACK['version'], managed=managed)
    prior = u.read(u.LAST) if u.LAST.exists() else None
    u.atomic(u.JOURNAL,json.dumps(dict(before=before,prior=prior)).encode())
    try:
        u.write_changes(changes)
        for k,data in changes.items():
            u.require(matches(u.safe(k),u.sha(data)) if data is not None else not u.safe(k).exists(), k)
        u.classpath(*u.base())
        issues = u.compatibility()
        u.require(not issues, ' · '.join(issues[:2]))
        u.atomic(u.safe(STATE),json.dumps(marker).encode())
        check = inspect_local()
        u.require(not check['missing'] and not check['issues'], 'Ressources incomplètes')
        u.JOURNAL.unlink()
    except Exception:
        u.recover()
        raise
    u.discard_snapshot(before)


def apply(action, progress):
    old = state()
    u.require(action in ('repair','update'), 'Action inconnue')
    u.require(u.base()==(first_run.MC,first_run.LOADER),'Migration requise')
    u.require(not u.newer(old['version'],u.PACK['version']), 'Pack plus récent installé')
    if not u.client_ready(first_run.MC):
        first_run.install_client(first_run.MC,progress)
    changes = dict(u.fabric_migration())
    preview = u.safe(CAVE_PREVIEW)
    digest = next((h for h in CAVE_DIGESTS if matches(preview, h)), None)
    if first_run.MC != '26.3' and digest:
        disabled = CAVE_PREVIEW + '.disabled'
        target = u.safe(disabled)
        u.require(not target.exists() or matches(target, digest),
                  'Conflit · cave-preview.jar.disabled')
        changes[disabled] = preview.read_bytes()
        changes[CAVE_PREVIEW] = None
    specs = files()
    changes.update({rel:None for rel in obsolete(old,specs)})
    downloads = {}
    for rel,spec in specs.items():
        digest = spec['digest']
        if not matches(u.safe(rel),digest):
            progress(Path(rel).name)
            if digest not in downloads:
                if rel == u.GIVRE:
                    data = u.givre_data(spec['givre'])
                    u.require(data and u.sha(data) == digest, 'Givre & Village modifié')
                    changes[rel] = data
                    continue
                local = None
                if (u.ROOT/'run-dev').is_file() and spec.get('url'):
                    local = u.under(u.ROOT/'packages',Path(spec['url']).name)
                downloads[digest] = first_run.checked(**(spec if local is None else dict(spec,local=local)))
            changes[rel] = downloads[digest]
    stage_engines(changes, progress)
    managed = inventory(specs)
    if changes or old['version']!=u.PACK['version'] or old.get('managed')!=managed:
        commit(changes,managed)
    return inspect_local()
