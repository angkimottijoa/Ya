"""Three more halls of the Mita campus, 1.5 blocks = 1 m, each in a grid of its own, drawn with the helpers of keio_library:
east()    East Hall (2000): brick and stone front to Sakurada-dori measured on a photograph, a pointed gate with stairs through the building up to the campus.
office()  Jukukan-kyoku (Sone & Chujo, 1926): brown brick, buttresses, battlements; after photographs of its front.
speech()  Mita Enzetsukan (1875): dark tiles with white joints, tiled hip-and-gable roof; estimated from descriptions, outline from map data."""
import math,numpy as np
import keio_library as K
from keio_library import Face,hole,quoin,put,W,BR
from facade import ID
def new(x,y,z): K.X,K.Y,K.Z=x,y,z; K.G=np.zeros((x,y,z),np.uint8); return K.G
def steps(F,u0,u1,r,o0,n,d,k='qst',fill='quartz'):
    """n steps from row r, going from depth o0 in direction d (-1 inwards, 1 outwards)"""
    for i in range(n):
        F.box(u0,u1,r+i,r+i,o0+d*i,o0+d*i,k+('@in' if d<0 else '@out')); 
        F.box(u0,u1,r+i+1,r+i+4,o0+d*i,o0+d*i,None)
        if i: F.box(u0,u1,r,r+i-1,o0+d*i,o0+d*i,fill)
def panel(F,u0,u1,r0,r1,o=0):
    """stone panel with a crossed relief"""
    F.box(u0,u1,r0,r1,o,o,'calcite'); 
    for u in range(u0,u1+1): F(u,r0,o+1,'half_quartz_bottom' if (u-u0)%2 else 'arch@l'); 
def merlon(F,u0,u1,r,o,step=4):
    for u in range(u0,u1+1): F(u,r,o,W if (u-u0)%step<2 else 'half_quartz_bottom')
def light(F,u0,u1,r0,r1,o=0,bars=3,point=False):
    hole(F,u0,u1,r0,r1,o)
    for r in range(r0,r1+1):
        for u in range(u0+1,u1+1): F(u,r,o-2,'hatch@l') if (r-r0)%bars!=bars-1 else None
    for q in (u0-1,u1+1):
        for r in range(r0,r1+1):
            if point or r1-r0>6: F(q,r,o,W if (r-r0)%4<2 else BR)
    F.box(u0-1,u1+1,r0-1,r0-1,o,o,W); F.box(u0-1,u1+1,r0-1,r0-1,o+1,o+1,'half_quartz_top')
    if point: F(u0,r1,o,'arch@l'); F(u1,r1,o,'arch@r'); F.box(u0-1,u1+1,r1+1,r1+1,o,o,W); F(u0-1,r1,o+1,'qst@r'); F(u1+1,r1,o+1,'qst@l'); F.box(u0,u1,r1+1,r1+1,o+1,o+1,'half_quartz_bottom')
    else: F.box(u0-1,u1+1,r1+1,r1+1,o,o,W); F.box(u0-1,u1+1,r1+1,r1+1,o+1,o+1,'half_quartz_bottom')
