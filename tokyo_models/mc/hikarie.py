"""Shibuya Hikarie, 1 block = 1 m.

The survey model only knows the outline (base, theatre block, tower), so the stacked boxes on the station side are drawn from
photographs whose cameras were solved against the survey's corners.
Windows are double or triple glazed: cyan over gray on the tower, cyan over green over black in the theatre foyer, gray over cyan
on the shop floors below. Nothing is walled up behind them: one looks into real storeys with floors, blinds, lamps and a back wall
several blocks away. A storey of the tower is four rows: a bare row of gray concrete powder, a pale row behind the cyan pane, two
rows of window. Powder falls when nothing carries it, so there is always glass right below it. In the foyer a white slab edge runs
unbroken in front of every gallery, with an iron trapdoor line behind the glass right under it; in the middle box a trapdoor louvre
runs behind the glass every other row. The uprights are single glass panes, white on the front of the tower; those of the foyer stop at the slab edges.

Drawn with x = 0 at the station front and z = 0 at the north side; turned at the end so that the front faces south, the brighter
side in the game: there the edges of the panes come out lighter than their sides, which keeps the uprights crisp.
"""
import numpy as np
from facade import World, rnd
OX,OZ=38,4                                                                     # room for the footbridge, canopy and uprights
FIN='light_gray_pane'

