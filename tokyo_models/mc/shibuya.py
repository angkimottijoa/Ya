"""Shibuya: the scramble crossing, the streets around it and the buildings along them (1 block = 1 m).
Surveyed (PLATEAU Shibuya-ku 2025, prepared by tools/shibuya_streets.py): outlines and heights of roads, pavements and railway viaduct, outline and
roof heights of the buildings, lamps and signals on Meiji-dori. From OpenStreetMap: position of the crossings, trees, bus stops, Hachiko, Mark City.
Drawn by rules: width of the crossings, lane lines, fences, lamps elsewhere. The house fronts are in shibuya_city.py.
Hikarie, Scramble Square and Shibuya Stream stand at their surveyed corners, turned as they are in reality.
The urban motorway, the footbridges over Route 246 and the river beside Stream are surveyed too; the river's depth and the trees beside it are not.

x runs along the streets from Dogenzaka to Miyamasuzaka (west to east), z to the south; the crossing lies near x=200, z=128.
"""
import os,numpy as np
from scipy import ndimage
from skimage.morphology import area_opening,convex_hull_image
from facade import ID,KEYS,rnd
F=np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'shibuya_streets.npz')); K=F['kind']; X,Z=K.shape; TOP=272; LOW=7                      # LOW: rows below the crossing, enough for the river
A=np.radians(12); N8=np.ones((3,3),bool)
def P(x,y): return x*np.cos(A)-y*np.sin(A)+200,125-(x*np.sin(A)+y*np.cos(A))                    # metres east / north of the crossing -> x,z
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); XI,ZI=XX.astype(int),ZZ.astype(int)
G=np.zeros((X,TOP,Z),np.uint8); H=np.clip(np.round(F['h']-15.2).astype(int)+LOW+1,1,None)          # H: row of the surface
L=F['lots'].astype(int); road=(K==1)|(K==2); walk=K==3
wide=ndimage.binary_dilation(ndimage.distance_transform_edt(np.pad(road,1,mode='edge'))[1:-1,1:-1]>4.2,N8,iterations=5)&road    # carriageways; the rest are lanes
def put(x,y,z,k,over=True):
    x,z=int(x),int(z)
    if 0<=x<X and 0<=z<Z and 0<=y<TOP and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def floor(m,k): on(m,0,k)
def on(m,dy,k):
    a=np.argwhere(m); G[a[:,0],H[m]+dy,a[:,1]]=ID[k] if k else 0
def gy(x,z): return int(H[min(max(int(x),0),X-1),min(max(int(z),0),Z-1)])

# ---- crossings: centre, direction of walking (metres, degrees), length, width
CROSS=[(7.5,17.6,-11.5,24,9),(1.2,-.6,123,44,9),(-8.6,-18.1,-12.2,34,11),(19.8,-3.7,87,26,10),(-29.6,2.8,83,28,10),(-19.2,11,-11,14,4),                  # the scramble
       (-44.5,-57.2,79,14,4),(24.5,121.5,0,26,5),(8.6,105,83,18,5),(24,91,-11,26,6),(24.2,104.5,45,42,4),(24.7,103.5,-48,42,4),                          # towards Inokashira-dori
       (-107,-3.4,-24.6,36,5),(-93.6,5.6,-83,32,6),(-109,11.4,34.5,30,5),                                                                                 # in front of 109
       (173.5,-7,7.5,30,7),(145.4,1.2,-86.7,24,12),(167,19,10,28,8),(189,8,-83,26,8)]                                                                      # Miyamasuzaka
def zebra():
    allm=np.zeros((X,Z),bool); white=np.zeros((X,Z),bool)
    for x,y,a,l,w in CROSS:
        cx,cz=P(x,y); a=np.radians(a)+A; dx,dz=np.cos(a),-np.sin(a); t=(XX-cx)*dx+(ZZ-cz)*dz; s=-(XX-cx)*dz+(ZZ-cz)*dx
        m=(abs(t)<l/2)&(abs(s)<w/2)&road; allm|=m; deg=np.degrees(a)%90
        if abs(deg-45)<2: white|=m&((XI+(ZI if dx*dz>0 else -ZI))%4<2)                             # 45 degrees: clean diagonal bars
        elif abs(dx)>.9: white|=m&(XI%2==0)
        elif abs(dz)>.9: white|=m&(ZI%2==0)
        else: white|=m&(np.floor(t/1.5)%2==0)
    return allm,white
