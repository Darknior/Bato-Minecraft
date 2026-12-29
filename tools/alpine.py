"""Rebuild Bato Alpine offline with numpy and Pillow. No source textures needed."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageDraw

rng = np.random.default_rng(9070)
y, x = np.indices((128, 128))
dst = Path(__file__).resolve().parents[1] / 'ui/assets/Bato-Alpine.zip'


def noise(n):
    field = rng.normal(size=(n, n))
    a, b = x * n / 128, y * n / 128
    return sum(field[(b.astype(int)+j) % n, (a.astype(int)+i) % n]
               * abs(1-i-a % 1) * abs(1-j-b % 1)
               for i in range(2) for j in range(2))


def image(rgb, alpha=255):
    data = np.dstack([rgb, np.full(rgb.shape[:2], alpha)])
    return Image.fromarray(np.clip(data, 0, 255).astype('uint8'))


def write(name, im):
    buf = BytesIO()
    im.save(buf, format='PNG')
    pack.writestr(ZipInfo('assets/minecraft/textures/'+name+'.png'), buf.getvalue())


def surface(name, base, height, gloss=48, alpha=255, seams=None):
    rgb = np.array(base) + height[..., None]*18
    if seams is not None:
        rgb[seams] = np.array(base)*0.66 + height[seams, None]*4
    write('block/'+name, image(rgb, alpha))
    dx, dy = [np.roll(height, -1, k)-np.roll(height, 1, k) for k in (1, 0)]
    n = 127/np.sqrt(20+dx*dx+dy*dy)
    write('block/'+name+'_n', image(np.stack([128-dx*n, 128+dy*n, x*0+255], -1), 255))
    write('block/'+name+'_s', image(np.stack([gloss+height*4, x*0+10, x*0], -1), 255))


def terrain():
    for name, base in dict(stone=(123,127,132), andesite=(132,136,137),
                           granite=(166,108,89), diorite=(192,191,185),
                           deepslate=(76,74,85), dirt=(131,88,60),
                           gravel=(140,135,130), sand=(223,203,159),
                           snow=(222,238,245), packed_ice=(139,188,216),
                           blue_ice=(73,148,207), ice=(155,212,237)).items():
        h = noise(8)*0.6 + noise(32)*0.45 + noise(128)*0.42
        if 'ice' in name:
            h = h*0.44 + np.exp(-abs(noise(3))*17)*1.8
        surface(name, base, h, 202 if 'ice' in name else 43, 148 if name=='ice' else 255)

    for name, base in dict(bricks=(161,81,56), stone_bricks=(126,126,126),
                           packed_ice_bricks=(149,201,232), oak_planks=(178,133,82),
                           spruce_planks=(124,85,58), birch_planks=(212,188,137),
                           dark_oak_planks=(83,54,38), cherry_planks=(224,173,165)).items():
        timber = name.endswith('_planks')
        v = y % 32
        u = (x + (y//32)*32) % (128 if timber else 64)
        d = np.minimum.reduce([u, v, 32-v, (128 if timber else 64)-u])
        grain = np.sin(y*1.6 + noise(4)*3) if timber else noise(24)
        h = (grain*.46 + noise(128)*.32 + noise(5)*.54
             + np.cos(y//32 * 2.4)*.45 - np.maximum(0, 3-d)*.74)
        surface(name, base, h, 186 if 'ice' in name else 62, seams=d<2)
    for name, base in [('oak',(102,75,47)), ('spruce',(76,54,45))]:
        h = np.sin(x*.785398+noise(4)*1.4) + noise(64)*.45
        surface(name+'_log', base, h)
        r = np.hypot(x-64, y-64)+noise(6)
        surface(name+'_log_top', np.array(base)+65, np.sin(.9*r)*.64+noise(128)*.32, seams=r>59)
    for name, base in [('cobblestone',(116,122,126)),('mossy_cobblestone',(93,112,86))]:
        d = []
        for i,j in np.ndindex(4,4):
            a,b = rng.uniform(6,26,2)
            d.append(np.hypot((x-32*i-a+64)%128-64,(y-32*j-b+64)%128-64))
        a,b = np.sort(d,axis=0)[:2]
        surface(name,base,noise(32)*.6+noise(128)*.4+np.minimum(b-a,10)*.22-1.6,seams=b-a<2)


def frost():
    for name in ['ice_ball','ice_crystal','icicle','music_disc_flurry']:
        tile = Image.new('RGBA',(64,64))
        pen = ImageDraw.Draw(tile)
        if name == 'music_disc_flurry':
            for r in range(29,0,-1):
                c = 25 + r%3*5
                pen.ellipse((32-r,32-r,32+r,32+r), (c,c+9,c+18) if r>10 else '#4fc6d7')
            pen.ellipse((30,30,34,34), '#101832')
        elif name == 'ice_ball':
            r = np.hypot(x-64,y-64)
            shine = np.exp(-((x-42)**2+(y-38)**2)/490)
            shade = np.clip(1-r/58,0,1)*90+shine*140+noise(15)*6
            tile = image(np.stack([61+shade,153+shade,212+shade],-1))
            tile.putalpha(Image.fromarray((r<57).astype('uint8')*255))
            tile = tile.resize((64,64), Image.Resampling.NEAREST)
        else:
            for a,b,w in ([(32,3,14)] if name=='icicle' else [(15,22,10),(49,16,10),(31,2,12)]):
                pen.polygon([(a,b),(a+w,b+11),(a+w-3,60),(a-w+3,60),(a-w,b+12)],'#297db8')
                pen.polygon([(a,b),(a+2,b+14),(a-2,57),(a-w,b+12)],'#92e2ff')
                pen.polygon([(a,b),(a+w,b+11),(a+2,b+14),(a-w,b+12)],'#e5fcff')
                pen.line([(a+2,b+15),(a,49)], '#ddffff',2)
            if name=='icicle':
                tile = tile.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                for i in range(60):
                    w = max(1,int((60-i)*.25))
                    pen = ImageDraw.Draw(tile)
                    for left,right in [(0,31-w),(33+w,63)]:
                        pen.rectangle((left,i,right,i), fill=(0,0,0,0))
        write('item/'+name,tile)
        if name=='ice_crystal':
            write('block/'+name,tile)


def textiles():
    # Adult coat UV only. Keep native faces, hats and profession badges.
    for biome, colour in [('plains',(34,99,114)),('snow',(56,72,117)),('taiga',(57,93,72))]:
        rgb = np.array(colour)+(noise(128)*6 + ((x+y)%2)*6)[...,None]
        rgb[(y%12==1) & (x%5<2)] = (241,170,76)
        rgb[(y==43)|(y==75)] = (246,196,104)
        coat = image(rgb)
        mask = ((x<64)&(y>=40)&(y<76))
        coat.putalpha(Image.fromarray(mask.astype('uint8')*255))
        write('entity/villager/type/'+biome,coat)


if __name__ == '__main__':
    with ZipFile(dst, 'w', ZIP_DEFLATED) as pack:
        pack.writestr(ZipInfo('pack.mcmeta'), '{"pack":{"min_format":104,"max_format":104,"description":"Bato Alpine • 128x • Preview 1"}}')
        terrain()
        frost()
        textiles()
