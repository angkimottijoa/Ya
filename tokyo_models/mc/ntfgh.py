"""Ng Teng Fong General Hospital, Jurong East, Singapore (HOK, CPG Consultants, Studio 505, 2015), 1.5 blocks = 1 m.
Outlines and storey counts: Overture Maps / OpenStreetMap contributors (ODbL), turned by 37.8 degrees so that the long front lies along x. +z is the south-west front with the footbridge.
A ward storey is 6 blocks (4 m), measured on photographs against the width of the plan; the facades, the crown, the stairs and the bridge follow photographs. Rooms are simplified.
Not built: the clinic tower across the side road and Jurong Community Hospital, two separate buildings."""
import math,os,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
from skimage.draw import polygon as fillpoly
from facade import ID,rnd,green
WEST=[(-44.5,-28.1),(-47.1,-23.2),(-48.3,-23.4),(-49.3,-23.1),(-50.1,-22.3),(-50.7,-21.2),(-50.6,-20.1),(-50,-18.7),(-54,-13.7),(-55.1,-13.7),(-56.1,-13.4),(-56.8,-12.6),(-57.2,-11.7),(-57.3,-10.7),(-56.9,-9.4),(-59.8,-2.9),(-60.9,-2.9),(-61.8,-2.4),(-62.3,-1.5),(-62.5,-0.5),(-62.2,0.5),(-61.6,1.5),(-62.7,8.1),(-63.7,9),(-63.9,10),(-63.6,11.1),(-62.4,11.8),(-60.4,12.2),(-59.8,13.2),(-60.5,15.2),(-61.7,16),(-62.6,17),(-65.7,24.3),(-65.7,25.7),(-65,27),(-63.9,27.9),(-62.2,28.2),(-62.9,28.8),(-63.2,29.6),(-63.1,30.6),(-62.5,31.9),(-61.6,33.4),(-59.8,35.4),(-57.7,37),(-56.1,37.7),(-54.4,38.1),(-52.2,38.2),(-50,37.9),(-47.1,37.7),(-46.3,37.3),(-45.9,36.8),(-45.7,36.1),(-46,35.3),(-46.5,34.8),(-47,34.3),(-45.8,29.2),(-44.7,28.8),(-43.9,27.9),(-43.7,26.8),(-44.1,25.5),(-41.8,21.7),(-40.7,21.7),(-39.6,21.5),(-38.6,20.9),(-38.1,19.9),(-37.9,18.7),(-38,17.3),(-31.7,12.7),(-30.3,12.3),(-18.6,12.6),(-18.8,6.6),(-19,2.6),(-19,0.4),(-18.3,-1.4),(-17.3,-2.7),(-16.2,-3.6),(-15,-4.3),(-12.8,-4.9),(-21.7,-18),(-31.5,-21.3),(-33.7,-22.2),(-33.2,-25),(-33.7,-25.8),(-34.5,-26.6),(-38.7,-29.1),(-41.7,-30.3),(-42.2,-30.5),(-43.2,-31),(-43.9,-30.8),(-44.4,-30.3),(-44.9,-29.4),(-44.8,-28.7)]
PODIUM=[(29.2,43.1),(87.7,42.5),(91.8,41.5),(95.7,38.5),(98.7,34.9),(100.1,31.5),(100.7,28.1),(101.4,24),(101.2,19.9),(100.1,15.4),(97.4,11.3),(95.7,9.5),(92.8,8.3),(73.4,6.9),(76.9,3.6),(80.4,0),(82.7,-3.6),(84.2,-7.7),(84.3,-12.5),(83.3,-18.6),(81.9,-22),(79.9,-25),(77.7,-27.1),(75.2,-28.9),(72.2,-30.3),(68.7,-31.2),(-41.7,-30.3),(-44.4,-30.3),(-64.7,-30.1),(-67.6,-29.6),(-70.6,-28.5),(-73.7,-26.5),(-76.3,-24.3),(-78.6,-21.3),(-80.2,-18.1),(-81.3,-14.5),(-81.4,-11.5),(-81.3,-8.8),(-80.8,-5.9),(-79.6,-3),(-78,-0.3),(-76,2.1),(-73.2,4.3),(-69.5,6.4),(-68.4,8),(-67.7,10),(-68.1,25.5),(-67.2,29.5),(-65.1,33.5),(-62.5,36.7),(-58.7,40.2),(-55,42.1),(-52.2,43.1),(-14.2,43.4),(9.8,43.2)]
TOWER=[(29.7,5.6),(22.4,-2.2),(14.4,-11.1),(13.5,-12.3),(13.1,-13.3),(12.1,-17.9),(11,-21.4),(10.1,-22.4),(9.1,-22.3),(7.5,-20.6),(5.4,-18.2),(2.7,-13.6),(-0.3,-13.6),(-0.8,-15.6),(-2,-16.8),(-3.6,-17),(-4.7,-16.2),(-5.6,-15.1),(-5.5,-12.8),(-6.7,-7.7),(-8.4,-6),(-10.2,-4.9),(-12.8,-4.9),(-15,-4.3),(-16.2,-3.6),(-17.3,-2.7),(-18.3,-1.4),(-19,0.4),(-19,2.6),(-18.8,6.6),(-18.6,12.6),(-17.9,13.5),(-16.7,15.4),(-14.2,19),(-13,20.3),(-11.4,21.1),(-9.7,21.5),(-7.9,21.3),(-6.3,20.5),(-4.8,19.4),(-3.6,17.7),(-1.9,15.1),(-0.9,14.2),(2.2,13.2),(2.8,13.6),(5.4,19.5),(6.5,22),(7.6,23.6),(8.8,24),(9.8,23.9),(10.9,23),(12.9,20.7),(14,19.2),(15.8,17.6),(17.2,17.3),(19,18),(19.8,18.6),(22.2,21.8),(22.2,22.5),(21.9,23.5),(12,28.4),(10.4,27.9),(9,28.2),(8.2,28.6),(7.3,29.5),(4.8,34.4),(4.2,35.7),(4.2,37.1),(5,38.3),(5.8,39.1),(7.1,39),(8.8,38.3),(9.5,38.3),(9.8,43.2),(9.9,46.9),(10.4,47.4),(21.5,46.9),(22.8,47.6),(23.8,47.7),(24.9,47.4),(25.9,46.6),(26.6,45.8),(26.9,44.6),(29.2,43.1),(35,39),(36.8,38.2),(37.5,37.2),(37.5,29.4),(39.2,28),(46.7,29.3),(48.1,29.1),(49.2,28.4),(50.1,27.5),(50.5,26.3),(50.7,24.8),(55.4,19.7),(55.5,18.4),(56.8,17.6),(57.8,16.5),(58.4,15.1),(58.1,13.4),(59.8,3.3),(60.8,2.4),(61.4,0.9),(61.6,-0.4),(61,-1.7),(60,-2.7),(59.7,-12.3),(59,-13),(59.7,-14.8),(60.1,-16.5),(59.7,-17.5),(59.1,-18.3),(58.4,-18.8),(57.1,-19.1),(52.4,-25.1),(52.5,-26.1),(52.2,-27.1),(51.8,-27.7),(50.8,-28.3),(50.2,-28.5),(49.4,-28.3),(48.6,-27.6),(44.3,-22.3),(43.7,-21.8),(43,-22),(42.9,-22.4),(42.8,-23.1),(42.4,-24.3),(41.7,-24.9),(40.8,-25.5),(39.6,-25.4),(38.6,-25.1),(37.9,-24.3),(35.5,-16.7),(35.3,-15.2),(36,-14.2),(36.9,-13.7),(37.6,-13.4),(37.9,-11.6),(38.4,-11.2),(39.4,-11.4),(40.4,-8.5),(41.3,-5.7),(41.7,-2.5),(41.2,1.7),(40.1,5.6),(38,8.8),(35.8,11.6),(34.7,12.1),(33.8,11.8)]
M=1.5; X0,Z0=-94,-52; X,Y,Z=304,140,228; G=np.zeros((X,Y,Z),np.uint8); CROSS=ndimage.generate_binary_structure(2,1); BOX=np.ones((3,3),bool)
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); MX,MZ=XX/M+X0,ZZ/M+Z0                       # metres of the plan
bx=lambda x,z: ((x-X0)*M,(z-Z0)*M)
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k,over=True):
    if 0<=y<Y: m=m if over else m&(G[:,y]==0); G[:,y][m]=ID[k] if k else 0
