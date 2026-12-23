"""Nagoya Station (1 block = 1 m): JR Central Towers (hotel, offices, department store), JR Gate Tower and JP Tower Nagoya.
Footprints: OpenStreetMap (through Overture Maps), turned so that the station front runs along x. Storeys and fronts are rules.

Plan coordinates: u to the right along the front (north), v towards the square in front (east). x=u+122, z=v+66.
"""
import numpy as np
from scipy import ndimage
from facade import ID, Wall, rnd
U0,V0=122,66
X,Y,Z=416,250,146
G=np.zeros((X,Y,Z),np.uint8)
UU,VV=np.meshgrid(np.arange(X)-U0+.5,np.arange(Z)-V0+.5,indexing='ij')
def put(u,v,y,k):
    x,z=u+U0,v+V0
    if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
def box(u0,u1,v0,v1,y0,y1,k): G[u0+U0:u1+U0,y0:y1,v0+V0:v1+V0]=ID[k] if k else 0            # upper ends not included
def rect(u0,u1,v0,v1): return (UU>u0)&(UU<u1)&(VV>v0)&(VV<v1)
def layer(m,y,k): G[:,y][m]=ID[k] if k else 0
TURN={'f':('3','s','x'),'b':('2','n','x'),'l':('0','w','z'),'r':('1','e','z')}
def turn(k,n):
    a=TURN[n]; return k[:-1]+(a[2] if k=='chain_@' else a[1] if k=='hatch_@' else a[0]) if k and k[-1]=='@' else k
def face(n,a0,a1,p,y0,y1,fn,D=5):
    """one straight front: n = f/b/l/r (which way it looks), a0..a1 along it, p = outermost plane; fn(s,y,d,L) gives the block d metres behind that plane
    (None: leave as it is, '': empty)"""
    L=a1-a0; at=p if callable(p) else lambda a:p                                                # a front may run at a slight angle: its plane is then a function of a
    for s in range(L):
        p=at(a0+s)
        for y in range(y0,y1):
            for d in range(D):
                k=fn(s,y,d,L)
                if k is None: continue
                a=a0+s; k=turn(k.replace('lat@','qst_gray@') if k else k,n)
                put(*{'f':(a,p-d),'b':(a,p+d),'l':(p+d,a),'r':(p-d,a)}[n],y,k)

# ------------------------------------------------------------------ the two round towers
def tower(m,y0,y1,bay,style,base,H=4,crown=0):
    """uprights stand one metre in front of the wall; windows two rows high between white bands; deep glass behind.
    style(u,v,nu,nv): 'win' | 'slit' | 'blank' | 'stack'; H: rows a storey (offices 3.95 m, hotel 3.15 m); crown: rows of tall glass at the top"""
    W=Wall(m,bay); st={}; near={}
    for r in (W.r0,W.r1,W.r2,W.r3):
        for x,z in np.argwhere(r):
            c=tuple(W.cells[W.ctree.query((x,z))[1]]); n=W.nrm[c]; near[x,z]=c; st[x,z]=style(x-U0+.5,z-V0+.5,*(n/(np.hypot(*n)+1e-9)))
    fin=set(W.fins); order=sorted(map(tuple,W.cells),key=lambda c:W.info[c][0]); nxt={}
    for i,c in enumerate(order):
        if c in fin: nxt[order[(i+1)%len(order)]]=1                                            # a slit front has uprights two metres wide
    # inner corners and tips of the outline are always solid
    look=lambda c:('r' if W.nrm[c][0]>0 else 'l') if abs(W.nrm[c][0])>abs(W.nrm[c][1]) else 'f' if W.nrm[c][1]>0 else 'b'
    q=lambda k,n='f':ID[turn(k,n)]
    for y in range(y0,y1):
        p=(y-base)%H; win=p>=H-2 and y<y1-2; top=y1-crown<=y<y1-2
        if top: win=True; p=2 if (y1-y)%5 else 1
        for i,(x,z) in enumerate(order):
            t=st[x,z]; f=(x,z) in fin; n=look((x,z))
            if t=='win':
                # upright; under each window a ledge on stairs and a thin sill, over it a thin head; two shallow brackets in the band
                k='quartz' if f or y>=y1-1 else 'plate' if p==1 and H==4 else None
            elif t=='slit': k='quartz' if f or y>=y1-1 else None                        # the ribs run on; narrow windows lie in the grooves between them
            elif t=='blank': k='quartz' if f or y>=y1-1 else 'plate' if (y-y0)%8==4 else None
            else: k={0:'arch@',H-1:None}.get(p,'quartz')
            G[x,y,z]=q(k,n) if k else 0
        for r,d in ((W.r1,1),(W.r2,2),(W.r3,3)):
            for x,z in np.argwhere(r):
                t=st[x,z]; g=win and (t=='win' or t=='slit' and (d>1 or near[x,z] in nxt))
                if d==1: k='cyan_glass' if g else 'smooth_basalt' if t=='stack' and p==H-1 else 'quartz'
                elif d==2: k='cyan_glass' if g else 'smooth_stone' if p==0 else None
                else: k='black_glass'
                G[x,y,z]=q(k) if k else 0
    layer(m&(G[:,y1-1]==0),y1-2,'white_concrete')

def helipad(cu,cv,h,y,ring=None,frame='lime'):
    """green landing field with yellow lines and an H; ring: radius of the round deck around it"""
    if ring:
        r=np.hypot(UU-cu,VV-cv); rim=(r<ring)&(r>=ring-1.2); layer(r<ring-1,y-1,'polished_andesite'); layer(r<ring-5,y-2,'polished_andesite'); layer(rim,y-1,'arch_gray3'); layer(r<ring,y,'polished_andesite'); layer(rim,y,'smooth_stone'); layer(rim,y+1,'post_gray')
    else:
        a=h+3; box(cu-a,cu+a,cv-a,cv+a,y-1,y,'polished_andesite'); box(cu-a,cu+a,cv-a,cv+a,y,y+1,'plate')
        e=rect(cu-a,cu+a,cv-a,cv+a)&~rect(cu-a+1,cu+a-1,cv-a+1,cv+a-1); layer(e,y,'quartz'); layer(e,y+1,'light_gray_pane')
    box(cu-h,cu+h,cv-h,cv+h,y,y+1,frame)
    for i in range(-h,h):
        for j in range(-h,h):
            b=max(abs(i+.5),abs(j+.5)); r=np.hypot(i+.5,j+.5)
            if b>h-1: put(cu+i,cv+j,y,'white_concrete')
            elif h-3<b<h-2 or 5.2<r<6.3 or abs(j+.5)<3 and 1<abs(i+.5)<2 or abs(j+.5)<1 and abs(i+.5)<2: put(cu+i,cv+j,y,'yellow_wool')

