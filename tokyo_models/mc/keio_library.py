"""Keio University Old Library, Mita (Sone & Chujo, 1912), 1.5 blocks = 1 m: red brick and granite, main front to the south.
Front measured on a photograph (23.6 px to the block), outline from PLATEAU open data; sides, rear and rooms are estimated apart from the great stair with its stained glass.
Rows: r = blocks above the pavement (y = r + 1); u to the right along a front, o out of its wall plane."""
import math,numpy as np
from facade import ID,rnd
X,Y,Z=66,46,54; G=np.zeros((X,Y,Z),np.uint8); U0,ZF=3,43                        # ZF: wall plane of the main front
W,V='quartz','quartz'; BR='bricks'
def put(x,y,z,k):
    if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
DIR={'S':(1,0,0,1),'N':(-1,0,0,-1),'W':(0,1,-1,0),'E':(0,-1,1,0)}
way=lambda dx,dz: 0 if dx>0 else 1 if dx<0 else 2 if dz>0 else 3
class Face:
    def __init__(s,side,x,z): s.x,s.z=x,z; s.a,s.b,s.c,s.d=DIR[side]
    def __call__(s,u,r,o,k):
        if k and '@' in k:
            n,w=k.split('@'); v={'in':(-s.c,-s.d),'out':(s.c,s.d),'l':(-s.a,-s.b),'r':(s.a,s.b)}[w]; k='hatch_'+'ewsn'[way(-v[0],-v[1])] if n=='hatch' else n+str(way(*v))
        put(s.x+s.a*u+s.c*o,r+1,s.z+s.b*u+s.d*o,k)
    def box(s,u0,u1,r0,r1,o0,o1,k):
        for u in range(u0,u1+1):
            for r in range(r0,r1+1):
                for o in range(o0,o1+1): s(u,r,o,k)
def hole(F,u0,u1,r0,r1,o=0,k='gray_glass'): F.box(u0,u1,r0,r1,o,o,None); F.box(u0,u1,r0,r1,o-1,o-1,k)
def quoin(F,u,r0,r1,o,d=0):
    for r in range(r0,r1+1): F(u,r,o,W if (r+d)%2 else BR)
def window2(F,u,arch,o=0,r0=None):
    """two lights in a stone frame with toothed edges: cross window below, pointed arch above"""
    a,b=(9,14) if arch else (3,6); hole(F,u,u+1,a,b,o)
    for q in (-1,2): quoin(F,u+q,a,b,o,arch)
    for r in range(a,b+1): F(u+1,r,o-2,'hatch@l') if r%3 else None
    F.box(u-1,u+2,a-1,a-1,o,o,W); F(u,a-1,o+1,'arch@in'); F(u+1,a-1,o+1,'arch@in')
    if not arch: F(u,5,o,'half_quartz_top'); F(u+1,5,o,'half_quartz_top'); F.box(u-1,u+2,7,7,o,o,W); F.box(u-1,u+2,7,7,o+1,o+1,'half_quartz_top')
    else:
        F(u,14,o,'arch@l'); F(u+1,14,o,'arch@r'); F(u,12,o,'half_quartz_top'); F(u+1,12,o,'half_quartz_top'); F(u-1,14,o,W); F(u+2,14,o,W); F.box(u-1,u+2,15,15,o,o,W)
        F(u-1,14,o+1,'qst@r'); F(u+2,14,o+1,'qst@l'); F(u,15,o+1,'qst@r'); F(u+1,15,o+1,'qst@l'); F(u-1,13,o+1,'half_quartz_top'); F(u+2,13,o+1,'half_quartz_top')
def base(F,u0,u1,o=0):
    F.box(u0,u1,0,1,o,o,W); F.box(u0,u1,0,0,o+1,o+1,'cobble'); F.box(u0,u1,1,1,o+1,o+1,'andesite'); F.box(u0,u1,2,2,o+1,o+1,'half_quartz_bottom')
def buttress(F,u,o,top=16):
    """brick pier with weathered granite caps"""
    F.box(u,u,2,top,o,o,BR); F.box(u,u,2,6,o+1,o+1,BR); F(u,7,o+1,'qst@in'); F(u,6,o+1,W); F(u,9,o,W); F(u,top,o,W); F(u,top+1,o,'qst@in')
