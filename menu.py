from pathlib import Path
import os, sys, fcntl, traceback
from launch import root, run

os.chdir(root)

import updates as up
from threading import Thread
from queue import Queue


def show():
    os.environ.update(SDL_VIDEODRIVER='x11', SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS='0', PYGAME_HIDE_SUPPORT_PROMPT='1')
    os.environ.pop('SDL_JOYSTICK_DEVICE', None)
    import pygame as p
    p.display.init()
    p.font.init()
    p.joystick.init()
    p.display.set_caption('Bato Minecraft')
    screen = p.display.set_mode((0, 0), p.FULLSCREEN)
    p.mouse.set_visible(False)
    canvas = p.Surface((1280, 720))
    image = p.image.load(str(root / 'background.png')).convert()
    bg = p.transform.smoothscale(image, canvas.get_size())
    dim = p.Surface((1280, 720), p.SRCALPHA)
    for x in range(940):
        p.draw.line(dim, (8, 15, 32, max(0, min(225, 390 - int(.42 * x)))), (x, 0), (x, 720))
    bg.blit(dim, (0, 0))
    fonts = {}

    def txt(x, y, s, n, color='#f5f6f7', bold=False):
        if (n, bold) not in fonts:
            f = '/usr/share/fonts/dejavu/DejaVuSans' + ('-Bold' if bold else '') + '.ttf'
            fonts[n, bold] = p.font.Font(f if Path(f).exists() else None, n)
        canvas.blit(fonts[n, bold].render(s, True, color), (x, y))

    current = up.installed()
    auto_file = root / 'updates-disabled'
    results = Queue()
    clock = p.time.Clock()
    axes = {}
    pads = {}
    for j in range(p.joystick.get_count()):
        pad = p.joystick.Joystick(j)
        pads[pad.get_instance_id()] = pad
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
                if task == 'check': result = up.check()
                elif task == 'inspect': result = up.prepare(arg)
                else: result = up.apply(arg, force=bool(arg[2]))
                results.put((result, None))
            except Exception as e:
                up.log(traceback.format_exc())
                results.put((None, str(e) or type(e).__name__))

        Thread(target=worker, daemon=(task == 'check')).start()

    def latest(k):
        return next((x for x in catalog[k] if not x['preview'] and up.newer(x['version'], current[k])), None)

    def status(k):
        if k in failed: return 'GitHub inaccessible'
        if not checked: return 'Non vérifié'
        new = latest(k)
        if new: return '→  ' + new['version']
        if not catalog[k]: return 'Aucune publication'
        return 'Versions disponibles'

    def finish():
        nonlocal busy, notice, catalog, failed, checked, page, row, current, prepared, button, issue
        data, error = results.get()
        task, busy = busy, ''
        if error:
            notice = 'Erreur · ' + error
        elif task == 'check':
            catalog, failed = data
            checked = True
            count = sum(bool(latest(k)) for k in keys)
            notice = (f'{count} mise(s) à jour disponible(s)'
                      if count else 'Aucune nouvelle version publiée' if not failed else 'Vérification incomplète')
            if failed and count: notice += ' · vérification partielle'
        elif task == 'inspect':
            prepared = data
            button = issue = 0
        else:
            current = data
            page, row = 'updates', previous_row
            notice = 'Installation terminée · ' + up.COMP[selected][0] + ' ' + current[selected]

    def rows():
        if page == 'main':
            return [('Lancer Minecraft  ' + current['minecraft'], 'Solo et multijoueur local  ·  1 à 4 joueurs'),
                    ('Mises à jour', notice or 'Versions, compatibilité et restauration'),
                    ('Quitter', 'Retour à EmulationStation')]
        if page == 'updates':
            return [('Vérifier maintenant', 'GitHub  /  Darknior'),
                    ('Vérification au démarrage', 'Non' if auto_file.exists() else 'Oui')
                    ] + [(up.COMP[k][0], status(k)) for k in keys] + [('Retour', '')]
        return [(x['version'], ('Copie locale' if 'local' in x else 'GitHub · ' +
                                ('Préversion' if x['preview'] else 'Release')) + '   ' + x['tag'])
                for x in options] + [('Retour', '')]

    def draw():
        canvas.blit(bg, (0, 0))
        data = rows()
        msg = {
            'check': 'Vérification GitHub…',
            'inspect': 'Analyse du fichier et des dépendances…',
            'apply': 'Sauvegarde et installation en cours…'
        }.get(busy, notice)
        if page == 'main':
            txt(80, 82, 'JAVA EDITION    /    BATOCERA', 19, '#9de6cb', True)
            txt(75, 109, 'Bato Minecraft', 61, bold=True)
            for i, (label, note) in enumerate(data):
                y = 223 + 108 * i
                sel = row == i
                p.draw.rect(canvas, '#a5f2d4' if sel else '#1a293f', (78, y, 678, 91), border_radius=9)
                txt(102, y + 13, label, 27, '#0e2931' if sel else '#ffffff', True)
                txt(103, y + 53, (msg if i == 1 and msg else note)[:60], 17, '#21404a' if sel else '#b5c5d6')
            txt(80, 601, 'HOTKEY + SELECT    FPS / F3             HOTKEY + START    Quitter', 17, '#9de6cb')
        else:
            p.draw.rect(canvas, '#152539', (64, 38, 1152, 582), border_radius=12)
            title = 'Mises à jour' if page == 'updates' else up.COMP[selected][0]
            txt(99, 60, title, 31, bold=True)
            txt(752, 75, 'Java  ' + current['java'] if page == 'updates' else 'Installé   ' + current[selected],
                17, '#9de6cb')
            first = max(0, min(row - 7, len(data) - 10))
            for i, (label, note) in enumerate(data[first:first + 10], first):
                y = 127 + (i - first) * 43
                sel = row == i
                if sel: p.draw.rect(canvas, '#a5f2d4', (87, y - 5, 1106, 39), border_radius=5)
                color = '#0e2931' if sel else '#ffffff'
                txt(102, y, label[:37], 19, color, sel)
                if page == 'updates' and 2 <= i < len(keys) + 2: txt(499, y, current[keys[i - 2]][:24], 18, color)
                txt(795 if page == 'updates' else 539, y, note[:33 if page == 'updates' else 54], 18,
                    color if sel else '#a5f2d4')
            txt(
                100, 567, msg[:100] or ('Choisir un composant pour voir ses versions.' if page == 'updates' else
                                        'Choisir une version pour vérifier sa compatibilité.'), 17, '#ffd7a3')
        txt(80, 646, '↑ ↓   Choisir             A  /  Entrée   Valider             B  /  Échap   Retour', 19,
            '#e1e9ee')
        if prepared:
            item, _, issues = prepared
            shade = p.Surface(canvas.get_size(), p.SRCALPHA)
            shade.fill((4, 9, 24, 202))
            canvas.blit(shade, (0, 0))
            p.draw.rect(canvas, '#20324b', (150, 157, 980, 405), border_radius=14)
            txt(195, 191, up.COMP[selected][0], 28, bold=True)
            txt(195, 249, current[selected] + '    →    ' + item['version'], 22, '#a5f2d4')
            txt(195, 302, 'Compatibilité non garantie' if issues else 'Compatible selon les dépendances déclarées',
                22, '#ffd7a3' if issues else '#a5f2d4', True)
            if issues:
                txt(195, 348, f'↑ ↓  {issue+1}/{len(issues)}   ' + issues[issue][:74], 17)
            txt(
                195, 394, 'Copie des mondes avant le changement. Un retour de version ne convertit pas les mondes.'
                if selected == 'minecraft' else 'Sauvegarde locale de la version actuelle avant remplacement.', 17,
                '#c4d6e8')
            txt(195, 425, "← →   Choisir     ·     A   Confirmer     ·     B   Annuler", 16, "#9de6cb")
            for n, label in enumerate(
                ('ANNULER', 'FORCER' if issues else 'RESTAURER' if 'local' in item else 'INSTALLER')):
                x = 195 + n * 448
                p.draw.rect(canvas, '#a5f2d4' if n == button else '#354e68', (x, 458, 419, 58), border_radius=6)
                txt(x + 139, 474, label, 18, '#0e2931' if n == button else '#ffffff', True)
        screen.blit(p.transform.scale(canvas, screen.get_size()), (0, 0))
        p.display.flip()

    if not auto_file.exists(): start('check')
    draw()
    p.time.wait(250)
    p.event.clear([p.KEYDOWN, p.JOYBUTTONDOWN, p.JOYHATMOTION, p.JOYAXISMOTION])
    while True:
        clock.tick(35)
        if not results.empty():
            finish()
            draw()
        for e in p.event.get():
            move = 0
            ok = back = False
            if busy == 'apply': continue
            if e.type == p.QUIT: return False
            if prepared:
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
            if not (move or ok or back): continue
            if busy == 'inspect': continue
            if prepared:
                if move and prepared[2]: issue = (issue + move) % len(prepared[2])
                if back or ok:
                    if ok and button == 1: start('apply', prepared)
                    prepared = None
            elif move:
                row = (row + move) % len(rows())
            elif page == 'main':
                if back or row == 2: return False
                if row == 0: return True
                page, row = 'updates', 0
            elif back or row == len(rows()) - 1:
                if page == 'updates': page, row = 'main', 1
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


def main():
    lock = open('logs/session.lock', 'a')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    os.set_inheritable(lock.fileno(), True)
    up.recover()
    environment = os.environ.copy()
    try:
        mode = show()
    finally:
        if 'pygame' in sys.modules: sys.modules['pygame'].quit()
        os.environ.clear()
        os.environ.update(environment)
    if mode: run()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        with open('logs/menu.log', 'a') as f:
            traceback.print_exc(file=f)
        raise
