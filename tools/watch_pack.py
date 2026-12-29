"""Public upstream metadata only. Never fetch, import or execute a candidate."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MOJANG = 'https://piston-meta.mojang.com/mc/game/version_manifest_v2.json'
CF = 'https://www.curseforge.com/minecraft/shaders/derivative-remastered/files/all'


def get(url):
    headers = {'User-Agent': 'Darknior/Bato-Minecraft update monitor'}
    if url.startswith('https://api.github.com/') and os.getenv('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as f:
        data = f.read(32 * 1024**2)
    return json.loads(data)


def probe(item, mc, latest):
    name, src = item
    kind, project, pin, test = src
    match = ''
    if kind == 'mod' or kind == 'pack':
        url = f'https://modrinth.com/project/{project}'
        releases = [v for v in get(f'https://api.modrinth.com/v2/project/{project}/version')
                    if v['version_type'] == 'release' and (kind == 'pack' or 'fabric' in v['loaders'])]
        releases.sort(key=lambda v:v['date_published'], reverse=True)
        pinned = next((v for v in releases if v['id'] == pin), None)
        if not pinned:
            raise ValueError('Référence disparue')
        # A release for an old Minecraft branch is not a drop-in update.
        candidate = releases[0]
        changed = candidate['id'] != pin
        label = candidate['version_number']
        pin = pinned['version_number']
        match = ' / '.join(f"{game} → "+next((v['version_number'] for v in releases
                       if game in v['game_versions']), 'non déclaré') for game in dict.fromkeys((mc,latest)))
        if mc not in pinned['game_versions']:
            match += ' (version retenue à tester)'
    elif kind == 'loader':
        url = 'https://meta.fabricmc.net/v2/versions/loader/'+latest
        label = next(i['loader']['version'] for i in get(url) if i['loader']['stable'])
        changed = label != pin
    elif kind == 'github':
        url = 'https://github.com/'+project+'/releases'
        rows = get('https://api.github.com/repos/'+project+'/releases?per_page=30')
        label = next(r['tag_name'] for r in rows if not r['draft'] and not r['prerelease']
                     and (name != 'Java' or r['tag_name'].startswith('jdk-25.')))
        changed = label != pin
    elif kind == 'curse':
        url = CF
        files = get('https://api.cfwidget.com/1604307')['files']
        label = next(m[1] for f in files if f['type']=='release' and
                     (m:=re.search(r'Derivative[_-]([0-9.]+)\.zip$',f['name'])))
        changed = label != pin
    else:
        raise ValueError(kind)
    return changed, f'[{name}]({url}) | {pin} | {label} | {match} | {test}'


def report(config):
    mc = config['minecraft']
    errors, changes = [], []
    try:
        latest = get(MOJANG)['latest']['release']
        if latest != mc:
            changes.append('Minecraft')
    except Exception as e:
        errors.append('Mojang '+str(e))
        latest = mc
    lines = [f"## Bato {config['version']} · Minecraft {mc}",
             'Dernière stable Mojang — '+(latest if not errors else 'indisponible'),
             '', 'Source | Référence | Dernière stable | Versions déclarées par jeu | Test ciblé',
             '---|---|---|---|---']
    with ThreadPoolExecutor(4) as pool:
        jobs = {k:pool.submit(probe,(k,v),mc,latest) for k,v in config['sources'].items()}
        for name,job in jobs.items():
            try:
                changed, line = job.result()
                if changed:
                    changes.append(name)
                lines.append(('🟠 ' if changed else '') + line)
            except Exception as e:
                errors.append(name+' '+str(e))
    lines += ['', '### À examiner', ', '.join(changes) or 'Aucun changement détecté sur les sources consultées.',
              '### Sources à revérifier', ', '.join(errors) or 'Toutes les sources ont répondu.',
              '### Avant validation',
              '- Minecraft ou Fabric — contrôler Java, les règles de dépendances, les mondes, le LAN et les serveurs.',
              '- Iris, Sodium, Couchcraft — reporter nos modifications, tester 1, 2 et 4 joueurs, manettes, avatars et shaders.',
              '- Ressources — vérifier chaque résolution, reliefs, modèles, eau et particules, puis le repli gratuit.',
              '- Tester installation vierge, mise à niveau, coupure réseau et restauration. Aucun remplacement automatique.']
    return '\n'.join(lines)+'\n', changes, errors


if __name__ == '__main__':
    text, changes, errors = report(json.loads((ROOT/'tools/pack-watch.json').read_text()))
    # A release title is external text, never an Actions workflow command.
    for line in text.splitlines():
        print('  | '+line)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
            f.write(text)
    if os.getenv('GITHUB_OUTPUT'):
        # Only pass a digest and fixed tokens to the workflow.
        with open(os.environ['GITHUB_OUTPUT'],'a') as f:
            print('attention='+('yes' if changes or errors else 'no'),file=f)
            print('key='+hashlib.sha256(text.encode()).hexdigest(),file=f)
    elif changes or errors:
        sys.exit(1)