def cornice(F,u0,u1,o=0):
    F.box(u0,u1,8,8,o,o,W); 
    for u in range(u0,u1+1): F(u,8,o+1,'half_quartz_top' if u%2 else 'arch@in')
    for u in range(u0,u1+1): F(u,16,o,W if u%2 else BR); F(u,16,o+1,'arch@in' if u%2 else None); F(u,17,o,W); F(u,17,o+1,W); F(u,18,o,W); F(u,18,o+1,'half_dprism_bottom'); F(u,18,o+2,'half_quartz_bottom'); F(u,17,o+2,'half_quartz_top')
def finial(F,u,r,o): F(u,r,o,'post'); F(u,r+1,o,'post_teal'); F(u,r+2,o,'rod_cu')
def gable(F,u0,u1,r0,o,prof,back):
    """pointed brick gable with granite coping; prof[d] = height over the foot at distance d from the middle"""
    c=(u0+u1)/2
    for u in range(u0,u1+1):
        d=int(abs(u-c)); h=r0+prof[d]; F.box(u,u,r0,h-1,o,o,BR); F(u,h,o,W); s='@r' if u<c else '@l' if u>c else ''
        F(u,h+1,o,'qst'+s if s else W); F(u,h,o+1,'qst'+s if s else W); 
        if d+1<len(prof) and prof[d]-prof[d+1]>1: F(u,h-1,o,W); F(u,h-1,o+1,'half_quartz_top')
        for q in range(1,back+1):
            F(u,h,o-q,'tst'+s if s else 'deepslate_tiles'); 
            for r in range(max(h-2,r0),h): F(u,r,o-q,'deepslate_tiles')
    for u in (u0,u1): F.box(u,u,r0-1,r0,o+1,o+1,W); F(u,r0+1,o+1,'half_quartz_bottom')
