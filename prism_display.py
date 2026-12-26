"""Display Prism in a single fullscreen window, keeping Qt off the host compositor."""
import ctypes as c
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import subprocess as sp
import sys
import tempfile
import time

SIZE = (1280, 720)


def viewport(w, h):
    scale = min(w / SIZE[0], h / SIZE[1])
    width, height = (round(n * scale) for n in SIZE)
    return (w - width) // 2, (h - height) // 2, width, height


def restore_display(env):
    for key in ('DISPLAY', 'XAUTHORITY'):
        saved = env.pop('BATO_REAL_' + key, None)
        if saved is not None:
            if saved:
                env[key] = saved
            else:
                env.pop(key, None)


@contextmanager
def session(home, language='', *, private=False):
    runtime = home / 'prism-runtime'
    if not runtime.is_dir():
        if private: raise OSError("Private display required")
        yield None
        return
    original = dict(os.environ)
    children = []
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        try:
            auth = Path(tmp) / 'Xauthority'
            auth.touch(mode=0o600)
            number = next((i for i in range(86, 126) if not Path(f'/tmp/.X{i}-lock').exists()
                           and not Path(f'/tmp/.X11-unix/X{i}').exists()), None)
            if number is None:
                raise OSError('No free Prism display')
            display = f':{number}'
            nested = dict(original, DISPLAY=display, XAUTHORITY=str(auth), HOME=tmp,
                          XDG_DATA_DIRS=f'{runtime}/share:/usr/share',
                          LD_LIBRARY_PATH=f'{runtime}:{runtime}/lib')
            sp.run([runtime/'bin/xauth', '-f', auth], input=f'add {display} . {secrets.token_hex(16)}\n',
                   env=nested, text=True, check=True, timeout=4)
            x = sp.Popen([runtime/'Xvfb', display, '-auth', auth, '-screen', '0', '1280x720x24',
                          '-nolisten', 'tcp', '-noreset', '-br', '-extension', 'GLX'], env=nested)
            children.append(x)
            for _ in range(60):
                if x.poll() is not None:
                    raise OSError('Private X server exited')
                if sp.run(['xdotool', 'getdisplaygeometry'], env=nested, stdout=sp.DEVNULL,
                          stderr=sp.DEVNULL, timeout=2).returncode == 0:
                    break
                time.sleep(.1)
            else:
                raise OSError('Private display unavailable')
            wm = sp.Popen([runtime/'bin/openbox', '--sm-disable', '--config-file',
                            runtime/'etc/xdg/openbox/rc.xml'], env=nested)
            children.append(wm)
            if private:
                yield dict(original, DISPLAY=display, XAUTHORITY=str(auth))
                return
            hidden = Path(tmp) / 'loading'
            if language:
                hidden.touch()
            view = sp.Popen([sys.executable, '-B', '-E', '-s', __file__, display, auth, language], env=original)
            view.hidden = hidden if language else None
            children.append(view)
            time.sleep(.6)
            if view.poll() is not None or wm.poll() is not None:
                raise OSError('Prism viewer unavailable')
            os.environ.update(DISPLAY=display, XAUTHORITY=str(auth),
                              BATO_REAL_DISPLAY=original.get('DISPLAY', ''),
                              BATO_REAL_XAUTHORITY=original.get('XAUTHORITY', ''))
            yield view
        finally:
            if not private:
                os.environ.clear()
                os.environ.update(original)
            for child in reversed(children):
                if child.poll() is None:
                    child.terminate()
                try:
                    child.wait(2)
                except sp.TimeoutExpired:
                    child.kill()
                    child.wait()


class Image(c.Structure):
    _fields_ = [('size', c.c_int * 4), ('data', c.c_void_p)]


def loading_frame(pg, screen, language, scene):
    from ui import scenery
    from menu import translate, visual, asian_font
    pg.font.init()
    path = asian_font('JP' if language == 'ja' else 'SC') if language in ('ja','zh') else None
    path = path or pg.font.match_font('dejavusans')
    canvas = pg.Surface((1280,720))
    scene.paint(canvas,True)
    scene.title(canvas)
    scenery.panel(pg,canvas,(148,275,984,245))
    for key,y,n,color in [('Chargement de Prism…',333,32,'white'),
                          ('Authentification Microsoft pour le jeu en ligne',395,22,'#ffffaa')]:
        msg = translate(key,language)
        label = scene.pixel(msg,n,color,930)
        if label is None:
            font = pg.font.Font(path,n)
            if language in ('ja','zh'):
                font.set_bold(True)
            label = font.render(visual(msg),True,color)
        canvas.blit(label,label.get_rect(center=(640,y)))
    scenery.meter(pg,canvas,451)
    screen.blit(pg.transform.scale(canvas,screen.get_size()),(0,0))
    pg.display.flip()


