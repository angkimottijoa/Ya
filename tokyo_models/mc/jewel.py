"""Jewel Changi Airport, Singapore (Safdie Architects, 2019), 1 block = 1 m, with the control tower that stands south of it.
Outline, valley, level heights and the curve of the roof are measured on the published level 5 plan and section; place and height of the tower come from the open map.
x runs along Terminal 1, z away from it (the terminal is in the north); the centre of the oval is (0,0), the oculus 11 m south of it. y = 0 is the ground surface. The Skytrain is left out on purpose."""
import math,os,numpy as np
from facade import ID,rnd
CX,CZ=130,100; X,Y,Z=261,86,252; G=np.zeros((X,Y,Z),np.uint8)
A,B=102.5,75.; OZ=11; R0=6.5; LV=[0,6,11,16,25]                                     # half axes, oculus, floors
GLASS,LINE=os.environ.get('JG','light_gray_glass'),os.environ.get('JL','white_concrete')
xs=np.arange(X)-CX; zs=np.arange(Z)-CZ; XX,ZZ=np.meshgrid(xs,zs,indexing='ij')
def put(x,y,z,k):
    x,y,z=int(round(x))+CX,int(round(y)),int(round(z))+CZ
    if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
def box(x0,x1,y0,y1,z0,z1,k): G[max(x0+CX,0):x1+CX+1,max(y0,0):y1+1,max(z0+CZ,0):z1+CZ+1]=ID[k] if k else 0
def lay(m,y,k):
    if 0<=y<Y: G[:,y][m]=ID[k] if k else 0
# ---------------------------------------------------------------- roof
def reach(c,s):
    """distance from the oculus to the widest outline in direction (c,s)"""
    a=c*c/A**2+s*s/B**2; b=2*s*OZ/B**2; e=OZ**2/B**2-1; return (-b+np.sqrt(b*b-4*a*e))/(2*a)
def crest(c,s): return .52*reach(c,s)
def prof(R,rc,r):
    """height of the glass at distance r from the oculus"""
    t=np.clip((r-R0)/(rc-R0),0,1); u=np.clip((r-rc)/(R-rc),0,1)
    return np.where(r<rc,24.6+12.4*(1-(1-t)**2.4),11+26*np.sqrt(np.clip(1-u*u,0,1)))
def tau(R,rc,t):
    """point of the profile, t = 0 rim of the oculus .. 1 crest .. 2 widest outline .. 3 ground"""
    r=np.where(t<1,R0+(rc-R0)*t,np.where(t<2,rc+(R-rc)*np.sin((t-1)*np.pi/2),R)); y=prof(R,rc,np.minimum(r,R)); 
    lo=t>2; y=np.where(lo,11*(3-t),y); r=np.where(lo,R-1.8*(1-y/11)**2,r); return r,np.where(lo,11*(3-t),y)
N=int(os.environ.get('JN','48')); RS=float(os.environ.get('JR','2'))                     # nodes round the outline, ring spacing
_t=np.linspace(0,3,3001); _r,_y=tau(87.,45.,_t); _ds=np.hypot(np.diff(_r),np.diff(_y)); _K=np.concatenate([[0],np.cumsum(.577*N/(2*np.pi*(_r[1:]+_r[:-1])/2)*_ds)])
K=lambda t: np.interp(t,_t,_K); T=lambda k: np.interp(k,_K,_t)                      # K: count of half cells, so that the triangles stay equal-sided
K4=round(float(np.interp(25,_r[:1001],_K[:1001]))/4)*4; K8=round(float(np.interp(11.5,_r[:1001],_K[:1001]))/4)*4; K2=round(float(np.interp(57,_r[1000:1700],_K[1000:1700])))
GATE=[(0,-1,27,23),(0,1,15,19),(-.94,.34,13,18),(.94,.34,13,18)]                     # gateway gardens: direction, half width, height of the arch
def gate(x,y,z):
    """how far inside an arch (1 = middle, 0 = rim), the arches lie on the skin"""
    g=np.full(np.shape(x),-9.)
    for a,b,w,h in GATE:
        n=math.hypot(a,b); a,b=a/n,b/n; d=x*a+z*b; q=np.abs(-x*b+z*a)/w; g=np.where((d>30),np.maximum(g,1-np.sqrt(q*q+(y/h)**2)),g)
    return g
