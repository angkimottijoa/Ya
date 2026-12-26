"""Suzhou Museum of Contemporary Art, Jinji Lake (BIG, 2025), 1.5 blocks = 1 m.
Place and size of the roofs and covered walks were measured on one published vertical aerial photograph (scale from the length of cars, 0.144 m per unit);
heights and the sweep of the roofs are estimated from photographs. No drawings are open. The Ferris wheel is left out.
Units of the plan: U = px of the turned photograph; x along the road front, z towards the road."""
import math,os,numpy as np
from scipy import ndimage
from facade import ID,rnd,green
K=.216; PX,PZ=1116,776; X0,Z0=170,130; M=1.5; X,Z=420,340; Y=48; G=np.zeros((X,Y,Z),np.uint8)
CROSS=ndimage.generate_binary_structure(2,1); BOX=np.ones((3,3)); XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij')
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def rect(r,h=0):
    """plan units to blocks; high things stand a little too far out on a vertical photograph: h (m) takes that back"""
    f=1-h/430; x0,z0,x1,z1=r; q=lambda v,c,o: ((c+(v-c)*f)-o)*K+8
    return tuple(int(round(v)) for v in (q(x0,PX,X0),q(z0,PZ,Z0),q(x1,PX,X0),q(z1,PZ,Z0)))
def tip(c):
    """the raised corners go up a little more than estimated (28 %), or blocks flatten the sweep"""
    lo=min(c); return tuple(lo+(v-lo)*1.28 if v>lo+1 else v for v in c)
def surf(R,c,sag):
    """Coons patch over a rectangle: every edge hangs like a chain between its two corners. c: heights (m) of the corners -x-z, +x-z, +x+z, -x+z"""
    x0,z0,x1,z1=R; u=(XX-x0)/(x1-x0); v=(ZZ-z0)/(z1-z0); a,b,d,e=c; sx,sz=sag if isinstance(sag,tuple) else (sag,sag)
    E=lambda p,q,t,s: p*(1-t)+q*t-max(s,abs(p-q)/4)*4*t*(1-t)
    top,bot,lef,rig=E(a,b,u,sx),E(e,d,u,sx),E(a,e,v,sz),E(b,d,v,sz)
    h=(1-v)*top+v*bot+(1-u)*lef+u*rig-((1-u)*(1-v)*a+u*(1-v)*b+u*v*d+(1-u)*v*e)
    return h*M,(u>=0)&(u<1)&(v>=0)&(v<1)
# pavilions: lower roof(s) and top roof; front corner (+x+z) is where the ribbon folds down
P=[ # (rect, corners, sag, overhang of the roof in blocks)
 [((500,240,815,545),(10.5,9.5,6,9),2.2,5),((520,248,765,495),(16.5,15.5,10.5,15),2.2,3)],
 [((800,222,1150,560),(10.5,11,6,10),2.4,5),((828,300,1143,530),(17,17.5,11,16),2.4,3)],
 [((205,497,490,790),(10,9.5,6,10.5),2.2,5),((215,505,475,755),(16,15.5,10.5,16.5),2.2,3)],
 [((463,718,815,1078),(9.5,10,6,11),2.4,5),((490,800,808,1040),(16,15.5,10.5,17),2.4,3)],
 [((805,560,1302,1062),(11,10.5,6.5,10.5),2.8,5),((838,585,1288,1030),(17,17,11.5,16.5),2.8,4),((895,612,1262,972),(23,23.5,17,22),2.8,3)],
 [((972,1160,1325,1478),(10,10,6,11),2.4,5),((1002,1185,1315,1445),(16.5,15.5,10.5,17),2.4,3)],
 [((1342,672,1692,1022),(10.5,11,6,9.5),2.4,5),((1392,705,1682,1008),(16.5,17.5,10.5,15.5),2.4,3)],
 [((1660,928,1942,1186),(9.5,10.5,6,9),2.2,5),((1690,940,1935,1172),(15.5,16.5,10.5,15),2.2,3)],
 [((1382,1158,1656,1442),(9,9.5,6,10.5),2.2,5),((1398,1172,1648,1432),(15.5,15.5,10.5,16.5),2.2,3)],
 [((1748,1408,1972,1612),(6.6,6.6,5,6.8),.8,4),((1798,1408,1968,1604),(12,12,8.8,12),1.1,3)],
 [((1302,160,1692,525),(8.5,9.5,5.5,9),2.2,5),((1340,200,1660,490),(14.5,15.5,10,14.5),2.4,3)] ]
