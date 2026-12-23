"""Rule-based Minecraft (Bedrock) facades for the PLATEAU towers, 1 block = 1 m.

The wall is three thin layers:
  r0 outside  walls / bars as fins, slabs + stairs as floor lines and arches, chains as rails
  r1 middle   the glass plane; between floors it opens up and holds iron bars instead
  r2 inside   recessed glass behind those bars; behind the vision glass, bars and blinds that show through
Bays are laid out along the wall's arc length, so curved and diagonal walls keep an even rhythm.

usage: facade.py hibiya|kabukicho <grid.npy from voxelize.py> <out_prefix>
"""
import sys, math, os, json, zipfile, uuid, struct
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure

# ---------------------------------------------------------------- palette
WALL={f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True}
LEAF={'persistent_bit':True,'update_bit':False}
B={}   # key -> (block, states, shape, rgb)
def add(key,rgb,block=None,states=None,shape='cube'): B[key]=(block or key,states or {},shape,rgb)
for k,c in dict(white_concrete=(207,213,214),light_gray_concrete=(125,125,115),gray_concrete=(55,58,62),smooth_stone=(160,160,160),
    polished_andesite=(132,135,134),mud_bricks=(137,104,79),packed_mud=(142,107,80),white_terracotta=(210,178,161),
    grass_block=(110,150,70),moss_block=(89,110,45),sea_lantern=(200,225,220)).items(): add(k,c)
for k,c in dict(light_blue=(70,110,150),gray=(38,46,56),light_gray=(165,172,178),white=(232,238,242),cyan=(45,85,100),blue=(35,50,90)).items():
    add(k+'_glass',c,k+'_stained_glass',None,'glass')
add('white_pane',(232,238,242),'white_stained_glass_pane',None,'pane'); add('gray_pane',(165,172,178),'light_gray_stained_glass_pane',None,'pane')
add('bars',(150,152,150),'iron_bars',None,'pane')
add('fin',(200,200,202),'diorite_wall',WALL,'post'); add('mud_wall',(137,104,79),'mud_brick_wall',WALL,'post'); add('andesite_wall',(136,136,137),'andesite_wall',WALL,'post')
for a in 'xyz': add('chain_'+a,(62,68,82),'chain',{'pillar_axis':a},'chain_'+a)
for h in ('bottom','top'):
    add('slab_'+h,(236,233,226),'smooth_quartz_slab',{'minecraft:vertical_half':h},'slab_'+h)
    add('mudslab_'+h,(137,104,79),'mud_brick_slab',{'minecraft:vertical_half':h},'slab_'+h)
