from pathlib import Path
import xml.etree.ElementTree as ET
import os, sys, traceback
import base64, io

from launch import root, run

os.chdir(root)

import updates as up
import first_run
from threading import Thread
from queue import Queue


PREVIEWS = ()
ES = Path("/usr/share/emulationstation/resources/help")
SETTINGS = Path("/userdata/system/configs/emulationstation/es_settings.cfg")
ROOTS = (Path("/userdata/themes"), Path("/usr/share/emulationstation/themes"))
KEYS = {"a":"A", "b":"B", "updown":"UpDown",
        "select":"Select", "start":"Start", "button_hotkey":"Hotkey",
        "key_enter":"KeyEnter", "key_escape":"KeyEscape", "key_f3":"KeyF3",
        "key_up":"KeyUp", "key_down":"KeyDown"}


LANGUAGES = ('auto', 'en', 'fr')
LANGUAGE_NAMES = {'auto': 'Auto', 'en': 'English', 'fr': 'Français'}


def es_language(config=Path('/userdata/system/batocera.conf'), settings=SETTINGS):
    import re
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
    return 'fr' if re.match(r'^fr(?:$|[-_.@])', locale, re.I) else 'en'


def preference(folder):
    try:
        value = (folder / 'language.txt').read_text().strip()
    except (OSError, UnicodeError):
        return 'auto'
    return value if value in LANGUAGES else 'auto'


