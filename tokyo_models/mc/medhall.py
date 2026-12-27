"""Medical hall of the campus: a brick hall after the Yokohama Port Opening Memorial Hall ("Jack's tower", 1917), 1.5 blocks = 1 m.
Outline of the walls, piers, octagon and tower: Overture Maps / OpenStreetMap (c) OpenStreetMap contributors, ODbL, turned so that the main front runs along x and looks south.
Heights, windows and roofs are estimated from photographs and pictures. The rooms are made up: a medical school with a raked lecture theatre.
Rows: r = blocks above the pavement (y = r + 1). Fronts are drawn with Face: u to the right, r up, o out of the wall."""
import numpy as np
from facade import ID,rnd
XU,ZF=25,62; X0,X1,Z0=XU-15,XU+57,ZF-54; X,Y,Z=X1+11,70,ZF+16                # XU: where the flat front begins; ZF: its wall plane
G=np.zeros((X,Y,Z),np.uint8); CX,CZ=XU-10,ZF-3                               # centre of the octagon
def put(x,y,z,k):
    if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
DIR={'S':(1,0,0,1),'N':(-1,0,0,-1),'W':(0,1,-1,0),'E':(0,-1,1,0)}            # side -> u step (x,z), o step (x,z)
def way(dx,dz): return 0 if dx>0 else 1 if dx<0 else 2 if dz>0 else 3
class Face:
    def __init__(s,side,x,z): s.x,s.z=x,z; s.a,s.b,s.c,s.d=DIR[side]
    def __call__(s,u,r,o,k):
        if k and '@' in k:
            n,w=k.split('@'); v={'in':(-s.c,-s.d),'out':(s.c,s.d),'l':(-s.a,-s.b),'r':(s.a,s.b)}.get(w)
            if n=='gate': raise ValueError(k)
            if w in 'ap' and len(w)==1: k=n+('_x' if (s.a!=0)==(w=='a') else '_z')
            elif n=='cuh' : k='cuh_'+'ewsn'[way(-v[0],-v[1])]
            elif n=='hatch': k='hatch_'+'ewsn'[way(-v[0],-v[1])]              # the panel stands on the named side of its cell
            else: k=n+str(way(*v))
        put(s.x+s.a*u+s.c*o,r+1,s.z+s.b*u+s.d*o,k)
    def hang(s,u,r,o,k):
        """lever or knob on the wall behind it: only where that is a whole block and the place is free"""
        d={(0,1):'s',(-1,0):'w',(1,0):'e',(0,-1):'n'}[s.c,s.d]; k=k+'_'+d; x,z=s.x+s.a*u+s.c*o,s.z+s.b*u+s.d*o
        if k in ID and G[x,r+1,z]==0 and G[x-s.c,r+1,z-s.d] in WHOLE: put(x,r+1,z,k)
    def box(s,u0,u1,r0,r1,o0,o1,k):
        for u in range(u0,u1+1):
            for r in range(r0,r1+1):
                for o in range(o0,o1+1): s(u,r,o,k)
WHOLE=[ID[k] for k in ('diorite','polished_diorite','bricks','quartz','teal_dark','deepslate_tiles','deepslate_bricks','andesite','cobble','teal')]
def glaze(F,u0,u1,r0,r1,o=0): F.box(u0,u1,r0,r1,o,o,None); F.box(u0,u1,r0,r1,o-1,o-1,'gray_glass')
def cornice(F,u0,u1,o=0,dent=True):
    F.box(u0,u1,18,20,o,o,'diorite')
    for u in range(u0,u1+1):
        if dent: F(u,19,o+1,'gate_dark@p')
        F(u,20,o+1,'half_rdior_bottom' if not dent else 'diorite'); F(u,20,o+2,'gate_teal@a'); F(u,21,o+1,'coral' if F.d==1 and (u%5)%2==0 else 'half_cu_bottom'); F(u,21,o,'teal')
def plinth(F,u0,u1,o=0):
    F.box(u0,u1,0,1,o+1,o+1,'cobble'); F.box(u0,u1,2,2,o+1,o+1,'half_stone_bottom')
def pilaster(F,u):
    F.box(u,u,12,17,1,1,'post_dior'); F(u,11,1,'diorite'); F(u,18,1,'diorite'); F(u,19,1,'diorite'); F(u,18,2,'half_rdior_top'); F(u,20,1,'diorite'); F(u,20,2,'half_dprism_top'); F(u,21,1,'teal_dark'); F(u,22,1,'coral'); F.hang(u,11,2,'knob'); F.hang(u,19,2,'knob')
def base(F,u0,u1):
    F.box(u0,u1,10,11,0,0,'diorite'); F.box(u0,u1,10,10,1,1,'polished_diorite')
def bay(F,u):
    """five blocks: pilaster, brick, two window lights, brick"""
    plinth(F,u,u+4); cornice(F,u,u+4); base(F,u,u+4)
    glaze(F,u+2,u+3,4,8); F(u+3,4,0,'hatch@l')
    for r in range(4,9): F(u+3,r,0,'hatch@l')
    for q in (2,3): F(u+q,7,0,'half_rdior_top'); F(u+q,3,1,'half_rdior_top')
    for q in (1,4): F.box(u+q,u+q,3,8,1,1,'post_dior')
    F.box(u+1,u+4,9,9,1,1,'half_rdior_top'); F(u,7,1,'half_rdior_bottom'); F(u,4,1,'half_rdior_bottom')
    for q in (1,2,3,4): F(u+q,11,1,'post_dior'); F(u+q,12,1,'half_stone_bottom')
    glaze(F,u+2,u+3,12,16)
    for q in (2,3):
        for r in (12,13,15): F(u+q,r,0,'end_rod')
        F(u+q,14,0,'half_rdior_top'); F(u+q,17,1,'diorite'); F(u+q,18,1,'half_rdior_bottom')
    F(u+1,16,1,'dar@l'); F(u+4,16,1,'dar@r'); F(u+1,17,1,'dst@r'); F(u+4,17,1,'dst@l')
    for q in (1,4):
        for r in (13,15): F(u+q,r,1,'gate_pink@a')
    for q in (2,3): F.hang(u+q,17,2,'lever'); F.hang(u+q,10,2,'lever_low')
    pilaster(F,u)
