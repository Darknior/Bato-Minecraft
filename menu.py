from pathlib import Path
import xml.etree.ElementTree as ET
import os, sys, traceback
import base64, io, json, re
from functools import lru_cache

from launch import root, run

os.chdir(root)

import updates as up
import first_run
import accounts
from threading import Event, Thread
from queue import Queue


PREVIEWS = ()
ES = Path("/usr/share/emulationstation/resources/help")
SETTINGS = Path("/userdata/system/configs/emulationstation/es_settings.cfg")
ROOTS = (Path("/userdata/themes"), Path("/usr/share/emulationstation/themes"))
KEYS = {"a":"A", "b":"B", "updown":"UpDown",
        "select":"Select", "start":"Start", "button_hotkey":"Hotkey",
        "key_enter":"KeyEnter", "key_escape":"KeyEscape", "key_f3":"KeyF3",
        "key_up":"KeyUp", "key_down":"KeyDown"}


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
    ' validé sur Minecraft 26.3 uniquement', 'Profil Fabric prévu pour Minecraft ',
    ' requis', 'Ressources Mojang', 'Bibliothèques Mojang', 'Client Minecraft ', 'Simulation ', ' chunks',
)
PARTS = re.compile('|'.join(map(re.escape, FRAGMENTS)))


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


