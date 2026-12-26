"""Takanawa Gateway City, THE LINKPILLAR 1 (2025): twin towers North 161 m / South 159 m on one podium with Gateway Park, 1 block = 1 m.
Outline, storey heights and roof slopes follow the published city planning drawings (site plan 1:5000 and long section, 2018/2021); the open
survey (PLATEAU Minato-ku 2025) caught the towers half built and only confirmed the position, so the fronts follow the planning perspectives.
x runs along the railway to the south, the railway side is at the top (small z), the main road at the bottom (large z). (OX,OZ) = corner of the drawing."""
import os,numpy as np
from scipy import ndimage
from facade import ID,rnd,KEYS,green
OX,OZ=6,4; X,Y,Z=382,166,166; G=np.zeros((X,Y,Z),np.uint8); BOX3=np.ones((3,3)); GL=os.environ.get('GL','light_blue_glass,gray_glass,black_glass').split(',');
XX,ZZ=np.meshgrid(np.arange(X)-OX+.5,np.arange(Z)-OZ+.5,indexing='ij')                                  # metres on the drawing
DECK=7                                                                                               # floor of the promenade deck, seven metres above the street
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k):
    if 0<=y<Y: G[:,y][m]=ID[k] if k else 0
def er(m,n): return ndimage.binary_erosion(m,BOX3,iterations=n) if n>0 else m
def di(m,n): return ndimage.binary_dilation(m,BOX3,iterations=n)
def rounded(m,r):
    """opening with a disc: convex corners become arcs"""
    e=ndimage.distance_transform_edt(np.pad(m,1))[1:-1,1:-1]>r; return ndimage.distance_transform_edt(~e)<=r
def layers(M,n=7):
    """depth of every cell behind the face (0..n-1, 9 = deeper), the way the face looks (s,n,e,w = 0..3), and the running number along the wall"""
    D=np.full(M.shape,9); q=M.copy()
    for d in range(n): e=er(q,1); D[q&~e]=d; q=e
    P=np.pad(M,n+1); dist=[]
    for dx,dz in ((0,1),(0,-1),(1,0),(-1,0)):
        a=np.full(M.shape,99)
        for i in range(n+1,0,-1): a[~P[n+1+dx*i:n+1+dx*i+X,n+1+dz*i:n+1+dz*i+Z]]=i
        dist.append(a)
    F=np.argmin(np.stack(dist),0); return D,F,np.where(F<2,XX,ZZ).astype(int)+300
HATCH=('hatch_s','hatch_n','hatch_e','hatch_w')
# ---------------------------------------------------------------- towers
class Tower:
    """two glass sheets slide past each other: each wraps one end of the tower, stands two metres proud of the core and rises towards its end"""
    def __init__(s,x0,x1,z0,z1,fin,top,south):
        s.x0,s.x1,s.top,s.fin=x0,x1,top,fin; L,W=x1-x0,z1-z0; u=XX-x0; v=ZZ-z0
        t=(u>0)&(u<L)&(v>0)&(v<W)&(u+v>14.5)&((L-u)+(W-v)>15.5); s.T=rounded(t,5)
        if south: u=L-u                                                                              # the southern tower is the mirror image: its long sheet holds the southern end
        c=rounded(er(s.T,2),7); a=s.T&~c; m=(u<fin)&(v<W-11); w=(L-u<fin)&(W-v<W-11); s.S1,s.S2=a&m,a&w&~m; s.C=c; s.M=c|s.S1|s.S2
        h1=np.where(v<3.5,top-17*np.clip((u-14)/(fin-14),0,1),top); h2=np.where(W-v<3.5,top-17*np.clip((L-u-14)/(fin-14),0,1),top); s.h=np.where(s.S1,h1,np.where(s.S2,h2,top))
        s.t1=c&(u<fin)&(v<2+17*(1-u/fin)); s.t2=c&(L-u<fin)&(W-v<2+17*(1-(L-u)/fin))                 # open terraces between sheet and crown
        s.U=c&~s.t1&~s.t2; s.e1=s.S1&((u>fin-1.01)|(v>W-12.01)); s.e2=s.S2&((L-u>fin-1.01)|(W-v>W-12.01))