def er(m,n=1,b=CROSS): return ndimage.binary_erosion(m,b,iterations=n)
def di(m,n=1,b=CROSS): return ndimage.binary_dilation(m,b,iterations=n)
def edge(m): return m&~er(m,1,BOX)                                                                            # joined side by side on slanting walls too, so panes connect
def poly(P):
    """signed distance in blocks, inside negative"""
    q=np.array([bx(*p) for p in P]); m=np.zeros((X*4,Z*4),bool); a,b=fillpoly(q[:,0]*4,q[:,1]*4,m.shape); m[a,b]=True
    d=ndimage.distance_transform_edt(~m)-ndimage.distance_transform_edt(m); return d[2::4,2::4]/4
def length(sd):
    """running length along the outline for every cell"""
    c=max(measure.find_contours(sd,0),key=len); s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]; return s[cKDTree(c).query(np.stack([XX.ravel()-.5,ZZ.ravel()-.5],1))[1]].reshape(X,Z)
def capsule(a,b,r):
    a,b=np.array(bx(*a)),np.array(bx(*b)); d=b-a; t=np.clip(((XX-a[0])*d[0]+(ZZ-a[1])*d[1])/(d@d),0,1); return np.hypot(XX-a[0]-t*d[0],ZZ-a[1]-t*d[1])-r*M