def wait_for_launch(pg, screen, display, auth, language):
    env = dict(os.environ, DISPLAY=display, XAUTHORITY=auth)
    pg.mouse.set_visible(False)
    from ui import scenery
    root = Path(__file__).resolve().parent
    scene = scenery.Scenery(pg,root,not (root/'static-menu').exists())
    while True:
        loading_frame(pg,screen,language,scene)
        for event in pg.event.get():
            if event.type == pg.QUIT:
                raise SystemExit()
            if event.type == pg.KEYDOWN and event.key == pg.K_F1:
                return
        try:
            title = sp.check_output(['xdotool','getactivewindow','getwindowname'], env=env,
                                    stderr=sp.DEVNULL, timeout=1).decode(errors='replace').strip()
        except (OSError, sp.SubprocessError):
            title = ''
        if any(word in title.casefold() for word in (
            'microsoft', 'quick setup', 'configuration rapide', 'select account', 'choisir un compte',
            'error', 'erreur', 'fehler', 'errore', 'erro ', 'エラー', '错误', 'خطأ',
            'failed', 'échec', 'offline', 'hors ligne', 'authentication', 'authentification'
        )):
            return
        time.sleep(.2)


def viewer(display, auth, language=''):
    import pygame as pg
    from menu import open_menu_display
    screen = open_menu_display(pg)
    pg.display.set_caption('Bato Minecraft · Prism')
    if language:
        wait_for_launch(pg, screen, display, auth, language)
        (Path(auth).parent/'loading').unlink(missing_ok=True)
        sp.run(['/usr/bin/batocera-mouse','show'], check=False, timeout=4)
    pg.mouse.set_visible(True)
    left, top, width, height = viewport(*screen.get_size())
    os.environ['XAUTHORITY'] = auth
    x = c.CDLL('libX11.so.6')
    xt = c.CDLL('libXtst.so.6')
    x.XOpenDisplay.restype = x.XGetImage.restype = c.c_void_p
    x.XDefaultRootWindow.restype = c.c_ulong
    d = c.c_void_p(x.XOpenDisplay(display.encode()))
    if not d.value:
        raise OSError('Cannot attach Prism viewer')
    root = c.c_ulong(x.XDefaultRootWindow(d))
    clock = pg.time.Clock()
    previous = None
    symbols = {'return':'Return', 'escape':'Escape', 'backspace':'BackSpace', 'tab':'Tab', 'space':'space',
               'left':'Left', 'right':'Right', 'up':'Up', 'down':'Down', 'left ctrl':'Control_L',
               'left shift':'Shift_L', 'right shift':'Shift_R', 'delete':'Delete', 'home':'Home', 'end':'End'}
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            if event.type == pg.WINDOWEXPOSED:
                previous = None
            if event.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP):
                px = (event.pos[0] - left) * SIZE[0] // width
                py = (event.pos[1] - top) * SIZE[1] // height
                if 0 <= px < SIZE[0] and 0 <= py < SIZE[1]:
                    xt.XTestFakeMotionEvent(d, -1, px, py, 0)
                elif event.type != pg.MOUSEBUTTONUP:
                    continue
                if event.type != pg.MOUSEMOTION and event.button <= 3:
                    xt.XTestFakeButtonEvent(d, event.button, int(event.type == pg.MOUSEBUTTONDOWN), 0)
            if event.type == pg.MOUSEWHEEL and event.y:
                for down in (1, 0):
                    xt.XTestFakeButtonEvent(d, 4 if event.y > 0 else 5, down, 0)
            if event.type in (pg.KEYDOWN, pg.KEYUP):
                name = pg.key.name(event.key)
                code = x.XKeysymToKeycode(d, x.XStringToKeysym(symbols.get(name, name).encode()))
                if code:
                    xt.XTestFakeKeyEvent(d, code, int(event.type == pg.KEYDOWN), 0)
        x.XFlush(d)
        img = c.c_void_p(x.XGetImage(d, root, 0, 0, *SIZE, c.c_ulong(-1), 2))
        if img.value:
            raw = c.string_at(Image.from_address(img.value).data, SIZE[0]*SIZE[1]*4)
            x.XDestroyImage(img)
            if raw != previous:
                frame = pg.image.frombuffer(raw, SIZE, 'BGRA')
                frame.set_alpha(None)
                if (width, height) != SIZE:
                    frame = pg.transform.smoothscale(frame, (width, height))
                screen.fill('black')
                screen.blit(frame, (left, top))
                pg.display.flip()
                previous = raw
        clock.tick(15)


if __name__ == '__main__':
    viewer(*sys.argv[1:])
