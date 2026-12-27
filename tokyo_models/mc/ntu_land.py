"""NTU campus, southern half: ground, roads, paths, water and planting, from ntu_map.json and ntu_dem.npz (see ntu_extract.py). 1.5 blocks = 1 m."""
import json,math,os,numpy as np
from scipy import ndimage
from skimage.draw import polygon as fillpoly
from facade import ID,rnd
HERE=os.path.dirname(os.path.abspath(__file__)); SITE=os.environ.get('CAMPUS','ntu'); M=json.load(open(f'{HERE}/{SITE}_map.json')); X,Z=M['size']; Y=124; E0=M.get('zero',24.)                 # metres above the sea at y = 4
URBAN=SITE!='ntu'                                                      # paved ground round the buildings, more trees, hedges
EDGE=None                                                             # heights that are given beforehand (seams to a neighbouring site)
CROSS=ndimage.generate_binary_structure(2,1); BOX=np.ones((3,3)); UV=lambda u,v: (int((u+372)*1.5),int((v+222)*1.5))
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij')
def raster(rings,m=None):
    m=np.zeros((X,Z),bool); r=np.array(rings[0]); a,b=fillpoly(r[:,0]-.5,r[:,1]-.5,m.shape); m[a,b]=True
    for h in rings[1:]: h=np.array(h); a,b=fillpoly(h[:,0]-.5,h[:,1]-.5,m.shape); m[a,b]=False
    return m
