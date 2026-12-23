"""Shibuya Scramble Square, east tower (1 block = 1 m). x runs along the north front (west to east), z runs south.

Everything on the fronts was measured on the PLATEAU survey model, whose photo textures were laid flat at 4 pixels per metre: storey
lines, the staggered black slots (FINS), the slanted louvred corners, the screen, the sign, the planted wall. Depth of the two louvred
corners is estimated from street photographs.
Fronts: slim light gray panes every third metre in front of cyan glass, iron trapdoors behind it as thin floor lines, two more layers of glass, then the floor slabs.
"""
import numpy as np, os
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from skimage.measure import points_in_poly
from facade import ID, CROSS
W,D=59,65; MX,MN,MS=3,3,12; NX,NY,NZ=W+2*MX,234,D+MN+MS
GL=os.environ.get('GL','cyan_glass,cyan_glass,blue_glass').split(','); BAND=os.environ.get('BAND','quartz'); SLOT=os.environ.get('SLOT','front')
FL=[217.2,212.8,208.5,204.1,199.8,195.4,191.1,186.8,182.4,178.1,173.8,169.5,165.2,160.9,156.6,152.3,148.0,143.8,139.5,135.2,130.9,126.5,122.2,118,113.7,109.4,105.1,100.7,96.4,92]
LOW=[84.8,77,71.5,66.2,61,55.8,50.8,45.7,40.6,35.6,30.6,25.6,20.5,16.5,12]
FINS={  # (metres from the left edge seen from outside, first storey, last storey), storeys counted from the top
 'N':[(12,0,1),(24,0,1),(27,1,2),(39,1,2),(42,1,2),(19,2,4),(14,3,4),(36,3,4),(23,4,5),(29,4,6),(41,4,5),(19,5,7),(46,5,7),
      (33,6,8),(43,6,7),(15,7,8),(28,7,8),(37,7,9),(12,8,9),(19,8,9),(45,8,9),(23,9,11),(32,9,11),(28,10,12),(36,10,12),(46,10,12),
      (14,11,12),(19,11,12),(42,11,12),(25,12,13),(32,12,13),(16,13,14),(19,13,14),(28,13,14),(41,13,14),(23,14,16),(37,14,16),
      (12,15,17),(46,15,17),(18,16,17),(32,16,17),(43,16,17),(29,17,18),(36,17,19),(14,18,19),(18,20,21),(21,20,22),(28,20,21),
      (34,20,22),(38,20,21),(46,21,22),(16,22,23),(27,22,24),(39,22,24),(43,22,23),(19,23,24),(36,24,25),(48,24,25),(23,25,26),
      (28,25,26),(32,25,27),(48,26,27),(26,27,28),(43,27,28)],
 'S':[(11,0,1),(22,0,1),(29,0,1),(37,0,2),(43,0,2),(49,0,2),(25,1,3),(40,1,2),(11,2,3),(15,2,3),(29,2,3),(33,2,3),(18,3,5),
      (21,4,5),(25,4,5),(45,4,5),(13,5,6),(33,5,6),(40,5,7),(27,6,7),(37,6,8),(49,6,8),(16,7,8),(20,7,9),(33,8,9),(42,8,10),
      (9,9,10),(46,9,10),(50,9,10),(22,10,11),(19,11,13),(25,11,12),(37,11,12),(42,11,12),(47,11,12),(11,12,13),(42,13,14),
      (44,15,17),(47,15,16),(11,17,19),(48,17,18),(18,18,19),(11,20,21),(16,20,21),(47,20,21),(13,22,24),(42,22,24),(45,22,24),
      (49,23,24),(11,25,26),(15,25,26),(42,25,26),(47,25,26),(18,27,28),(11,28,28),(45,28,28)],
 'E':[(43,0,2),(47,0,2),(14,1,2),(29,1,3),(36,1,2),(58,1,2),(25,2,3),(53,2,4),(10,3,5),(15,3,4),(34,3,4),(45,3,4),(25,5,6),
      (29,5,7),(38,5,6),(47,5,7),(54,5,7),(14,6,7),(18,7,8),(33,7,8),(43,7,9),(11,8,9),(54,8,9),(21,9,10),(26,9,11),(37,9,11),
      (33,10,12),(45,10,11),(54,10,12),(15,11,12),(22,11,12),(50,11,12),(59,11,12),(29,12,13),(37,12,13),(43,12,14),(18,13,14),
      (22,13,14),(48,13,14),(26,14,16),(32,14,15),(38,14,15),(54,14,16),(13,15,17),(18,15,17),(59,15,16),(37,16,17),(43,16,17),
      (15,18,19),(20,20,21),(24,20,22),(32,20,21),(40,20,22),(45,20,21),(54,20,21),(59,20,21),(18,22,23),(49,22,24),(22,23,24),
      (32,23,24),(39,23,24),(54,23,25),(45,24,25),(26,25,26),(33,25,26),(37,25,27),(60,25,26),(14,26,27),(54,26,27),(30,27,28),
      (54,28,28)],
 'W':[(37,0,1),(46,0,1),(59,0,1),(26,1,2),(22,2,3),(47,2,3),(51,2,3),(32,3,4),(59,3,4),(12,4,5),(21,4,5),(28,4,5),(41,4,5),
      (48,4,5),(55,4,6),(17,5,6),(23,6,8),(35,6,8),(39,6,7),(48,6,8),(31,7,9),(57,7,8),(52,8,9),(12,9,10),(37,9,11),(48,9,10),
      (28,10,11),(32,10,12),(41,10,12),(52,10,12),(56,10,11),(12,11,12),(19,11,12),(24,11,12),(37,12,13),(45,12,13),(12,13,14),
      (52,13,14),(56,13,14),(29,14,15),(42,14,15),(19,15,16),(52,15,16),(15,16,17),(23,16,17),(37,16,17),(45,16,17),(32,17,19),
      (25,18,19),(59,18,19),(25,20,21),(29,20,21),(34,20,22),(41,20,21),(52,21,22),(12,22,24),(19,22,23),(23,22,23),(28,22,23),
      (45,22,23),(56,22,23),(52,23,24),(26,24,25),(32,24,25),(37,24,25),(16,25,26),(41,25,26),(48,25,26),(12,27,28),(23,27,28),
      (32,27,28),(44,27,28),(18,28,28)],
}
# long black slots of the lower floors near the south-east corner, (metres from the left edge, bottom, top); read off street photographs
LOWFINS={'E':[(4,58,75),(4,42,56),(7,61,71),(7,22,41),(22,57,71),(25,41,55),(28,26,39),(40,62,76)],'S':[(55,28,45),(52,46,60),(49,62,77),(10,60,83),(16,58,81),(28,64,83),(40,60,72)]}
ix,kz=np.meshgrid(np.arange(NX),np.arange(NZ),indexing='ij'); X=ix-MX; Z=kz-MN; BOX=(X>=0)&(X<W)&(Z>=0)&(Z<D)
P2=np.stack([(X+.5).ravel(),(Z+.5).ravel()],1)
def mask(p): return points_in_poly(P2,np.array(p,float)).reshape(NX,NZ)
def er(m,n=1): return ndimage.binary_erosion(m,CROSS,iterations=n)
def di(m,n=1): return ndimage.binary_dilation(m,CROSS,iterations=n)
def curve(y,pts): p=np.array(sorted(pts)); return float(PchipInterpolator(p[:,0],p[:,1])(np.clip(y,p[0,0],p[-1,0])))     # one smooth curve
# widths of the louvred corners along each front, (height, metres from the corner)
NWn=[(91,5),(74,5.4),(63,6.4),(55,8),(48,10.4),(42,13.6),(37,17.4),(33,21.6),(30,25.8),(27,31),(24.5,36.6),(22,44)]      # drawn like a bow: upright above, lying down at the foot
NWw=[(91,10),(80,9.8),(68,8.8),(55,6.6),(40,3.6),(22,1.6)]
NEn=[(44,0),(43.5,2.4),(42,4),(39,5),(35,6),(31,7.6),(28,9.6),(25,12.6),(22,17)]; NEe=[(44,0),(43.5,2),(42,3.2),(39,4),(34,4.9),(29,6.8),(25,9.4),(22,12.4)]
PER=float(os.environ.get('PER','3')); RIB=os.environ.get('RIB','white_glass'); _away={}
def away(pts):
    """distance of every cell (u, y) of a front from the curve"""
    k=id(pts)
    if k not in _away:
        t=np.linspace(min(p[0] for p in pts),max(p[0] for p in pts),700); c=np.array([[curve(v,pts),v] for v in t]); uu,yy=np.meshgrid(np.arange(70)+.5,np.arange(95)+.5,indexing='ij')
        _away[k]=np.min(np.hypot(uu[...,None]-c[:,0],yy[...,None]-c[:,1]),-1)
    return _away[k]