# ------------------------------------------------------------------ rules of the straight fronts
def shop(kind,top=58):
    """department store, five rows a storey: a white band two rows high, then three rows of louvres in a light frame, or dark glass deep behind a rail of
    white posts and blue glass; the two top storeys have windows in two layers. kind(s,L) -> 'louvre'|'dark'|'flat'|'white'"""
    def fn(s,y,d,L):
        t=kind(s,L); r=(y-8)%5
        if y<8: return ('quartz' if d<2 else None) if s%8==0 else {0:'arch@' if y==7 else '',1:'light_gray_pane' if s%4==0 else '',2:'cyan_glass',3:'black_glass'}.get(d)
        if t=='white': return 'quartz' if d<2 else None
        if r==0 and y<top: return {0:'arch@',1:'quartz',2:'quartz',3:'smooth_stone'}.get(d)                                        # the band is undercut: a thin lip in front
        if r<2 or y>=top: return 'quartz' if d<2 else 'smooth_stone' if d<4 else None
        rail=('post' if s%4==0 else 'hatch_@') if r==2 else ''; glass='cyan_pane' if r==2 else ''        # upright iron trapdoors between thin posts, glass behind
        if y>=48 and t!='flat':
            return {0:rail,1:'post' if s%5==0 else 'plate_top' if r==4 else glass,2:'cyan_glass',3:'light_gray_pane' if s%5==0 else 'plate' if r==3 else '',4:'blue_glass',5:'black_glass'}.get(d)
        if t=='dark': return {0:rail,1:glass,2:'gray_concrete' if s%6==0 else 'gray_glass',3:'gray_concrete' if s%6==0 else 'light_gray_pane' if s%3==0 else '',4:'black_glass',5:'black_concrete'}.get(d)
        return {0:'post_gray' if s%9==0 else 'plate' if r>2 else '',1:'light_gray_glass',2:'smooth_stone' if s%3==0 else 'polished_andesite',3:'polished_andesite'}.get(d)
    return fn
def ticks(n,a0,a1,p,rows,N,o=1):
    """thin dark joints on a wall: short chains against it, every N metres"""
    q=1 if n in 'fr' else -1; f=(lambda a:p(a)+q) if callable(p) else p+q
    rows=set(rows); face(n,a0,a1,f,min(rows),max(rows)+1,lambda s,y,d,L:'chain_y' if s%N==o and y in rows else None,1)
def crystal(s,y,d,L):
    """the glass boxes that hang out over the terraces: slim white uprights every four metres, a thin rung every other row, deep glass in several depths"""
    if d==0: return 'quartz' if s in(0,L-1) else 'post' if s%3==0 else 'plate' if y%2==0 else ''
    return {1:'cyan_glass',2:'post' if s%6==0 else '',3:'light_blue_glass',4:''}.get(d)

def ledge(n,a0,a1,p,y):
    """white lip under a box: brackets every other metre below a stepped edge"""
    face(n,a0,a1,p,y,y+1,lambda s,y,d,L:'arch@' if d==0 else 'quartz' if d<4 else None); face(n,a0,a1,p,y-1,y,lambda s,y,d,L:('arch@' if d==1 else 'quartz' if d==2 else None) if s%2==0 or d==2 else None)
def comb(s,y,d,L):
    """glass lift tower: strips of near-black glass two metres wide with thin rungs, slim bars at their edges, a white fin after each strip and a black
    slot beside every other fin; fins and rungs run on above the roof as an open screen, uneven at the top"""
    c='EpggpFggpsFpggpFggpsFpggpFcE'[s] if L==28 else 'g'; up=y>=88
    if c in 'EF': return ('quartz' if d<2 and y<(93 if c=='E' else 92+(s*3)%5) else '' if up and d<2 else None)
    if up: return ('plate' if c in 'gc' and y%2==0 else 'white_pane' if c=='p' else '') if d==0 and y<92 else '' if d<2 else None
    if c=='s': return {0:'',1:'',2:'black_glass',3:'black_concrete'}.get(d)
    if c=='c': return {0:'plate' if y%4==0 else '',1:'light_gray_glass',2:'cyan_glass',3:'black_glass'}.get(d)
    return {0:'white_pane' if c=='p' else 'plate' if y%3==0 else '',1:'black_glass',2:'cyan_glass',3:'black_glass',4:'black_concrete'}.get(d)
def fins(N=2,per=4,low=0,glass='cyan_glass',line='plate',fin='post',major=0):
    """thin uprights every N metres in front of deep glass; every `per` rows above `low` a floor: thin lip, gray spandrel, slab behind the glass"""
    def fn(s,y,d,L):
        f=y>=low and (y-low)%per==0; e=s in(0,L-1)
        if d==0: return 'quartz' if e or major and s%major==0 else fin if s%N==0 else 'plate' if f else ''
        if d==1: return 'smooth_stone' if f else 'plate_top' if y>=low and (y-low)%per==per-1 and 0 else glass
        return {2:'smooth_stone' if f else None,3:'light_gray_pane' if not f and s%N==0 else glass if not f else None,4:'black_glass'}.get(d)
    return fn