ZM,ZW=zebra(); ZN=ndimage.binary_dilation(ZM,N8,iterations=2); kerb=walk&ndimage.binary_dilation(wide,N8)
for _i in range(1,ndimage.label(ZN)[1]+1):                                                               # no step in the middle of a crossing
    _m=ndimage.label(ZN)[0]==_i; H[_m&(road|walk)]=int(np.median(H[_m]))
PLAZA=walk&(XX>208)&(XX<262)&(ZZ>132)&(ZZ<195)
CENTER=ndimage.binary_dilation(ndimage.distance_transform_edt(~np.zeros_like(road))<0,N8)                                                                  # filled below
q=np.array([P(*p) for p in ((-19,13),(-22,21),(-30,29),(-43,43),(-62,61),(-69,63),(-96,69),(-120,76))]); t=np.full((X,Z),1e9)
for (x0,z0),(x1,z1) in zip(q[:-1],q[1:]):
    l=np.hypot(x1-x0,z1-z0); u=np.clip(((XX-x0)*(x1-x0)+(ZZ-z0)*(z1-z0))/l/l,0,1); t=np.minimum(t,np.hypot(XX-x0-u*(x1-x0),ZZ-z0-u*(z1-z0)))
CENTER=(t<7)&(road|walk)&~wide&(ZZ<118)                                                              # Center-gai: red-brown paving

def ground():
    for y in range(40): G[:,y][y<H]=ID['stone']
    floor(K==0,'polished_andesite'); floor(road,'powder'); floor(road&~wide,'cyan_terracotta')
    floor(walk,'polished_andesite'); floor(CENTER&road,'polished_granite'); lane=(road&~wide); floor(walk&ndimage.binary_dilation(lane,N8)&~kerb,'smooth_stone'); floor(kerb,'smooth_stone'); floor(kerb&ndimage.binary_dilation(ZM,N8,iterations=2),'polished_andesite')
    floor(K==4,'grass_block')

# ---- paint: a line is one block for every step along its longer axis, so it never doubles or breaks
def axis(pts,step=.05):
    q=np.array([P(*p) for p in pts]); out=[]; s0=0
    for a,b in zip(q[:-1],q[1:]):
        l=np.hypot(*(b-a)); n=int(l/step); t=np.arange(n)/n; out.append(np.c_[a+(b-a)*t[:,None],np.full(n,(b-a)[0]/l),np.full(n,(b-a)[1]/l),s0+t*l]); s0+=l
    return np.concatenate(out)
def half(ax):
    """median distance to the kerb on both sides"""
    r=[]
    for sd in (-1,1):
        v=[]
        for x,z,dx,dz,s in ax[::60]:
            d=next((d for d in np.arange(1,26,.5) if not(0<=x-dz*sd*d<X and 0<=z+dx*sd*d<Z and wide[int(x-dz*sd*d),int(z+dx*sd*d)])),None); v+=[d] if d else []
        r.append(np.median(v) if v else 0)
    return r