EN = {
    'Erreur': 'Error', 'Profil appliqué': 'Preset applied', 'bilan partiel': 'partial results',
    'aucune copie locale': 'no local backup', 'à vérifier': 'check required', 'conflit': 'conflict',
    'Langue': 'Language',
    'Langue du menu': 'Menu language',
    'Suivre la langue d’EmulationStation': 'Use the EmulationStation language',
    'Version du lanceur incohérente': 'Launcher version mismatch',
    'Opération interrompue annulée': 'Interrupted operation rolled back',
    'Vérification manuelle': 'Manual check',
    'Langue enregistrée': 'Language saved',
    'Enregistrement impossible': 'Could not save your preference',
    'Non installé': 'Not installed',
    'Aucune mise à jour listée': 'No updates listed',
    'À jour': 'Up to date',
    'Vérification incomplète': 'Check incomplete',
    'Aucune mise à jour compatible': 'No compatible updates',
    'Entrée': 'Enter',
    'Échap': 'Esc',
    'Recherche d’une nouvelle version…': 'Checking for a new launcher version…',
    'Modrinth inaccessible': 'Modrinth unavailable',
    'GitHub inaccessible': 'GitHub unavailable',
    'Mojang inaccessible': 'Mojang unavailable',
    'Non vérifié': 'Not checked',
    'Installation interrompue': 'Installation interrupted',
    'Installation terminée': 'Installation complete',
    'Installation en cours': 'Installing Minecraft',
    'Les fichiers vérifiés seront conservés.': 'Verified files will be kept.',
    'Annuler et quitter': 'Cancel and quit',
    'Reprendre au prochain lancement': 'Resume next time',
    'Réparer': 'Repair',
    'Installer': 'Install',
    'Reprendre l’installation': 'Resume installation',
    'Licence Minecraft Java requise  ·  2 Gio libres  ·  Internet': 'Minecraft Java license required  ·  2 GiB free  ·  Internet',
    'Quitter': 'Quit',
    'Retour à EmulationStation': 'Return to EmulationStation',
    'Solo et multijoueur local  ·  1 à 4 joueurs': 'Single player and local co-op  ·  1–4 players',
    'Profils graphiques': 'Graphics presets',
    'Comparer cinq rendus et choisir la qualité': 'Compare five presets and choose a quality level',
    'Mises à jour': 'Updates',
    'Versions, compatibilité et restauration': 'Versions, compatibility and rollback',
    'Retour': 'Back',
    'Vérifier maintenant': 'Check now',
    'Vérifier les modules au démarrage': 'Check components on startup',
    'Non': 'No',
    'Oui': 'Yes',
    'Copie locale': 'Local backup',
    'Préversion': 'Preview',
    'Vérification GitHub…': 'Checking GitHub…',
    'Analyse du fichier et des dépendances…': 'Checking file and dependencies…',
    'Sauvegarde et installation en cours…': 'Backing up and installing…',
    'Téléchargement depuis Mojang et les dépôts des composants.': 'Downloads from Mojang and the component repositories.',
    'Utilisez votre licence Minecraft Java · minecraft.net/eula': 'Use your Minecraft Java license · minecraft.net/eula',
    'Le menu installe aussi Java, Fabric, les mods et le shader.': 'The launcher also installs Java, Fabric, mods and shaders.',
    'APERÇU EN JEU     /     SOLO': 'IN-GAME PREVIEW     /     SINGLE PLAYER',
    'Aperçu indisponible': 'Preview unavailable',
    'Essentiel': 'Essential',
    'Détails HD': 'HD detail',
    'Lumière': 'Lighting',
    'Le rendu classique pour les petits PC et les VM.': 'Classic visuals for low-end PCs and virtual machines.',
    'Plus de paysage, avec les textures d’origine.': 'See farther with the original textures.',
    'Des blocs plus fins, sans le coût des shaders.': 'Sharper blocks without the extra cost of shaders.',
    'Reflets et ombres avec les textures d’origine.': 'Reflections and shadows with the original textures.',
    'Longue distance, textures HD et éclairage avancé.': 'Long views, HD textures and advanced lighting.',
    'Textures d’origine': 'Original textures',
    'Shaders activés': 'Shaders on',
    'Sans shaders': 'Shaders off',
    'Valider pour appliquer au prochain lancement.': 'Confirm to apply on the next launch.',
    'Revenir au menu principal': 'Return to the main menu',
    'Choisir un composant pour voir ses versions.': 'Choose a component to see its versions.',
    'Choisir une version pour vérifier sa compatibilité.': 'Choose a version to check compatibility.',
    'Choisir': 'Select',
    'Valider': 'Confirm',
    'Conflits détectés': 'Conflicts detected',
    'Compatibilité non garantie': 'Compatibility not guaranteed',
    'Compatible selon les dépendances déclarées': 'Compatible according to declared dependencies',
    'Copie des mondes avant le changement. Un retour de version ne convertit pas les mondes.': 'Worlds are backed up first. Rolling back does not convert worlds.',
    'Sauvegarde locale de la version actuelle avant remplacement.': 'The current version will be backed up locally before replacement.',
    'ANNULER': 'CANCEL',
    'FORCER': 'FORCE',
    'RESTAURER': 'RESTORE',
    'INSTALLER': 'INSTALL',
    'Mises à jour compatibles': 'Compatible updates',
    'PLUS TARD': 'LATER',
    'VOIR LES VERSIONS': 'VIEW VERSIONS',
    'Arrêt en cours… Les fichiers vérifiés sont conservés.': 'Stopping… Verified files will be kept.',
    'Préparation…': 'Preparing…',
    'Fichier trop volumineux': 'File too large',
    'Empreinte invalide': 'Checksum mismatch',
    'Java incomplet': 'Incomplete Java runtime',
    'Shader invalide': 'Invalid shader',
    'Linux x86_64 requis': 'Linux x86_64 required',
    'Profil déjà installé': 'Profile already installed',
    'Utilisez un dossier vierge pour cette installation': 'Use an empty folder for this installation',
    '2 Gio libres requis': '2 GiB of free space required',
    'Mods incomplets': 'Missing mods',
    'Version invalide': 'Invalid version',
    'Chemin invalide': 'Invalid path',
    'Client Minecraft incorrect': 'Invalid Minecraft client',
    'Minecraft incomplet': 'Incomplete Minecraft installation',
    'Liste des packs invalide': 'Invalid pack list',
    'Pack de textures incorrect': 'Invalid texture pack',
    'Redirection non sécurisée': 'Insecure redirect',
    'Source inattendue': 'Unexpected source',
    'Version Mojang absente': 'Mojang version missing',
    'Identité ou version du mod incorrecte': 'Mod ID or version mismatch',
    'Version non testée avec CouchcraftOmegaIris et Iris': 'Version not tested with CouchcraftOmegaIris and Iris',
    'Extension multijoueur Lab non détectée': 'Lab multiplayer extension not detected',
    'Compatibilité du shader à tester en jeu': 'Shader compatibility needs testing in game',
    'Fichier non géré': 'Unmanaged file',
    'Sauvegarde inconnue': 'Unknown backup',
    'Sauvegarde endommagée': 'Damaged backup',
    'Installez Default HD depuis Mises à jour.': 'Install Default HD from Updates.',
    'Installez Complementary Unbound.': 'Install Complementary Unbound.',
    'Restauration nécessaire': 'Recovery required',
    'Échec de vérification': 'Verification failed',
    'Version installée incohérente': 'Installed version mismatch',
    'Source Default HD inattendue': 'Unexpected Default HD source',
    'Empreinte Default HD invalide': 'Default HD checksum mismatch',
    'Dépôt inattendu': 'Unexpected repository',
    'Empreinte GitHub absente': 'Missing GitHub checksum',
    'Téléchargement corrompu': 'Corrupted download',
    'Version Minecraft invalide': 'Invalid Minecraft version',
    'Chargeur inattendu': 'Unexpected loader',
    'Bibliothèques Fabric absentes': 'Missing Fabric libraries',
    'Pack de shaders incorrect': 'Invalid shader pack',
    'Hôte Minecraft inattendu': 'Unexpected Minecraft host',
    'Fichier Minecraft incorrect': 'Invalid Minecraft file',
    'Hôte inattendu': 'Unexpected host',
    'Ressource Minecraft incorrecte': 'Invalid Minecraft asset',
    'Manifeste différent de Mojang': 'Mojang manifest mismatch',
    'Version déjà installée différente': 'Different version already installed',
    'Index local différent': 'Local index mismatch',
    'Ressource invalide': 'Invalid asset',
    'Chargeur déjà installé différent': 'Different loader already installed',
    'Archive trop grande': 'Archive too large',
    'Confirmation explicite requise': 'Explicit confirmation required',
    'Mondes indisponibles': 'Worlds unavailable',
    'Dossier mondes inattendu': 'Unexpected worlds folder',
    'Mondes non partagés': 'Worlds are not shared',
}