def library():
    S=Face('S',U0,ZF); D=36
    # ---- body: book stack 0..16, main part 17..57
    for u0,u1,f,b in ((0,16,2,-24),(17,57,0,-D+1)):
        S.box(u0,u1,-1,-1,b,f,V)
        for r in range(0,18):
            S.box(u0,u1,r,r,f,f,BR); S.box(u0,u1,r,r,b,b,BR)
            for o in range(b,f+1): S(u0,r,o,BR); S(u1,r,o,BR)
    # ---- book stack: a grid of small windows between granite ribs, three pointed arches, a rose
    o=2; base(S,0,16,o); S.box(1,15,2,18,o,o,V)
    for u in range(2,15,2):
        for r in (2,6,10,14): hole(S,u,u,r,r+1,o); S(u,r+3,o,BR); S(u,r+2,o+1,'half_quartz_bottom')
        hole(S,u,u,18,18,o); S(u,19,o,V)
    for u in range(1,16,2):
        for r in (4,8,12,16): S(u,r,o+1,'half_quartz_bottom')
        S(u,19,o,V)
    S.box(0,16,20,20,o,o,BR)
    prof=[8,7,6,5,4,3,2,1,0]; gable(S,0,16,20,o,prof,26)
    for c,w in ((3,2),(8,3),(13,2)):
        for d in range(-w,w+1):
            h=19+(w-abs(d)); S.box(c+d,c+d,19,h,o,o,V); S(c+d,h+1,o+1,'qst@r' if d<0 else 'qst@l' if d>0 else W); S(c+d,h,o+1,'half_quartz_top' if d else W)
    for a in range(-2,3):
        for b in range(-2,3):
            if abs(a)+abs(b)<4: S(8+a,25+b-0,o,W if max(abs(a),abs(b))==2 else 'calcite')
    S(8,25,o,'black_concrete')
    for a,b in ((-1,1),(1,1),(-1,-1),(1,-1)): S(8+a,25+b,o,'stone')
    for u in (0,16): buttress(S,u,o+1,18); quoin(S,u,2,19,o)
    finial(S,8,30,o)
    # ---- main part: two tall storeys, porch gable in the middle
    base(S,17,45); 
    for u in (18,23,38,43): window2(S,u,False); window2(S,u,True)
    cornice(S,17,25); cornice(S,37,45)
    for u in (21,41): buttress(S,u,1,15)
    for i in range(6):                                                                          # slate roof, rising to a flat ridge
        S.box(17,57,18+i,18+i,-i,-i,'tst@in'); S.box(17,57,18+i,18+i,-D+1+i,-D+1+i,'tst@out'); 
        for u in range(17,58): 
            if i: S(u,17+i,-i,'deepslate_tiles'); S(u,17+i,-D+1+i,'deepslate_tiles')
        for q in range(-D+1+i,-i+1): S(57-i,18+i,q,'tst@l'); 
        if i: 
            for q in range(-D+1+i,-i+1): S(57-i,17+i,q,'deepslate_tiles')
    S.box(17,52,23,23,-D+7,-6,'deepslate_tiles'); 
    for u in range(17,53): S(u,24,-6,'half_dprism_bottom'); S(u,24,-D+7,'half_dprism_bottom')
    for u in (21,41):                                                                           # little copper dormers
        for q in (-1,1): S.box(u+q,u+q,19,20,-1,-1,'teal_dark'); S.box(u+q,u+q,19,20,-3,-2,'deepslate_tiles')
        S.box(u,u,19,20,-1,-1,'gray_glass'); S(u,21,-1,'teal_dark'); S(u-1,21,-1,'pst0'); S(u+1,21,-1,'pst1'); S(u,22,-1,'half_dprism_bottom'); S(u-1,21,-2,'pst0'); S(u+1,21,-2,'pst1'); S(u,21,-2,'teal_dark'); S(u,22,-2,'half_dprism_bottom'); S(u,23,-1,'rod_cu')
    o=1; S.box(26,36,0,18,o,o,BR); S.box(26,36,0,18,0,0,BR); gable(S,26,36,18,o,[8,7,5,4,2,0],7)
    for u in (26,36): quoin(S,u,9,17,o)
    for a in range(-4,5):                                                                       # the great arch with its twin window
        h=int(round(math.sqrt(max(4.6**2-a*a,0)))); S.box(31+a,31+a,9,14+h,o,o,W); s='@r' if a<0 else '@l'
        if a: S(31+a,14+h,o+1,'qst'+s)
        else: S(31,14+h,o+1,W)
    for u in (29,32): hole(S,u,u+1,10,14,o); S(u,14,o,'arch@l'); S(u+1,14,o,'arch@r'); S(u,12,o,'half_quartz_top'); S(u+1,12,o,'half_quartz_top'); S(u+1,10,o-2,'hatch@l'); S(u+1,11,o-2,'hatch@l'); S(u+1,13,o-2,'hatch@l')
    for u in (28,31,34): S.box(u,u,10,13,o+1,o+1,'post'); S(u,14,o+1,'half_quartz_bottom')
    for a,b in ((0,0),(1,0),(-1,0),(0,1),(0,-1)): S(31+a,16+b,o,'calcite' if (a,b)!=(0,0) else 'black_concrete')
    S.box(29,33,20,22,o,o,V)
    for u in (30,32): hole(S,u,u,20,21,o); 
    S(31,20,o,'post'); S(31,21,o,'post'); S(31,20,o-1,'gray_glass'); S(31,21,o-1,'gray_glass'); S.box(29,33,19,19,o+1,o+1,'half_quartz_top')
    for r,w in ((23,1),(24,1)): S.box(31-w,31+w,r,r,o,o,'calcite' if r%2 else W)
    finial(S,31,28,o)
    P=3; S.box(26,36,0,7,2,P,V); S.box(26,36,0,1,P+1,P+1,W)                                       # porch
    for r in range(0,8):
        for u in range(26,37): S(u,r,P,W if (u+r*2)%4 else V)
    S.box(30,32,0,6,-1,P+1,None); S.box(30,32,0,0,-1,P,V)
    for w,r1,q in ((2,6,P),):
        for u,s in ((29,'@l'),(33,'@r')): S.box(u,u,1,5,P+1,P+1,'post'); S(u,6,P+1,W)
        S(30,6,P,'arch@l'); S(32,6,P,'arch@r'); S(31,6,P,'half_quartz_top'); S(30,7,P+1,'qst@r'); S(32,7,P+1,'qst@l'); S(31,7,P+1,W); S(29,7,P+1,'half_quartz_bottom'); S(33,7,P+1,'half_quartz_bottom')
    for u in (26,27,35,36): S.box(u,u,1,6,P+1,P+1,W); S(u,7,P+1,'qst@in')
    S.box(26,36,8,8,2,P,W); 
    for u in range(27,36): S(u,8,P,'stone' if u%2 else V)
    for a in range(-4,5): h=8+max(0,2-abs(a)); S.box(31+a,31+a,9,h,P,P,V) if abs(a)<2 else None; S(31+a,h+1 if abs(a)<3 else 9,P,('qst@r' if a<0 else 'qst@l' if a>0 else 'post'))
    for u in (26,36): S(u,9,P,W); S(u,10,P,'half_quartz_bottom')
    S.box(30,32,1,5,-2,-2,'dark_oak_planks'); S.box(31,31,1,3,-2,-2,None); S.box(30,32,6,6,-2,-2,'black_glass')
    for i in range(1): S.box(27,35,0,0,P+2,P+2,'qst@in'); S.box(29,33,0,0,P+1,P+1,V)
    # ---- octagon
    cu,co=51,-4; oc=lambda a,b: max(abs(a),abs(b),(abs(a)+abs(b))/1.414)
    def ring(r,R0,R1,k,f=None):
        for a in range(-10,11):
            for b in range(-10,11):
                if R0<oc(a,b)<=R1 and (f is None or f(a,b)): S(cu+a,r,co+b,k)
    vert=lambda a,b: abs(a)>=6 and 2<=abs(b)<=3 or abs(b)>=6 and 2<=abs(a)<=3
    for r in range(0,29): ring(r,-1,5.6,None); ring(r,5.6,6.6,BR)
    for r in (0,1): ring(r,5.6,7.6,'cobble' if r==0 else 'andesite')
    ring(2,6.6,7.6,'half_quartz_bottom'); ring(8,5.6,6.6,W); ring(9,5.6,6.6,BR); ring(8,6.6,7.6,'half_quartz_top'); ring(19,5.6,6.6,W); ring(20,5.6,6.6,W); ring(20,6.6,7.6,'half_quartz_top'); ring(19,6.6,7.6,W,lambda a,b:vert(a,b)); 
    for r in range(3,8): ring(r,6.6,7.6,BR,lambda a,b:abs(a)==7 and abs(b)==3 or abs(b)==7 and abs(a)==3)
    ring(7,6.6,7.6,W,lambda a,b:abs(a)==7 and abs(b)==3 or abs(b)==7 and abs(a)==3)
    for r in range(9,17): ring(r,6.6,7.6,BR if r<16 else W,lambda a,b:abs(a)==7 and abs(b)==3 or abs(b)==7 and abs(a)==3)
    ring(25,5.6,6.6,W,lambda a,b:(a+b)%2==0); ring(26,5.6,6.6,W); ring(26,6.6,7.6,'half_quartz_top'); ring(27,5.6,7.6,W); ring(28,6.6,7.6,W,lambda a,b:(a*3+b*5)%4<2); ring(28,6.6,7.6,'half_quartz_bottom',lambda a,b:(a*3+b*5)%4>=2); ring(28,-1,6.6,'half_tile_bottom'); ring(27,-1,5.6,'deepslate_tiles')
    for a,b,k in ((8,0,'e'),(-8,0,'w'),(0,8,'s'),(6,6,'e'),(-6,6,'w')): S(cu+a,27,co+b,'half_quartz_bottom')
    for a,b in ((6,0),(-6,0),(0,6),(0,-6)):
        for r0,r1 in ((3,6),(11,15),(21,23)):
            for r in range(r0,r1+1):
                S(cu+a,r,co+b,None); S(cu+a-(a>0)+(a<0),r,co+b-(b>0)+(b<0),'gray_glass')
                for s_ in (-1,1): S(cu+a+(s_ if b else 0),r,co+b+(s_ if a else 0),W if r%2 else BR)
            h=lambda r,k: S(cu+a+(a>0)-(a<0),r,co+b+(b>0)-(b<0),k)
            S(cu+a,r1+1,co+b,W); S(cu+a,r0-1,co+b,W); h(r1+1,W if r1>7 else 'half_quartz_bottom'); h(r0-1,'half_quartz_top')
    for a,b in ((5,5),(-5,5),(4,5),(-4,5),(5,-5)):
        if oc(a,b)<=6.6:
            for r0,r1 in ((3,6),(11,15),(21,23)):
                for r in range(r0,r1+1): S(cu+a,r,co+b,'gray_glass')
                S(cu+a,r1+1,co+b,W); S(cu+a,r0-1,co+b,W)
    for r in range(28,40):
        R=4.3*(1-(r-28)/11.5); ring(r,-1,R,'deepslate_tiles'); ring(r,max(R,0),R+.75,'half_tile_bottom') if R>0.6 else None
    S(cu,39,co,'deepslate_tiles'); S(cu,40,co,'post_dark'); S(cu,41,co,'post_teal'); S(cu,42,co,'rod_cu')
    for u in range(0,17): S.box(u,u,17,19+prof[abs(u-8)],-24,-24,BR); S(u,20+prof[abs(u-8)],-24,W)
    S.box(15,16,17,20,-23,1,BR); S.box(1,1,17,20,-23,1,BR)
    # ---- sides and rear: brick with stone courses and plain windows
    N=Face('N',U0+57,ZF-D+1); E=Face('E',U0+57,ZF-11); WS=Face('W',U0,ZF-24+1); WN=Face('N',U0+16,ZF-24)
    for F,n in ((N,40),(E,24),(WS,24),(WN,16)):
        base(F,0,n); cornice(F,0,n)
        for u in range(3,n-1,5):
            window2(F,u,False); window2(F,u,True)
        for u in range(0,n+1,5): F.box(u,u,3,15,1,1,BR); F(u,7,1,W); F(u,15,1,'qst@in')
    # stained glass over the stair landing, in the rear wall
    for i,row in enumerate(('YYYYY','BYWYB','GBYBG','BGRGB','YGBGY','BYGYB','GBYBG')):
        for j,c in enumerate(row): N(24+j,16-i-1,0,{'Y':'yellow_glass','B':'blue_glass','G':'green_glass','W':'white_glass','R':'cyan_glass'}[c]); N(24+j,16-i-1,1,None); N(24+j,16-i-1,-1,None)
    # ---- rooms
    I=S
    for r in (0,8): 
        for u in range(18,57):
            for o_ in range(-D+2,0):
                if oc(u-cu,o_-co)>5.6 : S(u,r,o_,'spruce_planks' if r else 'polished_andesite')
                elif oc(u-cu,o_-co)<=5.6: S(u,r,o_,'spruce_planks')
    S.box(18,56,17,17,-D+2,-1,'quartz')
    for r in range(0,17,4): S.box(1,15,r,r,-23,1,'smooth_stone')
    for r in range(1,17):                                                                       # shelves
        if r%4: 
            for o_ in range(-21,-1,3): S.box(2,6,r,r,o_,o_,'spruce_planks' if r%4!=2 else 'brown_wool'); S.box(10,14,r,r,o_,o_,'spruce_planks' if r%4!=2 else 'red_terracotta')
    for r in range(0,16):                                                                       # ladder-free: a flight of steps along the stack
        pass
    for r in (1,2,3): S.box(16,17,r,r,-12,-11,None); 
    for r in (9,10,11): S.box(16,17,r,r,-12,-11,None)
    S.box(16,17,8,8,-12,-11,'spruce_planks'); S.box(16,16,0,0,-12,-11,'smooth_stone')
    S.box(27,35,8,8,-30,-8,None)                                                                 # great stair: up the middle to the landing under the glass, back along both sides
    for i in range(4): S.box(29,33,1+i,1+i,-20-i,-20-i,'qst@in'); S.box(29,33,1,i,-20-i,-20-i,'quartz') if i else None
    S.box(27,35,4,4,-30,-24,'quartz')
    for i in range(4):
        for a in (27,34): S.box(a,a+1,5+i,5+i,-23+i,-23+i,'qst@out'); S.box(a,a+1,5,4+i,-23+i,-23+i,'quartz') if i else None
    S.box(27,28,8,8,-19,-8,'spruce_planks'); S.box(34,35,8,8,-19,-8,'spruce_planks'); S.box(29,33,8,8,-12,-8,'spruce_planks')
    for o_ in range(-19,-12): S(29,9,o_,'dark_fence'); S(33,9,o_,'dark_fence')
    for u in range(29,34): S(u,9,-12,'dark_fence')
    for u in (20,26,36,42):
        for o_ in range(-30,-3,6): S.box(u,u,1,7,o_,o_,'ribbed_quartz'); S.box(u,u,9,16,o_,o_,'ribbed_quartz')
    for u in range(20,46,5):
        for o_ in range(-31,-2,6): S(u,7,o_,'light') if G[U0+u,8,ZF+o_]==0 else None; S(u,15,o_,'lantern') if G[U0+u,16,ZF+o_]==0 else None; S(u,16,o_,'dark_fence') if G[U0+u,17,ZF+o_]==0 else None
    for u in (38,40,42,44):
        for o_ in range(-28,-14,2): S(u,9,o_,'half_spruce_top')
    for u in (4,12):
        for r in (3,7,11,15): S(u+4,r,-10,'light')
    for r in (5,16,24): S(cu,r,co,'light')
    # doors into the octagon and from the stack storeys
    for r in (1,2,3,9,10,11): S.box(45,46,r,r,co,co+1,None)
    for i in range(16):                                                                         # one long flight in the stack, storey by storey
        k=i//4; j=i%4; o_=-22+j+(k%2)*0; S.box(8,8,1+i,1+i,o_+ (0),o_,'qst@out') ; S(8,2+i,o_,None); S(8,3+i,o_,None)
        S(8,4+k*4,o_,None) if j<3 else None; S(8,4+k*4,o_+0,None) if j<3 else S(8,1+i,o_,'qst@out')
    return G
