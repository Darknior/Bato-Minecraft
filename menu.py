from pathlib import Path
import os,sys,math,random,fcntl,json,zipfile,traceback
from launch import root,run
os.chdir(root)

import updates as up
from threading import Thread
from queue import Queue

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
    current=up.installed()
    auto_file=root/'updates-disabled'
    pending={};failed=[];busy='';notice='';popup=None;button=0
    results=Queue()
    row=0
    keys=list(up.COMP)
    def start(task,items=None):
        nonlocal busy,notice
        if busy:return
        busy=task
        notice={'auto':'Vérification en cours…','check':'Vérification en cours…',
                'install':'Téléchargement, vérification et sauvegarde…','undo':'Restauration en cours…'}[task]
        def work():
            try:
                if task in ('auto','check'):result=up.check()
                elif task=='install':result=up.apply(items)
                else:result=up.rollback()
                results.put((result,None))
            except Exception as e:
                results.put((None,str(e) or type(e).__name__))
                up.log(traceback.format_exc())
        Thread(target=work,daemon=task in ('auto','check')).start()
    def ask(action,items):
        nonlocal popup,button
        popup=(action,items);button=0
    def handle_result():
        nonlocal pending,failed,current,busy,notice,info
        result,error=results.get()
        task=busy;busy=''
        if error:
            notice='Échec • '+error[:77]
            if task in ('auto','check'):pending={};failed=keys[:]
            if up.JOURNAL.exists():raise RuntimeError('Récupération requise au redémarrage')
        elif task in ('auto','check'):
            pending,failed=result
            notice=(('1 mise à jour disponible' if len(pending)==1 else f'{len(pending)} mises à jour disponibles') if pending else
                    'Vérification incomplète' if failed else 'Tout est à jour pour Minecraft 26.3')
            if failed:notice+=f'  •  {len(failed)} non vérifié(s)'
            if task=='auto' and pending:ask('install',pending.copy())
        else:
            current=result
            pending={k:v for k,v in pending.items() if up.Version(v[0])>up.Version(current[k])}
            notice='Installation terminée' if task=='install' else 'Versions restaurées • relancez une vérification'
            if task=='undo':pending={};failed=keys[:]
    def choose():
        nonlocal notice
        if busy:return
        if row==0:start('check')
        elif row==1:
            if pending:ask('install',pending.copy())
            else:notice='Aucune mise à jour disponible après vérification' if not failed else 'Relancez la vérification'
        elif row==2:
            if auto_file.exists():auto_file.unlink()
            else:auto_file.touch()
            notice='Préférence enregistrée'
        elif row==3:
            if up.LAST.exists():ask('undo',{})
            else:notice='Aucune installation à annuler'
        else:
            k=keys[row-4]
            if k in pending:ask('install',{k:pending[k]})
            elif k in failed:notice='Source inaccessible • relancez la vérification'
            else:notice=up.COMP[k][0]+' est à jour'
    experimental=(root/'iris-coop/READY').is_file()
    modes=['solo','coop']+(['iris-coop'] if experimental else [])
    def entries():
        rows=[('Solo avec Iris','Complementary Unbound  '+current['shader']+'    /    Manette ou clavier / souris'),
              ('Coop locale','Visual Brilliance    /    SELECT : J1    •    START : rejoindre')]
        if experimental:
            rows.append(('Coop Iris  •  Expérimental','Complementary Unbound    /    2 – 4 joueurs    /    Monde de test'))
        return rows+[('Versions et mises à jour',notice[:58] or 'Composants installés'),
                     ('Quitter','Retour à EmulationStation')]
    idx=0; info=False; pads={}; axes={};clock=p.time.Clock()
    for j in range(p.joystick.get_count()):
        pad=p.joystick.Joystick(j);pads[pad.get_instance_id()]=pad
    def draw():
        canvas.blit(bg,(0,0))
        if info:
            p.draw.rect(canvas,'#152539',(78,38,930,577),border_radius=12)
            txt(107,58,'Versions et mises à jour',30,bold=True)
            txt(703,69,'Minecraft 26.3   /   Fabric 0.20.1',17,'#9de6cb')
            actions=['Vérifier maintenant','Tout mettre à jour','Vérification au démarrage','Restaurer la version précédente']
            notes=['8 composants',('Aucune' if not pending else str(len(pending))+' à installer'),'Non' if auto_file.exists() else 'Oui','Disponible' if up.LAST.exists() else 'Aucun changement']
            for i,label in enumerate(actions+[up.COMP[k][0] for k in keys]):
                y=115+36*i+(14 if i>=4 else 0)
                sel=row==i
                if sel:p.draw.rect(canvas,'#a5f2d4',(98,y-3,885,34),border_radius=5)
                color='#0e2931' if sel else '#ffffff'
                txt(111,y,label,19,color,i<4)
                if i>=4:
                    k=keys[i-4]
                    txt(520,y,current[k],18,color)
                    value='→  '+pending[k][0] if k in pending else ('Non vérifié' if k in failed or busy in ('check','auto') else 'À jour')
                else:value=notes[i]
                txt(721,y,value,18,color if sel else '#a5f2d4')
            txt(110,577,notice[:82],17,'#ffd7a3')
        else:
            txt(78,57,'JAVA EDITION    /    26.3',19,'#9de6cb',True)
            txt(73,83,'Minecraft Lab',63,bold=True)
            for i,(title,desc) in enumerate(entries()):
                y=168+92*i if experimental else 188+102*i;sel=idx==i
                p.draw.rect(canvas,'#a5f2d4' if sel else '#1a293f',(78,y,658,90),border_radius=9)
                txt(101,y+29,'0'+str(i+1),22,'#245e55' if sel else '#94aabd',True)
                txt(160,y+11,title,27,'#0e2931' if sel else '#ffffff',True)
                txt(160,y+51,desc,17,'#21404a' if sel else '#b5c5d6')
        txt(80,642,'↑ ↓   Choisir        A  /  Entrée   Valider        B  /  Échap   Retour' if info else '↑ ↓   Choisir        A  /  Entrée   Valider        B  /  Échap   Retour        HOTKEY + START   Quitter le jeu',19,'#e1e9ee')
        if popup:
            veil=p.Surface(canvas.get_size(),p.SRCALPHA);veil.fill((4,9,24,202));canvas.blit(veil,(0,0))
            action,items=popup
            undo=action=='undo'
            height=210+36*len(items)
            y=(720-height)//2
            p.draw.rect(canvas,'#20324b',(252,y,776,height),border_radius=14)
            txt(292,y+25,'Restaurer les composants précédents ?' if undo else 'Mises à jour disponibles',26,bold=True)
            txt(292,y+73,'Les mondes et les profils des joueurs sont conservés.',18,'#c4d6e8')
            for n,(k,v) in enumerate(items.items()):
                txt(292,y+113+n*36,up.COMP[k][0],20)
                txt(674,y+113+n*36,current[k]+'    →    '+v[0],19,'#a5f2d4')
            for i,lbl in enumerate(('ANNULER','RESTAURER' if undo else 'LANCER')):
                x=292+i*362
                p.draw.rect(canvas,'#a5f2d4' if i==button else '#354e68',(x,y+height-74,330,48),border_radius=7)
                txt(x+102,y+height-62,lbl,18,'#0e2931' if i==button else '#ffffff',True)
        screen.blit(p.transform.scale(canvas,screen.get_size()),(0,0));p.display.flip()
    draw()
    p.time.wait(300);p.event.clear([p.KEYDOWN,p.JOYBUTTONDOWN,p.JOYHATMOTION,p.JOYAXISMOTION])
    if not auto_file.exists():start('auto')
    else:failed=keys[:];notice='Vérification automatique désactivée'
    draw()
    while True:
        clock.tick(35)
        if not results.empty():handle_result();draw()
        for e in p.event.get():
            move=0;ok=back=False
            if busy in ('install','undo'):continue
            if e.type==p.QUIT:return None
            if popup:
                if e.type==p.KEYDOWN and e.key in (p.K_LEFT,p.K_RIGHT):move=1
                elif e.type==p.JOYAXISMOTION and e.axis==0:
                    horizontal=abs(e.value)>.65
                    if horizontal and not axes.get(('x',e.instance_id)):move=1
                    axes['x',e.instance_id]=horizontal
                elif e.type==p.JOYHATMOTION and e.value[0]:move=1
                elif e.type==p.JOYBUTTONDOWN and e.button in (13,14):move=1
                if move:button=1-button;draw();continue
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
            if popup:
                if move:button=1-button
                elif back or ok:
                    if ok and button==1:
                        info=True
                        start(*popup)
                    popup=None
            elif info:
                if back:info=False
                elif move:row=(row+move)%(4+len(keys))
                elif ok:choose()
            elif back:return None
            elif move:idx=(idx+move)%len(entries())
            elif idx==len(modes):info=True
            else:return modes[idx] if idx<len(modes) else None
            draw()

def main():
    lock=open('logs/session.lock','a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:return
    os.set_inheritable(lock.fileno(),True)
    up.recover()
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
