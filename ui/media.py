"""Offline playback from this installation's own Minecraft assets."""
import hashlib
import io
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET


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


def music_volume(settings=Path('/userdata/system/configs/emulationstation/es_settings.cfg'),
                 config=Path('/userdata/system/batocera.conf')):
    """Match ES AudioManager::getMaxMusicVolume. The sink applies master volume."""
    volume = 100
    enabled = '1'
    try:
        tree = ET.parse(settings)
        item = tree.find(".//*[@name='audio.bgmusic']")
        if item is not None:
            enabled = item.get('value','1')
        item = tree.find(".//*[@name='MusicVolume']")
        if item is not None:
            volume = int(item.get('value','100'))
    except (OSError,ValueError,ET.ParseError):
        pass
    try:
        for line in config.read_text(errors='replace').splitlines():
            key,sep,value = line.partition('=')
            if sep and key.strip() == 'audio.bgmusic':
                enabled = value.strip()
    except OSError:
        pass
    if volume <= 0 or enabled.lower() in ('0','false','no','off'):
        return 0.0
    return int(128 * 10 ** ((min(volume,100)-100)/40)) / 128


def play(pg,root):
    if (root/'mute-menu').exists():
        return
    volume = music_volume()
    if not volume:
        return
    cache = root/'home/menu/music.ogg'
    for source in ('game','fallback'):
        try:
            data = local_track(root) if source=='game' else cache.read_bytes()
            if not pg.mixer.get_init():
                pg.mixer.init(buffer=2048)
            pg.mixer.music.load(io.BytesIO(data),'ogg')
            pg.mixer.music.set_volume(volume)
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
