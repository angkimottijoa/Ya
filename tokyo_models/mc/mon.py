"""MoN Takanawa: The Museum of Narratives (Kengo Kuma, 2026), 45 m, 1 block = 1 m.
No survey or drawing of the finished building is open, so this follows photographs: tilted oval belts of pale boards with plants between them, glass far behind.
Height 45 m and footprint of about 5200 square metres are published; the shift, tilt and spacing of the belts are read off the photographs by eye.
x runs to the south, small z is the railway side (east)."""
import math,numpy as np
from scipy import ndimage
from facade import ID,rnd,green
X,Y,Z=156,60,108; G=np.zeros((X,Y,Z),np.uint8); BOX=np.ones((3,3)); CX,CZ=72,54; DECK=7
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij')
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k): G[:,y][m]=ID[k] if k else 0
def er(m,n): return ndimage.binary_erosion(m,BOX,iterations=n) if n>0 else m
def di(m,n): return ndimage.binary_dilation(m,BOX,iterations=n) if n>0 else m
class Belt:
    """one tilted loop: half axes, shift (south, east), height of the lowest board, number of board lines, tilt towards south and east"""
    def __init__(s,a,b,sx,se,y0,n,ts,te,seed,step=1.45):
        s.cx,s.cz,s.a,s.b,s.y0,s.n,s.ts,s.te,s.seed,s.step=CX+sx,CZ-se,a,b,y0,n,ts,te,seed,step
        dx,dz=XX-s.cx,ZZ-s.cz; s.M=(abs(dx)/a)**2.25+(abs(dz)/b)**2.25<1; s.th=np.arctan2(dz/b,dx/a)
        t=np.linspace(-np.pi,np.pi,2001); r=(abs(np.cos(t))**2.25+abs(np.sin(t))**2.25)**(-1/2.25); p=np.stack([a*r*np.cos(t),b*r*np.sin(t)],1); L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; s.P=L[-1]; s.t,s.L=t,L; s.q=np.interp(s.th,t,L)
    def low(s,th): return s.y0+s.ts*np.cos(th)-s.te*np.sin(th)                                         # -sin = east
    def rings(s): return di(s.M,1)&~s.M,s.M&~er(s.M,1),er(s.M,1)&~er(s.M,2),er(s.M,2)&~er(s.M,3)