TN=Tower(19,137.4,69,131.4,84,161,False); TS=Tower(243,329,68.6,129.4,70,159,True)
STN=[47,51,56,60,65,70,74,79,83,88,93,97,102,106,111,116,120,125,129,132,136,141,146,150]
STS=[47,51,56,60,65,69,74,79,83,88,92,97,102,107,113,117,120,124,127,131,134,138,142,146,150]                # hotel storeys are lower than the offices
def glass(y,D,F,c,St,cells,ends):
    """seven layers: silver uprights, one blue-green pane, an air gap with inner uprights, trapdoors and a second pane, the room behind"""
    s=sum(y>=t for t in St)-1; f0=y-St[s]; up=St[s+1]-1-y; band=up==0
    for x,z in np.argwhere(cells):
        d,f,q=D[x,z],F[x,z],c[x,z]
        if ends[x,z]: k='white_concrete' if d==0 else 'light_gray_concrete' if d<3 else 'black_concrete'
        elif d==0: k='white_pane' if q%4==0 else 'light_gray_pane' if q%4==2 else None                 # strong and faint silver fins in turn, unbroken over the full height
        elif d==1: k=GL[0]
        elif d==2: k='light_gray_pane' if q%4==1 and not band else 'plate_top' if band else None        # air gap: thin floor line, inner uprights
        elif d==3: k=GL[1]
        elif d==4: k=HATCH[f] if band else 'gray_pane' if q%4==3 else None                            # trapdoors glimmer through two panes
        elif d==5: k='polished_deepslate' if band else 'light' if up==1 and q%4==0 else 'plate_top' if up==1 else None
        elif d==6: k=GL[2]
        else: k='black_concrete'
        put(x,y,z,k)
def tower(t,St):
    D,F,c=layers(t.M,8); ends=(t.e1|t.e2)|(di(t.e1|t.e2,1)&t.M&(D<3)&(t.S1|t.S2)); near=D<8
    for y in range(St[0],136):
        glass(y,D,F,c,St,near,ends)
        if y+1 in St: lay(y,er(t.M,8)&~er(t.M,10),'polished_deepslate')
    lay(136,er(t.M,2),'light_gray_concrete')
    U=t.U; DU,FU,cU=layers(U,8)
    for y in range(137,150):                                                                         # two storeys of the roof garden and the club behind the crown
        glass(y,DU,FU,cU,St,DU<8,np.zeros_like(U))
    lay(150,er(U,2),'light_gray_concrete'); lay(149,er(U,8),'black_concrete')
    for y in range(150,int(t.top)+1):                                                                # the crown is an open glass screen on slim steel
        last=y==int(t.top)
        for x,z in np.argwhere(DU<4):
            d,q=DU[x,z],cU[x,z]
            if d==0: put(x,y,z,'white_concrete' if last else 'white_pane' if q%3==0 else None)
            elif d==1: put(x,y,z,'plate' if last else GL[0])
            elif d==2 and y>150: put(x,y,z,'post' if q%6==0 else 'plate_top' if y in(155,int(t.top)-1) else None)
    sheet=t.S1|t.S2|(di(t.S1|t.S2,1)&t.C&(D<4)&(t.t1|t.t2))
    for x,z in np.argwhere(sheet):                                                                   # free-standing tips of the sheets with sloping tops
        i=(max(x-1,0),x,min(x+1,X-1)); h=int(round(t.h[x,z])) if (t.S1|t.S2)[x,z] else int(round(min(t.h[a,b] for a in i for b in (z-1,z,z+1) if (t.S1|t.S2)[a,b])))
        d,q=D[x,z],c[x,z]
        if DU[x,z]<9 and U[x,z]: continue
        for y in range(136,h+1):
            e=(t.e1|t.e2)[x,z]
            put(x,y,z,'white_concrete' if e else ('white_concrete' if y==h else 'white_pane' if q%3==0 else None) if d==0 else ('plate' if y==h else GL[0]) if d==1 else ('post' if q%6==0 and y<h else 'plate_top' if y==h-1 or y in(142,148) and y<h else None) if d==2 else None)
    T=(t.t1|t.t2)&er(t.M,3)                                                                          # planted roof terraces
    lay(136,T,'grass_block'); lay(136,T&di(U,3),'spruce_planks')
    for x,z in np.argwhere(T&~di(U,4)&er(t.M,4)):
        if rnd(x,z,3)<.16: put(x,137,z,green(x,137,z))
        if x%7==3 and z%5==2: tree(x,137,z,3)
    plant=er(U,8); xs=np.flatnonzero(plant.any(1)); zs=np.flatnonzero(plant.any(0)); a,b,cx=xs.min(),xs.max(),(zs.min()+zs.max())//2
    for x in range(a+6,b-5):                                                                         # plant room, cooling towers, window-cleaning crane rail
        for z in range(cx-9,cx+10):
            if not plant[x,z]: continue
            e=x in(a+6,b-6) or abs(z-cx)==9
            for y in range(151,156): put(x,y,z,('gray_concrete' if (x+z)%2 else 'light_gray_concrete') if e and y<155 else 'light_gray_concrete' if e else None)
            put(x,155,z,'light_gray_concrete' if e else 'smooth_stone' if (x-a)%9 else 'gray_concrete')
    for i in range(a+10,b-14,9):
        for z0 in (cx-6,cx+2): [put(x,y,z,'black_concrete' if y==157 and x in(i+2,i+3) and z in(z0+1,z0+2) else 'clay') for x in range(i,i+6) for z in range(z0,z0+4) for y in (156,157)]
    h=(a+b)//2; [put(x,158,z,'white_concrete' if (abs(x-h)==2 and abs(z-cx)<=3) or (z==cx and abs(x-h)<=2) else 'orange' if max(abs(x-h),abs(z-cx))==6 else 'gray_concrete') for x in range(h-6,h+7) for z in range(cx-6,cx+7)]; [put(x,y,z,'post_gray') for x in(h-6,h,h+6) for z in(cx-6,cx+6) for y in(156,157)]