def opened(sd,r):
    """the outline without its small round balconies"""
    a=sd<-r; return ndimage.distance_transform_edt(~a)<=r
F=6; PL=[0,6,13,20,27,35]; ROOF=35; fy=lambda n: ROOF+F*n                                                      # storeys: podium levels, then 6 blocks each
P_=poly(PODIUM); W_=poly(WEST); T_=poly(TOWER)
NECK=(MX+MZ>45)|(MX>34.6)                                                                       # the wards lie beyond the narrow waist between two towers
WARD=np.where(NECK,T_,9.); WHITE=np.where(~NECK,T_,9.)
STAIR={'w':((-63.4,17.5),(-63.4,24.5),0,6),'s':((7,31.5),(7,36.5),ROOF,12),'n':((39.5,-22),(39.5,-16.5),ROOF,12)}
TERR=(MX>-45)&(MX<-15)&(MZ>17)|(MX<-55)&(MZ>3)&(MZ<14.5)                                                      # the podium steps down by a storey here
WHOLE=np.minimum(W_,T_)<0
# ---------------------------------------------------------------- podium
def strip(q,row,seed=0):
    """vertical panels one or two cells wide: number of the panel and its random value"""
    q=int(q); i=q//7; o=q%7; cut=[(1,2,4,5),(1,3,4,6),(2,3,5,6),(1,3,5,6)][int(rnd(i,row,seed,5)*4)]; j=sum(o>=c for c in cut); return rnd(i*5+j,row,seed,9)
