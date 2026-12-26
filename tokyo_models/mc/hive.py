"""The Hive, NTU Singapore (Heatherwick Studio, 2015), 38 m, 1.5 blocks = 1 m. The towers are only 7-9 m wide, so walls sit in the inner corners of their stepped outline and round it off.
Outlines, growth from floor to floor, stair cores, atrium edge and columns are measured on the three published floor plans (19.1 px to the metre: ground, middle, top floor);
a storey is 4 m: measured on photographs, where a drum is 2.3 times as wide as it is high. Roof, rooms and planting are estimated from photographs. The real site slopes, this one is level.
x runs to the right of the plan, z down the plan."""
import math,numpy as np
from scipy import ndimage
from skimage.draw import polygon as fillpoly
from facade import ID,rnd,green
K=19.1/1.5; OX,OZ=296,92; X,Y,Z=106,72,100; G=np.zeros((X,Y,Z),np.uint8); CROSS=ndimage.generate_binary_structure(2,1); BOX=np.ones((3,3))
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij')
bx=lambda p: ((p[0]-OX)/K,(p[1]-OZ)/K)
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k,over=True): m=m if over else m&(G[:,y]==0); G[:,y][m]=ID[k] if k else 0
def er(m,n=1,b=CROSS): return ndimage.binary_erosion(m,b,iterations=n)
def di(m,n=1,b=CROSS): return ndimage.binary_dilation(m,b,iterations=n)
def capsule(c,R,i,r):
    """signed distance (blocks) to a drop shape: round outer end c,R tapering to a smaller inner end i,r"""
    d=np.full((X,Z),1e9)
    for t in np.linspace(0,1,33): d=np.minimum(d,np.hypot(XX-c[0]-(i[0]-c[0])*t,ZZ-c[1]-(i[1]-c[1])*t)-R-(r-R)*t)
    return d
def poly(P):
    P=np.array([bx(p) for p in P]); m=np.zeros((X*4,Z*4),bool); rr,cc=fillpoly(P[:,0]*4,P[:,1]*4,m.shape); m[rr,cc]=True
    d=ndimage.distance_transform_edt(~m)-ndimage.distance_transform_edt(m); return d[2::4,2::4]/4
H=6                                                      # storey
yF=lambda n: H*(n-1)                      # floor level of storey n; roof deck = yF(9)
ROOF=yF(9)
# outer end x,z,R, inner end x,z,r on the ground / middle / top plan; last closed storey; kind of ground floor; what stands on top
T={ 'n1':(((795,365,70),(828,450,36)),((752,328,66),(825,440,38)),((742,312,72),(828,440,36)),8,'closed','roof'),
    'nw':(((570,385,70),(665,455,38)),((550,363,75),(655,440,48)),((545,355,86),(650,455,54)),7,'closed','canopy'),
    'w':(((465,575,63),(590,570,45)),((443,572,73),(570,560,48)),((430,568,80),(565,562,50)),6,'closed','garden'),
    'sw':(((585,780,64),(715,725,42)),((555,800,75),(660,745,42)),((535,810,82),(690,732,42)),8,'closed','roof'),
    's1':(((780,915,67),(865,800,38)),((760,925,75),(825,845,48)),((745,930,79),(790,862,50)),7,'glass','canopy'),
    's2':(((915,1010,62),(960,870,42)),((912,1030,72),(950,915,48)),((900,1040,80),(962,915,46)),7,'glass','canopy'),
    's3':(((1135,1095,63),(1135,940,40)),((1147,1133,78),(1150,1025,52)),((1155,1150,88),(1152,1040,56)),6,'plinth','garden'),
    'se':(((1355,1065,63),(1270,940,38)),((1382,1095,73),(1300,970,50)),((1395,1110,82),(1290,945,46)),7,'plinth','ring'),
    'e1':(((1465,890,62),(1355,830,45)),((1480,907,70),(1385,850,48)),((1482,910,86),(1390,855,52)),6,'plinth','garden'),
    'e2':(((1490,645,70),(1400,640,50)),((1513,638,76),(1420,630,52)),((1518,635,88),(1440,625,60)),8,'plinth','roof'),
    'ne':(((1415,437,68),(1315,490,44)),((1455,428,80),(1365,480,54)),((1485,425,88),(1385,482,54)),7,'glass','canopy'),
    'n2':(((1280,355,78),(1225,430,38)),((1293,333,87),(1225,425,40)),((1298,330,98),(1220,425,48)),8,'closed','roof')}