for i in range(4): add(f'arch{i}',(236,233,226),'smooth_quartz_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
add('leaves',(70,110,45),'azalea_leaves',LEAF); add('flowers',(120,110,80),'azalea_leaves_flowered',LEAF)
KEYS=list(B); ID={k:i+1 for i,k in enumerate(KEYS)}
CROSS=ndimage.generate_binary_structure(2,1)

# ---------------------------------------------------------------- helpers
def rnd(*a):
    v=0
    for x,p in zip(a,(73856093,19349663,83492791,2654435)): v^=int(x)*p
    v=(v*1103515245+12345)&0x7fffffff; return ((v>>8)%1000)/1000
def biggest(m):
    l,n=ndimage.label(m); return l==(1+np.argmax(ndimage.sum(m,l,range(1,n+1)))) if n else m
class Wall:
    """Arc-length description of one footprint outline."""
    def __init__(s,mask,bay):
        s.mask=mask; inner=ndimage.binary_erosion(mask,CROSS); inner2=ndimage.binary_erosion(inner,CROSS)
        s.r0=mask&~inner; s.r1=inner&~inner2; in3=ndimage.binary_erosion(inner2,CROSS); s.r2=inner2&~in3; s.core=in3
        c=max(measure.find_contours(np.pad(mask,2).astype(float),0.5),key=len)[:-1]-2
        n=len(c); c=ndimage.gaussian_filter1d(c,1.5,axis=0,mode='wrap')
        seg=np.linalg.norm(np.roll(c,-1,0)-c,axis=1); cum=np.r_[0,np.cumsum(seg)]; s.L=cum[-1]
        t=np.arange(0,s.L,0.25); cc=np.vstack([c,c[:1]]); s.pts=np.stack([np.interp(t,cum,cc[:,i]) for i in (0,1)],1)
        s.tree=cKDTree(s.pts); s.bay=bay; s.nb=round(s.L/bay); s.w=s.L/s.nb
        nrm=np.stack(np.gradient(-ndimage.gaussian_filter(np.pad(mask,8).astype(float),2.5)),-1)[8:-8,8:-8]; s.nrm=nrm
        s.cells=np.argwhere(s.r0); s.ctree=cKDTree(s.cells)
        s.fins={}
        for k in range(s.nb):
            p=s.pts[min(int(k*s.w/0.25),len(s.pts)-1)]; s.fins[tuple(s.cells[s.ctree.query(p)[1]])]=k
        s.fincells=np.array(list(s.fins)); s.ftree=cKDTree(s.fincells)
        s.info={}
        for ring in (s.r0,s.r1,s.r2):
            for c in np.argwhere(ring):
                u=s.tree.query(c)[1]*0.25; k=int(u/s.w)%s.nb; s.info[tuple(c)]=(u,k,u/s.w-int(u/s.w))
    def axis(s,c):                     # direction in which the wall runs at this cell
        n=s.nrm[c]; return 'z' if abs(n[0])>abs(n[1]) else 'x'
    def arch(s,c):                     # upside-down stair whose full side leans on the neighbouring fin
        d,i=s.ftree.query(c)
        if d>1.5: return None
        v=s.fincells[i]-np.array(c)
        ax=0 if s.axis(c)=='x' else 1
        if v[ax]==0: ax=1-ax
        return f'arch{(0 if v[0]>0 else 1) if ax==0 else (2 if v[1]>0 else 3)}'
class World:
    def __init__(s,shape): s.g=np.zeros(shape,np.uint8)
    def put(s,x,y,z,k,over=True):
        X,Y,Z=s.g.shape
        if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or s.g[x,y,z]==0): s.g[x,y,z]=ID[k] if k else 0
    def slab(s,y,mask,lights=True):
        for x,z in np.argwhere(mask): s.put(x,y,z,'sea_lantern' if lights and x%7==3 and z%7==3 else 'smooth_stone',False)
def load(path):
    g=np.load(path); sh=g>0; lab,_=ndimage.label(~sh); F=~(lab==lab[0,-1,0]); F=np.pad(F,((3,3),(0,24),(3,3))); return F
def smooth_ring(w,vals,sigma):
    """circular gaussian smoothing of a per-r0-cell value along the wall"""
    n=len(w.pts); cell=np.array([w.ctree.query(p)[1] for p in w.pts]); a=ndimage.gaussian_filter1d(vals[cell].astype(float),sigma/0.25,mode='wrap')
    return lambda c: a[w.tree.query(c)[1]]
def rooftop(W,F,y0,mask,mat='light_gray_concrete'):
    """plant rooms etc. standing on a roof: louvred boxes"""
    for y in range(y0,F.shape[1]):
        m=F[:,y]&mask
        if not m.any(): break
        e=m&~ndimage.binary_erosion(m,CROSS); top=m&~F[:,min(y+1,F.shape[1]-1)]
        for x,z in np.argwhere(e|top): W.put(x,y,z,'polished_andesite' if (x+z)%3==0 and e[x,z] else mat,False)

