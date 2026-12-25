"""Prism manages Microsoft accounts. Never read or copy its account database."""
from contextlib import contextmanager
import hashlib
import prism_display
import json
import os
from pathlib import Path
import re
import time
import shlex
import signal
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
HOME = Path('/userdata/system/configs/bato-minecraft-test/prism')
INSTANCE = 'Bato-TEST'
APP_HASH = '272c0a3278a8035dd3fcee9dc124783cc27d4c8b9f820684704034b0786b6863'


def atomic(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as f:
        f.write(content)
    os.replace(f.name, path)


def verify(home):
    if home.resolve() != home or home.stat().st_uid != os.getuid() or home.stat().st_mode & 0o077:
        raise ValueError('Unsafe Prism directory')
    app = home/'Prism.AppImage'
    if app.is_symlink() or not os.access(app, os.X_OK):
        raise ValueError('Prism unavailable')
    with app.open('rb') as f:
        if hashlib.file_digest(f, 'sha256').hexdigest() != APP_HASH:
            raise ValueError('Prism checksum')
    return app


def online():
    return (HOME/'use-prism').is_file()


def select(enabled):
    path = HOME/'use-prism'
    if enabled:
        verify(HOME)
        atomic(path, '1\n')
    else:
        path.unlink(missing_ok=True)


def prepare(root, home, language):
    import launch
    launch.check_worlds(root)
    game = root/'game'
    java = root/'runtime/java/current/bin/java'
    if not os.access(java, os.X_OK) or not (game/'mods').is_dir():
        raise ValueError('Incomplete installation')
    base = json.loads((root/'base.json').read_text())
    instance = home/'instances'/INSTANCE
    instance.mkdir(parents=True, exist_ok=True, mode=0o700)
    for link, target in [(instance/'minecraft', game), (home/'bridge.py', root/'accounts.py')]:
        if not link.is_symlink() and not link.exists():
            link.symlink_to(target)
        if not link.is_symlink() or link.readlink() != target:
            raise ValueError('Unexpected instance path')
    cfg = home/'prismlauncher.cfg'
    if not cfg.exists():
        lang = language.split('_')[0]
        locale = {'en':'en_US', 'pt':'pt_PT'}.get(lang,lang)
        atomic(cfg, f"""[General]
Language={locale}
LastHostname={socket.gethostname()}
ApplicationTheme=system
IconTheme=flat
JavaPath={java}
AutomaticJavaDownload=false
AutomaticJavaSwitch=false
UserAskedAboutAutomaticJavaDownload=true
IgnoreJavaWizard=true
CloseAfterLaunch=false
QuitAfterGameStop=true
ShowConsole=false
""")
    components = [{'uid':uid, 'version':base[key], 'important':True}
                  for uid,key in [('net.minecraft','minecraft'),('net.fabricmc.fabric-loader','fabricloader')]]
    atomic(instance/'mmc-pack.json', json.dumps({'formatVersion':1, 'components':components}, indent=2))
    args = shlex.split((root/'java.template').read_text())
    flags = ' '.join(x for x in args if not x.startswith(('-Xmx','-Xms','-Dminecraft.launcher.')))
    def memory(prefix, default):
        for arg in args:
            if arg.startswith(prefix):
                size = arg[len(prefix):].lower()
                return int(size[:-1]) * {'g':1024, 'm':1}[size[-1]]
        return default
    atomic(instance/'instance.cfg', f"""[General]
InstanceType=OneSix
name=Bato Minecraft TEST
OverrideJavaLocation=true
JavaPath={java}
OverrideJavaArgs=true
JvmArgs={flags}
OverrideMemory=true
MinMemAlloc={memory('-Xms',512)}
MaxMemAlloc={memory('-Xmx',4096)}
OverrideCommands=true
WrapperCommand=/usr/bin/env -u LD_LIBRARY_PATH -u LD_PRELOAD /usr/bin/python3 -B -E -s {home}/bridge.py
OverrideMiscellaneous=true
CloseAfterLaunch=false
QuitAfterGameStop=true
""")
    return instance


def command(manage, language):
    app = verify(HOME)
    prepare(ROOT, HOME, language)
    return [str(app), '--dir', str(HOME)] + ([] if manage else ['--launch', INSTANCE])


def pointer(action):
    subprocess.run(['/usr/bin/batocera-mouse', action], check=False, timeout=4)


def navigate(proc, event):
    from evdev import ecodes as e
    key = None
    if event.type == e.EV_KEY and event.value == 1:
        key = {e.BTN_SOUTH:'Return', e.BTN_EAST:'Escape', e.BTN_TL:'shift+Tab', e.BTN_TR:'Tab',
               e.BTN_DPAD_UP:'Up', e.BTN_DPAD_DOWN:'Down', e.BTN_DPAD_LEFT:'Left',
               e.BTN_DPAD_RIGHT:'Right'}.get(event.code)
    elif event.type == e.EV_ABS and event.value:
        if event.code == e.ABS_HAT0Y:
            key = 'Down' if event.value > 0 else 'Up'
        if event.code == e.ABS_HAT0X:
            key = 'Right' if event.value > 0 else 'Left'
    if not key:
        return
    try:
        # Never forward a confirmation to another application.
        focus = subprocess.check_output(['xdotool','getwindowfocus'], timeout=1).strip().decode()
        pid = subprocess.check_output(['xdotool','getwindowpid',focus], timeout=1)
        if int(pid) == proc.pid:
            subprocess.run(['xdotool','key','--window',focus,key], timeout=1)
    except (OSError,ValueError,subprocess.SubprocessError):
        pass


def log_stamp():
    try:
        info = (HOME/'logs/PrismLauncher-0.log').stat()
        return info.st_ino, info.st_size, info.st_mtime_ns
    except OSError:
        return None


def profile_status():
    # Prism 12 reports account changes and refresh results in its current log.
    added = saved = default = failed = False
    candidate = name = ''
    try:
        with (HOME/'logs/PrismLauncher-0.log').open(errors='replace') as stream:
            for line in stream:
                if 'Inserting account at index ' in line or 'Replacing old account with a new one' in line:
                    added, saved, failed, name = True, False, False, ''
                elif 'Saved account list to' in line and added:
                    saved = True
                elif 'Queued default account' in line:
                    default = True
                elif 'Processing account' in line:
                    match = re.search(r'Processing account "([A-Za-z0-9_]{1,16})" with internal ID', line)
                    candidate = match[1] if match else ''
                elif 'Background account refresh succeeded' in line:
                    name = candidate if name == '' or name == candidate else None
                    failed = False
                elif 'Background account refresh failed' in line:
                    failed = True
    except OSError:
        pass
    if failed:
        return 'Connexion à vérifier', False
    if name:
        return 'Profil vérifié · ' + name, saved
    return ('Profil enregistré' if default or saved else 'Connexion requise'), saved


def close_main(pid):
    def query(*args):
        return subprocess.check_output(['xdotool', *args], timeout=1, stderr=subprocess.DEVNULL).strip().decode()
    try:
        window = query('getwindowfocus')
        if int(query('getwindowpid', window)) != pid:
            return False
        title = query('getwindowname', window)
        if title.startswith(('Configuration Rapide de Prism Launcher', 'Prism Launcher Quick Setup')):
            query('key', '--window', window, 'Return')
            return False
        if not re.fullmatch(r'Prism Launcher 12\.0\.0.*', title):
            return False
        query('key', '--window', window, 'ctrl+q')
        return True
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


@contextmanager
def shared_objects(home, source):
    """Expose the installed content-addressed assets as a read-only lower layer."""
    base = home / 'assets'
    target = base / 'objects'
    cache = home / 'asset-cache'
    upper = cache / 'extra'
    work = cache / 'work'
    if os.geteuid() or not source.is_dir() or any(c in str(source) for c in ',:\\'):
        yield
        return
    if target.is_symlink() or base.is_symlink() or cache.is_symlink() or os.path.ismount(target):
        raise OSError('Unsafe or busy asset directory')
    base.mkdir(exist_ok=True)
    cache.mkdir(exist_ok=True, mode=0o700)
    work.mkdir(exist_ok=True)
    if not upper.exists() and target.exists():
        target.rename(upper)
    upper.mkdir(exist_ok=True)
    target.mkdir(exist_ok=True)
    if upper.is_symlink() or work.is_symlink() or any(target.iterdir()):
        raise OSError('Unexpected Prism cache layout')
    options = f'lowerdir={source},upperdir={upper},workdir={work},nodev,nosuid,noexec'
    try:
        subprocess.run(['mount', '-t', 'overlay', 'overlay', '-o', options, target], check=True)
    except (OSError, subprocess.SubprocessError):
        target.rmdir()
        upper.rename(target)
        yield
        return
    try:
        yield
    finally:
        subprocess.run(['umount', target], check=True)


def run(manage, language):
    args = command(manage, language)
    try:
        quiet = not manage
        with shared_objects(HOME, ROOT/'shared/assets/objects'), prism_display.session(HOME, language if quiet else '') as viewer:
            return run_prism(args, manage, viewer)
    except subprocess.SubprocessError as error:
        raise OSError("Prism display failed") from error


def run_prism(args, manage, viewer):
    import hotkey
    env = os.environ.copy()
    env.update(HOME=str(HOME), XDG_CONFIG_HOME=str(HOME/'config'), XDG_CACHE_HOME=str(HOME/'cache'),
               XDG_DATA_HOME=str(HOME/'data'), QT_QPA_PLATFORM='xcb', LANG='en_US.UTF-8')
    for key in ('LD_PRELOAD','QT_PLUGIN_PATH','QML2_IMPORT_PATH','PYTHONPATH','SDL_JOYSTICK_DEVICE',
                'JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS'):
        env.pop(key, None)
    marker = HOME/'bridge.pid'
    if (ROOT/'runtime/java/current/bin/java-vm-original').exists():
        env.update(QT_XCB_GL_INTEGRATION='none', QT_QUICK_BACKEND='software', LIBGL_ALWAYS_SOFTWARE='1')
    marker.unlink(missing_ok=True)
    previous = log_stamp()
    hidden = getattr(viewer, 'hidden', None)
    pointer('hide' if hidden else 'show')
    with (HOME/'session.log').open('w') as log:
        proc = subprocess.Popen(args, cwd=HOME, env=env, stdout=log, stderr=log)
        def stop(*_):
            try:
                pid = int(marker.read_text())
                if pid > 1 and Path(f'/proc/{pid}/cwd').resolve() == (ROOT/'game').resolve():
                    os.kill(pid, signal.SIGTERM)
                    return
            except (OSError,ValueError):
                pass
            if proc.poll() is None:
                proc.terminate()
        old = signal.signal(signal.SIGTERM, stop)
        try:
            # Hand controller monitoring to the wrapper once Java starts.
            next_check = 0
            closed = False
            def check():
                nonlocal previous, next_check, closed
                if marker.exists():
                    if viewer is not None:
                        viewer.terminate()
                    return True
                if viewer is not None and viewer.poll() is not None:
                    return True
                now = time.monotonic()
                if not closed and now >= next_check:
                    next_check = now + 0.6
                    current = log_stamp()
                    if current and current != previous:
                        if profile_status()[1]:
                            if not marker.exists():
                                closed = close_main(proc.pid)
                        else:
                            previous = current
                return False

            def forward(process, event):
                if not hidden or not hidden.exists():
                    navigate(process, event)

            if hotkey.wait_chord(proc, check, forward) and not marker.exists():
                stop()
            result = proc.wait()
            return 1 if closed and not manage else result
        finally:
            signal.signal(signal.SIGTERM, old)
            pointer('show')


def bridge(java, *args):
    import hotkey
    import launch
    expected = ROOT/'runtime/java/current/bin/java'
    if not expected.samefile(java) or not Path.cwd().samefile(ROOT/'game'):
        raise ValueError('Unexpected Prism game or Java path')
    env = os.environ.copy()
    prism_display.restore_display(os.environ)
    prism_display.restore_display(env)
    env.update(SDL_VIDEO_DRIVER=launch.video_driver(ROOT/'game',env),
               HOME=str(ROOT/'home'), XDG_CONFIG_HOME=str(ROOT/'home/.config'),
               XDG_CACHE_HOME=str(ROOT/'home/.cache'), XDG_DATA_HOME=str(ROOT/'home/.local/share'))
    env.pop('SDL_JOYSTICK_DEVICE',None)
    env.pop('SDL_VIDEODRIVER',None)
    env.pop('QT_QPA_PLATFORM',None)
    args = list(args)
    launch.select_gpu(args)
    marker = HOME/'bridge.pid'
    pointer('hide' if any(Path('/dev/input').glob('js*')) else 'show')
    atomic(marker,str(os.getpid()))
    try:
        # Preserve the Prism-to-Java stdin pipe, including its private launch protocol.
        hotkey.launch(java, args, env)
    finally:
        marker.unlink(missing_ok=True)


if __name__ == '__main__':
    bridge(*sys.argv[1:])