def level(k): return np.where(k<K8-1e-6,8,np.where(k<K4-1e-6,4,np.where(k<K2-1e-6,2,1)))
def shell():
    ph=np.linspace(0,2*np.pi,5200,endpoint=False); c,s=np.cos(ph),np.sin(ph); R,rc=reach(c,s),crest(c,s)
    def mark(P,t,k,out=0):
        r,y=tau(R_(P),C_(P),t); x,z=r*np.cos(P),r*np.sin(P)+OZ; g=gate(x,y,z); r=np.where(g>0.0,r-np.where(g>.06,2,1)*(1-y/40),r); x,z=r*np.cos(P),r*np.sin(P)+OZ
        q=np.stack([np.round(x).astype(int)+CX,np.round(y).astype(int),np.round(z).astype(int)+CZ],1)
        if out:                                                                        # thin line: drop the inner corners of its stairs
            L=[]
            for v in q.tolist():
                if L and v==L[-1]: continue
                if len(L)>1 and max(abs(v[i]-L[-2][i]) for i in range(3))<=1: L[-1]=v
                else: L.append(v)
            q=np.array(L)
        G[q[:,0],q[:,1],q[:,2]]=k if np.isscalar(k) else k(x,y,z,g)
    R_=lambda P: reach(np.cos(P),np.sin(P)); C_=lambda P: .52*R_(P)
    for t in np.linspace(0,3,900):                                                     # glass, silver panels low down
        kk=K(t); L=float(level(kk)); p1=ph*N/(2*np.pi)+kk; p2=ph*N/(2*np.pi)-kk
        h=(np.floor(p1/L)*7919+np.floor(p2/L)*104729+math.floor(kk*2/L)*1299709).astype(np.int64)%9973/9973
        def kind(x,y,z,g): return np.where((g<0)&(h>np.clip((y-9)/13,0,1)),ID[os.environ.get('JP','clay')],ID[GLASS])
        mark(ph,np.full_like(ph,t),kind)
    ks=np.linspace(0,K(3.),1500)
    for sg in (1,-1):                                                                  # two families of spirals
        for m in range(N):
            L=level(ks); on=np.abs((m/L)-np.round(m/L))<1e-6; k_=ks[on]
            P=(m-sg*k_)*2*np.pi/N; mark(P,T(k_),ID[LINE],1)
    k=0.
    while k<K(3.):                                                                     # rings
        mark(ph,np.full_like(ph,float(T(k))),ID[LINE],1); k+=float(level(k))/2*RS
    mark(ph,np.full_like(ph,3.),ID[LINE])
    for a in np.linspace(0,2*np.pi,4000):                                              # broad rims of the arches
        for gx,gz,w,h in GATE:
            if a>np.pi: break
            n=math.hypot(gx,gz); ux,uz=gx/n,gz/n; q=w*math.cos(a); y=h*math.sin(a); d=40.
            P=None
            for d in np.arange(50,104,.5):                                             # where this line of the arch meets the skin
                x,z=ux*d-uz*q,uz*d+ux*q; r=math.hypot(x,z-OZ); f=math.atan2(z-OZ,x); RR=float(reach(math.cos(f),math.sin(f))); yy=float(prof(RR,.52*RR,min(r,RR)))
                if r>=RR-(1.8*(1-y/11)**2 if y<11 else 0) or (y>11 and yy<=y): P=(x,z); break
            if P: put(P[0],y,P[1],LINE)
    for a in np.linspace(0,2*np.pi,200):                                               # rim of the oculus
        for r in (6,7): put(r*math.cos(a),24,OZ+r*math.sin(a),'light_gray_concrete')
def tops():
    dx,dz=XX,ZZ-OZ; r=np.hypot(dx,dz)+1e-9; R=reach(dx/r,dz/r); top=prof(R,.52*R,np.minimum(r,R)); return r,R,np.where(r<R0+1.8,23,top)
r_,R_,TOP=tops(); PHI=np.arctan2(ZZ-OZ,XX)
def within(y,d=1.6): return r_<R_-d-(1.8*(1-min(y,11)/11)**2) if y<=11 else (r_<R_-d)&(TOP>y+d*.8)
# ---------------------------------------------------------------- valley
_c,_s=np.cos(PHI),np.sin(PHI); el=lambda a,b:(np.abs(_c/a)**2.3+np.abs(_s/b)**2.3)**(-1/2.3)
FOOT=el(22,20); BROW=np.where(_s<0,el(53,41),el(53,38)); Q=(r_-FOOT)/(BROW-FOOT)       # 0 valley floor .. 1 edge of the park
STEP=[(0,3),(.125,6),(.27,8),(.38,11),(.53,13),(.63,16),(.77,19),(.88,22),(1,25)]        # terraces; 6, 11 and 16 carry the walks of the floors
def terr():
    h=np.zeros_like(Q)
    for q,v in STEP: h=np.where(Q>=q,v,h)
    return h
TH=terr(); NC=(np.abs(XX)<np.where(ZZ<-22,5+(-22-ZZ)*.12,5))&(ZZ<OZ)&(ZZ>-36); CAN=NC|(np.abs(ZZ-OZ-1)<4)|((np.abs(XX)<4)&(ZZ>OZ)&(Q<.3))
RHO=np.sqrt((XX/66)**2+((ZZ+3)/50)**2)                                                  # the shopping street: two crescents between the valley and the outer shops
HALL=(np.abs(XX)<11)&(ZZ<=-33)&(ZZ>-66)                                                # tall planted hall between the gateway and the valley, under the event plaza
def street(d=.115): return (np.abs(RHO-1)<d)&(np.abs(XX)>33)&(ZZ>-44)&(ZZ<36)
def edge(m): return m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1))
def grow(m,n=1):
    for _ in range(n): m=m|np.roll(m,1,0)|np.roll(m,-1,0)|np.roll(m,1,1)|np.roll(m,-1,1)
    return m