STAIRS={'w':((468,703),(612,663),47,1),'s':((1032,1075),(1056,935),49,3),'e':((1480,758),(1352,716),48,0)}     # outer end, inner end, half width, side the flights point to
def lerp(a,b,t): return [[p+(q-p)*t for p,q in zip(u,v)] for u,v in zip(a,b)]
def drop(name,n):
    g,m,t=T[name][:3]; o,i=lerp(g,m,(n-1)/3) if n<4 else lerp(m,t,(n-4)/4); return bx(o),o[2]/K,bx(i),i[2]/K
SD={(k,n):capsule(*(lambda d:(d[0],d[1],d[2],d[3]))(drop(k,n))) for k in T for n in range(1,9)}
SS={k:capsule(bx(a),r/K,bx(b),r/K) for k,(a,b,r,_) in STAIRS.items()}
CORE=np.minimum(np.minimum(capsule(bx((1012,385)),125/K,bx((1012,392)),125/K),capsule(bx((935,380)),48/K,bx((930,500)),44/K)),capsule(bx((1088,390)),54/K,bx((1090,458)),50/K)); LIFT=capsule(bx((938,335)),46/K,bx((930,503)),43/K); FLIGHT=capsule(bx((1090,372)),50/K,bx((1090,458)),50/K)
V4=poly([(713,570),(745,556),(775,538),(815,574),(875,585),(920,618),(976,638),(1040,634),(1100,610),(1145,570),(1165,545),(1200,554),(1230,540),(1255,575),(1298,588),(1265,625),(1263,660),(1240,700),(1248,752),(1240,800),(1255,840),(1210,850),(1182,890),(1130,835),(1062,823),(1010,788),(937,795),(895,735),(825,710),(795,670),(742,650),(738,610)])
V8=poly([(842,628),(877,612),(925,660),(1000,684),(1085,670),(1140,625),(1163,595),(1195,602),(1212,588),(1215,612),(1232,625),(1232,660),(1205,700),(1222,745),(1205,775),(1215,800),(1185,812),(1175,850),(1150,800),(1072,790),(1035,748),(968,740),(930,695),(868,675),(865,645)])
def void(n): return (V4 if n<=4 else V4+(V8-V4)*(n-4)/4)<0
RING=['n1','n2','ne','e2','e1','se','s3','s2','s1','sw','w','nw']
FLOOR=poly([[p+(q-p)*.3 for p,q in zip(T[k][1][1][:2],T[k][1][0][:2])] for k in RING])<0
for c in ((672,362),(520,470),(675,845),(840,925),(1245,1062),(1410,975),(1480,545),(1372,372)): FLOOR|=np.hypot(XX-bx(c)[0],ZZ-bx(c)[1])<27/K+.4        # the small rounded balconies between the towers
FLOOR=ndimage.binary_closing(FLOOR,BOX)&(ZZ>bx((0,330))[1])
def arc(sd,c):
    """length along an outline for every cell, from the angle round its centre"""
    m=sd<0; r=math.sqrt(m.sum()/math.pi); return (np.arctan2(ZZ-c[1],XX-c[0])+math.pi)*r
