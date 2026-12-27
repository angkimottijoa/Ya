"""MoN Takanawa: The Museum of Narratives (Kengo Kuma, 2026), 45 m, 1.5 blocks = 1 m.
No survey or drawing of the finished building is open. Length, heights and tilt of the board belts are measured on a frontal photograph from the railway
(9.6 px to the metre, promenade deck = 7 m); depth, plan curves, the western side and the rooms are estimated from oblique views.
x runs to the south, small z is the railway side (east)."""
import math,numpy as np
from scipy import ndimage
from facade import ID,rnd,green
X,Y,Z=240,92,178; G=np.zeros((X,Y,Z),np.uint8); BOX=np.ones((3,3)); CX,CZ=111,96; DECK=10; EDGE=32        # EDGE: outer line of the promenade on the railway side
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); XI,ZI=XX.astype(int),ZZ.astype(int)
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k): G[:,y][m]=ID[k] if k else 0
def er(m,n): return ndimage.binary_erosion(m,BOX,iterations=n) if n>0 else m
def di(m,n): return ndimage.binary_dilation(m,BOX,iterations=n) if n>0 else m
class Belt:
    """one tilted loop with long flat sides, in metres: half axes, shift (south, east), height of the lowest board, height of the belt, rise towards south and east, skew of the plan"""
    def __init__(s,a,b,sx,se,y0,h,ts,te,seed,skew=0,e=3.3):
        a,b,sx,se,y0,h,ts,te,skew=(1.5*v for v in(a,b,sx,se,y0,h,ts,te,skew)); s.cx,s.cz,s.a,s.b,s.y0,s.h,s.ts,s.te,s.seed=CX+sx,CZ-se,a,b,y0,h,ts,te,seed
        F=lambda dx,dz: (abs(dx)/a)**e+(abs(dz+skew*dx/a)/b)**e
        dx,dz=XX-s.cx,ZZ-s.cz; s.M=F(dx,dz)<1; s.th=np.arctan2(dz/b,dx/a); t=np.linspace(-np.pi,np.pi,2401); r=np.linspace(.5,1.6,1101)[:,None]
        R=r[np.argmax(F(a*r*np.cos(t),b*r*np.sin(t))>=1,0),0]; p=np.stack([a*R*np.cos(t),b*R*np.sin(t)],1); L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s.P,s.t,s.L=L[-1],t,L; s.q=np.interp(s.th,t,L); s.px=p[:,0]/a; s.pz=-p[:,1]/b
        B=ndimage.gaussian_filter(s.M.astype(float),3); gx,gz=np.gradient(B); s.f=np.where(abs(gx)>abs(gz),np.where(gx<0,1,0),np.where(gz<0,3,2))        # side that looks outwards, for boards with a lip
        s.H=s.low(s.q); s.D=np.full(s.M.shape,99); m=di(s.M,1)
        for d in range(-1,12): e_=er(m,1); s.D[m&~e_]=d; m=e_
    def low(s,q): return s.y0+s.ts*np.clip(np.interp(q,s.L,s.px),-1,1)+s.te*np.clip(np.interp(q,s.L,s.pz),-1,1)
OCC=np.zeros((X,2*Y+4,Z),bool)                                                                       # where boards are, in half blocks
def wood(v): return 'birch' if v<.48 else 'sand' if v<.93 else 'oak'
def piece(kind,m,t,f):
    """block for a board at half level t: slab, full block, thin trapdoor or stairs with a lip; and the half levels it fills"""
    if kind=='full' and t%2==0: return {'birch':'birch_planks','sand':'sandstone','oak':'oak_planks'}[m],2
    if kind=='lip' and t%2==0 and m!='oak': return f'lip_{m}{f}',2
    if kind=='thin' and m!='sand': return f'plate_{m}'+('' if t%2 else '_low'),1
    return f'half_{m}_'+('top' if t%2 else 'bottom'),1
