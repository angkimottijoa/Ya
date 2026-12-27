"""Mita campus of Keio University, Tokyo, 1.5 blocks = 1 m. Outlines, roads, paths: open map data; the hill: PLATEAU ground heights (keio_extract.py). Ground, roads and trees are made by ntu_land.py.
Old Library, East Hall and Jukukan-kyoku are drawn one by one (keio_library.py, keio_halls.py). South, West and Graduate School buildings follow photographs, the remaining ones are estimated.
y = 4 + (metres above the sea - 5) * 1.5; the yard on the hill lies at y = 24."""
import os; os.environ.setdefault('CAMPUS','keio')
import math,numpy as np
from scipy import ndimage
import ntu_land as L,ntu as T
from ntu import Bld,X,Y,Z,XX,ZZ,BOX,raster,dil,put,box,lay,G,rooms,stair,base,text,ortho
from facade import ID,rnd
xi,zi=XX.astype(int),ZZ.astype(int)
def bld(name,i=0): return sorted((b for b in L.M['building'] if b['name']==name),key=lambda b:-raster(b['rings']).sum())[i]
def rect(x0,x1,z0,z1): return (xi>=x0)&(xi<=x1)&(zi>=z0)&(zi<=z1)
def shell(b,A,S,kind,stairs=(),foot=None,ground=True,n0=0):
    """one facade per building: 0 is the outermost ring; q runs along the wall, b.n storeys of S blocks"""
    T.S=S; b.clear(b.n*S+6); rooms(b,n0,step=14); q=b.q; r0=b.ring(0); W=foot or 'quartz'; top=b.y+S*b.n
    for n in range(n0,b.n):
        y=b.y+S*n; last=n==b.n-1
        if callable(kind): kind(b,n,y,S,last); continue
        if kind=='grid':                                                           # South School Building: a deep light frame, a cell to each window
            lay(r0,y-1,'quartz'); lay(b.ring(1),y-1,'smooth_stone')
            for k in range(S-1):
                lay(r0&(q%5==0),y+k,'quartz'); lay(b.ring(1)&(q%5==0),y+k,'smooth_stone')
                if last and k<S-1: lay(b.ring(1)&(q%5!=0),y+k,'packed_mud'); continue
                lay(b.ring(2),y+k,'gray_glass'); b.hatch(b.ring(3)&(q%5==3),y+k)
            if not last: lay(b.ring(1)&(q%5!=0),y,'polished_diorite'); lay(b.ring(1)&(q%5!=0),y+4,'half_quartz_top')
        elif kind=='tile':                                                         # Graduate School: sand-coloured tiles, narrow upright windows
            D='smooth_sandstone' if 'smooth_sandstone' in ID else 'sandstone'
            for k in range(-1,S-1): lay(r0,y+k,'light_gray_concrete' if k<0 else 'birch_planks' if D not in ID else D)
            s=(q+(2 if n%2 else 0))%5==1
            for k in range(0,S-2): lay(r0&s,y+k,None); lay(b.ring(1)&s,y+k,'gray_glass')
            lay(b.ring(1)&s,y-1,'light_gray_concrete')
        elif kind=='frame':                                                        # West School Building: painted concrete frame, steel windows, a canopy to each storey
            lay(b.ring(0,1),y-1,'white_concrete'); lay(b.out&(G[:,y-1]==0),y+S-2,'half_quartz_bottom')
            for k in range(S-1):
                lay(b.ring(0,1)&(q%8<1),y+k,'white_concrete')
                if k<2: lay(b.ring(1)&(q%8>=1),y+k,'white_concrete')
                else: lay(b.ring(1)&(q%8>=1),y+k,'gray_glass'); b.hatch(b.ring(2)&(q%4==2),y+k)
            lay(b.ring(1)&(q%8>=1),y+4,'half_quartz_top') if S>5 else None
            lay(r0&(q%8>=1),y+S-2,'half_quartz_top')
        elif kind=='brown':                                                        # First School Building: brown tiles, piers, windows in pairs with stone sills
            for k in range(-1,S-1): lay(b.ring(1),y+k,'mud_bricks')
            w=(q%8>=2)&(q%8!=4)&(q%8<7)
            for k in range(-1,S-1): lay(r0&(q%8==0),y+k,'mud_bricks')
            for k in range(1,5): lay(b.ring(1)&w,y+k,None); lay(b.ring(2)&w,y+k,'gray_glass'); b.hatch(b.ring(3)&(q%8==3),y+k) if k!=3 else None
            lay(r0&(q%8!=0),y,'half_quartz_top'); lay(b.ring(1)&w,y,'calcite'); lay(b.ring(1)&w,y+5,'calcite') if S>5 else None; lay(b.ring(1)&w,y+3,'half_quartz_top'); lay(r0&(q%8==0),y-1,'calcite') if n==0 or last else None
            if n==0: lay(r0&(q%8!=0),y-1,'calcite')
        elif kind=='white':                                                        # Faculty Research Building: long white parapets and window bands
            for k in (-1,0,1): lay(r0,y+k,'white_concrete')
            lay(r0&(q%10<1),y+2,'white_concrete')
            for k in range(2,S-1): lay(b.ring(1),y+k,'gray_glass'); lay(b.ring(0)&(q%10==0),y+k,'white_concrete'); b.hatch(b.ring(2)&(q%5==3),y+k)
            lay(r0&(q%10>0),y+S-2,'half_quartz_top')
        elif kind=='panel':                                                        # New Library: pale tiles, large square windows with fine cross bars
            for k in range(-1,S-1): lay(r0,y+k,'light_gray_concrete' if k==-1 else 'mushroom_stem')
            w=(q%9>=2)&(q%9<=7)
            for k in range(1,S-2): lay(r0&w,y+k,None); lay(b.ring(1)&w,y+k,'gray_glass'); b.hatch(b.ring(2)&(q%3==1)&w,y+k)
            lay(r0&w,y+3,'half_quartz_top'); lay(b.out&w,y,'half_quartz_top')
        else:                                                                      # South Hall, tall glass wall with thin floor lines and upright fins
            lay(r0,y-1,'quartz'); lay(b.out,y-1,'half_quartz_top')
            for k in range(S-1): lay(b.ring(1),y+k,'gray_glass'); lay(r0&(q%6==0),y+k,'post'); b.hatch(b.ring(2)&(q%3==1),y+k)
            lay(r0&(q%6!=0),y,'gray_pane' if False else 'half_quartz_bottom')
    lay(b.r>=0,top-1,'light_gray_concrete'); edge=dict(grid='quartz',tile='light_gray_concrete',frame='white_concrete',brown='mud_bricks',white='white_concrete',panel='mushroom_stem').get(kind,'quartz')
    lay(r0,top-1,edge); lay(b.ring(1) if kind=='brown' else r0,top,edge); lay(b.ring(1) if kind=='brown' else r0,top+1,'half_quartz_bottom')
    if ground: base(b,A)
    for x,z,a,c in stairs: stair(b,x,z,a,c)
    if b.m.sum()>1500:                                                             # plant on the roof
        c=np.argwhere(b.r==b.r.max())[0]; box(c[0]-6,c[0]+6,top,top+4,c[1]-4,c[1]+4,'light_gray_concrete'); box(c[0]-6,c[0]+6,top+5,top+5,c[1]-4,c[1]+4,'half_quartz_bottom')
        for k in (1,2,3): [put(x,top+k,c[1]+5,'half_stone_bottom') for x in range(c[0]-5,c[0]+6)]
