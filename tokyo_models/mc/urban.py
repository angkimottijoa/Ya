"""Fills the bare lawns of the humanities campus: small squares, tennis courts, ball courts and car parks on level pads, each with a path to the nearest way.
plan() finds the free, fairly level places and chooses what goes there (before the ground is made); draw() builds them. All of it is invented."""
import numpy as np
from scipy import ndimage
import ntu_land as L,sports
from facade import ID,rnd
def biggest(free,mw,ml):
    """largest free rectangle, at most mw x ml cells"""
    X,Z=free.shape; h=np.zeros(Z,int); best=(0,)
    for x in range(X):
        h=np.where(free[x],np.minimum(h+1,mw),0); st=[]
        for z in range(Z+1):
            v=h[z] if z<Z else 0; s=z
            while st and st[-1][1]>=v:
                a,k=st.pop(); w=z-a; w2=min(w,ml); o=(w-w2)//2
                if k*w2>best[0] and min(k,w2)*3>max(k,w2): best=(k*w2,x-k+1,x,a+o,a+o+w2-1)
                s=a
            if v and (not st or st[-1][1]<v): st.append((s,v))
    return best
def plan(built,pads,stay,low=22,most=60,limit=40):
    """built and stay: cells not to touch. Appends to pads and built, adds paths to the map, returns the places."""
    T,_=L.height(pads,[]); ways=L.stroke([r['pts'] for r in L.M['road']],3.2)|L.stroke([r['pts'] for r in L.M['road'] if r['cls'] not in('footway','path','steps','cycleway')],13)
    for o in L.M['land']:
        if o['cls']=='parking': ways|=L.raster(o['rings'])
    free=~(L.dil(built,9)|L.dil(ways,4)|L.dil(stay,3)); free[:7]=free[-7:]=False; free[:,:7]=free[:,-7:]=False
    R=ndimage.maximum_filter(T,13)-ndimage.minimum_filter(T,13); free&=R<4.5; out=[]; net=ways.copy()
    while len(out)<limit:
        c=free[:X2*2,:Z2*2].reshape(X2,2,Z2,2).all((1,3)) if (X2:=free.shape[0]//2) and (Z2:=free.shape[1]//2) else None
        a,*r=biggest(c,most//2,most//2)
        if not a or min(r[1]-r[0],r[3]-r[2])*2<low-2: break
        x0,x1,z0,z1=r[0]*2,r[1]*2+1,r[2]*2,r[3]*2+1; t=T[x0:x1+1,z0:z1+1]
        if t.max()-t.min()>9:                                                        # too much of a slope: take the more level half next time
            if x1-x0>=z1-z0: free[(x0+x1)//2-2:(x0+x1)//2+3,z0:z1+1]=False
            else: free[x0:x1+1,(z0+z1)//2-2:(z0+z1)//2+3]=False
            continue
        out.append([x0,x1,z0,z1,int(round(np.median(t)))]); m=np.zeros(free.shape,bool); m[x0:x1+1,z0:z1+1]=True; free&=~L.dil(m,9)
    n=dict(tennis=0,ball=0,cars=0)
    for i,p in enumerate(out):
        x0,x1,z0,z1,y=p; w,l=x1-x0+1,z1-z0+1; k='square'
        if w>=33 and l>=53 and n['ball']<1: k='ball'
        elif max(w,l)>=50 and min(w,l)>=26 and n['tennis']<2 and i%2==0: k='tennis'
        elif min(w,l)>=26 and n['cars']<3 and i%3==1: k='cars'
        if k in n: n[k]+=1
        p.append(k); m=np.zeros(built.shape,bool); m[x0:x1+1,z0:z1+1]=True; built|=m; pads.append((m,y))
        d,ix=ndimage.distance_transform_edt(~net,return_indices=True); best=sorted((d[a,b],a,b) for a,b in (((x0+x1)//2,z0-1),((x0+x1)//2,z1+1),(x0-1,(z0+z1)//2),(x1+1,(z0+z1)//2)) if 0<a<net.shape[0] and 0<b<net.shape[1])
        for q,a,b in best[:2]:
            if q<90: L.M['road'].append(dict(cls='footway',name='',pts=[[int(a),int(b)],[int(ix[0][a,b]),int(ix[1][a,b])]]))
    print('places',[(p[5],p[1]-p[0]+1,p[3]-p[2]+1) for p in out]); return out
def tennis(G,x0,x1,z0,z1,y):
    put,box=sports.tools(G); along=(x1-x0)>=(z1-z0); w,l=(z1-z0+1,x1-x0+1) if along else (x1-x0+1,z1-z0+1); n=w//26; pw=w/n
    P=(lambda a,b,c,k: put(x0+a,c,z0+b,k)) if along else (lambda a,b,c,k: put(x0+b,c,z0+a,k))
    box(x0,x1,y-1,y-1,z0,z1,'green_wool')
    for i in range(n):
        c=int(pw*(i+.5)); m=l//2
        for a in range(m-18,m+19):
            for b in range(c-8,c+9): e=a in(m-18,m+18) or b in(c-8,c+8,c-6,c+6) or (a in(m-10,m+10) and abs(b-c)<6) or (b==c and abs(a-m)<10); P(a,b,y-1,'white_concrete' if e else 'cyan_terracotta')
        for b in range(c-9,c+10): P(m,b,y,'post' if abs(b-c)==9 else 'white_pane')
    fence(put,x0,x1,z0,z1,y)
def fence(put,x0,x1,z0,z1,y):
    for x in range(x0,x1+1):
        for z in range(z0,z1+1):
            if (x in(x0,x1) or z in(z0,z1)) and not (abs(x-(x0+x1)//2)<2 or abs(z-(z0+z1)//2)<2): [put(x,y+h,z,'post_gray' if (x+z)%8==0 else 'gray_pane') for h in range(3)]
def cars(G,x0,x1,z0,z1,y):
    """car park: rows of bays with hedges and trees between them"""
    put,box=sports.tools(G); box(x0,x1,y-1,y-1,z0,z1,'gray_concrete')
    for z in range(z0,z1+1):
        r=(z-z0)%26
        for x in range(x0,x1+1):
            if z in(z0,z1) or x in(x0,x1):
                if abs(x-(x0+x1)//2)>4 and abs(z-(z0+z1)//2)>4: put(x,y-1,z,'polished_andesite'); 
            elif (r<8 or r>17) and (x-x0)%5==0: put(x,y-1,z,'white_concrete')
    for z in range(z0+26,z1-6,26):
        box(x0+3,x1-3,y-1,y-1,z-1,z,'grass_block'); box(x0+3,x1-3,y,y,z-1,z,'leaves')
        for x in range(x0+8,x1-5,14): put(x,y,z,None); L.tree(G,x,y,z,'round',3)
def square(G,x0,x1,z0,z1,y,style):
    """small square: paving with a border, trees in planters with seats, and in the middle a pool, a pergola or a grove"""
    put,box=sports.tools(G); cx,cz=(x0+x1)//2,(z0+z1)//2; w,l=x1-x0,z1-z0; band=('bricks','polished_andesite','smooth_stone')[style%3]
    for x in range(x0,x1+1):
        for z in range(z0,z1+1): e=min(x-x0,x1-x,z-z0,z1-z); put(x,y-1,z,'polished_andesite' if e==0 else band if e in(3,4) else 'smooth_stone' if (x-cx)%8==0 or (z-cz)%8==0 else 'light_gray_concrete')
    def planter(x,z,r=2):
        box(x-r-1,x+r+1,y,y,z-r-1,z+r+1,'half_spruce_top'); box(x-r,x+r,y,y,z-r,z+r,'grass_block'); L.tree(G,x,y+1,z,'round',int(x+z))
    if style%3==0:                                                                  # pool with jets, trees along the sides
        a,b=min(w//2-9,14),min(l//2-9,14)
        if a>2 and b>2:
            box(cx-a-1,cx+a+1,y,y,cz-b-1,cz+b+1,'half_dior_bottom'); box(cx-a,cx+a,y-1,y-1,cz-b,cz+b,'water'); box(cx-a,cx+a,y-2,y-2,cz-b,cz+b,'polished_andesite'); box(cx-a,cx+a,y,y,cz-b,cz+b,None)
            for q in range(-a+2,a,4): [put(cx+q,y+j,cz,'white_pane') for j in (0,1)]
    elif style%3==1:                                                                # pergola over long tables
        a,b=min(w//2-9,12),min(l//2-8,5)
        if a>3 and b>1:
            for s in range(-a,a+1,6):
                for t in (-b,b): box(cx+s,cx+s,y,y+3,cz+t,cz+t,'fence')
            for s in range(-a-1,a+2):
                for t in range(-b-1,b+2): put(cx+s,y+4,cz+t,'half_oak_bottom' if s%2==0 or abs(t)==b else None)
            for s in range(-a+2,a-1,7): box(cx+s,cx+s+3,y,y,cz,cz,'half_oak_top'); box(cx+s,cx+s+3,y,y,cz-2,cz-2,'half_oak_bottom'); box(cx+s,cx+s+3,y,y,cz+2,cz+2,'half_oak_bottom')
    else:                                                                           # grove
        for x in range(cx-(w//2-18)//10*10,cx+w//2-16,10):
            for z in range(cz-(l//2-18)//10*10,cz+l//2-16,10):
                if w>36 and l>36: planter(x,z,1)
    for x in range(x0+8,x1-6,max((w-16)//max((w-16)//13,1),9)):
        for z in (z0+8,z1-8):
            if abs(x-cx)>3 or w<30: planter(x,z,1)
    for x,z in ((x0+2,z0+2),(x1-2,z0+2),(x0+2,z1-2),(x1-2,z1-2)):
        for j in range(4): put(x,y+j,z,'dark_fence')
        put(x,y+4,z,'sea_lantern'); put(x,y+5,z,'half_tile_bottom')
def draw(G,places):
    for i,(x0,x1,z0,z1,y,k) in enumerate(places):
        if k=='tennis': tennis(G,x0,x1,z0,z1,y)
        elif k=='cars': cars(G,x0,x1,z0,z1,y)
        elif k=='ball':
            G[x0:x1+1,y-1,z0:z1+1]=ID['light_gray_concrete']; n=max((x1-x0-4)//28,1); m=max((z1-z0-4)//48,1); sports.courts(G,(x0+x1-(n*28+4))//2,(z0+z1-(m*48+4))//2,y,n,m)
        else: square(G,x0,x1,z0,z1,y,i)