def boards(b):
    """long pale boards, each level in itself and set in two interlocking rings, over thin dark rails; the belt climbs from board to board"""
    out,r0,r1,r2=b.rings(); H=b.low(b.th); C=[np.argwhere(r0),np.argwhere(out)]
    for x,z in np.argwhere(r2|r1):                                                                    # shade, planters and slim steel behind the boards
        lo,hi=int(round(H[x,z])),int(round(H[x,z]+b.n)); q=int(b.q[x,z])
        for y in range(lo,hi):
            if r2[x,z]: put(x,y,z,'black_concrete')
            elif rnd(q//8,(y+q//11)//2,b.seed,41)<.2 and y>lo: put(x,y,z,green(x,y,z))
            else: put(x,y,z,('dark_fence','black_concrete','nether_fence','dark_oak_planks')[int(rnd(q//13,y,b.seed,44)**1.3*4)])      # rails and troughs in runs
        if r1[x,z] and rnd(q//9,b.seed,42)<.6: put(x,hi,z,'flowers' if rnd(x//2,z//2,hi)<.2 else green(x,hi,z),False)      # planting along the top of the belt
    for i in range(b.n):
        q=-rnd(b.seed,i,1)*20; j=0
        while q<b.P:
            ln=8+rnd(b.seed,i,j,2)*18; mid=min(max(q+ln/2,0),b.P); y=int(math.floor(b.low(np.interp(mid,b.L,b.t))+i+.5)); ring=(i+j)%2; v=rnd(b.seed,i,j,9); k='sandstone' if rnd(b.seed,i,j,6)<.33 else 'birch_planks'
            for x,z in C[ring] if v>.3 else ():
                if not 0<=b.q[x,z]-q<ln-.5: continue
                if G[x,y,z] or G[x,y-1,z] in WOODS: continue                                         # a dark gap stays between two boards
                nx,nz=(x+.5-b.cx)/b.a**2,(z+.5-b.cz)/b.b**2; f=(1 if nx>0 else 0) if abs(nx)>abs(nz) else (3 if nz>0 else 2)
                put(x,y,z,k if v>.68 else ('lip_sand' if k=='sandstone' else 'lip_birch')+str(f) if v>.38 else 'plate_birch')      # full board, board with a lip, now and then a thin one
            q+=ln+(1.5 if v>.3 else 0); j+=1
    floor=er(b.M,2)&~er(b.M,10)
    for x,z in np.argwhere(floor):
        lo,hi=int(round(H[x,z])),int(round(H[x,z]+b.n))
        if er3[b.seed][x,z]: put(x,lo+1,z,'gray_concrete')
        put(x,hi-1,z,'spruce_planks' if b.seed==13 else 'smooth_stone'); 
    e=er(b.M,2)&~er(b.M,3)
    for x,z in np.argwhere(e): put(x,int(round(H[x,z]+b.n)),z,'light_gray_pane' if int(b.q[x,z])%7 else 'post_gray',False)
WOODS=[ID[k] for k in ID if k in('birch_planks','sandstone') or k.startswith('lip_')]
# measured on a frontal photograph from the railway (9.6 px to the metre, deck = 7 m): southern and northern end, height at both ends
SK=Belt(47.5,34,-1,-1,3.2,4,1.3,0,11)                                                                   # skirt along the promenade
B1=Belt(42,33,-5,0,12.,5,1.9,-.4,12); B2=Belt(45,35.5,2,4,20.8,5,-2.4,.5,13); B3=Belt(43,36,3,5,28.9,3,-2.7,.5,14); B5=Belt(43.5,36.5,3,5.5,33.4,3,0,0,16); B4=Belt(33.5,23,1,-9,37.6,6,0,0,15)
BELTS=(SK,B1,B2,B3,B5,B4); er3={b.seed:er(b.M,4) for b in BELTS}
def level(y): return B1 if y<20 else B2 if y<30 else B5 if y<37 else B4
FL=[7,13,18,26,32,37,43]
def glazing():
    for y in range(1,44):
        b=level(y); M=er(b.M,4) if y>=DECK else er(SK.M,5); D=np.full(M.shape,9); q_=M
        for d in range(8): e=er(q_,1); D[q_&~e]=d; q_=e
        s=sum(y>=t for t in FL)-1; f0=y-FL[s] if s>=0 else y; band=y+1 in FL; top=y+2 in FL
        for x,z in np.argwhere(D<8):
            d=D[x,z]; q=int(b.q[x,z]); bay=q//9; cur=rnd(bay,s,31)<.45; warm=rnd(bay,s,33)<.55
            if d==0: k='black_pane' if q%3==0 else 'light' if q%3==1 and f0 in(1,4) and q%2 else None        # dark fins in front of the glass
            elif d==1: k='light_gray_glass'
            elif d==2: k='gray_pane' if q%6==0 else 'plate_top' if band else 'light' if q%6==3 and f0==2 else None
            elif d==3: k='polished_deepslate' if band else 'light_blue_glass'
            elif d==4: k='polished_deepslate' if band else 'white_wool' if cur and q%9 else 'light' if q%4==0 and f0==2 else None      # pale curtains
            elif d==5: k='oak_planks' if band else 'plate_top' if top else None
            elif d==6: k='oak_planks' if band else 'lamp' if top and warm else None
            else: k='birch_planks' if warm else 'gray_concrete'
            put(x,y,z,k,False)
def tree(x,y,z,h,kind=None,r=3):
    for i in range(h): put(x,y+i,z,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for c in range(-1,4):
                d=math.sqrt(a*a+b*b+(1.25*(c-.6))**2)
                if (a or b or c>=0) and d<1.6+1.1*rnd(x+a,y+h+c,z+b): put(x+a,y+h+c,z+b,kind or green(x+a,y,z+b),False)
def sapling(x,y,z):
    for i in range(4): put(x,y+i,z,'trunk')
    put(x,y+4,z,'leaves')
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
        if rnd(x+a,z+b,71)<.55: put(x+a,y+2+int(rnd(x+a,z+b,72)*3),z+b,'leaves',False)
def roofs():
    m3=er(B5.M,2); w=er(B4.M,3); y=36; R=m3&~w; G[:,y+1:y+5][np.repeat((R&er(B5.M,3))[:,None],4,1)]=0; lay(y,R,'grass_block'); lay(y-1,R,'black_concrete'); d=ndimage.distance_transform_edt(m3); p=R&((d>5)&(d<9)|(d<2.2)); lay(y,p,'spruce_planks'); lay(y,R&(d<2.2),'smooth_stone')
    pool=R&(np.hypot((XX-101)/11,(ZZ-28)/6)<1)&(d>2.5); lay(y,pool,'light_blue_terracotta'); lay(y,er(pool,1),'water'); lay(y-1,pool,'light_blue_terracotta')
    for x,z in np.argwhere(R&~p&~pool):                                                              # beds in drifts, shrubs towards the wall
        v=rnd(x//3,z//2,3); t=rnd(x,z,3)
        if t<.75: put(x,y+1,z,'flowers' if v<.3 else ('tuft' if v<.5 else green(x,y+1,z)),False)
        if x%8==4 and z%7==3 and d[x,z]>9 and z>40: tree(x,y+1,z,2,None,2)
    m=er(B4.M,2); y=43; G[:,y+1:y+5][np.repeat(er(B4.M,3)[:,None],4,1)]=0; lay(y-1,m,'black_concrete'); lay(y,m,'grass_block'); d=ndimage.distance_transform_edt(m); lay(y,(d>3)&(d<5),'smooth_stone')
    for x,z in np.argwhere(m&(d<=3)):
        if rnd(x//3,z//3,5)<.45: put(x,y+1,z,'tuft' if rnd(x,z)<.5 else green(x,y+1,z),False)
    for x in range(50,98,8): sapling(x,y+1,48)
    box=(XX>58)&(XX<92)&(ZZ>59)&(ZZ<73)                                                               # dark plant screens, frames for solar panels, flue and masts as seen on the photograph
    for yy in range(y+1,y+3): lay(yy,box&~er(box,1),'gray_concrete' if yy==y+1 else 'black_concrete')
    lay(y+2,er(box,1),'gray_concrete')
    for x in range(52,96):
        for z in (50,51,52,53,54): put(x,y+3,z,'plate_dark') if z in(50,54) or x%4==0 else put(x,y+3,z,'black_glass')
        if x%8==4: [put(x,yy,z,'post_dark') for z in(50,54) for yy in(y+1,y+2)]
    for yy in range(y+1,y+6): [put(54+a,yy,60+c,'black_concrete') for a in(0,1) for c in(0,1)]
    for x in (60,92): [put(x,yy,57,'chain_y') for yy in range(y+1,y+9)]
def site():
    lay(0,np.ones((X,Z),bool),'smooth_stone'); lay(0,(ZZ<9),'gray_concrete'); lay(0,(ZZ>99),'gray_concrete')
    for x in range(X):
        for z in (4,103):
            if x%8<4: put(x,0,z,'white_concrete')
        if 100<x<140: [put(x,0,z,'red_terracotta') for z in range(1,4)]
    lawn=(np.hypot((XX+2)/30,(ZZ-54)/40)<1)&~di(SK.M,6); lay(0,lawn,'grass_block'); lay(0,di(lawn,2)&~lawn&~di(SK.M,3),'polished_andesite')
    for x,z in np.argwhere(lawn):
        if rnd(x,z,7)<.08: put(x,1,z,'tuft')
    for x,z in ((6,88),(16,86),(24,78),(3,60)): tree(x,1,z,5)
    for x in range(20,128,6):
        for z in (12,96):
            if not di(SK.M,4)[x,z]: put(x,0,z,'grass_block'); tree(x,1,z,4)
    for z in (11,12,13):
        for x in range(18,130):
            if not di(SK.M,3)[x,z]: put(x,0,z,'grass_block'); put(x,1,z,'flowers' if rnd(x,z)<.2 else green(x,1,z),False) if rnd(x,z,2)<.55 else None
    ap=di(SK.M,0)|((XX>100)&(abs(ZZ-60)<17)); inner=er(B1.M,3)                                              # promenade deck leading in from the south
    lay(DECK-1,ap,'smooth_stone'); lay(DECK,ap&~inner,'smooth_stone'); lay(DECK,ap&~inner&((XX.astype(int)%6==0)|(ZZ.astype(int)%6==0)),'polished_andesite'); lay(DECK,ap&((abs(ZZ-60)<1)&(XX>100)),'white_concrete')
    e=ap&~er(ap,1)&(XX<X-1)&(XX>1); lay(DECK,e,'quartz'); 
    for x,z in np.argwhere(e):
        if G[x,DECK+1,z]==0: put(x,DECK+1,z,'light_gray_pane')
    for x in (124,142):                                                                              # V-shaped piers of the bridge
        for z in (50,70):
            for y in range(0,DECK-1):
                for dz in (-1,1): [put(x+a,y,z+dz*(y//2),'light_gray_concrete') for a in(0,1,2)]
    for z0,z1 in ((44,49),(71,76)):                                                                  # planted beds with young trees beside the path
        for x in range(118,154):
            for z in range(z0,z1): edge=z in(z0,z1-1) or x in(118,153); put(x,DECK+1,z,'quartz' if edge else 'moss_block'); (put(x,DECK+2,z,('leaves','fern','tuft','oak_leaves')[int(rnd(x,z,4)*4)]) if not edge and rnd(x,z,6)<.75 else None)
        for x in range(121,152,5): sapling(x,DECK+2,(z0+z1)//2)
    for x in range(112,155):                                                                         # glass roof on white frames along the path
        h=14+max(0,(x-128))//9
        for z in range(62,70):
            put(x,h,z,'white_concrete' if z in(62,69) and False else 'plate_top' if z in(62,69) else 'light_gray_glass' if x%6 else 'white_glass')
        if x%6==0:
            for y in range(DECK+1,h): put(x,y,69,'white_concrete')
            [put(x,h-1,z,'plate_top') for z in range(62,69)]
    pf=(XX>20)&(XX<44)&(ZZ>19)&(ZZ<46); lay(DECK-1,pf,'smooth_stone'); lay(DECK,pf,'smooth_stone')       # landing and stairs down to the park, north-eastern corner
    for i in range(18):
        x=21-i; h=DECK-i//2
        for z in range(23,31):
            for y in range(1,14): put(x,y,z,None)
            if h>0: [put(x,y,z,'smooth_stone') for y in range(1,h+1)]
            if h>0 and i%2: put(x,h,z,'qst_gray1' if False else 'smooth_stone')
        if h>0: put(x,h+1,30,'post_gray'); put(x,h+1,26,'post_gray')
    def line(x0,x1,z,h0,h1,n,seed):
        """straight run of the same boards along walkways and stairs, falling from h0 to h1"""
        for i in range(n):
            q=x0-rnd(seed,i)*9; j=0
            while q<x1:
                ln=6+rnd(seed,i,j,2)*9; y=int(math.floor(h0+(h1-h0)*min(max((q+ln/2-x0)/(x1-x0),0),1)+i+.5)); v=rnd(seed,i,j,3); zz=z-(i+j)%2
                for x in range(max(int(q),x0),min(int(q+ln-.5),x1)):
                    if y>0 and v>.25: put(x,y,zz,('sandstone' if v>.8 else 'birch_planks') if v>.6 and not(G[x,y-1,zz] in WOODS) else ('lip_sand3' if v<.4 else 'lip_birch3'),False)
                    if y>0: put(x,y,z+1,'dark_fence',False)
                q+=ln+1; j+=1
    line(3,22,21,.2,7.,4,61); line(22,40,20,7.,5.,4,62); line(112,154,42,3.,3.,5,63)
    for x in range(X-2): 
        if G[x,DECK,77]: put(x,DECK-1,78,'lip_birch2')
    lay(0,(XX<22)&(ZZ>31)&(ZZ<80)&~lawn,'polished_andesite')
    door=(XX>104)&(XX<120)&(abs(ZZ-60)<8)                                                              # entrance under the lowest belt
    for y in range(DECK+1,11): G[:,y][door]=0
    for z in range(53,68):
        for y in range(DECK+1,12): put(108,y,z,'white_pane' if z%3==0 else 'light_gray_glass' if y<11 else 'black_concrete'); put(105,y,z,'lamp' if y==10 and z%3 else 'dark_oak_planks')
def mon():
    lay(0,SK.M,'smooth_stone')
    for b in BELTS: boards(b)
    glazing(); roofs(); site()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<8)&(G>0)&(G!=ID['light'])]=0; return G
