"""MoN Takanawa: The Museum of Narratives (Kengo Kuma, 2026), 45 m, 1 block = 1 m.
No survey or drawing of the finished building is open. Length, heights and tilt of the board belts are measured on a frontal photograph from the railway
(9.6 px to the metre, promenade deck = 7 m); depth, plan curves, the western side and the rooms are estimated from oblique views.
x runs to the south, small z is the railway side (east)."""
import math,numpy as np
from scipy import ndimage
from facade import ID,rnd,green
X,Y,Z=160,62,118; G=np.zeros((X,Y,Z),np.uint8); BOX=np.ones((3,3)); CX,CZ=74,64; DECK=7; EDGE=21        # EDGE: outer line of the promenade on the railway side
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); XI,ZI=XX.astype(int),ZZ.astype(int)
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k): G[:,y][m]=ID[k] if k else 0
def er(m,n): return ndimage.binary_erosion(m,BOX,iterations=n) if n>0 else m
def di(m,n): return ndimage.binary_dilation(m,BOX,iterations=n) if n>0 else m
class Belt:
    """one tilted loop with long flat sides: half axes, shift (south, east), height of the lowest board, height of the belt, rise towards south and east, skew of the plan"""
    def __init__(s,a,b,sx,se,y0,h,ts,te,seed,skew=0,e=3.3):
        s.cx,s.cz,s.a,s.b,s.y0,s.h,s.ts,s.te,s.seed=CX+sx,CZ-se,a,b,y0,h,ts,te,seed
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
            v=rnd((q+9*y)//15,y-lo,b.seed,41); k=BACK[int(v*(5 if b.f[x,z]==2 and v<.75 else 10))]              # the railway front is darker, the ends are greener
            put(x,y,z,k if b.D[x,z]==1 else 'black_concrete')
    C={0:np.argwhere(b.D==0),1:np.argwhere(b.D==-1)}
    g=ndimage.gaussian_filter(b.M.astype(float),4); gx,gz=np.gradient(g); flat=np.maximum(abs(gx),abs(gz))>.985*np.hypot(gx,gz)+1e-9
    other=ndimage.binary_dilation(OCC,np.ones((3,1,3))); hy=np.floor(2*b.low(np.arange(0,int(b.P)+2))+.5).astype(int); off=0; i=0
    while off<=2*b.h:
        p=-int(rnd(b.seed,i,1)*18); j=0
        while p<b.P:
            v=rnd(b.seed,i,j,4); kind='half' if v<.66 else 'full' if v<.76 else 'lip' if v<.9 else 'thin'; ln=(14+int(rnd(b.seed,i,j,2)*20)) if kind=='half' else 7+int(rnd(b.seed,i,j,2)*6)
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
FL=[7,13,19,24,31,36,43]
def glazing():
    """teal glass behind dark fins, an air gap, pale curtains and lit rooms"""
    mid=[np.where(b.D<40,b.H+b.h/2,0) for b in (B1,B2,B3,B5)]                                         # the glass changes its plan only behind the middle of a belt, never in view
    e=[er(b.M,2) for b in (B1,B2,B3,B5)]; plan=[(e[0],B1),(e[0]&e[1],B1),(e[1]&e[2],B2),(e[2]&e[3],B3),(er(B4.M,3),B4)]          # right behind the boards of the belt that lies further in
    soft=[ID[k] for k in('gray_pane','leaves','flowers','mangrove_leaves')]
    for y in range(1,44):
        lv=sum((y>m).astype(int) for m in mid); M=np.choose(lv,[p[0] for p in plan]) if y>=DECK else er(B1.M,6); Q=np.choose(lv,[p[1].q for p in plan]); D=np.full(M.shape,9); q_=M
        for d in range(8): e=er(q_,1); D[q_&~e]=d; q_=e
        s=sum(y>=t for t in FL)-1; f0=y-FL[s] if s>=0 else y; band=y+1 in FL; top=y+2 in FL; gal=19<=y<31
        for x,z in np.argwhere(D<8):
            d=D[x,z]; q=int(Q[x,z]); bay=q//12; cur=rnd(bay,s,31)<(.95 if gal else .35); warm=rnd(bay,s,33)<.6
            if d==0: k='black_pane' if q%3==0 else 'light' if q%6==1 and f0 in(1,4) else None
            elif d==1: k='cyan_glass'
            elif d==2: k='gray_pane' if q%6==0 else 'plate_top' if band else 'light' if q%3==1 and f0 in(1,3) else None
            elif d==3: k='polished_deepslate' if band else 'white_wool' if cur and q%12 else 'light_gray_glass'
            elif d==4: k='polished_deepslate' if band else 'light' if q%4==0 and f0==2 else None
            elif d==5: k='oak_planks' if band else 'plate_top' if top else None
            elif d==6: k='oak_planks' if band else 'lamp' if top and warm else None
            else: k='birch_planks' if warm else 'gray_concrete'
            if gal and d==2 and 26<=y<=28 and z<CZ and 40<x<105 and x%9 in(0,1,2): k=('orange_wool','gray_wool','brown_wool','yellow_wool','light_gray_wool','blue_wool','blue_wool')[(105-x)//9%7]     # pictures on the curtain wall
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
    m3=er(B5.M,2); w=er(B4.M,3); y=36; R=m3&~w; G[:,y+1:y+3][np.repeat((R&er(B5.M,3))[:,None],2,1)]=0; lay(y-1,R,'black_concrete'); lay(y,R,'grass_block'); d=ndimage.distance_transform_edt(m3)
    p=(d>7)&(d<11); lay(y,R&p,'birch_planks'); lay(y,R&(d<2.5),'smooth_stone'); lay(y,R&(d>14)&(ZZ<CZ-4),'smooth_stone')
    pool=R&(np.hypot((XX-103)/12,(ZZ-(CZ-25))/8)<1)&(d>2.5); lay(y,pool,'light_blue_terracotta'); lay(y-1,pool,'light_blue_terracotta'); lay(y,er(pool,1),'water')
    for x,z in np.argwhere(R&~p&~pool&(d>=2.5)&~((d>14)&(ZZ<CZ-4))):                                   # beds in drifts of flowers and shrubs
        v=rnd(x//4,z//2,3); t=rnd(x,z,3)
        if t<.7: put(x,y+1,z,'flowers' if v<.35 else ('tuft','fern','allium')[int(t*4.2)] if v<.65 else green(x,y+1,z),False)
    for x in range(40,96,7):
        z=int(CZ-13+4*math.sin(x)); 
        if R[x,z] and d[x,z]>11: tree(x,y+1,z,2,None,2)
    m=er(B4.M,2); y=43; G[:,y+1:y+4][np.repeat(er(B4.M,3)[:,None],3,1)]=0; lay(y-1,m,'black_concrete'); lay(y,m,'grass_block'); d=ndimage.distance_transform_edt(m); lay(y,(d>3)&(d<5),'smooth_stone')
    for x,z in np.argwhere(m&(d<=3)):
        if rnd(x//3,z//3,5)<.4: put(x,y+1,z,'tuft' if rnd(x,z)<.6 else green(x,y+1,z),False)
    z0=CZ+1
    for x in range(50,100):                                                                          # frames with solar panels, as on the photograph
        for z in range(z0-4,z0+3):
            if x%16==0: continue
            put(x,y+3,z,'plate_dark' if z in(z0-4,z0+2) or x%4==0 else 'black_glass')
            if x%8==4 and z in(z0-4,z0+2): [put(x,yy,z,'post_dark') for yy in(y+1,y+2)]
    for x0,x1 in ((60,70),(76,86)):
        for x in range(x0,x1):
            for z in range(z0+6,z0+13):
                for yy in range(y+1,y+4):
                    if x in(x0,x1-1) or z in(z0+6,z0+12) or yy==y+3: put(x,yy,z,'black_concrete' if (x+z)%4 or yy==y+3 else 'gray_concrete')
    for yy in range(y+1,y+7): [put(55+a,yy,z0+4+c,'black_concrete') for a in(0,1) for c in(0,1)]
    for x in (62,96,99): [put(x,yy,z0-6,'chain_y') for yy in range(y+1,y+10)]
    for x,z in ((90,z0-8),(82,z0-9),(94,z0-3)): put(x,y+1,z,'trunk'); put(x,y+2,z,'trunk'); put(x,y+3,z,'trunk'); put(x+1,y+3,z,'leaves'); put(x,y+4,z,'leaves')
def line(x0,x1,z,top,n,seed,out=-1):
    """the same boards along the walkways, in a slow wave; top: height of the upper board"""
    F={(x,z):3 if out>0 else 2 for x in range(x0,x1)}
    for x in range(x0,x1):
        for y in range(max(top-n+1,1),top+1): put(x,y,z,None); put(x,y,z-out,BACK[int(rnd((x+9*y)//15,y,seed)*10)] if y<top else 'black_concrete')
    t=2*top+1; i=0
    while t>2*(top-n)+1 and t>1:
        q=x0-int(rnd(seed,i)*14); j=0
        while q<x1:
            v=rnd(seed,i,j,3); kind='half' if v<.6 else 'full' if v<.78 else 'lip'; ln=13+int(rnd(seed,i,j,2)*15) if kind=='half' else 8+int(rnd(seed,i,j,2)*6)
            c=[(x,z) for x in range(max(q,x0),min(q+ln-1,x1))]
            if c: board(c,[t-1+int(round(1.2*math.sin(x/17+seed))) for x,_ in c],kind,wood(rnd(seed,i,j,4)),F)
            q+=ln; j+=1
        t-=(3,3,2,3)[i%4]; i+=1
def site():
    lay(0,np.ones((X,Z),bool),'stone'); lay(0,(XI%8==0)|(ZI%8==0),'polished_andesite')
    for a,b in ((0,8),(Z-7,Z)):
        lay(0,(ZZ>a)&(ZZ<b),'gray_concrete')
        for x in range(X):
            if x%8<4: put(x,0,(a+b)//2,'white_concrete')
    ZN=CZ+2; lawn=(np.hypot((XX+4)/30,(ZZ-ZN)/27)<1); pave=(XX<44)&(ZZ>EDGE+10)&(ZZ<CZ+34); lay(0,pave,'polished_diorite'); lay(0,pave&(XI%5==0)&(ZI%3==0),'smooth_stone'); lay(0,lawn,'grass_block'); lay(0,di(lawn,1)&~lawn,'smooth_stone')
    for x,z in np.argwhere(lawn):
        if rnd(x,z,7)<.07: put(x,1,z,'tuft')
    for x,z in ((3,ZN+17),(12,ZN+22),(20,ZN+18),(4,ZN-20)): tree(x,1,z,4)
    for x in range(6,150,7): put(x,0,12,'grass_block'); tree(x,1,12,3+int(rnd(x)*2))                    # row of trees and flower beds along the tracks
    for x in range(4,154,8):
        if x>58: tree(x,1,Z-10,3+int(rnd(x,9)*2)); [put(x+a,0,Z-10+c,'grass_block') for a in(-1,0,1) for c in(-1,0,1)]
    for z in (10,11,13):
        for x in range(4,152):
            put(x,0,z,'grass_block')
            if rnd(x//5,z,2)<.75: put(x,1,z,'flowers' if rnd(x//5,3)<.4 else green(x,1,z),False)
    inner=er(B1.M,4); ap=(XX>22)&(ZZ>EDGE)&(ZZ<CZ+10)&~((XX<34)&(ZZ>EDGE+16)); ap|=di(B1.M,3)|(XX>100)&(ZZ>EDGE)&(ZZ<CZ+16); nw=(XX<62)&(ZZ>CZ+24)&(ZZ<CZ+36); ap|=nw
    lay(DECK-1,ap,'light_gray_concrete'); D=ap&~inner; lay(DECK,D,'stone'); lay(DECK,D&(XI%6==0),'polished_andesite')
    e=ap&~er(ap,1)&(XX<X-1)&(XX>1)
    for x,z in np.argwhere(e): put(x,DECK,z,'quartz'); put(x,DECK+1,z,'gray_pane',False)
    for x in range(30,156,12):                                                                       # columns under the promenade, dark shop fronts behind
        for z in (EDGE+3,EDGE+11): [put(x+a,y,z+c,'light_gray_concrete') for a in(0,1) for c in(0,1) for y in range(1,DECK-1)]
    for x in range(118,156): [put(x,y,EDGE+17,'gray_glass' if x%4 else 'black_concrete') for y in range(1,DECK-1)]
    line(23,156,EDGE,8,7,61); line(108,156,CZ+16,8,5,63,1); line(2,62,CZ+36,8,5,64,1); line(2,24,CZ+24,8,5,65)
    # stairs from the promenade to the park: real treads, one landing, parapets of staggered boards that run on from the promenade edge
    T={22:7,21:6,20:5,15:4,14:3,13:2,12:1}; top=lambda x: 7 if x>22 else T.get(x,4 if 15<x<20 else 0); A,B=EDGE+2,EDGE+10
    for x in range(11,24):
        h=top(x)
        for z in range(A,B):
            for y in range(h+1,DECK+4): put(x,y,z,None)
            for y in range(1,h): put(x,y,z,'stone')
            if h: put(x,h,z,'qst_gray0' if x in T else 'polished_andesite')
    for z,o in ((EDGE,-1),(EDGE+1,0),(B,0),(B+1,1)):                                                  # both cheeks: black core inside, boards on the outside
        for x in range(8,24):
            h=top(x)+2
            for y in range(1,DECK+4): put(x,y,z,None)
            for y in range(1,h): put(x,y,z,'black_concrete' if o==0 else None)
            if o==0 and x>9: put(x,h,z,'leaves' if (x//5)%2 else 'flowers')
    for z in (EDGE,B+1):                                                                              # boards in half steps down both cheeks, each one pushed out a little further
        OCC[8:24,:,z]=False
        for i,t in enumerate(range(17,1,-3)):
            a=max(8,next((x for x in range(9,24) if 2*(top(x)+2)>=t),23)-3); m=wood(rnd(z,t,3)); e=24 if t>=2*DECK-1 else min(24,a+9+i%3*2)
            for x in range(a,e): put(x,t//2,z,None)
            board([(x,z) for x in range(a,e)],[t]*(e-a),'half',m,{(x,z):2 for x in range(a,e)})
    for x in range(19,23):                                                                           # glass lift, its door level with the promenade
        for z in range(B+3,B+8):
            c=x in(19,22) and z in(B+3,B+7)
            for y in range(1,12): put(x,y,z,'gray_concrete' if c or (y in(6,7) and (x in(19,22) or z in(B+3,B+7))) else 'light_gray_glass' if x in(19,22) or z in(B+3,B+7) else None)
            put(x,12,z,'gray_concrete')
    for z in range(B+4,B+7):
        for y in (DECK+1,DECK+2): put(22,y,z,None); put(23,y,z,None); put(19,y-DECK,z,None)
        for x in (20,21): put(x,DECK,z,'gray_concrete')
    for x in range(9,19):                                                                            # bed between stairs and lift
        for z in range(B+2,B+7):
            if x+z-B<20 and (x>10 or z<B+5): put(x,1,z,'quartz' if x==9 or z==B+6 else 'grass_block'); (z<B+6 and x>9) and put(x,2,z,'flowers' if rnd(x//3,z//2,7)<.35 else 'leaves')
    for x in (12,16): tree(x,2,B+4,3,None,2)
    for x in range(34,112,13):                                                                       # benches and lamps along the promenade
        for i in range(4): put(x+i,DECK+1,EDGE+3,('lip_birch2','half_birch_top','half_birch_top','lip_birch2')[i],False)
    for x,z in ((30,CZ-14),(33,CZ-6),(29,CZ+1),(32,CZ+8),(36,CZ+17)):                                # cafe tables on the plaza under the belts
        if G[x,1,z]==0: put(x,1,z,'birch_fence'); put(x,2,z,'plate_oak_low'); [put(x+a,1,z+c,'half_birch_bottom',False) for a,c in ((1,0),(-1,0),(0,1))]
    P=CZ+4                                                                                           # approach from the south: glass roof on white frames, young trees
    lay(DECK,(XX>112)&(abs(ZZ-P+1)<.6),'white_concrete')
    for z0,z1 in ((P-22,P-14),(P+9,P+13)):
        for x in range(120,156):
            for z in range(z0,z1):
                edge=z in(z0,z1-1) or x in(120,155); put(x,DECK+1,z,'quartz' if edge else 'grass_block')
                if not edge and rnd(x,z,6)<.8: put(x,DECK+2,z,('leaves','flowers','leaves')[int(rnd(x,z,4)*3)])
        for x in range(123,154,4): sapling(x,DECK+2,z0+2+int(rnd(x,z0)*(z1-z0-4)),4+int(rnd(x)*2))
    for x0,x1,z0,z1 in ((112,131,EDGE+5,EDGE+13),(134,154,EDGE+5,EDGE+15)):
        for x in range(x0,x1):
            for z in range(z0,z1):
                u=((x+.5-(x0+x1)/2)/((x1-x0)/2))**4+((z+.5-(z0+z1)/2)/((z1-z0)/2))**4
                if u<1: edge=u>.62; put(x,DECK+1,z,'quartz' if edge else 'grass_block'); (not edge and rnd(x,z,16)<.75) and put(x,DECK+2,z,'flowers' if rnd(x//3,z//2,5)<.35 else green(x,DECK+2,z))
        for x in range(x0+4,x1-2,5): sapling(x,DECK+2,(z0+z1)//2+x%3-1,5)
    G[110:158,12:20,P+1:P+9]=np.where(np.isin(G[110:158,12:20,P+1:P+9],[ID['leaves'],ID['oak_leaves']]),0,G[110:158,12:20,P+1:P+9])      # no crowns inside the glass roof
    for x in range(112,157):
        for z in range(P+1,P+8): put(x,14,z,'white_concrete' if z==P+7 else 'plate_top' if z==P+1 else 'light_gray_glass')
        if x%6==0: [put(x,y,P+7,'white_concrete') for y in range(DECK+1,14)]; [put(x,13,z,'plate_top') for z in range(P+1,P+7)]
    for x in range(2,60,6): [put(x,y,CZ+27,'white_concrete') for y in range(DECK+1,13)]; [put(x,13,z,'plate_top') for z in range(CZ+27,CZ+33)]
    door=(XX>102)&(XX<116)&(abs(ZZ-P)<8)
    for y in range(DECK+1,11): G[:,y][door]=0
    for z in range(P-7,P+8):
        for y in range(DECK+1,11): put(107,y,z,'black_pane' if z%3==0 else 'light_gray_glass'); put(103,y,z,'lamp' if y==10 and z%3 else 'oak_planks')
def mon():
    lay(0,B1.M,'smooth_stone')
    for b in BELTS: boards(b)
    glazing(); roofs(); site()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<8)&(G>0)&(G!=ID['light'])]=0; return G