def door(b,x,z,side,w=4,h=4,S=None):
    """way through the wall at x,z; side: outward direction; a canopy above"""
    dx,dz=T.STEP[side]; y=b.y if S is None else S
    for a in range(-w//2,w//2):
        for d in range(-7,3):
            p,r=x+dx*d+abs(dz)*a,z+dz*d+abs(dx)*a
            for k in range(h):
                if d<=0 or G[p,y+k,r]: put(p,y+k,r,None)
            if d<=1: put(p,y-1,r,'polished_andesite')
            if 0<d<=2: put(p,y+h,r,'half_quartz_top')
def lamp(x,y,z): [put(x,y+j,z,'dark_fence') for j in range(4)]; put(x,y+4,z,'sea_lantern'); put(x,y+5,z,'half_tile_bottom')
def ginkgo(x,y,z):
    """the great ginkgo in the yard, with a bench round it"""
    for a in (0,1):
        for b in (0,1): G[x+a,y:y+15,z+b]=ID['bark']
    for i in range(9):
        a=i*2.4; h=y+7+i; R=5-abs(i-3)*.45
        for t in range(1,int(R)+1): put(x+round(math.cos(a)*t),h+t//2,z+round(math.sin(a)*t),'bark')
        L.crown(G,x+round(math.cos(a)*R),h+3,z+round(math.sin(a)*R),4,3,('oak_leaves','jungle_leaves'),i)
    L.crown(G,x,y+18,z,4,5,('oak_leaves','jungle_leaves'),20)
    for a in range(-4,6):
        for b in range(-4,6):
            d=max(abs(a-.5),abs(b-.5)); 
            if d==4.5: put(x+a,y,z+b,'half_spruce_top' if (a+b)%7 else 'polished_andesite')
            elif d<4 and G[x+a,y,z+b]==0: put(x+a,y-1,z+b,'grass_block'); put(x+a,y,z+b,'tuft') if rnd(x+a,z+b)<.3 else None
def keio():
    from keio_library import library; import keio_halls as H_; import keio_library as K
    lib=library().copy(); east,ea=H_.east(); east=east.copy(); off,oa=H_.office(); off=off.copy(); sp,sa=H_.speech(); sp=sp.copy()
    R={n:raster(ortho(bld(n)['rings'],0)) for n in ('南校舎','大学院校舎','研究室棟','第1校舎','図書館新館','西校舎','南館','北館','購買施設棟','西館')}
    UNI=raster(next(l['rings'] for l in L.M['land'] if l['cls']=='university')); used={'東館','塾監局','図書館旧館','三田演説館',*R}
    P=dict(lib=(lib,320,22,101),east=(east,392,5,122),off=(off,294,23,167),sp=(sp,140,26,331)); masks={}
    for k,(g,x,y,z) in P.items():
        f=ndimage.binary_fill_holes(ndimage.binary_opening((g[:,2:7]>0).any(1))); m=np.zeros((X,Z),bool); m[x:x+g.shape[0],z:z+g.shape[2]]=f; masks[k]=m
    annex=rect(306,339,89,106); south=R['南校舎']; cx=266                                   # cx: axis of the gate stairs
    pads=[(south&(zi<332),24),(R['大学院校舎'],24),(R['研究室棟'],24),(R['第1校舎'],24),(R['図書館新館'],24),(R['西校舎']&(xi>112),24),(R['西校舎']&(xi<=110),10),(R['南館'],10),(R['北館'],19),(R['購買施設棟'],10),(R['西館'],10),(annex,22),
          (masks['lib'],23),(masks['off'],24),(masks['sp'],27),(masks['east']&(xi>425),6),(masks['east']&(xi<404),22)]
    built=annex.copy()
    for m in [*R.values(),*masks.values()]: built|=m
    yard=rect(232,292,213,300)&~dil(built,1); yard|=rect(150,300,213,236)&~dil(built,1); yard|=rect(326,384,150,300)&~dil(built,1); yard|=rect(294,384,150,166)&~dil(built,1); yard|=rect(162,300,142,164)&~dil(built,1)
    pads.insert(0,(yard,24)); gate=rect(cx-16,cx+16,346,372)&~built; pads.insert(0,(gate,13))
    plaza=rect(438,452,126,166); pads.insert(0,(plaza&~built,6))
    sq=rect(24,200,12,98); pads.append((sq,12)); built|=sq
    import urban; UP=urban.plan(built,pads,yard|gate|plaza|rect(140,384,100,372))
    A=L.land(G,pads,built); H=A['H']; print('land',H.min(),H.max())
    # ---- paving of the yard, lawns kept as islands
    lawn=np.zeros((X,Z),bool)
    for l in L.M['land']:
        if l['cls']=='grass': lawn|=raster(l['rings'])
    lawn|=rect(330,378,174,200)|rect(330,378,210,238)|rect(170,212,218,232)
    for x,z in np.argwhere(lawn&~built&(A['road']|A['curb']|A['foot'])): put(x,H[x,z]-1,z,'grass_block'); put(x,H[x,z],z,None); A['road'][x,z]=A['curb'][x,z]=A['foot'][x,z]=False
    pave=(yard|gate|plaza)&~built&~lawn; cur=dil(lawn,1)&pave
    for x,z in np.argwhere(pave): put(x,H[x,z]-1,z,'polished_andesite' if cur[x,z] else 'smooth_stone' if x%8==0 or z%8==0 else 'stone_bricks' if (x+z)%2 and False else 'light_gray_concrete')
    for x,z in np.argwhere(cur): put(x,H[x,z],z,'half_dior_bottom')
    # ---- modern buildings
    def at(m): return np.argwhere(m)
    a=at(south); x0,z0=a.min(0); x1,z1=a.max(0); b=Bld(south,24,7)
    mid=south&(xi>=cx-12)&(xi<=cx+12); gz=(xi>=cx-12)&(xi<=cx+12)
    shell(b,A,7,'grid',stairs=((x0+14,z0+14,0,7),(x1-18,z0+14,0,7)))
    T.S=7
    for y in range(24,24+49):                                                       # the glass middle over the open way in
        m=mid&b.ring(0,1,2,3); lay(m,y,None); k=(y-24)%7
        if y>=45: lay(mid&b.ring(1),y,'white_glass' if y<59 else 'light_gray_glass'); lay(mid&b.ring(0)&(b.q%3==0),y,'post'); 
        if y>=45 and k==6: lay(mid&b.ring(1),y,'quartz'); lay(mid&b.ring(0),y,'half_quartz_top')
    for y in range(11,45): lay(mid,y,None)
    for s in (cx-13,cx+13): box(s,s,11,72,z0,z1,'quartz'); 
    for z in range(z0+3,z1-2,8): box(cx-13,cx-13,24,28,z,z+1,None) if False else None
    lay(mid,44,'quartz'); [put(x,43,z,'light') for x in range(cx-9,cx+10,6) for z in range(z0+4,z1-2,7)]
    lay(b.ring(0)&mid,73,'quartz')
    for i in range(11):                                                              # gate stairs up the hill
        z=341-i-(6 if i>=6 else 0)-(0); box(cx-9,cx+9,13+i,13+i,z,z,'qst3'); box(cx-9,cx+9,12,12+i,z,z,'quartz')
        for s in (-9,0,9): put(cx+s,14+i,z,'post_gray')
    box(cx-9,cx+9,12,18,330,335,'smooth_stone'); box(cx-9,cx+9,12,23,z0,324,'smooth_stone')
    for s0,s1 in ((cx-12,cx-10),(cx+10,cx+12)): box(s0,s1,12,23,z0,z1,'smooth_stone'); box(s0,s1,24,24,z0+2,z1-1,'leaves')
    for z in (z1-1,z0+22,z0+6): 
        for s in (cx-11,cx+11): box(s,s,24,43,z,z,'light_gray_concrete')
    for s in (cx-13,cx+13): box(s,s,24,27,z0+4,z0+6,None); [box(s0,s1,24,24,z0+4,z0+6,None) for s0,s1 in ((cx-12,cx-10),(cx+10,cx+12))]
    door(b,x0+30,z0,3); door(b,x1-30,z0,3)
    low=south&~mid&(b.r>=0)                                                          # glazed ground floor below, seen from the gate
    for y in range(13,23): lay(low&(b.ring(0))&(zi>z1-3)&(b.q%5!=0),y,'white_glass')
    g=Bld(R['大学院校舎'],36,8); a=at(g.m); gx0,gz0=a.min(0); gx1,gz1=a.max(0)
    shell(g,A,6,'tile',ground=False); T.S=6
    for y in range(23,35): lay(g.m,y,None)
    lay(g.m,23,'polished_andesite'); lay(g.m,34,'smooth_stone'); lay(g.m,35,'light_gray_concrete')
    for x in range(gx0+2,gx1,12):
        for z in (gz0+2,gz1-2): box(x,x+1,24,33,z,z+1,'light_gray_concrete')
    core=g.m&(g.r>=8)
    c=Bld(core,24,1); 
    for y in range(24,34): lay(c.ring(0),y,'gray_glass'); c.hatch(c.ring(1)&(c.q%3==1),y)
    lay(g.m&(g.r==4)&(g.q%8==0),33,'light'); 
    for y in range(35,84): 
        w=g.m&g.ring(0)&(xi<=gx0+1); k=(y-36)%6; lay(w&(k!=5)&(zi%4!=0),y,'light_blue_glass' if False else 'light_gray_glass')
    mx,mz=(gx0+gx1)//2,(gz0+gz1)//2; stair(g,mx-2,mz-4,-2,8); box(mx-2,mx+1,24,27,mz-14,mz-4,None)
    f=Bld(R['研究室棟'],24,7); a=at(f.m).mean(0).astype(int); shell(f,A,7,'white',stairs=((a[0]-30,a[1]-6,0,7),(a[0]+26,a[1]-6,0,7))); door(f,a[0]+4,at(f.m&(abs(xi-a[0]-4)<2)).max(0)[1],2)
    r=R['第1校舎']; f=Bld(r,24,4); a=at(r); c=(a[:,0].min()+a[:,0].max())//2; shell(f,A,7,'brown',stairs=((c-44,at(r&(xi==c-42)).min(0)[1]+5,0,4),(c+40,at(r&(xi==c+42)).min(0)[1]+5,0,4)))
    zb=at(r&(xi==c)).max(0)[1]; za=at(r&(xi==c)).min(0)[1]; tw=rect(c-14,c+14,za+6,zb)&r                                                    # raised middle part with the arched entrance
    t=Bld(tw,52,1); shell(t,A,7,'brown',ground=False)
    for d in range(-13,14):
        h=59+max(0,(13-abs(d))//4); box(c+d,c+d,59,h,zb-1,zb-1,'mud_bricks'); put(c+d,h+1,zb-1,'half_quartz_bottom'); 
    for i in (-8,0,8):
        box(c+i-3,c+i+3,24,31,zb,zb,'quartz'); box(c+i-2,c+i+2,24,28,zb-6,zb,None); box(c+i-1,c+i+1,29,29,zb-3,zb,None); put(c+i-2,29,zb,'arch1'); put(c+i+2,29,zb,'arch0'); box(c+i-2,c+i+2,23,23,zb-6,zb+1,'polished_andesite')
        for k in range(33,50):
            if k%7!=2: [put(c+i+d,k,zb-1,None if abs(d)<2 else 'quartz') for d in (-2,-1,0,1,2)]; [put(c+i+d,k,zb-2,'gray_glass') for d in (-1,0,1)]
    door(f,c,za,3)
    n=R['図書館新館']; f=Bld(n,24,6); a=at(n&(xi>318)).mean(0).astype(int); shell(f,A,7,'panel',stairs=((a[0]+8,a[1]-4,0,6),)); w=at(n)[:,0].min(); zz=at(n&(xi==w+2)).mean(0).astype(int)[1]; door(f,w,zz,1)
    n=R['西校舎']; f=Bld(n,10,6); shell(f,A,7,'frame',stairs=((56,152,0,6),(100,152,0,6),(100,228,0,6),(56,224,0,6)))
    e=at(n)[:,0].max(); zz=at(n&(xi==e-2)); 
    for zc in (160,232): xe=at(n&(zi==zc)).max(0)[0]; door(f,xe,zc,0,S=24)
    door(f,at(n&(zi==160)).min(0)[0],160,1)
    n=R['南館']; f=Bld(n,10,4); a=at(n); m0,m1=a.min(0),a.max(0); shell(f,A,7,'glass',stairs=((int(a[:,0].mean())-2,int(a[:,1].mean())-4,0,4),)); tower=n&(f.r>=5)&(xi>m0[0]+20)
    t=Bld(tower,38,8); c=(int(at(tower)[:,0].mean())-2,int(a[:,1].mean())-4); shell(t,A,7,'glass',ground=False); T.S=7; stair(f,int(a[:,0].mean())-2,c[1],0,4)
    zz=int(a[:,1].mean()); x_=at(n&(zi==zz)).min(0)[0]; door(f,x_,zz,1); sx=int(a[:,0].mean())-2; stair(Bld(n,10,12),sx,c[1],0,12)
    n=R['北館']; f=Bld(n,19,4); a=at(n).mean(0).astype(int); shell(f,A,7,'panel',stairs=((a[0]-2,a[1]-4,0,4),)); door(f,a[0]+8,at(n&(xi==a[0]+8)).max(0)[1],2)
    for k in ('購買施設棟','西館'):
        n=R[k]; f=Bld(n,10,3); a=at(n).mean(0).astype(int); shell(f,A,6,'frame',stairs=((a[0]-2,a[1]-4,0,3),)); door(f,at(n&(zi==a[1]+8 if n.sum()>500 else zi==a[1])).max(0)[0],a[1]+8 if n.sum()>500 else a[1],0)
    f=Bld(annex,22,3); shell(f,A,6,'brown'); lay(annex&(f.r==1)&False,22,None)                # book store behind the Old Library
    for y in range(21,42): m=annex&(G[:,y]==ID['mud_bricks']); lay(m,y,'bricks')
    # ---- the four halls
    for k,(g_,x,y,z) in P.items():
        s=G[x:x+g_.shape[0],y:y+g_.shape[1],z:z+g_.shape[2]]; g_=g_[:s.shape[0],:s.shape[1],:s.shape[2]]
        for yy in range(y+1,Y): lay(masks[k],yy,None)
        s=G[x:x+g_.shape[0],y:y+g_.shape[1],z:z+g_.shape[2]]; s[g_>0]=g_[g_>0]
        lo=int(H[dil(masks[k],2)&~masks[k]].min())
        for yy in range(max(lo-2,0),y+1): lay(masks[k]&(G[:,yy]==0)|(dil(masks[k],1)&(yy<y)&(G[:,yy]==0)&masks[k]),yy,'cobble')
    # ---- yard: the ginkgo, lamps, benches; walls and piers at the gates
    ginkgo(274,24,262); 
    for x,z in ((240,224),(284,224),(240,290),(286,290),(330,170),(330,206),(380,170),(380,206),(330,242),(380,242),(170,216),(200,216),(180,146),(240,158),(284,158)):
        if not built[x,z] and pave[x,z]: lamp(x,H[x,z],z)
    for s in (cx-16,cx+16): box(s,s+1,13,17,370,371,'polished_granite'); box(s,s+1,18,18,370,371,'half_quartz_bottom')
    for s in range(1,5): box(cx-17-s*4-1,cx-17-s*4,12,15,371,371,'light_gray_concrete')
    keep=yard&~lawn|rect(326,384,166,202)|gate|plaza|dil(built,3)|((XX-274)**2+(ZZ-262)**2<144); tr=L.plant(G,A,built,keep); 
    urban.draw(G,UP)
    import sports; sports.plaza(G,24,200,12,98,12,L.tree)
    for x in range(8,222,13):                                                       # a loose grove on the open lawn in the north-west
        for z in range(8,104,13):
            p,q=x+int(rnd(x,z,1)*9),z+int(rnd(x,z,2)*9)
            if rnd(x,z,3)<.62 and not (dil(A['road']|A['foot']|built,3)[p,q]) and all((p-a)**2+(q-b)**2>100 for a,b,_ in tr): L.tree(G,p,H[p,q],q,('rain','round')[int(rnd(x,z,4)*2)]); tr.append((p,q,''))
    print('trees',len(tr))
    [put(x,y,z,None) for x in range(425,446) for z in range(134,157) for y in range(5,9) if G[x,y,z]==ID['tuft']]
    np.save('/tmp/keio_H.npy',H) if os.environ.get('DBG') else None
    return G