def east():
    WD,DP=37,45; G=new(DP+12,76,WD+8); xf=DP+4; F=Face('E',xf,WD+3); top=57; P=(13,23)                # F: street front, u from south to north, o eastwards
    B=Face('W',xf-DP+1,4); S_=Face('S',xf-DP+1,WD+3); N_=Face('N',xf,4)
    for r in range(-1,top+1):
        for Q,n in ((F,WD),(B,WD),(S_,DP),(N_,DP)): Q.box(0,n-1,r,r,0,0,BR if r>1 else 'andesite')
    FL=[0,8,16,22,28,34,41,48]
    for r in FL: F.box(1,WD-2,r-1 if r else -1,r-1 if r else -1,-DP+2,-1,'smooth_stone')
    F.box(1,WD-2,top,top,-DP+2,-1,'light_gray_concrete')
    # ---- side fields of the front
    F.box(0,WD-1,0,2,1,1,'andesite'); F.box(0,WD-1,3,3,1,1,'half_quartz_bottom'); F.box(0,WD-1,3,3,0,0,W)
    for a in (0,26):
        for u in (2,7): light(F,a+u,a+u+1,6,21,0,4); [F(a+u+j,14,0,'half_quartz_top') for j in (0,1)]
        F.box(a,a+10,24,26,0,0,W); F.box(a,a+10,23,23,1,1,'half_quartz_top'); F.box(a,a+10,27,27,1,1,'half_quartz_bottom'); F.box(a,a+10,27,27,0,0,W); panel(F,a+1,a+9,25,26)
        for u in (2,7):
            light(F,a+u,a+u+1,29,31); light(F,a+u,a+u+1,36,38); light(F,a+u,a+u+1,43,45); light(F,a+u,a+u+1,49,53,0,3,True)
            for r in (33,40,47): F.box(a+u-1,a+u+2,r,r,0,0,'calcite'); F(a+u,r,1,'arch@l'); F(a+u+1,r,1,'arch@r')
        F.box(a+5,a+5,2,19,1,1,BR); F(a+5,20,1,W); F(a+5,21,1,'qst@in'); F.box(a+5,a+5,28,50,1,1,BR); F(a+5,28,1,W); F(a+5,51,1,W); F(a+5,52,1,'qst@in')
        for u in range(a,a+11): F(u,55,0,W if u%2 else BR); F(u,55,1,'arch@in' if u%2 else None); F(u,56,0,W); F(u,56,1,W); F(u,57,0,W); F(u,57,1,'half_quartz_bottom')
        merlon(F,a,a+10,58,0)
    for u in (0,10,26,36): F.box(u,u,4,54,0,0,BR); [F(u,r,0,W) for r in range(4,55) if r%4<2]
    # ---- middle: twin windows seven storeys high under one arch
    F.box(11,25,4,56,0,1,BR)
    for u in (11,25): quoin(F,u,28,54,1)
    for d in range(-6,7):
        h=50+int(round(math.sqrt(max(6.5**2-d*d,0)))); F.box(18+d,18+d,28,h,1,1,W); s='@r' if d<0 else '@l'
        F(18+d,h,2,'qst'+s if d else W); F.box(18+d,18+d,28,h-1,2,2,'post') if abs(d)==6 else None
    for a in (14,19):
        F.box(a,a+3,29,51,0,1,None); F.box(a,a+3,29,51,-1,-1,'blue_glass' if False else 'light_blue_glass')
        for r in range(29,52):
            F(a+2,r,-2,'hatch@l') if r%3 else None
        for r in (34,41,48): F.box(a,a+3,r-1,r-1,0,0,'half_quartz_top')
        for q,s in ((a,'@l'),(a+3,'@r')): F(q,51,1,'arch'+s); F(q,50,1,'half_quartz_top')
        F.box(a+1,a+2,52,52,1,1,'half_quartz_top')
    F.box(18,18,29,50,2,2,'post'); F(18,51,2,'half_quartz_bottom')
    F.box(17,19,54,54,1,1,None); F.box(17,19,54,54,0,0,'light_blue_glass'); F(17,54,1,'arch@l'); F(19,54,1,'arch@r')
    K.gable(F,11,25,57,1,[9,8,6,5,4,3,1,0],9); F.box(16,20,60,61,1,1,W)
    for u in (17,19): F.box(u,u,60,61,1,1,None); F.box(u,u,60,61,0,0,'gray_glass')
    for u in (18,): F.box(u,u,60,61,1,1,'post'); F.box(u,u,60,61,0,0,'gray_glass')
    K.finial(F,18,68,1)
    # ---- gate: a stone slab with a pediment over a recess, pointed arch between paired columns
    F.box(12,24,0,23,-3,1,None)
    for u in (11,25): quoin(F,u,2,23,1)
    F.box(12,24,0,24,-3,-3,W); F.box(11,25,24,26,-3,4,W); F.box(11,25,24,24,5,5,'half_quartz_top'); F.box(11,25,27,27,-0,4,'half_quartz_bottom')
    for u in range(12,25): F(u,25,5,'half_stone_top' if u%2 else None) if False else None
    F.box(12,24,25,25,4,4,'calcite'); 
    for u in range(13,24,2): F(u,25,4,'light_gray_concrete')
    for d in range(-5,6): h=27+(5-abs(d))*3//5; F.box(18+d,18+d,27,h,4,4,W); F(18+d,h+1,4,('qst@r' if d<0 else 'qst@l') if d else W)
    F.box(17,19,28,29,4,4,'calcite'); F(18,29,4,'teal_dark'); F(18,28,4,'stone')
    for d in range(-4,5):
        h=13+int(round(8.5*(1-(abs(d)/5.2)**1.7))); F.box(18+d,18+d,0,h,-3,-3,None); F(18+d,h+1,-2,('qst@r' if d<0 else 'qst@l') if d else W)
        if d: F(18+d,h,-3,'arch@l' if d<0 else 'arch@r')
    for u in (12,13,23,24): F.box(u,u,0,2,-2,-1,'andesite'); F.box(u,u,3,12,-2,-2,'post'); F(u,13,-2,W); F(u,14,-2,'half_quartz_bottom')
    for u in (12,24): F(u,17,-2,'calcite'); F(u,18,-2,'half_quartz_bottom')
    # ---- passage with stairs, 16 blocks up
    F.box(P[0],P[1],0,26,-DP+1,-4,W); F.box(14,22,0,25,-DP+1,-4,None); F.box(14,22,-1,-1,-DP+1,5,'polished_andesite')
    steps(F,14,22,0,-8,8,-1); F.box(14,22,0,7,-23,-16,'quartz'); F.box(14,22,7,7,-23,-16,'polished_andesite'); steps(F,14,22,8,-24,8,-1); F.box(14,22,8,15,-DP+1,-32,'quartz'); F.box(14,22,0,7,-DP+1,-24,'quartz'); F.box(14,22,15,15,-DP+1,-32,'polished_andesite')
    for i in range(8): F.box(14,22,8,8+i-1,-24-i,-24-i,'quartz') if i else None
    for o in range(-DP+4,-4,6):
        F(14,24,o,'qst@l'); F(22,24,o,'qst@r'); F(14,25,o,W); F(22,25,o,W); F(18,25,o,'light'); F.box(13,13,2,20,o,o,'calcite'); F.box(23,23,2,20,o,o,'calcite')
    for d in range(-4,5): h=25-max(0,abs(d)-2); F(18+d,h,-DP+1,W); 
    # doors from the passage into both sides
    for u in (13,23): F.box(u,u,0,2,-6,-5,None); F.box(u,u,16,18,-37,-36,None); F.box(u,u,8,10,-19,-18,None)
    # ---- sides and rear
    for Q,n in ((S_,DP),(N_,DP),(B,WD)):
        for r in (3,24,27): Q.box(0,n-1,r,r,0,0,W); Q.box(0,n-1,r,r,1,1,'half_quartz_bottom')
        for u in range(0,n):
            Q(u,55,0,W if u%2 else BR); Q(u,55,1,'arch@in' if u%2 else None); Q(u,56,0,W); Q(u,56,1,W); Q(u,57,0,W); Q(u,57,1,'half_quartz_bottom')
        merlon(Q,0,n-1,58,0)
        for u in (0,n-1): quoin(Q,u,4,54,0)
        for u in range(4,n-4,5):
            if Q is B and 11<=u<=23: rows=((29,31),(36,38),(43,45),(50,52))
            else: rows=((5,7),(11,13),(18,20),(29,31),(36,38),(43,45),(50,52))
            for a,b in rows: light(Q,u,u+1,a,b)
    # ---- roof: slate behind the battlements, copper dormers
    for i in range(6):
        for u in range(2+i,WD-2-i):
            for o in range(-DP+3+i,-1-i):
                e=u in(2+i,WD-3-i) or o in(-DP+3+i,-2-i); s='@in' if o==-2-i else '@out' if o==-DP+3+i else '@r' if u==2+i else '@l'
                if e: F(u,58+i,o,'tst'+s)
                elif i==5: F(u,63,o,'deepslate_tiles')
    for u in (6,30): F.box(u-1,u+1,58,60,-3,-2,'teal_dark'); F(u,59,-2,'gray_glass'); F(u,60,-2,'gray_glass'); F(u-1,61,-2,'pst0' if False else 'half_dprism_bottom'); F(u+1,61,-2,'half_dprism_bottom'); F(u,61,-2,'teal_dark'); F(u,62,-2,'half_dprism_bottom'); F(u,62,-3,'half_dprism_bottom'); F(u,63,-2,'rod_cu')
    # ---- stairs between the storeys, in the south part and, above the passage, further west
    for i,(a,b) in enumerate(zip(FL,FL[1:])):
        n=b-a; o=-22 if i%2 else -20-n; u=2 if i%2 else 5; F.box(u,u+1,b-1,b-1,min(o,o-(n-1) if i%2 else o),max(o,o+(n-1) if not i%2 else o),None)
        for j in range(n):
            oo=o-j if i%2 else o+j; F.box(u,u+1,a+j,a+j,oo,oo,'qst@in' if i%2 else 'qst@out')
            if j: F.box(u,u+1,a+j-1,a+j-1,oo,oo,'quartz')
    for r in FL:
        for o in range(-DP+6,-5,8):
            for u in ((4,32) if r<28 else (8,18,28)): F(u,r+4,o,'light') if K.G[F.x+o,r+5,F.z-u]==0 else None
    for u in (12,24): F.box(u,u,28,54,-DP+3,-4,'quartz'); [F.box(u,u,r,r+2,-28,-27,None) for r in FL if r>=28]
    return K.G,(xf-DP+1,4)