def artwork():
    settings = {x.get("name"):x.get("value") for x in ET.parse(SETTINGS).iter("string")}
    name = settings["ThemeSet"]
    if name in (".","..") or Path(name).name != name:
        return {}
    root = next((p/name for p in ROOTS if (p/name).is_dir()), None)
    if not root:
        return {}
    subset = next((v for k,v in settings.items() if k and k.lower().endswith(".helpsystem")), "")
    main = root/"theme.xml"
    files = [main]
    if subset and Path(subset).name == subset:
        files.insert(0,root/"config/help"/(subset+".xml"))
    result = {}
    for file in files:
        if not file.is_file():
            continue
        xml = ET.parse(file)
        for key, suffix in KEYS.items():
            value = xml.findtext(".//helpsystem/icon"+suffix)
            if value:
                path = (ES/value[7:] if value.startswith(":/help/") else file.parent/value).resolve()
                if (path.is_relative_to(root.resolve()) or path.is_relative_to(ES)) and path.is_file():
                    result.setdefault(key,path)
    # Animatics-DX's default colored style only sets a tint. Use its Xbox artwork.
    for key in KEYS:
        for folder in (root/"art/icons/keyboard",root/"art/icons/xboxlegacy",root/"art/icons",root/"icons"):
            for ext in (".png",".svg"):
                path = folder/(key+ext)
                if path.is_file():
                    result.setdefault(key,path)
    return result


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
    image = p.image.load(str(root / 'background.png')).convert()
    bg = p.transform.smoothscale(image, canvas.get_size())
    dim = p.Surface((1280, 720), p.SRCALPHA)
    for x in range(940):
        p.draw.line(dim, (8, 15, 32, max(0, min(225, 390 - int(.42 * x)))), (x, 0), (x, 720))
    bg.blit(dim, (0, 0))
    fonts = {}
    fontdir = next((Path('/usr/share/fonts') / d for d in ('dejavu', 'TTF', 'truetype/dejavu')
                    if (Path('/usr/share/fonts') / d / 'DejaVuSans.ttf').is_file()), Path('.'))

    def font_for(text, n, bold):
        lang = detected if choice == 'auto' else choice
        if re.search(r'[\u3000-\u9fff\uff01-\uffef]', text):
            face = asian_font('JP' if (lang.startswith('ja') and '简体中文' not in text) or '日本語' in text else 'SC')
        else:
            f = fontdir / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
            face = str(f) if f.exists() else None
        if (face, n) not in fonts:
            fonts[face, n] = p.font.Font(face, n)
        return fonts[face, n]

    def txt(x, y, s, n, color='#f5f6f7', bold=False, width=None, center=False):
        translated = tr(s)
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
            canvas.blit(img, (x, y + (height-img.get_height())//2))
            x += img.get_width()
        return size

    try:
        theme = artwork()
    except (OSError, KeyError, ValueError, ET.ParseError, TypeError):
        theme = {}

    def icon(key, label):
        path = theme.get(key)
        if path and path.parent.name == "xboxlegacy" and key in ("a", "b") and path.stem == key:
            path = path.with_stem("b" if key == "a" else "a")
        for src in (path, ES / (key + ".svg"), ES / ("dpad_" + key + ".svg")):
            if src and src.is_file():
                try:
                    raw = p.image.load(str(src)).convert_alpha()
                    box = raw.get_rect().fit((0, 0, 48, 25))
                    return p.transform.smoothscale(raw, box.size)
                except (p.error, OSError, ValueError):
                    pass
        glyph = font_for(label, 14, True).render(visual(label), True, "#102036")
        cap = p.Surface((max(24, glyph.get_width()+12), 23), p.SRCALPHA)
        p.draw.rect(cap, "#8298ad", cap.get_rect(), border_radius=5)
        p.draw.rect(cap, "#eff6fc", (0, 0, cap.get_width(), 20), border_radius=5)
        cap.blit(glyph, glyph.get_rect(center=(cap.get_width()//2, 10)))
        return cap

    labels = dict(a="A", b="B", button_hotkey="HK", select="Select", start="Start",
                  updown="↕", key_up="↑", key_down="↓", key_enter="Entrée", key_escape="Échap", key_f3="F3")
    def load_icons():
        return {key: icon(key, tr(label)) for key, label in labels.items()}

    icons = load_icons()

    def legend(x, y, *parts, color="#e1e9ee"):
        for part in parts:
            if part in icons:
                img = icons[part]
                canvas.blit(img, img.get_rect(midleft=(x, y)))
                x += img.get_width() + 7
            else:
                x += txt(x, y-11, part, 18, color) + 8

    def panel(x, y, w, h):
        shade = p.Surface(canvas.get_size(), p.SRCALPHA)
        shade.fill((4, 9, 24, 202))
        canvas.blit(shade, (0, 0))
        p.draw.rect(canvas, '#20324b', (x, y, w, h), border_radius=14)

    def present():
        screen.blit(p.transform.scale(canvas, screen.get_size()), (0, 0))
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
                canvas.blit(bg, (0, 0))
                panel(195, 260, 890, 190)
                txt(244, 297, 'Bato Minecraft   ' + launcher, 28, bold=True)
                txt(244, 366, message, 22, '#a5f2d4')
                present()
            p.event.pump()
            p.time.wait(30)

    offers = []
    profile = up.base() if (root / 'base.json').exists() else None
    current = up.installed() if profile and up.client_ready(profile[0]) else None
    progress = Queue()
    auto_file = root / 'updates-disabled'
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
    keys = list(up.COMP)

    def start(task, arg=None):
        nonlocal busy, notice
        if busy: return
        busy = task
        notice = ''

        def worker():
            try:
                if task == 'check':
                    result = up.check()
                    result = (*result, up.compatible_updates(result[0], current))
                elif task == 'install':
                    first_run.install(progress.put)
                    result = up.installed()
                elif task == 'inspect': result = up.prepare(arg)
                else: result = up.apply(arg, force=bool(arg[2]))
                results.put((result, None))
            except up.futures.CancelledError:
                results.put((None, 'Installation interrompue'))
            except Exception as e:
                up.log(traceback.format_exc())
                results.put((None, str(e) or type(e).__name__))

        Thread(target=worker, daemon=(task == 'check')).start()

    def status(k):
        if k == 'texture' and k in failed: return 'Modrinth inaccessible'
        if k in failed: return 'Mojang inaccessible' if k == 'minecraft' else 'GitHub inaccessible'
        if not checked: return 'Non vérifié'
        return version_status(catalog[k], current[k])

    def finish():
        nonlocal busy, notice, catalog, failed, checked, page, row, current, prepared, button, issue
        nonlocal offers
        data, error = results.get()
        task, busy = busy, ''
        if error:
            notice = 'Erreur · ' + error
        elif task == 'install':
            current, notice, row = data, 'Installation terminée', 0
            if not auto_file.exists(): start('check')
        elif task == 'check':
            catalog, failed, compatible = data
            if page == 'main' and compatible:
                offers = compatible
                button = 0
            checked = True
            notice = update_summary(catalog, current, compatible, failed)
        elif task == 'inspect':
            prepared = data
            button = issue = 0
        else:
            current = data
            page, row = 'updates', previous_row
            if selected == 'minecraft':
                catalog['texture'] = []
            if checked:
                start('check')
            notice = 'Installation terminée · ' + up.COMP[selected][0] + ' ' + current[selected]

    profiles = accounts.Profiles()
    auth = None
    challenge = None
    account_msg = profiles.problem
    removing = False

    def begin_login(uid, play):
        nonlocal auth, page, row, challenge, account_msg
        page, row, challenge, account_msg = 'accounts', 0, None, ''
        cancel, events = Event(), Queue()
        auth = cancel, events, play

        def worker():
            try:
                result = profiles.authenticate(uid, lambda info: events.put(('code', info)), cancel)
                events.put(('done', result))
            except accounts.Failure as exc:
                events.put(('error', str(exc)))
            except Exception:
                events.put(('error', 'Service indisponible'))

        Thread(target=worker, daemon=True).start()

    @lru_cache(maxsize=10)
    def face(encoded):
        try:
            skin = p.image.load(io.BytesIO(base64.b64decode(encoded)))
            head = skin.subsurface((8, 8, 8, 8)).copy()
            head.blit(skin, (0, 0), (40, 8, 8, 8))
            return p.transform.scale(head, (32, 32))
        except (ValueError, p.error):
            return None

    def account_rows():
        if removing:
            return [('ANNULER', ''), ('Retirer ce compte', profiles.saved[profiles.active]['name'])]
        result = [('Profil local', 'Actif' if not profiles.active else ''),
                  ('Connexion Microsoft', 'Licence Java requise')]
        result.extend((v['name'], 'Actif' if uid == profiles.active else 'Microsoft')
                      for uid, v in profiles.saved.items())
        if profiles.active:
            result.append(('Connexion automatique', 'Oui' if profiles.auto else 'Non'))
            result.append(('Retirer ce compte', profiles.saved[profiles.active]['name']))
        return result + [('Retour', '')]

    def language_row():
        name = LANGUAGE_NAMES[choice]
        if choice == 'auto':
            name += '  ·  ' + LANGUAGE_NAMES[detected]
        return ('Langue', name)

    def rows():
        if page == "accounts": return account_rows()
        if page == 'language':
            return [(LANGUAGE_NAMES[key], '') for key in LANGUAGES] + [('Retour', '')]
        if busy == 'install':
            return [('Installation en cours', 'Les fichiers vérifiés seront conservés.'),
                    ('Annuler et quitter', 'Reprendre au prochain lancement')]
        if current is None:
            resume = not profile and (root / '.installing').exists()
            version = profile[0] if profile else first_run.MC
            action = 'Réparer' if profile else 'Installer'
            title = 'Reprendre l’installation' if resume else f'{action} Minecraft Java {version}'
            hint = (f'Minecraft Java {version}  ·  Les fichiers vérifiés seront réutilisés.'
                    if resume else 'Licence Minecraft Java requise  ·  2 Gio libres  ·  Internet')
            return [(title, hint), language_row(),
                    ('Quitter', 'Retour à EmulationStation')]
        if page == 'main':
            hint = ('En ligne · ' + profiles.saved[profiles.active]['name'] if profiles.active
                    else 'Solo et multijoueur local  ·  1 à 4 joueurs')
            return [('Lancer Minecraft  ' + current['minecraft'], hint),
                    ('Profils graphiques', 'Comparer cinq rendus et choisir la qualité'),
                    ('Mises à jour', notice or 'Versions, compatibilité et restauration'),
                    language_row(),
                    ('Compte Microsoft', profiles.saved.get(profiles.active, {}).get('name', 'Profil local')),
                    ('Quitter', 'Retour à EmulationStation')]
        if page == 'graphics':
            return [(v[0], v[-1]) for v in up.PRESETS] + [('Retour', '')]
        if page == 'updates':
            return [('Vérifier maintenant', 'Mojang + GitHub + Modrinth'),
                    ('Vérifier les modules au démarrage', 'Non' if auto_file.exists() else 'Oui')
                    ] + [(up.COMP[k][0], status(k)) for k in keys] + [('Retour', '')]
        return [(x['version'], ('Copie locale' if 'local' in x else 'Modrinth' if selected == 'texture' else 'Mojang' if x.get('mojang') else 'GitHub · ' +
                                ('Préversion' if x['preview'] else 'Release')) + '   ' + x['tag'])
                for x in options] + [('Retour', '')]

    credit_path = fontdir / 'DejaVuSans.ttf'
    credit = p.font.Font(str(credit_path) if credit_path.exists() else None, 16)
    signature = credit.render('by Darknior & GPT', True, '#e1e9ee')
    badge = p.Surface((signature.get_width()+24, 31), p.SRCALPHA)
    p.draw.rect(badge, (8, 15, 32, 152), badge.get_rect(), border_radius=8)
    badge.blit(signature, signature.get_rect(center=badge.get_rect().center))

    def draw():
        canvas.blit(bg, (0, 0))
        data = rows()
        msg = {
            'check': 'Vérification GitHub…',
            'inspect': 'Analyse du fichier et des dépendances…',
            'apply': 'Sauvegarde et installation en cours…'
        }.get(busy, notice)
        if page == 'main':
            txt(80, 38, 'JAVA EDITION    /    BATOCERA    ·    ' + launcher, 19, '#9de6cb', True)
            txt(75, 61, 'Bato Minecraft', 61, bold=True)
            for i, (label, note) in enumerate(data):
                y = 142 + 74 * i if current else 151 + 86 * i
                sel = row == i
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1a293f', (78, y, 678, 68 if current else 78), border_radius=9)
                txt(102, y + 4, label, 25, '#0e2931' if sel else '#ffffff', True, width=630)
                txt(103, y + 37, (msg if current and i == 2 and msg else note), 17, '#21404a' if sel else '#b5c5d6', width=630)
            canvas.blit(badge, badge.get_rect(bottomright=(1248, 690)))
            if current is None:
                txt(80, 450, 'Téléchargement depuis Mojang et les dépôts des composants.', 18, width=690)
                txt(80, 482, 'Utilisez votre licence Minecraft Java · minecraft.net/eula', 18, width=690)
                detail = tr(notice or 'Le menu installe aussi Java, Fabric, les mods et le shader.')
                txt(80, 530, detail[:62], 18, '#ffd7a3')
                if len(detail) > 62: txt(80, 557, detail[62:124], 17, '#ffd7a3')
            else:
                legend(80, 608, "button_hotkey", "+", "select", "/", "key_f3", "FPS", color="#9de6cb")
                legend(324, 608, "button_hotkey", "+", "start", "Quitter", color="#9de6cb")
        elif page == 'accounts':
            panel(74, 44, 1132, 575)
            txt(110, 75, 'Compte Microsoft', 31, bold=True, width=900)
            if auth:
                if challenge:
                    url, code, matrix = challenge
                    txt(110, 180, 'Ouvrez ce lien et saisissez le code', 23, width=610)
                    txt(110, 240, url, 25, '#a5f2d4', width=630)
                    txt(110, 300, code, 44, bold=True, width=620)
                    for j, line in enumerate(matrix):
                        for i, pixel in enumerate(line):
                            canvas.fill('black' if pixel else 'white', (785+i*8,145+j*8,8,8))
                else:
                    txt(110, 225, 'Connexion en cours…', 28)
                txt(110, 530, 'B / Esc · ANNULER', 22, '#a5f2d4')
            else:
                first = max(0, min(len(data)-7, row-5))
                for i, (label, note) in enumerate(data[first:first+7], first):
                    y = 144 + (i-first)*50
                    sel = i == row
                    if sel: p.draw.rect(canvas, '#a5f2d4', (103,y,1068,45), border_radius=6)
                    color = '#0e2931' if sel else '#ffffff'
                    x = 120
                    if not removing and 2 <= i < 2+len(profiles.saved):
                        skin = list(profiles.saved.values())[i-2].get('skin')
                        image = skin and face(skin)
                        if image:
                            canvas.blit(image, (x, y+6))
                            x += 44
                    txt(x, y+9, label, 21, color, sel, width=540)
                    txt(738, y+9, note, 19, color, width=410)
                txt(110, 516, account_msg or 'Changer de profil peut changer votre inventaire.', 20, '#ffd7a3', width=1050)
                txt(110, 560, 'Multijoueur → Ajouter un serveur', 19, '#a5f2d4', width=1050)
        elif page == 'language':
            p.draw.rect(canvas, '#102036', (48, 36, 1184, 578), border_radius=18)
            txt(84, 58, 'Langue du menu', 34, bold=True, width=1100)
            txt(84, 111, 'Suivre la langue d’EmulationStation', 19, '#9de6cb', width=1100)
            first = (row // 12) * 12
            for i, (label, _) in enumerate(data[first:first+12], first):
                x = 82 + ((i-first) // 6) * 570
                y = 160 + ((i-first) % 6) * 65
                sel = row == i
                color = '#102036' if sel else '#ffffff'
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1c3049', (x, y, 545, 55), border_radius=9)
                if i == 0:
                    label = tr('Auto') + '  ·  ' + LANGUAGE_NAMES[detected]
                txt(x+22, y+11, label, 23, color, True, width=465)
                if i == LANGUAGES.index(choice):
                    p.draw.circle(canvas, '#165845' if sel else '#a5f2d4', (x+510, y+28), 8)
            txt(84, 560, feedback, 18, '#ffd7a3', width=900)
            if len(data) > 12:
                txt(1080, 560, f'{first//12+1} / {(len(data)+11)//12}', 18)
        elif page == 'graphics':
            p.draw.rect(canvas, '#102036', (34, 36, 1212, 585), border_radius=18)
            txt(68, 61, 'Profils graphiques', 35, bold=True)
            txt(543, 79, 'APERÇU EN JEU     /     SOLO', 15, '#9de6cb', True, width=672)
            for i, (label, _) in enumerate(data):
                y = 128 + i * 75
                sel = row == i
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1c3049', (66, y, 440, 63), border_radius=9)
                txt(88, y + 15, label, 23, '#102036' if sel else '#ffffff', True, width=258)
                if i < len(up.PRESETS):
                    txt(358, y + 20, str(up.PRESETS[i][1]) + ' chunks', 16, '#204438' if sel else '#adbed4', width=131)
            if row < len(up.PRESETS):
                _, view, sim, hd, light, desc = up.PRESETS[row]
                if row not in previews:
                    try:
                        source = (io.BytesIO(base64.b64decode(PREVIEWS[row])) if PREVIEWS
                                  else str(root / 'previews' / f'{row + 1}.jpg'))
                        previews[row] = p.transform.smoothscale(p.image.load(source).convert(), (672, 378))
                    except (OSError, p.error):
                        previews[row] = None
                if previews[row]:
                    canvas.blit(previews[row], (542, 128))
                else:
                    txt(756, 300, 'Aperçu indisponible', 22)
                txt(543, 520, desc, 20, bold=True, width=672)
                style = 'Default HD 512×' if hd else 'Textures d’origine'
                light_label = 'Shaders activés' if light else 'Sans shaders'
                txt(543, 558, f'{style}   ·   {light_label}   ·   Simulation {sim} chunks', 18, '#9de6cb', width=672)
                txt(68, 583, feedback or 'Valider pour appliquer au prochain lancement.', 16, '#ffd7a3', width=440)
            else:
                txt(545, 300, 'Revenir au menu principal', 24, bold=True)
        else:
            p.draw.rect(canvas, '#152539', (64, 38, 1152, 582), border_radius=12)
            title = 'Mises à jour' if page == 'updates' else up.COMP[selected][0]
            txt(99, 60, title, 31, bold=True)
            txt(752, 75, 'Java  ' + current['java'] if page == 'updates' else 'Installé   ' + display_version(current[selected]),
                17, '#9de6cb')
            first = max(0, min(row - 7, len(data) - 10))
            for i, (label, note) in enumerate(data[first:first + 10], first):
                y = 127 + (i - first) * 43
                sel = row == i
                if sel: p.draw.rect(canvas, '#a5f2d4', (87, y - 5, 1106, 39), border_radius=5)
                color = '#0e2931' if sel else '#ffffff'
                txt(102, y, label, 19, color, sel, width=383)
                if page == 'updates' and 2 <= i < len(keys) + 2: txt(499, y, display_version(current[keys[i - 2]]), 18, color)
                txt(795 if page == 'updates' else 539, y, note, 18,
                    color if sel else '#ffd7a3' if ' · conflit' in note or ' · à vérifier' in note else '#a5f2d4', width=390 if page == 'updates' else 650)
            txt(
                100, 567, msg[:100] or ('Choisir un composant pour voir ses versions.' if page == 'updates' else
                                        'Choisir une version pour vérifier sa compatibilité.'), 17, '#ffd7a3')
        if not prepared and not offers and not auth:
            legend(80, 658, "updown", "/", "key_up", "key_down", "Choisir")
            legend(324, 658, "a", "/", "key_enter", "Valider")
            legend(571, 658, "b", "/", "key_escape", "Annuler et quitter" if busy == "install" else "Retour")
        if prepared:
            item, _, issues = prepared
            panel(150, 157, 980, 405)
            txt(195, 191, up.COMP[selected][0], 28, bold=True)
            txt(195, 249, display_version(current[selected]) + '    →    ' + item['version'], 22, '#a5f2d4')
            txt(195, 302, ('Conflits détectés' if item.get('conflicts') else 'Compatibilité non garantie') if issues else 'Compatible selon les dépendances déclarées',
                22, '#ffd7a3' if issues else '#a5f2d4', True)
            if issues:
                txt(195, 348, f'{issue+1}/{len(issues)}   ' + tr(issues[issue]), 17, width=880)
            txt(
                195, 394, 'Copie des mondes avant le changement. Un retour de version ne convertit pas les mondes.'
                if selected == 'minecraft' else 'Sauvegarde locale de la version actuelle avant remplacement.', 17,
                '#c4d6e8', width=880)
            for n, label in enumerate(
                ('ANNULER', 'FORCER' if issues else 'RESTAURER' if 'local' in item else 'INSTALLER')):
                x = 195 + n * 448
                p.draw.rect(canvas, '#a5f2d4' if n == button else '#354e68', (x, 458, 419, 58), border_radius=6)
                txt(x + 65, 474, label, 18, '#0e2931' if n == button else '#ffffff', True, width=287, center=True)
        if offers:
            h = 185 + len(offers) * 44
            top = (720 - h) // 2
            panel(135, top, 1010, h)
            txt(180, top + 30, 'Mises à jour compatibles', 28, bold=True)
            for i, item in enumerate(offers):
                k = item['key']
                y = top + 90 + 44 * i
                txt(180, y, up.COMP[k][0], 19, bold=True)
                txt(485, y, display_version(current[k]) + '   →   ' + item['version'], 18, '#a5f2d4')
            for n, label in enumerate(('PLUS TARD', 'VOIR LES VERSIONS')):
                x, y = 180 + n * 470, top + h - 81
                p.draw.rect(canvas, '#a5f2d4' if n == button else '#354e68', (x, y, 440, 52), border_radius=6)
                txt(x + 75, y + 14, label, 18, '#0e2931' if n == button else '#ffffff', True, width=290, center=True)
        present()

    if current and not auto_file.exists(): start('check')
    draw()
    ready()
    p.time.wait(250)
    p.event.clear([p.KEYDOWN, p.JOYBUTTONDOWN, p.JOYHATMOTION, p.JOYAXISMOTION])
    while True:
        clock.tick(35)
        if auth and not auth[1].empty():
            kind, value = auth[1].get()
            challenge = None
            if kind == 'code':
                if value:
                    try:
                        import qrcode
                        qr = qrcode.QRCode()
                        qr.add_data(value[0])
                        matrix = qr.get_matrix()
                    except ImportError:
                        matrix = []
                    challenge = (*value, matrix)
            else:
                play = auth[2]
                auth = None
                if kind == 'error':
                    account_msg = value
                else:
                    try:
                        session = value[0]
                        profiles.commit(session.uid, add=value)
                        if play:
                            return lambda: run(session=session)
                        page, row = 'main', 0
                    except accounts.Failure as exc:
                        account_msg = str(exc)
            draw()
        if busy == 'install' and not up.stop_install.is_set() and not progress.empty():
            while not progress.empty():
                notice = 'Installation · ' + progress.get()
            draw()
        if not results.empty():
            if up.stop_install.is_set():
                return False
            finish()
            draw()
        for e in p.event.get():
            move = 0
            ok = back = False
            if busy == 'apply' or up.stop_install.is_set(): continue
            if e.type == p.QUIT and busy != 'install': return False
            if page == 'language' and not prepared and not offers:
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
                    row = min(len(LANGUAGES), max(0, row + 6*step))
                    feedback = ''
                    draw()
                    continue
            if prepared or offers:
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
                    draw()
                    continue
            if e.type in (p.WINDOWEXPOSED, p.WINDOWSHOWN, p.WINDOWFOCUSGAINED, p.VIDEOEXPOSE):
                draw()
                continue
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
            if auth:
                if back:
                    auth[0].set()
                    auth, challenge = None, None
                    draw()
                continue
            if busy == 'install':
                if back or e.type == p.QUIT or (row == 1 and ok):
                    up.stop_install.set()
                    notice = 'Arrêt en cours… Les fichiers vérifiés sont conservés.'
                    draw()
                elif move:
                    row = (row + move) % 2
                    draw()
                continue
            if not (move or ok or back): continue
            if busy == 'inspect': continue
            if offers:
                if move:
                    button = 1 - button
                elif back or ok:
                    if ok and button:
                        page, row = 'updates', 2 + keys.index(offers[0]['key'])
                    offers = []
            elif prepared:
                if move and prepared[2]: issue = (issue + move) % len(prepared[2])
                if back or ok:
                    if ok and button == 1: start('apply', prepared)
                    prepared = None
            elif move:
                feedback = ""
                row = (row + move) % len(rows())
            elif page == 'accounts':
                try:
                    account_msg = profiles.problem
                    if removing:
                        if not back and row == 1:
                            profiles.commit(remove=profiles.active)
                        removing, row = False, 0
                    elif back or row == len(rows())-1:
                        page, row = 'main', 4
                    elif row == 1:
                        begin_login('', False)
                    elif row == 0:
                        if profiles.active: profiles.commit()
                        page, row = 'main', 0
                    elif row < 2+len(profiles.saved):
                        begin_login(list(profiles.saved)[row-2], False)
                    elif row == 2+len(profiles.saved):
                        profiles.commit(profiles.active, auto=not profiles.auto)
                    else:
                        removing, row = True, 0
                except accounts.Failure as exc:
                    account_msg = str(exc)
            elif page == 'language':
                if back or row == len(LANGUAGES):
                    page, row = 'main', 3 if current else 1
                else:
                    try:
                        new_choice = LANGUAGES[row]
                        up.atomic(root / 'language.txt', (new_choice + '\n').encode())
                        choice = new_choice
                        icons = load_icons()
                        feedback = 'Langue enregistrée'
                    except OSError:
                        feedback = 'Enregistrement impossible'
            elif page == 'main' and not back and row == (3 if current else 1):
                detected = es_language()
                page, row, feedback = 'language', LANGUAGES.index(choice), ''
            elif current is None:
                if back or row == 2: return False
                start('install')
                notice = 'Préparation…'
            elif page == 'main':
                if back or row == 5: return False
                if row == 4:
                    page, row, account_msg = 'accounts', 0, profiles.problem
                    draw()
                    continue
                if row == 0:
                    if not profiles.active: return True
                    begin_login(profiles.active, True)
                    draw()
                    continue
                feedback = ''
                page, row = ('graphics' if row == 1 else 'updates'), 0
            elif page == 'graphics':
                if back or row == len(up.PRESETS):
                    page, row = 'main', 1
                else:
                    try:
                        up.apply_graphics(row)
                        feedback = 'Profil appliqué  ·  ' + up.PRESETS[row][0]
                    except (OSError, ValueError, RuntimeError) as err:
                        feedback = str(err)[:48]
            elif back or row == len(rows()) - 1:
                if page == 'updates': page, row = 'main', 2
                else: page, row = 'updates', previous_row
            elif page == 'updates':
                if row == 0: start('check')
                elif row == 1:
                    if auto_file.exists(): auto_file.unlink()
                    else: auto_file.touch()
                elif not busy:
                    selected = keys[row - 2]
                    options = catalog[selected] + up.history(selected)
                    if options:
                        previous_row = row
                        page, row, notice = 'versions', 0, ''
                    elif not checked:
                        start('check')
                    else:
                        notice = status(selected) + ' · aucune copie locale'
            else:
                start('inspect', options[row])
            draw()


def main(restart, ready):
    try:
        Path('/proc/self/comm').write_text('Bato Minecraft')
    except OSError:
        pass
    up.recover()
    environment = os.environ.copy()
    try:
        mode = show(restart, ready)
    finally:
        if 'pygame' in sys.modules: sys.modules['pygame'].quit()
        os.environ.clear()
        os.environ.update(environment)
    if callable(mode): mode()
    elif mode: run()


if __name__ == '__main__':
    import bootstrap
    bootstrap.main()