# covered walks: rect, corner heights, sag along x and z
W=[((752,262,806,985),(9.5,9.5,8,8),(0,3.6)),((475,503,760,545),(8,8.5,8,7.5),(3,0)),((485,1036,1210,1080),(7,7,7,7.5),(2,0)),((1205,960,1302,1190),(7,7.5,8,7.5),(0,2)),
   ((1345,662,1915,702),(8.5,5,5,8),(2.4,0)),((1360,1005,1402,1420),(7.5,7.5,6.5,6.5),(0,2)),((1400,1146,1890,1194),(7.5,7,6.5,7),(2.2,0)),((1884,1175,1952,1510),(8.5,8.5,6.5,6.5),(0,3)),
   ((1636,1386,1900,1426),(6.5,7,6.5,6),(1.8,0)),((211,345,249,520),(5,5,8,8),(0,1.4)),((1318,1392,1402,1438),(6.5,6.5,6,6),(1,0)),((1690,930,2005,952),(8,4.6,4.6,7.5),(1.5,0)),((508,205,535,262),(5,5,8.5,8.5),(0,1))]
R=[]                                                                                                       # all roofs: height field, mask, inner building mask or None, pavilion number, tier
for n,ts in enumerate(P):
    for t,(r,c,s,o) in enumerate(ts):
        b=rect(r,sum(c)/4); h,m=surf(b,tip(c),tuple(1.35*v for v in (s,s))); x0,z0,x1,z1=b; i=(XX>x0+o)&(XX<x1-o)&(ZZ>z0+o)&(ZZ<z1-o); R.append((h,m,i,n,t,b))
for r,c,s in W:
    b=rect(r,sum(c)/4); h,m=surf(b,c,s); R.append((h,m,None,-1,0,b))
def er(m,n=1,b=BOX): return ndimage.binary_erosion(m,b,iterations=n)
def di(m,n=1,b=BOX): return ndimage.binary_dilation(m,b,iterations=n)
ROOF_=os.environ.get('RF','half_dior_'); FL=10                                                                                                      # upper floor
def roofs():
    for h,m,i,n,t,b in R:
        for h2,m2,i2,n2,t2,_ in R:
            if n2==n and n>=0 and t2>t: m=m&~er(i2)                                                        # open to the storey above
            elif n<0 and n2>=0 and t2==0: m=m&~er(i2,2)
        q=np.floor(h*2+.5).astype(int); inn=er(np.pad(m,1))[1:-1,1:-1]
        for x,z in np.argwhere(m):
            nb=[q[a,c] for a,c in ((x-1,z),(x+1,z),(x,z-1),(x,z+1)) if 0<=a<X and 0<=c<Z and m[a,c]]; lo=min(q[x,z],min(nb)+1) if nb else q[x,z]
            for k in range(lo,q[x,z]+1):                                                                 # steep places: close the step below
                y=k//2; put(x,y,z,'polished_diorite' if k%2 and k>lo else ROOF_+('top' if k%2 else 'bottom'))
            y=lo//2
            if inn[x,z] and G[x,y-1,z]==0: put(x,y-1,z,'half_spruce_top')
class In(dict):
    def __missing__(s,k): return None