def side(F,u,pil=False):
    """plainer bay of the side and rear walls: brick with stone courses, windows with sill and lintel only"""
    plinth(F,u,u+4); cornice(F,u,u+4); F.box(u,u+4,10,10,0,0,'diorite'); F.box(u,u+4,10,10,1,1,'half_rdior_top'); F.box(u,u+4,17,17,1,1,'half_rdior_top'); F.box(u,u+4,18,18,0,0,'bricks'); F.box(u,u+4,18,18,1,1,'half_rdior_top')
    for a,b in ((4,8),(12,16)):
        glaze(F,u+2,u+3,a,b); F.box(u+1,u+4,b+1,b+1,1,1,'dar@in' if a==4 else 'half_rdior_bottom'); F.box(u+2,u+3,a-1,a-1,1,1,'dar@in'); F(u+2,b-1,0,'half_rdior_top'); F(u+3,b-1,0,'half_rdior_top')
        for q in range(a,b+1):
            if q!=b-1: F(u+3,q,0,'hatch@l')
        for q in (1,4): F(u+q,a+2,1,'gate_pink@a')
    for q in (6,14): F(u,q,1,'half_rdior_bottom')
def narrow(F,u,dormer=False):
    """six blocks: a tall double light between two posts, stone bars left and right"""
    plinth(F,u,u+5); cornice(F,u,u+5); base(F,u,u+5)
    for q in (1,4): F.box(u+q,u+q,3,17,1,1,'post_dior'); F(u+q,10,1,'polished_diorite'); F(u+q,18,1,'half_rdior_top')
    for q in (0,5):
        for r in (4,6,8,12,14,16): F(u+q,r,1,'half_rdior_bottom')
        F(u+q,11,1,'diorite')
    for a,b in ((4,8),(12,17)):
        glaze(F,u+2,u+3,a,b)
        for q in (2,3): F(u+q,a-1,1,'half_rdior_top' if a==4 else 'dst@in'); F(u+q,b-1 if a>4 else 7,0,'half_rdior_top')
    F.box(u+2,u+3,9,9,1,1,'half_rdior_top')
    if dormer:                                                                # copper dormer with a small stone gable
        F.box(u+1,u+4,20,22,1,1,'diorite'); F.box(u+2,u+3,21,22,1,1,'gray_glass'); F(u+2,20,2,'dst@in'); F(u+3,20,2,'dst@in')
        for q in (1,4): F(u+q,21,2,'post_dior')
        for o in range(-5,3):
            F(u,22,o,'half_dprism_top') if o>0 else None; F(u+5,22,o,'half_dprism_top') if o>0 else None
            F(u,23,o,'pst@r'); F(u+5,23,o,'pst@l'); F(u+1,24,o,'pst@r'); F(u+4,24,o,'pst@l'); F(u+2,24,o,'teal_dark'); F(u+3,24,o,'teal_dark'); F(u+2,25,o,'half_cu_bottom'); F(u+3,25,o,'half_cu_bottom')
            if o<2: F(u+1,23,o,'diorite'); F(u+4,23,o,'diorite'); F(u+2,23,o,'diorite'); F(u+3,23,o,'diorite')
        F.box(u+2,u+3,21,22,0,0,'black_concrete')
        F(u,22,2,'cuh@in'); F(u+5,22,2,'cuh@in'); F(u+1,23,2,'cuh@in'); F(u+4,23,2,'cuh@in')
        F(u+2,23,2,'gate_teal@a'); F(u+3,23,2,'gate_teal@a')
def pier(F,u,w=3,p=1,window=False,pin=True):
    """corner pier: brick with stone bars, projecting p blocks, a slate pinnacle on top"""
    F.box(u,u+w-1,2,17,0,p,'bricks'); F.box(u,u+w-1,0,1,1,p+1,'cobble'); F.box(u,u+w-1,2,2,p+1,p+1,'half_stone_bottom'); m=u+w//2
    for r in (4,6,8,12,14,16): F.box(u,u+w-1,r,r,p+1,p+1,'half_rdior_top')
    F.box(u,u+w-1,10,10,0,p+1,'polished_diorite'); F.box(u,u+w-1,3,3,p+1,p+1,'half_rdior_bottom')
    for r in (12,): F(m,r,p+1,None); F(m,r-1,p+1,None)
    F.box(u,u+w-1,18,20,0,p,'diorite'); F.box(u,u+w-1,18,18,p+1,p+1,'half_rdior_bottom'); F(m,19,p+1,'dar@in'); F(m,18,p+1,'diorite'); F(m,17,p+1,'hatch@in')
    for q in (u,u+w-1): F(q,19,p+1,'gate_dark@p')
    for q in (u,u+w-1): F.hang(q,17,p+1,'lever'); F.hang(q,10,p+2,'knob')
    if window: F(m,5,p,None); F.box(m,m,5,8,p,p,None); F.box(m,m,5,8,p-1,p-1,'gray_glass'); F(m,6,p+1,None); F(m,8,p+1,'half_rdior_top')
    F.box(u-1,u+w,20,20,p+1,p+1,'half_dprism_top')
    for q in range(u-1,u+w+1): F(q,20,p+2,'gate_teal@a')
    F.box(u,u+w-1,21,21,p+1,p+1,'half_cu_bottom')
    if pin:
        a=p-1; k='deepslate_bricks'                                            # square block, broken shoulders, slim tip
        F.box(u,u+w-1,21,23,a,p+1,k); F.box(u,u+w-1,21,24,a-1,a-1,k); F(m,22,p+1,'gray_glass'); F(m,23,p+2,'plate_dark'); F(u,22,p+2,'hatch@in'); F(u+w-1,22,p+2,'hatch@in')
        F.box(u,u+w-1,24,24,a,a,'tst@out'); F.box(u,u+w-1,24,24,p+1,p+1,'tst@in'); F(u,24,p,'tst@r'); F(u+w-1,24,p,'tst@l'); F.box(m,m,24,28,p,p,k)
        F(m,25,p+1,'tst@in'); F(m,25,a,'tst@out'); F(m-1,25,p,'tst@r'); F(m+1,25,p,'tst@l'); F(m,26,p+1,'post_dark'); F(m-1,26,p,'post_dark'); F(m+1,26,p,'post_dark'); F(m,29,p,'post_dark'); F(m,30,p,'post_dark'); F(m,31,p,'rod_cu')
        for q in (u,u+w-1): F.hang(q,23,p+2,'lever'); F.hang(q,21,p+2,'knob')
