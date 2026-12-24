"""Batocera: listen without grabbing pads, only while our own Java child is alive."""
import json
import os, signal, time, select, subprocess, ctypes as C
from pathlib import Path
import xml.etree.ElementTree as ET
import evdev
from evdev import ecodes as E

def mappings():
    result=[]
    for path in ('/userdata/system/configs/emulationstation/es_input.cfg','/usr/share/emulationstation/es_input.cfg'):
        try:
            for node in ET.parse(path).findall('inputConfig'):
                if node.get('type')!='joystick': continue
                try:
                    guid=bytes.fromhex(node.get('deviceGUID',''))
                    ids=tuple(int.from_bytes(guid[n:n+2],'little') for n in (0,4,8,12))
                    buttons={x.get('name'):int(x.get('code','-1')) for x in node.findall('input') if x.get('type')=='button'}
                    pair=(buttons['hotkey'],buttons['start'],buttons.get('select',E.BTN_SELECT))
                    if min(pair)>=0 and pair[0]!=pair[1]:
                        result.append((ids,node.get('deviceName'),pair))
                except (KeyError,ValueError):continue
        except (OSError,ET.ParseError):continue
    return result

def buttons(d,configs):
    keys=set(d.capabilities(absinfo=False).get(E.EV_KEY,()))
    if E.BTN_SOUTH not in keys:return
    ident=tuple(getattr(d.info,k) for k in ('bustype','vendor','product','version'))
    for exact in (True,False):
        for ids,name,pair in configs:
            if (ident==ids if exact else name==d.name) and keys.issuperset(pair[:2]):return pair
    if {E.BTN_MODE,E.BTN_START}<=keys:return (E.BTN_MODE,E.BTN_START,E.BTN_SELECT)

class Chord:
    def __init__(self,pair):
        self.pair=pair
        self.held=set()
    def feed(self,event):
        if event.type==E.EV_SYN and event.code==E.SYN_DROPPED:self.held.clear()
        if event.type!=E.EV_KEY or event.code not in self.pair:return False
        if event.value==0:self.held.discard(event.code)
        elif event.value==1 and event.code not in self.held:
            self.held.add(event.code)
            return len(self.held)==2
        return False

def wayland_id():
    return f'org.batocera.Minecraft.p{os.getpid()}'


def native_window(action):
    try:
        return subprocess.run(['wlrctl', 'toplevel', action, 'app_id:' + wayland_id(), 'state:active'],
                              timeout=1, capture_output=True).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def send_f3(pid):
    # Never type into EmulationStation or a window belonging to another program.
    try:
        if native_window('find'):
            subprocess.run(['wtype', '-k', 'F3'], check=True, timeout=2)
            print('Hotkey+Select: F3 (Wayland)', flush=True)
            return
        focus=subprocess.check_output(['xdotool','getwindowfocus','getwindowpid'],timeout=1)
        if int(focus)==pid:
            subprocess.run(['xdotool','key','--delay','40','F3'],check=True,timeout=2)
            print('Hotkey+Select: F3',flush=True)
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        print('Hotkey+Select:',error,flush=True)

def exit_enabled(path, fallback, directory=Path('/var/run/evmapy')):
    # Batocera regenerates one mapping per assigned input device on reconnect.
    if not directory.is_dir():
        return path == fallback
    try:
        config = json.loads((directory / (Path(path).name + '.json')).read_text())
        for action in config['actions']:
            if action.get('type') != 'key' or action.get('target') not in ('KEY_EXIT', ['KEY_EXIT']):
                continue
            trigger = action.get('trigger')
            if isinstance(trigger, list) and len(trigger) == 2 and 'start' in trigger:
                return 'hotkey' in trigger or 'select' in trigger
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return False


def wait_chord(game, stopping=None):
    configs=mappings()
    pads={}
    fallback = None
    scan=0
    try:
        while game.poll() is None:
            if stopping and stopping(): return True
            now=time.monotonic()
            if now>=scan:
                scan=now+1
                paths=set(evdev.list_devices())
                for path in pads.keys()-paths:pads.pop(path)[0].close()
                for path in sorted(paths-pads.keys(), key=lambda p: int(p.rsplit("event", 1)[1])):
                    d=None
                    try:
                        d=evdev.InputDevice(path)
                        pair=buttons(d,configs)
                        if pair:
                            fps=Chord((pair[0],pair[2])) if len(set(pair))==3 else None
                            pads[path]=(d,Chord(pair[:2]),fps)
                            if fallback is None:
                                fallback = path
                            print('Hotkey+Start / Hotkey+Select:', path, exit_enabled(path, fallback), flush=True)
                    except OSError:pass
                    finally:
                        if d and path not in pads:d.close()
            for dev in select.select([d for d,_,_ in pads.values()],[],[],0.25)[0]:
                try:
                    for e in dev.read():
                        _,quit_chord,fps=pads[dev.path]
                        quit_pressed = quit_chord.feed(e)
                        fps_pressed = fps and fps.feed(e)
                        if (quit_pressed or fps_pressed) and exit_enabled(dev.path, fallback):
                            if quit_pressed:
                                return True
                            send_f3(game.pid)
                except BlockingIOError:pass
                except OSError:pads.pop(dev.path)[0].close()
    finally:
        for d,_,_ in pads.values():d.close()
    return False