def samples(pts,step=1.):
    p=np.array(pts,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; n=max(int(d[-1]/step),1)+1; t=np.linspace(0,d[-1],n); return np.stack([np.interp(t,d,p[:,0]),np.interp(t,d,p[:,1])],1)
def stroke(lines,w):
    """cells closer than w/2 to any of the lines"""
    m=np.ones((X,Z),bool)
    for l in lines:
        q=samples(l,.5); a=np.floor(q).astype(int); ok=(a[:,0]>=0)&(a[:,0]<X)&(a[:,1]>=0)&(a[:,1]<Z); m[a[ok,0],a[ok,1]]=False
    return ndimage.distance_transform_edt(m)<w/2
def dil(m,n,b=BOX): return ndimage.binary_dilation(m,b,iterations=n)
WIDTH=dict(residential=11,service=7,unknown=7,motorway=15,footway=3,path=3,steps=3,cycleway=3)
def height(pads,levels):
    """smooth ground that meets the level of every building (pads: list of mask, y) and of the water (levels: list of mask, y)"""
    e=np.load(f'{HERE}/{SITE}_dem.npz')['e']; e=ndimage.gaussian_filter(e,1.6 if SITE=='ntu' else .5); g=4+(ndimage.zoom(e,6,order=1)[:X,:Z]-E0)*1.5; g=np.pad(g,((0,X-g.shape[0]),(0,Z-g.shape[1])),mode='edge')
    fix=np.full((X,Z),np.nan); near=np.zeros((X,Z),bool)
    for m,y in pads: fix[dil(m,4)]=y; near|=dil(m,22)
    for m,y in pads: fix[dil(m,1)]=y
    for m,y in levels: fix[dil(m,2)]=y
    if EDGE is not None: fix=np.where(np.isnan(EDGE),fix,EDGE)
    s=3; F=fix[::s,::s]; D=g[::s,::s]; T=np.where(np.isnan(F),D,F); lam=np.where(near[::s,::s],.004,.03)
    for _ in range(1500):
        P=np.pad(T,1,mode='edge'); T=((P[2:,1:-1]+P[:-2,1:-1]+P[1:-1,2:]+P[1:-1,:-2])/4+lam*D)/(1+lam); T=np.where(np.isnan(F),T,F)
    T=ndimage.zoom(T,s,order=1)[:X,:Z]; T=np.pad(T,((0,X-T.shape[0]),(0,Z-T.shape[1])),mode='edge'); return np.where(np.isnan(fix),ndimage.gaussian_filter(T,1.5),fix),fix
def land(G,pads,built):
    put=lambda x,y,z,k: G.__setitem__((x,y,z),ID[k])
    # ---- water: the pond of Yunnan Garden, the stream and its falls
    W=[(raster(o['rings']),o['cls'],np.mean(o['rings'][0],0)) for o in M['water']]; lv=[]
    for m,c,at in W:
        if m.sum()<30: continue
        lv.append((m,6 if c=='pond' and at[0]<840 else 14 if at[1]>470 else 20))
    T,fix=height(pads,lv); water=np.zeros((X,Z),int)
    for m,y in lv: water[m]=y
    # ---- roads and paths: masks, then an even surface along each of them
    R={k:[r['pts'] for r in M['road'] if r['cls'] in c] for k,c in (('main',('residential',)),('side',('service','unknown')),('fast',('motorway',)),('foot',('footway','path','cycleway','steps')))}
    road=stroke(R['main'],11)|stroke(R['side'],8)|stroke(R['fast'],15); lots=np.zeros((X,Z),bool)
    for o in M['land']:
        if o['cls']=='parking': lots|=raster(o['rings'])
    lots&=~built; road|=lots; road&=~built; foot=stroke(R['foot'],3.2)&~road&~built
    U0,_=UV(20,0); garden=(XX>560)&(ZZ>468)&(SITE=='ntu'); deck=foot&(water>0); water[deck|road]=0
    if URBAN:                                                                                  # paving between the buildings and the ways, where the ground is level enough
        way=ndimage.distance_transform_edt(~(road|foot)); rm=ndimage.distance_transform_edt(~built); fl=ndimage.maximum_filter(T,7)-ndimage.minimum_filter(T,7)<2.6
        ap=(rm<7)|((rm<22)&(way<9)&(rm+way<24)); ap&=fl&~road&~built&(water==0); ap=ndimage.binary_opening(ap,BOX,iterations=2); apron=ap&~foot; foot|=ap
    else: apron=np.zeros((X,Z),bool)
    for m,s in ((road,5.),(foot,3.)):
        w=ndimage.gaussian_filter(m.astype(float),s); t=ndimage.gaussian_filter(np.where(m,T,0),s)/np.maximum(w,1e-6); T=np.where(m&np.isnan(fix),t,T)
    d,ix=ndimage.distance_transform_edt(~(road|foot),return_indices=True); t=T[ix[0],ix[1]]; k=np.clip(1-d/7,0,1); T=np.where(np.isnan(fix)&(water==0),t*k+T*(1-k),T)
    H=np.round(T).astype(int); 
    for m,y in lv: H[deck&dil(m,2)]=y+1
    H=np.clip(H,2,Y-20); low=np.minimum.reduce([np.roll(H,a,b) for a in (1,-1) for b in (0,1)]); edge=np.zeros((X,Z),bool); edge[[0,-1]]=True; edge[:,[0,-1]]=True
    curb=dil(road,1,CROSS)&~road&~foot&~built&(water==0)
    top=np.full((X,Z),ID['grass_block'],np.uint8); top[foot]=ID['smooth_stone']; top[foot&garden]=ID['polished_diorite']; g8=(np.arange(X)[:,None]%8==0)|(np.arange(Z)[None]%8==0); top[apron]=ID['light_gray_concrete']; top[apron&g8]=ID['smooth_stone']; top[apron&~ndimage.binary_erosion(foot|built|road,CROSS)]=ID['polished_andesite']; top[curb]=ID['polished_andesite']; top[road]=ID['gray_concrete']
    for x in range(X):
        for z in range(Z):
            h=H[x,z]; b=0 if edge[x,z] else max(0,min(low[x,z],h)-3)
            if water[x,z]: L=water[x,z]; G[x,max(L-5,0):L-2,z]=ID['clay']; G[x,L-2:L,z]=ID['water']; H[x,z]=L; continue
            G[x,b:h-1,z]=ID['grass_block']; G[x,h-1,z]=top[x,z]
    for m,s in ((foot&~deck,'half_dior_bottom'),(road,'half_tile_bottom')):                # half a step where a path climbs
        up=np.zeros((X,Z),bool); way=road|foot
        for a,b in ((1,0),(-1,0),(0,1),(0,-1)): n=np.roll(H,(a,b),(0,1)); w=np.roll(way,(a,b),(0,1)); up|=w&(n==H+1)
        for x,z in np.argwhere(m&up&~edge): put(x,H[x,z],z,s)
    for x,z in np.argwhere(deck): G[x,H[x,z]-1,z]=ID['spruce_planks']
    # ---- centre lines and zebra crossings
    for l in R['main']:
        q=samples(l,1.)
        for i,(x,z) in enumerate(q):
            x,z=int(x),int(z)
            if i%8<4 and 0<=x<X and 0<=z<Z and road[x,z]: put(x,H[x,z]-1,z,'light_gray_concrete')
    axis=[(p,np.gradient(p,axis=0)) for p in (samples(l,1.) for l in R['main']+R['side']) if len(p)>3]
    for o in M['point']:
        if o['cls']!='crossing': continue
        c=np.array(o['at']); d,p,t=min(((np.hypot(*(p-c).T).min(),p,t) for p,t in axis),key=lambda v:v[0]); i=np.hypot(*(p-c).T).argmin(); t=t[i]/np.hypot(*t[i])
        for x in range(max(int(c[0])-10,0),min(int(c[0])+11,X)):
            for z in range(max(int(c[1])-10,0),min(int(c[1])+11,Z)):
                a=(x+.5-c[0])*t[0]+(z+.5-c[1])*t[1]; b=(x+.5-c[0])*t[1]-(z+.5-c[1])*t[0]
                if abs(a)<2.2 and abs(b)<7 and road[x,z] and int(math.floor(b))%2==0: put(x,H[x,z]-1,z,'white_concrete')
    lot=[np.array(o['rings'][0]) for o in M['land'] if o['cls']=='parking']
    for r in lot:                                                                              # parking bays
        x0,z0=np.floor(r.min(0)).astype(int); x1,z1=np.ceil(r.max(0)).astype(int); m=raster([r.tolist()])
        for x in range(max(x0,0),min(x1,X)):
            for z in range(max(z0,0),min(z1,Z)):
                if m[x,z] and not built[x,z] and (x-x0)%4==0 and (z-z0)%15<7: put(x,H[x,z]-1,z,'light_gray_concrete')
    return dict(H=H,road=road,foot=foot,water=water,curb=curb,garden=garden,lines=R,lots=lots,apron=apron)
# ---------------------------------------------------------------- planting
def crown(G,x,y,z,rx,ry,kind,seed):
    for a in range(-rx-1,rx+2):
        for b in range(-rx-1,rx+2):
            for c in range(-ry,ry+1):
                r=math.sqrt((a*a+b*b)/rx**2+(c/ry)**2); n=rnd((x+a)//2,(y+c)//2,(z+b)//2+seed)
                if r<.72+.42*n and 0<=x+a<X and 0<=z+b<Z and y+c<Y and G[x+a,y+c,z+b]==0: G[x+a,y+c,z+b]=ID[kind[0] if rnd(x+a,y+c,z+b)<.8 else kind[1]]
def tree(G,x,y,z,kind,seed=0):
    """rain: the wide flat umbrella of a rain tree; round: a dense street tree; palm"""
    r=rnd(x,z,seed); T=ID['bark']
    if kind=='rain':
        h=8+int(r*4); G[x,y:y+h,z]=T; n=5; R0=5+int(rnd(z,x)*2)
        for i in range(n):
            a=2*math.pi*(i+r)/n; L=R0*.75
            for t in range(1,int(L)+1):
                p,q,s=x+round(math.cos(a)*t),y+h-3+round(t*.8),z+round(math.sin(a)*t)
                if 0<=p<X and 0<=s<Z and G[p,q,s]==0: G[p,q,s]=ID['trunk'] if t>2 else T
            p,s=x+round(math.cos(a)*L),z+round(math.sin(a)*L); crown(G,p,y+h+1,s,4,2,('leaves','oak_leaves'),i)
        crown(G,x,y+h+2,z,5,2,('leaves','oak_leaves'),9)
    elif kind=='round': h=5+int(r*3); G[x,y:y+h,z]=T; k=('jungle_leaves','oak_leaves') if r<.5 else ('oak_leaves','dark_oak_leaves'); crown(G,x,y+h+1,z,3+int(r*2)%2,3,k,3)
    else:
        h=8+int(r*4); G[x,y:y+h,z]=ID['trunk']
        for i in range(8):
            a=math.pi*i/4
            for t in range(1,5):
                p,q,s=x+round(math.cos(a)*t),y+h+(1 if t<3 else 0 if t<4 else -1),z+round(math.sin(a)*t)
                if 0<=p<X and 0<=s<Z and G[p,q,s]==0: G[p,q,s]=ID['jungle_leaves']
        G[x,y+h,z]=ID['jungle_leaves']
def plant(G,A,built,keep):
    H=A['H']; free=~(A['road']|A['foot']|A['curb']|built|(A['water']>0)|keep); room=ndimage.distance_transform_edt(~built); way=ndimage.distance_transform_edt(~(A['road']|A['foot'])); P=[]
    def ok(x,z,gap): return 4<=x<X-4 and 4<=z<Z-4 and free[x,z] and all((x-a)**2+(z-b)**2>=gap*gap for a,b,_ in P)
    for x,z in M['tree']:
        x,z=int(x),int(z)
        if ok(x,z,5) and room[x,z]>6: P.append((x,z,'rain'))
    for l in M['line']:
        if l['cls']=='tree_row':
            for x,z in samples(l['pts'],10)[::1]:
                if ok(int(x),int(z),7) and room[int(x),int(z)]>4: P.append((int(x),int(z),'round'))
    wood=np.zeros((X,Z),bool)
    for o in M['land']:
        if o['cls']=='wood': wood|=raster(o['rings'])
    slope=ndimage.maximum_filter(H,9)-ndimage.minimum_filter(H,9); rng=np.random.default_rng(5); C=rng.integers(4,[X-4,Z-4],(26000,2))
    for x,z in C:                                                                              # the rest is estimated: trees line roads and paths, woods cover the steep banks, lawns stay open
        w=way[x,z]; bank=wood[x,z] or slope[x,z]>=6; g=A['garden'][x,z]
        if room[x,z]<(7 if bank else 9): continue
        if bank and ok(x,z,8): P.append((x,z,'round' if rnd(x,z)<.6 else 'rain'))
        elif g and 2<=w<9 and ok(x,z,13): P.append((x,z,('rain','round','palm')[int(rnd(x,z)*3)]))
        elif not g and 2.5<w<7 and ok(x,z,15): P.append((x,z,'rain' if rnd(x,z)<.55 else 'round' if rnd(x,z)<.85 else 'palm'))
    if URBAN:
        for x,z in rng.integers(4,[X-4,Z-4],(26000,2)):
            if room[x,z]>9 and way[x,z]>2.5 and ok(x,z,11): P.append((x,z,'round' if rnd(x,z)<.7 else 'rain'))
    for x,z,k in P: tree(G,x,H[x,z],z,k)
    for x,z in np.argwhere(free&(room>1)):                                                      # hedges along the paths, tufts and flowers in the grass
        y=H[x,z]; r=rnd(x,z,11)
        if G[x,y,z]: continue
        if (A['garden'][x,z] or URBAN) and 1.<=way[x,z]<2 and rnd(x//9,z//9,4)<.45: G[x,y,z]=ID['leaves']
        elif r<.05: G[x,y,z]=ID['tuft']
        elif r<.056: G[x,y,z]=ID['fern']
    for l in A['lines']['main']:                                                                # street lamps
        q=samples(l,1.); t=np.gradient(q,axis=0) if len(q)>3 else None
        for i in range(12,len(q)-6,34):
            n=np.array([-t[i][1],t[i][0]])/max(np.hypot(*t[i]),.1); x,z=(q[i]+n*7.6).astype(int)
            if 1<x<X-2 and 1<z<Z-2 and not A['road'][x,z] and not built[x,z] and not A['water'][x,z]:
                y=H[x,z]; G[x,y:y+6,z]=ID['dark_fence']; G[x,y+6,z]=ID['sea_lantern']; G[x,y+7,z]=ID['half_tile_bottom']
    return P