def blind(F,u0,u1):
    plinth(F,u0,u1); cornice(F,u0,u1); base(F,u0,u1)
    for r in (4,7,13,16): F.box(u0,u1,r,r,1,1,'half_rdior_bottom')
def octa(a,s): d=np.abs(np.stack(np.meshgrid(np.arange(X)-CX,np.arange(Z)-CZ,indexing='ij'))); return (d.max(0)<=a)&(d.sum(0)<=s)
OC=octa(6,8)
def shell():
    G[:,0]=ID['grass_block']; G[3:X-3,0,3:Z-3]=ID['polished_andesite']; G[3:X-3,0,Z-4]=G[3:X-3,0,3]=ID['smooth_stone']; G[3,0,3:Z-3]=G[X-4,0,3:Z-3]=ID['smooth_stone']
    m=np.zeros((X,Z),bool); m[X0:X1+1,Z0:ZF+1]=True; m[:XU-4,ZF-9:]=False; m|=OC; inn=np.pad(m,1); inn=(inn[2:,1:-1]&inn[:-2,1:-1]&inn[1:-1,2:]&inn[1:-1,:-2]&inn[2:,2:]&inn[:-2,:-2]&inn[2:,:-2]&inn[:-2,2:])&m
    in2=np.pad(inn,1); in2=in2[2:,1:-1]&in2[:-2,1:-1]&in2[1:-1,2:]&in2[1:-1,:-2]&in2[2:,2:]&in2[:-2,:-2]&in2[2:,:-2]&in2[:-2,2:]
    for y in range(1,22): G[:,y][m&~inn]=ID['bricks' if y>2 else 'cobble']; G[:,y][inn&~in2]=ID['calcite']
    G[:,1][in2]=ID['cobble']; G[:,2][in2]=ID['spruce_planks']; G[:,11][in2]=ID['spruce_planks']; G[:,20][in2]=ID['calcite']
    return m,in2
def roof(m):
    q=np.full((X,Z),-1); tst=[ID[f'tst{i}'] for i in range(4)]
    for x in range(X0,X1+1):
        for z in range(Z0,ZF+1):
            if not m[x,z] or OC[x,z]: continue
            ds=((x-X0,0),(X1-x,1),(z-Z0,2),(ZF-z,3)); s=sorted(ds); d,i=s[0]; tie=s[1][0]==d               # nearest eave: its stairs climb away from it
            if d<=5: put(x,22+d,z,'deepslate_tiles' if tie else f'tst{i}'); h=22+d
            elif d<=10: put(x,27,z,'deepslate_tiles'); put(x,28,z,'half_cu_bottom' if d==6 else 'half_tile_bottom'); h=27
            elif d<=16: h=27-(d-11); put(x,h,z,'deepslate_tiles' if tie else f'tst{i^1}')
            else:
                e=d-17
                if e==0: G[x,12:26,z]=ID['bricks']; G[x,25,z]=ID['diorite']; h=25; put(x,26,z,'half_cu_bottom')
                else: h=min(25+e,31); put(x,h,z,'deepslate_tiles' if tie or e>=6 else f'tst{i}'); (put(x,h+1,z,'half_cu_bottom' if e==6 else 'half_tile_bottom') if e>=6 else None)
            q[x,z]=h
            if d<17 and (x==XU-4 and z>ZF-9 or z==ZF-9 and x<XU-4 or x==XU-4 and z>ZF-10): G[x,22:h,z]=ID['deepslate_tiles']
    for x in range(X0+17,X1-16):                                                                   # clerestory of the lecture theatre
        for z in (Z0+17,ZF-17):
            if (x-X0)%4 in(1,2) and X0+18<x<X1-18: G[x,23:25,z]=ID['gray_glass']
    for z in range(Z0+17,ZF-16):
        for x in (X0+17,X1-17):
            if (z-Z0)%4 in(1,2) and Z0+18<z<ZF-18: G[x,23:25,z]=ID['gray_glass']
def dormer(F,u):
    for o in (-1,-2,-3,-4,-5):
        for r in (23,24): F(u-1,r,o,'deepslate_bricks'); F(u+2,r,o,'deepslate_bricks')
        F(u-1,25,o,'tst@r'); F(u+2,25,o,'tst@l'); F(u,25,o,'deepslate_tiles'); F(u+1,25,o,'deepslate_tiles')
        if o>-5: F(u,26,o,'half_tile_bottom'); F(u+1,26,o,'half_tile_bottom')
    F(u-1,22,-1,'deepslate_tiles'); F(u+2,22,-1,'deepslate_tiles')
    for q in (0,1): F(u+q,22,-1,'deepslate_tiles'); F(u+q,23,0,'half_cu_bottom'); F.hang(u+q,25,0,'lever'); [F(u+q,r,-1,'gray_glass') or F(u+q,r,-2,'black_concrete') for r in (23,24)]
def ring(a,s,r,k,b=None):
    m=octa(a,s)&~(octa(a-1,s-2 if s>4 else s-1) if b is None else b)
    for x,z in np.argwhere(m):
        if x<=XU-4 and z>=ZF-10 or r>21: put(x,r+1,z,k)
