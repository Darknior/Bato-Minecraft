"""Read the installed game's title assets without redistributing them."""
from functools import lru_cache
import io
import json
import math
import re
import time
import zipfile


class Scenery:
    def __init__(self, pg, root, animate=True):
        self.pg = pg
        self.faces = None
        self.logo = None
        self.buttons = []
        self.glyphs = {}
        self.background = pg.transform.smoothscale(pg.image.load(str(root/'background.png')), (1280,720)).convert()
        try:
            v = json.loads((root/'base.json').read_text())['minecraft']
            if not v or '/' in v or '..' in v:
                return
            with zipfile.ZipFile(root/'shared/versions'/v/(v+'.jar')) as jar:
                def image(name):
                    return pg.image.load(io.BytesIO(jar.read('assets/minecraft/textures/'+name+'.png'))).convert_alpha()
                self.logo = self.title(image('gui/title/minecraft'), image('gui/title/edition'))
                self.buttons = [image('gui/sprites/widget/button'+s) for s in ('','_highlighted')]
                for provider in json.loads(jar.read('assets/minecraft/font/include/default.json'))['providers']:
                    if provider.get('type') != 'bitmap' or 'ascii' not in provider['file'] and 'accented' not in provider['file']:
                        continue
                    sheet = image(provider['file'].split(':')[1][:-4])
                    rows = provider['chars']
                    w, h = sheet.get_width()//len(rows[0]), sheet.get_height()//len(rows)
                    for y,line in enumerate(rows):
                        for x,ch in enumerate(line):
                            if ch in ('\0',' '): continue
                            tile = sheet.subsurface((x*w,y*h,w,h))
                            right = tile.get_bounding_rect().right
                            if right:
                                self.glyphs[ch] = (tile.subsurface((0,0,right,h)), provider['ascent'])
                if animate:
                    def face(name):
                        tile = image(name)
                        if tile.get_width() > 1:
                            return tile
                        # Recent clients keep 1x1 placeholders in the JAR.
                        if not hasattr(self, 'index'):
                            meta = json.loads((root/'shared/versions'/v/(v+'.json')).read_text())
                            index = str(meta['assets'])
                            if not index.isdecimal():
                                raise ValueError('Asset index')
                            self.index = json.loads((root/'shared/assets/indexes'/(index+'.json')).read_text())['objects']
                        digest = self.index['minecraft/textures/'+name+'.png']['hash']
                        if not re.fullmatch('[a-f0-9]{40}',digest):
                            raise ValueError('Asset hash')
                        return pg.image.load(str(root/'shared/assets/objects'/digest[:2]/digest))
                    self.panorama(face)
                    self.index = None
        except (OSError, KeyError, ValueError, ImportError, zipfile.BadZipFile, pg.error, IndexError, TypeError) as exc:
            print('Title assets unavailable:', exc)

    def title(self, word, edition):
        pg = self.pg
        # Block outlines on the same pixel grid as the game's title.
        stone = pg.Surface((120,50),pg.SRCALPHA)
        letters = (
            (7, ('111111110','111111111','111100111','111100111','111111111','111111110','111111111','111100111','111100111','111111111','111111110')),
            (37,('01111110','11111111','11111111','11100111','11100111','11111111','11111111','11100111','11100111','11100111','11100111')),
            (64,('11111111',)*3+('00111100',)*8),
            (91,('01111110','11111111','11111111')+('11100111',)*5+('11111111','11111111','01111110'))
        )
        for x,rows in letters:
            blocks = [(x+3*i,3+3*j) for j,row in enumerate(rows) for i,c in enumerate(row) if c=='1']
            for a,b in blocks:
                pg.draw.rect(stone,'#090809',(a-2,b-2,7,17))
            for a,b in blocks:
                pg.draw.rect(stone,'#302b29',(a,b,3,13))
                pg.draw.rect(stone,'#534947',(a,b,3,10))
            for j,row in enumerate(rows):
                for i,bit in enumerate(row):
                    if bit=='0' and 0<i<len(row)-1 and j>0 and rows[j-1][i]=='1' and '1' in row[:i] and '1' in row[i:]:
                        pg.draw.rect(stone,'#171313',(x+3*i,3+3*j,3,4))
            for a,b in blocks:
                shade = (a*37+b*41+a*b)%15-7
                pg.draw.rect(stone,(200+shade,189+shade,184+shade),(a,b,3,3))
                if (a,b-3) not in blocks:
                    pg.draw.line(stone,'#eee1da',(a,b),(a+2,b))
                if (a*7+b*13)%11==0:
                    stone.set_at((a+1,b+1),'#9e918e')
        for x,y in ((19,5),(11,28),(51,11),(71,5),(99,23),(109,31)):
            pg.draw.lines(stone,'#786d69',False,[(x,y-2),(x,y),(x-2,y),(x-2,y+3)])
            pg.draw.line(stone,'#a29791',(x-1,y),(x+2,y+2))
        bato = pg.Surface((120,50),pg.SRCALPHA)
        for y in range(50):
            shift = round((35-y)*.15 if y<35 else (y-35)*.27)
            bato.blit(stone,(shift-5, y),(0,y,120,1))
        logo = pg.Surface((1080,180),pg.SRCALPHA)
        logo.blit(pg.transform.scale(bato,(300,133)),(0,0))
        logo.blit(pg.transform.scale(word,(780,195)),(300,0))
        logo.blit(pg.transform.scale(edition,(384,48)),(348,130))
        return logo

    def panorama(self, image):
        import numpy as np
        pg = self.pg
        # Project the six faces once. Rotation uses a wrapped longitude offset.
        side = 512
        textures = [pg.surfarray.array3d(pg.transform.smoothscale(image(
            'gui/title/background/panorama_'+str(i)), (side,side))) for i in range(6)]
        angle = np.arange(2048,dtype='f')[:,None]*(math.pi/1024)
        x,z = np.sin(angle),np.cos(angle)
        y = np.linspace(-1.125,1.125,512,dtype='f')[None,:]
        scale = np.maximum(np.maximum(abs(x),abs(z)),abs(y))
        strip = np.zeros((2048,512,3),dtype='uint8')
        for i,(axis,u,v) in enumerate(((z,x,y),(x,-z,y),(-z,-x,y),(-x,z,y),(-y,x,z),(y,x,-z))):
            mask = axis==scale
            def coords(values):
                return np.clip(((values/scale)[mask]+1)*(side-1)/2,0,side-1).astype(int)
            strip[mask] = textures[i][coords(u),coords(v)]
        sx = np.linspace(-1.36,1.36,480,dtype='f')[:,None]
        sy = np.linspace(-.765,.765,270,dtype='f')[None,:]
        self.u = (np.arctan(sx)*(1024/math.pi)).astype('i')
        self.v = (255.5+(sy+.06)/np.sqrt(1+sx*sx)*227).astype('i')
        self.faces = strip

    def paint(self, canvas, dark=False):
        pg = self.pg
        if self.faces is None:
            canvas.blit(self.background,(0,0))
        else:
            offset = int(time.monotonic()*14)
            frame = pg.surfarray.make_surface(self.faces[(self.u+offset)%2048,self.v])
            small = pg.transform.smoothscale(frame,(320,180))
            pg.transform.smoothscale(small,canvas.get_size(),canvas)
        tone = 128 if dark else 216
        canvas.fill((tone,)*3,special_flags=pg.BLEND_RGB_MULT)

    def button(self, canvas, rect, selected):
        pg = self.pg
        x,y,w,h = rect
        if self.buttons:
            canvas.blit(self.tile(w,h,selected),(x,y))
        else:
            pg.draw.rect(canvas,'#171717',rect)
            pg.draw.rect(canvas,'#bdbdbd',(x+2,y+2,w-4,h-4))
            pg.draw.rect(canvas,'#646464',(x+4,y+5,w-7,h-8))
        if selected:
            pg.draw.rect(canvas,'white',(x-2,y-2,w+4,h+4),3)

    @lru_cache(maxsize=40)
    def tile(self,w,h,selected):
        pg=self.pg
        tile = self.buttons[selected]
        tw,th = tile.get_size()
        result=pg.Surface((w,h))
        edge=max(2,h//9)
        for a,b,c,d in ((0,2,0,edge),(2,tw-4,edge,w-2*edge),(tw-2,2,w-edge,edge)):
            result.blit(pg.transform.scale(tile.subsurface((a,0,b,th)),(d,h)),(c,0))
        return result

    @lru_cache(maxsize=240)
    def pixel(self, text, n, color, width):
        pg = self.pg
        text = text.translate(str.maketrans({'’':"'",'…':'...','–':'-','—':'-','→':'>','·':'•'})).replace('•','-')
        if not text.strip() or any(c!=' ' and c not in self.glyphs for c in text):
            return None
        size = sum(4 if c==' ' else self.glyphs[c][0].get_width()+1 for c in text)
        factor = max(1,round(n/10))
        if width: factor=min(factor,width/size)
        if factor<1.6: return None
        line = pg.Surface((size,12),pg.SRCALPHA)
        x=0
        for c in text:
            if c==' ':
                x+=4
            else:
                glyph,ascent=self.glyphs[c]
                line.blit(glyph,(x,9-ascent))
                x+=glyph.get_width()+1
        line.fill(color,special_flags=pg.BLEND_RGB_MULT)
        return pg.transform.scale(line,(int(size*factor),int(12*factor)))


def panel(pg, surface, rect):
    x,y,w,h=rect
    box=pg.Surface((w,h),pg.SRCALPHA)
    box.fill((12,10,14,219))
    pg.draw.rect(box,'#090809',box.get_rect(),4)
    pg.draw.rect(box,'#807c78',(4,4,w-8,h-8),2)
    surface.blit(box,(x,y))


def meter(pg, surface, y, fraction=None):
    pg.draw.rect(surface,'#090909',(306,y,668,28))
    pg.draw.rect(surface,'#545454',(310,y+4,660,20))
    start = int((1+math.sin(time.monotonic()*2))*10) if fraction is None else 0
    count = 10 if fraction is None else round(max(0,min(1,fraction))*30)
    for i in range(start,start+count):
        pg.draw.rect(surface,'#75c822',(311+i*22,y+5,20,18))
        pg.draw.rect(surface,'#b7fa52',(311+i*22,y+5,20,5))