# ---------------------------------------------------------------- podium
def bump(x,c,w): return np.where(abs(x-c)<w,np.cos((x-c)/w*np.pi/2)**2,0)
def ze(x): return 64+45*bump(x,176.5,60)                                                             # the front swings back around the park
POD=rounded((XX>3.8)&(XX<366)&(ZZ>ze(XX))&(ZZ<141.5-15*bump(XX,178,30)),11)
LOW=[13,18,23,29]
def shopfront(y,St,M,warm=.8,green_=True):
    """storeys under thin white eaves: bronze uprights, clear glass, a gap, tinted glass and lit shops far behind"""
    D,F,c=layers(M); s=sum(y>=t for t in St)-1; f0=y-St[s]; up=St[s+1]-1-y; U=(D==0)&(c%3==0); W=U.copy(); W[1:]&=~U[:-1]; W[:,1:]&=~U[:,:-1]                  # one upright only where the curve steps
    for x,z in np.argwhere(D<7):
        d,f,q=D[x,z],F[x,z],c[x,z]; veg=green_ and np.sin(q/11.+s*2.1+f)>-.25; r=rnd(q//5,s,f,21)
        if f0==0: k='quartz' if d<2 else 'smooth_stone' if d<6 else 'black_concrete'
        elif d==0: k=green(x,y,z) if veg and f0==1 and rnd(x,z,y)<.93 else 'trunk' if W[x,z] and not(veg and f0==1) else None
        elif d==1: k=None
        elif d==2: k='cyan_glass'
        elif d==3: k='plate_top' if up==0 else 'gray_pane' if q%3==0 else None
        elif d==4: k='light_gray_pane' if q%5==0 else 'light' if up==1 and q%5==2 else None
        elif d==5: k='birch_planks' if f0==1 and r<.45 else 'light_gray_pane' if q%5==0 else None
        else: k='lamp' if up==1 and r<warm else ('spruce_planks','oak_planks','quartz','spruce_planks','birch_planks')[int(rnd(q//5,s,f,22)*5)]
        put(x,y,z,k)
def eave(y,M,w=1):
    m=di(M,w)&~M&(G[:,y]==0); lay(y,m,'plate')
def tree(x,y,z,h,kind=None):
    for i in range(h): put(x,y+i,z,'trunk')
    for a in range(-3,4):
        for b in range(-3,4):
            for c in range(-1,4):
                d=np.sqrt(a*a+b*b+(1.25*(c-.6))**2)
                if (a or b or c>=0) and d<1.6+1.15*rnd(x+a,y+h+c,z+b): put(x+a,y+h+c,z+b,kind or green(x+a,y,z+b),False)
def deckmask():
    m=(XX>1)&(XX<368)&(ZZ>61.5)&(ZZ<145)|(XX>85.5)&(XX<256)&(ZZ>37)&(ZZ<80); return rounded(m,4)&~((XX>164)&(XX<193)&(ZZ>129))
def hall():
    """walls behind the colonnade, after the plan of the park level"""
    from PIL import Image,ImageDraw
    f=lambda p:((p[0]-112)/4.72+85.7+OX,(p[1]-178)/4.72+42+OZ); n=[(300,356),(345,378),(385,412),(425,467),(455,510),(462,535),(462,600),(445,635),(424,651)]; s=[(715,350),(690,372),(655,408),(630,438),(627,470),(627,560),(640,610),(656,640)]
    im=Image.new('1',(X,Z)); d=ImageDraw.Draw(im); d.polygon([(OX+9,79+OZ)]+[f(p) for p in n]+[(OX+9,142+OZ-3)],fill=1); d.polygon([f(p) for p in s]+[(OX+361,137+OZ),(OX+361,79+OZ)],fill=1); return rounded(np.array(im).T.astype(bool),4)
def podium():
    dk=deckmask(); H=hall()
    lay(0,np.ones((X,Z),bool),'smooth_stone'); lay(0,dk&(ZZ<79)|(ZZ>47)&(ZZ<58),'gray_concrete')
    for y in range(1,DECK-1): shopfront(y,[1,DECK-1],H,.6,False)                                       # street level
    lay(DECK-1,dk,'smooth_stone'); e=dk&~er(dk,1); lay(DECK-1,e,'quartz'); lay(DECK,dk,'polished_andesite'); lay(DECK,e,'quartz')
    for x,z in np.argwhere(e): 
        put(x,DECK+1,z,'light_gray_pane')
    for x in range(OX+5,OX+366,12):
        for z in (OZ+45,OZ+59,OZ+66,OZ+143):
            if dk[x,z] and dk[x+1,z+1]: [put(x+a,y,z+b,'light_gray_concrete') for a in(0,1) for b in(0,1) for y in range(1,DECK-1)]
    for y in range(DECK+1,13): shopfront(y,[DECK+1,13],H,.9,False); 
    sof=er(POD,1); lay(12,sof&~H,'spruce_planks')                                                      # timber ceiling above the colonnade
    for x,z in np.argwhere(er(POD,2)&~H):
        if x%5==0 and z%5==0: put(x,11,z,'light')
    B=(XX>150)&(XX<203)&~di(H,2); up=POD&~(B&(ZZ<200))
    for s,(a,b) in enumerate(zip(LOW,LOW[1:])):
        M=er(POD,s)
        if s==0: M=M&~((XX>152)&(XX<201))                                                             # the wing over the great stairs starts one storey higher
        for y in range(a,b): shopfront(y,LOW,M)
        eave(a,M)
    c=(XX>152)&(XX<201)&POD; lay(12,c,None); lay(17,er(c,1),'spruce_planks'); 
    for x,z in np.argwhere(er(c,2)):
        if x%5==0 and z%5==0: put(x,16,z,'light')
    # round columns under the overhang
    for x0 in range(12,366,12):
        for zz in (ze(x0)+5.5,137.):
            if 150<x0<203 and zz>130: continue
            i,j=int(x0+OX),int(zz+OZ)
            if H[i,j] or H[i+1,j+1] or not POD[i,j]: continue
            for y in range(DECK+1,18 if 152<x0<201 else 13): [put(i+a,y,j+b,'mushroom_stem') for a in(0,1) for b in(0,1)]
def terraces():
    R=er(POD,2); lay(29,R,'grass_block'); e=R&~er(R,1); lay(29,e,'quartz'); eave(29,R)
    lay(30,er(R,1)&~er(R,2),'light_gray_pane')
    t2=rounded((di(TN.T,2)|(XX>25)&(XX<160)&(ZZ>88)&(ZZ<128)|di(TS.T,2)|(XX>194)&(XX<355)&(ZZ>88)&(ZZ<126))&er(R,2),6); t3=di(TN.T,1)|di(TS.T,1)|rounded((XX>228)&(XX<353)&(ZZ>80)&(ZZ<120)&er(R,5),5)
    path=di(t2,3)&er(R,2)&~t2; lay(29,path,'spruce_planks')
    for St,M in (([30,34],t2),([34,39],t3&er(R,2))):
        for y in range(*St): shopfront(y,St,M,.7,St[0]==30)
        eave(St[0],M) if St[0]>30 else None; lay(St[1],M,'light_gray_concrete')
    m=t2&~di(t3,1); lay(34,m,'grass_block'); lay(34,m&~er(t2,1),'quartz'); eave(34,t2); lay(35,er(t2,1)&~er(t2,2)&~di(t3,1),'light_gray_pane'); lay(39,t3,'smooth_stone'); eave(39,t3)
    lay(39,t3&~er(t3,1),'quartz')
    for m,y in ((er(R,3)&~path&~t2,30),(er(t2,3)&~di(t3,3),35)):
        for x,z in np.argwhere(m):
            if rnd(x,z,y)<.22: put(x,y,z,green(x,y,z),False)
            if (x+3*((z//6)%2))%8==2 and z%6==1: tree(x,y,z,3+int(rnd(x,z)*2))
    b=t3&~di(TN.M|TS.M,3)&er(t3,3); lay(39,b,'grass_block'); lay(40,b&~er(b,1),'quartz')
    for x,z in np.argwhere(er(b,2)):
        if rnd(x,z,40)<.2: put(x,40,z,green(x,40,z),False)
        if x%9==3 and z%7==2: tree(x,40,z,3)
    for t in (TN,TS):                                                                                # open storey under the towers: slim legs, recessed glass
        D,F,c=layers(t.M); lay(46,er(t.M,1),'smooth_stone'); 
        for x,z in np.argwhere(D<7):
            d,q=D[x,z],c[x,z]
            for y in range(40,46):
                if d==1 and q%9 in(0,1) or d==0 and False: put(x,y,z,'white_concrete')
                elif d==4: put(x,y,z,'gray_glass' if q%4 else 'light_gray_concrete')
                elif d==6: put(x,y,z,'lamp' if y==44 and q%4 else 'gray_concrete')
                elif d==5 and y==45 and q%4==0: put(x,y,z,'light')
        lay(46,t.M&~er(t.M,1),'quartz'); lay(40,er(t.M,1)&~er(t.M,2)&(c%9>1)&(G[:,40]==0),'light_gray_pane')
def canopy():
    """light membrane roof swinging around the park"""
    xs=np.arange(OX+112,OX+242)
    for x in xs:
        u=x-OX+.5; k=bump(np.array(u),176.5,64); h=int(round(29-7*k)); w=int(round(3+11*np.sin(np.pi*(u-112)/130)**.6)); z1=int(ze(u)+OZ)+ (1 if h>=29 else 2)
        for z in range(z1-w,z1+1):
            e=z==z1-w; rib=(x-OX)%7==0; put(x,h,z,'plate_top' if e else 'white_glass',False); 
            if rib and not e: put(x,h-1,z,'plate_top',False)
    for u in (124,137,150,164,177,190,203,216,229):
        x=u+OX; k=bump(np.array(u+.5),176.5,64); h=int(round(29-7*k)); w=int(round(3+11*np.sin(np.pi*(u+.5-112)/130)**.6)); z=int(ze(u+.5)+OZ)-w+4
        for y in range(DECK+1,h): [put(x+a,y,z+b,'white_concrete') for a in(0,1) for b in(0,1)]
def park():
    dk=deckmask(); H=hall(); P=dk&~di(H,1)&(ZZ<128)
    q=np.hypot((XX-180.6)/21,(ZZ-81)/17); lay(DECK,P&(ZZ<62),'smooth_stone'); lay(DECK,P&(q<1.25),'smooth_stone'); lay(DECK,P&(q<1),'polished_andesite'); lay(DECK,P&(q<1)&(q>.93),'light_gray_concrete'); lay(DECK,P&(q<.93),'polished_andesite'); w=np.hypot((XX-186)/12,(ZZ-88)/7)<1; lay(DECK-1,P&w,'black_concrete'); lay(DECK,P&w,'water'); lay(DECK,P&di(w,1)&~w,'gray_concrete')
    for x,z in np.argwhere(P&(q>=1.25)&(ZZ>40)):
        if (x+2*z)%9==0: put(x,DECK,z,'polished_andesite')
    f=lambda p:(int((p[0]-112)/4.72+85.7+OX),int((p[1]-178)/4.72+42+OZ))
    beds=[((88,43),(120,66)),((226,43),(254,66))]
    for (a,b),(c,d) in beds:
        m=rounded((XX>a)&(XX<c)&(ZZ>b)&(ZZ<d),7)&P; lay(DECK,m,'grass_block'); lay(DECK+1,m&~er(m,1),'quartz')
        for x,z in np.argwhere(er(m,2)):
            if rnd(x,z,9)<.25: put(x,DECK+1,z,('tuft','fern','tuft')[int(rnd(x,z,8)*3)],False)
    for side in (-1,1):                                                                              # curved beds beside the oval lawn of the plan
        m=(q>1.18)&(q<1.42)&((XX-180.6)*side>8)&(ZZ>66)&(ZZ<100)&P; lay(DECK,m,'grass_block'); lay(DECK+1,m&~er(m,1),'quartz')
        for x,z in np.argwhere(er(m,1)): 
            if rnd(x,z,9)<.5: put(x,DECK+1,z,green(x,8,z),False)
    pts=[(125,200),(145,195),(170,198),(222,195),(245,190),(270,192),(220,225),(245,222),(438,235),(475,210),(500,248),(535,228),(562,225),(432,283),(620,262),(627,290),(325,265),(350,278),(372,300),(780,190),(805,195),(875,188),(900,185),(805,228),(875,230),(900,230),(700,295),(720,280),(745,270),(400,350),(470,470),(490,478),(515,478),(570,470),(590,460)]
    for i,p in enumerate(pts):
        x,z=f(p)
        if P[x,z]: put(x,DECK,z,'grass_block'); tree(x,DECK+1,z,4+int(rnd(i,3)*2),('leaves','oak_leaves',None)[i%3])
    for u in range(98,160,9):                                                                        # tables in the shade
        for z in (OZ+70,): 
            if P[u+OX,z] and not G[u+OX,DECK+1,z]: put(u+OX,DECK+1,z,'trunk'); put(u+OX,DECK+2,z,'carpet'); put(u+OX+1,DECK+1,z,'chair0',False); put(u+OX-1,DECK+1,z,'chair1',False)
    for z in range(129,146):                                                                         # the great stairs down to the main road
        h=DECK-(z-129)//2; st=(z-129)%2
        for x in range(OX+164,OX+193):
            for y in range(0,Y-140): 
                if y>h and y<13: put(x,y,z+OZ,None)
            for y in range(1,h): put(x,y,z+OZ,'smooth_stone')
            if h>0: put(x,h,z+OZ,('qst3' if st else 'quartz') if x not in(OX+164,OX+192) else 'quartz')
            if x in(OX+178,): put(x,h+1,z+OZ,'post')
        for x in(OX+164,OX+192): put(x,h+1,z+OZ,'light_gray_pane')
    for x in range(OX+4,OX+366,9):                                                                    # street trees along the road
        if abs(x-OX-178)>18: put(x,0,OZ+150,'grass_block'); tree(x,1,OZ+150,4)
    for x,z in np.argwhere((ZZ>153)&(ZZ<162)): put(x,0,z,'white_concrete' if z==OZ+157 and x%8<4 else 'gray_concrete')
def takanawa():
    podium(); park(); terraces(); canopy(); tower(TN,STN); tower(TS,STS)
    l,n=ndimage.label(G>0); c=np.bincount(l.ravel()); G[(c[l]<20)&(G>0)&(G!=ID['light'])]=0; return G[:,:,OZ+32:]              # crumbs left hanging by the overlaps