def corner():
    """octagon at the street corner with the dome"""
    R1=octa(7,10)&~OC
    out=lambda x,z: x<=XU-5 and z>=ZF-9 and not (x>XU-5)
    def rim(r,k):
        for x,z in np.argwhere(R1):
            if out(x,z): put(x,r+1,z,k)
    for r in (0,1): rim(r,'cobble')
    rim(2,'half_stone_bottom'); rim(3,'half_rdior_top'); rim(9,'half_rdior_top'); rim(10,'polished_diorite'); rim(11,'post_dior'); rim(12,'half_stone_bottom'); rim(18,'half_rdior_bottom'); rim(19,'half_rdior_top'); rim(20,'teal_dark'); rim(21,'half_cu_bottom'); [put(CX+x,22,CZ+z,'coral') for x,z in ((-7,-2),(-7,2),(-6,3),(-3,6),(-2,7),(2,7),(-7,0),(0,7),(-5,5))]
    for x,z in np.argwhere(OC&~octa(5,7)):
        dx,dz=x-CX,z-CZ
        if not out(x,z): continue
        for r in (9,10,11,18,19,20): put(x,r+1,z,'diorite')
        edge=abs(dx)==6 and abs(dz)==2 or abs(dz)==6 and abs(dx)==2; mid=abs(dx)==6 and abs(dz)<=1 or abs(dz)==6 and abs(dx)<=1 or abs(dx) in(3,4,5) and abs(dz) in(3,4,5)
        if edge:
            for r in range(2,18): put(x,r+1,z,'bricks')
            for r in (3,5,7,13,15,17): put(x,r+1,z,'diorite')
        if mid:
            for r in [*range(4,9),*range(12,18)]: put(x,r+1,z,'gray_glass')
    for x,z in np.argwhere(octa(5,7)&~octa(4,6)):                                                       # nothing behind the lights
        if x<=XU-5 and z>=ZF-8:
            for r in [*range(2,9),*range(11,18)]: put(x,r+1,z,None)
    for F,s in ((Face('S',CX,CZ+6),1),(Face('W',CX-6,CZ),-1)):
        for q in (-2,2):
            F.box(q,q,12,17,1,1,'post_dior'); F.box(q,q,3,8,1,1,'post_dior')
            for r in (13,15): F(q,r,1,'gate_pink@a')
        for q in (-1,1): F(q,17,1,'dar@l' if q<0 else 'dar@r'); F.box(q,q,12,16,0,0,'gray_glass')
        F(0,17,1,'half_rdior_top'); F(0,18,1,'diorite'); F(0,15,1,'half_rdior_bottom'); F(-1,15,1,'half_rdior_bottom'); F(1,15,1,'half_rdior_bottom')
        for q in range(-3,4): F(q,20,2,'gate_teal@a'); F(q,19,1,'gate_dark@p')
        F.hang(0,18,2,'lever'); F.hang(0,17,2,'lever'); [F.hang(q,10,2,'lever_low' if q%2 else 'knob') for q in range(-3,4)]
        for q in (-1,0,1): F(q,7,1,'half_rdior_bottom')
    for x,z,k in ((-5,4,0),(-4,5,0)):                                                                   # the slanting side: a stone bar across its light
        for r in (7,15): put(CX+x,r+1,CZ+z,'half_rdior_bottom')
    F=Face('S',CX,CZ+6)                                                                                 # door with a pediment, three steps
    F.box(-3,3,0,8,1,1,None); F.box(-3,3,0,1,1,1,'cobble'); F.box(-1,1,2,6,0,0,None); F(0,2,0,None); F.box(-1,1,1,1,-1,0,'polished_diorite'); F.box(-1,1,1,1,1,1,'polished_diorite'); F.box(-1,1,0,0,1,2,'polished_diorite')
    for q in (-1,0,1): F(q,1,2,'dst@in'); F(q,0,3,'dst@in'); F(q,7,0,'gray_glass'); F(q,8,0,'diorite'); F(q,7,1,'half_rdior_top'); F(q,8,1,'diorite')
    for q in (-2,2): F.box(q,q,0,1,1,2,'polished_diorite'); F.box(q,q,2,6,1,1,'diorite'); F(q,7,1,'diorite'); F(q,2,2,'coral'); F.hang(q,6,2,'knob')
    F(-2,8,1,'dst@r'); F(2,8,1,'dst@l'); F.box(-2,2,7,7,2,2,'half_rdior_top'); F(0,8,2,'dst@in'); F.hang(-1,8,2,'lever'); F.hang(1,8,2,'lever')
    # ---- drum, dome, lantern
    V=lambda a,s: [(i*a,j*(s-a)) for i in(1,-1) for j in(1,-1)]+[(i*(s-a),j*a) for i in(1,-1) for j in(1,-1)]
    for r in range(21,25):
        for x,z in np.argwhere(OC): put(x,r+1,z,'deepslate_tiles')
    for i,j in V(6,8):
        for r in range(21,26): put(CX+i,r+1,CZ+j,'andesite')
    for F in (Face('S',CX,CZ+6),Face('W',CX-6,CZ),Face('N',CX,CZ-6),Face('E',CX+6,CZ)):
        F.box(-1,1,22,24,0,0,'gray_glass'); F.box(-1,1,22,24,-1,-1,'black_concrete')
        for q in (-1,0,1): F(q,25,1,'gate_teal@a'); F(q,21,1,'gate_teal@a')
        F(-2,22,1,'post_gray'); F(2,22,1,'post_gray'); F(-2,23,1,'post_gray'); F(2,23,1,'post_gray'); F(0,26,1,'half_cu_bottom')
    for i in(1,-1):
        for j in(1,-1):
            for a,b in ((5,3),(4,4),(3,5)): [put(CX+i*a,r+1,CZ+j*b,'gray_glass') for r in(22,23,24)]
            put(CX+i*5,26,CZ+j*4,'half_cu_bottom'); put(CX+i*4,26,CZ+j*5,'half_cu_bottom')
    prof=[(6,9),(6,9),(6,8),(6,8),(5,7),(5,7),(4,6),(4,5),(3,4)]
    for n,(a,s) in enumerate(prof):
        r=25+n; m=octa(a,s); up=octa(*prof[n+1]) if n<8 else np.zeros_like(m)
        for x,z in np.argwhere(m):
            dx,dz=x-CX,z-CZ; k='deepslate_tiles' if n%2 else 'deepslate_bricks'
            if not up[x,z] and n>1: k=f'tst{way(-dx,0) if abs(dx)>abs(dz) else way(0,-dz)}' if abs(dx)!=abs(dz) else 'half_tile_bottom'
            put(x,r+1,z,k)
        for i,j in V(a,s): put(CX+i,r+1,CZ+j,'andesite'); (put(CX+i,r+2,CZ+j,'coral' if n==7 else 'post_gray') if n in(3,5,7) else None)
    for x,z in np.argwhere(octa(3,4)): put(x,35,z,'half_dprism_bottom' if abs(x-CX)+abs(z-CZ)>2 else 'teal_dark')
    for i in(1,-1):
        for j in(1,-1): [put(CX+i,y,CZ+j,'post_teal') for y in range(36,40)]
    for y in range(36,40): put(CX,y,CZ,'post_teal' if y!=37 else 'sea_lantern')
    for x,z in np.argwhere(octa(2,3)): put(x,40,z,'half_dprism_bottom' if max(abs(x-CX),abs(z-CZ))==2 else 'teal_dark')
    for i,j,k in ((1,0,1),(-1,0,0),(0,1,3),(0,-1,2)): put(CX+i,41,CZ+j,f'pst{k}')
    put(CX,41,CZ,'teal_dark'); put(CX,42,CZ,'teal_dark'); [put(CX,y,CZ,'post_teal') for y in (43,44,45)]; [put(CX,y,CZ,'post_teal') for y in (46,47)]; put(CX,48,CZ,'rod_cu'); put(CX,49,CZ,'rod_cu'); put(CX,50,CZ,'rod_cu')
