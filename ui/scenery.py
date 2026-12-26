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
        title = pg.image.load(str(root/'ui/assets/title.png')).convert_alpha()
        # Keep the original PNG intact and omit its transparent margins at draw time.
        self.logo = pg.transform.smoothscale(title.subsurface((34,193,2046,334)), (960,157))
        self.texture = None
        self.glyphs = {}
        self.background = pg.transform.smoothscale(pg.image.load(str(root/'background.png')), (1280,720)).convert()
        try:
            v = json.loads((root/'base.json').read_text())['minecraft']
            if not v or '/' in v or '..' in v:
                return
            with zipfile.ZipFile(root/'shared/versions'/v/(v+'.jar')) as jar:
                def image(name):
                    return pg.image.load(io.BytesIO(jar.read('assets/minecraft/textures/'+name+'.png'))).convert_alpha()
                button = image('gui/sprites/widget/button')
                self.texture = button.subsurface(button.get_rect().inflate(-8,-8))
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

    def title(self, canvas):
        canvas.blit(self.logo, self.logo.get_rect(midtop=(canvas.get_width()//2,54)))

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
        frame = pg.Rect(rect)
        if selected:
            pg.draw.rect(canvas,'white',frame.inflate(6,6),3)
        pg.draw.rect(canvas,'#090909',frame)
        face = frame.inflate(-6,-6)
        canvas.blit(self.tile(*face.size),face)
        pg.draw.rect(canvas,'#a6a6a6',(face.x,face.y,face.w,3))
        pg.draw.rect(canvas,'#a6a6a6',(face.x,face.y,3,face.h-4))
        pg.draw.rect(canvas,'#555555',(face.right-3,face.y+3,3,face.h-3))
        pg.draw.rect(canvas,'#555555',(face.x,face.bottom-4,face.w,4))

    @lru_cache(maxsize=40)
    def tile(self,w,h):
        pg = self.pg
        result = pg.Surface((w,h))
        result.fill('#777777')
        if self.texture:
            tile = pg.transform.scale(self.texture, (self.texture.get_width()*3,self.texture.get_height()*3))
            for x in range(0,w,tile.get_width()):
                for y in range(0,h,tile.get_height()):
                    result.blit(tile,(x,y))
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