# Dynamic diagnostics are also used by the installer and the dependency checker.
FRAGMENTS = {
    'Lancer Minecraft  ': 'Play Minecraft  ', 'Installer Minecraft Java ': 'Install Minecraft Java ',
    'Réparer Minecraft Java ': 'Repair Minecraft Java ',
    'Les fichiers vérifiés seront réutilisés.': 'Verified files will be reused.',
    'Mise à jour de Bato Minecraft': 'Updating Bato Minecraft',
    ' mise à jour compatible': ' compatible update', ' mises à jour compatibles': ' compatible updates',
    ' conflit': ' conflict',
    'Installé   ': 'Installed   ',
    'Fichier existant différent : ': 'Existing file differs — ', 'Mod incorrect : ': 'Wrong mod — ',
    'Absent : ': 'Missing — ', 'Mod en double : ': 'Duplicate mod — ',
    'Règle inconnue : ': 'Unknown rule — ', ' requiert ': ' requires ', ' exclut ': ' excludes ',
    ' validé sur Minecraft 26.3 uniquement': ' tested only on Minecraft 26.3',
    'Profil Fabric prévu pour Minecraft ': 'Fabric profile for Minecraft ', ' requis': ' required',
    'ressources et bibliothèques': 'assets and libraries', 'Ressources Mojang': 'Mojang assets',
    'Bibliothèques Mojang': 'Mojang libraries', 'Client Minecraft ': 'Minecraft client ',
}