IN_=In(); MULL=os.environ.get('MU','fence'); GL=os.environ.get('GL','gray_pane')
def glaze(ring,out,start):
    """ribbed glass between slender steel posts; start: height to go up or down from"""
    IN_.clear(); inner=~out&~ring
    for x,z in np.argwhere(ring):
        for a,b in ((2,0),(-2,0),(0,2),(0,-2)):
            if 0<=x+a<X and 0<=z+b<Z and inner[x+a,z+b] and inner[x+a//2,z+b//2]: IN_[x,z]=(x+a,z+b)
        y,d=start(x,z)
        while 0<y<Y and G[x,y,z]==0: put(x,y,z,GL); IN_[x,z] and put(IN_[x,z][0],y,IN_[x,z][1],os.environ.get('G2','green_glass'),False); y+=d
    front=di(ring,1,CROSS)&out; mark=di(out,1)
    for x,z in np.argwhere(front):
        c=z if (0<x<X-1 and (ring[x-1,z] or ring[x+1,z])) else x
        if c%3: continue
        y,d=start(x,z)
        while 0<y<Y and G[x,y,z]==0: put(x,y,z,MULL); y+=d
def walls():
    B=np.zeros((X,Z),bool)
    for h,m,i,n,t,b in R:
        if n>=0 and t==0: B|=i
    ring=B&~er(B); glaze(ring,~B,lambda x,z:(1,1))
    for h,m,i,n,t,b in R:
        if n<0 or t==0: continue
        q=np.floor(h*2+.5).astype(int); ring=i&~er(i); glaze(ring,~i,lambda x,z:(int(q[x,z])//2-2,-1))
    return B
def columns():
    for h,m,i,n,t,b in R:
        if t: continue
        x0,z0,x1,z1=b; pts=[]; walk=n<0
        for x in range(x0+1,x1-1):
            if (x-x0)%9==4 or x==x1-2: pts+=[(x,z0+1),(x,z1-2)]
        for z in range(z0+1,z1-1):
            if (z-z0)%9==4 or z==z1-2: pts+=[(x0+1,z),(x1-2,z)]
        if walk: pts=[(x,z) for x,z in pts if (x1-x0>z1-z0 and z in(z0+1,z1-2)) or (x1-x0<=z1-z0 and x in(x0+1,x1-2))]
        for x,z in pts:
            if BLD[x,z] or di(BLD)[x,z]: continue
            y=1
            while y<Y and G[x,y,z]==0: put(x,y,z,MULL); y+=1
def inside():
    """white floors and cores, an upper floor under every top roof with a stair, invisible light so that the glass is not black"""
    for x,z in np.argwhere(BLD): put(x,0,z,'quartz')
    for h,m,i,n,t,b in R:
        if n<0 or t!=1: continue
        f=er(i,1); x0,z0,x1,z1=b; cx,cz=(x0+x1)//2,(z0+z1)//2; free=lambda y: f&(G[:,y]==0)
        well=(XX>x0+8)&(XX<x0+21)&(ZZ>z0+9)&(ZZ<z0+13)
        for x,z in np.argwhere(free(FL)&~well): put(x,FL,z,'quartz')
        for j in range(FL):
            for w in range(3): put(x0+11+j,1+j,z0+9+w,'qst_gray2')
        for x,z in np.argwhere(di(well)&~well&f):
            if x<x0+21: put(x,FL+1,z,'clear_pane',False)
        for x in range(cx-6,cx+7):
            for z in range(cz-4,cz+5):
                if abs(x-cx)==6 or abs(z-cz)==4:
                    y=1
                    while y<Y and G[x,y,z] in (0,ID['quartz']) and not(abs(x-cx)<2 and (y%FL) in(1,2,3,4) and z>cz): put(x,y,z,'white_concrete'); y+=1
    near=er(BLD,2)
    for x,z in np.argwhere(near):
        if x%11==2 and z%11==2:
            for y in range(3,30,4):
                if G[x,y,z]==0 and (G[x,y+1:,z]>0).any(): put(x,y,z,'light')
def tree(x,z,h,r,k=0):
    for y in range(1,h): put(x,y,z,'trunk',False)
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for d in range(-r+1,r+k):
                if math.hypot(a,b,d*(1.2 if not k else .7))<r-.1-rnd(x+a,h+d,z+b)*.9: put(x+a,h+d,z+b,green(x+a,h+d,z+b),False)
# gardens (plan units): centre, half axes; lawn / planted / water
GARDEN=[('p',(260,1020),(80,26)),('p',(420,1100),(90,30)),('p',(640,1190),(120,24)),('p',(860,1300),(90,24)),('p',(1050,1420),(35,60)),('p',(1130,1505),(60,26)),('p',(1330,1590),(110,22)),('p',(1560,1640),(110,26)),('p',(1880,1680),(110,35)),('g',(700,1120),(110,26)),('p',(480,470),(18,40)),('p',(330,265),(120,30)),('p',(330,360),(70,60)),('p',(400,420),(50,45)),('g',(120,430),(60,120)),('p',(180,620),(30,150)),('g',(150,260),(150,40)),('p',(560,190),(200,28)),('p',(930,190),(160,26)),('p',(1090,185),(60,35)),('p',(1180,120),(60,40)),
 ('w',(650,640),(70,60)),('p',(560,585),(45,40)),('p',(710,565),(38,30)),('p',(700,680),(30,22)),('p',(870,1065),(50,28)),('p',(975,1070),(40,30)),('w',(1110,1105),(80,38)),('p',(1010,1130),(60,22)),
 ('g',(870,1200),(45,38)),('p',(310,1090),(90,30)),('g',(280,900),(55,70)),('w',(1010,560),(75,25)),('w',(1530,1080),(70,50)),('p',(1440,1070),(55,50)),('p',(1590,1035),(35,30)),('p',(1500,1130),(60,20)),
 ('b',(1770,1270),(85,60)),('g',(1650,1520),(95,85)),('p',(1560,1480),(50,60)),('p',(1700,1450),(35,30)),('p',(1700,1590),(50,30)),('w',(1330,1250),(28,130)),('p',(1230,1520),(80,32)),('p',(1420,1530),(45,42)),('p',(1130,1560),(50,28)),
 ('p',(1240,250),(35,60)),('p',(1450,545),(50,30)),('p',(1620,540),(55,30)),('p',(1710,565),(40,40)),('w',(1800,800),(80,85)),('p',(1790,640),(70,30)),('p',(1960,1040),(22,90)),('g',(2020,1250),(50,100)),('p',(2010,1500),(35,90)),('p',(1040,680),(1,1)),('p',(1310,850),(15,130)),('p',(250,1010),(60,30))]
def site():
    for x in range(X):
        for z in range(Z): put(x,0,z,'polished_andesite')
    a=(XX-8)/K+X0; b=(ZZ-8)/K+Z0; roof=np.zeros((X,Z),bool)
    for h,m,*_ in R: roof|=m
    lake=np.interp(a,(170,480,830,1250,1500,1700,1950,2010,2120),(372,195,70,-10,40,220,560,800,1010)); road=np.interp(a,(170,400,560,1000,1400,1750,2150),(1075,1130,1230,1490,1640,1720,1740))
    for x,z in np.argwhere(b<lake-14): put(x,0,z,'water')
    for x,z in np.argwhere((b>=lake-14)&(b<lake-2)): put(x,0,z,'smooth_stone')
    for x,z in np.argwhere(b>road): put(x,0,z,'gray_concrete')
    for x,z in np.argwhere((b>road)&(b<road+8)): put(x,0,z,'smooth_stone')
    for x,z in np.argwhere(abs(b-road-65)<3): (x//4)%2 and put(x,0,z,'white_concrete')
    for x,z in np.argwhere(b>road+125): put(x,0,z,None)
    for x,z in np.argwhere((XX<1)|(XX>X-1)|(ZZ<1)|(ZZ>Z-1)): G[x,0,z]==ID['water'] and put(x,0,z,'smooth_stone')          # a rim keeps the lake in
    land=(b>lake+4)&(b<road-4); free=~di(roof,2)&land; wob=np.array([[rnd(x//6,z//6,4) for z in range(Z)] for x in range(X)]); wob=ndimage.gaussian_filter(wob,3)
    for k,(cx,cz),(rx,rz) in GARDEN:
        m=(((a-cx)/rx)**2+((b-cz)/rz)**2<.72+wob*.6)&free
        for x,z in np.argwhere(m):
            if k=='w': put(x,0,z,'water'); continue
            put(x,0,z,'grass_block'); r=rnd(x,z,3); rim=not er(m)[x,z] if False else False
            if k=='p' and r<.42: put(x,1,z,'leaves' if rnd(x//3,z//3,8)<.6 else 'fern')
            elif k=='g' and r<.06: put(x,1,z,'fern')
            elif k=='b' and r<.25: put(x,1,z,'fern')
        if k=='w':
            for x,z in np.argwhere(di(m)&~m): put(x,0,z,'smooth_basalt')
        c=np.argwhere(m); n={'p':115,'g':330,'b':26,'w':10**9}[k]
        for j in range(len(c)//n+(k=='p')):
            if not len(c): break
            x,z=c[int(rnd(int(cx),j,int(cz))*len(c))]; far=ndimage.distance_transform_edt(~roof)[x,z] if False else 9
            tree(int(x),int(z),*((8+int(rnd(x,z,1)*6),2,3) if k=='b' else (6+int(rnd(x,z,1)*5),3+int(rnd(x,z,2)*2))))
def suzhou():
    global BLD
    BLD=np.zeros((X,Z),bool)
    for h,m,i,n,t,b in R:
        if n>=0: BLD|=i
    roofs()
    b=rect((1832,1430,1884,1518),11)                                                                      # the louvred opening in the smallest roof
    for x in range(b[0],b[2]):
        for z in range(b[1],b[3]):
            y=int(np.flatnonzero(G[x,:,z]).max()); o=G[x,y,z]==ID[ROOF_+'bottom']; (x-b[0])%3 and put(x,y,z,'half_black_'+('bottom' if o else 'top'))
    walls(); columns(); inside(); doors(); site_after(); return G
def doors():
    for h,m,i,n,t,b in R:
        if n<0 or t: continue
        x0,z0,x1,z1=b; cx,cz=(x0+x1)//2,(z0+z1)//2
        for x in range(X):
            if abs(x-cx)<=1: 
                for z in list(range(z0,z0+8))+list(range(z1-8,z1)):
                    for y in range(1,5): put(x,y,z,None)
        for z in range(cz-1,cz+2):
            for x in list(range(x0,x0+8))+list(range(x1-8,x1)):
                for y in range(1,5): put(x,y,z,None)
def site_after():
    g=G.copy(); G[:]=0; site(); s=G.copy(); m=g>0; s[:,0]=np.where(g[:,0]>0,g[:,0],s[:,0]); s[:,1:]=np.where(m[:,1:],g[:,1:],s[:,1:]); G[:]=s