def quads(u,y,pts):
    """quarters of the cell (u, y) that lie beyond the curve, i.e. in the front: lower near, lower far, upper near, upper far"""
    a,b=curve(y+.25,pts),curve(y+.75,pts); return u+.25>=a,u+.75>=a,u+.25>=b,u+.75>=b
def scramble():
    G=np.zeros((NX,NY,NZ),np.uint8); I=ID
    def lay(m,y,k): G[:,y][m]=I[k] if k else 0
    rows=sorted({int(round(v))-1 for v in FL+LOW}); LINE=set(rows)
    # ---- the plan of every storey: the box minus the two louvred corners, which come forward storey by storey towards the ground
    M={}; ZONE={}
    STEP=[]                                                                    # stairs that halve the steps of the curves
    for y in range(0,222):
        c=np.zeros_like(BOX); zn=np.zeros(BOX.shape,np.uint8)
        if 22<=y<91:                                                         # both corners lie a little behind the fronts, so the curve is one clean shadow line
            q=2
            for u,v,p,d in ((X,Z,NWn,0),(Z,X,NWw,2)):
                k=quads(u,y,p); t=sum(a.astype(int) for a in k); o=(u>=0)&(t<3); c|=o&(v<q); zn[o&(v<q+3)&(v>=0)]=1
                STEP+=[(y,(t==3)&(v==0)&~k[0],f'arch_dark{d}'),(y,(t==3)&(v==0)&~k[2],f'qst_dark{d}')]
        if 22<=y<44:
            xe=W-1-X
            for u,v,p,d in ((xe,Z,NEn,1),(Z,xe,NEe,2)):
                k=quads(u,y,p); t=sum(a.astype(int) for a in k); o=(u>=0)&(t<3); c|=o&(v<1); zn[o&(v<4)&(v>=0)]=2
                STEP+=[(y,(t==3)&(v==0)&~k[0],f'arch_dark{d}')]
        if 85<=y<90: c|=(X<4)|(X<17)&(Z>D-4)                                    # the open storey under the offices
        M[y]=BOX&~c; ZONE[y]=zn
    slot={}
    for s,L in FINS.items():
        for x,a,b in L:
            top=int(round(FL[a]))-1; bot=int(round(FL[min(b+1,29)]))
            for y in range(bot,top+1): slot.setdefault((s,y),[]).append(x)
    for s,L in LOWFINS.items():
        for x,a,b in L:
            for y in range(a,b): slot.setdefault((s,y),[]).append(x)
    side={'N':(Z==0,W-1-X),'S':(Z==D-1,X),'E':(X==W-1,D-1-Z),'W':(X==0,Z)}            # front, metres from its left edge
    ends={'N':(3,47),'S':(3,55),'E':(6,59),'W':(10,61)}
    low={'N':{84:(0,40),76:(0,30),71:(0,24),65:(0,14)},'S':{84:(3,60),76:(3,57),71:(3,53),65:(3,47),60:(3,40),55:(12,31),50:(17,26)},
         'E':{84:(12,61),76:(20,61),71:(28,61),65:(43,61)},'W':{84:(10,62),76:(12,62),71:(11,62),65:(10,62),60:(8,62)}}
    for y in range(0,222):
        m=M[y]; r0=m&~er(m); r1=er(m)&~er(m,2); r2=er(m,2)&~er(m,3); r3=er(m,3)&~er(m,4); r4=er(m,4)&~er(m,5); z=ZONE[y]
        lay(r0,y,GL[0]); lay(r1,y,GL[1]); lay(r2,y,GL[2])
        # behind the outer glass: a layer of iron trapdoors and chains as slim mullions, then two more layers of glass
        scr=(22<=y<=51)&((Z<4)|(X>W-5)&(Z<12)); det=(z==0)&(y>5)&(y<213)&~scr
        lay(r1&det,y,None); lay(r2&det,y,GL[1]); lay(r4&(z==0)&(y>5)&(y<213),y,GL[2])                       # r3 stays empty: the depth between the panes
        for s,(f,u) in side.items():
            q=r1&det&{'N':Z<=5,'S':Z>=D-6,'E':X>=W-6,'W':X<=5}[s]&(G[:,y]==0)
            near={'N':Z<=5,'S':Z>=D-6,'E':X>=W-6,'W':X<=5}[s]; dz=det&near; c=u%3; hx='chain_x' if s in 'NS' else 'chain_z'
            up=min([v-y for v in rows if v>=y] or [9])                                             # rows below the next floor
            # second pane: darker strips behind the mullions; last pane: some bays darker than others, two floors at a time
            lay(r2&dz&((c==1)|(c==2)&((u//3)*5%7<3)),y,'gray_glass'); fl=sum(v<y for v in rows)//2; h=((u//3)*7+fl*5+(u//3)*fl*3)%11; lay(r4&dz&(z==0)&(h<4),y,'black_glass')
            # between the panes: two depths of slim bars that shift against each other
            lay(q&(c==0),y,'chain_y'); e3=r3&dz&(G[:,y]==0); lay(e3&(c==2),y,'chain_y')
            if up==2: lay(q,y,hx)
            if up==1: lay(q,y,'gray_glass'); lay(e3,y,hx)
            if y in LINE: lay(q,y,'plate')                                                         # a thin bright line at every floor, a darker band under it
        for s,(f,u) in side.items():
            f=f&r0&(z==0); lim=ends[s] if y>90 else low[s].get(y)
            b1={'N':np.roll(f,1,1),'S':np.roll(f,-1,1),'E':np.roll(f,-1,0),'W':np.roll(f,1,0)}[s]&r1
            if y in LINE and y<91 and lim: lay(b1&(u>=lim[0])&(u<=lim[1]),y,'white_glass')            # soft light bands of the shopping floors
            for x in slot.get((s,y),()):                                                            # the black slots: a mullion that turns black
                t=x-(x-1)%3 if (x-1)%3<2 else x+1
                o={'N':np.roll(f,-1,1),'S':np.roll(f,1,1),'E':np.roll(f,1,0),'W':np.roll(f,-1,0)}[s]; lay(o&(u==t),y,'black_pane'); y in LINE or lay(b1&(u==t),y,'black_glass')
        if y>=217: lay(r0,y,'cyan_glass'); lay(r1,y,'gray_glass'); lay(r2,y,'black_glass')
        # louvred corners: grey glass, a pale floor line, slim louvres that fan out along the curve
        s=z>0
        lay(r0&s,y,'gray_glass'); lay(r1&s,y,'cyan_glass'); lay(r2&s,y,'black_glass')
        if y in LINE: lay(r1&s,y,'plate')
        out=BOX&~m; op=BOX&~M[max(y-1,0)]
        if 22<=y<91:
            wl=r0&(z==0)&((Z<2)|(X<2)|(X==W-1)); lay(wl&di(out|op&(y>22))&~((y>=85)&(X<5)&(Z>7)),y,'polished_deepslate')      # the curve itself: one unbroken dark line
            hz=m&s; fr=BOX&~m
            sk=r0&s&(G[:,y]!=I['polished_deepslate'])
            def ribs(pts,u,w):                                                               # glass louvres that sweep down beside the curve, the same distance apart everywhere
                d=away(pts)[np.clip(u,0,69),y]; k_=(d-1.2)%PER; on=w&(k_<1.15)&(d>1.2)
                lay(w,y,'gray_glass'); lay(on,y,RIB)
                return on
            on=ribs(NWn,X,sk&(z==1)&(Z==2)&(X>1))|ribs(NEn,W-1-X,sk&(z==2)&(Z==1)&(X<W-1))|ribs(NWw,Z,sk&(z==1)&(X==2)&(Z>2))|ribs(NEe,Z,sk&(z==2)&(X==W-2)&(Z>1))
            bh=np.roll(on&(Z<3),1,1)&r1; lay(bh,y,'white_glass'); lay(r1&s&~bh&(G[:,y]!=I['plate']),y,'black_glass')
        # the screen on the north front, wrapped round the north-east corner
        if 22<=y<51:
            sc=r0&(z==0)&((Z==0)|(X==W-1)&(Z<9)); pl=sc&~di(out&(z>0))&(G[:,y]!=I['polished_deepslate'])
            lay(pl,y,'light_gray_glass')     # pale media glass
            lay(di(sc)&r1&(z==0),y,'light_blue_glass'); lay(di(sc,2)&r2&(z==0),y,'light_gray_glass')
        if y==51: lay((r0&(z==0)&((Z==0)|(X==W-1)&(Z<9))),y,'gray_concrete')
    # ledges and soffits where the plan changes
    for y in range(22,221):
        up=M[y]&~M[y+1]; dn=M[y+1]&~M[y]
        up&=~(ZONE[y]>0)&(G[:,y]!=I['polished_deepslate'])
        if up.any(): lay(up,y,'polished_deepslate')
        dn&=G[:,y+1]==0
        if dn.any() and y+1>=36: lay(dn&(G[:,y+1]==0),y+1,'gray_concrete')
    lay(M[21]&~M[22],21,'polished_andesite')
    for y in rows:                                                            # floor slabs behind the glass
        if 6<y<212: k=er(M[y],5)&(G[:,y]==0)&((Z>22)|(y<21)|(y>52)); lay(k,y,'smooth_stone')
    for y,m,k in STEP:
        if y<85: lay(m&M[y],y,k)
    # ---- the open storey: dark back wall, columns
    for y in range(85,90):
        m=M[y]; b=(m&~er(m))&((X==4)|(Z==D-5)&(X<17)); lay(b&(ZONE[y]==0),y,'gray_concrete')
        for z0 in (13,24,34,45,55): lay((X>=1)&(X<3)&(Z>=z0)&(Z<z0+2),y,'polished_deepslate')
        for x0 in (6,14): lay((X>=x0)&(X<x0+2)&(Z>=D-3)&(Z<D-1),y,'polished_deepslate')
    lay(BOX&((X<5)|(X<18)&(Z>D-5))&(Z>=10),84,'smooth_stone')
    for x in range(1,17,1): lay((X==x)&(Z==D-1),85,'clear_pane')
    # ---- sign
    s=(Z==0)
    for y in range(92,97): lay(s&(W-1-X>=2)&(W-1-X<=23),y,'black_concrete')
    for y,t in ((95,'x.x'),(94,'.x.'),(93,'x.x')):
        for i,c in enumerate(t): lay(s&(W-1-X==4+i),y,'quartz' if c=='x' else 'light_gray_concrete')
    lay(s&(W-1-X>=8)&(W-1-X<=13),95,'light_gray_concrete'); lay(s&(((W-1-X>=8)&(W-1-X<=14))|((W-1-X>=16)&(W-1-X<=21))),93,'light_gray_concrete')
    # ---- west front below 51 m: the plain wall where the central building will be joined on
    w=(X==0)
    def wall(z0,z1,y0,y1,k):
        for y in range(y0,y1): lay(BOX&w&(Z>=z0)&(Z<=z1),y,k)
    wall(2,64,0,20,'smooth_stone'); wall(5,64,20,51,'white_concrete'); wall(2,4,20,36,'white_concrete'); wall(14,27,51,56,'white_concrete'); wall(43,45,51,55,'white_concrete')
    wall(4,42,50,51,'quartz'); wall(4,42,46,47,'gray_concrete'); wall(4,64,20,21,'polished_andesite')
    for y in (26,31,36,41,46): wall(49,53,y,y+1,'gray_concrete')
    for a,b in ((22,26),(28,31),(33,35),(38,40),(42,45)): wall(60,61,a,b,'gray_glass')
    for z0 in range(6,64,8): wall(z0,z0+4,0,6,'black_glass'); wall(z0,z0+4,9,17,'gray_glass')
    # ---- south front: grey panels, pale louvres, planted wall, windows
    f=(Z==D-1); o=(Z==D)
    for y in range(101,157):
        if y in LINE: continue
        lay(f&(X>=22)&(X<=36),y,'polished_andesite'); lay(f&(X>=22)&(X<=36)&((X-22)%3==2),y,'gray_concrete'); lay((Z==D-2)&(X>=22)&(X<=36),y,'gray_concrete')
    for y in (*range(114,117),*range(118,121)): lay(f&(X>=30)&(X<=34)&(X!=32),y,'black_concrete')
    top=lambda t,u:next((v for a,v in t if u<=a),0)
    TS=[(32,0),(34,36),(36,41),(38,46),(40,51),(42,56),(44,61),(46,66),(58,76)]; TE=[(6,77),(9,71),(12,66),(14,61),(17,55),(20,50),(24,45),(27,41),(30,35),(33,25),(37,20),(40,14)]
    # white stripes behind and on the glass: a dense patch at the foot of the corner that melts away in every direction
    for n,cu,fo,b1,far,y0,hi in ((W,W-1-X,(Z==D),(Z==D-2),30,12,64),(D,D-1-Z,(X==W),(X==W-2),52,6,72)):
        for v in range(1,far+1):
            for y in range(y0,min(y0+hi,85)):
                d=(1-np.hypot(v/far,(y-y0)/hi))/.62                                           # 1 inside the patch, 0 on its rounded rim
                if d<=.04: continue
                c=(cu==v); k=v%4; p=G[:,y]; bk=p==I['black_pane']
                if v%2: lay(c&fo&(p==I['light_gray_pane'])&(d>.16),y,None)                      # the grid of the mullions gives way to the stripes
                elif d>(.04 if k==0 else .30): lay(c&~di(bk)&fo,y,'white_pane' if d>(.16 if k==0 else .42) else 'light_gray_pane')
                if v%2 and d>(.55 if k==1 else .80) and y not in LINE: lay(c&b1&BOX,y,'white_glass')
    r=ndimage.gaussian_filter(np.random.RandomState(7).rand(W,60),(1.1,2.2)); q1,q2,q3=np.quantile(r,[.5,.78,.93])
    for a,b,lo,hi in ((1,11,30,56),(12,16,22,51),(17,23,12,45),(24,29,12,40),(30,32,12,35),(33,36,12,30),(37,39,12,25)):
        for u in range(a,b+1):
            for y in range(lo,hi):
                v=r[u,y]; lay(f&(X==u),y,'gray_concrete'); lay(o&(X==u),y,'dark_oak_leaves' if v<q1 else 'mangrove_leaves' if v<q2 else 'leaves' if v<q3 else 'oak_leaves')
    for u,lo,hi in ((6,34,44),(9,46,54),(14,30,42),(20,20,36),(26,26,38),(31,14,24),(35,18,28)):          # slim grey strips between the planters
        for y in range(lo,hi): lay(o&(X==u),y,'post_gray')
    for a,b,lo,hi in ((40,52,12,26),(12,16,12,22)):
        for y in range(lo,hi):
            lay(f&(X>=a)&(X<=b),y,'cyan_glass'); e=f&((X==a)|(X==b)|((X>=a)&(X<=b)&(y in(lo,hi-1)))); lay(e,y,'smooth_stone')
            lay((Z==D-2)&(X>a)&(X<b),y,'light_gray_glass')
    for y in range(6,22):                                                       # the glass front behind the station: slim uprights
        pass
    # ---- street level: east lobby, canopy and the deck on the south side
    for y in range(0,6):
        lay(BOX&~er(BOX)&(X>0),y,'cyan_glass' if 0<y<5 else 'polished_deepslate' if y==0 else 'smooth_stone')
        lay(BOX&(X==W-1)&(Z%8==4),y,'polished_andesite'); lay(BOX&(Z==0)&(X%8==3),y,'polished_andesite')
    lay(er(BOX),0,'smooth_stone'); lay(er(BOX,3),5,'smooth_stone')
    deck=(Z>=D)&(Z<D+9)&(X>=9)&(X<W+2)&~((X-(W-7))**2+(Z-(D))**2>81)|(Z>=D)&(Z<D+9)&(X>=9)&(X<=W-7)
    lay(deck,5,'smooth_stone'); e=deck&~er(deck)&(Z>D); lay(e,5,'quartz'); lay(e,6,'clear_pane')
    for x0 in range(13,54,10):
        for y in range(0,5): lay((X>=x0)&(X<x0+2)&(Z>=D+4)&(Z<D+6),y,'white_concrete')
    can=(Z>=D)&(Z<D+4)&(X>=12)&(X<W); lay(can,11,'quartz')
    for x0 in range(14,58,10):
        for y in range(6,11): lay((X==x0)&(Z==D+2),y,'post_gray')
    for y in range(6,11): lay(f&(X>=12)&(X<W-1),y,'cyan_glass'); lay(f&(X>=12)&((X-12)%6==0),y,'smooth_stone'); 
    for y in range(6,9): lay(f&np.isin(X,[33,34,35,45,46,47]),y,None)
    # ---- slim mullions in front of all glass, every third metre, from the station to the roof
    for y in range(6,222):
        w0=np.isin(G[:,y],[I[GL[0]],I['light_gray_glass'],I['polished_deepslate']])&BOX&(y>5)&(ZONE[y]==0)
        for f,d,ax,c in ((Z==0,-1,1,W-1-X),(Z==D-1,1,1,X),(X==W-1,1,0,D-1-Z),(X==0,-1,0,Z)):
            o=np.roll(w0&f,d,ax)&(c%3==1)&(G[:,y]==0)
            if y>=213: o&=~((X<27)&(Z<33))
            if ax==0 and d<0 and y<57: o&=False
            sd=(np.roll(G[:,y],1,1-ax)>0)|(np.roll(G[:,y],-1,1-ax)>0); lay(o&~sd,y,'light_gray_pane')
    roof(G,lay)
    return G
def roof(G,lay):
    px=lambda *p:mask([(a/15.5-2,b/15.5-2) for a,b in p])
    notch=(X<27)&(Z<33)&BOX                                                             # where the offices end one storey lower
    inner=px((127,132),(608,158),(700,158),(700,700),(158,700),(158,615)); cut=notch&~inner
    for y in range(213,222): lay(BOX&cut,y,None)
    lay(BOX&cut,212,'smooth_stone')
    room=BOX&~cut
    for y in range(213,222):
        e=room&~er(room)&di(cut); lay(e,y,'gray_glass'); lay(er(room)&~er(room,2)&di(cut,2),y,'black_glass')
    lay(BOX&~cut,221,'smooth_stone'); lay(BOX&~er(BOX)&~cut,221,'light_gray_glass')
    bld=((X>=2)&(X<57)&(Z>=3)&(Z<62)); up=bld&~(px((0,0),(608,0),(608,158),(127,132),(158,615),(0,615))&BOX)
    for y in range(222,225): lay(up&~er(up),y,'gray_glass'); lay(er(up)&~er(up,2),y,'black_glass')
    lay(up,225,'poplar_stone'); lay(up&~er(up),225,'quartz'); lay(up&~er(up),226,'clear_pane'); lay(up&~er(up),227,'clear_pane')
    # the white terrace on the corner with its two ramps
    ter=px((40,50),(585,75),(608,158),(127,132),(158,615),(105,615),(100,555),(60,555))
    for i,k in np.argwhere(ter):
        x,z=i-MX,k-MN; h=217
        if z<9: h=max(h,217+min(8,max(0,(x-13)/3)))
        if x<9 and x>=3: h=max(h,217+min(8,max(0,(z-13)/3)))
        h=int(round(h)); G[i,h,k]=ID['quartz']; G[i,h-1,k]=ID['light_gray_concrete'] if h>217 else G[i,h-1,k]
        if (ter&~er(ter))[i,k] and not up[i,k] and (z<4 or x<4): G[i,h+1,k]=ID['clear_pane']
    for x,z in ((1,2),(12,3),(23,3),(2,13),(2,24)):
        for y in range(213,217): lay((X==x)&(Z==z),y,'white_concrete')
    # heliport on its stepped plinth
    pad=px((310,380),(385,310),(455,310),(480,350),(580,350),(695,235),(740,275),(700,340),(700,800),(640,825),(345,825),(265,745),(265,660),(310,610))
    west=X<45
    for h,n in ((226,2),(227,1),(228,0)): s=(di(pad,n)&(west|pad)&er(up,2)) if n else pad; lay(s,h,'poplar_stone')
    lay(di(pad,2)&~di(pad,1)&west&er(up,2),226,'poplar_planks'); lay(pad&~er(pad),228,'poplar_planks')
    green=px((330,400),(385,335),(430,335),(470,368),(585,368),(645,310),(678,345),(678,770),(650,797),(360,797),(280,715),(280,665),(330,610)); lay(green,228,'teal_dark')
    x0,x1,z0,z1=21,38,27,43; sq=(X>=x0)&(X<=x1)&(Z>=z0)&(Z<=z1); lay(sq&((X==x0)|(X==x1)|(Z==z0)|(Z==z1)),228,'yellow_wool')
    d=np.hypot(X-29.5,Z-35); lay(abs(d-5)<.55,228,'yellow_wool')
    lay((abs(Z-35)<=2)&((X==28)|(X==31))|(Z==35)&(X>=28)&(X<=31),228,'yellow_wool')
    # cooling plant along the east side
    pit=(X>=44)&(X<54)&(Z>=18)&(Z<60)&~pad
    lay(pit,225,'polished_deepslate')
    for a,b in ((330,420),(455,555),(590,690),(725,815),(860,940)):
        z0,z1=round(a/15.5-2),round(b/15.5-2); u=(X>=44)&(X<53)&(Z>=z0)&(Z<z1)&~pad
        lay(u,226,'polished_deepslate'); lay(u,227,'gray_concrete')
        for x in (45,47,49,51): lay(u&(X>=x)&(X<x+1)&(Z>=z0+2)&(Z<z1-2),227,'black_concrete')
    for a,b,c,e,h in ((407,483,158,218,230),(167,217,345,395,230),(125,158,740,775,229),(213,330,893,943,228)):
        m=px((a,c),(b,c),(b,e),(a,e))
        for y in range(226,h+1): lay(m,y,'white_concrete' if y<h else 'smooth_stone')