def board(cells,T,kind,m,F,other=None):
    """cells of one board with their half levels; a free half block stays above and below every board"""
    if kind in('full','lip'): T=[int(np.median(T))//2*2]*len(cells)                                   # thick boards are short and level
    if kind=='thin': T=[int(np.median(T))]*len(cells)
    P=[piece(kind,m,t,F[c]) for c,t in zip(cells,T)]
    def free(d): return [t+d>1 and not OCC[x,t+d-1:t+d+n+1,z].any() and not(other is not None and other[x,t+d-1:t+d+n+1,z].any()) for (x,z),t,(k,n) in zip(cells,T,P)]
    ds=(0,) if kind!='half' or other is None else (0,1,-1); d=max(ds,key=lambda d: sum(free(d))-(.3*len(cells) if d else 0)); ok=free(d)
    if sum(ok)<min(6,len(cells)): return
    for (x,z),t,o in zip(cells,T,ok):
        if o: k,n=piece(kind,m,t+d,F[x,z]); put(x,(t+d)//2,z,k); OCC[x,t+d:t+d+n,z]=True
BACK=('black_concrete','black_concrete','black_concrete','leaves','dark_fence','flowers','mangrove_leaves','dark_oak_planks','leaves','black_concrete')
def boards(b):
    """boards half a metre high that climb with the belt in half steps; between them black air, planted troughs, dark rails"""
    H=lambda x,z:(int(round(b.H[x,z])),int(round(b.H[x,z]+b.h)))
    for x,z in np.argwhere((b.D>=1)&(b.D<=2)):
        lo,hi=H(x,z); q=int(b.q[x,z])
        for y in range(lo,hi):
            v=rnd((q+9*y)//19,y-lo,b.seed,41); k=BACK[int(v*(5 if b.f[x,z]==2 and v<.75 else 10))]              # the railway front is darker, the ends are greener
            put(x,y,z,k if b.D[x,z]==1 else 'black_concrete')
    C={0:np.argwhere(b.D==0),1:np.argwhere(b.D==-1)}
    g=ndimage.gaussian_filter(b.M.astype(float),4); gx,gz=np.gradient(g); flat=np.maximum(abs(gx),abs(gz))>.985*np.hypot(gx,gz)+1e-9
    other=ndimage.binary_dilation(OCC,np.ones((3,1,3))); hy=np.floor(2*b.low(np.arange(0,int(b.P)+2))+.5).astype(int); off=0; i=0
    while off<=2*b.h:
        p=-int(rnd(b.seed,i,1)*24); j=0
        while p<b.P:
            v=rnd(b.seed,i,j,4); kind='half' if v<.66 else 'full' if v<.76 else 'lip' if v<.9 else 'thin'; ln=(17+int(rnd(b.seed,i,j,2)*26)) if kind=='half' else 9+int(rnd(b.seed,i,j,2)*8)
            ring=int(rnd(b.seed,i,j,5)<.22); e=1 if rnd(b.seed,i,j,9)<.35 else 0; cells=[(x,z) for x,z in C[ring] if p<=b.q[x,z]<p+ln-e]
            if kind=='lip' and not(cells and len({b.f[c] for c in cells})==1 and all(flat[c] for c in cells)): kind='half'
            if cells and rnd(b.seed,i,j,7)>.05: board(cells,[hy[int(b.q[c])]+off for c in cells],kind,wood(rnd(b.seed,i,j,6)),b.f,other)
            p+=ln; j+=1
        off+=(3,3,2,3,3,4)[(i+b.seed)%6]; i+=1
    for x,z in np.argwhere((b.D>=2)&(b.D<11)):
        lo,hi=int(round(b.H[x,z])),int(round(b.H[x,z]+b.h))
        if b.D[x,z]>2: put(x,lo+1,z,'gray_concrete')
        put(x,hi-1,z,'light_gray_concrete')
        if b.D[x,z]==2: put(x,hi,z,'gray_pane',False)
        elif b.D[x,z]==3 and rnd(int(b.q[x,z])//11,b.seed,42)<(.45 if b.f[x,z]==2 else .85): put(x,hi,z,'flowers' if rnd(int(b.q[x,z])//11,b.seed,43)<.4 else 'leaves',False)
B1=Belt(42.5,32,-7,0,11.6,5.2,1.6,-.3,12,-2); B2=Belt(45,34,2,3,18.4,5,-3.9,.4,13,1); B3=Belt(43,35,3,4,29.2,4.8,-3.8,.4,14,3); B5=Belt(43.5,35.5,3,4.5,32.4,4.6,0,0,16,4); B4=Belt(34,22,1,-10,38.,6,0,0,15,0,2.8)
BELTS=(B1,B2,B5,B3,B4)
FL=[10,19,28,36,46,54,65]
def glazing():
    """teal glass behind dark fins, an air gap, pale curtains and lit rooms"""
    mid=[np.where(b.D<40,b.H+b.h/2,0) for b in (B1,B2,B3,B5)]                                         # the glass changes its plan only behind the middle of a belt, never in view
    e=[er(b.M,2) for b in (B1,B2,B3,B5)]; plan=[(e[0],B1),(e[0]&e[1],B1),(e[1]&e[2],B2),(e[2]&e[3],B3),(er(B4.M,3),B4)]          # right behind the boards of the belt that lies further in
    soft=[ID[k] for k in('gray_pane','leaves','flowers','mangrove_leaves')]
    for y in range(1,66):
        lv=sum((y>m).astype(int) for m in mid); M=np.choose(lv,[p[0] for p in plan]) if y>=DECK else er(B1.M,9); Q=np.choose(lv,[p[1].q for p in plan]); D=np.full(M.shape,9); q_=M
        for d in range(8): e=er(q_,1); D[q_&~e]=d; q_=e
        s=sum(y>=t for t in FL)-1; f0=y-FL[s] if s>=0 else y; band=y+1 in FL; top=y+2 in FL; gal=28<=y<46
        for x,z in np.argwhere(D<8):
            d=D[x,z]; q=int(Q[x,z]); bay=q//16; cur=rnd(bay,s,31)<(.95 if gal else .35); warm=rnd(bay,s,33)<.6
            if d==0: k='black_pane' if q%4==0 else 'light' if q%8==2 and f0 in(1,4) else None
            elif d==1: k='cyan_glass'
            elif d==2: k='gray_pane' if q%6==0 else 'plate_top' if band else 'light' if q%3==1 and f0 in(1,3) else None
            elif d==3: k='polished_deepslate' if band else 'white_wool' if cur and q%16 else 'light_gray_glass'
            elif d==4: k='polished_deepslate' if band else 'light' if q%4==0 and f0==2 else None
            elif d==5: k='oak_planks' if band else 'plate_top' if top else None
            elif d==6: k='oak_planks' if band else 'lamp' if top and warm else None
            else: k='birch_planks' if warm else 'gray_concrete'
            if gal and d==2 and 38<=y<=42 and z<CZ and 60<x<157 and (157-x)%13<5: k=('orange_wool','gray_wool','brown_wool','yellow_wool','light_gray_wool','blue_wool','blue_wool')[(157-x)//13%7]     # pictures on the curtain wall
            put(x,y,z,k,d<=1 and G[x,y,z] in soft and y>=DECK)
def tree(x,y,z,h,kind=None,r=3):
    for i in range(h): put(x,y+i,z,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for c in range(-1,4):
                d=math.sqrt(a*a+b*b+(1.25*(c-.6))**2)
                if (a or b or c>=0) and d<(1.6 if r>2 else 1.0)+1.1*rnd(x+a,y+h+c,z+b): put(x+a,y+h+c,z+b,kind or green(x+a,y,z+b),False)
def sapling(x,y,z,h=5):
    """slender young tree: bare stem, light round crown"""
    for i in range(h): put(x,y+i,z,'trunk' if i<h-1 else 'leaves')
    for a in range(-2,3):
        for b in range(-2,3):
            for c in range(-2,3):
                if math.sqrt(a*a+b*b+c*c*.7)<1.35+.95*rnd(x+a,y+c,z+b): put(x+a,y+h+c,z+b,'leaves' if rnd(x,z)<.5 else 'oak_leaves',False)
def roofs():
    m3=er(B5.M,2); w=er(B4.M,3); y=54; R=m3&~w; G[:,y+1:y+4][np.repeat((R&er(B5.M,3))[:,None],3,1)]=0; lay(y-1,R,'black_concrete'); lay(y,R,'grass_block'); d=ndimage.distance_transform_edt(m3)
    p=(d>10)&(d<15); lay(y,R&p,'birch_planks'); lay(y,R&(d<3),'smooth_stone'); terr=(d>21)&(ZZ<CZ-6); lay(y,R&terr,'smooth_stone')
    pool=R&(np.hypot((XX-154)/18,(ZZ-(CZ-37))/12)<1)&(d>3); lay(y,pool,'light_blue_terracotta'); lay(y-1,pool,'light_blue_terracotta'); lay(y,er(pool,1),'water')
    for x,z in np.argwhere(R&~p&~pool&(d>=3)&~terr):                                                  # beds in drifts of flowers and shrubs
        v=rnd(x//5,z//3,3); t=rnd(x,z,3)
        if t<.7: put(x,y+1,z,'flowers' if v<.35 else ('tuft','fern','allium')[int(t*4.2)] if v<.65 else green(x,y+1,z),False)
    for x in range(60,144,9):
        z=int(CZ-20+6*math.sin(x))
        if R[x,z] and d[x,z]>16 and G[x,y,z]!=ID['water']: tree(x,y+1,z,3,None,2)
    m=er(B4.M,2); y=65; G[:,y+1:y+5][np.repeat(er(B4.M,3)[:,None],4,1)]=0; lay(y-1,m,'black_concrete'); lay(y,m,'grass_block'); d=ndimage.distance_transform_edt(m); lay(y,(d>4)&(d<7),'smooth_stone')
    for x,z in np.argwhere(m&(d<=4)):
        if rnd(x//3,z//3,5)<.4: put(x,y+1,z,'tuft' if rnd(x,z)<.6 else green(x,y+1,z),False)
    z0=CZ+2
    for x in range(75,150):                                                                          # frames with solar panels, as on the photograph
        for z in range(z0-6,z0+5):
            if x%19==0: continue
            put(x,y+4,z,'plate_dark' if z in(z0-6,z0-1,z0+4) or x%5==0 else 'black_glass')
            if x%10==5 and z in(z0-6,z0+4): [put(x,yy,z,'post_dark') for yy in range(y+1,y+4)]
    for x0,x1 in ((90,105),(114,129)):
        for x in range(x0,x1):
            for z in range(z0+9,z0+19):
                for yy in range(y+1,y+6):
                    if x in(x0,x1-1) or z in(z0+9,z0+18) or yy==y+5: put(x,yy,z,'black_concrete' if (x+z)%4 or yy==y+5 else 'gray_concrete')
    for yy in range(y+1,y+10): [put(82+a,yy,z0+7+c,'black_concrete') for a in(0,1,2) for c in(0,1,2)]
    for x in (93,144,148): [put(x,yy,z0-9,'chain_y') for yy in range(y+1,y+14)]
    for x,z in ((135,z0-12),(123,z0-13),(141,z0-9)): [put(x,yy,z,'trunk') for yy in range(y+1,y+5)]; put(x+1,y+4,z,'leaves'); put(x,y+5,z,'leaves'); put(x-1,y+4,z,'leaves')
def line(x0,x1,z,top,n,seed,out=-1):
    """the same boards along the walkways, in a slow wave; top: height of the upper board"""
    F={(x,z):3 if out>0 else 2 for x in range(x0,x1)}
    for x in range(x0,x1):
        for y in range(max(top-n+1,1),top+1): put(x,y,z,None); put(x,y,z-out,BACK[int(rnd((x+9*y)//19,y,seed)*10)] if y<top else 'black_concrete')
    t=2*top+1; i=0
    while t>2*(top-n)+1 and t>1:
        q=x0-int(rnd(seed,i)*14); j=0
        while q<x1:
            v=rnd(seed,i,j,3); kind='half' if v<.6 else 'full' if v<.78 else 'lip'; ln=16+int(rnd(seed,i,j,2)*20) if kind=='half' else 9+int(rnd(seed,i,j,2)*8)
            c=[(x,z) for x in range(max(q,x0),min(q+ln-1,x1))]
            if c: board(c,[t-1+int(round(1.2*math.sin(x/25+seed))) for x,_ in c],kind,wood(rnd(seed,i,j,4)),F)
            q+=ln; j+=1
        t-=(3,3,2,3)[i%4]; i+=1
def site():
    lay(0,np.ones((X,Z),bool),'stone'); lay(0,(XI%10==0)|(ZI%10==0),'polished_andesite')
    for a,b in ((0,12),(Z-11,Z)):
        lay(0,(ZZ>a)&(ZZ<b),'gray_concrete')
        for x in range(X):
            if x%10<5: put(x,0,(a+b)//2,'white_concrete')
    ZN=CZ+3; lawn=(np.hypot((XX+6)/45,(ZZ-ZN)/40)<1); pave=(XX<66)&(ZZ>EDGE+15)&(ZZ<CZ+51); lay(0,pave,'polished_diorite'); lay(0,pave&(XI%6==0)&(ZI%4==0),'smooth_stone'); lay(0,lawn,'grass_block'); lay(0,di(lawn,1)&~lawn,'smooth_stone')
    for x,z in np.argwhere(lawn):
        if rnd(x,z,7)<.07: put(x,1,z,'tuft')
    for x,z in ((5,ZN+26),(18,ZN+33),(30,ZN+27),(6,ZN-30),(20,ZN-24)): tree(x,1,z,5)
    for z in range(15,21):                                                                           # row of trees and flower beds along the tracks
        for x in range(6,228):
            put(x,0,z,'grass_block')
            if z!=18 and rnd(x//6,z,2)<.75: put(x,1,z,'flowers' if rnd(x//6,3)<.4 else green(x,1,z),False)
    for x in range(9,226,9): tree(x,1,18,4+int(rnd(x)*2))
    for x in range(90,230,10): tree(x,1,Z-15,4+int(rnd(x,9)*2)); [put(x+a,0,Z-15+c,'grass_block') for a in(-1,0,1) for c in(-1,0,1)]
    inner=er(B1.M,4); ap=(XX>34)&(ZZ>EDGE)&(ZZ<CZ+15)&~((XX<51)&(ZZ>EDGE+24)); ap|=di(B1.M,4)|(XX>150)&(ZZ>EDGE)&(ZZ<CZ+24); nw=(XX<93)&(ZZ>CZ+36)&(ZZ<CZ+54); ap|=nw
    lay(DECK-1,ap,'light_gray_concrete'); D=ap&~inner; lay(DECK,D,'stone'); lay(DECK,D&(XI%8==0),'polished_andesite')
    e=ap&~er(ap,1)&(XX<X-1)&(XX>1)
    for x,z in np.argwhere(e): put(x,DECK,z,'quartz'); put(x,DECK+1,z,'gray_pane',False)
    for x in range(45,234,16):                                                                       # columns under the promenade, dark shop fronts behind
        for z in (EDGE+4,EDGE+16): [put(x+a,y,z+c,'light_gray_concrete') for a in(0,1) for c in(0,1) for y in range(1,DECK-1)]
    for x in range(177,234): [put(x,y,EDGE+25,'gray_glass' if x%5 else 'black_concrete') for y in range(1,DECK-1)]
    U=DECK+1; line(34,234,EDGE,U,10,61); line(162,234,CZ+24,U,7,63,1); line(3,93,CZ+54,U,7,64,1); line(3,35,CZ+36,U,7,65)
    # stairs from the promenade to the park: real treads, one landing, parapets of staggered boards that run on from the promenade edge
    T={33:10,32:9,31:8,30:7,29:6,23:5,22:4,21:3,20:2,19:1}; top=lambda x: DECK if x>33 else T.get(x,5 if 23<x<29 else 0); A,B=EDGE+2,EDGE+14
    for x in range(18,35):
        h=top(x)
        for z in range(A,B):
            for y in range(h+1,DECK+5): put(x,y,z,None)
            for y in range(1,h): put(x,y,z,'stone')
            if h: put(x,h,z,'qst_gray0' if x in T else 'polished_andesite')
    for z,o in ((EDGE,-1),(EDGE+1,0),(B,0),(B+1,1)):                                                  # both cheeks: black core inside, boards on the outside
        for x in range(13,35):
            h=top(x)+2
            for y in range(1,DECK+5): put(x,y,z,None)
            for y in range(1,h): put(x,y,z,'black_concrete' if o==0 else None)
            if o==0 and x>15: put(x,h,z,'leaves' if (x//5)%2 else 'flowers')
    for z in (EDGE,B+1):                                                                              # boards in half steps down both cheeks, each one pushed out a little further
        OCC[13:35,:,z]=False
        for i,t in enumerate(range(2*DECK+3,1,-3)):
            a=max(13,next((x for x in range(14,35) if 2*(top(x)+2)>=t),34)-3); m=wood(rnd(z,t,3)); e=35 if t>=2*DECK-1 else min(35,a+13+i%3*3)
            for x in range(a,e): put(x,t//2,z,None)
            board([(x,z) for x in range(a,e)],[t]*(e-a),'half',m,{(x,z):2 for x in range(a,e)})
    LX,LZ=(29,33),(B+4,B+9)                                                                          # glass lift, its door level with the promenade
    for x in range(LX[0],LX[1]+1):
        for z in range(LZ[0],LZ[1]+1):
            w=x in LX or z in LZ; c=x in LX and z in LZ
            for y in range(1,DECK+6): put(x,y,z,'gray_concrete' if c or (y in(DECK-1,DECK) and w) else 'light_gray_glass' if w else None)
            put(x,DECK+6,z,'gray_concrete'); not w and put(x,DECK,z,'gray_concrete')
    for z in range(B+5,B+9):
        for y in (DECK+1,DECK+2,DECK+3): put(LX[1],y,z,None); put(LX[1]+1,y,z,None); put(LX[0],y-DECK,z,None)
    for x in range(14,28):                                                                           # bed between stairs and lift
        for z in range(B+2,B+10):
            if x+z-B<30 and (x>15 or z<B+7): e=x==14 or z==B+9; put(x,1,z,'quartz' if e else 'grass_block'); not e and put(x,2,z,'flowers' if rnd(x//3,z//2,7)<.35 else 'leaves')
    for x in (18,24): tree(x,2,B+5,4,None,2)
    for x in range(51,168,16):                                                                       # benches along the promenade
        for i in range(5): put(x+i,DECK+1,EDGE+4,('lip_birch2','half_birch_top','half_birch_top','half_birch_top','lip_birch2')[i],False)
    for x,z in ((45,CZ-21),(50,CZ-9),(44,CZ+2),(48,CZ+12),(54,CZ+25)):                                # cafe tables on the plaza under the belts
        if G[x,1,z]==0: put(x,1,z,'birch_fence'); put(x,2,z,'plate_oak_low'); [put(x+a,1,z+c,'half_birch_bottom',False) for a,c in ((1,0),(-1,0),(0,1))]
    P=CZ+6                                                                                           # approach from the south: glass roof on white frames, young trees
    lay(DECK,(XX>168)&(abs(ZZ-P+1)<.6),'white_concrete')
    for z0,z1 in ((P-33,P-21),(P+13,P+18)):
        for x in range(180,234):
            for z in range(z0,z1):
                edge=z in(z0,z1-1) or x in(180,233); put(x,DECK+1,z,'quartz' if edge else 'grass_block')
                if not edge and rnd(x,z,6)<.8: put(x,DECK+2,z,('leaves','flowers','leaves')[int(rnd(x,z,4)*3)])
        for x in range(184,232,6): sapling(x,DECK+2,z0+2+int(rnd(x,z0)*(z1-z0-4)),5+int(rnd(x)*2))
    for x0,x1,z0,z1 in ((168,197,EDGE+7,EDGE+19),(201,231,EDGE+7,EDGE+22)):
        for x in range(x0,x1):
            for z in range(z0,z1):
                u=((x+.5-(x0+x1)/2)/((x1-x0)/2))**4+((z+.5-(z0+z1)/2)/((z1-z0)/2))**4
                if u<1: edge=u>.68; put(x,DECK+1,z,'quartz' if edge else 'grass_block'); (not edge and rnd(x,z,16)<.75) and put(x,DECK+2,z,'flowers' if rnd(x//3,z//2,5)<.35 else green(x,DECK+2,z))
        for x in range(x0+5,x1-3,6): sapling(x,DECK+2,(z0+z1)//2+x%4-2,6)
    H=DECK+10; box=G[165:237,DECK+1:H+6,P+1:P+12]; box[np.isin(box,[ID['leaves'],ID['oak_leaves']])]=0      # no crowns inside the glass roof
    for x in range(168,236):
        for z in range(P+1,P+12): put(x,H,z,'white_concrete' if z==P+11 else 'plate_top' if z==P+1 else 'light_gray_glass')
        if x%8==0: [put(x,y,P+11,'white_concrete') for y in range(DECK+1,H)]; [put(x,H-1,z,'plate_top') for z in range(P+1,P+11)]
    for x in range(3,90,8): [put(x,y,CZ+40,'white_concrete') for y in range(DECK+1,H-1)]; [put(x,H-1,z,'plate_top') for z in range(CZ+40,CZ+50)]
    door=(XX>153)&(XX<174)&(abs(ZZ-P)<11)
    for y in range(DECK+1,DECK+6): G[:,y][door]=0
    for z in range(P-10,P+11):
        for y in range(DECK+1,DECK+6): put(161,y,z,'black_pane' if z%4==0 else 'light_gray_glass' if not(abs(z-P)<3 and y<DECK+4) else None); put(155,y,z,'lamp' if y==DECK+5 and z%3 else 'oak_planks')
def mon():
    lay(0,B1.M,'smooth_stone')
    for b in BELTS: boards(b)
    glazing(); roofs(); site()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<8)&(G>0)&(G!=ID['light'])]=0; return G
