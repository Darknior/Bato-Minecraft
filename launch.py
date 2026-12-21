from pathlib import Path
import os,sys,shlex,json,hashlib,fcntl
root=Path(__file__).resolve().parent
def run(mode,extra=()):
    if mode not in ('coop','solo','iris-coop'): raise ValueError(mode)
    game=root/mode
    worlds=root/'worlds'
    target=worlds.resolve(strict=True)
    if target not in (worlds,Path('/userdata/saves/minecraft/saves')) or not target.is_dir():
        raise RuntimeError('Dossier mondes inattendu')
    if (game/'saves').resolve(strict=True)!=target:
        raise RuntimeError('Mondes non partagés')
    shared=root/'shared'
    java=root/'runtime/java/current/bin/java'
    args=shlex.split((root/'java.template').read_text())
    args=[a.replace('@SHARED@',str(shared)) for a in args]
    for path in args[args.index('-cp')+1].split(':'):
        if not Path(path).is_file() or shared not in Path(path).resolve().parents: raise RuntimeError(path)
    name=json.loads((root/'player.json').read_text())['nickname']
    import uuid
    player=uuid.UUID(bytes=hashlib.md5(('OfflinePlayer:'+name).encode()).digest(),version=3)
    env=os.environ.copy()
    for k in list(env):
        if k.startswith(('PROTON_','DXVK_','VKD3D_','UMU_','WINE_')) or k in ('LD_PRELOAD','LD_LIBRARY_PATH','JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','SDL_JOYSTICK_DEVICE','SDL_AUDIODRIVER','SDL_VIDEODRIVER','PYTHONPATH'): env.pop(k)
    env.update(HOME=str(root/'home'),XDG_CONFIG_HOME=str(root/'home/.config'),XDG_CACHE_HOME=str(root/'home/.cache'),XDG_DATA_HOME=str(root/'home/.local/share'),SDL_VIDEO_DRIVER='x11',LANG='fr_FR.UTF-8')
    args += ['-Duser.home='+str(root/'home'),'-Djava.io.tmpdir='+str(root/'home/tmp'),'net.fabricmc.loader.impl.launch.knot.KnotClient','--username',name,'--uuid',player.hex,'--version','26.3','--gameDir',str(game),'--assetsDir',str(shared/'assets'),'--assetIndex','34','--accessToken','0','--versionType','release',*extra]
    for card in Path('/sys/class/drm').glob('card[0-9]*'):
        try:
            if (card/'device/device').read_text().strip()=='0x7550' and (card/'device/vendor').read_text().strip()=='0x1002' and '-' not in card.name:
                args.insert(0,'-Dcouchcraft.drmCard='+card.name)
                break
        except OSError:continue
    os.chdir(game)
    with (root/'logs'/(mode+'.log')).open('wb') as log:
        os.dup2(log.fileno(),1);os.dup2(log.fileno(),2)
        import subprocess
        env.setdefault("WAYLAND_DISPLAY","wayland-0")
        try:
            action="hide" if mode in ("coop","iris-coop") and any(Path("/dev/input").glob("js*")) else "show"
            rc=subprocess.run(["/usr/bin/batocera-mouse",action],env=env,timeout=3).returncode
            print("Batocera pointer:",action,rc,flush=True)
        except (OSError,subprocess.TimeoutExpired) as e:
            print("Batocera pointer:",e,flush=True)
        import hotkey
        hotkey.launch(java,args,env)
if __name__=='__main__': run(sys.argv[1],sys.argv[2:])