def window_close(pid):
    # SDL translates WM_DELETE_WINDOW to the same event as clicking the close button.
    out=subprocess.run(['xdotool','search','--onlyvisible','--pid',str(pid)],capture_output=True,timeout=2,text=True)
    if not out.stdout.strip():return False
    win=int(out.stdout.splitlines()[0])
    P,U,I=C.c_void_p,C.c_ulong,C.c_int
    class Message(C.Structure):
        _fields_=[('type',I),('serial',U),('send_event',I),('display',P),('window',U),('message_type',U),('format',I),('data',C.c_long*5)]
    lib=C.CDLL('libX11.so.6')
    lib.XOpenDisplay.argtypes=[C.c_char_p];lib.XOpenDisplay.restype=P
    lib.XInternAtom.argtypes=[P,C.c_char_p,I];lib.XInternAtom.restype=U
    lib.XSendEvent.argtypes=[P,U,I,C.c_long,P]
    lib.XCloseDisplay.argtypes=[P]
    display=lib.XOpenDisplay(None)
    if not display:return False
    try:
        storage=(C.c_long*24)()
        msg=Message.from_buffer(storage)
        msg.type=33;msg.display=display;msg.window=win;msg.format=32
        msg.message_type=lib.XInternAtom(display,b'WM_PROTOCOLS',0)
        msg.data[0]=lib.XInternAtom(display,b'WM_DELETE_WINDOW',0)
        return bool(lib.XSendEvent(display,win,0,0,C.byref(storage)))
    finally:lib.XCloseDisplay(display)

def finish(game):
    if game.poll() is not None:return
    try:
        if native_window('close') or window_close(game.pid):
            print('Minecraft: fermeture normale de la fenêtre Minecraft',flush=True)
            game.wait(timeout=25)
            return
    except (OSError,subprocess.SubprocessError,ValueError):pass
    if game.poll() is None:
        print('Minecraft: demande d’arrêt Java avec sauvegarde',flush=True)
        game.terminate()

def report_session(pid):
    if not Path('/usr/bin/batocera-es-swissknife').exists():
        return
    import urllib.request
    try:
        local = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with local.open('http://127.0.0.1:1234/runningGame', timeout=1) as response:
            state = json.loads(response.read(65536))
        title = state.get('name') or state.get('msg', 'unknown')
    except (OSError, ValueError, AttributeError) as error:
        title = type(error).__name__
    print(f'EmulationStation={title!r} launcher={os.getpid()} java={pid}', flush=True)


def spawn_java(java, args, env):
    if '--accessToken' not in args or args[args.index('--accessToken')+1] == '0':
        return subprocess.Popen([str(java), *args], env=env)
    # Java expands @files before parsing the main class. Keep credentials off ps and disk.
    fd = os.memfd_create('minecraft-args')
    try:
        with os.fdopen(os.dup(fd), 'w') as stream:
            for arg in args:
                stream.write('"' + arg.replace('\\', '\\\\').replace('"', '\\"') + '"\n')
        os.lseek(fd, 0, os.SEEK_SET)
        return subprocess.Popen([str(java), f'@/proc/self/fd/{fd}'], env=env, pass_fds=(fd,))
    finally:
        os.close(fd)


def launch(java,args,env):
    if env.get('SDL_VIDEO_DRIVER', '').startswith('wayland'):
        env['SDL_APP_ID'] = wayland_id()
    stopping = False

    def stop(signum, frame):
        nonlocal stopping
        stopping = True

    game = spawn_java(java, args, env)
    previous = signal.signal(signal.SIGTERM, stop)
    try:
        report_session(game.pid)
        if wait_chord(game, lambda: stopping):
            finish(game)
    except Exception:
        import traceback
        traceback.print_exc()
    finally:
        signal.signal(signal.SIGTERM, previous)
        game.wait()
    raise SystemExit(0 if game.returncode==-signal.SIGTERM else game.returncode)