def turret(x,z):
    """little copper turret on the piers beside the dome (3 x 3)"""
    for i in(-1,0,1):
        for j in(-1,0,1): put(x+i,22,z+j,'diorite'); put(x+i,23,z+j,'diorite' if i==0 or j==0 else 'post_dior'); put(x+i,27,z+j,'half_dprism_bottom')
    for i in(1,-1): put(x+2*i,23,z,'gate_teal_z'); put(x,23,z+2*i,'gate_teal_x')
    for y in(24,25,26): put(x,y,z,'teal_dark'); [put(x+i,y,z+j,'post_teal') for i in(1,-1) for j in(1,-1)]
    put(x,27,z,'teal_dark'); [put(x+i,28,z+j,f'pst{k}') for i,j,k in((1,0,1),(-1,0,0),(0,1,3),(0,-1,2))]; put(x,28,z,'teal_dark'); put(x,29,z,'post_teal'); put(x,30,z,'rod_cu'); put(x,22,z+2,'lever_s'); put(x-2,22,z,'lever_w') if G[x-2,22,z]==0 else None
def entrance(F):
    """u 36..46: loggia over the canopy, stepped copper gable, pavilion roof"""
    a,b,c=36,46,41
    F.box(a,b,2,20,0,0,'quartz'); F.box(a,b,0,1,1,1,None); F.box(a,b,18,20,0,0,'diorite')
    for r,h in ((11,4),(12,4),(13,4),(14,4),(15,3),(16,2)): F.box(c-h,c+h,r,r,-3,0,None)
    for r,h in ((14,5),(15,4),(16,3),(17,2)): F(c-h,r,1,'dar@l') if r<17 else None; F(c+h,r,1,'dar@r') if r<17 else None
    for r,h in ((13,5),(15,5),(17,4),(17,2)): F(c-h,r,1,'diorite' if r%2 else 'dst@r'); F(c+h,r,1,'diorite' if r%2 else 'dst@l')
    F.box(c-1,c+1,17,17,1,1,'diorite'); F(c,16,1,'dar@in'); F(c,18,1,'dst@in')
    F.box(a,b,10,17,-4,-4,'bricks'); F.box(a+1,b-1,17,17,-3,-1,'spruce_planks'); F.box(a,a,11,17,-3,-1,'quartz'); F.box(b,b,11,17,-3,-1,'quartz')
    for q in (c-4,c-3,c+3,c+4): F.box(q,q,12,15,-4,-4,'gray_glass')
    F.box(c-1,c+1,11,14,-4,-4,None); F.box(c-1,c+1,15,15,-4,-4,'gray_glass'); F(c,16,-2,'lantern')
    for q in (c-2,c+2): F.box(q,q,11,16,-1,-1,'nether_fence')
    F.box(a+1,b-1,15,15,-1,-1,'dark_fence')
    F.box(a,b,10,10,-3,0,'spruce_planks'); F.box(a,b,10,10,0,1,'polished_diorite'); F.box(a,b,9,9,0,1,'diorite'); F.box(a,b,10,10,2,2,'half_dior_top')
    for u in range(a,b+1): F(u,11,1,'post_dior'); F(u,12,1,'half_dior_bottom'); F(u,9,2,'dar@in' if (u-a)%2==0 else 'half_rdior_top')
    F.box(c-1,c+1,10,11,2,2,'diorite'); F(c-2,10,2,'dar@r'); F(c+2,10,2,'dar@l'); F(c,12,2,'diorite'); F(c-1,12,2,'dst@r'); F(c+1,12,2,'dst@l'); F(c,13,2,'half_dior_bottom'); F(c,10,3,'dar@in'); F(c,11,3,'gate_pink@a')
    for q in (a+1,b-1): F(q,10,2,'gate_pink@a')
    F.box(a,b,8,8,0,1,'diorite')
    for q in (a+1,a+2,b-2,b-1): F(q,8,2,'gate_pink@a')
    for q in (c-2,c+2): F(q,8,2,'post_gray'); F(q,9,2,'post_gray')
    # canopy, columns, doors, steps
    F.box(a,b,7,7,1,3,'deepslate_tiles'); F.box(a,b,7,7,4,4,'half_tile_top'); F.box(a,b,8,8,3,3,'half_tile_bottom')
    F.box(a,b,1,1,-3,4,'polished_diorite'); F.box(a,b,0,0,-3,5,'polished_diorite'); F.box(a,b,2,6,-3,3,None); F.box(a,b,7,7,-3,0,'quartz'); F.box(a,a,2,6,-3,0,'bricks'); F.box(b,b,2,6,-3,0,'bricks')
    for q in (a,a+3,b-3,b): F.box(q,q,3,6,3,3,'post_dior'); F(q,2,3,'diorite'); F(q,6,3,'dar@in')
    for u in range(a,b+1): F(u,1,5,'dst@in'); F(u,0,6,'dst@in')
    F.box(a+1,b-1,2,6,-3,-3,'dark_oak_planks')
    for q in (a+2,a+3,b-3,b-2): F.box(q,q,3,5,-3,-3,'gray_glass')
    F.box(c-1,c+1,2,5,-4,-3,None); F.box(c-1,c+1,6,6,-3,-3,'gray_glass'); F(c-3,6,-1,'lantern'); F(c+3,6,-1,'lantern')
    # gable
    cornice(F,a,b,0); F.box(a,b,21,21,1,1,None)
    for r,h in ((21,5),(22,4),(23,3),(24,2),(25,1),(26,1)):
        F.box(c-h,c+h,r,r,1,1,'teal_dark')
        if r<26: F(c-h,r,1,'pst@r'); F(c+h,r,1,'pst@l'); F(c-h+(h>1),r,2,'gate_teal@a') if h>1 else None; F(c+h-(h>1),r,2,'gate_teal@a') if h>1 else None
        F.box(c-h,c+h,r,r,0,0,'deepslate_tiles')
    F.box(c,c,21,25,1,1,'gray_glass')
    for q in (c-1,c+1): F.box(q,q,21,25,2,2,'post_teal')
    F(c,26,2,'gate_teal@a'); F(c,27,1,'polished_tuff'); F(c,28,1,'half_stone_bottom'); F(c,20,2,'polished_tuff'); F(c,19,2,'dar@in')
    for q in (c-4,c-3,c+3,c+4): F(q,21,2,'gate_dark@a')
    for d,r in ((5,12),(5,14),(5,16),(4,17),(3,17),(1,18),(3,18),(3,16)):                               # carved pegs fan out around the arch
        for q in (c-d,c+d): F.hang(q,r,1,'lever'); F.hang(q,r,2,'lever')
    for d,r in ((3,22),(2,23),(2,22),(1,26)): [F.hang(q,r,2,'lever') for q in (c-d,c+d)]
    for d in (1,): [F.hang(q,r,3,'knob') for q in (c-d,c+d) for r in (10,11)]
    F.hang(c,12,3,'lever'); F.hang(c,9,3,'lever_low')
    for q in (a,b): F.hang(q,8,2,'knob'); F.hang(q,10,2,'knob')
    for u in range(c-4,c+5):                                                                           # carved screen of the loggia
        if abs(u-c)!=2: F(u,13,-1,'chain_x'); F(u,14,-1,'gate_dark@a' if abs(u-c) in(3,1) else None)
    F(c,14,-1,'lantern')
    # pavilion
    w=[(21,23,5),(24,26,4),(27,28,4)]
    for r0,r1,h in w:
        for r in range(r0,r1+1):
            for u in range(c-h,c+h+1):
                for o in range(-9 if h==5 else -8,(0 if h==5 else -1)+1):
                    e=u in(c-h,c+h) or o in((-9,0) if h==5 else(-8,-1)); F(u,r,o,('deepslate_tiles' if r%2 else 'deepslate_bricks') if e else None)
            for u in (c-h,c+h):
                for o in ((-9,0) if h==5 else (-8,-1)): F(u,r,o,'andesite')
    for o in (0,): [F(u,24,o,'tst@in') for u in range(c-4,c+5) if abs(u-c)>2]
    for o in range(-9,1): F(c-5,24,o,'tst@r'); F(c+5,24,o,'tst@l')
    for u in range(c-3,c+4): F(u,28,-1,'post_gray')
    F.box(c-3,c+3,28,28,-2,-2,'deepslate_tiles'); F.box(c-5,c+5,29,29,-9,0,'half_dprism_bottom'); F.box(c-4,c+4,29,29,-8,-1,'teal_dark')
    for u in range(c-4,c+5): F(u,30,-1,'gate_teal@a'); F(u,30,-8,'gate_teal@a')
    for o in range(-7,-1): F(c-4,30,o,'gate_teal@p'); F(c+4,30,o,'gate_teal@p')
    for q in (c-4,c+4):
        for o in (-8,-1): F(q,30,o,'teal_dark'); F(q,31,o,'rod_cu')
    F.box(c-1,c+1,30,30,-6,-3,'teal'); F.box(c-1,c+1,31,31,-6,-3,'half_cu_bottom'); F(c,31,-3,'coral'); F(c,31,-6,'coral'); [F(q,29,1,'gate_teal@a') for q in range(c-5,c+6)]
