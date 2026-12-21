from pathlib import Path
import os,sys,math,random,fcntl,json,zipfile,traceback
from launch import root,run
os.chdir(root)

def versions():
    rows=[]
    for mode,pattern,label in [('solo','sodium*.jar','Sodium'),('solo','iris*.jar','Iris'),('coop','couchcraft*.jar','Couchcraft Omega')]:
        with zipfile.ZipFile(next((root/mode/'mods').glob(pattern))) as z:
            v=json.loads(z.read('fabric.mod.json'))['version'].split('+')[0]
        rows.append((label,v))
    for mode,kind,pattern,label in [('solo','shaderpacks','Complementary*.zip','Complementary Unbound'),('coop','resourcepacks','visual-brilliance*.zip','Visual Brilliance')]:
        s=next((root/mode/kind).glob(pattern)).stem
        rows.append((label,s.split('_r')[-1] if mode=='solo' else s.split('-')[2]))
    return rows

def show():
    os.environ.update(SDL_VIDEODRIVER='x11',SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS='0',PYGAME_HIDE_SUPPORT_PROMPT='1')
    os.environ.pop('SDL_JOYSTICK_DEVICE',None)
    import pygame as p
    p.display.init(); p.font.init(); p.joystick.init()
    p.display.set_caption('Minecraft Lab')
    screen=p.display.set_mode((0,0),p.FULLSCREEN)
    p.mouse.set_visible(False)
    canvas=p.Surface((1280,720))
    bg=p.Surface((320,180))
    rng=random.Random(2623)
    for y in range(180):
        t=min(1,y/135)
        p.draw.line(bg,tuple(int(a+(b-a)*t) for a,b in zip((14,20,48),(241,139,112))),(0,y),(320,y))
    for _ in range(150):
        bg.set_at((rng.randrange(320),rng.randrange(87)),(250,208,198))
    for r,col in [(32,'#da8083'),(27,'#f59677'),(22,'#ffde9e')]:
        p.draw.circle(bg,col,(252,86),r)
    for i,c in enumerate(('#805679','#4c405f','#292b46','#111d30')):
        for x in range(0,320,3):
            y=int(105+i*17+10*math.sin(x/22+i)+5*math.sin(x/7+i)+rng.randrange(3))
            p.draw.rect(bg,c,(x,y,3,180-y))
            if i>=2 and rng.random()<.35:
                h=rng.randint(9,24)
                for k in range(0,h,2):
                    w=1+k//4
                    p.draw.rect(bg,c,(x-w,y-h+k,2*w,3))
    bg=p.transform.scale(bg,canvas.get_size())
    dim=p.Surface((1280,720),p.SRCALPHA)
    for x in range(940): p.draw.line(dim,(8,15,32,max(0,min(225,390-int(.42*x)))),(x,0),(x,720))
    bg.blit(dim,(0,0))
    fonts={}
    def txt(x,y,s,n,color='#f5f6f7',bold=False):
        if (n,bold) not in fonts:
            f='/usr/share/fonts/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf'
            fonts[n,bold]=p.font.Font(f if Path(f).exists() else None,n)
        canvas.blit(fonts[n,bold].render(s,True,color),(x,y))
    data=versions()
    entries=[('Solo avec Iris','Complementary Unbound  '+data[3][1]+'    /    Manette ou clavier / souris'),
             ('Coop locale','Omega   /   SELECT : curseur J1    •    START : rejoindre'),
             ('Versions et mises à jour','Composants installés'),('Quitter','Retour à EmulationStation')]
    idx=0; info=False; pads={}; axes={};clock=p.time.Clock()
    for j in range(p.joystick.get_count()):
        pad=p.joystick.Joystick(j);pads[pad.get_instance_id()]=pad
    def draw():
        canvas.blit(bg,(0,0))
        txt(78,57,'JAVA EDITION    /    26.3',19,'#9de6cb',True)
        txt(73,83,'Minecraft Lab',63,bold=True)
        if info:
            p.draw.rect(canvas,'#152539',(78,194,658,391),border_radius=12)
            txt(107,218,'Versions installées',29,bold=True)
            for i,(l,v) in enumerate(data):
                txt(107,277+40*i,l,21); txt(530,277+40*i,v,21,'#96edca',True)
            txt(107,506,'Versions fixes pour les essais.',19,'#afc2d6')
            txt(107,535,'Mises à jour automatiques et manuelles à venir.',19,'#afc2d6')
        else:
            for i,(title,desc) in enumerate(entries):
                y=188+102*i;sel=idx==i
                p.draw.rect(canvas,'#a5f2d4' if sel else '#1a293f',(78,y,658,90),border_radius=9)
                txt(101,y+29,'0'+str(i+1),22,'#245e55' if sel else '#94aabd',True)
                txt(160,y+11,title,27,'#0e2931' if sel else '#ffffff',True)
                txt(160,y+51,desc,17,'#21404a' if sel else '#b5c5d6')
        txt(80,642,'B  /  Échap    Retour' if info else '↑ ↓   Choisir        A  /  Entrée   Valider        B  /  Échap   Retour        HOTKEY + START   Quitter le jeu',19,'#e1e9ee')
        screen.blit(p.transform.scale(canvas,screen.get_size()),(0,0));p.display.flip()
    draw()
    p.time.wait(300);p.event.clear([p.KEYDOWN,p.JOYBUTTONDOWN,p.JOYHATMOTION,p.JOYAXISMOTION])
    draw()
    while True:
        clock.tick(35)
        for e in p.event.get():
            move=0;ok=back=False
            if e.type==p.QUIT:return None
            if e.type in (p.WINDOWEXPOSED,p.WINDOWSHOWN,p.WINDOWFOCUSGAINED,p.VIDEOEXPOSE):draw();continue
            if e.type==p.JOYDEVICEADDED:
                pad=p.joystick.Joystick(e.device_index);pads[pad.get_instance_id()]=pad
            if e.type==p.JOYDEVICEREMOVED:pads.pop(e.instance_id,None)
            if e.type==p.KEYDOWN:
                move=int(e.key==p.K_DOWN)-int(e.key==p.K_UP)
                ok=e.key in (p.K_RETURN,p.K_KP_ENTER,p.K_SPACE)
                back=e.key in (p.K_ESCAPE,p.K_BACKSPACE)
            if e.type==p.JOYHATMOTION:move=-e.value[1]
            if e.type==p.JOYAXISMOTION and e.axis==1:
                v=int(e.value>.65)-int(e.value<-.65)
                if v!=axes.get(e.instance_id,0):move=v
                axes[e.instance_id]=v
            if e.type==p.JOYBUTTONDOWN:
                ok=e.button in (0,7);back=e.button==1
                move=int(e.button==12)-int(e.button==11)
            if not (move or ok or back):continue
            if info:
                if ok or back:info=False
            elif back:return None
            elif move:idx=(idx+move)%4
            elif idx==2:info=True
            else:return ('solo','coop',None,None)[idx]
            draw()

def main():
    lock=open('logs/session.lock','a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    os.set_inheritable(lock.fileno(),True)
    environment=os.environ.copy()
    try:mode=show()
    finally:
        if 'pygame' in sys.modules:sys.modules['pygame'].quit()
        os.environ.clear();os.environ.update(environment)
    if mode:run(mode)
if __name__=='__main__':
    try:main()
    except Exception:
        with open('logs/menu.log','a') as f:traceback.print_exc(file=f)
        raise