def line(ax,off,dash=None,a=0,k='white_concrete',gap=None):
    seen=set(); ax=ax[ax[:,4]>=a]
    for x,z,dx,dz,s in ax:
        i,j=x-dz*off,z+dx*off
        if dash and s%(dash+(gap or dash))>=dash: continue
        c=int(np.floor(i)) if abs(dx)>=abs(dz) else -1-int(np.floor(j))
        if (c,int(s//40)) in seen or (c,int(s//40)-1) in seen: continue
        seen.add((c,int(s//40))); i,j=int(np.floor(i)),int(np.floor(j))
        if 0<=i<X and 0<=j<Z and wide[i,j] and not ZN[i,j]: G[i,H[i,j],j]=ID[k]
def strip(pts,offs,solid=()):
    """lane lines at given distances from an axis in map cells"""
    c,q=np.cos(A),np.sin(A); ax=axis([((x-200)*c+(125-z)*q,-(x-200)*q+(125-z)*c) for x,z in pts])
    for o in offs: line(ax,o,None if o in solid else 4,gap=5)
R246=[(214,398),(235,384),(323,325),(411,262),(425,254),(455,238),(490,222),(520,212),(560,201)]
def street(pts,a=0,stop=True,centre=True):
    ax=axis(pts); lo,hi=half(ax)
    if centre: line(ax,0,a=a)
    for sd,w in ((-1,lo),(1,hi)):
        n=max(1,int(round((w-.7)/3.6)))
        for i in range(1,n): line(ax,sd*i*w/n,4,a+1.5,gap=5)
    if stop:                                                                                        # traffic keeps left: the stop line lies on the side of the cars coming towards the start
        i=np.argmin(abs(ax[:,4]-a)); x,z,dx,dz,_=ax[i]
        for d in np.arange(.6,hi-.4,.1):
            u,v=int(x-dz*d),int(z+dx*d)
            if wide[u,v] and not ZM[u,v]: G[u,H[u,v],v]=ID['white_concrete']
JINGU=[(2,-2),(8.6,24),(17,58),(24,91)]; DOGEN=[(2,-2),(-33,3),(-54,6),(-69,7),(-87,4.5)]; EAST=[(2,-2),(24,-4),(49,-6),(81,-5),(133,0)]
SOUTH=[(-9,-14),(-12.5,-31),(-22,-66),(-23,-90),(-20,-120),(-12,-160)]; BUNKA=[(-104,5),(-134,25),(-160,46)]; INO=[(25,104),(-21,111),(-49,118),(-120,131),(-190,140)]; DOGEN2=[(-101,0),(-131,-11),(-175,-37),(-215,-70)]
MEIJI_N=[(169.5,12),(165.5,32),(164,45),(159,100),(157,130)]; MEIJI_S=[(173,-10),(198,-74),(212,-110),(228,-150)]; MIYA=[(172,5),(196,10),(229,17),(270,32),(330,58)]
def paint():
    street(JINGU,28); street(DOGEN,41); street(EAST,27); street(SOUTH,13); street(INO,14); street(DOGEN2,16); street(BUNKA,12); street(MEIJI_N,16); street(MEIJI_S,12); street(MIYA,28)
    strip(R246,(-10.5,-7,-3.5,3.5,7,10.5)); strip([(466,250),(500,275),(560,316)],(-3.5,0,3.5),(0,)); strip([(423,328),(440,342),(470,357),(500,365),(528,372)],(0,))
    floor(ZM,'powder'); floor(ZW,'white_concrete')
def details(island=True):
    """red anti-skid paving in front of the crossings, planted island in the station road"""
    d=ndimage.distance_transform_edt(~ZM); k=ndimage.distance_transform_edt(wide); c=np.hypot(XX-200,ZZ-127)
    out=~convex_hull_image(ZM&(np.hypot(XX-200,ZZ-127)<45))
    floor(wide&(d>1.5)&(d<7)&(k<8)&out&(c<62)&(G[XI,H,ZI]!=ID['white_concrete']),'red_terracotta')
    for x,z,dx,dz,s in axis(SOUTH):
        if island and 17<s<50:
            for o in (-1,0,1):
                i,j=int(x-dz*o),int(z+dx*o)
                if wide[i,j]: G[i,H[i,j],j]=ID['stone']; G[i,H[i,j]+1,j]=ID['leaves' if o==0 and 18<s<49 else 'smooth_stone']
def bus(x,z,dz,body,roof='white_concrete'):
    y=gy(x,z)+1
    for a in range(-5,6):
        for b in (-1,0,1):
            i,j=(x+b,z+a) if dz else (x+a,z+b); e=abs(a)==5; s=b!=0
            put(i,y,j,'black_concrete' if s and abs(a)==3 else body); put(i,y+1,j,'black_glass' if (s and abs(a)<5) or (e and b==0) else body); put(i,y+2,j,roof)
def car(x,z,dz,col):
    y=gy(x,z)+1
    for a in range(-2,3):
        for b in (0,1):
            i,j=(x+b,z+a) if dz else (x+a,z+b); put(i,y,j,'black_concrete' if abs(a)==1 and 0 else col)
            if abs(a)<2: put(i,y+1,j,'black_glass'if a else col)
def traffic():
    for x,z,dz,k in ((178,170,1,'red_wool'),(178,186,1,'white_concrete'),(184,176,1,'light_gray_concrete'),(207,170,1,'red_wool'),(211,70,1,'red_wool'),(205,42,1,'white_concrete')): bus(x,z,dz,k)
    for x,z,dz,k in ((193,60,1,'yellow_wool'),(194,75,1,'black_concrete'),(204,52,1,'white_concrete'),(150,125,0,'black_concrete'),(141,122,0,'white_concrete'),(128,131,0,'yellow_wool'),(244,124,0,'green_wool'),(199,163,1,'yellow_wool'),(199,178,1,'black_concrete')): car(x,z,dz,k)
def tactile():
    """yellow studs: a strip at every crossing and the guiding line along the pavements"""
    d=ndimage.distance_transform_edt(~ZM); dw=ndimage.distance_transform_edt(~wide)
    floor(walk&(d>=1)&(d<2.9)&~kerb,'yellow_wool')

def tree(x,z,h=5,r=3):
    x,z=int(x),int(z); y=gy(x,z); put(x,y,z,'grass_block')
    for i in range(1,h+1): put(x,y+i,z,'trunk')
    n=4 if r<4 else 7; B=[(0,h+r*.45,0,r*.8)]                                                                    # a crown of several tufts, with gaps between them
    for i in range(n): t=2*np.pi*(i+rnd(x,z,i,3)*.7)/n; f=r*(.45+.25*rnd(x,z,i,4)); B.append((np.cos(t)*f,h+rnd(x,z,i,5)*r*.9-.5,np.sin(t)*f,r*(.42+.2*rnd(x,z,i,6))))
    for a in range(-r-1,r+2):
        for b in range(-r-1,r+2):
            for c in range(h-r,h+2*r+1):
                q=min(((a-u)**2+(b-w)**2+((c-v)*1.15)**2)/e/e for u,v,w,e in B)
                if q<=1 and (q<.55 or rnd(x+a,z+b,y+c)<.72): put(x+a,y+c,z+b,'oak_leaves',False)
def lamp(x,z,h,dx,dz):
    y=gy(x,z)
    for i in range(1,h+1): put(x,y+i,z,'post_dark' if i<3 else 'nether_fence')
    for i in (1,2): put(x+dx*i,y+h,z+dz*i,('chain_x' if dx else 'chain_z') if i<2 else 'sea_lantern')
    put(x+2*dx,y+h+1,z+2*dz,'plate')
def signal(x,z,dx,dz,arm=4):
    """signal for cars on an arm over the road; red, because the scramble is open for walkers"""
    y=gy(x,z)
    for i in range(1,7): put(x,y+i,z,'post_dark' if i<3 else 'nether_fence')
    for i in range(1,arm+1): put(x+dx*i,y+6,z+dz*i,'chain_x' if dx else 'chain_z')
    for i,k in enumerate(('black_concrete','red_wool')): put(x+dx*(arm+i),y+6,z+dz*(arm+i),k); put(x+dx*(arm+i),y+7,z+dz*(arm+i),'plate')
SEEN=[]
def walker(x,z):
    y=gy(x,z)
    if any((x-u)**2+(z-v)**2<40 for u,v in SEEN): return
    SEEN.append((x,z))
    for i in (1,2,3): put(x,y+i,z,'nether_fence')
    put(x,y+4,z,'post_dark'); put(x,y+5,z,'plate')
def cells(pred,step):
    out=[]
    for c in map(tuple,np.argwhere(pred)):
        if all((c[0]-o[0])**2+(c[1]-o[1])**2>=step*step for o in out): out.append(c)
    return out
def toroad(x,z): return max(((1,0),(-1,0),(0,1),(0,-1)),key=lambda d:sum(bool(0<=x+d[0]*i<X and 0<=z+d[1]*i<Z and road[x+d[0]*i,z+d[1]*i]) for i in range(1,6)))
def snap(x,z):
    """nearest pavement that is not kerb"""
    a=np.argwhere(walk&~kerb); return tuple(int(v) for v in a[np.argmin(((a+.5-[x,z])**2).sum(1))])
def entrance(x0,z0,w,d,long):
    """covered stairs down to the station: thin glass walls, a roof of iron trapdoors, thin posts"""
    y=max(gy(x0+i,z0+j) for i in range(w) for j in range(d)); n=w if long else d
    for i in range(w):
        for j in range(d):
            x,z=x0+i,z0+j; c=i if long else j; side=(j in(0,d-1)) if long else (i in(0,w-1)); corner=i in(0,w-1) and j in(0,d-1)
            put(x,y,z,'quartz')
            for r in (1,2,3): put(x,y+r,z,'post' if corner else 'light_gray_pane' if side or c==n-1 else None)
            put(x,y+4,z,'plate')
            if not side and 0<c<n-1:
                for r in range(max(y-c+1,1),y+1): put(x,r,z,None)
                put(x,max(y-c,0),z,('qst_gray1' if long else 'qst_gray3') if c<LOW else 'black_concrete')

def furniture():
    d=ndimage.distance_transform_edt(~ZM); on(kerb&(d>2.5)&((XX+ZZ).astype(int)%26>=4),1,'poplar')      # guard rails, open at the crossings and every now and then
    for x,z in F['trees']:
        if 0<=x<X and 0<=z<Z and not wide[int(x),int(z)]: big=np.hypot(x-200,z-127)<55 and z>125; tree(x,z,6 if big else 5,5 if big else 3)
    for x,z in ((169,163),(160,141),(171,146)):
        if not wide[x,z]: tree(x,z,6,4)
    dw=ndimage.distance_transform_edt(~wide)
    for x,z in cells(walk&(dw>1.5)&(dw<2.3)&(d>4)&(XX<290),24): lamp(x,z,8,*toroad(x,z))
    for x,z,cx,cz,h in F['lamps']:
        if h>5 and not wide[int(x),int(z)]: dx,dz=cx-x,cz-z; lamp(int(x),int(z),min(int(round(h)),10),*((int(np.sign(dx)),0) if abs(dx)>abs(dz) else (0,int(np.sign(dz)) or 1)))
    for x,y,dx,dz in ((16.6,20,-1,0),(-24.5,-21.5,1,0),(24,-14.6,0,-1),(-34,13.2,0,1)): signal(*snap(*P(x,y)),dx,dz)      # one signal for the cars of each street
    for x,y,a,l,w in CROSS[:5]+CROSS[12:15]:                                                              # small ones for walkers at both ends of every crossing
        for sd in (-1,1):
            for t in np.arange(3,l/2+6,.5):
                a_=np.radians(a); q=P(x+np.cos(a_)*t*sd-np.sin(a_)*(w/2+.8),y+np.sin(a_)*t*sd+np.cos(a_)*(w/2+.8)); i,j=int(q[0]),int(q[1])
                if 0<=i<X and 0<=j<Z and walk[i,j] and not kerb[i,j]: walker(i,j); break
    for x,z,cx,cz,h in F['signals']:
        x,z=int(x),int(z)
        if h>4 and not wide[x,z]: dx,dz=cx-x,cz-z; signal(x,z,*((int(np.sign(dx)),0) if abs(dx)>abs(dz) else (0,int(np.sign(dz)) or 1)),arm=2)
        elif walk[x,z]: walker(x,z)
    for x,z,_,_,h in F['signs']:
        if walk[int(x),int(z)]: y=gy(x,z); [put(x,y+i,z,'post_gray') for i in range(1,4)]; put(x,y+4,z,'blue_wool')
    for x,y in ((-31.5,-22.8),(-36,-41.6),(-40.5,-66.5),(-5.5,-70),(26,54),(7.5,61)):                       # bus stops
        q=snap(*P(x,y)); h=gy(*q); [put(q[0],h+i,q[1],'post_gray') for i in (1,2)]; put(q[0],h+3,q[1],'white_concrete'); put(q[0],h+4,q[1],'blue_wool')
    for e in ((158,112,10,4,True),(166,148,4,10,False),(168,169,4,10,False),(182,103,9,4,True),(216,107,8,4,True),(231,111,9,4,True)): entrance(*e)
def plaza():
    """square in front of the Hachiko gate: red-brown paving with yellow guiding lines, a grass bed with trees, the dog on its pedestal, the tourist office"""
    m=PLAZA&~kerb; floor(m,'polished_granite'); floor(m&((XI%12==6)|(ZI%12==4)),'polished_andesite')
    q=[(209,136),(222,150),(222,182),(240,150),(222,150)]
    for (x0,z0),(x1,z1) in zip(q[:-1],q[1:]):
        for t in np.linspace(0,1,200):
            x,z=int(x0+(x1-x0)*t),int(z0+(z1-z0)*t)
            if m[x,z]: put(x,gy(x,z),z,'yellow_wool')
    bed=(K==4)&(XX<290); e=bed&~ndimage.binary_erosion(bed,N8); on(bed&~e,1,'grass_block'); on(e,1,'quartz')
    b=np.argwhere(bed&(ndimage.distance_transform_edt(bed)>2.4))
    for x,z in [c for i,c in enumerate(b) if i%23==11]: H[x,z]+=1; tree(x,z,4,3); H[x,z]-=1
    x,z=(int(v) for v in P(7.1,-48.9)); y=gy(x,z)
    for a in range(-2,3):
        for b in range(-2,3): put(x+a,y,z+b,'polished_andesite'); put(x+a,y+1,z+b,'quartz' if max(abs(a),abs(b))==2 else 'grass_block')
    for a in (0,1): put(x+a,y+1,z,'polished_diorite'); put(x+a,y+2,z,'polished_diorite')
    put(x,y+3,z,'brown_terracotta'); put(x+1,y+3,z,'qst_dark1'); put(x,y+4,z,'brown_terracotta')       # sitting, looking to the crossing

def viaduct():
    """JR tracks across the street: steel girders, ballast, rails; dark arches where it stands on the ground"""
    m=ndimage.binary_closing(np.pad(F['bridge']==8,3),N8,iterations=3)[3:-3,3:-3]; e=m&~ndimage.binary_erosion(np.pad(m,1,mode='edge'))[1:-1,1:-1]; y=LOW+7
    for x,z in np.argwhere(m):
        G[x,y+1:y+4,z]=0
        if K[x,z]==0:
            for i in range(H[x,z]+1,y-1): put(x,i,z,('smooth_stone' if (x+z)%7<2 or i==y-2 else 'black_glass' if i>H[x,z]+2 else 'black_concrete') if e[x,z] else 'stone')
        put(x,y-1,z,'polished_andesite' if e[x,z] else 'smooth_basalt' if (z%4 and x%6) else 'polished_deepslate'); put(x,y,z,'stone')
        if e[x,z]: put(x,y,z,'polished_andesite'); put(x,y+1,z,'smooth_stone'); put(x,y+2,z,'light_gray_pane')
    for z in range(Z):
        r=np.where(m[:,z])[0]
        if len(r)<9: continue
        for o in range(3,min(r[-1]-r[0]-2,22)):
            t=(o-3)%5
            if t<3: put(r[0]+o,y,z,'polished_deepslate' if t in(0,2) else 'spruce_planks' if z%2 else 'stone')
        if z%18==4:                                                                                      # masts of the overhead line
            for x in (r[0]+1,r[-1]-1): [put(x,i,z,'post_gray') for i in range(y+1,y+7)]
            for x in range(r[0]+2,r[-1]-1): put(x,y+6,z,'chain_x')

# ---- the two towers, turned by three shears: every column of blocks keeps its place in the pattern, none is lost or doubled
def turn(shape,deg,cx,cz):
    """cell (i,k) of a building -> cell of the map, for a turn by deg about its middle, which lands on cx,cz"""
    i,k=np.meshgrid(np.arange(shape[0]),np.arange(shape[2]),indexing='ij'); t=np.radians(deg); a,b=-np.tan(t/2),np.sin(t); mx,mz=(shape[0]-1)/2,(shape[2]-1)/2
    x=i-mx; z=k-mz; x=x+np.round(a*z); z=z+np.round(b*x); x=x+np.round(a*z); return np.floor(x+cx).astype(int),np.floor(z+cz).astype(int)
def tower(g,deg,corner,at,base,own,body=None):
    """corner: cell of g that lies on the surveyed point `at`"""
    c=np.array([(g.shape[0]-1)/2,(g.shape[2]-1)/2])-corner; t=np.radians(deg); cx=at[0]+c[0]*np.cos(t)-c[1]*np.sin(t); cz=at[1]+c[0]*np.sin(t)+c[1]*np.cos(t)
    xs,zs=turn(g.shape,deg,cx,cz); n=0
    if body is None: body=ndimage.binary_fill_holes(ndimage.binary_opening(g[:,2:12].any(1),iterations=2))
    for i in range(g.shape[0]):
        for k in range(g.shape[2]):
            x,z=xs[i,k],zs[i,k]
            if not(0<=x<X and 0<=z<Z): n+=int(g[i,:,k].any()); continue
            col=g[i,:,k]; d=G[x,base:base+len(col),z]
            if body[i,k]: d[:]=col[:len(d)]
            elif (K[x,z]==0 and L[x,z] in (0,own)) or col[:12].any()==0: d[:]=np.where(col[:len(d)]>0,col[:len(d)],d)
    print('columns outside the map',n); return xs,zs
def towers():
    from scramble import scramble
    import facade; d=os.environ.get('BLOCKS')
    s=np.load(f'{d}/scramble_blocks.npy'); h=np.load(f'{d}/hikarie_blocks.npy')[:,:,::-1].transpose(2,1,0)          # Hikarie as drawn: station front to the west
    tower(s,-33.9,(3,3),(333,204),int(np.median(H[L==191]))+0,191); tower(h,-30,(38,4),(417.3,118.4),int(H[418,128]),HIKARIE)
    g=np.load(f'{d}/stream_blocks.npy'); b=ndimage.binary_fill_holes(g[:,14:].any(1)); g=g*b[:,None,:]; w=g[::-1,:,::-1].copy()        # its own strip of pavement stays behind
    for p,q in (('hatch_s','hatch_n'),('hatch_e','hatch_w')): m,n=g[::-1,:,::-1]==ID[p],g[::-1,:,::-1]==ID[q]; w[m]=ID[q]; w[n]=ID[p]    # half a turn
    tower(w,30.2,(g.shape[0]-62.5,g.shape[2]-33.5),(483.2,322.4),row(12),STREAM,b[::-1,::-1])
def row(e): return int(round(e-15.2))+LOW+1
def bridges():
    """footbridges, stairs and piers as surveyed; the motorway with its carriageway"""
    R=np.round(F['roof']-15.2).astype(int)+LOW+1
    for x,e,z in F['decks']:
        y=row(e)
        if y>H[x,z] and not(L[x,z] and y<=R[x,z]): put(x,y,z,'smooth_stone')
    m=F['motor']>0; y=row(30)
    for x,z in np.argwhere(m): put(x,y,z,'powder'); put(x,y-1,z,'smooth_stone')                        # powder falls when nothing carries it
    for x in range(X):
        c=np.where(m[x])[0]
        if len(c)<8: continue
        a,b=c[0],c[-1]; [put(x,y+1,z,'smooth_stone') for z in (a,b,(a+b)//2)]
        if a>0 and b<Z-1 and x%9<4: [put(x,y,int(a+(b-a)*t),'white_concrete') for t in (.25,.75)]
def river():
    m=F['river']
    for x,z in np.argwhere(m): G[x,2:H[x,z]+1,z]=0; put(x,1,z,'water'); put(x,0,z,'stone')
    near=ndimage.distance_transform_edt(~m); free=(K==0)&(L==0)&(near>2)&(near<4); free&=~ndimage.binary_dilation(L>0,N8,iterations=2)
    for x,z in cells(free,9): tree(x,z,4,2)

HIKARIE=int(L[490,100]); STREAM=int(L[484,325])
def masses():
    """the buildings exactly as surveyed: hollow white boxes one block thick on their outlines, every lot closed for itself, light grey roofs, nothing on the fronts"""
    lots=ndimage.find_objects(L*~np.isin(L,(191,HIKARIE,STREAM)) if os.environ.get('BLOCKS') else L); R=np.round(F['roof']-15.2).astype(int)+LOW+1
    for k,q in enumerate(lots,1):
        if q is None: continue
        m=np.pad(L[q]==k,1); t=np.where(m,np.pad(R[q],1),0); b=np.pad(H[q],1,mode='edge'); g0=G[q[0],:,q[1]]; low=t.copy()
        s=t-area_opening(t,6,connectivity=2)                                                                   # needles of fewer than six blocks across are slivers of the survey mesh, not building
        if (s>25).any(): print('lot',k,'needles cut:',int((s>25).sum()),'cells',int(s.max()),'high',flush=True); t=np.where(s>25,t-s,t); low=t.copy()
        for ax in (0,1):
            for d in (-1,1): low=np.minimum(low,np.where(np.roll(m,d,ax),np.roll(t,d,ax),0))                 # lowest neighbour: the wall reaches down to it
        bot=0
        if k in (151,175,200): bot=int(np.median(R[q][L[q]==k]))-(10 if k==175 else 8)
        if k in (13,14,23,148,184,247): bot=int(np.median(R[q][L[q]==k]))-4                       # passages over a street
        for i,j in np.argwhere(m):
            top=min(max(t[i,j],b[i,j]+1),TOP-1); lo=max(low[i,j]+1,b[i,j]+1,bot); col=g0[i-1,:,j-1]
            col[max(b[i,j]+1,bot):top+1]=0; col[min(lo,top):top+1]=ID['white_concrete']
            if low[i,j]>0: col[top]=ID['light_gray_concrete']
            if bot: col[bot]=ID['white_concrete']
def deck():
    """railway viaduct as a plain slab with its two edges"""
    m=ndimage.binary_closing(np.pad(F['bridge']==8,3),N8,iterations=3)[3:-3,3:-3]; e=m&~ndimage.binary_erosion(np.pad(m,1,mode='edge'))[1:-1,1:-1]; y=LOW+7
    for x,z in np.argwhere(m):
        G[x,y-1:y+4,z]=0; put(x,y-1,z,'smooth_stone'); put(x,y,z,'smooth_stone')
        if e[x,z]: put(x,y+1,z,'smooth_stone'); [put(x,i,z,'smooth_stone') for i in range(H[x,z]+1,y-1) if K[x,z]==0]
def shibuya():
    """streets, bare building masses and the finished towers (from the folder BLOCKS); with FULL=1 the version with fronts, signs, trees, traffic and the two detailed towers"""
    ground(); paint(); details(bool(os.environ.get('FULL')))
    if os.environ.get('FULL'):
        import shibuya_city as C
        plaza(); tactile(); viaduct(); C.city(); furniture(); traffic(); towers()
    else: floor(PLAZA&~kerb,'polished_granite'); masses(); deck(); bridges(); river(); towers() if os.environ.get('BLOCKS') else None
    return G[:,:int(np.where(G.any((0,2)))[0].max())+1]
