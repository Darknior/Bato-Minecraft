from pathlib import Path
import os, sys, json, hashlib
import shutil
import updates

root = Path(__file__).resolve().parent


def default_worlds(root):
    try:
        from batocera_common.paths import SAVES
    except ImportError:
        if not Path('/usr/bin/batocera-evmapy').exists():
            return root / 'worlds'
        SAVES = Path('/userdata/saves')
    return SAVES / 'ports' / 'bato-minecraft'


def setup_worlds(root):
    local = root / 'worlds'
    target = default_worlds(root)
    if not local.exists() and not local.is_symlink():
        target.mkdir(parents=True, exist_ok=True)
        if target != local:
            local.symlink_to(target, target_is_directory=True)
    saves = root / 'game/saves'
    if not saves.exists() and not saves.is_symlink():
        saves.symlink_to('../worlds', target_is_directory=True)
    check_worlds(root)


def check_worlds(root):
    worlds = root / 'worlds'
    target = worlds.resolve(strict=True)
    if worlds.is_symlink() and worlds.readlink() != default_worlds(root):
        # Keep existing Batocera save links usable without moving player data.
        if default_worlds(root) == worlds or not target.is_relative_to(default_worlds(root).parents[1].resolve()):
            raise RuntimeError('Dossier mondes inattendu')
    if not target.is_dir() or (root / 'game/saves').resolve(strict=True) != target:
        raise RuntimeError('Mondes non partagés')


def video_driver(game, env):
    # Derivative needs native Wayland on hosts where XWayland rejects OpenGL.
    options = game / 'options.txt'
    if not options.is_file():
        return 'x11'
    values = dict(line.split(':', 1) for line in options.read_text(errors='replace').splitlines()
                  if ':' in line)
    backend = values.get('preferredGraphicsBackend', '').strip().strip('"')
    iris = game / 'config/iris.properties'
    shader = set(iris.read_text().splitlines()) if iris.is_file() else set()
    derivative = (backend == 'opengl' and 'enableShaders=true' in shader
                  and shader.intersection({'shaderPack=Derivative.zip', 'shaderPack=Derivative-Pro.zip', 'shaderPack=Bato-Relief.zip'}))
    if (backend != 'vulkan' and not derivative) or env.get('BATO_MINECRAFT_X11') == '1':
        return 'x11'
    session = env.get('XDG_SESSION_TYPE', '').lower()
    if session == 'x11' or (session != 'wayland' and not env.get('WAYLAND_DISPLAY')):
        return 'x11'
    display = Path(env.get('WAYLAND_DISPLAY', 'wayland-0'))
    if not display.is_absolute() and not env.get('XDG_RUNTIME_DIR'):
        return 'x11'
    socket = Path(env.get('XDG_RUNTIME_DIR', '')) / display
    if socket.is_socket() and shutil.which('wlrctl') and shutil.which('wtype'):
        return 'wayland,x11'
    return 'x11'


def select_gpu(args):
    for card in Path('/sys/class/drm').glob('card[0-9]*'):
        try:
            if (card / 'device/device').read_text().strip() == '0x7550' and (
                    card / 'device/vendor').read_text().strip() == '0x1002' and '-' not in card.name:
                args.insert(0, '-Dcouchcraft.drmCard=' + card.name)
                break
        except OSError:
            continue


def run(extra=()):
    game = root / 'game'
    mc, loader = updates.base()
    metadata, classpath = updates.classpath(mc, loader)
    check_worlds(root)
    shared = root / 'shared'
    import runtimes
    java = runtimes.java(root) / 'bin/java'
    args = updates.java_options(root)
    native = shared / 'versions' / mc / 'natives'
    native.mkdir(exist_ok=True)
    args += ['-Djava.library.path=' + str(native), '-cp', os.pathsep.join(map(str, classpath))]
    name = json.loads((root / 'player.json').read_text())['nickname']
    import uuid
    player = uuid.UUID(bytes=hashlib.md5(('OfflinePlayer:' + name).encode()).digest(), version=3)
    env = os.environ.copy()
    for k in list(env):
        if k.startswith(('PROTON_', 'DXVK_', 'VKD3D_', 'UMU_',
                         'WINE_')) or k in ('LD_PRELOAD', 'LD_LIBRARY_PATH', 'JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS',
                                            'JDK_JAVA_OPTIONS', 'SDL_JOYSTICK_DEVICE', 'SDL_AUDIODRIVER',
                                            'SDL_VIDEODRIVER', 'PYTHONPATH'):
            env.pop(k)
    env.update(HOME=str(root / 'home'),
               XDG_CONFIG_HOME=str(root / 'home/.config'),
               XDG_CACHE_HOME=str(root / 'home/.cache'),
               XDG_DATA_HOME=str(root / 'home/.local/share'),
               SDL_VIDEO_DRIVER=video_driver(game, env),
               LANG='fr_FR.UTF-8')
    args += [
        '-Duser.home=' + str(root / 'home'), '-Djava.io.tmpdir=' + str(root / 'home/tmp'),
        'net.fabricmc.loader.impl.launch.knot.KnotClient', '--username', name, '--uuid', player.hex, '--version',
        mc, '--gameDir',
        str(game), '--assetsDir',
        str(shared / 'assets'), '--assetIndex', metadata['assetIndex']['id'], '--accessToken', '0',
        '--versionType', 'release', *extra
    ]
    select_gpu(args)
    os.chdir(game)
    with (root / 'logs' / 'minecraft.log').open('wb') as log:
        os.dup2(log.fileno(), 1)
        os.dup2(log.fileno(), 2)
        import subprocess
        env.setdefault("WAYLAND_DISPLAY", "wayland-0")
        try:
            action = "hide" if any(Path("/dev/input").glob("js*")) else "show"
            rc = subprocess.run(["/usr/bin/batocera-mouse", action], env=env, timeout=3).returncode
            print("Batocera pointer:", action, rc, flush=True)
        except (OSError, subprocess.TimeoutExpired) as e:
            print("Batocera pointer:", e, flush=True)
        import hotkey
        hotkey.launch(java, args, env)


if __name__ == '__main__': run(sys.argv[1:])