# ---------------------------------------------------------------- Tokyo Midtown Hibiya
def hibiya(F):
    W=World(F.shape); FL=5; PT=31
    T=biggest(F[:,120]); P=F[:,25]; top=int(np.max(np.flatnonzero((F&T[:,None,:]).sum((0,2))>1500)))
    w=Wall(T,3); X,Z=np.indices(T.shape); cx,cz=np.argwhere(T).mean(0)
    # crown: the screen is highest at the rounded corners and sags in the middle of each face
    rad=np.hypot(w.cells[:,0]-cx,w.cells[:,1]-cz); th=np.arctan2(w.cells[:,1]-cz,w.cells[:,0]-cx)
    cor=smooth_ring(w,((rad-rad.min())/(rad.max()-rad.min()))**1.3,4); roof=top-9
    crown=lambda c: roof+3+11*cor(c)
    zmax=np.argwhere(T)[:,1].max(); south=lambda c: w.nrm[c][1]>abs(w.nrm[c][0])
    xs=[c[0] for c in map(tuple,w.cells) if south(c)]; x0,x1=min(xs),max(xs); f1=x0+(x1-x0)*0.42; f2=x0+(x1-x0)*0.80
    band=lambda c: south(c) and (abs(c[0]-f1)<=1.6 or abs(c[0]-f2)<=1.6)
    # recessed sky lobby under the south-west corner
    sw=min(map(tuple,w.cells),key=lambda c:c[0]-1.3*c[1]); LOB=(PT+1,PT+28)
    lob=T&(X<sw[0]+25)&(Z>sw[1]-15); lobi=ndimage.binary_erosion(np.where(lob,1,0)|np.where(T,0,1),CROSS,iterations=1)&lob
    for (x,z) in map(tuple,np.argwhere(w.r0|w.r1|w.r2)):
        c=(x,z); u,k,fr=w.info[c]; out=w.r0[c]; back=w.r2[c]; ct=int(round(crown(c)))
        near=c if out else tuple(w.cells[w.ctree.query(c)[1]]); fin=near in w.fins; bd=band(near); ax=w.axis(near)
        for y in range(PT,ct+1):
            if lob[c] and LOB[0]<=y<=LOB[1]: continue
            r=y%FL; f=y//FL; scr=y>roof
            if out:
                if y==ct: b='slab_bottom'
                elif fin: b='fin'
                elif scr: b='chain_'+ax if (ct-y)%4==0 else None
                elif bd: b='slab_bottom' if r==0 else 'fin' if r in(1,2) else None
                elif r==0: b='slab_bottom'
                elif r==1 and k%2: b='chain_'+ax                           # maintenance rail
                else: b=None
            elif y>=ct: continue
            else:
                bl=rnd(k//2,f,5)<0.10; col=int(fr*w.w)                       # blind drawn? / column inside the bay
                if scr: b='light_gray_glass' if not back and (ct-y)>2 else None
                elif bd: b='white_concrete' if r in(0,1,2) else 'light_gray_glass' if not back else None
                elif back:
                    if r==0: b='smooth_stone'                                # slab edge behind the spandrel
                    elif r==4: b='gray_glass'                                # recessed glass of the shadow gap
                    elif bl and r==3: b='white_pane'                         # roller blind behind the glass
                    else: b='bars' if r==3 or col==1 else None               # inner grille: full row at the head, one mullion below
                elif r==0: b='light_gray_glass'                              # spandrel
                elif r==4: b='bars'                                          # shadow gap: grille where the glass steps back
                else: b='light_blue_glass'
            if b: W.put(x,y,z,b)
    for y in range(PT,roof+1):
        if y%FL==0: W.slab(y,w.core&~(lob if LOB[0]<=y<=LOB[1] else np.zeros_like(lob)))
    for x,z in np.argwhere(w.core|w.r1): W.put(x,roof,z,'light_gray_concrete' if not w.r1[x,z] else 'smooth_stone')
    for x,z in np.argwhere(w.r2): W.put(x,roof,z,'light_gray_concrete')
    rooftop(W,F,roof+1,ndimage.binary_erosion(T,CROSS,iterations=5))
    # lobby walls
    back=lob&ndimage.binary_dilation(T&~lob,CROSS)
    for x,z in np.argwhere(back):
        for y in range(LOB[0],LOB[1]+1): W.put(x,y,z,'gray_glass' if y%FL else 'light_gray_concrete')
    for x,z in np.argwhere(lob): W.put(x,LOB[1]+1,z,'gray_concrete'); W.put(x,PT,z,'smooth_stone')
    px,pz=sw[0]+10,sw[1]-3
    for y in range(LOB[0],LOB[1]+1):
        for a in range(3):
            for b in range(3): W.put(px+a,y,pz+b,'light_gray_concrete' if (y%6) else 'polished_andesite')
    # ---- stone podium: piers, string courses, slatted windows
    p=Wall(P,8)
    for (x,z) in map(tuple,np.argwhere(p.r0|p.r1|p.r2)):
        c=(x,z); u,k,fr=p.info[c]; out=p.r0[c]; d=fr*p.w; pier=d<2.1; slat=int(d)%2==1
        if p.r2[c]:                                                          # inside of the stone front: glazing bars
            for y in range(1,PT-1):
                r=(y-1)%7
                if y in(1,8,15,22): W.put(x,y,z,'smooth_stone')
                elif not pier and slat: W.put(x,y,z,'bars')
            continue
        for y in range(1,PT+2):
            r=(y-1)%7; f=(y-1)//7
            if y>=PT: b=('mudslab_bottom' if y==PT+1 else 'mud_bricks') if out else None
            elif f==0:                                                       # shop fronts
                if out: b='mud_bricks' if pier else 'mudslab_top' if r==6 else None
                else: b='mud_bricks' if pier else 'gray_glass' if r==6 else 'light_gray_glass' if r==0 else 'light_blue_glass'
            elif out: b='mud_bricks' if pier or r==6 else 'mudslab_bottom' if r==0 else 'mud_wall' if slat else 'bars' if r==1 else None
            else: b='packed_mud' if pier or r in(0,6) else 'gray_glass'
            if b: W.put(x,y,z,b)
    for y in (1,8,15,22): W.slab(y,p.core)
    for x,z in np.argwhere(p.core|p.r1|p.r2):
        if T[x,z]: continue
        n=math.sin(x*.33)+math.sin(z*.27+1)+math.sin((x+z)*.17); W.put(x,PT-1,z,'smooth_stone'); W.put(x,PT,z,'grass_block' if n>0.1 else 'smooth_stone')
        if n>0.9: W.put(x,PT+1,z,'leaves' if rnd(x,z)<.85 else 'flowers'); 
        if n>1.7 and rnd(x,z,3)<.6: W.put(x,PT+2,z,'leaves')
    # ---- planted terraces
    A=ndimage.binary_dilation(T,CROSS,iterations=1); prev=None
    lev=[(y,ndimage.binary_opening(F[:,y+2],CROSS)&~A) for y in range(PT+1,62,5)]
    for i,(y0,m) in enumerate(lev):
        full=m|A; inn=ndimage.binary_erosion(full,CROSS); edge=m&~inn; in1=m&inn&~ndimage.binary_erosion(inn,CROSS); 
        nrm=np.stack(np.gradient(-ndimage.gaussian_filter(full.astype(float),2.5)),-1)
        up=lev[i+1][1] if i+1<len(lev) else np.zeros_like(m)
        if m.sum()<150: continue
        for x,z in np.argwhere(m):
            n=nrm[x,z]; cove=n[0]<-0.02 or (n[1]<-0.05); W.put(x,y0-1,z,'smooth_stone',False)
            for r in range(5):
                y=y0+r; b=None
                if edge[x,z]:
                    if cove: b={0:'slab_bottom',4:'white_concrete'}.get(r) or ('fin' if (x+z)%5==0 else None)
                    else: b='fin' if (x+z)%3==0 else 'slab_bottom' if r==0 else 'light_gray_concrete' if r==4 else None
                elif in1[x,z]: b=('gray_glass' if r else 'light_gray_concrete') if cove else 'light_gray_concrete' if r!=2 else 'polished_andesite'
                if b: W.put(x,y,z,b)
            if not up[x,z]:                                                   # open terrace above
                y=y0+4
                W.put(x,y,z,'white_concrete' if edge[x,z] else 'grass_block' if rnd(x//2,z//2,i)<.6 else 'smooth_stone')
                if edge[x,z] or in1[x,z]:
                    W.put(x,y+1,z,'flowers' if rnd(x,z,i)<.15 else 'leaves')
                elif rnd(x//2,z//2,i+9)<.16: W.put(x,y+1,z,'leaves'); W.put(x,y+2,z,'leaves' if rnd(x,z)<.5 else None)
    return W.g

# ---------------------------------------------------------------- Tokyu Kabukicho Tower
def kabukicho(F):
    W=World(F.shape); FL=5; PT=15
    T=biggest(ndimage.binary_opening(F[:,150],CROSS)); A=biggest(F[:,50]); X,Z=np.indices(T.shape)
    strip=A&~ndimage.binary_opening(A,np.ones((19,19)))&(Z>np.argwhere(A)[:,1].max()-4)          # dark glass shaft on the south end
    A=A|T; h=np.where(F[:,:125].any(1),124-np.argmax(F[:,:125][:,::-1],1),0); h=np.where(T,0,h)
    a,t=Wall(A,3),Wall(T,3)                                                     # fin + two panes
    # lower crown: stepped roofs -> one flowing line
    hv=ndimage.grey_dilation(h,size=(7,7)); v=np.array([hv[tuple(c)] or 97 for c in a.cells]); v=np.clip(v,86,107); lo=smooth_ring(a,v,5)
    cz=np.argwhere(T).mean(0); th=np.arctan2(t.cells[:,1]-cz[1],t.cells[:,0]-cz[0]); rad=np.hypot(*(t.cells-cz).T)
    corner=smooth_ring(t,((rad-rad.min())/(rad.max()-rad.min()))**1.5,2.5)
    UT=213
    def spire(w,c,base,hi,lo_):
        """pointed frit-glass blades: tall in the middle of a bay, short at the fins, height rolling along the wall"""
        u,k,fr=w.info[c]; tip=1-abs(fr-0.5)*2
        roll=0.5+0.5*math.sin(k*0.68)*math.cos(k*0.28+1)
        return base+lo_+hi*roll+ (6.0 if k%2 else 3.5)*tip**1.2
    def skin(w,c,bottom,base,sp,fade,extra=0):
        """fade = height over which the white frame dissolves before the crown (0..1 progress)"""
        x,z=c; u,k,fr=w.info[c]; out=w.r0[c]; back=w.r2[c]; col=int(fr*w.w); near=c if out else tuple(w.cells[w.ctree.query(c)[1]]); fin=near in w.fins; ax=w.axis(near)
        topy=int(round(sp)); f0,f1=fade
        depth=7+2.5*math.sin(k*0.55)+(7 if k%2 else 4)*(1-abs(fr-.5)*2)                          # how far the white frit runs down each bay
        for y in range(bottom,topy+1):
            r=y%FL; f=y//FL; d=base-y; q=(y-f0)/(f1-f0)+0.07*math.sin(k*0.6)   # <0 full frame .. >1 bare glass
            frit=d<depth; b=None
            if out:
                if frit:
                    if fin: b='fin' if d<depth-2 and y<topy else 'white_pane'
                    elif y>=topy-1: b='white_pane'                            # needle tip
                elif fin: b='fin' if q<0.35 else 'bars' if q<0.65 else None
                elif r==0: b='slab_bottom' if q<0.5 else 'chain_'+ax if q<0.75 else None
                elif r==4 and q<0.2: b=w.arch(c)
            elif y>topy-1: continue
            elif back:
                if y>=base-7: continue
                if r==0: b='smooth_stone' if q<0.8 else 'chain_'+ax          # slab edge, only faint near the top
                elif r==4 and q<0.55: b='gray_glass'                         # recessed glass above the arches
                elif r==3 and rnd(k,f)<.07: b='white_pane'                   # blind
                elif (r==3 or col==1) and r!=4 and q<0.65: b='bars'                             # inner mullion
                elif col==0 and 0.65<=q<1.15: b='bars'                       # outer frame has moved behind the glass
            else:
                if frit: b='white_concrete' if d<-1 and y<topy-2 else 'white_glass' if d<depth*0.6 else 'light_gray_glass'
                elif r==0: b='light_gray_glass' if q<0.7 else 'light_blue_glass'
                elif r==4 and q<0.55: b='bars'
                else: b='light_blue_glass'
            if b: W.put(x,y,z,b)
    shared=ndimage.binary_erosion(A,CROSS,iterations=2)
    for c in map(tuple,np.argwhere(t.r0|t.r1|t.r2)):                               # upper tower
        near=c if t.r0[c] else tuple(t.cells[t.ctree.query(c)[1]]); base=UT
        skin(t,c,84,base,spire(t,near,base,4,1)+9*corner(near),(145,205))
    for c in map(tuple,np.argwhere(a.r0|a.r1|a.r2)):                               # lower volume
        near=c if a.r0[c] else tuple(a.cells[a.ctree.query(c)[1]]); base=lo(near)
        if strip[c]:
            if a.r2[c]: continue
            for y in range(PT,101):
                b=('bars' if near in a.fins else 'chain_'+a.axis(near) if y%FL==0 else None) if a.r0[c] else ('gray_glass' if y%FL else 'cyan_glass')
                if b: W.put(c[0],y,c[1],b)
            continue
        if T[c] and not a.r0[c]: continue
        skin(a,c,PT,base,spire(a,near,base,3,1),(base-24,base-6))
    for y in range(PT,UT-6,1):
        if y%FL==0: W.slab(y,(t.core if y>84 else a.core|np.zeros_like(T)))
    # roofs
    ha=ndimage.minimum_filter(np.where(h>0,h,200),3)
    for x,z in np.argwhere((a.core|a.r1|a.r2)&~T):
        yy=int(np.clip(min(h[x,z] or 97,107),86,107))-4
        for y in range(85,yy+1):
            if y%FL==0 or y==yy: W.put(x,y,z,'smooth_stone' if y<yy else 'light_gray_concrete',False)
    for x,z in np.argwhere(t.core|t.r2): W.put(x,UT-6,z,'light_gray_concrete')
    rooftop(W,F,UT-5,ndimage.binary_erosion(T,CROSS,iterations=4))
    # ---- pink stone base with tall arches
    p=Wall(A,9)
    for c in map(tuple,np.argwhere(p.r0|p.r1)):
        u,k,fr=p.info[c]; d=fr*p.w; out=p.r0[c]; e=min(d,p.w-d)               # distance from the pier centre
        for y in range(1,PT):
            solid = e<1.6 or y>=13 or (y==12 and e<3.6) or (y==11 and e<2.6)
            if out: b='white_terracotta' if solid else None
            else: b='white_terracotta' if solid else 'light_gray_glass' if y in(6,) else 'gray_glass'
            if b: W.put(c[0],y,c[1],b)
        if out: W.put(c[0],PT,c[1],'slab_bottom')
    for y in (1,7,13): W.slab(y,p.core|p.r2)
    return W.g

# ---------------------------------------------------------------- .mcstructure / .mcpack
def _s(t): b=t.encode(); return struct.pack('<H',len(b))+b
def _tag(tp,name): return bytes([tp])+_s(name)
def mcstructure(g):
    used=[u for u in np.unique(g) if u]; remap=np.full(256,-1,'<i4')
    for i,u in enumerate(used): remap[u]=i
    flat=remap[g].tobytes(); n=g.size; ver=struct.unpack('>i',bytes((1,21,70,3)))[0]; I=lambda v:struct.pack('<i',v); E=b'\0'
    pal=b''
    for u in used:
        nm,st,_,_=B[KEYS[u-1]]; pal+=_tag(8,'name')+_s('minecraft:'+nm)+_tag(10,'states')
        for k,v in st.items(): pal+=_tag(1,k)+bytes([v]) if isinstance(v,bool) else _tag(8,k)+_s(v) if isinstance(v,str) else _tag(3,k)+I(v)
        pal+=E+_tag(3,'version')+I(ver)+E
    return (_tag(10,'')+_tag(3,'format_version')+I(1)+_tag(9,'size')+b'\3'+I(3)+b''.join(I(v) for v in g.shape)
        +_tag(9,'structure_world_origin')+b'\3'+I(3)+I(0)*3+_tag(10,'structure')
        +_tag(9,'block_indices')+b'\x09'+I(2)+b'\3'+I(n)+flat+b'\3'+I(n)+b'\xff'*(4*n)
        +_tag(9,'entities')+b'\x0a'+I(0)+_tag(10,'palette')+_tag(10,'default')+_tag(9,'block_palette')+b'\x0a'+I(len(used))+pal
        +_tag(10,'block_position_data')+E+E+E+E+E)
def write_pack(g,outp,name):
    X,Y,Z=g.shape; cmds=[]; u=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'tokyo_models/'+name+s))
    man={'format_version':2,'header':{'name':f'Tokyo - {name}','description':'PLATEAU open data (MLIT Japan), 1 block = 1 m','uuid':u('h'),'version':[1,0,0],'min_engine_version':[1,21,70]},
         'modules':[{'type':'data','uuid':u('m'),'version':[1,0,0]}]}
    with zipfile.ZipFile(outp+'.mcpack','w',zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('manifest.json',json.dumps(man,indent=1))
        for tx in range(0,X,64):
            for tz in range(0,Z,64):
                s=g[tx:tx+64,:,tz:tz+64]
                if not s.any(): continue
                fn=f'part_{tx//64}_{tz//64}'; zf.writestr(f'structures/{name}/{fn}.mcstructure',mcstructure(s)); cmds.append(f'structure load "{name}:{fn}" ~{tx or ""} ~ ~{tz or ""}')
        zf.writestr(f'functions/build_{name}.mcfunction','\n'.join(cmds)+'\n')
    print('size',g.shape,'blocks',int((g>0).sum()),'tiles',len(cmds))
if __name__=='__main__':
    name,path,outp=sys.argv[1:4]; F=load(path); g={'hibiya':hibiya,'kabukicho':kabukicho}[name](F)
    ys=np.flatnonzero(g.any((0,2))); g=g[:,:ys.max()+1]; g=g[:,1:]
    np.save(outp+'_blocks.npy',g); write_pack(g,outp,name)