def office():
    WD,DP=52,25; G=new(DP+12,42,WD+6); xf=DP+3; F=Face('E',xf,WD+2); D='brown_terracotta'; B=Face('W',xf-DP+1,3); S_=Face('S',xf-DP+1,WD+2); N_=Face('N',xf,3); D='mud_bricks'
    def but(Q,u,top):
        Q.box(u,u,0,top,1,1,D); Q.box(u,u,0,11,2,2,D); Q(u,12,2,'qst@in'); Q(u,11,2,W); Q(u,19,1,W); Q(u,top,1,W); Q(u,top+1,1,'qst@in'); Q.box(u,u,top,top+1,0,0,D); Q(u,top+2,0,W); Q(u,top+3,0,'half_quartz_bottom')
    for Q,n in ((F,WD),(B,WD),(S_,DP),(N_,DP)):
        Q.box(0,n-1,-1,26,0,0,D); Q.box(0,n-1,0,1,0,0,'calcite'); Q.box(0,n-1,2,2,1,1,'half_quartz_bottom'); Q.box(0,n-1,0,1,1,1,'calcite')
        for u in range(n): Q(u,10,0,W if u%2 else 'calcite'); Q(u,11,0,W); Q(u,11,1,'half_quartz_bottom') if u%2 else None; Q(u,26,1,'half_quartz_top')
        for u in range(n): Q(u,27,0,W if u%5<3 else None); Q(u,28,0,'half_quartz_bottom' if u%5<3 else None)
        w=[3,7,13,17,33,37,43,47] if n==WD else [4,8,14,18]
        if Q is B: w+=[23,27]
        for u in w:
            hole(Q,u,u+1,4,7); Q.box(u,u+1,3,3,0,0,W); Q.box(u-1,u+2,8,8,0,0,W); [Q(u+1,r,-2,'hatch@l') for r in (4,5,7)]
            hole(Q,u,u+1,13,17); [Q(u+1,r,-2,'hatch@l') for r in (13,14,16)]; Q(u,17,0,'arch@l'); Q(u+1,17,0,'arch@r'); Q.box(u-1,u+2,18,18,0,0,W); Q(u-1,17,0,W); Q(u+2,17,0,W); Q.box(u,u+1,12,12,0,0,W); Q(u,18,1,'half_quartz_bottom'); Q(u+1,18,1,'half_quartz_bottom')
            hole(Q,u,u+1,20,24); Q(u,23,0,'half_quartz_top'); Q(u+1,23,0,'half_quartz_top'); [Q(u+1,r,-2,'hatch@l') for r in (20,21,24)]; Q.box(u,u+1,19,19,0,0,W); Q.box(u-1,u+2,25,25,0,0,W); 
        for u in ([0,10,20,31,41,51] if n==WD else [0,11,24]): but(Q,u,28)
    F.box(21,30,2,31,1,1,D); F.box(21,30,26,31,0,0,D)
    for u in range(21,31): h=31+(min(u-21,30-u)//2); F.box(u,u,30,h,1,1,W if u%2 else D); F(u,h+1,1,W); F(u,h+2,1,'half_quartz_bottom')
    for d in range(-5,5): e=abs(d+.5); h=23+int(round(math.sqrt(max(5.1**2-e*e,0)))); F.box(26+d,26+d,17,h,1,1,W); F(26+d,h,2,'qst@r' if d<0 else 'qst@l')
    for a in (22,27): hole(F,a,a+2,18,24,1); F.box(a,a+2,18,24,0,0,'gray_glass'); F(a,24,1,'arch@l'); F(a+2,24,1,'arch@r'); [F(a+1,r,-1,'hatch@l') for r in (18,19,21,22)]; F.box(a,a+2,20,20,1,1,'half_quartz_top')
    F.box(25,26,18,23,2,2,'post'); F.box(25,26,26,26,2,2,'half_quartz_top'); F.box(25,26,26,27,1,1,'calcite'); F(25,27,2,'cuh_e' if False else None)
    for a in (22,25,28): hole(F,a,a+1,13,15,1); F.box(a,a+1,13,15,0,0,'gray_glass')
    F.box(21,30,0,10,2,3,W); F.box(21,30,11,11,2,3,'half_quartz_bottom'); F.box(20,31,10,10,4,4,'half_quartz_top')
    for d in range(-3,3): e=abs(d+.5); h=5+int(round(3-e*.7)); F.box(26+d,26+d,0,h,1,3,None); F.box(26+d,26+d,0,min(h,4),0,0,None); F(26+d,h+1,4,'qst@r' if d<0 else 'qst@l'); 
    F.box(23,28,5,8,0,0,'black_glass')
    for u in (22,29): F(u,5,4,'lantern'); F(u,6,4,'dark_fence')
    F.box(23,28,-1,-1,0,4,'polished_andesite'); K.finial(F,25,34,1)
    for r in (0,9,18): F.box(1,WD-2,r-1 if r else -1,r-1 if r else -1,-DP+2,-1,'spruce_planks')
    F.box(1,WD-2,26,26,-DP+2,-1,'light_gray_concrete')
    F.box(23,28,0,8,-14,-1,None); F.box(23,28,17,17,-13,-6,None)
    for u in (20,31): F.box(u,u,0,7,-DP+2,-1,'quartz'); F.box(u,u,9,16,-DP+2,-1,'quartz'); F.box(u,u,18,25,-DP+2,-1,'quartz'); [F.box(u,u,r,r+2,-4,-3,None) for r in (0,9,18)]
    for i,(a,b) in enumerate(((0,9),(9,18))):                                                # stair hall in the middle
        u=22 if i==0 else 28; F.box(u,u+1,b-1,b-1,-20,-12,None)
        for j in range(9):
            F.box(u,u+1,a+j,a+j,-12-j if i==0 else -20+j,-12-j if i==0 else -20+j,'qst@in' if i==0 else 'qst@out')
            if j: F.box(u,u+1,a+j-1,a+j-1,-12-j if i==0 else -20+j,-12-j if i==0 else -20+j,'quartz')
    for r in (0,9,18):
        for u in (5,14,37,46):
            for o in (-6,-18): F(u,r+6,o,'light')
        F(26,r+6,-4,'light')
        for u in (4,8,14,36,40,46): F(u,r,-8,'half_spruce_top'); F(u+1,r,-8,'half_spruce_top')
    return K.G,(xf-DP+1,3)
def speech():
    L_,D_=33,16; G=new(L_+10,30,D_+8); F=Face('S',4,D_+3); N=Face('N',L_+3,4); Ws=Face('W',4,4); E=Face('E',L_+3,D_+3); T='deepslate_tiles'
    for Q,n in ((F,L_),(N,L_),(Ws,D_),(E,D_)):
        for u in range(n):
            for r in range(-1,14): Q(u,r,0,'andesite' if r<1 else W if r%4==3 or u in(0,n-1) else T)              # white joints on dark tiles
            Q(u,1,1,'half_stone_bottom'); Q(u,7,0,W); Q(u,7,1,'half_quartz_bottom'); Q(u,13,0,W)
        for u in range(3 if n==L_ else 2,n-3,5):
            for a in (3,9):
                hole(Q,u,u+1,a,a+2); 
                Q.box(u-1,u-1,a,a+2,0,0,W); Q.box(u+2,u+2,a,a+2,0,0,W); Q.box(u,u+1,a-1,a-1,0,0,W); Q.box(u,u+1,a+3,a+3,0,0,W); Q(u,a+3,1,'half_tile_bottom'); Q(u+1,a+3,1,'half_tile_bottom'); [Q(u+1,r,-2,'hatch@l') for r in (a,a+2)]
    F.box(1,L_-2,-1,-1,-D_+2,-1,'spruce_planks')
    for i in range(10):                                                                              # hip below, gable above
        g=min(i,3)
        for u in range(-2+g,L_+2-g):
            F(u,14+i,2-i,'tst@in'); N(L_-1-u,14+i,2-i,'tst@in')
            if i: F(u,13+i,2-i,T); N(L_-1-u,13+i,2-i,T)
        for o in range(-D_-1+i,2-i+1):
            if i<3 and o not in(-D_-1+i,2-i): F(-2+i,14+i,o,'tst@r'); F(L_+1-i,14+i,o,'tst@l'); 
            if i<3 and i: F(-2+i,13+i,o,T); F(L_+1-i,13+i,o,T)
            if i>=3 and o not in(-D_-1+i,2-i): F(3,14+i,o,W); F(L_-4,14+i,o,W)
    F.box(0,L_-1,14,14,-D_+1,0,'smooth_stone'); F.box(1,L_-2,14,14,-D_+2,-1,None)
    F.box(1,L_-2,24,24,-8,-7,'half_tile_bottom')
    for u in (1,L_-2): F.box(u,u,24,24,-8,-7,T); F.box(u,u,25,25,-8,-7,'half_tile_bottom')
    # porch at the east end
    E.box(4,11,0,6,1,3,None); 
    for u in (4,11): E.box(u,u,0,5,3,3,'post'); E.box(u,u,0,5,1,1,W)
    for o in (1,2,3,4):
        for i in range(5): E(3+i,6+i,o,'tst@r'); E(12-i,6+i,o,'tst@l'); (E(3+i,5+i,o,T),E(12-i,5+i,o,T)) if i else None
    for i in range(1,5): E.box(3+i+1,12-i-1,5+i,5+i,3,3,W) if 3+i+1<=12-i-1 else None
    E.box(4,11,-1,-1,1,4,'smooth_stone'); E.box(6,9,0,4,0,0,None); E.box(6,9,5,5,0,0,'half_spruce_top')
    # the hall: benches before a stage, a gallery on three sides
    F.box(1,6,0,0,-D_+2,-1,'spruce_planks'); F(4,1,-7,'dark_oak_planks'); F(4,1,-8,'dark_oak_planks')
    for u in range(10,26,3):
        for o in range(-D_+3,-1): 
            if o not in(-7,-8): F(u,0,o,'half_oak_bottom')
    for u in range(1,L_-1):
        for o in range(-D_+2,0):
            if (o>-4 or o<-D_+5 or u>27) and u>6: F(u,6,o,'spruce_planks'); 
            if u>6 and ((o in(-4,-D_+5) and u<=27) or (u==27 and -D_+5<=o<=-4)): F(u,7,o,'dark_fence'); F.box(u,u,0,5,o,o,'post_dark') if u%6==3 else None
    for j in range(7):
        F.box(20+j,20+j,j+1,j+4,-3,-2,None); F.box(20+j,20+j,j,j,-3,-2,'qst@r')
        if j: F.box(20+j,20+j,0,j-1,-3,-2,'quartz')
    F.box(17,19,0,2,-3,-2,None)
    for u in (8,16,24): F(u,12,-7,'lantern'); F(u,13,-7,'dark_fence'); F(u,14,-7,'dark_oak_planks')
    return K.G,(4,4)