def tower():
    x0,z1=XU+50,ZF+2; xc,zc=x0+3,z1-3
    for x in range(x0,x0+7):
        for z in range(z1-6,z1+1):
            for r in range(0,41): put(x,r+1,z,('cobble' if r<2 else 'bricks') if x in(x0,x0+6) or z in(z1-6,z1) else None if r not in(1,10,24) else 'spruce_planks')
    for n,F in enumerate((Face('S',x0,z1),Face('E',x0+6,z1),Face('N',x0+6,z1-6),Face('W',x0,z1-6))):
        if n<2:                                                               # stone foot
            F.box(0,6,0,1,1,1,'cobble'); F.box(0,6,2,2,1,1,'polished_andesite'); F.box(0,6,2,9,0,0,'diorite'); F.box(2,4,3,8,0,0,None); F.box(2,4,3,8,-1,-1,'gray_glass')
            for r in (3,5,7): F.box(0,1,r,r,1,1,'half_rdior_top'); F.box(5,6,r,r,1,1,'half_rdior_top')
            F(1,4,1,'half_rdior_top'); F(5,4,1,'half_rdior_top'); F(1,6,1,'half_rdior_top'); F(5,6,1,'half_rdior_top')
            for r in (3,4,5,6,8): F(3,r,0,'end_rod')
            F.box(2,4,7,7,0,0,'half_rdior_top'); F.box(2,4,2,2,1,1,'dst@in'); F.box(0,6,9,9,1,1,'dar@in'); F.box(0,6,10,11,0,0,'diorite'); F.box(0,6,10,10,1,1,'polished_diorite')
            for u in range(7): F(u,11,1,'post_dior' if u%2 else 'diorite'); F(u,12,1,'half_dior_bottom')
            F.box(0,6,12,13,0,0,'quartz'); F.box(2,4,12,16,0,0,None); F.box(2,4,12,16,-1,-1,'gray_glass')
            for r in (13,14,15): F(3,r,0,'post_dior')
            F.box(1,5,17,17,1,1,'half_stone_bottom'); F(3,12,0,'gate_pink@a'); F.box(2,4,16,16,0,0,'half_rdior_top')
        for u in range(7):
            F(u,18,1,'gate_pink@a'); F(u,22,1,'plate_top')
            if u in(0,1,5,6): F(u,21,1,'gate_pink@a')
        F.box(3,3,19,21,0,0,None); F.box(3,3,19,21,-1,-1,'gray_glass'); F(2,19,1,'hatch@in'); F(2,20,1,'hatch@in'); F(4,19,1,'hatch@in'); F(4,20,1,'hatch@in')
        # oriel sill and the tall light
        F(3,24,1,'gate_pink@a'); F(2,25,1,'dar@r'); F(3,25,1,'diorite'); F(4,25,1,'dar@l'); F.box(1,5,26,27,1,1,'post_dior'); F(3,26,1,'diorite'); F.box(1,5,28,28,1,1,'half_dior_bottom'); F.box(2,4,26,27,0,0,'diorite')
        F.box(2,4,28,34,0,0,None); F.box(2,4,28,34,-1,-1,'gray_glass')
        for q in (2,4): F.box(q,q,28,34,0,0,'post_dior')
        F(3,33,0,'half_rdior_top'); F.box(1,5,35,35,1,1,'dar@in'); F.box(2,4,35,35,0,0,'diorite'); F(1,33,1,'post_dior'); F(5,33,1,'post_dior'); F(1,34,1,'post_dior'); F(5,34,1,'post_dior'); F(3,36,1,'diorite'); F(2,36,1,'dst@r'); F(4,36,1,'dst@l'); F(3,37,1,'half_rdior_bottom')
        for r in (30,33,36):
            for q in (0,6): F(q,r,1,'gate_pink@a' if r!=30 else 'plate_top')
        for q,r in ((3,26),(3,36),(3,25)): F.hang(q,r,2,'lever_low' if r<30 else 'lever')
        for q,r in ((2,37),(4,37),(1,36),(5,36),(2,24),(4,24),(1,31),(5,31)): F.hang(q,r,1,'lever')
        for q in (0,6): F.hang(q,10,2,'knob'); F.hang(q,25,1,'knob'); F.hang(q,28,1,'knob')
        for u in range(7): F(u,38,1,'gate_pink@a'); F(u,39,1,'gate_pink@p')
        F.box(-2,8,40,40,1,1,'polished_deepslate'); F.box(-2,8,40,40,2,2,'half_tile_top'); F.box(-1,7,41,41,1,1,'half_tile_bottom')
    for x in range(-3,4):
        for z in range(-3,4): put(xc+x,42,zc+z,'calcite'); (put(xc+x,43,zc+z,'fence') if max(abs(x),abs(z))==3 else None)
    for x in range(-2,3):
        for z in range(-2,3):
            m=max(abs(x),abs(z)); k=abs(x)==2 and abs(z)==2
            for r in (42,43,44,45): put(xc+x,r+1,zc+z,'post_dior' if k else 'bricks' if m==2 and abs(x)+abs(z)==3 else 'gray_glass' if m==2 and r<45 else 'diorite' if m==2 else 'lamp' if m==0 and r==44 else None)
    for x in range(-3,4):
        for z in range(-3,4): m=max(abs(x),abs(z)); put(xc+x,47,zc+z,'half_quartz_top' if m==3 else 'quartz'); (put(xc+x,48,zc+z,'nether_fence') if m==2 else None)
    for x in(-1,0,1):
        for z in(-1,0,1):
            for y in (48,49,50,51): put(xc+x,y,zc+z,'post_dior' if x and z else 'lamp' if not x and not z and y==49 else 'gray_glass' if (x or z) and y<51 else 'diorite' if y==51 else None)
    for x in range(-2,3):
        for z in range(-2,3): m=max(abs(x),abs(z)); put(xc+x,52,zc+z,'half_rdior_bottom' if m==2 else 'diorite')
    for i,j,k in ((1,0,1),(-1,0,0),(0,1,3),(0,-1,2)): put(xc+i,53,zc+j,f'tst{k}')
    [put(xc+i,53,zc+j,'post_dark') for i in(1,-1) for j in(1,-1)]; put(xc,53,zc,'deepslate_tiles'); put(xc,54,zc,'deepslate_tiles'); put(xc,55,zc,'post_dark'); put(xc,56,zc,'post_dark'); put(xc,57,zc,'rod_cu'); [put(xc+i,43,zc+j,'coral') for i in(-3,3) for j in(-3,3)]
    for y in range(1,17): put(x0+8,y,z1+1,'cobble' if y<3 else 'diorite' if y in(3,4,10,15,16) else 'post_dior')                      # free column at the corner
    put(x0+8,17,z1+1,'half_rdior_bottom')
