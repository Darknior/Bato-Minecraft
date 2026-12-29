from pathlib import Path
import xml.etree.ElementTree as ET
import os, sys, traceback
import zipfile
import base64, json, re
from functools import lru_cache

from launch import root, run

os.chdir(root)

import updates as up
import first_run
BUNDLED_HELPERS = {}
for filename, content in BUNDLED_HELPERS.items():
    path = root / filename
    if not path.is_file() or path.read_bytes() != content:
        up.atomic(path, content)

import accounts
import math
from ui import scenery, controls, media
import runtimes
from threading import Thread
from queue import Queue


TITLE_PNG = b''
if TITLE_PNG:
    title_path = root/'ui/assets/title.png'
    title_data = base64.b64decode(TITLE_PNG)
    if not title_path.is_file() or title_path.read_bytes() != title_data:
        up.atomic(title_path, title_data)

PREVIEWS = ()
for index, encoded in enumerate(PREVIEWS, 1):
    path = root/'ui/previews'/f'{index}.jpg'
    preview = base64.b64decode(encoded)
    if not path.is_file() or path.read_bytes() != preview:
        up.atomic(path, preview)

SETTINGS = Path("/userdata/system/configs/emulationstation/es_settings.cfg")
BUNDLED_LANGUAGES = {}
CODE = re.compile(r'[a-z]{2,3}(?:_[A-Z][a-z]{3})?(?:_(?:[A-Z]{2}|[0-9]{3}))?')


def catalogue(raw):
    obj = json.loads(raw)
    if not isinstance(obj, dict) or not isinstance(obj.get('name'), str) or not obj['name'].strip():
        raise ValueError('Missing language name')
    messages = obj.get('messages')
    if not isinstance(messages, dict) or not all(isinstance(v, str) for v in messages.values()):
        raise ValueError('Invalid messages')
    return obj['name'], {k: v for k, v in messages.items() if v.strip()}


def load_languages(folder, bundled):
    # Existing launchers update a fixed list of files. Expand the bundled JSON
    # here, replacing only unmodified copies from the previous release.
    manifest = folder / '.installed'
    try:
        old = json.loads(manifest.read_bytes())
        if not isinstance(old, dict):
            old = {}
    except (OSError, ValueError):
        old = {}
    hashes = {}
    names, messages = {}, {}
    for code, raw in bundled.items():
        names[code], messages[code] = catalogue(raw)
        path = folder / (code + '.json')
        hashes[code] = up.sha(raw)
        try:
            if not path.is_symlink() and (not path.exists() or
                    (old.get(code) != hashes[code] and up.sha(path.read_bytes()) == old.get(code))):
                up.atomic(path, raw)
        except OSError:
            pass
    if hashes and hashes != old:
        try:
            up.atomic(manifest, json.dumps(hashes).encode())
        except OSError:
            pass
    for path in sorted(folder.glob('*.json')):
        code = path.stem
        if not CODE.fullmatch(code) or path.is_symlink() or not path.is_file():
            continue
        try:
            name, values = catalogue(path.read_bytes())
        except (OSError, ValueError):
            continue
        names[code] = name
        messages.setdefault(code, {}).update(values)
    return names, messages


LANGUAGE_NAMES, MESSAGES = load_languages(root / 'langues', BUNDLED_LANGUAGES)
LANGUAGE_NAMES['auto'] = 'Auto'
LANGUAGES = ('auto', 'en', 'fr', *sorted(set(MESSAGES) - {'en', 'fr'}))
LANGUAGE_NAMES.setdefault('en', 'English')
LANGUAGE_NAMES.setdefault('fr', 'Français')


def resolve_locale(locale, available):
    parts = re.split(r'[.@]', locale.strip())[0].replace('-', '_').lower().split('_')
    codes = {code.lower(): code for code in available}
    while parts:
        key = '_'.join(parts)
        if key in codes:
            return codes[key]
        parts.pop()
    return 'en'


def es_language(config=Path('/userdata/system/batocera.conf'), settings=SETTINGS):
    try:
        values = [line.partition('=')[2].strip().strip('"') for line in config.read_text().splitlines()
                  if line.partition('=')[0].strip() == 'system.language']
        locale = values[-1] if values else ''
    except (OSError, UnicodeError):
        locale = ''
    if not locale or locale == 'auto':
        try:
            locale = next((e.get('value', '') for e in ET.parse(settings).iter('string')
                           if e.get('name') == 'Language'), '')
        except (OSError, ET.ParseError):
            locale = ''
    return resolve_locale(locale, MESSAGES)


def preference(folder):
    try:
        value = (folder / 'language.txt').read_text().strip()
    except (OSError, UnicodeError):
        return 'auto'
    return value if value in LANGUAGES else 'auto'


# Only substitute known fragments in messages containing versions or counts.
FRAGMENTS = (
    'Lancer Minecraft  ', 'Installer Minecraft Java ', 'Réparer Minecraft Java ',
    'Mise à jour de Bato Minecraft', ' mise à jour compatible', ' mises à jour compatibles',
    ' conflits', ' conflit', 'Installé   ', 'Fichier existant différent : ', 'Mod incorrect : ',
    'Absent : ', 'Mod en double : ', 'Règle inconnue : ', ' requiert ', ' exclut ',
    ' validé sur Minecraft 26.3 et 26.4.1', 'Profil Fabric prévu pour Minecraft ',
    ' requis', 'Ressources Mojang', 'Bibliothèques Mojang', 'Client Minecraft ', 'Simulation ', ' chunks',
)
PARTS = re.compile('|'.join(map(re.escape, FRAGMENTS)))


def resource_folder(base, folder):
    """Show the active installation, including visible and TEST folders."""
    path = base / folder
    for parent in base.parents:
        if parent.name == 'ports' and parent.parent.name == 'roms':
            path = path.relative_to(parent.parent.parent)
            break
    return path.as_posix() + '/'


def translate(text, language):
    primary = MESSAGES.get(language, {})
    base = MESSAGES.get(language.split('_')[0], {})
    english = MESSAGES.get('en', {})

    def lookup(key):
        return primary.get(key) or base.get(key) or english.get(key)

    if lookup(text):
        return lookup(text)
    if ' · ' in text:
        return ' · '.join(translate(part, language) for part in text.split(' · '))
    if lookup(text.strip()):
        return text.replace(text.strip(), lookup(text.strip()))

    def fragment(match):
        key = match.group()
        return lookup(key) or key.replace(key.strip(), lookup(key.strip()) or key.strip())

    return PARTS.sub(fragment, text)


@lru_cache(maxsize=1)
def bidi_engine():
    import ctypes as c
    try:
        fn = c.CDLL('libfribidi.so.0').fribidi_log2vis
    except OSError:
        return None
    ptr = c.POINTER(c.c_uint32)
    fn.argtypes = [ptr, c.c_int, ptr, ptr, c.c_void_p, c.c_void_p, c.c_void_p]
    fn.restype = c.c_int
    return fn


def visual(text):
    if not re.search('[\u0590-\u08ff]', text):
        return text
    import ctypes as c
    fn = bidi_engine()
    if not fn:
        return text
    buf = c.c_uint32 * len(text)
    out = buf()
    direction = c.c_uint32(0x111)
    if not fn(buf(*map(ord, text)), len(text), c.byref(direction), out, None, None, None):
        return text
    return ''.join(chr(n) for n in out if n != 0xfeff)


