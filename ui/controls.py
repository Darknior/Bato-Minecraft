"""Small two-pixel controls, independent of desktop fonts and ES themes."""

from contextlib import closing
INK = '#15141b'
LETTERS = {
    'A': (14,17,17,31,17,17,17), 'B': (30,17,17,30,17,17,30),
    'X': (17,17,10,4,10,17,17), 'H': (17,17,17,31,17,17,17),
    'K': (17,18,20,24,20,18,17), 'F': (31,16,16,30,16,16,16),
    '3': (30,1,1,14,1,1,30), 'E': (31,16,16,30,16,16,31),
    'S': (15,16,16,14,1,1,30), 'C': (15,16,16,16,16,16,15),
    'D': (30,17,17,17,17,17,30), 'L': (16,16,16,16,16,16,31),
    '↑': (4,14,31,4,4,4,4), '↓': (4,4,4,4,31,14,4),
    '↵': (1,1,9,31,8,0,0), '◀': (1,3,7,15,7,3,1), '▶': (16,24,28,30,28,24,16)
}
BUTTONS = {'a':('#44aa25','#226016'),'b':('#ed342c','#932520'),'x':('#2675c2','#14376a')}
KEYS = dict(key_delete='DEL',
            key_up='↑',key_down='↓',key_f3='F3',key_enter='↵',key_escape='ESC')


def glyph(surface, label, y, color):
    x = (surface.get_width()-6*len(label)+1)//2
    for ch in label:
        for j, bits in enumerate(LETTERS[ch]):
            for i in range(5):
                if bits & (16 >> i):
                    surface.set_at((x+i,y+j),color)
        x += 6


def system_buttons(pg):
    """Pixel-grid counterparts of the ES Hotkey and Animatics-DX transport buttons."""
    hotkey = pg.Surface((17,17),pg.SRCALPHA)
    for y in range(17):
        inset = 2 if y in (0,16) else 1 if y in (1,15) else 0
        pg.draw.rect(hotkey,'#f8fafc' if y<16 else '#b5c1cc',(inset,y,17-2*inset,1))
    letters = {'H':(5,5,7,5,5),'O':(7,5,5,5,7),'T':(7,2,2,2,2),
               'K':(5,5,6,5,5),'E':(7,4,6,4,7),'Y':(5,5,2,2,2)}
    for line,word in enumerate(('HOT','KEY')):
        for i,ch in enumerate(word):
            for j,row in enumerate(letters[ch]):
                for col in range(3):
                    if row & (4 >> col):
                        hotkey.set_at((3+i*4+col,3+line*6+j),'#142133')

    start = pg.Surface((18,12),pg.SRCALPHA)
    shades = ('#ffffff','#f6faf8','#e7eeed','#e0e7e6','#d7dede','#ccd6d7',
              '#bdcace','#afbec3','#a0b2b9','#95a9b0','#d3dedc','#687575')
    for y,color in enumerate(shades):
        inset = (3,1,1,0,0,0,0,0,0,1,1,3)[y]
        pg.draw.rect(start,color,(inset,y,18-2*inset,1))
        if 2<=y<=9:
            start.set_at((inset,y),'#ffffff')
            start.set_at((17-inset,y),'#85969a')
    for y,width in enumerate((1,3,5,6,5,3,1),2):
        pg.draw.rect(start,'#364145',(7,y,width,1))
        start.set_at((7,y),'#172023')
    return {'button_hotkey':hotkey,'start':start,'select':pg.transform.flip(start,True,False)}


def icons(pg, codes=None):
    art = system_buttons(pg)
    for key,(face,edge) in BUTTONS.items():
        pad = pg.Surface((15,15),pg.SRCALPHA)
        for y,w in enumerate((7,11,13,13,15,15,15,15,15,15,15,13,13,11,7)):
            x = (15-w)//2
            pg.draw.rect(pad,INK,(x,y,w,1))
            if 0<y<14:
                pg.draw.rect(pad,edge,(x+1,y,w-2,1))
                if 2<=y<=11:
                    pg.draw.rect(pad,face,(x+2,y,w-4,1))
        glyph(pad,key.upper(),3,'white')
        art[key] = pad
    pad = pg.Surface((15,15),pg.SRCALPHA)
    for margin,shade in enumerate((INK,'#dddddd','#565656')):
        for x,y,w,h in ((4,0,7,15),(0,4,15,7)):
            pg.draw.rect(pad,shade,(x+margin,y+margin,w-2*margin,h-2*margin))
    for y,width in ((2,1),(3,3),(11,3),(12,1)):
        pg.draw.rect(pad,'white',(7-width//2,y,width,1))
    art['updown'] = pad
    labels = KEYS.copy()
    for chord in game_keys(codes):
        for key in chord:
            if key not in art and key != '+':
                labels.setdefault(key, key.replace('btn','B'))
    for key,label in labels.items():
        w = 6*len(label)+7
        cap = pg.Surface((w,15),pg.SRCALPHA)
        controller = not key.startswith('key_')
        for shade,rect in ((INK,(0,0,w,15)),('#666666',(1,1,w-2,13)),
                           ('#cccccc' if controller else 'white',(1,1,w-2,11)),
                           ('#444444' if controller else '#dddddd',(2,2,w-4,10))):
            pg.draw.rect(cap,shade,rect)
        glyph(cap,label,3,'white' if controller else INK)
        art[key] = cap
    return {k:pg.transform.scale(s,(2*s.get_width(),2*s.get_height())) for k,s in art.items()}


def pad_codes():
    """Match the same evdev player and ES chords used during play."""
    try:
        import hotkey
    except ImportError:
        return None
    configs = hotkey.mappings()
    fallback = first = None
    for path in sorted(hotkey.evdev.list_devices(), key=lambda p:int(p.rsplit('event',1)[1])):
        try:
            with closing(hotkey.evdev.InputDevice(path)) as device:
                codes = hotkey.buttons(device, configs)
                if codes:
                    first = first or codes
                    fallback = fallback or path
                    if hotkey.exit_enabled(path, fallback):
                        return codes
        except OSError:
            continue
    # ES may create evmapy assignments only when starting the game.
    return first


def game_keys(codes):
    if not codes:
        return ('key_f3',), ('key_alt','+','key_f4')
    hk,start,select = codes
    def icon(code):
        return PAD.get(code, 'btn'+str(code))
    fps = (icon(hk),'+',icon(select)) if len(set(codes))==3 else ('key_f3',)
    return fps, (icon(hk),'+',icon(start))


PAD = {304:'a',305:'b',306:'C',307:'x',308:'y',309:'Z',310:'L1',311:'R1',
       312:'L2',313:'R2',314:'select',315:'start',316:'button_hotkey',317:'L3',
       318:'R3',544:'key_up',545:'key_down',546:'◀',547:'▶'}
LETTERS.update({
    '0':(14,17,19,21,25,17,14),'1':(4,12,4,4,4,4,14),'2':(14,17,1,2,4,8,31),
    '4':(2,6,10,18,31,2,2),'5':(31,16,30,1,1,17,14),'6':(6,8,16,30,17,17,14),
    '7':(31,1,2,4,8,8,8),'8':(14,17,17,14,17,17,14),'9':(14,17,17,15,1,2,12),
    'R':(30,17,17,30,20,18,17),'T':(31,4,4,4,4,4,4),'Y':(17,17,10,4,4,4,4),
    'Z':(31,1,2,4,8,16,31)
})
KEYS.update(key_alt='ALT',key_f4='F4')
BUTTONS['y']=('#e9b424','#955713')