def room(x0,x1,y0,y1,z0,z1,k): G[x0:x1+1,y0:y1+1,z0:z1+1]=ID[k] if k else 0
def interior(in2):
    """two storeys (floors y 2 and 11): lecture theatre in the middle, corridor around it, laboratories and offices outside"""
    ax0,ax1,az0,az1=X0+17,X1-17,Z0+17,ZF-17; F1,F2=3,12
    def wall(x0,x1,z0,z1,y0,y1): room(x0,x1,y0,y1,z0,z1,'calcite')
    for y0,y1 in ((3,10),(12,19)):
        wall(X0+12,X1-12,Z0+12,Z0+12,y0,y1); wall(X0+12,X1-12,ZF-12,ZF-12,y0,y1); wall(X0+12,X0+12,Z0+12,ZF-12,y0,y1); wall(X1-12,X1-12,Z0+12,ZF-12,y0,y1)
        for x in (X0+24,X0+36,X0+48): wall(x,x,Z0+2,Z0+11,y0,y1); room(x,x,y0,y0+2,Z0+9,Z0+10,None)
        for x in (XU+12,XU+34,XU+48): wall(x,x,ZF-11,ZF-2,y0,y1)
        for z in (Z0+24,Z0+33): wall(X0+2,X0+11,z,z,y0,y1); wall(X1-11,X1-2,z,z,y0,y1)
        for x in (X0+18,X0+30,X0+42,X0+54): room(x,x+1,y0,y0+2,Z0+12,Z0+12,None)
        for x in (XU+6,XU+20,XU+40): room(x,x+2,y0,y0+2,ZF-12,ZF-12,None)
        for z in (Z0+18,Z0+28,Z0+38): room(X0+12,X0+12,y0,y0+2,z,z+1,None); room(X1-12,X1-12,y0,y0+2,z,z+1,None)
    # corridors around the theatre are the cells 13..16 from the outside; lamps
    for y in (10,19):
        for x in range(X0+4,X1-3,5):
            for z in range(Z0+4,ZF-2,5):
                if in2[x,z] and not(ax0<=x<=ax1 and az0<=z<=az1) and G[x,y,z]==0: put(x,y,z,'lantern')
    # lecture theatre: stage in the west, rows climb to the upper storey in the east
    room(ax0,ax1,3,24,az0,az1,'bricks'); room(ax0+1,ax1-1,3,24,az0+1,az1-1,None); room(ax0+1,ax1-1,2,2,az0+1,az1-1,'spruce_planks')
    for x in range(ax0,ax1+1):
        for z in (az0,az1):
            if (x-X0)%4 in(1,2) and ax0+1<x<ax1-1: G[x,24:26,z]=ID['gray_glass']
    for z in range(az0,az1+1):
        for x in (ax0,ax1):
            if (z-Z0)%4 in(1,2) and az0+1<z<az1-1: G[x,24:26,z]=ID['gray_glass']
    G[ax0:ax1+1,22,az0]=G[ax0:ax1+1,22,az1]=ID['diorite']; G[ax0,22,az0:az1+1]=G[ax1,22,az0:az1+1]=ID['diorite']
    for z in (az0+1,az1-1):                                       # panelling and stone half columns along the side walls
        for x in range(ax0+1,ax1): put(x,20,z,'half_rdior_top'); G[x,3:6,z]=ID['spruce_planks']; put(x,6,z,'half_oak_bottom')
        for x in range(ax0+4,ax1-1,6): G[x,3:22,z]=ID['diorite']
    room(ax0+1,ax0+7,3,3,az0+3,az1-3,'dark_oak_planks'); zc=(az0+az1)//2; room(ax0+1,ax0+1,5,9,zc-5,zc+5,'white_concrete'); room(ax0+4,ax0+5,4,4,zc-1,zc+1,'polished_diorite')
    for z in (az0+3,az1-3): put(ax0+7,3,z,'spruce_planks')
    for n in range(1,10):                                                     # nine rows, two blocks deep
        x=ax0+12+2*n; top=2+n
        room(x,ax1-1,top,top,az0+1,az1-1,'dark_oak_planks')
        for z in range(az0+2,az1-1):
            if abs(z-zc)>1 and n<9: put(x+1,top+1,z,'chair0')
    room(ax1,ax1,12,14,zc-1,zc+1,None); room(ax1-1,ax1-1,11,11,az0+1,az1-1,'dark_oak_planks')
    for z in (az0,az1): z2=z+1 if z==az0 else z-1; room(ax0+8,ax0+9,3,5,min(z,z2),max(z,z2),None)
    for x in range(ax0+4,ax1-2,6):
        for z in (az0+3,zc,az1-3): put(x,24,z,'lantern'); put(x,25,z,'dark_oak_planks')
    # stairs in the west and east corridors, two wide
    for xs in (X0+13,X1-14):
        for n in range(9):
            z=ZF-22-n
            for x in (xs,xs+1): G[x,3:3+n,z]=ID['spruce_planks']; put(x,3+n,z,'chair3'); G[x,4+n:19 if n>3 else 11,z]=0
        for n in range(4,9): room(xs,xs+1,11,11,ZF-22-n,ZF-22-n,None if n<8 else None)
        for x in (xs,xs+1):
            for n in range(9): put(x,3+n,ZF-22-n,'chair3')
            room(x,x,11,11,ZF-22-2,ZF-22,None)
        s=xs+2 if xs<X0+20 else xs-1
        for z in range(ZF-30,ZF-22): put(s,12,z,'dark_fence')
        for q in (xs,xs+1): put(q,12,ZF-21,'dark_fence')
    # furniture
    for y in (F1,F2):
        for z in range(Z0+4,ZF-13,4):
            for x in (X0+4,X0+5,X0+6,X0+7,X1-7,X1-6,X1-5,X1-4):
                if (z-Z0) not in (24,33) and G[x,y,z]==0: put(x,y,z,'half_dior_top' if y==F1 else 'half_oak_top')
        for x in range(X0+17,X1-14,4):
            for z in (Z0+4,Z0+5,Z0+6):
                if G[x,y,z]==0: put(x,y,z,'half_dior_top')