def hikarie(F):
    W=World((OX+143,190,67))
    def P(x,y,z,k): W.put(x+OX,y,z+OZ,k)
    def box(x0,x1,y0,y1,z0,z1,k):
        for x in range(x0,x1+1):
            for y in range(y0,y1+1):
                for z in range(z0,z1+1): P(x,y,z,k(x,y,z) if callable(k) else k)
    def curtain(x0,x1,z0,z1,y0,y1,sides,style,off=1,depth=5,skip=lambda s,a:False,fin=FIN,pitch=2,glass='black_glass',gap=lambda y:False):
        """glazed block: style(a,y,d,side) gives the block d cells behind the glass plane, a runs along the wall"""
        for x in range(x0,x1+1):
            for z in range(z0,z1+1):
                ds=[(dict(W=x-x0,E=x1-x,N=z-z0,S=z1-z)[s],s) for s in sides if not skip(s,z if s in 'WE' else x)]
                if not ds: continue
                d,s=min(ds); a=z if s in 'WE' else x
                if d>=depth: continue
                for y in range(y0,y1+1):
                    k=(style(a,y,0,s) or glass) if d==0 else style(a,y,d,s)
                    if k: P(x,y,z,k)
        for s in sides:
            lo,hi=(z0,z1) if s in 'WE' else (x0,x1)
            for a in range(lo+off,hi+1,pitch):
                if skip(s,a): continue
                x,z={'W':(x0-1,a),'E':(x1+1,a),'N':(a,z0-1),'S':(a,z1+1)}[s]
                for y in range(y0,y1+1):
                    if not gap(y): P(x,y,z,fin(s) if callable(fin) else fin)

    # ---------------------------------------------------------------- what stands behind the glass
    lit=lambda a,f,s,n,p: rnd(a//n,f,ord(s))<p                                 # which rooms have their light on
    def tower(a,y,d,s,inner='gray_glass'):                                     # storeys of 4: two rows of window, a row of band behind the glass, a row of bare band
        r=(y-107)%4; f=(y-107)//4
        if d==0: return 'powder' if r==3 and y<175 else None
        if y>=175: return 'powder' if d==1 else None                           # plant floors on top
        if r==2 and d==1: return 'light_gray_wool'                             # the paler half of the band
        if r>1: return 'powder' if d==1 else ('light_gray_wool' if r==2 else 'gray_concrete') if d<8 else None    # ceiling and floor of the rooms
        if d==1: return inner
        if d==2:                                                               # blinds in runs of a few bays: most windows dark, some half or fully drawn
            v=rnd((a+f*2)//(3+int(rnd(f,9)*5)),f,ord(s)+5); return 'white_concrete' if v<.07 else 'light_gray_wool' if v<(.2 if r else .12) else None
        if d==(4 if s=='S' and not 20<a<70 else 7): return 'teal' if rnd(a//5,f,ord(s)+1)<.25 else 'black_concrete'
        return 'light' if d==5 and r==0 and a%6==3 and lit(a,f,s,6,.25) else None
    def core(a,y,d,s): return tower(a,y,d,s,'cyan_glass')
    def hall(a,y,d,s):                                                         # theatre foyer, open to the back: galleries every 4 rows, escalators between them
        r=(y-64)%4; f=(y-64)//4
        if d==0: return None if r else 'white_concrete'
        if r==0: return 'gray_concrete' if d<6 else None      # gallery: a white slab edge, the strongest lines of the front
        if d==1: return 'green_glass'
        if d==2: return 'plate_top' if r==3 else 'black_glass'      # iron trapdoor right under the slab: a softer second line below the bright one
        if s=='W' and d in(4,5) and 1<=f<=4 and r+1>=a-(10+f*7)>=r-1: return 'smooth_stone'       # one long flight of escalators
        if s=='W' and 40<=a<=44 and f<4 and d==5: return 'teal'                # lift shaft
        if d==9: return 'teal' if rnd((a+f*3)//8,f,3)<.3 else 'teal_dark' if rnd((a+f*3)//8,f,4)<.5 else 'black_concrete'
        return 'light' if d==7 and r==2 and a%8==3 and lit(a,f,s,8,.6) else None
    def shops(a,y,d,s):                                                        # middle box: a louvre line every 2 rows, three storeys
        t=y-29; f=t//8; r=t%8
        if d==0: return None
        if r==0 and d<8: return 'mud'                                          # floors
        if d==1: return 'plate' if r%2==0 else None
        if f<2 and 2<=r<=6 and rnd((a+f*3)//6,f,4)<.8: return 'white_concrete' if d==2 else None      # white blinds on the two shop floors
        if d==2: return 'cyan_glass'
        if f==2 and d==3: return 'ochre_lamp' if s=='W' and 2<=r<=5 and any(c<=a<=c+1 for c in (13,24,35,46)) else None      # the glowing lanterns of the restaurant floor
        if d==7: return 'prism' if rnd(a//7,f,8)<.4 else 'teal_dark'
        return 'light' if d==5 and r==4 and a%8==3 and lit(a,f,s,8,.45) else None
    def bright(a,y,d,s):                                                       # small box on the north side
        r=(y-48)%4
        if d==0: return None
        if r==0: return 'plate_top' if d==1 else 'light_gray_wool' if d<5 else None
        if d==2: return 'black_glass'
        return 'teal' if d==6 else 'light' if d==4 and r==2 and a%6==3 else None
    def plain(a,y,d,s):
        r=y%5
        if d==0: return None
        if r==0 and d<4: return 'plate'
        if d==2: return 'cyan_glass'
        return ('teal_dark' if rnd(a//5,y//5,6)<.5 else 'prism') if d==4 else None

    # ---------------------------------------------------------------- base, up to y 67
    zs=lambda x: 57 if x<=93 else int(round(31-(x-94)*14/43))
    def base_wall(x,y,z,n):
        if x>=113 and y>63: return 'smooth_stone' if y==64 else 'cyan_terracotta'
        if x>=132: return 'polished_deepslate' if x in(132,133,137) or z==3 else 'cyan_terracotta' if z%3 else 'smooth_basalt'
        if n=='N':
            if 29<=y<=33 and 14<=x<=66: return 'white_concrete'
            if y in(5,10,15,20,25): return 'polished_deepslate' if x>=27 else 'smooth_basalt'
            if x<27: return 'gray_concrete'
            if x<=57: return 'polished_deepslate' if x%3==0 else 'cyan_terracotta'
        return 'light_gray_concrete'
    for x in range(27,138):
        for z in range(3,zs(x)+1):
            n='N' if z==3 else 'E' if x==137 or z>zs(min(x+1,137)) or (x==93 and z>31) else 'S' if z==zs(x) else None
            top=72 if x>=113 else 67
            for y in range(1,top+1):
                if n: P(x,y,z,base_wall(x,y,z,n))
                elif y==top: P(x,y,z,'light_gray_concrete')
            if n and x>93: P(x,top+1,z,'smooth_stone')
    for z in range(5,zs(137)+1,3):                                             # glazed ribs on the narrow east end
        for y in range(2,63): P(138,y,z,FIN)
    box(116,130,73,75,7,10,lambda x,y,z:'light_gray_concrete' if x%3 else 'smooth_stone'); box(118,130,73,74,12,14,'polished_andesite')
    # south side: tall ribbed glazing at the front, a pale wall behind it, a terrace between that wall and the theatre block
    curtain(9,27,40,57,1,69,'S',plain,1)
    box(28,92,1,67,57,57,lambda x,y,z:'black_glass' if y<8 else 'white_concrete' if y<49 else 'quartz' if 56<=y<=66 and x<=60 else None)
    box(28,92,1,7,55,55,'gray_concrete'); box(28,92,49,49,52,56,'smooth_stone'); box(28,92,50,67,52,52,lambda x,y,z:'deepslate_tiles' if y%5 else 'smooth_stone'); box(28,92,67,67,53,56,'smooth_stone')
    box(28,28,49,67,52,57,'light_gray_concrete'); box(93,93,49,67,52,57,'light_gray_concrete')
    for x in range(30,92,2): P(x,50,57,'clear_pane')
    for x in range(64,92,9): box(x,x+1,50,66,55,56,'smooth_stone')

    # ---------------------------------------------------------------- theatre block, y 67-98
    box(32,92,67,98,3,3,'light_gray_concrete'); box(92,92,67,98,3,57,'light_gray_concrete')
    for z in range(5,57,3):
        for y in range(67,99): P(93,y,z,FIN)
    box(92,92,88,91,44,57,'black_glass'); box(91,91,88,91,44,56,'gray_concrete')
    box(2,92,98,98,4,57,lambda x,y,z:'white_concrete' if z in(55,56,57) else 'stone'); box(32,92,99,99,3,3,'smooth_stone'); box(92,92,99,99,3,57,'smooth_stone')
    slot=lambda x,y,z:(x in(30,31) and 72<=y<=92) or (x>=66 and 88<=y<=90)     # one upright window slit, one long one near the back
    box(1,92,68,98,58,58,lambda x,y,z:None if x==1 and y<70 else 'black_glass' if slot(x,y,z) else 'light_blue_terracotta'); box(2,92,68,98,57,57,lambda x,y,z:'gray_concrete' if slot(x,y,z) else 'light_gray_wool' if x<9 else 'light_blue_terracotta')
    box(2,92,68,68,55,58,'smooth_stone'); box(28,92,99,99,58,58,'smooth_stone')

    # ---------------------------------------------------------------- lower front: canopy, drum, glazed shop box, footbridge
    curtain(12,26,4,53,1,27,'W',plain); box(2,27,1,27,3,3,lambda x,y,z:base_wall(x,y,z,'N')); box(6,6,25,27,5,53,'white_glass'); box(7,7,25,27,5,53,'prism')
    for z in range(6,53,2):
        for y in (25,26,27): P(5,y,z,FIN)
    box(-3,12,23,24,2,35,lambda x,y,z:'snow' if x==-3 or z in(2,35) else 'smooth_stone')
    cx,cz=10,18
    for x in range(-3,24):
        for z in range(4,33):
            r=np.hypot(x-cx,z-cz)
            if r<=11.4: P(x,4,z,'smooth_stone')
            for y in range(5,23):
                if 9.4<r<=10.4: P(x,y,z,'plate' if y%3==0 else 'plate_poplar')      # the drum: thin louvres, one per row, every third one pale
                elif 8.4<r<=9.4: P(x,y,z,'black_glass')
                elif 6.4<r<=7.4: P(x,y,z,'lamp' if (x+z)%7==0 and y%6==3 else 'smooth_stone' if y%6==5 else 'polished_deepslate')
    for t in np.arange(0,2*np.pi,np.pi/8):                                     # posts that carry the louvres
        x,z=int(round(cx+9.9*np.cos(t))),int(round(cz+9.9*np.sin(t)))
        for y in range(5,23): P(x,y,z,'post_gray')
    box(3,3,5,22,29,34,'plate_poplar'); box(4,4,5,22,29,34,'black_glass'); box(5,5,5,22,29,34,'polished_deepslate')
    for z in (8,18,27): box(3,4,1,3,z,z+1,'white_concrete')
    box(1,5,23,24,35,53,lambda x,y,z:'snow' if x==1 else 'smooth_stone'); box(1,1,1,24,52,53,'snow'); box(2,5,1,22,53,53,'stone'); box(2,5,1,24,35,35,'smooth_stone')
    for z in range(36,52):                                                     # pale glass panels, a yellow strip, dark doors
        for y in range(1,23):
            P(3,y,z,'white_glass' if y>8 else 'black_glass'); P(4,y,z,'cyan_glass' if y>8 else 'bamboo_planks' if 5<=y<8 else None); P(5,y,z,'snow' if y>8 else 'deepslate_tiles')
            if z%2==0 and y>4: P(2,y,z,'white_pane' if y>8 else FIN)
    for x in range(-OX+2,0):                                                   # footbridge to the station: white frame, clear glass
        for z in range(13,23):
            e=z in(13,22)
            if np.hypot(x-cx,z-cz)<=10.4: continue
            P(x,5,z,'snow' if e else 'smooth_stone'); P(x,12,z,'snow' if e else 'white_concrete')
            if e:
                for y in range(6,12): P(x,y,z,'clear_glass')
                if x%2==0:
                    for y in range(6,12): P(x,y,z+(1 if z==22 else -1),'white_pane')
    for x in (-32,-18,-6): box(x,x+1,1,4,16,19,'white_concrete')
    for y in range(6,12):
        for z in range(14,22): P(-OX+2,y,z,'clear_glass')
    box(6,10,1,69,53,57,'quartz')                                              # white corner pier

    # ---------------------------------------------------------------- middle box, y 27-55
    box(3,26,29,53,6,57,None); curtain(3,26,6,57,29,53,'WS',shops,0,fin='gray_pane',depth=8,glass='gray_glass'); box(11,27,29,53,57,58,None); curtain(9,27,40,57,29,53,'S',plain,1)
    box(1,26,54,55,3,58,lambda x,y,z:'snow' if y==55 and (x==1 or z==3 or (z==58 and x<10)) else None if z==58 or x==1 else 'stone' if y==55 else 'smooth_stone'); box(1,2,27,55,3,5,lambda x,y,z:'snow' if x==1 and z==3 else 'stone' if x==2 else None)
    box(2,26,27,28,3,57,lambda x,y,z:'stone' if x==2 else 'smooth_basalt'); box(2,27,28,55,3,3,'gray_concrete')
    box(9,9,56,62,8,53,'black_glass'); box(10,15,56,62,8,53,None); box(16,16,56,62,8,53,'light_gray_wool'); box(10,15,56,56,8,53,'smooth_stone')      # the open floor between the boxes, a lit room
    for z in range(11,53,7): P(13,59,z,'light')
    for z in range(9,53,9): box(7,8,56,61,z,z,'cyan_terracotta')
    for z in range(10,53,2):
        if W.g[8+OX,57,z+OZ]==0: box(8,8,56,62,z,z,'gray_pane')

    # ---------------------------------------------------------------- upper box, y 60-98
    box(3,26,64,95,8,54,None); curtain(3,26,8,54,64,95,'WN',hall,depth=10,glass='cyan_glass',gap=lambda y:y%4==0)
    box(2,26,63,63,8,54,'white_concrete'); box(4,26,62,62,8,53,'white_concrete'); box(6,26,61,61,8,53,'white_concrete')      # tapering soffit
    box(2,26,96,96,6,56,'white_concrete'); box(0,27,98,98,4,58,lambda x,y,z:'snow' if x==0 or z==4 else 'white_concrete' if x<4 or z<7 or z>54 else 'stone'); box(1,27,97,97,5,58,'white_concrete')
    box(0,1,70,98,57,58,lambda x,y,z:'snow' if x==0 and z==58 else 'smooth_stone' if x==1 else None); box(9,9,64,96,55,56,'light_gray_wool')
    # small box hanging on the north side
    curtain(9,26,1,8,48,69,'N',bright,pitch=3,depth=7,glass='cyan_glass'); box(9,9,46,71,1,7,'quartz')
    box(8,27,71,71,0,8,lambda x,y,z:'snow' if z==0 or x==8 else 'stone'); box(9,27,70,70,1,8,'smooth_stone'); box(8,27,46,46,0,8,lambda x,y,z:'snow' if z==0 or x==8 else 'smooth_stone'); box(9,27,47,47,1,8,'smooth_stone'); box(27,27,46,71,0,0,'snow'); box(27,27,47,70,1,3,'quartz')

    # ---------------------------------------------------------------- north core: white walls, one long glass bay, y 51-184
    [box(x,x,50 if x>27 else 60,99 if x==31 else 97,z,z+3,'quartz') for x,z in ((31,2),(30,3),(29,4),(28,6),(27,8))]      # stepped white corner
    T=184
    curtain(36,56,1,12,52,T,'N',core,pitch=3,depth=8)
    box(31,35,51,T,1,1,lambda x,y,z:'black_concrete' if x==35 else 'quartz'); box(31,31,99,T,1,12,lambda x,y,z:'quartz' if z==1 else 'gray_concrete' if (y-103)%8==0 and 3<=z<=9 else 'clay'); box(31,31,51,99,1,12,'quartz')
    box(57,64,51,T,1,1,lambda x,y,z:'black_concrete' if x in(59,63) and y>99 else 'quartz'); box(31,64,51,51,1,3,'smooth_stone')
    box(64,64,51,T,1,3,'quartz'); box(65,67,99,T,4,4,lambda x,y,z:'gray_concrete' if (y-103)%8==0 else 'clay')
    box(68,82,99,T,2,2,'quartz'); box(68,68,99,T,2,4,'quartz'); box(82,82,99,T,2,10,'quartz')

    # ---------------------------------------------------------------- tower, y 106-184
    curtain(7,82,12,46,107,T,'WNES',tower,skip=lambda s,a:s=='N' and a>31,depth=8,glass='cyan_glass',fin=lambda s:'white_pane' if s=='W' else FIN)
    for x in (7,82):                                                           # solid corners in the colour of the front, so no sky shows through between the bands
        box(x,x,107,174,46,46,lambda x,y,z:'powder' if (y-107)%4==3 else 'cyan_terracotta'); box(min(x+1,81),min(x+1,81),107,174,44,45,'gray_concrete')
    edge=lambda x,z: x in(7,82) or z==46 or (z==12 and x<=31)
    box(7,82,106,106,12,46,lambda x,y,z:'snow' if edge(x,z) else 'white_concrete')
    box(18,78,99,105,20,38,lambda x,y,z:'black_glass' if x in(18,78) or z in(20,38) else 'black_concrete' if x in(19,77) or z in(21,37) else None)
    for z in (21,30,39,45): box(9,10,99,105,z-1,z,'white_concrete'); box(79,80,99,105,z-1,z,'white_concrete')
    for x in range(18,76,9): box(x,x+1,99,105,43,44,'white_concrete')
    box(8,10,99,105,13,15,'white_concrete')
    box(8,81,175,175,13,45,'stone'); box(32,81,175,175,3,13,'stone')
    for x in range(8,82):                                                      # inner side of the screen round the roof
        for z in range(3,46):
            if (z==14 and x<=31) or z==44 or (x in(9,80) and z>13) or (z==4 and x>31) or (x in(32,80) and 4<=z<=13):
                for y in range(176,T+1):
                    if W.g[x+OX,y,z+OZ]==0: P(x,y,z,'polished_andesite')
    for x in range(12,90):                                                     # planted strip on the terrace round the tower, glass balustrade along the edge
        for z in range(48,53): P(x,98,z,'moss_block'); P(x,99,z,('tuft','fern','tuft','flowers')[int(rnd(x,z,3)*4)] if rnd(x,z)<.45 else None)
    for x in range(1,92): P(x,99,57,'clear_pane')
    for z in range(5,57): P(1,99,z,'clear_pane')
    H=F[3:,:,3:]                                                               # roof plant as surveyed
    for x in range(11,79):
        for z in range(6,43):
            for y in range(176,184):
                if x<H.shape[0]-1 and z<H.shape[2]-1 and H[x,y,z] and (z>15 or x>33) and W.g[x+OX,y,z+OZ]==0:
                    e=not(H[x-1,y,z] and H[x+1,y,z] and H[x,y,z-1] and H[x,y,z+1]); t=not H[x,min(y+1,H.shape[1]-1),z]
                    if e or t: P(x,y,z,('prism' if 61<=x<=69 and 25<=z<=38 else 'white_concrete' if 63<=x<=72 and z<=9 else 'light_gray_wool') if t else 'white_concrete' if 63<=x<=72 and z<=9 else 'polished_andesite' if (x+z)%4==0 else 'light_gray_concrete')
    for x,z in ((66,41),(74,20)):
        for y in range(176,190): P(x,y,z,'post_gray')                          # lightning rods
    return W.g.transpose(2,1,0)[:,:,::-1].copy()                               # (x, z) -> (z, -x)
