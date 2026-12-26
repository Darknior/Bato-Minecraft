"""Offline playback from this installation's own Minecraft assets."""
import hashlib
import io
import json
import re


def asset_index(root, version):
    if not isinstance(version,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',version):
        raise ValueError('Invalid client version')
    meta = json.loads((root/'shared/versions'/version/(version+'.json')).read_text())
    index = str(meta['assets'])
    if not index.isdecimal():
        raise ValueError('Invalid asset index')
    return json.loads((root/'shared/assets/indexes'/(index+'.json')).read_text())['objects']


def asset_path(root,entry):
    digest = entry['hash']
    if not re.fullmatch('[a-f0-9]{40}',digest):
        raise ValueError('Invalid asset hash')
    return root/'shared/assets/objects'/digest[:2]/digest


def local_track(root):
    version = json.loads((root/'base.json').read_text())['minecraft']
    item = asset_index(root,version)['minecraft/sounds/music/game/minecraft.ogg']
    data = asset_path(root,item).read_bytes()
    if not data.startswith(b'OggS') or hashlib.sha1(data).hexdigest()!=item['hash']:
        raise ValueError('Invalid local track')
    return data


def play(pg,root):
    if (root/'mute-menu').exists():
        return
    cache = root/'home/menu/music.ogg'
    for source in ('game','fallback'):
        try:
            data = local_track(root) if source=='game' else cache.read_bytes()
            if not pg.mixer.get_init():
                pg.mixer.init(buffer=2048)
            pg.mixer.music.load(io.BytesIO(data),'ogg')
            pg.mixer.music.set_volume(.352)
            pg.mixer.music.play(-1,fade_ms=1200)
        except (pg.error,OSError,ValueError,TypeError,KeyError,AttributeError,NotImplementedError):
            continue
        if source=='game':
            try:
                import updates
                if not cache.is_file() or cache.read_bytes()!=data:
                    updates.atomic(cache,data)
            except OSError:
                pass
        return source