def translate(text, language):
    if language == 'fr':
        return text
    if text.strip() in EN:
        return text.replace(text.strip(), EN[text.strip()])
    if ' · ' in text:
        return ' · '.join(translate(part, language) for part in text.split(' · '))
    for source, target in FRAGMENTS.items():
        text = text.replace(source, target)
    return text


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

    def txt(x, y, s, n, color='#f5f6f7', bold=False):
        if (n, bold) not in fonts:
            f = str(fontdir / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'))
            fonts[n, bold] = p.font.Font(f if Path(f).exists() else None, n)
        canvas.blit(fonts[n, bold].render(tr(s), True, color), (x, y))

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
        glyph = keyfont.render(label, True, "#102036")
        cap = p.Surface((max(24, glyph.get_width()+12), 23), p.SRCALPHA)
        p.draw.rect(cap, "#8298ad", cap.get_rect(), border_radius=5)
        p.draw.rect(cap, "#eff6fc", (0, 0, cap.get_width(), 20), border_radius=5)
        cap.blit(glyph, glyph.get_rect(center=(cap.get_width()//2, 10)))
        return cap

    keypath = fontdir / 'DejaVuSans-Bold.ttf'
    keyfont = p.font.Font(str(keypath) if keypath.exists() else None, 14)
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
                txt(x, y-11, part, 18, color)
                x += fonts[18, False].size(tr(part))[0] + 8

    def panel(x, y, w, h):
        shade = p.Surface(canvas.get_size(), p.SRCALPHA)
        shade.fill((4, 9, 24, 202))
        canvas.blit(shade, (0, 0))
        p.draw.rect(canvas, '#20324b', (x, y, w, h), border_radius=14)

    def present():
        screen.blit(p.transform.scale(canvas, screen.get_size()), (0, 0))
        p.display.flip()

    launcher = (root / 'VERSION').read_text().strip()
    if restart:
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

    def language_row():
        name = LANGUAGE_NAMES[choice]
        if choice == 'auto':
            name += '  ·  ' + LANGUAGE_NAMES[detected]
        return ('Langue', name)

    def rows():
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
            return [('Lancer Minecraft  ' + current['minecraft'], 'Solo et multijoueur local  ·  1 à 4 joueurs'),
                    ('Profils graphiques', 'Comparer cinq rendus et choisir la qualité'),
                    ('Mises à jour', notice or 'Versions, compatibilité et restauration'),
                    language_row(),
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
                y = 151 + 86 * i
                sel = row == i
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1a293f', (78, y, 678, 78), border_radius=9)
                txt(102, y + 7, label, 26, '#0e2931' if sel else '#ffffff', True)
                txt(103, y + 44, tr(msg if current and i == 2 and msg else note)[:60], 17, '#21404a' if sel else '#b5c5d6')
            canvas.blit(badge, badge.get_rect(bottomright=(1248, 690)))
            if current is None:
                txt(80, 450, 'Téléchargement depuis Mojang et les dépôts des composants.', 18)
                txt(80, 482, 'Utilisez votre licence Minecraft Java · minecraft.net/eula', 18)
                detail = tr(notice or 'Le menu installe aussi Java, Fabric, les mods et le shader.')
                txt(80, 530, detail[:62], 18, '#ffd7a3')
                if len(detail) > 62: txt(80, 557, detail[62:124], 17, '#ffd7a3')
            else:
                legend(80, 608, "button_hotkey", "+", "select", "/", "key_f3", "FPS", color="#9de6cb")
                legend(324, 608, "button_hotkey", "+", "start", "Quitter", color="#9de6cb")
        elif page == 'language':
            p.draw.rect(canvas, '#102036', (64, 54, 750, 548), border_radius=18)
            txt(100, 86, 'Langue du menu', 35, bold=True)
            txt(100, 145, 'Suivre la langue d’EmulationStation', 18, '#9de6cb')
            for i, (label, _) in enumerate(data):
                y = 201 + i * 83
                sel = row == i
                color = '#102036' if sel else '#ffffff'
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1c3049', (100, y, 675, 70), border_radius=9)
                txt(124, y + 18, label, 24, color, True)
                if i == 0:
                    txt(324, y + 22, 'EmulationStation  ·  ' + LANGUAGE_NAMES[detected], 18, color)
                if i == LANGUAGES.index(choice):
                    p.draw.circle(canvas, '#165845' if sel else '#a5f2d4', (739, y+35), 8)
            txt(100, 548, feedback, 18, '#ffd7a3')
        elif page == 'graphics':
            p.draw.rect(canvas, '#102036', (34, 36, 1212, 585), border_radius=18)
            txt(68, 61, 'Profils graphiques', 35, bold=True)
            txt(543, 79, 'APERÇU EN JEU     /     SOLO', 15, '#9de6cb', True)
            for i, (label, _) in enumerate(data):
                y = 128 + i * 75
                sel = row == i
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1c3049', (66, y, 440, 63), border_radius=9)
                txt(88, y + 15, label, 23, '#102036' if sel else '#ffffff', True)
                if i < len(up.PRESETS):
                    txt(358, y + 20, str(up.PRESETS[i][1]) + ' chunks', 16, '#204438' if sel else '#adbed4')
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
                txt(543, 520, desc, 20, bold=True)
                style = 'Default HD 512×' if hd else 'Textures d’origine'
                light_label = 'Shaders activés' if light else 'Sans shaders'
                txt(543, 558, f'{style}   ·   {light_label}   ·   Simulation {sim} chunks', 18, '#9de6cb')
                txt(68, 583, feedback or 'Valider pour appliquer au prochain lancement.', 16, '#ffd7a3')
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
                txt(102, y, tr(label)[:37], 19, color, sel)
                if page == 'updates' and 2 <= i < len(keys) + 2: txt(499, y, display_version(current[keys[i - 2]]), 18, color)
                txt(795 if page == 'updates' else 539, y, tr(note)[:33 if page == 'updates' else 54], 18,
                    color if sel else '#ffd7a3' if ' · conflit' in note or ' · à vérifier' in note else '#a5f2d4')
            txt(
                100, 567, msg[:100] or ('Choisir un composant pour voir ses versions.' if page == 'updates' else
                                        'Choisir une version pour vérifier sa compatibilité.'), 17, '#ffd7a3')
        if not prepared and not offers:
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
                txt(195, 348, f'{issue+1}/{len(issues)}   ' + tr(issues[issue])[:74], 17)
            txt(
                195, 394, 'Copie des mondes avant le changement. Un retour de version ne convertit pas les mondes.'
                if selected == 'minecraft' else 'Sauvegarde locale de la version actuelle avant remplacement.', 17,
                '#c4d6e8')
            for n, label in enumerate(
                ('ANNULER', 'FORCER' if issues else 'RESTAURER' if 'local' in item else 'INSTALLER')):
                x = 195 + n * 448
                p.draw.rect(canvas, '#a5f2d4' if n == button else '#354e68', (x, 458, 419, 58), border_radius=6)
                txt(x + 139, 474, label, 18, '#0e2931' if n == button else '#ffffff', True)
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
                txt(x + 115, y + 14, label, 18, '#0e2931' if n == button else '#ffffff', True)
        present()

    if current and not auto_file.exists(): start('check')
    draw()
    ready()
    p.time.wait(250)
    p.event.clear([p.KEYDOWN, p.JOYBUTTONDOWN, p.JOYHATMOTION, p.JOYAXISMOTION])
    while True:
        clock.tick(35)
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
                if back or row == 4: return False
                if row == 0: return True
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