def tree(x,z,h,s):
    for y in range(1,h): put(x,y,z,'spruce_log')
    for i in range(-3,4):
        for j in range(-3,4):
            for k in range(-2,4):
                if i*i+j*j+(k*1.25)**2<8.4+2*rnd(x+i,k,z+j,s) and 0<=x+i<X and G[x+i,h+k,z+j]==0: put(x+i,h+k,z+j,'oak_leaves' if rnd(x+i,k,z+j,3)<.75 else 'mangrove_leaves')
def medhall():
    m,in2=shell(); interior(in2); roof(m)
    S=Face('S',XU,ZF); W=Face('W',X0,Z0); N=Face('N',X1,Z0); E=Face('E',X1,ZF-5)
    narrow(S,0); [bay(S,u) for u in (6,11,16,21)]; narrow(S,27,True); blind(S,26,26); pilaster(S,26); [dormer(S,u+2) for u in (6,11,16,21)]
    pier(S,33,3,1,True); pier(S,47,3,1,True); entrance(S); tower()
    narrow(W,34); narrow(W,3); [side(W,u) for u in (9,14,19,24,29)]; pier(W,0); [dormer(W,u+2) for u in (9,14,19,24,29)]
    narrow(E,0); [side(E,u) for u in (6,11,16)]; narrow(E,24); [side(E,u) for u in (33,38)]; blind(E,43,43); blind(E,44,45); pier(E,21); pier(E,30); pier(E,46); [dormer(E,u+2) for u in (6,11,16,33,38)]
    [side(N,u) for u in range(3,68,5)]; blind(N,68,69); pier(N,0,pin=False); pier(N,70,pin=False); [dormer(N,u+2) for u in range(8,63,10)]
    pier(S,-4,4,1,False,False); pier(W,40,4,1,False,False); turret(XU-3,ZF); turret(X0,ZF-12)
    corner()
    for F,u in ((E,26),(N,35)):                                               # side doors with two steps
        F.box(u-1,u+2,2,9,1,1,None); F.box(u,u+1,2,8,-1,0,None); F.box(u-1,u+2,0,1,1,1,'polished_diorite'); F.box(u,u+1,0,1,0,0,'polished_diorite'); F.box(u,u+1,6,8,-1,-1,'gray_glass'); F.box(u-1,u-1,2,6,1,1,'diorite'); F.box(u+2,u+2,2,6,1,1,'diorite'); F.box(u-1,u+2,7,7,1,2,'half_rdior_bottom'); F.box(u-1,u+2,9,9,1,1,'half_rdior_top')
        for q in (u,u+1): F(q,1,2,'dst@in'); F(q,0,2,'polished_diorite'); F(q,1,1,'polished_diorite'); F(q,0,3,'dst@in')
    for u in (8,18,28): tree(XU+u,ZF+9,7,u)
    tree(XU+59,ZF+10,7,5)
    return G