@lru_cache(maxsize=8)
def asian_font(lang):
    import subprocess
    for path in (f'/usr/share/fonts/truetype/noto/NotoSans{lang}-VF.ttf',
                 '/usr/share/fonts/truetype/droid/DroidSansFallback.ttf'):
        if Path(path).exists():
            return path
    try:
        return subprocess.check_output(['fc-match', '-f', '%{file}', 'sans:lang=' +
                                        ('ja' if lang == 'JP' else 'zh-cn')], text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None


def open_menu_display(p):
    runtime = Path(os.environ.setdefault("XDG_RUNTIME_DIR", "/var/run"))
    socket = runtime / os.environ.get("WAYLAND_DISPLAY", "wayland-0")
    session = os.environ.get("XDG_SESSION_TYPE", "").lower()
    wayland = session == "wayland" or (session != "x11" and bool(os.environ.get("WAYLAND_DISPLAY")))
    drivers = ["x11"]
    if wayland and socket.is_socket() and os.environ.get("BATO_MINECRAFT_X11") != "1":
        drivers.insert(0, "wayland")
    for driver in drivers:
        os.environ["SDL_VIDEODRIVER"] = driver
        try:
            p.display.init()
            p.display.set_caption("Bato Minecraft")
            screen = p.display.set_mode((0, 0), p.FULLSCREEN)
        except p.error as exc:
            p.display.quit()
            if driver == "x11":
                raise
            print(f"Wayland unavailable, retrying X11 ({exc})")
            continue
        print(f"Menu display {p.display.get_driver()} {screen.get_size()}")
        return screen


def display_version(version):
    return 'Non installé' if version == '0' else version[:24]


def version_status(items, installed):
    new = up.latest(items, installed)
    if new:
        if new.get('unverified'): return new['version'] + ' · à vérifier'
        if new.get('conflicts'): return new['version'] + ' · conflit'
        return '→ ' + new['version']
    if not any(not i['preview'] for i in items):
        return 'Aucune mise à jour listée'
    return 'À jour'


def update_summary(catalog, current, compatible, failed):
    newer = [up.latest(items, current[k]) for k, items in catalog.items()]
    conflicts = sum(bool(item and item.get('conflicts')) for item in newer)
    unknown = any(item and item.get('unverified') for item in newer)
    count = len(compatible)
    if count:
        message = '1 mise à jour compatible' if count == 1 else f'{count} mises à jour compatibles'
    elif failed or unknown:
        message = 'Vérification incomplète'
    else:
        message = 'Aucune mise à jour compatible'
    if conflicts:
        message += ' · 1 conflit' if conflicts == 1 else f' · {conflicts} conflits'
    if count and (failed or unknown):
        message += ' · bilan partiel'
    return message


def show(restart, ready):
    os.environ.update(SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS='0', PYGAME_HIDE_SUPPORT_PROMPT='1')
    os.environ.pop('SDL_JOYSTICK_DEVICE', None)
    import pygame as p
    choice = preference(root)
    detected = es_language()

    def tr(text):
        return translate(text, detected if choice == 'auto' else choice)

    screen = open_menu_display(p)
    p.font.init()
    p.joystick.init()
    p.mouse.set_visible(False)
    canvas = p.Surface((1280, 720))
    scene = scenery.Scenery(p, root, not (root/'static-menu').exists())
    fonts = {}
    fontdir = next((Path('/usr/share/fonts') / d for d in ('dejavu', 'TTF', 'truetype/dejavu')
                    if (Path('/usr/share/fonts') / d / 'DejaVuSans.ttf').is_file()), Path('.'))

    def font_for(text, n, bold):
        lang = detected if choice == 'auto' else choice
        cjk = bool(re.search(r'[\u3000-\u9fff\uff01-\uffef]', text))
        if cjk:
            face = asian_font('JP' if (lang.startswith('ja') and '简体中文' not in text) or '日本語' in text else 'SC')
        else:
            f = fontdir / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
            face = str(f) if f.exists() else None
        key = face, n, cjk
        if key not in fonts:
            fonts[key] = p.font.Font(face, n)
            if cjk:
                fonts[key].set_bold(True)
        return fonts[key]

    def txt(x, y, s, n, color='#f5f6f7', bold=False, width=None, center=False):
        translated = tr(s)
        pixel = scene.pixel(translated,n,color,width)
        if pixel is not None:
            pos = x + ((width-pixel.get_width())//2 if center and width else 0)
            shadow = pixel.copy()
            shadow.fill('#393939',special_flags=p.BLEND_RGB_MULT)
            canvas.blit(shadow,(pos+2,y+2))
            canvas.blit(pixel,(pos,y))
            return pixel.get_width()
        runs = re.findall(r'[\u3000-\u9fff\uff01-\uffef]+|[^\u3000-\u9fff\uff01-\uffef]+', visual(translated))
        if not runs:
            return 0
        while True:
            parts = [(font_for(run, n, bold), run) for run in runs]
            size = sum(font.size(run)[0] for font, run in parts)
            if not width or size <= width or n <= 12:
                break
            n -= 1
        images = [font.render(run, True, color) for font, run in parts]
        height = max(img.get_height() for img in images)
        size = sum(img.get_width() for img in images)
        if width and size > width:
            images = [p.transform.smoothscale(img, (int(img.get_width()*width/size), img.get_height()))
                      for img in images]
            size = sum(img.get_width() for img in images)
        if center:
            x += (width - size) // 2
        elif width and re.search(r'[\u0590-\u08ff]', translated):
            x += width - size
        for img in images:
            shadow = img.copy()
            shadow.fill('#202020',special_flags=p.BLEND_RGB_MULT)
            canvas.blit(shadow,(x+2,y+2+(height-img.get_height())//2))
            canvas.blit(img, (x, y + (height-img.get_height())//2))
            x += img.get_width()
        return size

    codes = None
    icons = controls.icons(p, codes)
    pad_results = Queue()
    pad_worker = None
    scan_pads = True

    def read_pads():
        pad_results.put(controls.pad_codes())

    def legend(x, y, *parts, color="#e1e9ee"):
        for part in parts:
            if part in icons:
                img = icons[part]
                canvas.blit(img, img.get_rect(midleft=(x, y)))
                x += img.get_width() + 7
                if part in ('select', 'start'):
                    x += txt(x, y-11, f'({part.capitalize()})', 18, color) + 8
            else:
                x += txt(x, y-11, part, 18, color) + 8

    def panel(x, y, w, h):
        scene.paint(canvas,True)
        scenery.panel(p, canvas, (x,y,w,h))

    def present():
        if screen.get_size() == canvas.get_size():
            screen.blit(canvas,(0,0))
        elif screen.get_masks() == canvas.get_masks():
            p.transform.scale(canvas,screen.get_size(),screen)
        else:
            screen.blit(p.transform.scale(canvas,screen.get_size()),(0,0))
        p.display.flip()

    launcher = (root / 'VERSION').read_text().strip()
    if restart and not (root / "run-dev").exists():
        messages = Queue()

        def refresh():
            try:
                messages.put(up.launcher_update(messages.put))
            except Exception:
                messages.put(False)
                up.log(traceback.format_exc())

        Thread(target=refresh).start()
        since = p.time.get_ticks()
        message = 'Recherche d’une nouvelle version…'
        while True:
            if not messages.empty():
                result = messages.get()
                if result is True:
                    p.quit()
                    return restart
                if result is False:
                    break
                message = result
                since = -1000
            if p.time.get_ticks() - since > 350:
                panel(195, 260, 890, 190)
                txt(244, 297, 'Bato Minecraft   ' + launcher, 28, bold=True)
                txt(244, 366, message, 22, '#a5f2d4')
                scenery.meter(p,canvas,402)
                present()
            p.event.pump()
            p.time.wait(30)

    media.play(p,root)
    offers = []
    profile = up.base() if (root / 'base.json').exists() else None
    migration = bool(profile and profile[0] == '26.3')
    current = up.installed() if profile and not migration and up.client_ready(profile[0]) else None
    progress = Queue()
    warning = None
    hd_prompt = None
    private_code = None
    cursor = 0
    keypad = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    actions = ('Effacer', 'Valider', 'Retour', 'Oublier')
    keys_rect = [p.Rect(257+86*(i%9),207+61*(i//9),78,51) for i in range(len(keypad))]
    keys_rect += [p.Rect(257+194*i,461,184,52) for i in range(len(actions))]

    def mouse_pos(e):
        w, h = screen.get_size()
        return e.pos[0]*1280//w, e.pos[1]*720//h
    hd_progress = Queue()
    transfer = (0, 1, '')
    auto_file = root / 'updates-disabled'
    auto_disabled = auto_file.exists()
    results = Queue()
    clock = p.time.Clock()
    axes = {}
    pads = {}
    for j in range(p.joystick.get_count()):
        pad = p.joystick.Joystick(j)
        pads[pad.get_instance_id()] = pad
    previews = {}
    feedback = ''
    page = 'main'
    manual = False
    resolutions, resolution = [32], 32
    entries = accounts.profiles()
    chosen = accounts.active(entries)
    online = chosen is not None
    removing = login = qr = None
    row = 0
    busy = notice = ''
    catalog = {k: [] for k in up.COMP}
    failed = set()
    checked = False
    selected = None
    options = []
    prepared = None
    button = 0
    issue = 0
    previous_row = 0
    titles = {k:v[0] for k,v in up.COMP.items()} | runtimes.NAMES
    keys = list(titles)
    if current: current['prism'] = runtimes.prism_version(accounts.HOME)

    tools, pending, tool_results = {}, set(), Queue()

    def check_tool(key):
        try:
            versions = runtimes.releases(key,up.fetch)
        except Exception:
            versions = None
        tool_results.put((key,versions))

    def start(task, arg=None):
        nonlocal busy, notice
        if busy: return
        busy = task
        if task == 'check':
            for key in runtimes.NAMES:
                if key not in pending and current[key]!='0':
                    pending.add(key)
                    Thread(target=check_tool,args=(key,),daemon=True).start()
        notice = ''

        def worker():
            try:
                if task == 'check':
                    result = up.check()
                    result = (*result, up.compatible_updates(result[0], current))
                elif task == 'private':
                    up.activate_private(arg)
                    result = None
                elif task in ('graphics', 'hd'):
                    if task == 'hd':
                        up.install_hd(resolution, hd_progress.put)
                    result = up.apply_graphics(arg, resolution)
                elif task == 'install':
                    first_run.install(progress.put)
                    result = up.installed()
                elif task == 'batch': result = up.apply_compatible(arg, progress.put)
                elif task == 'choices':
                    result = runtimes.choices(arg, root, accounts.HOME, up.fetch)
                elif task == 'inspect':
                    if arg['key'] in runtimes.NAMES:
                        mc = current['minecraft']
                        meta = up.read(root/'shared/versions'/mc/(mc+'.json'))
                        result = runtimes.inspect(arg,mc,meta['javaVersion']['majorVersion'],current['java'])
                    else:
                        result = up.prepare(arg)
                elif arg[0]['key'] in runtimes.NAMES:
                    runtimes.activate(arg[0],root,accounts.HOME,up.fetch,up.atomic,accounts.APP_HASH)
                    result = up.installed()
                else: result = up.apply(arg, force=bool(arg[2]))
                results.put((result, None))
            except up.futures.CancelledError:
                results.put((None, 'Installation interrompue'))
            except Exception as e:
                if task == 'private':
                    results.put((None, 'Code incorrect ou serveur privé indisponible'))
                else:
                    up.log(traceback.format_exc())
                    results.put((None, str(e) or type(e).__name__))

        Thread(target=worker, daemon=(task == 'check')).start()

    def status(k):
        if k in runtimes.NAMES:
            if current[k]=='0': return 'Ajoutez un compte pour installer Prism'
            if k in pending: return 'Vérification GitHub…'
            if k not in tools: return 'Manuel uniquement'
            if not tools[k]: return 'GitHub inaccessible'
            return runtimes.status(tools[k],current[k])
        if k == 'texture' and k in failed: return 'Modrinth inaccessible'
        if k in failed: return 'Mojang inaccessible' if k == 'minecraft' else 'GitHub inaccessible'
        if not checked: return 'Non vérifié'
        return version_status(catalog[k], current[k])

    def offer_download():
        nonlocal hd_prompt, button, feedback
        try:
            files = up.missing_hd(resolution)
        except (ValueError, OSError) as exc:
            feedback = str(exc)[:65]
            return
        if not files:
            start('graphics', 5)
            return
        target = up.HD_TARGET.get(resolution, resolution)
        if not up.hd_memory():
            target = 32
        hd_prompt = (target, sum(n for n, _ in files.values()), len(files))
        button = 0

    def finish():
        nonlocal busy, notice, catalog, failed, checked, page, row, current, prepared, button, issue
        nonlocal offers, options, scene, feedback, resolution
        data, error = results.get()
        task, busy = busy, ''
        if task == 'private':
            feedback = error or 'Code enregistré'
            if not error:
                offer_download()
        elif task in ('graphics', 'hd'):
            feedback = ('Erreur · ' + error[:70]) if error else 'Profil appliqué · ' + up.PRESETS[5 if 'R1' in resolutions else row][0]
            if not error and (row == 5 or 'R1' in resolutions):
                resolution = up.selected_trial(root) or up.active_patrix(root) or 32
                if "R1" in resolutions and resolution not in resolutions: resolution = "R2"
                feedback += ' · '+up.TIERS[resolution][0] if resolution in up.TIERS else ' · '+resolution if resolution in up.TRIALS else ' · Bato Alpine' if resolution == 'alpine' else f' · Patrix {resolution}×'
        elif error:
            notice = 'Erreur · ' + error
        elif task == 'install':
            scene = scenery.Scenery(p, root, not (root/'static-menu').exists())
            media.play(p,root)
            current, notice, row = data, 'Installation terminée', 0
            if not auto_file.exists(): start('check')
        elif task == 'check':
            catalog, failed, compatible = data
            if page == 'main' and compatible:
                offers = compatible
                button = 0
            checked = True
            notice = update_summary(catalog, current, compatible, failed)
        elif task == 'choices':
            options, offline = data
            if not offline:
                tools[selected] = options
            page, row = 'versions', 0
            notice = 'GitHub inaccessible' if offline else 'Manuel uniquement'
        elif task == 'batch':
            current, skipped = data
            page, row = 'main', 0
            notice = (tr('Non mis à jour') + ' · ' + ', '.join(skipped)
                      if skipped else 'Installation terminée')
        elif task == 'inspect':
            prepared = data
            button = issue = 0
        else:
            current = data
            current['prism'] = runtimes.prism_version(accounts.HOME)
            page, row = 'updates', previous_row
            if selected == 'minecraft':
                catalog['texture'] = []
            if checked and selected not in runtimes.NAMES:
                start('check')
            notice = 'Installation terminée · ' + titles[selected] + ' ' + current[selected]

        if current and task in ('install','batch'):
            current['prism'] = runtimes.prism_version(accounts.HOME)

    def language_row():
        name = LANGUAGE_NAMES[choice]
        if choice == 'auto':
            name += '  ·  ' + LANGUAGE_NAMES[detected]
        return ('Langues', name)

    def rows():
        if page == 'accounts':
            return [('Profil local', 'Solo et coop locale')] + [
                (entry.name, 'Connecté' if entry == chosen else 'Enregistré') for entry in entries
            ] + [('Ajouter un compte', ''), ('Retour', '')]
        if page == 'language':
            return [(LANGUAGE_NAMES[key], '') for key in LANGUAGES] + [('Retour', '')]
        if busy == 'install':
            return [('Installation en cours', 'Les fichiers vérifiés seront conservés.'),
                    ('Annuler et quitter', 'Reprendre au prochain lancement')]
        if current is None:
            if migration:
                return [('Mettre à jour Minecraft 26.3 → 26.4.1',
                         'Sauvegarde des mondes et mise à jour des mods · Internet requis'),
                        language_row(), ('Quitter', 'Retour à EmulationStation')]
            resume = not profile and (root / '.installing').exists()
            version = profile[0] if profile else first_run.MC
            action = 'Réparer' if profile else 'Installer'
            title = 'Reprendre l’installation' if resume else f'{action} Minecraft Java {version}'
            hint = (f'Minecraft Java {version}  ·  Les fichiers vérifiés seront réutilisés.'
                    if resume else 'Licence Minecraft Java requise  ·  2 Gio libres  ·  Internet')
            return [(title, hint), language_row(),
                    ('Quitter', 'Retour à EmulationStation')]
        if page == 'main':
            hint = 'Jeu en ligne' if online else 'Solo et multijoueur local  ·  1 à 4 joueurs'
            return [('Lancer Minecraft  ' + current['minecraft'], hint),
                    ('Profils graphiques', 'Profils graphiques'),
                    ('Comptes (Microsoft)', chosen.name if chosen else 'Profil local'),
                    ('Mises à jour', notice or 'Versions, compatibilité et restauration'),
                    language_row(),
                    ('Quitter', 'Retour à EmulationStation')]
        if page == 'graphics':
            if 'R1' in resolutions:
                return [(v[0], '') for v in up.TIERS.values()] + [('Choix manuel', ''), ('Forcer l’installation Pro', ''), ('Retour', '')]
            return [(v[0], v[-1]) for v in up.PRESETS] + [('Retour', '')]
        if page == 'visuals':
            return visual_rows + [('Retour', '')]
        if page == 'updates':
            return [('Vérifier maintenant', 'Mojang + GitHub + Modrinth'),
                    ('Vérifier les modules au démarrage', 'Non' if auto_disabled else 'Oui')
                    ] + [(titles[k], status(k)) for k in keys] + [('Ultra réaliste', 'Profils graphiques'), ('Retour', '')]
        if selected in runtimes.NAMES:
            return [(x['version'], 'Copie locale' if x.get('local') else 'GitHub') for x in options] + [('Retour','')]
        return [(x['version'], ('Copie locale' if 'local' in x else 'Modrinth' if selected == 'texture' else 'Mojang' if x.get('mojang') else 'GitHub · ' +
                                ('Préversion' if x['preview'] else 'Release')) + '   ' + x['tag'])
                for x in options] + [('Retour', '')]

    def stone(x, y, w, h, label, active=False, size=23):
        scene.button(canvas, (x,y,w,h), active)
        txt(x+12,y+(h-round(size*1.15))//2,label,size,'#ffffff',width=w-24,center=True)

    def center(y, label, size=24, color='white', width=1100):
        txt((1280-width)//2,y,label,size,color,width=width,center=True)

    # Offline public Patreon links. Generate PNGs with qrencode -l Q -s 1 -m 4.
    @lru_cache(maxsize=2)
    def creator_qr(i):
        import io
        url, encoded = (
            ('https://www.patreon.com/patrix',
             'iVBORw0KGgoAAAANSUhEUgAAACUAAAAlAQMAAAD/ULJAAAAABlBMVEUAAAD///+l2Z/dAAAAAnRSTlP//8i138cAAAAJcEhZcwAACxIAAAsSAdLdfvwAAACzSURBVAiZY/gPAgyY5AfJew71DN8vbI2vZ/gSFBIIJON+gsh4potA8ftaQPEPoqFANf//XAKq/zHnQ81/hk9/JRjrGX7zXb30n+GPybzn9Qz/Gn7r1DN83BhyEijOc02pnuGz2bHi/wzf+VqTgHZlfM39z/ClX/Xsf4a/BbN56xl+3Z7BABT/alAENF8qKgSo8sr/cqCaOF2g+JfAT5+AZPDxTKAbLokFAd0px8KHzf1gEgBycoKN5DZhegAAAABJRU5ErkJggg=='),
            ('https://www.patreon.com/Haubna',
             'iVBORw0KGgoAAAANSUhEUgAAACUAAAAlAQMAAAD/ULJAAAAABlBMVEUAAAD///+l2Z/dAAAAAnRSTlP//8i138cAAAAJcEhZcwAACxIAAAsSAdLdfvwAAACySURBVAiZY/gPAgyY5AdhzQP1DN8vSsfXM3yJaQ8EkpEHLwLJqC1A9vfbD4HiH0RDHeqB6kPq/zP8PuBtV8/wTbHh0X+Gj96vOf8zfN4We/o/ww/vabOA7D+bgusZ/slo+/9n+LPrz4R6hr8HN+/8z/B9tYwj0JwQj2qgXgvb6fUMX2OcWIFmfucpBLlhTThQzT2zYqC9sQ1sQDLiS8Z/IFuGBSh+Rd8QqFdq01Vs7geTAIQWf6lULAJNAAAAAElFTkSuQmCC'),
        )[i]
        tile = p.image.load(io.BytesIO(base64.b64decode(encoded)), 'qr.png')
        side = tile.get_width() * (210 // tile.get_width())
        return url, p.transform.scale(tile, (side, side))

    def show_warning():
        size, textures, physics, actual = warning
        panel(48,24,1184,672)
        center(50, up.TIERS[resolution][0] + ' · Ressources manquantes', 31, '#ffdc83')
        center(100, 'Scannez les codes Patreon et installez les fichiers manquants à la main.', 21)
        for i, (name, ready, hint, folder) in enumerate((
            (f'Patrix 26.3 · {size}×', textures, '5 ZIP sans les décompresser', 'game/resourcepacks/'),
            ('Physics Mod Pro', physics, 'JAR Fabric v190b · Minecraft 26.4', 'visuals/'),
        )):
            x = 90 + 560*i
            def line(y, text, n=20, color='white'):
                txt(x,y,text,n,color,width=540,center=True)
            line(150, name, 25)
            line(187, 'Déjà installé' if ready else 'Absent ou incomplet', 20, '#a5f2d4' if ready else '#ffbc87')
            url, tile = creator_qr(i)
            canvas.blit(tile, tile.get_rect(center=(x+270,328)))
            line(438, url, 19, '#a5f2d4')
            line(476, hint)
            line(508, resource_folder(root, folder), 19, '#ffdc83')
        fallback = 'Physics Mod Pro' if physics else 'Physics Mod public'
        center(558, f'Configuration disponible · Patrix {actual}× · {fallback}', 22, '#a5f2d4')
        for i, label in enumerate(('Retour', 'Continuer')):
            stone(104+i*548,610,524,57,label,i==button,22)

    def draw():
        p.mouse.set_visible(private_code is not None or page in ('main', 'graphics'))
        scene.paint(canvas, page!='main')
        data = rows()
        msg = {
            'check': 'Vérification GitHub…',
            'choices': 'Vérification GitHub…',
            'inspect': 'Analyse du fichier et des dépendances…',
            'private': 'Vérification du code…',
            'graphics': 'Sauvegarde et installation en cours…',
            'apply': 'Sauvegarde et installation en cours…'
        }.get(busy, notice)
        if page == 'main':
            scene.title(canvas)
            splash = tr('À quatre sur le canapé !')
            word = scene.pixel(splash,32,'#ffff00',392)
            if word is None:
                word = font_for(splash,23,True).render(visual(splash),True,'#ffff55')
            word = p.transform.rotozoom(word,13,1+.035*math.sin(p.time.get_ticks()*.005))
            pos = word.get_rect(center=(987,157))
            shadow = word.copy()
            shadow.fill('#141414',special_flags=p.BLEND_RGB_MULT)
            for dx,dy in ((-2,0),(2,0),(0,-2),(0,2),(3,4)):
                canvas.blit(shadow,pos.move(dx,dy))
            canvas.blit(word,pos)
            if current:
                for i,(label,note) in enumerate(data):
                    x,y,w = ((322,271+76*i,636) if i<2 else
                             (322+(i%2)*324,423+76*((i-2)//2),312))
                    stone(x,y,w,61,label,i==row,32 if i<2 else 26)
                if chosen:
                    label = chosen.name + '  ·  ' + tr('Profil en ligne activé')
                    center(684,label,16,'#92ff92',720)
                else:
                    center(684,'Profil local',16)
                if msg and (busy or failed or 'Erreur' in msg):
                    center(235,msg,17,'#ffffaa',940)
            elif busy=='install':
                panel(184,210,912,350)
                center(245,'Installation en cours',30)
                center(307,notice,20,width=840)
                scenery.meter(p,canvas,367)
                stone(345,432,590,56,data[1][0],True)
            else:
                for i,(label,note) in enumerate(data):
                    stone(283,252+76*i,714,60,label,i==row)
                center(505,notice or data[row][1],19,'#ffffaa')
                center(552,'Téléchargement depuis Mojang et les dépôts des composants.',18)
            txt(18,684,'Bato Minecraft '+launcher,16)
            txt(1055,684,'by Darknior & GPT',16,width=210,center=True)
        elif page == 'accounts':
            center(48,'Comptes (Microsoft)',34)
            first = min(max(0,row-4),max(0,len(data)-7))
            for i in range(first,min(first+7,len(data))):
                label,note = data[i]
                y=121+(i-first)*62
                if i>len(entries):
                    stone(241,y,798,52,('+ ' if i==len(entries)+1 else '')+tr(label),row==i)
                    continue
                scene.button(canvas,(241,y,798,52),row==i)
                active = (i==0 and not chosen) or (i>0 and entries[i-1]==chosen)
                p.draw.rect(canvas,'#62fa68' if active else '#dddddd',(268,y+18,16,16),0 if active else 2)
                txt(310,y+13,label,22,'#ffffaa' if row==i else 'white',width=340)
                txt(670,y+13,note,19,width=340,center=True)
            center(576,feedback or 'Changer de profil peut changer votre inventaire.',19,'#ffffaa')
        elif page == 'language':
            center(41,'Langues',34)
            first=(max(0,row-1)//10)*10
            if row==len(LANGUAGES): first=max(0,(len(LANGUAGES)-2)//10*10)
            stone(200,111,880,53,tr('Auto')+'  -  '+LANGUAGE_NAMES[detected],row==0)
            for i in range(first+1,min(first+11,len(LANGUAGES))):
                j=i-first-1
                last=i==len(LANGUAGES)-1 and j%2==0
                x,y,w=(200+445*(j%2),176+64*(j//2),880 if last else 435)
                stone(x,y,w,53,data[i][0],row==i)
                if i==LANGUAGES.index(choice):
                    p.draw.rect(canvas,'#62fa68',(x+22,y+20,14,14))
            stone(410,522,460,54,'Retour',row==len(LANGUAGES))
            center(593,feedback or 'Suivre la langue d’EmulationStation',18,'#ffffaa')
        elif page == 'graphics':
            center(39,'Ultra réaliste' if 'R1' in resolutions else 'Profils graphiques',33)
            tiers = 'R1' in resolutions
            for i,(label,_) in enumerate(data[:-1]):
                y=116+i*(78 if tiers else 66)
                scene.button(canvas,(58,y,425,56),row==i)
                txt(78,y+14,label,23,'#ffffaa' if row==i else 'white',width=244)
                if tiers and i >= len(resolutions):
                    if i == len(resolutions)+1:
                        txt(330,y+16,up.TIERS[resolution][0],17,width=142)
                    continue
                if i == 5 and not tiers and up.trial_enabled(root) and not manual:
                    txt(330,y+16,'Choisir >',18,width=142)
                    continue
                chunks = up.TIERS[resolutions[i]][1] if tiers else up.PRESETS[i][1]
                txt(330,y+16,str(chunks)+' chunks',18,width=142)
            idx=5 if tiers else min(row,len(up.PRESETS)-1)
            _,view,sim,hd,light,desc=up.PRESETS[idx]
            tier = resolution if idx == 5 and resolution in up.TIERS else None
            preview = tier or str(idx+1)
            if preview not in previews:
                try:
                    src = root/'ui/previews'/f'{preview}.jpg'
                    if not src.exists(): src = root/'ui/previews'/f'{idx+1}.jpg'
                    previews[preview]=p.transform.smoothscale(p.image.load(str(src)).convert(),(688,387))
                except (OSError,p.error):
                    previews[preview]=None
            p.draw.rect(canvas,'#e1e1e1',(519,109,702,401),3)
            if previews[preview]: canvas.blit(previews[preview],(526,116))
            else: txt(705,300,'Aperçu indisponible',22)
            if tier:
                label, view, sim = up.TIERS[tier]
                size = up.tier_size(tier)
                target = up.HD_TARGET[tier]
                desc = f'<  {label}  ·  Patrix {size}×  ·  {view} chunks  >'
                wave = 'Eau simple' if tier=='R1' or not (root/'visuals'/up.PRO_FILE).exists() else ('FFT auto' if tier=='R3' else 'Vagues Pro')
                detail = f'Vulkan · Simulation {sim} · {wave} · ' + ('128× → 64× et moins' if size==128 else 'Détail adaptatif')
            else:
                style = ('< Bato Alpine >' if resolution=='alpine' else f'< Patrix {resolution}× >') if idx==5 else 'Default HD 512×' if hd else 'Textures d’origine'
                detail = style + (' · Shaders' if light else ' · Sans shaders') + f' · Simulation {sim} chunks'
            if idx == 5 and not tiers and up.trial_enabled(root) and not manual:
                desc = 'Ultra réaliste · Très gourmand en ressources'
                detail = 'Valider pour choisir Mini, Équilibré ou Max'
            if tier and size < target:
                detail = 'Repli ' + str(size) + '× · ' + ('Moins de 24 Gio de RAM' if not up.hd_memory() else 'Pack HD absent ou incomplet')
                if up.hd_memory():
                    desc = f'{label}  ·  Patrix {size}×  ·  {view} chunks'
                    detail = 'Patrix 32× et Physics public par défaut · HD manuelle'
            if tiers and row == len(resolutions)+1:
                desc = 'Patrix HD et Physics Pro · Installation manuelle'
                detail = 'Accès privé · X ou Suppr pour changer de code' if up.private_folder() else 'Accès privé facultatif · Code requis'
            txt(515,521,desc,20,width=710,center=True)
            txt(515,560,detail,18,'#ffffaa',width=710,center=True)
            stone(58,516,425,57,'Retour',row==len(data)-1)
            hint = 'Valider pour appliquer au prochain lancement.'
            if row == 5 and not tiers and up.trial_enabled(root) and not manual: hint = 'Valider pour ouvrir les options Ultra réaliste'
            if tiers and row < len(resolutions):
                hint = 'Gauche / Droite pour choisir la qualité · Valider pour appliquer'
            if tiers and row == len(resolutions)+1:
                hint = 'Gauche / Droite pour choisir le profil · Valider pour mettre à jour'
            center(605,feedback or hint,17)
        else:
            mainlist = page=='updates'
            center(20,'Mises à jour' if mainlist else 'Ultra réaliste' if page=='visuals' else titles[selected],30)
            if mainlist:
                stone(120,76,510,46,data[0][0],row==0,20)
                stone(650,76,510,46,tr(data[1][0])+' : '+tr(data[1][1]),row==1,20)
            elif page=='visuals':
                center(68,'Versions du profil · Minecraft 26.4.1 requis',20,'#ffffaa')
                center(100,'Patrix 26.3 · compatibilité expérimentale',18,'#ffdf48')
            else:
                center(82,'Installé   '+display_version(current[selected]),21,'#ffffaa')
            scenery.panel(p,canvas,(115,135,1050,387))
            first=2 if mainlist else max(0,min(row-6,len(data)-11))
            for i in range(first,min(first+11,len(data)-1)):
                label,note=data[i]
                y=147+(i-first)*33
                sel=row==i
                if sel:
                    p.draw.rect(canvas,'#505050',(127,y-3,1026,32))
                    p.draw.rect(canvas,'white',(127,y-3,1026,32),2)
                color='#ffff88' if sel else 'white'
                txt(145,y+2,label,20,color,width=337)
                if mainlist and i-2<len(keys):
                    txt(500,y+2,display_version(current[keys[i-2]]),19,color,width=235)
                txt(762 if mainlist else 510,y+2,note,18,
                    '#ffdf48' if ' · conflit' in note or ' · à vérifier' in note or note.startswith('Patreon') else color if sel else '#b3fca7',
                    width=374 if mainlist else 620)
            center(529,'Appliquer depuis les profils graphiques' if page=='visuals' else msg or ('Choisir un composant pour voir ses versions.' if mainlist else
                              'Choisir une version pour vérifier sa compatibilité.'),17,'#ffffaa')
            stone(408,570,464,48,'Retour',row==len(data)-1)
        if warning:
            show_warning()
        elif private_code is not None:
            panel(220,64,840,576)
            center(92,'Mot de passe privé · Patrix HD et Physics Pro',28)
            hidden = ' '.join('•' * len(private_code[i:i+4]) for i in range(0,len(private_code),4))
            center(148,hidden or '8 à 32 lettres ou chiffres',24,'#a5f2d4')
            for i, label in enumerate((*keypad, *actions)):
                stone(*keys_rect[i],label,cursor==i,21 if i < len(keypad) else 18)
            center(548,'Souris, clavier ou manette · A pour saisir · B pour revenir',17)
            center(585,feedback or 'Le code est mémorisé sur cet appareil.',17,'#ffffaa')
        elif hd_prompt:
            target, amount, count = hd_prompt
            panel(154,200,972,310)
            center(242, f'Mettre à jour les ressources · {target}× ?', 30)
            center(298, f'{count} fichiers  ·  {amount/up.MiB:.1f} Mio à transférer', 22, '#a5f2d4')
            center(348, 'Installation manuelle ou téléchargement privé avec code', 17)
            for n,label in enumerate(('Retour', 'Mettre à jour')):
                stone(205+n*445,410,425,57,label,n==button,20)
        elif busy == 'hd':
            done,total,filename = transfer
            panel(170,230,940,250)
            center(265, filename if done < total else 'Vérification et application du profil…', 22, width=870)
            center(330, f'{done/up.MiB:.1f} / {total/up.MiB:.1f} Mio  ·  {100*done//total} %', 22)
            p.draw.rect(canvas, '#263643', (240,393,800,18))
            p.draw.rect(canvas, '#80e7c2', (240,393,800*done//total,18))
        elif busy in ('inspect','apply','choices','graphics','private'):
            panel(170,245,940,230)
            center(302,msg,25,width=860)
            scenery.meter(p,canvas,393)
        elif busy == 'batch':
            panel(220, 265, 840, 190)
            txt(250, 305, 'Sauvegarde et installation en cours…', 25, bold=True, width=780, center=True)
            scenery.meter(p,canvas,411)
            txt(250, 366, notice, 20, '#a5f2d4', width=780, center=True)
        elif not (prepared or offers or removing or login or busy=='install'):
            pad = bool(pads or codes)
            if page=='main' and current:
                fps,quit_keys = controls.game_keys(codes)
                txt(148,585,'En jeu',18,'#ffffaa',width=160,center=True)
                legend(355,596,*fps,'FPS')
                legend(690,596,*quit_keys,'Quitter')
                txt(148,636,'Menu',18,'#ffffaa',width=160,center=True)
            left = 64 if page=='accounts' else 355 if page=='main' and current else 245
            line_y = 647 if page=='main' and current else 656
            direction = ('updown',) if pad else ('key_up','key_down')
            legend(left,line_y,*direction,'Choisir')
            legend(left+224,line_y,'a' if pad else 'key_enter','Valider')
            legend(left+448,line_y,'b' if pad else 'key_escape','Retour')
            if page=='accounts':
                legend(775,656,'x' if pad else 'key_delete','Retirer ce compte')
        if removing:
            panel(170,208,940,296)
            txt(205,244,'Retirer ce compte ?',30,bold=True,width=870,center=True)
            txt(205,298,removing.name,25,'#a5f2d4',True,width=870,center=True)
            txt(205,347,'Uniquement sur cet appareil. Les mondes sont conservés.',18,width=870,center=True)
            for n,label in enumerate(('Annuler','Retirer')):
                x = 205 + n*445
                stone(x,407,425,57,label,n==button,20)
        if login:
            panel(240,45,800,641)
            txt(280,114,'Ajouter un compte',30,bold=True,width=720,center=True)
            if qr is not None:
                canvas.blit(qr,(490,193))
                txt(280,513,'Scannez ce code avec votre téléphone.',22,'#a5f2d4',width=720,center=True)
                txt(280,557,'Validez la connexion Microsoft sur votre téléphone.',17,width=720,center=True)
            else:
                txt(280,315,'Préparation…',24,width=720,center=True)
                scenery.meter(p,canvas,387)
            stone(456,614,368,48,'Retour',True,20)
        if prepared:
            item, _, issues = prepared
            panel(150, 157, 980, 405)
            txt(195, 191, titles[selected], 28, bold=True)
            txt(195, 249, display_version(current[selected]) + '    →    ' + item['version'], 22, '#a5f2d4')
            txt(195, 302, ('Conflits détectés' if item.get('conflicts') else 'Compatibilité non garantie') if issues else 'Compatible selon les dépendances déclarées',
                22, '#ffd7a3' if issues else '#a5f2d4', True)
            if issues:
                txt(195, 348, f'{issue+1}/{len(issues)}   ' + tr(issues[issue]), 17, width=880)
            if issues:
                center(386,'Risque de blocage du jeu ou de la connexion en ligne.',19,'#ffdf48',885)
            txt(
                195, 418, 'Copie des mondes avant le changement. Un retour de version ne convertit pas les mondes.'
                if selected == 'minecraft' else 'La connexion Microsoft pourrait ne plus fonctionner.' if selected=='prism' and issues else 'Manuel uniquement' if selected in runtimes.NAMES else 'Sauvegarde locale de la version actuelle avant remplacement.', 17,
                '#c4d6e8', width=880)
            for n, label in enumerate(
                ('Annuler', 'Forcer' if issues else 'Restaurer' if 'local' in item else 'Installer')):
                x = 195 + n * 448
                stone(x,477,419,58,label,n==button,20)
        if offers:
            h = 185 + len(offers) * 44
            top = (720 - h) // 2
            panel(135, top, 1010, h)
            center(top+30,'Mises à jour compatibles',28)
            for i, item in enumerate(offers):
                k = item['key']
                y = top + 90 + 44 * i
                txt(180, y, up.COMP[k][0], 19, bold=True)
                txt(485, y, display_version(current[k]) + '   →   ' + item['version'], 18, '#a5f2d4')
            for n, label in enumerate(('Plus tard', 'Mettre à jour')):
                x, y = 180 + n * 470, top + h - 81
                stone(x,y,440,52,label,n==button,20)
        present()

    if current and not auto_file.exists(): start('check')
    draw()
    ready()
    p.time.wait(250)
    p.event.clear([p.KEYDOWN, p.JOYBUTTONDOWN, p.JOYHATMOTION, p.JOYAXISMOTION])
    while True:
        clock.tick(60)
        if scan_pads and (pad_worker is None or not pad_worker.is_alive()):
            scan_pads = False
            pad_worker = Thread(target=read_pads,daemon=True)
            pad_worker.start()
        while not pad_results.empty():
            codes = pad_results.get()
            icons = controls.icons(p,codes)
        while not tool_results.empty():
            k, versions = tool_results.get()
            tools[k] = versions
            pending.discard(k)
        if login:
            result = login.poll()
            if result is not None:
                login.cancel()
                login = qr = None
                entries = accounts.profiles()
                chosen = accounts.active(entries)
                online = chosen is not None
                row = entries.index(chosen)+1 if chosen else 0
                current['prism'] = runtimes.prism_version(accounts.HOME)
                feedback = '' if result in (0,2) else 'Connexion impossible'
            elif len(login.image) == 2850 and qr is None:
                from PIL import Image
                tile = Image.frombytes('1',(150,150),bytes(login.image)).convert('RGB')
                qr = p.transform.scale(p.image.frombytes(tile.tobytes(),tile.size,'RGB'),(300,300))
                login.image.clear()
        if busy in ('install', 'batch') and not up.stop_install.is_set() and not progress.empty():
            while not progress.empty():
                notice = ('Installation · ' if busy == 'install' else '') + progress.get()
        while not hd_progress.empty():
            transfer = hd_progress.get()
        if not results.empty():
            if up.stop_install.is_set():
                return False
            finish()
        for e in p.event.get():
            move = 0
            ok = back = False
            if busy in ('apply', 'batch', 'choices', 'inspect', 'graphics', 'hd', 'private') or up.stop_install.is_set(): continue
            if e.type == p.QUIT and busy != 'install':
                if login: login.cancel()
                return False
            if (page == 'graphics' and 'R1' in resolutions and row == len(resolutions)+1
                    and not busy and not hd_prompt and private_code is None and up.private_folder()
                    and ((e.type == p.KEYDOWN and e.key == p.K_DELETE)
                         or (e.type == p.JOYBUTTONDOWN and e.button == 2))):
                private_code, cursor, feedback = '', 0, ''
                continue
            if private_code is not None:
                key = e.key if e.type == p.KEYDOWN else None
                padkey = e.button if e.type == p.JOYBUTTONDOWN else None
                dx = int(key == p.K_RIGHT or padkey == 14) - int(key == p.K_LEFT or padkey == 13)
                dy = int(key == p.K_DOWN or padkey == 12) - int(key == p.K_UP or padkey == 11)
                if e.type == p.JOYHATMOTION:
                    dx, dy = e.value[0], -e.value[1]
                if e.type == p.JOYAXISMOTION and e.axis in (0,1):
                    mark = ('private', e.instance_id, e.axis)
                    val = int(e.value > .65) - int(e.value < -.65)
                    if axes.get(mark,0) != val:
                        if e.axis: dy = val
                        else: dx = val
                    axes[mark] = val
                line, column = divmod(cursor,9)
                line = (line + dy) % 5
                columns = 4 if line == 4 else 9
                cursor = 9*line + ((min(column,columns-1) + dx) % columns)
                action = cursor if key == p.K_SPACE or padkey == 0 else None
                if e.type in (p.MOUSEMOTION, p.MOUSEBUTTONDOWN):
                    pos = mouse_pos(e)
                    hit = next((i for i, rect in enumerate(keys_rect) if rect.collidepoint(pos)), None)
                    if hit is None:
                        continue
                    cursor = hit
                    if e.type == p.MOUSEBUTTONDOWN and e.button == 1:
                        action = cursor
                if key == p.K_ESCAPE or padkey == 1 or action == 38:
                    private_code, feedback = None, ''
                elif key == p.K_BACKSPACE or padkey == 2 or action == 36:
                    private_code, feedback = private_code[:-1], ''
                elif action == 39:
                    try:
                        up.under(root, up.PRIVATE_KEY).unlink(missing_ok=True)
                        private_code, feedback = None, 'Code oublié'
                    except OSError:
                        feedback = 'Impossible d’oublier le code'
                elif key in (p.K_RETURN,p.K_KP_ENTER) or padkey == 7 or action == 37:
                    if 8 <= len(private_code) <= 32:
                        start('private', private_code)
                        private_code = None
                    else:
                        feedback = '8 à 32 lettres ou chiffres'
                elif action is not None or key is not None:
                    char = keypad[action] if action is not None else getattr(e,'unicode','').upper()
                    if len(char) == 1 and char in keypad:
                        private_code, feedback = (private_code+char)[:32], ''
                continue
            if e.type == p.MOUSEBUTTONDOWN and e.button == 1 and not (prepared or offers or login or removing or busy):
                pos = mouse_pos(e)
                if warning:
                    for i in range(2):
                        if p.Rect(104+i*548,610,524,57).collidepoint(pos):
                            button, ok = i, True
                elif hd_prompt:
                    for i in range(2):
                        if p.Rect(205+i*445,410,425,57).collidepoint(pos):
                            button, ok = i, True
                elif page == 'main' and current and p.Rect(322,347,636,61).collidepoint(pos):
                    row, ok = 1, True
                elif page == 'graphics':
                    tiers = 'R1' in resolutions
                    if p.Rect(58,516,425,57).collidepoint(pos):
                        back = True
                    for i in range(len(rows())-1):
                        if p.Rect(58,116+i*(78 if tiers else 66),425,56).collidepoint(pos):
                            row, ok = i, True
                            if tiers and i < len(resolutions):
                                resolution = resolutions[i]
                            elif tiers and i == len(resolutions)+1 and pos[0] >= 330:
                                resolution = resolutions[(resolutions.index(resolution)+1)%len(resolutions)]
                                ok = False
            if ((page == 'graphics' and (row == 5 or 'R1' in resolutions) and len(resolutions) > 1) or page == 'language' or (page=='main' and current and row>=2)) and not (prepared or offers or login or removing or warning or hd_prompt):
                step = 0
                if e.type == p.KEYDOWN:
                    step = int(e.key == p.K_RIGHT) - int(e.key == p.K_LEFT)
                elif e.type == p.JOYHATMOTION:
                    step = e.value[0]
                elif e.type == p.JOYBUTTONDOWN:
                    step = int(e.button == 14) - int(e.button == 13)
                elif e.type == p.JOYAXISMOTION and e.axis == 0:
                    horizontal = int(e.value > .65) - int(e.value < -.65)
                    if horizontal != axes.get(('x', e.instance_id), 0):
                        step = horizontal
                    axes['x', e.instance_id] = horizontal
                if step:
                    if page=='graphics':
                        resolution = resolutions[(resolutions.index(resolution) + step) % len(resolutions)]
                        if 'R1' in resolutions and row != len(resolutions)+1: row = resolutions.index(resolution)
                        feedback = ""
                    elif page=='main':
                        row = row ^ 1
                    elif 1 <= row < len(LANGUAGES):
                        next_row = row+1 if row%2 else row-1
                        if next_row<len(LANGUAGES): row = next_row
                    feedback = ''
                    continue
            if prepared or offers or removing or warning or hd_prompt:
                if e.type == p.KEYDOWN and e.key in (p.K_LEFT, p.K_RIGHT): move = 1
                elif e.type == p.JOYAXISMOTION and e.axis == 0:
                    horizontal = abs(e.value) > .65
                    if horizontal and not axes.get(('x', e.instance_id)): move = 1
                    axes['x', e.instance_id] = horizontal
                elif e.type == p.JOYHATMOTION and e.value[0]:
                    move = 1
                elif e.type == p.JOYBUTTONDOWN and e.button in (13, 14):
                    move = 1
                if move:
                    button = 1 - button
                    continue
            if e.type in (p.WINDOWEXPOSED, p.WINDOWSHOWN, p.WINDOWFOCUSGAINED, p.VIDEOEXPOSE):
                continue
            if e.type in (p.JOYDEVICEADDED,p.JOYDEVICEREMOVED):
                scan_pads = True
            if e.type == p.JOYDEVICEADDED:
                pad = p.joystick.Joystick(e.device_index)
                pads[pad.get_instance_id()] = pad
            if e.type == p.JOYDEVICEREMOVED: pads.pop(e.instance_id, None)
            if e.type == p.KEYDOWN:
                move = int(e.key == p.K_DOWN) - int(e.key == p.K_UP)
                ok = e.key in (p.K_RETURN, p.K_KP_ENTER, p.K_SPACE)
                back = e.key in (p.K_ESCAPE, p.K_BACKSPACE)
            if e.type == p.JOYHATMOTION: move = -e.value[1]
            if e.type == p.JOYAXISMOTION and e.axis == 1:
                v = int(e.value > .65) - int(e.value < -.65)
                if v != axes.get(e.instance_id, 0): move = v
                axes[e.instance_id] = v
            if e.type == p.JOYBUTTONDOWN:
                ok = e.button in (0, 7)
                back = e.button == 1
                move = int(e.button == 12) - int(e.button == 11)
            if login:
                if back:
                    login.cancel()
                    Thread(target=login.proc.wait,daemon=True).start()
                    login = qr = None
                continue
            if warning:
                if move:
                    button = 1-button
                if ok or back:
                    warning = None
                    if ok and button == 1:
                        start('graphics', 5)
                continue
            if hd_prompt:
                if move:
                    button = 1-button
                if ok or back:
                    if ok and button == 1:
                        transfer = (0, hd_prompt[1], 'Préparation…')
                        start('hd', 5)
                    hd_prompt = None
                continue
            if removing:
                if move:
                    button = 1-button
                elif back or ok:
                    if ok and button:
                        try:
                            accounts.forget(removing)
                            entries = accounts.profiles()
                            chosen = accounts.active(entries)
                            online = chosen is not None
                            row = min(row,len(entries))
                            feedback = ''
                        except (OSError,ValueError):
                            feedback = 'Enregistrement impossible'
                    removing = None
                continue
            if busy == 'install':
                if back or e.type == p.QUIT or ok:
                    up.stop_install.set()
                    notice = 'Arrêt en cours… Les fichiers vérifiés sont conservés.'
                continue
            if (page == 'accounts' and not (prepared or offers) and 1 <= row <= len(entries)
                    and ((e.type == p.JOYBUTTONDOWN and e.button == 2)
                         or (e.type == p.KEYDOWN and e.key == p.K_DELETE))):
                removing, button = entries[row-1], 0
                continue
            if not (move or ok or back): continue
            if busy == 'inspect': continue
            if offers:
                if move:
                    button = 1 - button
                elif back or ok:
                    if ok and button:
                        start('batch', offers)
                    offers = []
            elif prepared:
                if move and prepared[2]: issue = (issue + move) % len(prepared[2])
                if back or ok:
                    if ok and button == 1: start('apply', prepared)
                    prepared = None
            elif move:
                feedback = ""
                if page=='main' and current:
                    row = ([1,2,4,5,0,0] if move>0 else [5,0,1,1,2,3])[row]
                elif page=='language':
                    last=len(LANGUAGES)
                    if move>0:
                        row=0 if row==last else 1 if not row else min(row+2,last-1) if row<last-1 else last
                    else:
                        row=last if not row else last-1 if row==last else max(0,row-2)
                else:
                    row = (row + move) % len(rows())
                    if page == 'graphics' and 'R1' in resolutions and row < len(resolutions):
                        resolution = resolutions[row]
            elif page == 'accounts':
                try:
                    if back or row == len(entries)+2:
                        page, row = 'main', 2
                    elif row == len(entries)+1:
                        login = accounts.Login()
                    elif ok:
                        target = entries[row-1] if row else None
                        accounts.activate(target)
                        chosen, online = target, bool(target)
                        page, row = 'main', 0
                except (OSError, ValueError):
                    feedback = 'Connexion impossible'
            elif page == 'language':
                if back or row == len(LANGUAGES):
                    page, row = 'main', 4 if current else 1
                else:
                    try:
                        new_choice = LANGUAGES[row]
                        up.atomic(root / 'language.txt', (new_choice + '\n').encode())
                        choice = new_choice
                        feedback = 'Langue enregistrée'
                    except OSError:
                        feedback = 'Enregistrement impossible'
            elif page == 'main' and not back and row == (4 if current else 1):
                detected = es_language()
                page, row, feedback = 'language', LANGUAGES.index(choice), ''
            elif current is None:
                if back or row == 2: return False
                start('install')
                notice = 'Préparation…'
            elif page == 'main':
                if back or row == 5: return False
                if row == 2:
                    page, row, feedback = 'accounts', entries.index(chosen)+1 if chosen else 0, ''
                    continue
                if row == 0:
                    try:
                        up.check_test_runtime()
                    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
                        up.log(str(exc))
                        page, row, feedback = 'updates', 0, str(exc)[:65]
                        continue
                    if not online: return True
                    return ('prism', False, detected if choice == 'auto' else choice)
                feedback = ''
                if row == 1:
                    manual = False
                    resolutions = [32]
                    if not up.trial_enabled(root):
                        resolutions += [n for n in up.PATRIX_HD if up.hd_complete(n)]
                        if (root / up.ALPINE_SOURCE).is_file(): resolutions.append('alpine')
                    active = up.active_patrix(root)
                    resolution = active if active in resolutions else 32
                page, row = ('graphics' if row == 1 else 'updates'), 0
            elif page == 'graphics':
                if back or row == len(rows())-1:
                    if 'R1' in resolutions or manual:
                        manual, resolutions, resolution, row, feedback = False, [32], 32, 5, ''
                    else:
                        page, row = 'main', 1
                elif busy:
                    feedback = 'Vérification GitHub…'
                elif row == 5 and not manual and up.trial_enabled(root):
                    resolutions = list(up.TIERS)
                    active = up.selected_trial(root)
                    resolution = active if active in resolutions else {32:'R1',256:'R3'}.get(up.active_patrix(root),'R2')
                    row, feedback = resolutions.index(resolution), ''
                elif 'R1' in resolutions and row == len(resolutions)+1:
                    if up.private_folder():
                        offer_download()
                    else:
                        private_code, cursor, feedback = '', 0, ''
                elif 'R1' in resolutions and row == len(resolutions):
                    manual = True
                    resolutions = [32] + [n for n in up.PATRIX_HD if up.hd_complete(n)]
                    if (root / up.ALPINE_SOURCE).is_file(): resolutions.append('alpine')
                    active = up.active_patrix(root)
                    resolution = active if active in resolutions else 32
                    row, feedback = 5, ''
                else:
                    index = 5 if 'R1' in resolutions else row
                    # A normal preset never requires a password or a private server.
                    warning = up.tier_warning(resolution) if index == 5 else None
                    if warning:
                        button = 0
                    else:
                        start('graphics', index)
            elif back or row == len(rows()) - 1:
                if page == 'updates': page, row = 'main', 3
                else: page, row = 'updates', previous_row
            elif page == 'updates':
                if row == 0: start('check')
                elif row == 1:
                    if auto_file.exists(): auto_file.unlink()
                    else: auto_file.touch()
                    auto_disabled = auto_file.exists()
                elif row == len(keys)+2:
                    visual_rows = list(up.visual_status())
                    previous_row, page, row = row, 'visuals', 0
                elif not busy:
                    selected = keys[row - 2]
                    if selected == 'prism' and current[selected] == '0':
                        notice = runtimes.MISSING
                        continue
                    if selected in runtimes.NAMES:
                        previous_row = row
                        start('choices', selected)
                        continue
                    options = catalog[selected] + up.history(selected)
                    if options:
                        previous_row = row
                        page, row, notice = 'versions', 0, ''
                    elif not checked:
                        start('check')
                    else:
                        notice = status(selected) + ' · aucune copie locale'
            elif page == 'visuals':
                page, row, feedback = 'graphics', 5, ''
            else:
                start('inspect', options[row])
        draw()


def game_locale(folder):
    detected = es_language()
    os.environ['BATO_ES_LANGUAGE'] = detected
    selected = preference(folder)
    lang = detected if selected == 'auto' else selected
    code = dict(fr='fr_fr', en='en_us', es='es_es', de='de_de', it='it_it', pt='pt_pt',
                zh='zh_cn', ar='ar_sa', ja='ja_jp').get(lang)
    path = folder / 'game/options.txt'
    if not code or not path.is_file():
        return
    options = path.read_text()
    if not re.search(r'(?m)^lang:', options):
        up.atomic(path, (options.rstrip('\n') + '\nlang:' + code + '\n').encode())


PORT_ENTRY = b''


def prepare_visible_folder(base):
    """Upgrade only the stock legacy script. Move on next launch, outside this session."""
    import tempfile
    if not PORT_ENTRY or base.name != '.bato-minecraft':
        return
    entry = base.parent / 'Bato Minecraft.sh'
    visible = base.parent / 'Bato Minecraft'
    if visible.exists() or visible.is_symlink() or entry.is_symlink() or not entry.is_file():
        return
    if up.sha(entry.read_bytes()) != 'ac965bee9d99a0c67600d51a54e48d49b9bd6c92cbd8d0da5ab8c8726f1073ac':
        return
    with tempfile.TemporaryDirectory(dir=entry.parent) as tmp:
        staged = Path(tmp) / 'entry'
        staged.write_bytes(PORT_ENTRY)
        staged.chmod(0o755)
        os.replace(staged, entry)


def main(restart, ready):
    try:
        prepare_visible_folder(root)
    except OSError:
        traceback.print_exc()
    try:
        Path('/proc/self/comm').write_text('Bato Minecraft')
    except OSError:
        pass
    up.recover()
    environment = os.environ.copy()
    while True:
        try:
            mode = show(restart, ready)
        finally:
            if 'pygame' in sys.modules: sys.modules['pygame'].quit()
            os.environ.clear()
            os.environ.update(environment)
        if mode and not callable(mode) and not (isinstance(mode, tuple) and mode[1]):
            game_locale(root)
        if not isinstance(mode, tuple):
            if callable(mode): mode()
            elif mode: run()
            return
        _, manage, lang = mode
        restart = None
        try:
            code = accounts.run(manage, lang)
        except (ValueError, OSError):
            traceback.print_exc()
            code = 1
        if not manage and not code:
            return


if __name__ == '__main__':
    import bootstrap
    bootstrap.main()