def depth(sd):
    """how deep the true curve reaches into every cell, seen along the main axis of its normal (0..1), and the side it looks to"""
    gx,gz=np.gradient(sd); return .5-sd/np.maximum(np.maximum(abs(gx),abs(gz)),.3),np.where(abs(gx)>abs(gz),np.where(gx>0,'e','w'),np.where(gz>0,'s','n'))
STEP={'e':(1,0),'w':(-1,0),'s':(0,1),'n':(0,-1)}
def course(sd,y,k,skip=None):
    """one solid course along a curve: full blocks, walls where the curve cuts a block, upright trapdoors where it only just reaches in"""
    d,side=depth(sd); full=d>.84; f=full if skip is None else full&~skip; n=sum(np.roll(full,(-a,-b),(0,1)).astype(int) for a,b in STEP.values()); part=~full&(sd<1.2)&(n>0)
    if skip is not None: part&=~skip
    wall=part&((d>=.42)|(n>1)&(d>.2)); join=full|wall
    for x,z in np.argwhere(f&~er(full)): put(x,y,z,k)
    for x,z in np.argwhere(part):
        if wall[x,z]: put(x,y,z,f'w_{k}_'+''.join(c for c in 'ensw' if join[x+STEP[c][0],z+STEP[c][1]]))
        else:
            a,b=STEP[side[x,z]]; put(x,y,z,f'hatch_{side[x,z]}' if d[x,z]>.1 and full[x-a,z-b] else None)