def panel(v): return 'white_concrete' if v<.38 else 'clay' if v<.55 else 'smooth_stone' if v<.66 else 'light_gray_concrete' if v<.72 else 'prism' if v<.79 else 'teal_dark' if v<.88 else 'gray_concrete'
def podium():
    q=length(P_); m=P_<0; cut=capsule(*STAIR['w'][:2],4.6)<0; cut|=(MX<-60)&(MZ>14.8)&(MZ<27); m&=~cut; r=edge(m); s1=er(m,1,BOX); r2=edge(er(s1,1,BOX)); front=(MZ>30)&(MX>-15)
    out=di(m,1)&~m&~cut; ins=edge(er(m,2))
    for y,k in zip(PL[:5],('smooth_stone',)*5): lay(y,er(m) if y else m,k)
    for x,z in np.argwhere(ins):                                                                            # ground floor stands back under the canopy
        for y in range(1,6): put(x,y,z,'gray_glass')
    for x,z in np.argwhere(r):
        a=q[x,z]
        if int(a)%8==0: [put(x,y,z,'white_concrete') for y in range(1,6)]
        put(x,6,z,'quartz'); top=28 if TERR[x,z] else ROOF+3
        for y in range(7,top):
            if y<11: k=panel(strip(a,1))
            elif y<13: k='polished_deepslate' if y%2 else 'gray_concrete'
            elif y==13: k='quartz'
            else:
                row=(y-14)//7; w=(y-14)%7<3 and y<34; pass
                if w and front[x,z] and y>=28: k='polished_deepslate' if (y%2) else 'light_gray_concrete'
                elif w: k=('white_concrete' if int(a)//14%2 else 'clay') if int(a)%14<2 else 'prism' if int(a)%14==9 and rnd(int(a)//14,row,6)<.4 else 'gray_glass'
                else: k=panel(strip(a,row*2+21))
            put(x,y,z,k)
        put(x,top,z,'half_quartz_bottom')
    for y in (6,13): lay(y,out,'half_quartz_top',False)
    for x,z in np.argwhere(r2):                                                                             # a second pane behind the windows
        for y in range(14,28 if TERR[x,z] else 34):
            if (y-14)%7<3: put(x,y,z,'cyan_glass',False)
    for x,z in np.argwhere(edge(er(m,3))):
        if x%4==0 or z%4==0: [put(x,y,z,'light',False) for y in (3,9,16,23,30)]
    hi=s1&~TERR; lay(ROOF,hi,'smooth_stone'); lay(27,s1&TERR,'grass_block'); t=s1&TERR&di(hi)                       # wall behind the lower terrace
    for x,z in np.argwhere(t):
        for y in range(28,ROOF+1): put(x,y,z,'white_concrete' if y in(28,ROOF) or (x+z)%5==0 else 'gray_glass')
        put(x,ROOF+1,z,'light_gray_pane',False)
    for i,(x,z) in enumerate(np.argwhere(er(m,3)&(XX.astype(int)%10==4)&(ZZ.astype(int)%10==4))):                                          # columns
        for y in range(1,27 if TERR[x,z] else ROOF): put(x,y,z,'white_concrete',False)
    lamps=er(m,4)&(XX.astype(int)%9==0)&(ZZ.astype(int)%9==0)
    for y in PL[1:]: lay(y-1,lamps,'sea_lantern',False)
    for y in range(1,6):                                                                                    # entrances
        for x0,x1,z0,z1 in ((-22,-16,38,46),(40,46,38,46),(-22,-16,-34,-26),(20,28,-34,-26)): lay(y,(MX>x0)&(MX<x1)&(MZ>z0)&(MZ<z1)&(ins|r),None)
    b=(MX>13)&(MX<38)&di(r)&~m&(MZ>40)                                        # red name on the front
    for x,z in np.argwhere(b): (x%11 not in(3,7)) and put(x,ROOF-1,z,'red_wool'); 
    s=di(r)&~m&(MZ<-30)
    for x,z in np.argwhere(s):
        u=MX[x,z]
        if 6<u<36: put(x,8,z,'red_wool' if u<16 else 'orange' if u<26 else 'dark_green'); put(x,9,z,'red_wool' if u<16 else 'orange' if u<26 else 'dark_green')
        if -40<u<-15 and x%9 not in(2,6): put(x,14,z,'red_wool')
def garden():
    """trees and beds on the roof of the podium, along its edge, and on the two lower terraces"""
    m=(P_<-1.6)&(P_>-6)&~di(WHOLE,3)&~TERR&~di(CUT,2)
    for x,z in np.argwhere(m): 
        if noise(x,z)>-.3: put(x,ROOF,z,'grass_block'); rnd(x,z,2)<.62 and put(x,ROOF+1,z,green(x,1,z),False)
    pts=np.argwhere(m&(np.vectorize(noise)(XX,ZZ)>0))
    inn=(P_<-7)&~di(WHOLE,4)&~TERR&(np.vectorize(noise)(XX*1.3+9,ZZ*1.3)>.55)&~di(CUT,3)                      # beds in the middle of the deck
    for x,z in np.argwhere(inn): put(x,ROOF,z,'grass_block'); rnd(x,z,4)<.35 and put(x,ROOF+1,z,green(x,1,z),False)
    lay(ROOF,di(inn)&~inn&(P_<-6),'quartz')
    pts=pts if len(pts) else np.zeros((0,2),int)
    for i in range(0,len(pts),23): x,z=pts[int(rnd(i,7)*len(pts))]; tree(x,ROOF+1,z,4+int(rnd(i,3)*4),2+int(rnd(i,4)*2),i)
    m=er(P_<0,2)&TERR&~di(CUT,2)&(G[:,28]==0)&~di(W_<0,2)
    for x,z in np.argwhere(m): rnd(x,z,5)<.45 and put(x,28,z,green(x,2,z),False)
    pts=np.argwhere(m)
    for i in range(0,len(pts),30): x,z=pts[int(rnd(i,9)*len(pts))]; tree(x,28,z,6+int(rnd(i,3)*5),2+int(rnd(i,4)*2),i)
def noise(x,z): return math.sin(x*.21)+math.sin(z*.27+1)+math.sin((x+z)*.13)
def tree(x,y,z,h,r,seed=0):
    for i in range(h): put(x,y+i,z,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for d in range(-r+1,r+1):
                if math.hypot(a,b,d*1.3)<r+.2-rnd(x+a,y+h+d,z+b)*.9: put(x+a,y+h+d,z+b,green(x+a,y+h+d,z+b),False)
# ---------------------------------------------------------------- wards
def bumps(sd):
    """the round balconies, numbered; every second storey each one swings out"""
    base=opened(sd,3.2*M)&(sd<1); b=(sd<0)&~base; l,n=ndimage.label(b,BOX); out=[]
    for i in range(1,n+1):
        if (l==i).sum()<5: continue
        c=np.argwhere(l==i).mean(0)+.5; out.append(c)
    return base,out
def wards(sd,n,seed,round_=None):
    """n storeys: white rims, a grey wall set back behind balconies, windows with a slim white frame, plants on the round balconies"""
    base,B=bumps(sd); wall=er(base,4,BOX); q=length(ndimage.distance_transform_edt(~wall)-ndimage.distance_transform_edt(wall)); skip=np.min([capsule(*s[:2],4.2) for s in STAIR.values()],0)<0
    for f in range(n+1):
        y=fy(f); bulge=np.zeros((X,Z),bool)
        for i,c in enumerate(B):
            big=(f+i)%2==0; bulge|=np.hypot(XX-c[0],ZZ-c[1])<(5.4 if big else 2.5)
        if round_ is not None: bulge|=round_&(sd<.9)
        slab=(base|bulge)&(sd<3)&~skip; slab=ndimage.binary_opening(slab,CROSS)|(base&~skip); rim=edge(slab)&(~WHITEIN); 
        if f==0: slab=er(slab); rim=edge(slab)
        lay(y,slab,'light_gray_concrete'); lay(y,er(base,5,BOX),'smooth_stone')
        thick=rim&di(bulge,1); lay(y,rim,'half_quartz_top'); lay(y,thick,'quartz')
        if f and f<=n: lay(y-1,er(di(bulge&~base)&slab,1)&~rim&(G[:,y-1]==0),'half_quartz_top')
        rail=rim&~wall&((f>0)|(P_>-1)); lay(y+1,rail,'light_gray_pane')
        if f==n: break
        w=edge(wall)&~skip
        for x,z in np.argwhere(w):
            u=int(q[x,z])%9; glass=u not in(0,1,5,8)
            for h in range(1,F): put(x,y+h,z,'light_gray_concrete' if not glass or h==F-1 and u in(2,7) else 'gray_pane')
            if u==5: [put(x,y+h,z,None) for h in (1,2,3)]
        shade=di(w)&~wall&slab&~rim
        for x,z in np.argwhere(shade):
            if int(q[x,z])%9 in(2,3,4): put(x,y+F-1,z,'half_quartz_top',False)
        back=edge(er(wall,2)); 
        for x,z in np.argwhere(back): 
            if (x+z)%5==0: put(x,y+3,z,'light',False)
        for i,c in enumerate(B):                                                                            # planting where the slab swings out
            if (f+i)%2: continue
            g=(np.hypot(XX-c[0],ZZ-c[1])<5.1)&slab&~rim&~di(wall,1)
            for x,z in np.argwhere(g):
                v=rnd(x,z,f,seed); v<.62 and put(x,y+1,z,green(x,y,z),False)
            x,z=int(c[0]),int(c[1]); g[x,z] and tree(x,y+1,z,3,1 if rnd(i,f)<.35 else 2,i+f)
        if round_ is not None:
            for x,z in np.argwhere(round_&slab&~rim&~di(wall,1)&(sd>-3)): rnd(x,z,f,3)<.7 and put(x,y+1,z,green(x,y,z),False); rnd(x//2,z//2,f)<.3 and put(x,y+2,z,green(x,y,z),False)
        beds(er(wall,2)&~skip,y)
    return base,wall,q
def beds(m,y):
    e=edge(m)
    for x,z in np.argwhere(e&(XX.astype(int)%4==1)&(ZZ.astype(int)%4==1)):
        if m[x-1,z] and m[x+1,z]: put(x,y+1,z,'half_quartz_bottom',False); put(x+1,y+1,z,'half_quartz_bottom',False)
def west():
    r=(MX<-44)&(MZ>27.5); base,wall,q=wards(W_,6,1,r); y=fy(6)
    c=np.where((MX>-52)&(MX<-24)&(MZ<14),W_+5.5*M,9); w=c<0; e=edge(w)                                        # curved white screen on the roof with a dark pergola
    for x,z in np.argwhere(e): [put(x,y+h,z,'quartz') for h in range(1,7)]
    lay(y+5,er(w),'light_gray_concrete')
    for x,z in np.argwhere(e|er(w)&~er(w,3)): (x+z)%3 and put(x,y+8,z,'half_black_bottom'); e[x,z] and (x+z)%4==0 and put(x,y+7,z,'nether_fence')
    pts=np.argwhere(er(base,2)&~er(base,4)&~w)
    for x,z in pts: noise(x,z)>.2 and rnd(x,z,8)<.6 and put(x,y+1,z,green(x,y,z),False)
    b=(MX>-33.5)&(MX<-23.5)&(MZ>-22.5)&(MZ<-13)&(W_<1); e=edge(b)                                              # dark louvred box towards the car park
    for x,z in np.argwhere(e):
        for yy in range(ROOF+1,y+9): put(x,yy,z,'gray_glass' if (yy-ROOF)%6 in(2,3,4) and (x+z)%6 else 'polished_deepslate' if yy%2 else 'gray_concrete')
    lay(y+8,er(b),'gray_concrete')
    b=np.hypot(MX+51,MZ-31)<4; lay(y+1,b,'polished_deepslate')
    for x,z in np.argwhere(edge(b)): [put(x,y+h,z,'light_gray_concrete' if h%2 else 'polished_andesite') for h in range(1,5)]
    lay(y+5,b,'half_stone_bottom')
def ward():
    base,wall,q=wards(WARD,12,2); y=fy(12)
    c=er(base,7); e=edge(c)
    for x,z in np.argwhere(e): [put(x,y+h,z,'light_gray_concrete' if h%3 else 'quartz') for h in range(1,4)]
    lay(y+3,er(c),'light_gray_concrete')
    p=er(base,1)&~er(base,8)
    for x,z in np.argwhere(p):                                                                              # dark pergola above the roof deck
        put(x,y+4,z,'half_poplar_bottom' if x%2 else 'half_poplar_top')
        if x%6==0 and z%6==0: [put(x,y+h,z,'poplar',False) for h in range(1,4)]
# ---------------------------------------------------------------- white tower
def crown(x,z):
    """top of the silver crown (blocks above the podium): a wave that climbs towards the north end"""
    t=np.clip(((MX[x,z]-34)*-24+(MZ[x,z]-12)*-34)/(24**2+34**2),0,1); a=68+16*(t*t*(3-2*t)); b=74 if MX[x,z]<2 else 0
    return int(ROOF+max(a if MX[x,z]>2 else 0,b))
def white():
    sd=WHITE; m=sd<0; q=length(sd); gx,gz=np.gradient(sd); r=edge(m); out=di(m)&~m&~(T_<0)&~(W_<0); out2=di(m,1,BOX)&~m&~(T_<0)
    N=12; body=er(m,1,BOX); r3=edge(er(m,2,BOX)); west_end=(MX<-13)&(MZ>-4)&(MZ<13); nose=(MX>4)&(MX<13)&(MZ<-14); bul=(MX>-7)&(MX<0)&(MZ<-10); sw=(MX<-0)&(MZ>10); ne=(MX>12.5)&(gx>0)&(gz<.2); plain=(MX>2)&(MZ>12)
    for x,z in np.argwhere(r):
        top=crown(x,z); fin=ne[x,z] or sw[x,z]
        for y in range(ROOF+1,top+1):
            f,h=divmod(y-ROOF,F); a=int(q[x,z])
            if f>=10 or y>top-4: k='iron_block'
            elif fin: k='gray_glass'
            elif west_end[x,z]: k='gray_glass' if h else 'quartz'
            elif nose[x,z] or bul[x,z]: k='gray_glass' if h else 'white_concrete'
            elif plain[x,z]: k='white_concrete' if f>7 or a%9==0 or h in(0,4) else 'gray_glass'
            else: k='white_concrete' if h in(0,) or a%6==0 else 'gray_glass'
            put(x,y,z,k)
        put(x,top+1,z,'half_quartz_bottom')
    for f in range(N+1):
        y=fy(f); lay(y,body,'smooth_stone')
        for x,z in np.argwhere(r3):
            if f<10: [put(x,y+h,z,'cyan_glass',False) for h in range(1,F)]
        for x,z in np.argwhere(edge(er(m,4))): (x+z)%4==0 and f<10 and put(x,y+2,z,'light',False)
        if f<10:
            for x,z in np.argwhere(out):                                                                    # slender upright blades, shifted from storey to storey
                n=[(x+a,z+b) for a,b in((1,0),(-1,0),(0,1),(0,-1)) if r[x+a,z+b]]
                if not n or not (ne[n[0]] or sw[n[0]]): continue
                i=(x if abs(gz[x,z])>abs(gx[x,z]) else z)+f
                if i%2==0:
                    for h in range(0,F): put(x,y+h+1,z,'post_teal' if rnd(i,f,4)<.09 else 'post',False)
            if f and sw.any(): lay(y,out&di(r&sw),'half_quartz_top')
        for b,c,rr,odd in ((nose,(9.6,-22.3),6.2,0),(bul,(-3.6,-17.6),6.4,1)):                               # round balconies on a white column, every second storey
            d=np.hypot(MX-c[0],MZ-c[1])*M-rr; s=(d<0)&~er(m)&~(W_<0)
            if f<10 and f%2==odd:
                lay(y,s,'quartz'); e=edge(d<0)&s&~m; lay(y+1,e,'quartz'); lay(y+1,s&~e&~m,'grass_block'); 
                for x,z in np.argwhere(s&~m): rnd(x,z,f)<.75 and put(x,y+2,z,green(x,y,z),False)
        if f in(4,6,8):                                                                                      # planted loggias in the west end
            cut=west_end&(sd<0)&(sd>-4.8)
            for h in range(1,2*F): lay(y+h,cut,None)
            lay(y,cut,'quartz'); lay(y+1,cut&(sd>-1.1),'quartz'); 
            for x,z in np.argwhere(cut&(sd<=-1.1)&(sd>-3)): put(x,y+1,z,'grass_block'); rnd(x,z,f)<.8 and put(x,y+2,z,green(x,y,z)); rnd(x//2,z//2,f)<.25 and put(x,y+3,z,green(x,y,z))
            for x,z in np.argwhere(west_end&(sd<=-4.8)&(sd>-5.9)): [put(x,y+h,z,'gray_glass' if h!=F else 'quartz') for h in range(1,2*F)]
    for u,v in ((22,-3),(-8,20),(28,3)):                                                                     # doors to the roof garden
        c=np.array(bx(u,v)); p=np.argwhere(r)[np.argmin(((np.argwhere(r)+.5-c)**2).sum(1))]
        for x,z in np.argwhere((np.hypot(XX-p[0]-.5,ZZ-p[1]-.5)<4.1)): [put(x,ROOF+h,z,None) for h in (1,2,3) if G[x,ROOF+h,z]!=ID['smooth_stone']]
    for c in ((10,-24.6),(-3.6,-19.8)):
        x,z=map(int,bx(*c)); [put(x,y,z,'white_concrete',False) for y in range(ROOF+1,fy(10))]
    lay(fy(12)+1,body,'light_gray_concrete')
# ---------------------------------------------------------------- stairs
def stair(a,b,levels,open_=True,r=3.4):
    """two flights a storey round a middle wall inside a capsule; outside a solid grey parapet that climbs with the steps, white underneath"""
    (ax,az),(_,bz)=bx(*a),bx(*b); cx=int(ax); z0=int((az+bz)/2)-3; sd=capsule(a,b,r); m=sd<0; ring=edge(m); core=m&(XX.astype(int)==cx)&(ZZ>z0+.1)&(ZZ<z0+7)
    top=levels[-1]
    for y in range(levels[0]+1,top+4): lay(y,m,None)
    for i,(l,u) in enumerate(zip(levels,levels[1:]+[levels[-1]])):
        rise=u-l; ha=(rise+1)//2; hb=rise-ha
        for x,z in np.argwhere(m&~core):
            d=z-z0; west_=x<cx                                                                              # flight A runs +z on the west lane, flight B back on the east lane
            if u==l: h=0 if d<1 else None; up=None
            elif d>5: h,up=ha,None
            elif d<1: h,up=0,None
            elif west_: h=min(max(d,0),ha); up=2 if 1<=d<=ha else None
            else: s=6-d; h=ha+min(max(s,0),hb); up=3 if 1<=s<=hb else None
            if h is None: continue
            if u!=l and not west_ and d<1: h=0
            y=l+h
            if ring[x,z] and open_: put(x,y,z,'half_quartz_top'); put(x,y+1,z,'light_gray_concrete'); put(x,y+2,z,'light_gray_concrete')
            elif ring[x,z]: [put(x,yy,z,'white_concrete') for yy in range(l,u+1)]
            else: put(x,y,z,f'qst_gray{up}' if up is not None else 'half_sand_top')
        for x,z in np.argwhere(core): [put(x,y,z,'sand') for y in range(l,u if u>l else l+2)]
    return m,ring,cx,z0
def stairs():
    global CUT
    for k,(a,b,y0,n) in STAIR.items():
        lv=(PL[:-1] if y0==0 else [])+[fy(i) for i in range(n+1)]; m,ring,cx,z0=stair(a,b,lv)
        for y in lv:                                                                                         # openings on every floor, on the side of the building
            for w in (-1,0,1):
                if k=='w': x=int(np.flatnonzero(m[:,z0+w if w<1 else z0]).max()); side=[(x+d,z0+min(w,0)) for d in range(0,9)]
                elif k=='s': x=int(np.flatnonzero(m[:,z0+min(w,0)]).max()); side=[(x+d,z0+min(w,0)) for d in range(0,9)]
                else: x=int(np.flatnonzero(m[:,z0+min(w,0)]).max()); side=[(x+d,z0+min(w,0)) for d in range(0,9)]
                for d,(xx,zz) in enumerate(side):
                    if G[xx,y,zz]==0 or d==0: put(xx,y,zz,'smooth_stone')
                    for h in (1,2,3): put(xx,y+h,zz,None)
    m,ring,cx,z0=stair((-4,-1),(-4,5),PL[:-1]+[fy(i) for i in range(13)],False)                                 # closed stair in the middle of the white tower
    for y in PL[:-1]+[fy(i) for i in range(13)]:
        for zz in (z0-1,z0):
            x=int(np.flatnonzero(m[:,zz]).max())
            for xx in (x,x+1): [put(xx,y+h,zz,None) for h in (1,2,3)]
CUT=capsule(*STAIR['w'][:2],3.4)<0; WHITEIN=er(WHITE<0)
# ---------------------------------------------------------------- bridge, streets
def bridge():
    a=np.array((-24.,42.)); v=np.array((math.sin(math.radians(33)),math.cos(math.radians(33)))); L=52.; t=(MX-a[0])*v[0]+(MZ-a[1])*v[1]; s=(MX-a[0])*v[1]-(MZ-a[1])*v[0]; w=2.6
    d=(abs(s)<w)&(t>-1)&(t<L)&~(P_<0); e=edge(d)|(d&(abs(s)>w-.85)); y=13
    lay(y,d,'smooth_stone'); lay(y,e,'quartz'); lay(y-1,d&(abs(s)<w-.6),'light_gray_concrete')
    for x,z in np.argwhere(d): 
        o=abs(s[x,z]); 
        if o>w-.85:
            put(x,y+1,z,'light_gray_pane')
            if int(t[x,z]*M)%5==0 and not any(G[x+i,y+3,z+j]==ID['post'] for i in(-1,0,1) for j in(-1,0,1)): [put(x,y+h,z,'post') for h in range(1,5)]
        put(x,y+5,z,'half_quartz_top' if o>w-.85 else 'white_glass' if int(t[x,z]*M)%5 else 'quartz'); o<w*.45 and put(x,y+6,z,'half_quartz_bottom')
    lay(y+5,di(d)&~d&(t>0)&(t<L),'half_quartz_top',False)
    for tt in (12,28,45):
        c=a+v*tt; p=np.hypot(MX-c[0],MZ-c[1])<.9
        for yy in range(1,y-1): lay(yy,p,'smooth_stone')
        lay(y-2,(abs(t-tt)<.8)&(abs(s)<w),'smooth_stone')
    for x,z in np.argwhere(di(P_<0)&d|(P_<0)&di(d,2)&(P_>-2.5)&(abs(s)<1.6)): [put(x,y+h,z,None) for h in (1,2,3)]                        # door into the podium
    c=a+v*(L+2.5); r=np.hypot(MX-c[0],MZ-c[1]); lay(y,r<4,'smooth_stone'); lay(y,edge(r<4),'quartz'); lay(y+1,edge(r<4)&(t>L),'light_gray_pane')
    for x,z in np.argwhere(r<4): put(x,y+5,z,'quartz' if r[x,z]>3.1 else 'half_quartz_bottom')
    p=[bx(*(c+np.array((dx,dz)))) for dx,dz in((2.4,1.6),(-2.4,1.6))]
    for q_ in p: [put(int(q_[0]),yy,int(q_[1]),'white_concrete') for yy in range(1,y+5)]
    x0,z0=map(int,bx(*c)); x0+=5                                                                             # stairs down to the pavement
    for i in range(y):
        for w_ in (-1,0,1): put(x0+i,y-i,z0+w_,'qst_gray1'); put(x0+i,y-i-1,z0+w_,'polished_andesite'); [put(x0+i,y-i+h,z0+w_,None) for h in(1,2,3)]
        for w_ in (-2,2): put(x0+i,y-i,z0+w_,'quartz'); put(x0+i,y-i+1,z0+w_,'light_gray_pane'); put(x0+i,y-i-1,z0+w_,'quartz') if y-i>0 else None
def site():
    lay(0,np.ones((X,Z),bool),'grass_block'); pd=P_/M
    rd=lambda c,w: abs(MZ-c)<w
    road=rd(68,8)|rd(-47,3.5)|((MX<-84.5)&(MX>-92)); lay(0,(pd<4.5),'polished_andesite'); lay(0,di(road,3,BOX),'smooth_stone'); lay(0,road,'gray_concrete')
    lay(0,(abs(MZ-68)<1.1)&(MX>-82),'grass_block')
    for x in range(X):
        for c in (64,72):
            z=int(bx(0,c)[1]); x%8<4 and road[x,z] and MX[x,z]>-83 and put(x,0,z,'white_concrete')
        z=int(bx(0,-47)[1]); x%8<4 and road[x,z] and MX[x,z]>-83 and put(x,0,z,'white_concrete')
    for u in(-19,43,24): lay(0,(abs(MX-u)<4)&(((MZ>40)&(MZ<60)) if u!=24 else ((MZ<-28)&(MZ>-43))),'polished_andesite')
    a=np.array((-24.,42.)); v=np.array((math.sin(math.radians(33)),math.cos(math.radians(33)))); near=abs((MX-a[0])*v[1]-(MZ-a[1])*v[0])<7
    g=(G[:,0]==ID['grass_block'])
    for x,z in np.argwhere(g):
        if 4.5<pd[x,z]<7 and rnd(x,z,1)<.75: put(x,1,z,green(x,1,z),False)
        elif rnd(x//2,z//2,4)<.16: put(x,1,z,'fern',False)
        if abs(MZ[x,z]-68)<1: put(x,1,z,green(x,1,z),False)
    pts=np.argwhere(er(g,2)&(pd>8)&~(near&(MZ>40)))
    for i in range(85): x,z=pts[int(rnd(i,31)*len(pts))]; tree(x,1,z,6+int(rnd(i,3)*5),3+int(rnd(i,4)*2),i)
def ntfgh():
    site(); podium(); white(); west(); ward(); garden(); stairs(); bridge()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<6)&(G>0)]=0; return G