RN=np.vectorize(rnd)
R1,R2,R3=RN(XX+500,ZZ+500,3),RN(XX+500,ZZ+500,17),RN(XX//3+300,ZZ//3+300,5)
def leaf(v): return ('jungle_leaves','oak_leaves','mangrove_leaves','dark_oak_leaves','leaves')[min(int(v*5),4)]
def free(x,y,z):
    x,y,z=x+CX,y,z+CZ; return 0<=x<X and 0<y<Y and 0<=z<Z and G[x,y,z]==0
def leafy(x,y,z,k):
    if free(x,y,z): put(x,y,z,k)
def palm(x,y,z,h):
    for c in range(h): put(x,y+c,z,'trunk')
    t=y+h
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
        leafy(x+a,t,z+b,'jungle_leaves'); leafy(x+2*a,t,z+2*b,'jungle_leaves'); leafy(x+3*a,t-1,z+3*b,'jungle_leaves')
    for a,b in ((1,1),(1,-1),(-1,1),(-1,-1)): leafy(x+a,t,z+b,'jungle_leaves'); leafy(x+2*a,t-1,z+2*b,'jungle_leaves')
    leafy(x,t,z,'jungle_leaves')
def tier(x,y,z,h,s):
    """slender tree with flat separate layers of leaves, as they stand on the terraces"""
    for c in range(h): put(x,y+c,z,'trunk')
    c=h; w=1
    while c>=max(3,h-7):
        rr=(1.2,2.3,2.7,2.2)[min(w-1,3)]
        for a in range(-3,4):
            for b in range(-3,4):
                if a*a+b*b<=rr*rr*(.7+.6*rnd(x+a,c,z+b)): leafy(x+a,y+c,z+b,'oak_leaves' if rnd(x,z,s)<.6 else 'mangrove_leaves')
        c-=2; w+=1
def broad(x,y,z,h,r=4.2):
    """rain tree: forked trunk, wide flat crown"""
    for c in range(h-1): put(x,y+c,z,'trunk')
    for a,b in ((1,0),(-1,0),(0,1),(0,-1)): leafy(x+a,y+h-2,z+b,'bark'); leafy(x+2*a,y+h-1,z+2*b,'bark')
    n=int(r)+1
    for c in range(-1,2):
        for a in range(-n,n+1):
            for b in range(-n,n+1):
                if a*a+b*b<=(r-(1.3 if c==1 else .9 if c==-1 else 0))**2*(.72+.5*rnd(x+a,c,z+b)) and not (c==-1 and a*a+b*b<4): leafy(x+a,y+h+c,z+b,'jungle_leaves' if rnd(x+a,c+9,z+b)<.35 else 'leaves')
def shrub(m,y,dens=.6):
    """thick planting on the cells of m, y = height or map of heights"""
    for i,j in np.argwhere(m):
        v=R2[i,j]; x,z=i-CX,j-CZ; yy=int(y[i,j]) if hasattr(y,'shape') else y
        if v>dens: continue
        w=R3[i,j]
        if G[i,yy,j]: continue
        G[i,yy,j]=ID['fern' if v<.12 else 'tuft' if v<.17 else 'flowers' if v<.2 else leaf(w)]
        if v>.42 and G[i,yy+1,j]==0 and v>.2: G[i,yy+1,j]=ID[leaf(w)] if v>.5 else ID['fern'] if G[i,yy,j]==ID['grass_block'] else ID[leaf(w)]
def valley():
    for y in range(0,25):                                                              # planters: dark walls, soil on top, hollow behind
        m=(Q>=0)&(Q<1.06)&(TH>=y)&(TH<=y+2)&~CAN&(TH>0); lay(m,y,'polished_deepslate' if y%3 else 'deepslate_tiles')
    walk=np.zeros_like(Q,bool)
    for a,b,v in ((.125,.27,6),(.38,.53,11),(.63,.77,16)):
        w=(Q>=a)&(Q<b)&~CAN; walk|=w
        lay(w,v,'smooth_stone'); e=w&(Q<a+1.1/(BROW-FOOT)); lay(e,v,'polished_andesite'); lay(e,v+1,'light_gray_pane')
    pl=(Q>=0)&(Q<1)&~CAN&~walk; W=pl.copy()
    for y in range(3,23): lay(pl&(TH==y),y,'grass_block')
    lip=pl&(np.roll(TH,1,0)<TH)|pl&(np.roll(TH,-1,0)<TH)|pl&(np.roll(TH,1,1)<TH)|pl&(np.roll(TH,-1,1)<TH)
    for y in range(3,23): lay(lip&(TH==y),y,'cobbled_deepslate')
    n=0; T_=[]
    for i,j in sorted(np.argwhere(pl&~lip).tolist(),key=lambda p:rnd(p[0],p[1],77)):     # trees with their own room
        if any((i-a)**2+(j-b)**2<17 for a,b in T_): continue
        room=int(min(TOP[i,j]-TH[i,j]-2,99))
        if room<5 or (abs(i-CX)<9 and j>CZ+OZ): continue
        T_.append((i,j)); h=min(6+int(6*rnd(i,j,5)),room-1)
        (palm if rnd(i,j,8)<.3 else tier)(i-CX,int(TH[i,j])+1,j-CZ,h,*((3,) if rnd(i,j,8)>=.3 else ()))
    shrub(pl,TH+1,.8)
    # valley floor, pool and the Rain Vortex
    fl=(Q<0)|(CAN&(Q<1.05)|NC); lay(fl,0,'andesite'); lay(fl&(R1<.45),0,'smooth_stone')
    r=np.hypot(XX,ZZ-OZ); 
    lay(r<16.4,0,'black_concrete'); lay((r<16.4)&(r>=15.4),1,'polished_deepslate'); lay(r<15.4,1,'polished_deepslate'); lay((r<15.4),2,'water'); lay((r<16.4)&(r>=15.4),2,'half_tile_bottom')
    lay((r<9.6)&(r>=8.6),2,'smooth_stone'); lay(r<8.6,1,'black_concrete')
    for a in range(400):                                                               # the falling water: separate strands, a little narrower below
        a=a*math.pi/200
        for y in range(3,24):
            f=(24-y)/21; rr=6.1-.9*math.sqrt(f); x,z=rr*math.cos(a),OZ+rr*math.sin(a); i=int(a/math.pi*18)
            put(x,y,z,'white_pane' if rnd(i,y//5,3)<.75 else 'light_blue_pane' if rnd(i,y//4,4)<.45 else 'white_pane')
    lay((r<6.6)&(r>4),2,'white_glass')
    for y in range(1,25):                                                              # canyon walls
        w=grow(CAN)&~CAN&(TH>=y)&(Q>=0)&((Q<1.02)|grow(NC))&~((ZZ<-35)&(np.abs(XX)<7)); lay(w,y,'polished_deepslate' if y%3 else 'deepslate_tiles')
        if y>2: g=grow(w)&CAN&(NC|(Q>.1))&(RN(XX//2+300,ZZ//2+300,y//2)<.75)&(G[:,y]==0); [lay(g&(R3*5//1==c),y,leaf(c/5+.01)) for c in range(5)]       # hanging green on the canyon walls
def floors():
    st=street(); big=(np.abs(ZZ+18)<2.6)|(np.abs(ZZ-OZ)<2.6)                             # bridges over the street
    hole=st&~big; self=np.zeros_like(st)
    plaza=(ZZ<-34)&(np.abs(XX)<30)
    for i,y in enumerate(LV):
        ins=within(y+.5,1.2); back=(TH>y+2)|(Q>=1)|((Q>0)&(TH>=y)&(i==0))
        if i: m=ins&((Q>=1)|((TH>=y+1)&(Q>0)))&~hole&~NC; 
        else: m=ins&~((Q<0)|(CAN&(Q<1.05)|NC))
        g=(gate(XX,np.full_like(XX,y,float),ZZ)>.0)&(R_-r_<13) if i else np.zeros_like(st)   # the gateway gardens rise through all floors
        if i==4: m=ins&(Q>=1)&~hole
        if 0<i<4: m&=~HALL
        m&=~g
        if i==0: lay(m&~st,0,'polished_diorite'); lay(st,0,'smooth_stone'); lay(st&((XX+ZZ)%6==0),0,'light_gray_concrete')
        elif i<4:
            lay(m,y,'smooth_stone'); lay(m,y-1,'white_concrete'); e=edge(m); lay(e,y,'white_concrete'); rail=e&(grow(hole)|grow(g)|grow(HALL))&~(Q<1.0); lay(rail,y+1,'light_gray_pane')
        else:
            for d in (1,2,3): lay(m,y-d,'stone' if d<3 else 'white_concrete')
            e=edge(m); [lay(e,y-d,'white_concrete') for d in range(4)]; lay(m&~e,y,'grass_block'); e2=m&~e&grow(e); lay(e2,y,'smooth_stone'); lay(e2|(e&grow(hole)),y+1,'light_gray_pane')
        self=m
        if i<4:                                                                         # shops
            y1=LV[i+1]-(4 if i==3 else 2); 
            out_=m&(RHO>1.115)&(np.abs(XX)>33)|m&(np.abs(XX)<=33)&(Q>1.25); deep=TH>=LV[i+1]; inn=m&(RHO<.885)&(Q>1.0 if i==0 else TH>=y+5)&(np.abs(XX)>33)
            front=(out_&(RHO>1.2)&(RHO<1.216))|(inn&(RHO<.80)&(RHO>.784)); front&=~((np.abs(XX)<16)&(ZZ<0))
            sect=np.floor((PHI+math.pi)*(R_/11)).astype(int); wall=((out_&(RHO>1.216))|(inn&(RHO<.784)&(TH>=LV[i+1] if True else 0)))&(sect!=np.roll(sect,1,0))&(np.abs(np.sin(PHI))<.96)
            door=(np.floor((PHI+math.pi)*R_)%11<3)
            for yy in range(y+1,y1+1):
                top_=yy>=y+4; lay(front&within(yy)&(G[:,yy]==0),yy,'black_concrete' if yy==y1 else 'clear_glass'); lay(wall&within(yy,2.5)&(G[:,yy]==0),yy,'white_terracotta')
                if not top_: lay(front&door,yy,None)
            deep=~grow(~((TH>=LV[i+1])&(Q>.1)|(Q>1)),4); shelf=((out_&(RHO>1.28))|(inn&(RHO<.74)&deep))&within(y+3,3.5)&~wall&((XX%5==0)&(ZZ%7<4))
            for yy in (y+1,y+2):
                for c,k in enumerate(('birch_planks','white_terracotta','white_wool','oak_planks','light_gray_wool','polished_diorite','spruce_planks')): lay(shelf&(sect%7==c)&(G[:,yy]==0),yy,k)
            col=m&~grow(HALL,2)&(XX%9==0)&(ZZ%9==0)&~front&within(LV[i+1],2)&(Q>1.05)&~grow(hole)&(np.abs(XX)>7)&(np.abs(ZZ-OZ)>7)
            for yy in range(y+1,y1+2): lay(col,yy,'white_concrete')
    for i in range(1,5):                                                               # rows of lights in every ceiling
        y=LV[i]-(3 if i==4 else 1); lay((XX%5==2)&(ZZ%4==2)&(G[:,y]==ID['white_concrete'])&(G[:,y-1]==0),y,'sea_lantern')
    for i in range(4):                                                                 # unseen lamps at head height, between the ceiling lamps
        y=LV[i]+4; lay((XX%10==4)&(ZZ%8==4)&(G[:,y]==0)&within(LV[i+1],2)&((Q>1.05)|(TH>LV[i]+6)),y,'light')
    return hole
def stairs(hole):
    """escalators in the street, two per side and floor, turned round on every floor"""
    for sx in (-1,1):
        for i in range(4):
            y0,y1=LV[i],LV[i+1]; n=y1-y0; x=sx*(63 if i%2==0 else 69); d=1 if i%2==0 else -1; z0=-14 if d>0 else 6                # between the two bridges
            zz=[z0+d*k for k in range(n)]
            if n<9: z0=(-14 if d>0 else 8); zz=[z0+d*k for k in range(n)]
            for k,z in enumerate(zz):
                for a in range(-1,2):
                    box(x+a,x+a,y0+k+1,y0+k+1,z,z,('qst_gray2' if d>0 else 'qst_gray3')); box(x+a,x+a,y0+k+2,y0+k+4,z,z,None)
                    if k: put(x+a,y0+k,z,'smooth_stone')
                for a in (-2,2): put(x+a,y0+k+1,z,'white_concrete'); put(x+a,y0+k+2,z,'light_gray_pane')
            a,b=sorted((zz[-1]+d,(9 if d>0 else -16)))
            if a<=b: box(x-2,x+2,y1,y1,a,b,'smooth_stone'); box(x-1,x+1,y1+1,y1+3,a-1,b+1,None); [box(x+q,x+q,y1+1,y1+1,a,b,'light_gray_pane') for q in (-2,2)]
            if i:
                a,b=sorted((zz[0]-d,(-16 if d>0 else 9)))
                if a<=b: box(x-2,x+2,y0,y0,a,b,'smooth_stone'); box(x-1,x+1,y0+1,y0+3,a-(1 if d>0 else 0),b+(0 if d>0 else 1),None)
def park():
    """Canopy Park on level 5: event plaza, loop walk, maze, bowls, slides, bridge, trees; raking columns carry the roof"""
    y=25; grass=G[:,y]==ID['grass_block']; h=TOP-y; grass&=~grow(NC)
    plaza=grass&(ZZ<-34)&(np.abs(XX)<30+(-34-ZZ)*.2)
    tri=((XX+2*ZZ)%12==0)|((XX-2*ZZ)%12==0)|(ZZ%6==0); lay(plaza,y,'polished_diorite'); lay(plaza&tri,y,'light_gray_concrete')
    path=grass&~plaza&((np.abs(RHO-.835)<.025)&(np.abs(XX)>25)|(np.abs(RHO-1.165)<.028)|((np.abs(ZZ+18)<2)|(np.abs(ZZ-OZ)<2))&(np.abs(XX)>48)&(np.abs(XX)<82)|(np.abs(XX)<2.5)&(ZZ>45)&(ZZ<56)); lay(path,y,'sandstone')
    wind=grass&~plaza&~path&(np.abs(RHO-1.33-.05*np.sin(PHI*23))<.012); lay(wind,y,'light_gray_concrete')
    keep=plaza|path|wind|~grass
    def spot(cx,cz,r): return (XX-cx)**2+(ZZ-cz)**2<=r*r
    for cx,cz,r in ((-76,-28,7),(-83,-12,5),(-70,-38,5),(-86,0,4)):                      # round bowls of lawn (foggy bowls)
        for k in range(r,0,-1): m=spot(cx,cz,k+.3)&grass&~path; lay(m,y,'moss_block' if k%2 else 'grass_block')
        keep|=spot(cx,cz,r+.5)
    mz=grass&(XX>71)&(XX<91)&(ZZ>-34)&(ZZ<-14)&~path; e=(XX%4==0)|(ZZ%4==2); gap=((XX//4+ZZ//4)%3==0)&((XX%4==2)|(ZZ%4==0))   # hedge maze
    lay(mz,y,'sandstone'); [lay(mz&e&~gap&within(yy,2),yy,'dark_oak_leaves') for yy in (y+1,y+2)]; keep|=mz
    lawn=grass&(np.abs(XX)<30)&(ZZ>54)&~path; keep|=lawn                                 # long lawn in the south
    shrub(grass&~keep&(R1<.8),y+1,.62); shrub(lawn&edge(lawn),y+1,.9)
    for k,(cx,cz,c) in enumerate(((-26,-48,'light_blue_wool'),(-14,-52,'lime_wool'),(-20,-42,'yellow_wool'),(12,-52,'green_wool'),(25,-49,'blue_wool'),(19,-42,'lime_wool'),(4,-54,'yellow_wool'),(-6,-44,'orange_wool'),(9,-41,'light_blue_wool'),(-24,-37,'green_wool'),(27,-38,'yellow_wool'))):
        if G[cx+CX,y,cz+CZ]: put(cx,y+1,cz,c); put(cx+1,y+1,cz,c)
    for cx,cz in ((-22,-31),(22,-31),(-31,-40),(31,-40)):                                # round cafes at the brow
        for a in range(-5,6):
            for b in range(-5,6):
                d=math.hypot(a,b)
                if d<=5 and G[cx+a+CX,y,cz+b+CZ]: put(cx+a,y,cz+b,'spruce_planks' if d<4.3 else 'light_gray_concrete'); [put(cx+a,y+c,cz+b,None) for c in (1,2,3)]; keep[cx+a+CX,cz+b+CZ]=True
        for a,b in ((-2,-1),(1,2),(2,-2),(-1,2)): put(cx+a,y+1,cz+b,'birch_fence'); put(cx+a,y+2,cz+b,'plate_birch')
    for t in np.linspace(0,1,60):                                                       # discovery slides: a silver hill with a tail
        cx,cz=70+8*t,24+9*math.sin(t*3); r=3.6*(1-t)+1
        for a in range(-4,5):
            for b in range(-4,5):
                d=a*a+b*b
                if d<=r*r:
                    for c in range(int(1+5*(1-t)*math.sqrt(max(0,1-d/(r*r)))) ): 
                        if G[int(cx+a)+CX,y,int(cz+b)+CZ] and within(y+c+2,1)[int(cx+a)+CX,int(cz+b)+CZ]: put(cx+a,y+1+c,cz+b,'iron_block')
    P=[]
    for i,j in sorted(np.argwhere(grass&~keep).tolist(),key=lambda p:rnd(p[0],p[1],41)):
        if any((i-a)**2+(j-b)**2<34 for a,b in P): continue
        room=int(h[i,j])-2
        if room<4: continue
        P.append((i,j)); v=rnd(i,j,9); H=min(5+int(3*v),room-1)
        if v<.45: broad(i-CX,y+1,j-CZ,H,min(4.4,H-.8))
        elif v<.7: palm(i-CX,y+1,j-CZ,H)
        else: tier(i-CX,y+1,j-CZ,H,4)
    for t in np.linspace(0,1,140):                                                      # Canopy Bridge: hangs over the north canyon in a shallow arc
        x=-37+74*t; z=-21+6.5*(1-(2*t-1)**2); 
        for b in (-2,-1,0,1,2): put(x,y,z+b,'smooth_stone' if abs(b)<2 else 'clay'); [put(x,y+c,z+b,None) for c in (1,2,3)]
        for b in (-2,2): put(x,y+1,z+b,'light_gray_pane')
    for sx in (-1,1): 
        for x in range(37,46): 
            for b in (-1,0,1):
                if G[sx*x+CX,y,-21+b+CZ]: put(sx*x,y,-21+b,'sandstone'); [put(sx*x,y+c,-21+b,None) for c in (1,2,3)]
    for a in range(14):                                                                 # tree columns, forked like a V
        f=(a+.5)*2*math.pi/14; c,s=math.cos(f),math.sin(f); i=np.argmin(np.abs(PHI-(f if f<=math.pi else f-2*math.pi))+np.abs(Q-1.12)*2); i,j=np.unravel_index(i,Q.shape); x0,z0=i-CX,j-CZ
        for sg in (-1,1):
            for yy in range(y+1,37):                                                    # one block per height, so that the leg stays thin
                t=(yy-y-1)/11; x,z=x0+sg*5*t*-s+c*2*t,z0+sg*5*t*c+s*2*t
                if yy>=TOP[int(round(x))+CX,int(round(z))+CZ]-.3: break
                put(x,yy,z,'clay')
def tower():
    """Changi control tower: slender concrete shaft, flared glass cab, golden radome; 81 m"""
    cx,cz=5,124
    def disc(y,r,k,r0=-1,n=8):
        for a in range(-15,16):
            for b in range(-15,16):
                d=max(abs(a),abs(b),(abs(a)+abs(b))*.7071)
                if r0<d<=r: put(cx+a,y,cz+b,k)
    for y in range(0,3): disc(y,9-2*y,'light_gray_concrete'); disc(y,8-2*y,'smooth_stone' if y==2 else 'stone')
    for y in range(3,57):
        disc(y,3.6,'white_concrete' if y%12 else 'light_gray_concrete',2.6); 
        for a,b in ((0,-1),(0,1)): put(cx+a*3,y,cz+b*3,'white_concrete' if y%8 else 'light_gray_concrete')
        for b in (-1,1): put(cx-3,y,cz+b,'light_gray_concrete')
        q=[(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)][y%8]; put(cx+q[0]*1,y,cz+q[1]*1,'half_stone_bottom'); put(cx,y,cz,'light_gray_concrete')
    box(cx-1,cx+1,3,5,cz-3,cz-2,None); box(cx-1,cx+1,0,2,cz-9,cz-4,'smooth_stone')
    for q in range(3): box(cx-1,cx+1,q,q,cz-8+q,cz-8+q,'qst2'); box(cx-1,cx+1,q+1,q+4,cz-8+q,cz-8+q,None)
    for y in range(5,55,5):                                                             # unseen lamps: the cab keeps the daylight off the shaft
        for a,b in ((5,0),(-5,0),(0,5),(0,-5),(4,4),(4,-4),(-4,4),(-4,-4)):
            if free(cx+a,y,cz+b): put(cx+a,y,cz+b,'light')
    for y,r in ((55,5),(56,7.2),(57,9.4),(58,11)): disc(y,r,'white_concrete')
    disc(59,11.6,'light_gray_concrete')
    for y,r in ((60,11.6),(61,12)): disc(y,r,'light_blue_glass',r-1); disc(y,r-1,None,3.6)
    disc(62,12.6,'gray_concrete'); disc(63,13,'light_gray_concrete')
    for y,r in ((64,13),(65,13.2),(66,13.4),(67,13.4)): disc(y,r,'light_blue_glass',r-1); disc(y,r-1,None,3.6)
    for y in range(60,68):                                                             # raking mullions on the eight corners and between
        r=(11.6 if y==60 else 12 if y==61 else 13.2)
        for k in range(24):
            f=k*math.pi/12+math.pi/8; c,s=math.cos(f),math.sin(f); d=max(abs(c),abs(s),(abs(c)+abs(s))*.7071)
            if (k%3==0) and y not in(62,63): put(cx+c/d*r,y,cz+s/d*r,'gray_concrete')
    disc(68,13.6,'gray_concrete'); disc(69,13,'light_gray_concrete')
    for k in range(8):
        f=k*math.pi/4+math.pi/8; put(cx+13.4*math.cos(f),69,cz+13.4*math.sin(f),'red_concrete')
    for y,r in ((70,8),(71,8.3),(72,8.5)): disc(y,r,'light_blue_glass',r-1); disc(y,r-1,None,2)
    disc(73,9,'gray_concrete'); disc(74,8,'light_gray_concrete')
    for a in range(-5,6):
        for b in range(-5,6):
            for c in range(-1,9):
                d=a*a+b*b+(c-3)**2
                if d<=18.5: put(cx+a,75+c,cz+b,'yellow_terracotta' if False else ('white_glass' if c<2 else 'yellow_glass'))
                if d<=10: put(cx+a,75+c,cz+b,'sea_lantern')
    put(cx,82,cz,'red_concrete')
def ground():
    """gardens in the south, the ring road, the drop-off before Terminal 1, ways to the four gateways"""
    d=r_-R_; el2=np.sqrt((XX/116.)**2+((ZZ)/88.)**2); out=d>.3
    lay(out,0,'grass_block'); 
    road=(np.abs(np.hypot(XX/1.,(ZZ-20)/1.)-124)<4.6)&(ZZ>12)|(np.abs(XX-124)<4.6)&(ZZ<=20)|(np.abs(XX+124)<4.6)&(ZZ<=20)|(ZZ<-88)|((ZZ>=140))
    walk=out&(grow(road,2)|(d<4.5)|(ZZ<-82)|((np.abs(XX)<5)&(ZZ>70)&(ZZ<116)))
    for a,b,w,h in GATE[2:]: n=math.hypot(a,b); walk|=out&(np.abs(-XX*b/n+ZZ*a/n)<5)&(XX*a+ZZ*b>0)
    lay(walk,0,'light_gray_concrete'); lay(walk&((XX%4==0)|(ZZ%4==0)),0,'smooth_stone'); lay(road&out,0,'gray_concrete')
    mid=out&((np.abs(np.hypot(XX,ZZ-20)-124)<.6)&(ZZ>12)|((np.abs(XX)==124)&(ZZ<=12)&(ZZ>-88)))&((np.floor(PHI*60)%3>0)); lay(mid,0,'white_concrete')
    ln=(ZZ==-93)&(XX%6<4); lay(ln,0,'white_concrete')
    fr=out&~road&~walk; P=[]
    tw=np.hypot(XX-5,ZZ-124)<11; fr&=~tw
    for i,j in sorted(np.argwhere(fr).tolist(),key=lambda p:rnd(p[0],p[1],19)):
        if any((i-a)**2+(j-b)**2<150 for a,b in P): continue
        if d[i,j]<8 or not(5<i<X-6 and 5<j<Z-6): continue
        P.append((i,j)); v=rnd(i,j,2); H=7+int(4*v); (palm(i-CX,1,j-CZ,H+1) if v>.8 else broad(i-CX,1,j-CZ,H,5.2))
    shrub(fr&(R3<.3),1,.5)
    # glass canopy of the drop-off
    for x in range(-70,71):
        for z in range(-86,-77):
            if (x+70)%10==0 and z in(-85,-79): box(x,x,1,6,z,z,'clay')
            put(x,7,z,'clay' if (x+70)%5==0 or z in(-86,-78) else 'light_blue_glass')
    link()
def link(open_=False):
    # link bridges to Terminals 3 and 2: lattice tubes
    for sx in (-1,1):
        x0,z0,x1,z1=sx*70,23,sx*130,65; L=math.hypot(x1-x0,z1-z0); ux,uz=(x1-x0)/L,(z1-z0)/L
        for t in np.arange(0,L,.4):
            for w in np.arange(-3,3.1,.5):
                x,z=x0+ux*t-uz*w,z0+uz*t+ux*w
                if open_:
                    if t<30 and abs(w)<2.6: put(x,LV[1],z,'smooth_stone'); [put(x,LV[1]+c,z,None) for c in (1,2,3,4)]
                    elif t<30 and abs(w)>2.6 and G[int(round(x))+CX,LV[1]+1,int(round(z))+CZ]==0 and r_[int(round(x))+CX,int(round(z))+CZ]<R_[int(round(x))+CX,int(round(z))+CZ]: put(x,LV[1],z,'white_concrete'); put(x,LV[1]+1,z,'light_gray_pane')
                    continue
                if r_[min(max(int(round(x))+CX,0),X-1),int(round(z))+CZ]<R_[min(max(int(round(x))+CX,0),X-1),int(round(z))+CZ]-1.5: 
                    if abs(w)<2.6: put(x,LV[1],z,'smooth_stone'); [put(x,LV[1]+c,z,None) for c in (1,2,3,4)]
                    continue
                sd=abs(w)>2.6; put(x,LV[1],z,'smooth_stone' if not sd else 'white_concrete'); put(x,LV[1]+5,z,'white_concrete' if sd or int(t)%6==0 else 'light_blue_glass')
                for c in range(1,5):
                    if sd: put(x,LV[1]+c,z,'white_concrete' if (int(t)+c)%6==0 or (int(t)-c)%6==0 else 'light_blue_glass')
                    else: put(x,LV[1]+c,z,None)
        for t in (() if open_ else (40,58)):
            x,z=x0+ux*t,z0+uz*t; box(round(x),round(x)+1,1,LV[1]-1,round(z),round(z)+1,'light_gray_concrete')
def doors():
    link(True)
    for a,b,w,h in GATE:
        n=math.hypot(a,b); a,b=a/n,b/n
        for t in np.arange(50,108,.4):
            for q in np.arange(-4,4.1,.5):
                x,z=a*t-b*q,b*t+a*q; i,j=int(round(x))+CX,int(round(z))+CZ
                if abs(R_[i,j]-r_[i,j])<8:
                    for y in range(1,5): G[i,y,j]=0
                    if G[i,0,j]==0 or r_[i,j]<R_[i,j]+2: G[i,0,j]=ID['smooth_stone']
def hall():
    pl=(np.abs(XX)>7)&(np.abs(XX)<=10)&(ZZ<-36)&(ZZ>-60)&(ZZ%14!=6); lay(pl,0,'grass_block'); lay(pl&(np.abs(XX)==8),1,'polished_deepslate'); shrub(pl&(np.abs(XX)>8),1,.95)
    for sx in (-1,1):
        for z in range(-58,-37,4): (palm if z%8 else tier)(sx*9,1,z,9+int(5*rnd(z,sx+3)),*(() if z%8 else (5,)))
        for x in (sx*11,):
            for z in range(-64,-36):                                                    # green hanging from the edges of the floors
                for y in LV[1:4]:
                    if rnd(z,y,sx+5)<.7: [leafy(x-sx,y-c,z,leaf(rnd(z//2,y,4))) for c in range(int(3*rnd(z,y,9)))]
    m=(np.abs(XX)<=7)&(ZZ<-20)&(ZZ>-70); lay(m,0,'smooth_stone'); lay(m&((XX+ZZ)%9==0),0,'light_gray_concrete')
    for z in range(-68,-20,5):
        for x in (-4,0,4):
            for y in (4,11): put(x,y,z,'light') if free(x,y,z) else None
def deck():
    """round wooden look-out in the south, on the walk of level 2, straight before the falling water"""
    for a in range(-7,8):
        for b in range(-7,8):
            d=math.hypot(a,b); z=36+b
            if d>7.3: continue
            i,j=a+CX,z+CZ; [put(a,y,z,None) for y in range(7,TOP[i,j].astype(int)-1) if y<12 and TH[i,j]<=8]
            if TH[i,j]<=8: put(a,6,z,('oak_planks' if a%4 else 'spruce_planks') if d<6.4 else 'spruce_planks'); put(a,5,z,'polished_deepslate')
            if d>=6.4 and b<2 and TH[i,j]<=8: put(a,7,z,'light_gray_pane')
    for x in range(-14,15):                                                             # clear view along the axis
        for z in range(27,36):
            for y in range(9,TOP[x+CX,z+CZ].astype(int)-1):
                if abs(x)<4+(36-z)*.8: put(x,y,z,None)
def gates():
    """trees and lawn behind the glass of the four gateways, up through all floors"""
    for a,b,w,h in GATE:
        n=math.hypot(a,b); a,b=a/n,b/n
        for q in range(-int(w)+4,int(w)-3,5):
            if abs(q)<6: continue
            for t in np.arange(104,40,-.5):
                x,z=round(a*t-b*q),round(b*t+a*q); i,j=x+CX,z+CZ
                if r_[i,j]<R_[i,j]-7:
                    [put(x+u,0,z+v,'grass_block') for u in range(-2,3) for v in range(-2,3) if u*u+v*v<6]
                    if free(x,1,z) and free(x,7,z): H=int(h*(1-(q/w)**2)**.5)-5; (palm if rnd(q,3)<.5 else tier)(x,1,z,max(5,min(H,12)),*((6,) if rnd(q,3)>=.5 else ()))
                    break
def jewel():
    ground(); valley(); hole=floors(); stairs(hole); gates(); hall(); park(); deck(); shell(); doors(); tower()
    return G