def band(sd,c,y0,y1,seed,open_=None):
    """a drum of ribbed concrete between y0 and y1: solid courses take turns with courses half a block high, over which a thin dark line stays open"""
    q=arc(sd,c); d,_=depth(sd); full=d>.84; back=er(full)&~er(full,2); back=back if open_ is None else back&~open_
    for y in range(y0,y1):
        for x,z in np.argwhere(back): put(x,y,z,'mud_bricks' if rnd(int(q[x,z])//8,y,seed)<.22 else 'poplar_stone')
        if (y-y0)%2==0 or y==y1-1: course(sd,y,'calcite',open_); continue
        m=(d>.6)&~er(full)
        if open_ is not None: m&=~open_
        lay(y,(d>-.5)&~full&(sd>-1.5)&(True if open_ is None else ~open_),None)
        w=14+int(rnd(y,seed,3)*20); s=rnd(y,seed,1)*31
        for x,z in np.argwhere(m): v=rnd(int(q[x,z]+s)//w,y,seed,7); put(x,y,z,'poplar_planks' if v<.08 else ('white_terracotta','half_pale_top','white_terracotta','poplar_stone','half_poplar_bottom')[(y//2+seed*2+(v>.6)+(v>.85))%5])
def rail(m,y,plants,seed):
    """a bronze balustrade a metre high on the edge cells m, plants hanging over it"""
    for x,z in np.argwhere(m):
        if G[x,y,z] or G[x,y+1,z]: continue
        p=rnd(x//3,z//3,seed)<plants; put(x,y,z,'dark_fence'); p and put(x,y+1,z,'flowers' if rnd(x//2,z//2,seed+y)<.18 else 'leaves')
def hang(m,y,dens,seed,deep=3):
    """greenery that spills over an edge: cells just outside of the outline"""
    for x,z in np.argwhere(m):
        v=rnd(x//2,z//2,seed)
        if v<dens:
            for d in range(1+int(rnd(x,z,seed+1)*deep)): put(x,y-d,z,'flowers' if rnd(x//2,y-d,z//2,3)<.12 else green(x,y-d,z),False)
def tree(x,y,z,h,r,seed=0):
    for i in range(h): put(x,y+i,z,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for d in range(-r+1,r):
                e=math.hypot(a+.3*math.sin(seed),b,d*1.35)
                if e<r-.2-rnd(x+a,y+d,z+b)*1.1: put(x+a,y+h+d,z+b,green(x+a,y+h+d,z+b),False)
def front(sd,c,i):
    """the end of a room that looks into the atrium"""
    ax=np.array([i[0]-c[0],i[1]-c[1]]); ax/=np.linalg.norm(ax); return (XX-i[0])*ax[0]+(ZZ-i[1])*ax[1]>-1.2
def pods():
    for a,(k,(_,_,_,last,ground,top)) in enumerate(T.items()):
        for n in range(1,last+1):
            c,R,i,r=drop(k,n); sd=SD[k,n]; y=yF(n); m=sd<0; op=front(sd,c,i); q=arc(sd,c); seed=a*10+n
            if n==1: base(k,ground,a); continue
            lay(y,sd<0,'smooth_stone'); lay(y+5,sd<-2,'light_gray_concrete')                        # floor with a bare concrete underside, ceiling
            band(sd,c,y,y+5,seed,op&(sd>-3)); inner=(sd<-1.5)
            ring=(sd<-1); ring&=~er(ring)
            for x,z in np.argwhere(ring&~op): put(x,y+5,z,'black_concrete')                             # shadow gap below the next pod
            glaze=(sd<-.2)&op; glaze&=~er(glaze)&(sd>-1.8)
            for x,z in np.argwhere(glaze): 
                f=int(q[x,z])%4==0
                for yy in range(y+1,y+6): put(x,yy,z,'dark_oak_planks' if yy==y+5 or f else 'light_gray_pane')
            doorway(c,i,sd,y); room(c,i,sd,y,n)
def doorway(c,i,sd,y):
    ax=np.array([i[0]-c[0],i[1]-c[1]]); ax/=np.linalg.norm(ax); u=(XX-i[0])*ax[0]+(ZZ-i[1])*ax[1]; w=abs((XX-i[0])*ax[1]-(ZZ-i[1])*ax[0])
    for yy in range(y+1,y+5): lay(yy,(u>0)&(w<1)&(sd<1)&(sd>-3),'dark_oak_planks' if yy==y+4 else None)
def room(c,i,sd,y,n):
    ax=np.array([i[0]-c[0],i[1]-c[1]]); L=np.linalg.norm(ax); ax/=L; nx=np.array([-ax[1],ax[0]])
    for t in (-2,2,6):
        for s in (-2,2):
            p=np.array(c)+ax*t+nx*s; x,z=int(p[0]),int(p[1])
            if 0<x<X-1 and 0<z<Z-1 and sd[x,z]<-2.6:
                put(x,y+1,z,'plate_birch'); put(x,y+4,z,'lamp')
                for d,e in ((1,0),(-1,0)): put(x+d,y+1,z+e,'half_oak_bottom',False)
def base(k,ground,a):
    c,R,i,r=drop(k,1); sd=SD[k,1]; op=front(sd,c,i); q=arc(sd,c); far=~op
    if ground=='closed': band(sd,c,1,5,a*10+1,op&(sd>-3)); lay(5,(sd<-1)&~(sd<-2),'black_concrete')
    if ground!='closed':
        s2=SD[k,2]; inset=(sd<(-1.7 if ground=='glass' else -3.2)); g=inset&~er(inset)
        for x,z in np.argwhere(g):
            f=int(q[x,z])%5==0
            for y in range(1,6): put(x,y,z,'dark_oak_planks' if f or y==5 else 'black_pane')
        ax=np.array([c[0]-i[0],c[1]-i[1]]); ax/=np.linalg.norm(ax)
        for t in (-65,-20,25,65):                                                                       # thick leaning columns under the first pod
            v=np.array([ax[0]*math.cos(math.radians(t))-ax[1]*math.sin(math.radians(t)),ax[0]*math.sin(math.radians(t))+ax[1]*math.cos(math.radians(t))])
            for y in range(1,6):
                p=np.array(c)+v*(R-1.5+.1*y)
                put(int(p[0]),y,int(p[1]),'smooth_stone')
    if ground=='plinth':
        rim=(sd<1)&far; edge=rim&~er(sd<1)
        lay(1,rim&(sd>-3.2)&(G[:,1]==0),'smooth_stone')
        course(sd-1,1,'calcite',op)
        rail(edge&far,2,.45,a)
    if ground=='closed' or ground=='glass':
        glaze=(sd<-.2)&op; glaze&=~er(glaze)&(sd>-1.8)
        for x,z in np.argwhere(glaze):
            for y in range(1,6): put(x,y,z,'dark_oak_planks' if int(q[x,z])%4==0 or y==5 else 'light_gray_pane')
    doorway(c,i,sd+(0 if ground!='plinth' else 3.2),0)
def tops():
    for a,(k,(_,_,_,last,_,top)) in enumerate(T.items()):
        c,R,i,r=drop(k,min(8,last+1)); y=yF(last+1); sd=SD[k,min(8,last+1)]; q=arc(sd,c); far=(XX-i[0])*(c[0]-i[0])+(ZZ-i[1])*(c[1]-i[1])>0
        if top=='roof':
            lay(y,sd<-.75,'light_gray_concrete'); band(sd,c,y,y+2,a*10+9); lay(y+1,sd<-1.4,'clay'); continue
        lay(y,sd<-.75,'smooth_stone'); band(sd,c,y,y+3,a*10+9,(sd>-3)&~far)                             # the parapet of a roof garden
        bed=(sd<-1.4)&(sd>-3.4)&far
        lay(y+1,bed,'grass_block')
        for x,z in np.argwhere(bed):
            if rnd(x,z,a)<.9:
                h=1+int(rnd(x//2,z//2,a+5)*2.8)
                for d in range(h): put(x,y+2+d,z,'flowers' if rnd(x//2,z//2,d+7)<.1 else green(x,y+2+d,z),False)
        rim=(sd<0)&~er(sd<0)&far
        for x,z in np.argwhere(rim):
            if rnd(x//3,z//3,a+3)<.72: put(x,y+3,z,green(x,y+3,z),False)
        hang(di(sd<0,1,BOX)&~(sd<0)&far,y+3,.62,a,4)
        if top=='garden':
            ax=np.array([c[0]-i[0],c[1]-i[1]]); ax/=np.linalg.norm(ax); tree(int(c[0]),y+1,int(c[1]),7,4,a); tree(int(c[0]-ax[1]*3+ax[0]*2),y+2,int(c[1]+ax[0]*3+ax[1]*2),4,3,a+1)
        else:
            s=sd+(1.2 if top=='canopy' else .3); d=s<0; Y1=ROOF if top=='canopy' else ROOF-1
            if top=='ring': band(s,c,Y1,Y1+3,a*10+8,(s>-3)&~far); lay(Y1+2,s<-1.4,'clay')
            lay(Y1,s<-1.2,'light_gray_concrete')
            if top=='canopy':
                course(s,Y1,'calcite',(s>-3)&~far)
                lay(Y1+1,s<-1.5,'light_gray_concrete')
            for t in (-80,-30,30,80):
                w=math.atan2(c[1]-i[1],c[0]-i[0])+math.radians(t); x,z=int(c[0]+math.cos(w)*(R-3.7)),int(c[1]+math.sin(w)*(R-3.7))
                for yy in range(y+1,Y1): put(x,yy,z,'smooth_stone')
            gl=(sd<-4.3)&~er(sd<-4.3)
            for x,z in np.argwhere(gl&far):
                put(x,y+1,z,'dark_fence',False)
SEAM=lambda y: y>0 and y%H==0
def screen(sd,c,y0,y1,seed):
    """folded bronze louvres: dark mesh bays between thin uprights, every storey a skirt that hangs over the one below"""
    m=sd<0; r0=m&~er(m); r1=er(m)&~er(m,2); out=di(m)&~m; q=arc(sd,c)
    for y in range(y0,y1):
        skirt=y%H==0
        for x,z in np.argwhere(r0):
            f=int(q[x,z])%4
            put(x,y,z,'dark_oak_planks' if skirt else 'gray_terracotta' if f==0 else 'brown_pane' if f==2 else 'gray_pane')
        for x,z in np.argwhere(r1): put(x,y,z,'black_concrete' if y%H==H-1 else 'gray_terracotta',False)
        for x,z in np.argwhere(out):
            f=int(q[x,z])%4
            if f==0: put(x,y,z,'gray_terracotta',False)
            elif skirt: put(x,y,z,'plate_dark',False)
def cores():
    for a,(k,(o,i,r,side)) in enumerate(STAIRS.items()):
        sd=SS[k]; c=bx(o); i=bx(i); m=sd<0; o=bx(o); wall=m&~er(m); ax=np.array([o[0]-i[0],o[1]-i[1]]); L=np.linalg.norm(ax); ax/=L; t=(XX-i[0])*ax[0]+(ZZ-i[1])*ax[1]
        for y in range(1,ROOF+2):
            lay(y,wall&(t<3)&(t>-3),'packed_mud' if y%H else 'smooth_stone')                   # the cores inside are cast in warm patterned concrete
            lay(y,wall&(t>=3)&(t<L-1) if y<H else wall&False,'packed_mud')
        for n in range(1,10): lay(yF(n) if n<9 else ROOF,m,'smooth_stone')
        s=np.where(t>2.4,sd,9.); mid=((o[0]+i[0])/2,(o[1]+i[1])/2); screen(s,mid,H,ROOF+2,a); lay(ROOF+1,sd<-1,'gray_concrete')
        for n in range(1,9):                                                                            # doors: atrium side of the core, and between lobby and stairs
            for y in range(1,5): lay(yF(n)+y,(abs((XX-i[0])*ax[1]-(ZZ-i[1])*ax[0])<1.2)&((t<=-1.8)&(sd<1)|(t>.5)&(t<4.4)),None)
        flights(int(mid[0]+ax[0]*2),int(mid[1]+ax[1]*2),side in(0,1),9)
    c=bx((1012,385)); screen(CORE,c,H,ROOF+7,9); m=CORE<0; in_=di(m)&~er(m,3)&(ZZ>bx((0,425))[1])
    for y in range(1,ROOF): lay(y,in_,None)                                                             # open towards the atrium
    for n in range(1,9): lay(yF(n),er(m,2)|m&(ZZ>bx((0,425))[1]),'smooth_stone')
    lay(ROOF+5,CORE<-1,'gray_concrete')
    lw=(LIFT<0)&~er(LIFT<0); fw=(FLIGHT<0)&~er(FLIGHT<0)
    for y in range(1,ROOF+5):
        lay(y,lw,'packed_mud' if y%H else 'smooth_stone'); lay(y,fw,'packed_mud' if y%H else 'smooth_stone')
    x1=int(np.argwhere(lw)[:,0].max())
    for n in range(1,9):
        y=yF(n)
        for zc in (365,425,480):
            z=int(bx((0,zc))[1])
            for d in (0,1):
                for h in range(1,4):
                    c_=[x for x in range(x1-3,x1+1) if lw[x,z+d]]
                    for x in c_[-1:]: put(x,y+h,z+d,'iron_block')
        zs=np.argwhere(fw)[:,1].max(); xm=int(bx((1090,0))[0])
        for x in (xm-1,xm):
            for h in range(1,5): [put(x,y+h,z,None) for z in range(zs-1,zs+1)]
    flights(int(bx((1090,0))[0]),int(bx((0,418))[1]),False,9)
    for y in range(1,H):                                                                                # way in under the screen
        for x,z in np.argwhere((CORE<0)&~er(CORE<0)&(ZZ<bx((0,300))[1])): put(x,y,z,None)
def flights(cx,cz,alongx,rise):
    """two flights a storey of real stair blocks: 3 steps up, landing, 3 steps back"""
    up,dn=(0,1) if alongx else (2,3)
    for n in range(1,8):
        y=yF(n)
        def P(u,w,yy,k): put(*((cx+u,yy,cz+w) if alongx else (cx+w,yy,cz+u)),k)
        for u in range(-1,4):
            for w in range(-2,3): P(u,w,y+H,None)
        for s in range(3):
            for w in (-2,-1): P(s-1,w,y+1+s,f'qst_gray{up}'); [P(s-1,w,y+1+j,'polished_andesite') for j in range(s)]
            for w in (1,2): P(1-s,w,y+4+s,f'qst_gray{dn}'); P(1-s,w,y+3+s,f'arch_gray{up}')
        for u in (2,3):
            for w in range(-2,3): P(u,w,y+3,'polished_andesite')
COL=[((778,546),(768,518)),((745,585),(695,558)),((768,625),(728,660)),((877,590),(878,563)),((976,634),(976,608)),((1093,620),(1086,598)),((1163,565),(1166,525)),((1217,570),(1237,520)),((1247,604),(1313,580)),((1248,660),(1282,662)),((1236,749),(1268,755)),((1225,812),(1272,858)),((1168,835),(1188,912)),((1070,795),(1058,845)),((977,720),(926,815)),((863,675),(808,724))]
def floors():
    solid=lambda n: np.any([SD[k,n]<0 for k in T if T[k][3]>=n],0)|np.any([SS[k]<0 for k in STAIRS],0)|(CORE<0)
    for n in range(2,9):
        y=yF(n); m=FLOOR&~void(n); lay(y,m&(G[:,y]==0),'smooth_stone'); s=solid(n); f=m|s
        e=m&~er(f,1,BOX); inner=di(void(n),1,BOX)
        lay(y,e&inner&~s,'polished_andesite')
        rail(e&inner&~s,y+1,0,n); rail(e&~inner&~s,y+1,.75,n); north=inner&(ZZ<bx((0,690))[1])&(XX>bx((870,0))[0])&(XX<bx((1175,0))[0])
        for x,z in np.argwhere(e&north&~s): put(x,y+2,z,'flowers' if rnd(x//2,z//2,n)<.25 else 'leaves')
        hang(di(m)&~m&~s&~void(n)&(G[:,y]==0),y+1,.4,n,3); hang(void(n)&di(north&e),y+1,.35,n,3)
        for x,z in np.argwhere(m&~s): 
            if x%5==3 and z%5==3: put(x,y-1,z,'lamp',False)
    for a,b in COL:
        for y in range(1,ROOF):
            t=y/yF(4) if y<yF(4) else max(0,1-(y-yF(4))/(ROOF-yF(4))*1.); p=bx([u+(v-u)*t for u,v in zip(a,b)]); put(int(p[0]),y,int(p[1]),'light_gray_concrete' if y%H else 'smooth_stone')
def roof():
    m=FLOOR&~void(8); lay(ROOF,m&(G[:,ROOF]==0),'light_gray_concrete')
    f=(FLOOR|np.any([SD[k,8]<0 for k in T if T[k][3]>=7],0)); e=(FLOOR&~er(f))
    lay(ROOF+1,e&(G[:,ROOF+1]==0),'white_concrete')
    v=void(8); r=di(v,1,BOX)&~v
    for x,z in np.argwhere(r): put(x,ROOF+1,z,'white_concrete'); ((x+z)%4==0) and [put(x,ROOF+h,z,'post_gray') for h in (2,3)]; put(x,ROOF+4,z,'white_concrete')
    for x,z in np.argwhere(v): put(x,ROOF+4,z,'white_concrete' if x%6==0 else 'clear_glass')
    for px,pz in ((820,560),(880,820),(1130,880),(1290,700),(1310,800),(760,690)):                      # extract fans
        x,z=map(int,bx((px,pz)))
        for a in range(2):
            for b in range(2): put(x+a,ROOF+1,z+b,'white_concrete'); put(x+a,ROOF+2,z+b,'plate')
    for px,pz,w,d,h in ((1000,860,5,3,3),(1225,470,4,4,2),(700,600,3,4,2)):
        x,z=map(int,bx((px,pz)))
        for a in range(w):
            for b in range(d):
                for y in range(1,h+1): put(x+a,ROOF+y,z+b,'gray_concrete' if y==h else 'light_gray_concrete' if (a+b)%2 else 'polished_andesite')
def site():
    P=poly([(330,100),(1532,100),(1585,200),(1612,300),(1614,720),(1560,1060),(1500,1180),(1430,1270),(1390,1315),(1340,1338),(1285,1342),(1230,1328),(400,870),(345,815),(320,760),(318,300)])
    near=np.min([SD[k,1] for k in T],0); m=P<0
    for x,z in np.argwhere(m):
        r=int((near[x,z]+20)/1.3); v=rnd(r,int(x+z)//5,3); put(x,0,z,'polished_andesite' if r%3==0 else 'stone' if v<.6 else 'stone_bricks')
    lay(0,(P<0)&(P>-1.1),'light_gray_concrete')
    for a,k in enumerate(T):                                                                            # an eyebrow of lawn in front of every tower
        c,R,i,r=drop(k,1); ax=np.array([c[0]-i[0],c[1]-i[1]]); ax/=np.linalg.norm(ax); t=(XX-c[0])*ax[0]+(ZZ-c[1])*ax[1]
        l=capsule((c[0]+ax[0]*1.7,c[1]+ax[1]*1.7),R+1.8,(c[0]-ax[0]*3,c[1]-ax[1]*3),R+1); g=(l<0)&(SD[k,1]>(1. if T[k][4]=='plinth' else 0))&(P<-2)&(t>-3)&np.all([S>1 for S in SS.values()],0)&(CORE>1)
        if k in('n1','n2'): continue
        lay(0,g,'grass_block')
        for x,z in np.argwhere(g):
            v=rnd(x,z,a+40); near_=SD[k,1][x,z]<2
            if near_ and v<.6: put(x,1,z,green(x,1,z),False)
            elif v<.42: put(x,1,z,('tuft','tuft','fern','allium')[int(rnd(x,z,8)*4)],False)
        w=math.atan2(ax[1],ax[0])+.75; x,z=int(c[0]+math.cos(w)*(R+3.8)),int(c[1]+math.sin(w)*(R+3.8))     # lamp posts
        if 1<x<X-2 and 1<z<Z-2 and P[x,z]<-1.5 and G[x,1,z] in(0,ID['tuft'],ID['fern'],ID['allium'],ID['leaves']):
            for y in range(1,6): put(x,y,z,'nether_fence')
            put(x,6,z,'lamp'); put(x,7,z,'plate_dark')
    for a,(px,pz) in enumerate(((385,405),(383,780),(603,925),(790,1052),(998,1165),(1270,1250),(1490,1052),(1585,790),(1558,478),(1497,255))):
        x,z=map(int,bx((px,pz))); 
        for d in (-1,0,1):
            for e in (-1,0,1): put(x+d,0,z+e,'grass_block')
        tree(x,1,z,6+a%3,3,a)
    for x in range(int(bx((355,0))[0]),int(bx((1470,0))[0])):                                           # planted strip towards the neighbouring building
        if bx((690,0))[0]<x<bx((800,0))[0]: continue
        for z in range(2,6):
            if P[x,z]<-1: put(x,0,z,'grass_block'); rnd(x,z,9)<.8 and put(x,1,z,green(x,1,z),False)
        if x%8==0: tree(x,1,3,5+x%3,3 if x%3 else 2,x)
def hive():
    site(); pods(); tops(); cores(); floors(); roof()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<6)&(G>0)]=0; return G
