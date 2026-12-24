"""Prism manages Microsoft accounts. Never read or copy its account database."""
import hashlib
import json
import os
from pathlib import Path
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


def run(manage, language):
    import hotkey
    args = command(manage, language)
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
    pointer('show')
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
            if hotkey.wait_chord(proc, marker.exists, navigate) and not marker.exists():
                stop()
            return proc.wait()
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