def panes(N=6,per=4,base=0):
    """white narrow side: broad uprights, blue windows two rows high split by slim bars, gray panels in the band over a stair ledge"""
    def fn(s,y,d,L):
        p=(y-base)%per; pier=s%N==0 or s==L-1
        if d==0: return 'quartz' if pier else {0:'arch@',1:'plate',2:'post' if s%N==N//2 else '',3:'post' if s%N==N//2 else 'plate_top'}[p]
        if d==1: return 'cyan_glass' if p>=2 and not pier else 'quartz' if pier or p==0 else 'polished_diorite'
        return {2:'light_gray_pane' if p>=2 and s%N==N//2 else 'smooth_stone' if p==0 else None,3:'cyan_glass' if p>=2 else None,4:'black_glass'}.get(d)
    return fn
def tiles(s,y,d,L): return ('qst@' if y%3==0 else 'white_concrete' if (s+y//3*5)%11==0 else 'quartz') if d==0 else 'quartz' if d==1 else None      # white cladding with a fine joint every three rows
def tree(u,v,y,r=2):
    for i in range(4): put(u,v,y+i,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for c in range(-1,r+1):
                if a*a+b*b+c*c*1.3<=r*r+.6: put(u+a,v+b,y+4+c,'leaves')
def garden(u0,u1,v0,v1,y,k='grass_block'):
    box(u0,u1,v0,v1,y,y+1,'white_concrete'); box(u0+1,u1-1,v0+1,v1-1,y,y+1,k)

SF=lambda v:-82-int(round((18-v)/15))                            # south wall: four degrees off the axis of the towers
BF=lambda u:int(round(18-(u+83)*.1))                               # front of the 15th floor: one straight line, turned six degrees, through both glass boxes
RB=lambda u:int(round(-33-(u+81)*7/150))                           # wall of the top storey at the back, slanting across the roof
def central():
    # ---- department store: front left block, south side, lift tower, right block, back
    sm=(UU>-82)&(UU<69)&(VV>-44)&(VV<17)&((UU<34)|(VV<-38)|(np.hypot(UU-49,VV+21)<36)); layer(sm,59,'polished_tuff')
    def mitre(fn,end):                                                                             # bands, railings and glass turn the corner without a joint
        return lambda s,y,d,L:None if d>(L-1-s if end else s) else 'post' if (s==(L-1 if end else 0)) and ((y-8)%5==2 or y==59) and y>8 else fn(s,y,d,L)
    side=lambda s,L:'louvre' if s<L-13 else 'dark'
    face('l',-25,18,-82,0,59,mitre(shop(side),1),6); face('f',-82,-57,17,0,59,mitre(shop(lambda s,L:'dark' if s<13 else 'louvre'),0),6)
    face('f',-31,34,16,0,59,shop(lambda s,L:'louvre' if s<45 else 'dark'),6)
    lip=lambda s,y,d,L:({0:'quartz',1:'quartz',2:'quartz'} if y==58 else {0:'hatch_@' if s%4 else 'post',1:'cyan_pane'}).get(d)
    face('l',-25,18,-82,58,60,mitre(lip,1)); face('f',-82,-57,17,58,60,mitre(lip,0)); face('f',-31,34,16,58,60,lip)
    bands=[y for q in range(8,58,5) for y in (q,q+1)]
    ticks('l',-25,18,-82,bands[1::2],4); ticks('f',-82,-57,17,bands[1::2],4); ticks('f',-31,34,16,bands[1::2],4)
    # terrace with the dark wall behind it, and the glass boxes above
    dark=lambda s,y,d,L:('smooth_stone' if y==65 else 'gray_concrete') if d==0 else None
    face('l',-25,6,-74,60,69,dark); face('f',-74,-57,5,60,69,dark); face('f',-31,34,4,60,81,dark)
    ticks('l',-25,6,-74,range(60,69),5); ticks('f',-31,34,4,range(60,69),5); box(-80,-78,13,15,60,69,'gray_concrete')
    face('f',-30,14,4,60,69,lambda s,y,d,L:('polished_andesite' if y in(60,65) or s%7==0 else {0:'cyan_glass',1:'light_gray_pane' if s%7==3 else '',2:'black_glass'}[d]) if d<3 else None)
    for u in range(-29,8,9):                                                                       # raking struts under the turned box: smooth, 45 degrees, set back
        for i in range(9):
            v=BF(u)-4; put(u+i,v,60+i,'qst0'); put(u+i+1,v,60+i,'arch1')
    south=lambda v:SF(v)-1
    bm=(UU>-82-(18-VV)/15)&(UU<-58)&(VV>-15)&(VV<18-(UU+83)*.1); rm=(UU>-31)&(UU<14)&(VV>3)&(VV<18-(UU+83)*.1)
    for m in (bm,rm): layer(m,69,'quartz'); layer(m,70,'smooth_stone')
    ledge('l',-16,19,lambda v:SF(v)-2,69); ledge('f',-84,-57,lambda u:BF(u)+1,69); ledge('f',-31,15,lambda u:BF(u)+1,69); ledge('r',3,BF(14),15,69)
    face('l',-16,19,south,70,83,crystal); face('f',-83,-57,BF,70,83,crystal); face('f',-31,15,BF,70,81,crystal); face('r',3,BF(14)+1,14,70,81,crystal)
    layer(bm,82,'white_concrete'); layer(rm,80,'white_concrete')
    for m,y in ((bm,83),(rm,81)): layer(m&~ndimage.binary_erosion(m,iterations=1),y,'plate')
    # roof block and garden
    wall=lambda s,y,d,L:('smooth_stone' if s%8==0 else 'polished_andesite') if d==0 else None
    face('l',-26,6,-76,82,88,wall); face('f',-76,34,5,80,88,wall); ticks('l',-26,6,-76,range(83,88),6); ticks('f',-76,34,5,range(83,88),6)
    box(-75,40,-40,5,87,88,'spruce_planks'); [put(u,v,87,('dripstone','packed_mud','mud_bricks')[int(rnd(u//2,v//2,3)*3)]) for u in range(-73,40) for v in range(-38,3)]; box(-30,8,-34,-6,87,88,'grass_block')
    layer((UU>-34)&(UU<20)&(VV>.5-(UU+34)*.09)&(VV<1),87,'mushroom_stem')
    for u,v in ((-68,-1),(-61,1),(-26,-5),(-14,-5),(-6,-5),(3,-5)): box(u,u+2,v,v+1,88,89,'leaves')
    box(0,7,-32,-10,88,89,'polished_granite'); box(1,6,-31,-11,88,90,'light_blue_glass'); box(2,5,-31,-11,90,91,'light_blue_glass'); box(3,4,-31,-11,91,92,'quartz')
    for a in (-18,-6): box(-30,8,a,a+1,87,88,'smooth_stone')
    for u in (-17,-4): box(u,u+1,-34,-6,87,88,'smooth_stone')
    for u in range(-57,-30,8):
        for v in range(6,20): put(u+4,v,89,'quartz')
    box(-56,-31,6,20,87,88,'white_concrete')
    for u in range(-70,-58,2): box(u,u+1,5,6,83,86,'cyan_glass')
    rail=rect(-76,34,-40,6)&~rect(-75,34,-39,5); layer(rail&(G[:,88]==0),88,'light_gray_pane')
    # lift tower
    box(-57,-30,8,21,91,97,None); face('f',-58,-30,21,8,97,comb); face('l',5,22,-58,8,93,lambda s,y,d,L:'quartz' if d==0 else None); face('r',8,22,-31,8,93,lambda s,y,d,L:'quartz' if d==0 else None)
    # back
    Zs=((-81,-63,'ribs'),(-63,-45,'in'),(-45,-20,'out'),(-20,6,'in'),(6,34,'out'),(34,50,'in'),(50,69,'ribs'))
    kind=lambda s,L:next(t for a,b,t in Zs if a<=s-81<b)
    base=shop(lambda s,L:'white')
    def back(s,y,d,L):
        """bays in turn: out - slats in front of a shadowed wall; in - two metres back, gray panels; ribs - white, with slim uprights and narrow louvres"""
        t=kind(s,L); r=(y-8)%5; first=s==0 or kind(s-1,L)!=t; last=s==L-1 or kind(s+1,L)!=t
        if y<8 or y>=58: return base(s,y,d,L)
        if y>=53 and t=='in':                                                                    # top storey: a strip of blue windows
            if r<2: return 'quartz' if d<2 else None
            return {0:'post' if s%4==0 else 'plate' if r==3 else '',1:'cyan_glass',2:'light_gray_pane' if s%4==2 else '',3:'black_glass'}.get(d)
        if t=='out':
            if r<2: return 'quartz' if d<3 else None
            return {0:'post_gray' if s%9==0 else 'post' if first or last else 'plate' if r>2 else '',1:'',2:'light_gray_glass' if not(first or last) else 'quartz',3:'smooth_stone'}.get(d)
        if t=='in':
            if r<2: return {0:'',1:'quartz' if r==1 else '',2:'quartz',3:'quartz'}.get(d)
            return {0:'',1:'',2:'polished_diorite' if r!=3 else 'smooth_stone',3:'polished_diorite'}.get(d)
        if s%6==0 or first or last: return 'quartz' if d<3 else None
        if r<2: return {0:'',1:'quartz',2:'quartz'}.get(d)
        return {0:'',1:'plate' if s%6 in(1,2,3) else 'quartz',2:'smooth_stone'}.get(d)
    face('b',-81,69,-45,0,60,back)
    def upper(s,y,d,L):
        """open storey with posts, white wall with a thin strip of windows, ledge on brackets, windows, then jointed white panels between tall gray posts"""
        if y<62: return {0:'post_gray' if s%9==0 else '',1:'',2:'black_glass'}.get(d)
        if y<69:
            if y==65: return {0:'quartz' if s%9==0 else '',1:'quartz' if s%4==0 else 'cyan_glass',2:'black_glass'}.get(d)
            return ('quartz' if s%9 or d else 'post') if d<2 else None
        if y==69: return ('arch@' if s%2 else 'quartz') if d==0 else 'quartz' if d<4 else None
        if y<74: return {0:'',1:'',2:'post' if s%3==0 else 'plate' if y==72 else '',3:'cyan_glass',4:'black_glass'}.get(d)
        if y>=86: return 'post_gray' if d==1 and s%9==0 else None
        if s%9==0: return {0:'',1:'post_gray',2:'polished_tuff',3:'quartz'}.get(d)
        return {0:'',1:'chain_y' if s%9 in(3,6) and y%3==1 else '',2:'qst@' if y%3==0 else 'quartz',3:'quartz'}.get(d)
    for a,b,t in Zs:
        if t=='out': ticks('b',a,b,-45,[y for q in range(9,53,5) for y in (q,)],4)
    face('b',-81,69,-45,60,88,upper)
    for u in range(-76,68,8):                                                                      # slanting struts from the station roof up to the wall
        for i in range(5): put(u,-51+i,10+i,'qst2'); put(u,-50+i,10+i,'arch3')                     # raking strut, 45 degrees
    # signs: a ring with a T in it and small lettering
    def sign(u,v,y,q,k):
        for i,p in enumerate(('101','111','110','011','101','110','111','011')):                   # q: reading direction, seen from outside
            for j,c in enumerate(p):
                if c=='1': put(u+q*(i*2),v,y+j,k)
            if i%2: put(u+q*(i*2+1),v,y+(i//2)%3,k)
    def ring(u,v,y,R=3.4):
        for a in range(-4,5):
            for b in range(-4,5):
                t=np.hypot(a,b)
                if t<R: put(u+a,v,y+b,'red_wool' if t>=R-1.1 or b==1 and abs(a)<2 or a==0 and b<2 else 'quartz')
    ring(-9,17,30); sign(-4,17,29,1,'red_wool')
    ring(-54,-44,35)
    for y,k,w in ((41,'orange',6),(29,'red_wool',5),(25,'teal',6)):
        for i in range(-w,w+1):
            if i%4!=3: put(-54+i,-44,y,k)
            if i%4==0 or i%8 in(2,5): put(-54+i,-44,y+1,k)
    # main entrance: glass between the shops, as wide as the concourse behind it
    face('f',-24,10,16,0,8,lambda s,y,d,L:('quartz' if y==7 else '') if d<3 else ('quartz' if s%11==0 else 'light_gray_pane') if d==3 else 'cyan_glass')
    # section drawing: roof 89.5 m, i.e. two rows up; the lawn between the towers lies on a block of its own at 94.8 m
    Q=G[33:193,:,17:90]; Q[:,87:100]=Q[:,85:98].copy(); Q[:,85:87]=Q[:,82:84].copy()
    q=((VV>6)|(UU<-76))&(VV>-16)&(UU<-58)|(VV>6)&(UU>-30)&(UU<16)
    for y in range(84,100): layer(q,y,None)
    lawn=(UU>-34)&(UU<14)&(VV>-34)&(VV<-6); k=G[:,89:94].copy(); layer(lawn,89,None)
    for y in range(89,95): e=lawn&~ndimage.binary_erosion(lawn); layer(lawn&~e,y,None); layer(e,y,'quartz' if y in(89,94) else 'white_concrete')
    for y in range(89,94): G[:,y+5][lawn&~e]=k[:,y-89][lawn&~e] if y<93 else 0
    # canopy over the terrace: light panels with small skylights, an edge two rows deep, brackets on the wall
    for u in range(-86,64):
        for v in range(16,28):
            if not G[u+U0,13,v+V0]: put(u,v,13,'polished_diorite' if v<26 else 'quartz'); put(u,v,14,'plate') if v%2==0 and v<27 else None
        put(u,27,12,'arch3' if u%3 else 'quartz'); put(u,28,13,'qst3' if u%3 else 'arch3'); put(u,26,12,'post' if u%2 else 'arch2')
        put(u,27,11,'arch_gray3' if u%2 else 'smooth_stone'); put(u,28,12,'arch3') if u%2 else None
        if u%8==0 and not -58<=u<-30:
            for i in range(3): put(u,17+i,16-i,'qst3'); put(u,17+i,15-i,'arch2') if i<2 else None
        if u%6==0:
            for y in range(9,13): put(u,24,y,'post_gray')
    for v in range(-14,17):                                                                        # it turns the corner along the south side
        for u in range(-90,-82):
            if not G[u+U0,13,v+V0]: put(u,v,13,'polished_diorite' if u>-89 else 'quartz')
        put(-90,v,12,'arch1' if v%3 else 'quartz')
    # rounded corner of the storeys, a group of thin ribs beside the lift tower
    for u in range(-68,-58,2):
        for y in range(9,39): put(u,18 if G[u+U0,y,17+V0] else 17,y,'post_gray')
    # ---- parking block behind the offices
    def park(s,y,d,L):
        if y>=64: return {0:'post_gray' if s%9==0 else 'plate' if y%3==0 else '',1:'qst_gray@' if y%3 else 'polished_tuff',2:'gray_concrete'}.get(d)
        r=(y-8)%5
        if y<8: return 'quartz' if s%9==0 and d<2 else 'black_glass' if d==3 else None
        return ('quartz' if d<2 else None) if r<2 else {0:'post_gray' if s%9==0 else 'plate' if r>2 else '',1:'light_gray_glass',2:'polished_andesite'}.get(d)
    face('b',69,124,-46,0,76,park); face('r',-46,-2,123,0,76,park); face('f',69,124,-3,0,76,park)
    box(70,123,-45,-3,68,69,'gray_concrete')
    for u in (76,104):
        box(u,u+12,-42,-8,69,73,'polished_deepslate')
        for c in range(-38,-10,7):
            q=np.hypot(UU-u-6,VV-c); layer(q<3.4,73,'post_gray'); layer(q<2.4,73,'plate'); layer(q<1,73,'polished_andesite')
    for v in range(-44,-4,5): box(90,102,v,v+1,69,75,'polished_tuff'); box(88,104,v,v+1,75,76,'polished_tuff')
    for u in range(69,124,9): put(u,-46,76,'post_gray'); put(u,-46,77,'post_gray')
    # ---- hotel: a drum on a slab
    r=np.hypot(UU+53,VV+21); slab=(UU<-53)&(UU>-85.5)&(VV>-42.3+(-53-UU)*.062)&((VV<-30.5)|(UU<-80)&(VV<-27.6))     # typical plan: the back wall of the wing runs at an angle
    def hs(u,v,nu,nv):
        if v<-38 and u<-52: return 'win' if -82<u else 'blank'
        if u<-75: return 'blank'
        a=np.degrees(np.arctan2(nu,nv))                                                            # rooms with wide windows look front and left; the rest is ribs with narrow slits
        return 'win' if -80<a<8 else 'blank' if 8<=a<14 else 'slit'
    tower(slab|((r<21.3)&(UU<-52)),0,88,3,lambda *a:'blank',88)                                     # what shows of it beside the store
    low=(r<21.3)|slab; tower(low,86,191,3,hs,88,3); tower(r<21.3,189,214,3,hs,88,3)
    layer(slab&(r>=21.3)&(G[:,190]==0),190,'white_concrete')
    def ribs(s,y,d,L):                                                                             # flutes, and one column of small windows
        if s==10 and y%3: return {0:'',1:'cyan_glass',2:'black_glass'}.get(d)
        if s%4==2 and 0<s<L-1: return {0:'',1:'smooth_stone'}.get(d)
        return 'quartz' if d<2 else None
    face('l',-40,-28,-86,9,189,ribs)
    face('f',-80,-73,-31,90,189,lambda s,y,d,L:({0:'',1:'',2:'black_glass'}.get(d) if (y-88)%3 and 3<=s<5 else 'quartz' if d<2 else None))
    m=r<18.3; W=Wall(m,3)
    for y in range(213,222): layer(W.r1,y,'quartz'); [G.__setitem__((x,y,z),ID['quartz']) for x,z in W.fins]
    layer(m&~W.r0,221,'polished_andesite'); rp=np.hypot(UU+57,VV+25); [layer(rp<9+i,221+i,'polished_andesite') for i in range(3)]
    helipad(-57,-25,11,225,ring=18.6)
    # ---- offices: half round to the square, straight at the back
    o=((np.hypot(UU-49,VV+21)<38.4)&(VV>-31)&(UU<62))|rect(22,69,-40,6)
    def os_(u,v,nu,nv):
        if u<22 and v<-28.5 or u<22.5 and v<-30: return 'stack'
        if u<13 and v<-26: return 'blank'
        if u>66.5 and (v>4 or v<-37.5): return 'blank'
        if u>60 and v>5: return 'slit'
        return 'win'
    tower(o,0,233,3,os_,88,4,8)
    layer(o,231,'white_concrete')
    ph=rect(26,68,-38,-5)                                                                          # ribbed penthouse, dark plant deck at one end, landing field at the other
    e=ph&~ndimage.binary_erosion(ph); e2=ndimage.binary_erosion(ph)&~ndimage.binary_erosion(ph,iterations=2)
    rib=(UU.astype(int)%4==0)|(VV.astype(int)%4==0)
    for y in range(232,239): layer(e2,y,'quartz'); layer(e&rib,y,'quartz'); layer(e&~rib,y,'arch3' if 0 else None)
    layer(ph&~e,237,'polished_andesite'); layer(rect(27,37,-37,-6),237,'deepslate_tiles'); layer(rect(27,37,-37,-6)&(UU.astype(int)%2==0),238,'plate')
    for v in (-34,-22,-10): box(27,29,v,v+2,238,241,'smooth_stone'); put(27,v,241,'post_gray')
    box(43,63,-31,-11,238,242,'gray_concrete')
    for a in range(-34,-8,3):
        for i in range(4): put(42-i,a,238+i,'arch_gray0'); put(63+i,a,238+i,'arch_gray1')
    for a in range(41,66,3):
        for i in range(4): put(a,-32-i,238+i,'arch_gray2'); put(a,-11+i,238+i,'arch_gray3')
    helipad(53,-21,12,243)
    for a in range(38,69,2): put(a,-37,244,'post_gray'); put(a,-6,244,'post_gray')
    for a in range(-37,-5,2): put(37,a,244,'post_gray'); put(68,a,244,'post_gray')
    for u,v,y in ((-53,0,213),(-32,-21,213),(11,-20,232),(50,18,232),(67,6,232),(67,-38,232)): put(u,v,y,'red_wool')         # obstruction lights
    # ---- deck in front, station roof behind
    for u in range(-82,122):
        for v in range(19,28): put(u,v,8,'white_concrete' if v<27 else 'quartz')
        put(u,27,9,'light_gray_pane'); put(u,28,8,'arch3' if u%2 else 'plate'); put(u,26,7,'arch3' if u%2 else 'quartz')
        if u%10==0:
            for y in range(8): put(u,26,y,'quartz')
    for u in range(-86,72):                                                                        # dark shop fronts under the deck between light piers
        p=u%6==0
        for y in range(8):
            put(u,23,y,'quartz' if p else 'polished_deepslate' if y==0 else 'smooth_stone' if y==7 else 'light_gray_pane' if u%6==3 else ''); put(u,22,y,'quartz' if p else 'gray_glass' if 0<y<7 else 'smooth_stone'); put(u,21,y,'black_concrete')
        for v in range(24,31): put(u,v,0,'polished_andesite' if (u+v)%7==0 else 'smooth_stone')
    for i in range(8):
        box(36,52,28+i,29+i,0,7-i,'smooth_stone'); box(36,52,28+i,29+i,7-i,8-i,'qst3'); [box(u,u+1,28+i,29+i,8-i,9-i,'post') for u in (36,44,51)]
    box(36,52,27,29,9,10,'')
    box(-90,126,-62,-47,8,9,'white_concrete')
    for u in range(-90,126,9):
        for y in range(8): put(u,-60,y,'smooth_stone'); put(u,-50,y,'smooth_stone')
        box(u,u+1,-62,-47,9,10,'quartz')
    for u in range(-90,126):
        put(u,-62,9,'plate'); put(u,-63,8,'arch2')
        if u%3==0 and u%9: [put(u,v,9,'plate') for v in range(-61,-47)]

def plaza():
    """the square in front of the store: steps with the red path, the long white wall, the fan-shaped hall, planted beds"""
    ang=lambda cu,cv:np.hypot(UU-cu,VV-cv)
    ground=(UU>-120)&(UU<-34)&(VV>30)&(VV<78)&(ang(-76,28)<49)|rect(-120,-86,-10,31); layer(ground&(G[:,0]==0),0,'white_concrete')
    for v in range(27,40):                                                                         # steps from the deck down to the square, with a landing half way
        i=v-27; h=8-i if i<5 else 4 if i<8 else 12-i
        box(-89,-63,v,v+1,0,h,'smooth_stone')
        if i: box(-89,-63,v,v+1,h,h+1,'smooth_stone' if 5<=i<8 else 'qst3')
        box(-74,-71,v,v+1,h,h+1,'red_wool')
    box(-74,-71,40,47,0,1,'red_wool'); box(-84,-71,45,47,0,1,'red_wool'); box(-85,-80,43,49,0,1,'red_wool')
    # long wall, slightly turned, and the fan behind it
    q=(VV-33)*.2; wall=(VV>30)&(VV<71)&(UU>-63.5-q+1)&(UU<-57-q+1)
    r=ang(-76,29); fan=(UU>-57-q+1)&(VV>30)&(r<45)&(UU<-35)
    for y in range(0,7):
        e=fan&~ndimage.binary_erosion(fan); layer(fan&~e,y,None); layer(e,y,'quartz' if y in(0,6) else 'cyan_glass')
        e2=ndimage.binary_erosion(fan)&~ndimage.binary_erosion(fan,iterations=3); layer(e2&(y in(1,3,5)),y,'black_glass')
    a=np.degrees(np.arctan2(VV-29,UU+76))
    layer(fan,6,'white_concrete'); layer(fan&(r>12)&(r<42)&(r.astype(int)%2==0)&((a%14)>1.6),7,'plate')                      # fan roof: ribs in rings
    layer(fan&(np.abs(r-43.3)<.7)&(((r*a)%4)<1.6),7,'post')
    for y in range(0,8): layer(wall,y,'polished_tuff' if y<6 else 'quartz' if y==6 else 'plate')                               # long wall under a white ribbed roof, with a tall end pier
    layer(wall&(VV.astype(int)%3==0),7,'quartz'); [layer(wall&(VV>68),y,'quartz') for y in range(0,10)]
    # paving in three grays, yellow guide lines
    pave=ground&(G[:,0]==ID['white_concrete'])
    for x,z in np.argwhere(pave):
        t=rnd(x,z,3); G[x,0,z]=ID['polished_diorite' if t<.18 else 'smooth_stone' if t<.24 else 'white_concrete']
    for u in range(-84,-62): put(u,41,0,'yellow_wool')
    q=ang(-76,28); west=(UU<-84)&(VV>18)&(UU>-116)
    # sunken bowl: three curved dark walls, one behind the other, each with a white cap, thin posts and a strip of grass behind it
    nw=west&(VV<43)&(UU<-89)
    for a,h0,h1 in ((17,0,3),(23,3,6),(29,6,8)):
        m=nw&(q>=a)
        for y in range(h0,h1): layer(m,y,'gray_concrete')
        layer(m,h1,'grass_block' if h1<8 else 'polished_diorite'); layer(m&(q<a+1.3),h1,'quartz'); layer(m&(q<a+1.1)&((UU.astype(int)+VV.astype(int))%2==0),h1+1,'post')
    rim=nw&~ndimage.binary_erosion(nw)&(q>=29); layer(rim,8,'quartz'); layer(rim&((UU.astype(int)+VV.astype(int))%2==0),9,'post')
    # lawn
    bed=(UU>-117)&(UU<-84)&(VV>42)&(VV<74)&(q>37); layer(bed,0,'grass_block')
    for i in range(1,4): layer(ndimage.binary_erosion(bed,iterations=3*i),i,'grass_block')                                     # the lawn rises in low steps
    layer(bed&~ndimage.binary_erosion(bed),1,'smooth_stone')
    # pavement outside: speckled gray, yellow guide line, separate clipped cubes
    for u in range(-122,-36):
        for v in range(18,80):
            if not(u<-117 or v>=74): continue
            if v>=74 and u>-40: continue
            t=rnd(u,v,3); put(u,v,0,'yellow_wool' if (v==77 and u>-120) or (u==-120 and v<=77) else 'polished_diorite' if t<.3 else 'smooth_stone' if t<.5 else 'white_concrete')
    # small hall: white roof in steps
    sm=(UU>-97)&(UU<-83)&(VV>60)&(q<46)
    e=sm&~ndimage.binary_erosion(sm)
    for y in range(0,5): layer(sm,y,None); layer(ndimage.binary_erosion(sm,iterations=3),y,'gray_glass'); layer(ndimage.binary_erosion(sm,iterations=4),y,'black_glass'); layer(e&((UU.astype(int)+VV.astype(int))%4==0),y,'post')
    layer(sm,0,'smooth_stone')
    layer(sm,5,'quartz'); layer(sm&(VV.astype(int)%2==0),6,'plate')
    for u,v,k in ((-30,36,1),(-26,44,1),(-30,52,1)): tree(u,v,k,3)
    for u in range(-112,-88):                                                                      # escalator up to the deck, its housing with the red sign
        h=min(9,max(1,(u+112)//2)); box(u,u+1,10,16,0,h,'gray_concrete'); box(u,u+1,10,16,h,h+1,'smooth_stone'); box(u,u+1,10,11,h,h+2,'polished_andesite'); box(u,u+1,15,16,h,h+2,'polished_andesite')
    box(-96,-88,8,18,8,16,'gray_concrete'); box(-96,-88,8,18,16,17,'polished_deepslate')
    for y in (11,13): box(-94,-90,17,18,y,y+1,'red_wool')

def gate():
    # ---- shops
    box(74,168,8,61,75,76,'smooth_stone')
    def wall(s,y,d,L):
        """curtain wall, one colour to a layer: white fins standing free, cyan glass, thin floor lines and mullions, blue glass, a gap, black glass"""
        f=y%5==1
        return {0:'post' if s%3==0 else 'plate' if f else '',1:'cyan_glass',2:'plate' if f else 'light_gray_pane' if s%3==0 else '',3:'blue_glass',4:'plate' if f else '',5:'black_glass'}.get(d)
    def stripe(y): return ('snow' if y%2 else 'plate') , ('snow' if y%2 else 'gray_concrete')     # white bands two rows high with a dark groove between
    def slats(s,y,d,L): return {0:'post' if s%2==0 else '',1:'gray_glass',2:'plate' if y%5==1 else '',3:'black_glass'}.get(d)
    def lobby(s,y,d,L): return 'quartz' if y==16 and d<2 else {0:'post_gray' if s%6==0 else '',1:'cyan_glass' if y%6 else 'smooth_stone',2:'light_gray_pane' if s%6==0 else 'plate' if y%6==0 else '',3:'cyan_glass',4:'',5:'black_glass'}.get(d)
    def front(s,y,d,L):
        if d>s: return None                                                                        # mitred with the side
        if 46<=s<50 and y<57: return {0:'',1:'',2:'plate' if y%5==1 else '',3:'gray_glass',4:'black_concrete'}.get(d)                # dark slot, and beside it a strip of glass between two white uprights, down to the ground
        if 50<=s<56 and y<57: return ('quartz' if d<3 else None) if s in(50,55) else {0:'plate' if y%5==1 else '',1:'cyan_glass',2:'light_gray_pane' if s==52 else '',3:'blue_glass',4:'',5:'black_glass'}.get(d)
        if s<88 and 17<=y<60: return dict(enumerate(stripe(y))).get(d)
        if s<30 and y<17: return lobby(s,y,d,L)
        if s<88 and y<17: return ('gray_concrete' if d<2 else None) if y<3 else {0:'post' if s%2 else '',1:'smooth_stone' if y!=16 else 'gray_concrete',2:'gray_concrete'}.get(d)
        return wall(s,y,d,L)
    def south(s,y,d,L):                                                                            # s runs from the back to the square
        if d>L-1-s: return None
        if s>=36:
            if 17<=y<60:
                if 38<=s<49 and 21<=y<45 and y//3%2: return {0:'',1:'light_gray_pane' if s%3==0 else '',2:'cyan_glass',3:'plate' if y%3==1 else '',4:'black_glass'}.get(d)
                return dict(enumerate(stripe(y))).get(d)
            return lobby(s,y,d,L) if y<17 else wall(L-1-s,y,d,L)
        if s>=25: return slats(s,y,d,L)
        r=(y-8)%4                                                                                  # storeys of dark glass behind thin white eaves
        if y<8: return lobby(s,y,d,L)
        if r==0: return {0:'plate_top' if s<24 else 'quartz',1:'quartz',2:'smooth_stone'}.get(d)
        return {0:'hatch_@' if r==1 and s%6 else 'post' if s%6==0 and r==1 else '',1:'cyan_pane' if r==1 else '',2:'cyan_glass',3:'light_gray_pane' if s%6==3 else '',4:'blue_glass',5:'black_glass'}.get(d)
    face('b',73,169,1,0,76,lambda s,y,d,L:('gray_concrete' if y%5 else 'smooth_stone') if d==0 else None)
    face('r',1,62,168,0,76,wall,6); face('f',73,169,61,0,76,front,6); face('l',1,62,73,0,76,south,6)
    for y in range(0,57):                                                                          # the two uprights stand one metre proud of the wall
        put(123,62,y,'quartz'); put(128,62,y,'quartz')
    # upper volume of blue glass, two metres proud, with white lines running along it and a dark soffit
    box(93,170,56,64,70,79,''); box(93,170,1,64,69,70,'polished_deepslate')
    def band(s,y,d,L):
        if d>min(s,L-1-s): return None
        f=(y-70)%3==0
        return {0:'plate' if f else '',1:'cyan_glass',2:'plate' if f else 'light_gray_pane' if s%4==0 else '',3:'blue_glass',4:'',5:'black_glass'}.get(d)
    face('f',93,171,64,70,80,band,6); face('r',1,65,170,70,80,band,6); face('l',48,65,93,70,80,band,6)
    box(94,170,2,64,79,80,'smooth_stone')
    for u in range(93,171): put(u,64,80,'plate')
    # cantilevered box: white louvres row over row in front of milky glass, a glazed gallery at its foot, a ledge on brackets
    box(70,92,5,43,66,82,'')
    def louvre(s,y,d,L):
        if d>min(s,L-1-s)+1: return None
        if y<69: return {0:'hatch_@' if y==66 else 'post' if s%4==0 else '',1:'cyan_pane' if y==66 else '',2:'cyan_glass',3:'light_gray_pane' if s%4==2 else '',4:'black_glass'}.get(d)
        return {0:'quartz' if y%2 or s in(0,L-1) else 'plate',1:'polished_diorite'}.get(d)
    face('l',5,43,70,66,82,louvre); face('f',70,92,42,66,82,louvre); box(70,92,5,43,64,66,'quartz'); box(71,92,6,42,81,82,'polished_andesite')
    ledge('l',4,44,69,65); ledge('f',69,92,43,65)
    # terrace with its tree behind the glass corner
    box(73,93,43,62,67,80,''); box(74,93,43,61,66,67,'white_concrete')
    for a in range(43,62): put(73,a,67,'cyan_pane' if a%3 else 'post')
    for a in range(74,93): put(a,61,67,'cyan_pane' if a%3 else 'post')
    tree(82,52,67,3)
    # white lattice roof over the corner
    for u in range(80,132):
        for v in range(38,66):
            e=u in(80,131) or v in(38,65)
            put(u,v,84,'quartz' if e or u%4==0 or v%4==1 else 'white_glass')
            if e: put(u,v,83,'arch3' if v==65 else 'arch1' if u==80 else 'arch0' if u==131 else 'arch2')
    for u in (94,112,128):
        for v in (42,60): box(u,u+1,v,v+1,80,84,'quartz')
    def lawn(u0,u1,v0,v1,y):
        garden(u0,u1,v0,v1,y,'grass_block')
    box(94,130,4,37,80,86,'gray_concrete'); box(95,129,5,36,80,85,''); box(94,130,4,37,85,86,'polished_andesite')
    lawn(94,107,4,37,86); lawn(108,119,4,20,86); lawn(108,130,22,37,86); box(120,130,4,21,86,87,'smooth_stone')
    for u in range(121,130,2): box(u,u+1,5,20,87,88,'plate')
    box(110,117,8,13,87,91,'white_concrete'); box(122,125,8,11,87,90,'quartz')
    box(134,152,42,60,80,84,'gray_concrete'); lawn(134,152,42,60,84); box(94,130,38,40,80,81,'spruce_planks')
    lawn(153,169,17,63,80); box(131,169,3,15,80,87,''); face('f',131,168,14,80,87,lambda s,y,d,L:{0:'post' if s%3==0 else 'plate' if y%3==0 else '',1:'cyan_glass',2:'',3:'blue_glass',4:'black_glass'}.get(d)); face('l',3,15,131,80,87,lambda s,y,d,L:'quartz' if d==0 else None)
    for u in range(131,169):                                                                       # deck on the glass pavilion
        for v in range(3,16): put(u,v,87,'quartz' if u in(131,168) or v in(3,15) else ('dripstone','packed_mud','mushroom_stem')[int(rnd(u//2,v//2,5)*3)])
    lawn(131,153,17,41,80)
    # canopy over the square
    for u in range(54,107):
        for v in range(21,74):
            if u>=73 and v<62: continue
            y=17; e=v in(21,73) or u in(54,106) or u==73 and v<62 or v==62 and u>72
            put(u,v,y,'quartz' if e or v%3==0 else 'white_glass'); put(u,v,y-1,'quartz' if e else 'plate_top' if u%4==2 else '')
            if v==73: put(u,74,y,'arch3')
            if u==54: put(53,v,y,'arch1')
    for u,v in ((58,26),(58,47),(58,69),(77,69),(96,69)): box(u,u+1,v,v+1,0,16,'quartz')
    # ---- tower
    top=212
    def up(s,y,d,L):
        f=y>=96 and y%4==0
        if s%2==0 or s==L-1: return {0:'quartz' if s==L-1 else 'post',1:'polished_diorite'}.get(d)
        return {0:'',1:'polished_andesite' if f else 'cyan_glass',2:'smooth_stone' if f else '',3:'gray_glass',4:'black_glass'}.get(d)
    def ew(s,y,d,L):
        if s<3 or s>=L-3: return ('light_gray_pane' if s in(0,L-1) else '') if d==0 else 'cyan_glass' if d<3 else 'black_glass' if d==4 else None        # clear glass corners
        return up(s,y,d,L)
    ns=lambda s,y,d,L:up(s,y,d,L)
    def rear(s,y,d,L):                                                                             # car park with white louvres below, then a dark glass storey
        if y>=95: return ew(s,y,d,L)
        if y==88: return 'quartz' if d<2 else None
        if y>88: return ew(s,y,d,L)
        if y>=40: return {0:'post' if s%2==0 or s==L-1 else '',1:'polished_andesite' if y%4==0 else 'smooth_stone'}.get(d)
        q=y%5
        return ('quartz' if d<2 else None) if q<2 else {0:'post_gray' if s%9==0 else '',1:'qst_gray@' if s%9 else 'smooth_stone',2:'polished_tuff'}.get(d)
    face('l',-35,6,129,0,top,ns); face('r',-35,6,200,0,top,ns); face('f',129,201,5,0,top,ew); face('b',129,201,-35,0,top,rear)
    box(130,200,-34,5,top-7,top-6,'smooth_stone')
    e=rect(129,201,-35,6); layer(e&~rect(130,200,-34,5),top-1,'quartz')
    for u in range(129,201,2): box(u,u+1,-35,-30,top,top+1,'quartz'); box(u,u+1,1,6,top,top+1,'quartz')
    for v in range(-35,6,2): box(129,134,v,v+1,top,top+1,'quartz'); box(196,201,v,v+1,top,top+1,'quartz')
    box(134,196,-30,1,top-2,top-1,'polished_andesite')
    for u in range(138,160,5): box(u,u+4,-26,-3,top-1,top+1,'polished_deepslate'); box(u,u+4,-26,-3,top+1,top+2,'plate')
    for i in range(-10,11):                                                                        # landing field set on its corner
        for j in range(-10,11):
            t=abs(i)+abs(j)
            if t<=10: put(180+i,-15+j,top-1,'white_concrete' if t==10 else 'yellow_wool' if t==8 or t<4 and (abs(i)==1 or i==0 and j==0) else 'lime')

def annex():
    g=fins(3,4,4)
    face('b',204,252,-36,0,54,g); face('f',204,252,4,0,54,g); face('l',-36,5,204,0,54,g); face('r',-36,5,251,0,54,g)
    box(205,251,-35,4,51,52,'grass_block'); layer(rect(204,252,-36,5)&~rect(205,251,-35,4),54,'quartz'); box(205,219,-35,4,52,60,'smooth_stone')

def jp():
    top=192; u0,u1,v0,v1=177,287,14,59
    grid=fins(2,4,20,major=6)
    def front(s,y,d,L):
        """plain grid at the edge, a white frame two metres wide, and inside it the dense grid one metre further out"""
        i=min(s,L-1-s); t=184-y
        if y<20: return 'quartz' if y>=18 and d<3 else {0:'post' if s%3==0 else 'plate' if y%6==0 else '',1:'cyan_glass' if y%6 else 'smooth_stone',2:'light_gray_pane' if s%3==0 else '',3:'blue_glass',4:'',5:'black_glass'}.get(d)
        j=min(i-8,t+1,y-20)                                                                        # rings: thin line, groove, thin line, then the dense field
        if j<0 or i<8: return None if d==0 else grid(s,y,d-1,L)
        if j in(0,2): return 'quartz' if d<2 else None
        if j==1: return {0:'',1:'polished_andesite'}.get(d)
        f=(y-20)%4==0
        if s%2==0: return {0:'post',1:'polished_diorite'}.get(d)
        return {0:'',1:'smooth_stone' if f else 'cyan_glass',2:'smooth_stone' if f else '',3:'blue_glass',4:'black_glass'}.get(d)
    face('f',u0,u1,v1+1,0,top,front,6); face('b',u0,u1-18,v0-1,0,top,front,6); face('b',u1-18,u1,v0+10,0,top,fins(2,4,20,major=6))
    pn=panes(6,4,20)
    def end(s,y,d,L):
        if 19<=s<25: return 'black_concrete' if d==5 else 'gray_concrete' if s in(19,24) else ''
        if y>=180: return 'quartz' if s in(0,18,25,L-1) or y>=top-1 else ('white_concrete' if d==5 else '')                       # open frames at the top
        p=(y-20)%4; e=s in(0,1,18,25,26,L-1,L-2)                                                   # ribbons of blue windows between white bands
        if e: return 'quartz' if d<2 else None
        if p<2: return ('plate' if p==1 else '') if d==0 else 'quartz' if d==1 else 'smooth_stone' if d==2 else None
        return {0:'light_gray_pane' if s%3==0 else '',1:'cyan_glass',2:'light_gray_pane' if s%3==0 else '',3:'cyan_glass',4:'black_glass'}.get(d)
    face('l',v0,v1+1,u0,0,top,end,6); face('r',v0+10,v1+1,u1-1,0,top,end,6)
    box(u0+1,u1-19,v0+1,v1-1,top-8,top-7,'smooth_stone'); box(u1-19,u1-1,v0+11,v1-1,top-8,top-7,'smooth_stone')
    # roof: white caps at the ends, a lattice between them, landing field
    for a in (u0,u1-9): box(a,a+9,v0+10 if a>u0 else v0,34,top,top+3,'quartz'); box(a,a+9,38,v1+1,top,top+3,'quartz')
    e=rect(u0+9,u1-9,v0+(1),v1); layer(e&~rect(u0+11,u1-11,v0+3,v1-2),top,'polished_diorite')
    for u in range(u0+10,u1-10):
        for v in range(v0+3,v1-2):
            if (u%4==0 or v%4==0) and not(u>u1-19 and v<v0+11): put(u,v,top,'polished_diorite')
    box(236,258,26,48,top,top+2,'white_concrete'); box(237,257,27,47,top+2,top+3,'prismarine')
    for i in range(-9,9):
        for j in range(-9,9):
            b=max(abs(i+.5),abs(j+.5)); r=np.hypot(i+.5,j+.5)
            if 7<b<8 or 4.2<r<5.3 or abs(j+.5)<3 and 1<abs(i+.5)<2 or abs(j+.5)<1 and abs(i+.5)<2: put(247+i,37+j,top+2,'orange')
    for u,v in ((u0,v0),(u0,v1),(u1-1,v1),(u1-1,v0+10)): put(u,v,top+3,'red_wool')

def nagoya():
    central(); plaza(); jp(); annex(); gate()
    return G
