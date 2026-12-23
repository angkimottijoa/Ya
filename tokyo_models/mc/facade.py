"""Rule-based Minecraft (Bedrock) facades for the PLATEAU towers, 1 block = 1 m.

The wall is a few thin layers, each in one glass colour:
  r0 outside  uprights only (Hibiya: pale oak fences; Kabukicho: white posts that go on as poplar fences higher up)
  r1 middle   the outer glass with iron trapdoors as floor lines; panes of the same colour behind a fence, so it grows no arms;
              Kabukicho's window heads are mirrored pairs of upside-down stairs
  r2          the inner glass; runs of quartz (drawn blinds) and a few lamps stand here, so lighter windows come from behind the glass
  r3          solid dark backing, pale at the floors
Bays are counted in cells along the outline: one upright, two panes, also on curved and diagonal walls.

usage: facade.py hibiya|kabukicho <grid.npy from voxelize.py> <out_prefix>     -> <out_prefix>_blocks.npy
       facade.py pack <out.mcpack> hibiya=<blocks.npy> kabukicho=<blocks.npy>
"""
import sys, math, os, json, zipfile, uuid, struct
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure

# ---------------------------------------------------------------- palette
LEAF={'persistent_bit':True,'update_bit':False}
B={}   # key -> (block, states, shape, rgb)
def add(key,rgb,block=None,states=None,shape='cube'): B[key]=(block or key,states or {},shape,rgb)
for k,c in dict(white_concrete=(207,213,214),light_gray_concrete=(125,125,115),gray_concrete=(55,58,62),smooth_stone=(160,160,160),
    polished_andesite=(132,135,134),mud_bricks=(137,104,79),packed_mud=(142,107,80),white_terracotta=(210,178,161),
    grass_block=(110,150,70),moss_block=(89,110,45),sea_lantern=(200,225,220)).items(): add(k,c)
for k,c in dict(light_blue=(70,110,150),gray=(38,46,56),light_gray=(165,172,178),white=(232,238,242),cyan=(45,85,100),blue=(35,50,90)).items():
    add(k+'_glass',c,k+'_stained_glass',None,'glass')
for k in ('gray','light_gray','cyan','light_blue','blue'): add(k+'_pane',B[k+'_glass'][3],k+'_stained_glass_pane',None,'pane')   # behind a fence: fences reach out to glass blocks, not to panes
add('post',(200,200,202),'diorite_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
for i in range(4): add(f'arch{i}',(225,225,222),'smooth_quartz_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
add('plate_top',(205,204,203),'iron_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top')
add('teal_grate',(92,165,140),'waxed_oxidized_copper_grate',None,'glass'); add('teal',(82,150,130),'waxed_oxidized_copper'); add('teal_dark',(51,91,75),'dark_prismarine')
add('fence',(228,219,214),'pale_oak_fence',None,'fence')
for a in 'xyz': add('chain_'+a,(62,68,82),'iron_chain',{'pillar_axis':a},'chain_'+a)
add('poplar',(150,137,127),'poplar_fence',None,'fence'); add('snow',(249,254,254)); add('poplar_planks',(150,137,127))
add('poplar_stone',(165,153,140),'stripped_poplar_wood',{'pillar_axis':'y'}); add('lamp',(250,245,206),'ochre_froglight',{'pillar_axis':'y'})     # a pale blind by day, a lit room at night
add('plate',(205,204,203),'iron_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':False},'plate')      # 3/16 thick floor line
for k,c in dict(oak_leaves=(62,98,38),dark_oak_leaves=(48,78,30),mangrove_leaves=(84,122,46),cherry_leaves=(229,172,194)).items(): add(k,c,None,LEAF)
add('dripstone',(134,107,92),'dripstone_block'); add('quartz',(225,225,222),'smooth_quartz',{'pillar_axis':'y'}); add('mushroom_stem',(203,196,185),None,{'huge_mushroom_bits':15}); add('prismarine',(99,171,158),'prismarine_bricks'); add('polished_granite',(154,107,89))
add('post_gray',(136,136,137),'andesite_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
add('spruce_planks',(114,84,48)); add('polished_diorite',(192,193,194)); add('plate_dark',(66,43,21),'dark_oak_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top')
for k,c,b in (('tuft',(86,130,56),'short_grass'),('fern',(74,112,50),'fern'),('daisy',(225,226,215),'oxeye_daisy'),('allium',(160,110,195),'allium')): add(k,c,b,None,'sprig')
add('carpet',(233,236,236),'white_carpet',None,'carpet'); add('lantern',(250,205,130),'lantern',{'hanging':True},'lantern')
for i in range(4): add(f'chair{i}',(192,175,121),'birch_stairs',{'upside_down_bit':False,'weirdo_direction':i},f'stair{i}')
add('trunk',(100,76,45),'spruce_fence',None,'fence'); add('clear_pane',(205,225,228),'glass_pane',None,'pane')
add('leaves',(70,110,45),'azalea_leaves',LEAF); add('flowers',(120,110,80),'azalea_leaves_flowered',LEAF)
KEYS=list(B); ID={k:i+1 for i,k in enumerate(KEYS)}
# One layer, one colour: every glass plane of a tower uses a single colour. Lighter windows come from quartz behind the glass.
GH=os.environ.get('GH','light_blue,gray,gray_concrete').split(','); GK=os.environ.get('GK','cyan,gray,gray_concrete').split(',')      # outer glass, inner glass, backing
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
        s.r0=mask&~inner; s.r1=inner&~inner2; in3=ndimage.binary_erosion(inner2,CROSS); in4=ndimage.binary_erosion(in3,CROSS); s.r2=inner2&~in3; s.r3=in3&~in4; s.core=in4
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
        for ring in (s.r0,s.r1,s.r2,s.r3):
            for c in np.argwhere(ring):
                u=s.tree.query(c)[1]*0.25; k=int(u/s.w)%s.nb; s.info[tuple(c)]=(u,k,u/s.w-int(u/s.w))
        if bay==3:                                                            # count cells instead of metres, so every bay is one fin + two panes
            od=sorted(map(tuple,s.cells),key=lambda c:s.info[c][0]); N=len(od); s.nb=round(N/3); s.w=3; st=[round(i*N/s.nb) for i in range(s.nb+1)]
            pos={}
            for i in range(s.nb):
                for j in range(st[i],st[i+1]): pos[od[j]]=(i,(j-st[i])/(st[i+1]-st[i]))
            s.fins={od[st[i]]:i for i in range(s.nb)}; s.fincells=np.array(list(s.fins)); s.ftree=cKDTree(s.fincells)
            for c in s.info: s.info[c]=(s.info[c][0],)+pos[c if s.r0[c] else tuple(s.cells[s.ctree.query(c)[1]])]
        s.fin1={}; r1=np.argwhere(s.r1); t1=cKDTree(r1)                          # glass-plane cells right behind a fin
        for (x,z),k in s.fins.items():
            adj=[(x+a,z+b) for a,b in ((1,0),(-1,0),(0,1),(0,-1)) if 0<=x+a<mask.shape[0] and 0<=z+b<mask.shape[1] and s.r1[x+a,z+b]]
            for c in adj or [tuple(r1[t1.query((x,z))[1]])]: s.fin1[c]=k
    def axis(s,c):                     # direction in which the wall runs at this cell
        n=s.nrm[c]; return 'z' if abs(n[0])>abs(n[1]) else 'x'
    def arches(s):
        """arched window heads: in every bay the first and last pane cell carry an upside-down stair, full side against
        its own fin, so the two always mirror each other (^ shape). Bays without a clean pair on one straight line get none."""
        c1=sorted(map(tuple,np.argwhere(s.r1)),key=lambda c:s.info[c][0]); near={c:tuple(s.cells[s.ctree.query(c)[1]]) for c in c1}
        runs=[]; cur=[]
        i0=next(i for i,c in enumerate(c1) if c in s.fin1)
        for c in c1[i0+1:]+c1[:i0+1]:
            if c in s.fin1: runs.append(cur); cur=[]
            else: cur.append(c)
        def inward(c):                                                        # no clean pair possible: plain lip, full side to the building
            n=s.nrm[near[c]]; ax=0 if abs(n[0])>abs(n[1]) else 1
            return (('arch1','arch0') if ax==0 else ('arch3','arch2'))[int(n[ax]<0)]
        out={c:'quartz' for c in c1 if c in s.fin1}
        for q in runs:
            for c in q: out[c]=inward(c)
            if len(q)<2: continue
            a,b=q[0],q[-1]; d=(b[0]-a[0],b[1]-a[1])
            if abs(d[0])==abs(d[1]): continue                                 # pure diagonal
            ax=0 if abs(d[0])>abs(d[1]) else 1; pos=d[ax]>0
            lo,hi=(('arch1','arch0') if ax==0 else ('arch3','arch2'))          # full side to -x/-z and to +x/+z
            out[a],out[b]=(lo,hi) if pos else (hi,lo)
            for c in q[1:-1]: out[c]='plate_top'
        return out
def blind(k,f,down):
    """what stands behind the glass, `down` rows below the ceiling: a run of drawn blinds, a lit room, or nothing"""
    if down>1: return None
    if down==0 and rnd(k//3,f,7)<.045: return 'lamp'
    v=rnd(k//7,f,11)*.7+rnd(k//3,f//4,5)*.3; return 'quartz' if v<(.30 if down==0 else .15) else None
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

# ---------------------------------------------------------------- planting
def noise(x,z,y=0): return math.sin(x*.31+y*.5)+math.sin(z*.37+1-y*.3)+math.sin((x+z)*.19+y)
def green(x,y,z):                                                              # species change in soft patches, not per block
    v=noise(x,z)*.2+rnd(x,z)*.6+rnd(x,y,z)*.3
    return 'dark_oak_leaves' if v<.12 else 'oak_leaves' if v<.42 else 'leaves' if v<.8 else 'mangrove_leaves'
def tree(W,x,y,z,h,kind=None):
    """slim multi-stem tree: thin trunk, loose crown"""
    for i in range(h): W.put(x,y+i,z,'trunk')
    if not kind:                                                             # slender terrace tree
        for c in range(3 if h>2 else 2): W.put(x,y+h+c,z,green(x,y+h,z),False)
        for j,(a,b) in enumerate(((1,0),(0,1),(-1,0),(0,-1))):
            if rnd(x,z,j)<.6: W.put(x+a,y+h+(j%2 if h>2 else 0),z+b,green(x+a,y+h,z+b),False)
        return
    R=2
    for a in range(-R,R+1):
        for b in range(-R,R+1):
            for c in range(-1,R+1):
                d=math.sqrt(a*a+b*b+(c*.7)**2)
                if (a or b or c>=0) and d<=R+.1 and rnd(x+a,y+c,z+b)>d/(R+.2)*.5: W.put(x+a,y+h+c,z+b,kind,False)
def dome(W,x,y,z,big):
    """clipped azalea ball"""
    for a in range(-2,3):
        for b in range(-2,3):
            q=a*a+b*b
            if q<=(5 if big else 2): W.put(x+a,y,z+b,green(x+a,y,z+b),False)
            if q<=(2 if big else 0): W.put(x+a,y+1,z+b,green(x+a,y+1,z+b),False)
def garden(W,p,built,PT):
    """podium roof: azalea balls along the edge, a curved path, a lawn, timber deck along the glass"""
    roof=p.mask&~p.r0; dout=ndimage.distance_transform_edt(np.pad(p.mask,1))[1:-1,1:-1]; din=ndimage.distance_transform_edt(~built)
    for x,z in np.argwhere(roof&~built):
        d=dout[x,z]+1.6*math.sin((x-z)*.09); W.put(x,PT-1,z,'smooth_stone')
        g=rnd(x,z,8); W.put(x,PT,z,'spruce_planks' if din[x,z]<4 else 'smooth_stone' if 9.5<d<12.5 else 'moss_block' if d<=9.5 else 'grass_block')
    for i in range(0,roof.shape[0],4):
        for j in range(0,roof.shape[1],4):
            x=i+int(rnd(i,j,1)*2)+(j//4%2)*2; z=j+int(rnd(i,j,2)*2)
            if not(x<roof.shape[0] and z<roof.shape[1] and roof[x,z]) or din[x,z]<3.5: continue
            d=dout[x,z]+1.6*math.sin((x-z)*.09)
            if 3<=d<8.5 and rnd(i,j,4)<.88: dome(W,x,PT+1,z,rnd(i,j,3)<.6)
            elif d>13 and din[x,z]>4 and rnd(i,j,5)<.10: tree(W,x,PT+1,z,3,'cherry_leaves' if rnd(i,j,6)<.4 else 'oak_leaves')
    for x,z in np.argwhere(roof&~built):
        y=PT+1; g=rnd(x,z,8)
        if W.g[x,y,z]: continue
        k=KEYS[W.g[x,PT,z]-1]
        if k=='grass_block' and g<.16: W.put(x,y,z,'tuft' if g<.11 else 'daisy')
        elif k=='moss_block' and g<.30: W.put(x,y,z,'fern' if g<.2 else 'allium')
        elif k=='spruce_planks' and 1.5<din[x,z]<3 and x%5==2 and z%4==1: cafe(W,x,y,z)
def cafe(W,x,y,z):
    W.put(x,y,z,'trunk'); W.put(x,y+1,z,'carpet',False)
    if (x+z)%2: W.put(x+1,y,z,'chair0',False); W.put(x-1,y,z,'chair1',False)
    else: W.put(x,y,z+1,'chair2',False); W.put(x,y,z-1,'chair3',False)
def solid_ring(m):                                                             # 4-connected rim, so panes join up without gaps
    return m&~ndimage.binary_erosion(m,np.ones((3,3)))
def terrace(W,m,tower,up,y0,H,i,dout):
    """one planted storey, bottom to top: recessed glazing, a thin pale lip with low shrubs, a hanging green wall set one
    block back, a pale coping and an unbroken glass rail; behind it the planter with slim trees, a walk and cafe tables"""
    full=m|tower; T=ndimage.binary_dilation(tower,CROSS); e=[full]
    for _ in range(7): e.append(ndimage.binary_erosion(e[-1],CROSS))
    ring=[m&e[j]&~e[j+1] for j in range(7)]; rail=m&solid_ring(e[2])&~T
    nrm=np.stack(np.gradient(-ndimage.gaussian_filter(full.astype(float),2.5)),-1); y1=y0+H; G=H-3                   # G glazed rows
    for x,z in np.argwhere(m):
        n=nrm[x,z]; R=next((j for j in range(7) if ring[j][x,z]),9); g=rnd(x,z,i)
        cove=n[0]<0.03 and (n[1]<0.12 or n[0]<-0.03) or dout[x,z]>7 or i==0
        s_=z if abs(n[0])>abs(n[1]) else x; W.put(x,y0-1,z,'smooth_stone',False)
        for r in range(H):
            y=y0+r; b=None
            if cove:
                if R==0: b='plate_top' if r==G else green(x,y,z) if r==G+1 and g<.55 else None
                elif R==1: b='plate_top' if r==G else green(x,y,z) if r>G else None
                elif R==2: b='gray_concrete' if r==G else 'moss_block' if r>G else None
                elif R==3: b='gray_concrete' if r>=G else GH[0]+'_pane' if s_%4==0 else GH[0]+'_glass'
                elif r==G: b='lamp' if s_%9==4 and R==5 else 'light_gray_concrete'
                elif R==4 and r<G and s_%8==3: b='post_gray'
                elif R==6 and r<G: b='smooth_stone' if rnd(s_//6,i,4)<.5 else 'gray_concrete'
            else:                                                             # closed flank: ribbed grey metal
                if R==0: b='post_gray' if s_%2==0 else None
                elif R==1: b='smooth_stone'
                elif r==H-1: b='light_gray_concrete'
            if b: W.put(x,y,z,b)
        if up[x,z]: continue
        if not cove and R<2: W.put(x,y1,z,'plate' if R==1 else None); continue
        if R==0: continue
        if R==1: W.put(x,y1,z,'plate')
        elif rail[x,z]: W.put(x,y1-1,z,'moss_block'); W.put(x,y1,z,'clear_pane')
        elif R in(3,4) or R==2:
            q=rnd(x,z,i+3); W.put(x,y1-1,z,'grass_block' if g<.6 else 'moss_block')
            W.put(x,y1,z,green(x,y1,z) if q<.38 else 'fern' if q<.6 else 'tuft' if q<.82 else 'daisy' if q<.86 else None,False)
        else: W.put(x,y1-1,z,'spruce_planks' if R in(5,6) else 'grass_block' if noise(x,z,i)>.3 else 'smooth_stone')
    for x,z in np.argwhere(ring[3]&~up&~rail):                                # slim trees behind the rail
        if (3*x+5*z+i)%11==0 and not T[x,z]: W.put(x,y1,z,None); tree(W,x,y1,z,2+(x+z)%2)
    for x,z in np.argwhere(m&~np.any(ring,0)&~up):
        if T[x,z]: continue
        if x%6==1 and z%5==2 and rnd(x,z,i)<.5: cafe(W,x,y1,z)
        elif noise(x,z,i)>.4 and x%4==1 and z%4==1 and rnd(x,z,i)<.7: dome(W,x,y1,z,rnd(x,z)<.5)

# ---------------------------------------------------------------- Tokyo Midtown Hibiya
def hibiya(F):
    W=World(F.shape); FL=5; PT=31
    T=biggest(F[:,120]); P=F[:,25]; top=int(np.max(np.flatnonzero((F&T[:,None,:]).sum((0,2))>1500)))
    w=Wall(T,3); X,Z=np.indices(T.shape); cx,cz=np.argwhere(T).mean(0)
    # crown: only the screen undulates - one storey high in the middle of each face, two at the rounded corners
    rad=np.hypot(w.cells[:,0]-cx,w.cells[:,1]-cz); cor=smooth_ring(w,((rad-rad.min())/(rad.max()-rad.min()))**1.3,4); roof=top-9
    crown=lambda c: roof+4+5.5*cor(c); DECK=roof+8
    south=lambda c: w.nrm[c][1]>abs(w.nrm[c][0])
    xs=[c[0] for c in map(tuple,w.cells) if south(c)]; x0,x1=min(xs),max(xs); L=x1-x0
    q1=x0+int(.335*L); rb=x0+int(.52*L); sl=x0+int(.745*L)                     # pale pier | ribbed strip | black slot with a second pier
    zw=[c[1] for c in map(tuple,w.cells) if w.nrm[c][0]<-abs(w.nrm[c][1])]; zm=(min(zw)+max(zw))//2                 # slot in the west face
    def zone(c):
        if south(c):
            d=c[0]
            return 'pier' if q1<=d<q1+3 or sl+2<=d<sl+4 else 'rib' if rb<=d<rb+6 else 'slot' if sl<=d<sl+2 else 'dark' if q1+3<=d<sl else ''
        return 'slot' if w.nrm[c][0]<-abs(w.nrm[c][1]) and abs(c[1]-zm)<=1 else ''
    zones={tuple(c):zone(tuple(c)) for c in w.cells}
    sw=min(map(tuple,w.cells),key=lambda c:c[0]-1.3*c[1]); LOB=(PT+1,PT+38)     # tall recess under the south-west corner
    def skin(w,use,recess):
        for c in map(tuple,np.argwhere(w.r0|w.r1|w.r2|w.r3)):
            x,z=c; u,k,fr=w.info[c]; out=w.r0[c]; mid1=w.r1[c]; back=w.r2[c]; near=c if out else tuple(w.cells[w.ctree.query(c)[1]])
            fin=near in w.fins if not mid1 else c in w.fin1; col=int(fr*w.w+1e-6)
            if recess:                                                        # smooth curtain wall: flush glass, fine grey mullions, one straight spandrel a floor
                for y in range(*LOB):
                    if not use(c,y): continue
                    r=y%FL; f=y//FL
                    if out: b='polished_andesite' if r==0 else GH[0]+('_pane' if fin else '_glass')
                    elif mid1: b='smooth_stone' if r==0 else None
                    elif back: b='gray_concrete' if r==0 else blind(k,f,4-r) or GH[1]+'_glass'
                    else: b=GH[2]
                    if b: W.put(x,y,z,b)
                y=LOB[1]
                if use(c,y): W.put(x,y,z,'gray_concrete')
                continue
            zo=zones[near]; ct=int(round(crown(near)))
            for y in range(PT,max(ct,DECK)+1):
                if not use(c,y): continue
                r=y%FL; f=y//FL; b=None; gap=r in(4,0)
                if y>roof:                                                    # louvre screen; behind it the flat roof deck's dark ribbed edge
                    if out: b='fence' if fin and y<=ct else 'chain_'+w.axis(near) if y in(ct,roof+2) else None
                    elif mid1: b=GH[0]+('_pane' if fin else '_glass') if y<ct else None
                    elif back: b='gray_glass' if y<ct-1 else None
                    else: b='smooth_stone' if y==DECK else ('light_gray_concrete' if k%2 else 'gray_concrete') if y<DECK else None
                elif zo=='pier': b=('white_concrete' if not gap else 'polished_diorite') if out else None
                elif zo=='slot': b='gray_glass' if back else GH[2] if w.r3[c] else None
                elif zo=='rib': b=('mushroom_stem' if x%2 else 'smooth_stone') if mid1 else None
                elif out: b='fence' if fin else None
                elif mid1:
                    if gap: b='plate' if r==4 else 'plate_top'                 # two open rows between the storeys, an iron trapdoor line above and below
                    else: b=GH[0]+('_pane' if fin else '_glass')
                elif back:
                    if gap or zo=='dark': b=GH[1]+'_glass'                     # plain glass at the back of the gap
                    else: b=blind(k,f,3-r) or GH[1]+'_glass'
                else: b='smooth_stone' if r==0 else 'light_gray_concrete' if r==4 else GH[2]
                if b: W.put(x,y,z,b)
    we=np.array([np.argmax(T[:,z]) if T[:,z].any() else 999 for z in range(T.shape[1])]); se=np.array([T.shape[1]-1-np.argmax(T[x,::-1]) if T[x].any() else -999 for x in range(T.shape[0])])
    lx=q1+3-x0                                                                # opening: to the pale pier on the south face, a little way up the west face
    dx=np.clip((X-we[None,:])/lx,0,9); dz=np.clip((se[:,None]-Z)/22,0,9)
    lob=T&(dx**1.35+dz**1.35<1)&(X<q1+4)&(Z>sw[1]-25); lob=biggest(ndimage.binary_opening(np.pad(lob,3),CROSS,iterations=2)[3:-3,3:-3]); Tin=T&~lob
    wi=Wall(Tin,3); nearlob=ndimage.binary_dilation(lob,CROSS,iterations=5); inlob=lambda y: LOB[0]<=y<=LOB[1]
    skin(w,lambda c,y: not(nearlob[c] and inlob(y)) or (not lob[c] and not any(lob[min(c[0]+a,T.shape[0]-1),min(c[1]+b,T.shape[1]-1)] for a in(-1,0,1) for b in(-1,0,1)) and w.r0[c]),False)
    skin(wi,lambda c,y: nearlob[c] and inlob(y),True)
    for y in range(PT,roof+1):
        if y%FL==0: W.slab(y,w.core&~(lob if inlob(y) else np.zeros_like(lob)),lights=False)
    # ---- roof: a broad flat deck all round, a sunken plant court in the middle
    for x,z in np.argwhere(w.core|w.r1|w.r2|w.r3): W.put(x,roof,z,'light_gray_concrete')
    inner=ndimage.binary_erosion(T,CROSS,iterations=13); dk=ndimage.distance_transform_edt(T)
    for x,z in np.argwhere(w.core&~inner): W.put(x,DECK,z,'light_gray_concrete' if int(dk[x,z])==9 else 'smooth_stone')
    for x,z in np.argwhere(ndimage.binary_dilation(inner,CROSS)&~inner):
        for y in range(roof+1,DECK): W.put(x,y,z,'light_gray_concrete' if (x+z)%4 else 'gray_concrete')
        W.put(x,DECK+1,z,'clear_pane')
    fl=ndimage.binary_erosion(inner,CROSS,iterations=2); ix,iz=np.argwhere(inner).mean(0).astype(int)
    pad_=(abs(X-ix-3)<=8)&(abs(Z-iz)<=6)&fl; pe=pad_&~ndimage.binary_erosion(pad_,CROSS)
    for x,z in np.argwhere(pad_):                                             # box with the teal floor
        for y in range(roof+1,roof+6): W.put(x,y,z,'polished_diorite' if pe[x,z] else 'smooth_stone' if y==roof+4 else None)
        W.put(x,roof+5,z,'quartz' if pe[x,z] else 'prismarine')
    for i in range(0,T.shape[0],7):                                           # rows of cooling units
        for j in range(0,T.shape[1],5):
            if not fl[i:i+5,j:j+3].all() or pad_[max(i-1,0):i+6,max(j-1,0):j+4].any() or fl[i:i+5,j:j+3].size<15: continue
            hh=2+int(rnd(i,j,3)*3)
            for a in range(5):
                for b in range(3):
                    for y in range(roof+1,roof+1+hh): W.put(i+a,y,j+b,'light_gray_concrete' if a in(0,4) or y==roof+hh else 'gray_concrete' if b in(0,2) else 'smooth_stone')
    # ---- soffit and the one big column
    for x,z in np.argwhere(lob):
        W.put(x,LOB[1]+1,z,'lamp' if x%8==2 and z%8==2 and not w.r0[x,z] and not w.r1[x,z] else 'light_gray_concrete' if (x+z)%3==0 else 'gray_concrete'); W.put(x,PT,z,'smooth_stone')
    pk=max((c for c in map(tuple,w.cells) if lob[c]),key=lambda c:cor(c)); q=w.nrm[pk]/np.hypot(*w.nrm[pk])
    px,pz=int(round(pk[0]-2.6*q[0])),int(round(pk[1]-2.6*q[1]))
    for a in (-1,0,1):
        for b in (-1,0,1):
            for y in range(LOB[0],LOB[1]+1): W.put(px+a,y,pz+b,'post_gray' if a and b else 'smooth_stone')
    # ---- stone podium: double-height colonnade, three storeys of wide dark windows, cornice, metal portal at the south-west end
    p=Wall(P,8); zs=max(c[1] for c in map(tuple,p.cells))
    for c in map(tuple,np.argwhere(p.r0|p.r1|p.r2|p.r3)):
        x,z=c; u,k,fr=p.info[c]; near=c if p.r0[c] else tuple(p.cells[p.ctree.query(c)[1]]); out=p.r0[c]; m1=p.r1[c]; m2=p.r2[c]; d=fr*p.w; pier=d<2.05; di=int(d)
        n=p.nrm[near]; dp=near[1]-(zs-27); portal=n[0]<-abs(n[1]) and 0<=dp<=19
        for y in range(1,PT+1):
            r=(y-15)%5; b=None; st='poplar_stone' if pier else 'poplar_planks'
            if portal and y<=13:
                fr_=y>=12 or dp<=1 or dp>=18
                b=('gray_concrete' if out else 'smooth_stone' if m1 else None) if fr_ else ('gray_concrete' if y==7 and (out or m1) else None) if out or m1 else GH[0]+('_pane' if dp%4==0 else '_glass') if m2 else GH[2]
            elif y>=PT-1: b=('smooth_stone' if y==PT-1 else 'plate') if out else 'smooth_stone' if y==PT-1 and m1 else None
            elif y<=14:
                if pier: b=st if out or m1 else None
                elif y>=13: b=st if out or m1 else None
                elif y==7: b='plate' if m1 else 'smooth_stone' if m2 else None
                elif m2: b='gray_pane' if di in(3,6) else 'gray_glass'
                elif p.r3[c]: b=blind(k*3+di,1,abs(12-y)) or GH[2]
            elif out: b=st if pier or r==0 else None
            elif m1: b=st if pier or r==0 else 'gray_pane' if di in(3,5) and p.w-d>1.2 else 'gray_glass'
            elif m2 and not pier and r: b=blind(k*2+di//3,y//5,4-r) or GH[2]
            if b: W.put(x,y,z,b)
    for y in (1,7,15,20,25): W.slab(y,p.core|p.r3,lights=False)
    for x,z in np.argwhere(p.mask&solid_ring(p.mask)): W.put(x,PT+1,z,'clear_pane')
    # ---- roof garden and four planted terraces that sweep into the recess
    A=ndimage.binary_dilation(T,CROSS,iterations=1); D=np.hypot(*np.indices((19,19))-9)<=9; pad=lambda m:np.pad(m,12); H=7
    lev=[]; dout=ndimage.distance_transform_edt(np.pad(P,1))[1:-1,1:-1]
    for y0,ys in ((PT+1,34),(PT+8,43),(PT+15,51),(PT+22,58)):
        m=ndimage.binary_opening(F[:,ys],CROSS)&~A
        if m.sum()<150: continue
        m=(ndimage.binary_closing(pad(m|Tin),D)[12:-12,12:-12]&~Tin&(m|lob|~T))&(m|(lob&(X>px+4))|ndimage.binary_dilation(m,CROSS,iterations=8))&P
        full=ndimage.gaussian_filter(pad(m|Tin).astype(float),2.2)[12:-12,12:-12]>.5; m=full&~Tin&P&(lob|~T)      # round off the survey's steps
        if lev: m&=lev[-1][1]|lob
        lev.append((y0,biggest(m)))
    garden(W,p,T&~lob|lev[0][1],PT)
    for i,(y0,m) in enumerate(lev): terrace(W,m,Tin,lev[i+1][1] if i+1<len(lev) else np.zeros_like(m),y0,H,i,dout)
    return W.g

# ---------------------------------------------------------------- Tokyu Kabukicho Tower
def kabukicho(F):
    W=World(F.shape); FL=5; PT=29; SH=112
    T=biggest(ndimage.binary_opening(F[:,150],np.ones((7,7)))); A=biggest(F[:,50]); X,Z=np.indices(T.shape)
    strip=A&~ndimage.binary_opening(A,np.ones((19,19)))&(Z>np.argwhere(A)[:,1].max()-4)          # dark glass shaft on the south end
    A=A|T; h=np.where(F[:,:125].any(1),124-np.argmax(F[:,:125][:,::-1],1),0); h=np.where(T,0,h)
    a,t=Wall(A,3),Wall(T,3)                                                     # fin + two panes
    # crest of the lower volume follows the surveyed roof steps, swept into one line: low at the north-west corner with a
    # small peak a third along, a sweep up to a level plateau beside the glass shaft, a level lower crest east of it,
    # and a deep valley on the east face
    hv=ndimage.grey_dilation(h,size=(5,5)); v=np.array([hv[tuple(c)] or 97 for c in a.cells]).astype(float); v=np.clip(v,87,107)
    for i,(x,z) in enumerate(a.cells):
        if x<16 and z>=46: v[i]=107
        if x>29 and z>56: v[i]=98
    lo0=smooth_ring(a,v,5); wk=min(map(tuple,a.cells),key=lambda c:(c[0]>20)*99+abs(c[1]-30)); uk=a.tree.query(wk)[1]*.25
    def lo(c):
        d=abs(a.tree.query(c)[1]*.25-uk); d=min(d,a.L-d); return lo0(c)+4.5*math.exp(-d/4)
    def bays(w,f):                                                             # one height per bay, the point sits over the fin
        by={k:f(c) for c,k in w.fins.items()}
        def g(near):
            u,k,fr=w.info[near]; return by[(k+(fr>.5))%w.nb],(k+(fr>.5))%w.nb
        return g
    cz=np.argwhere(T).mean(0); th=np.arctan2(t.cells[:,1]-cz[1],t.cells[:,0]-cz[0]); rad=np.hypot(*(t.cells-cz).T)
    a.heads,t.heads=a.arches(),t.arches(); UT=213
    # crest: one sharp main peak at the corner by the glass shaft, lower ones at the others, long shallow sweeps between them
    sx,sz=np.argwhere(strip).mean(0); cs=[max(map(tuple,t.cells),key=lambda c:a_*c[0]+b_*c[1]) for a_ in (-1,1) for b_ in (-1,1)]; cs.sort(key=lambda c:math.hypot(c[0]-sx,c[1]-sz))
    pk=[(t.tree.query(c)[1]*0.25,h_) for c,h_ in zip(cs,(13,9,7,6))]
    def crest_t(c):
        u=t.tree.query(c)[1]*0.25; q=0
        for v,h_ in pk: d=abs(u-v); d=min(d,t.L-d); q=max(q,h_*math.exp(-d/13))
        return UT+4+q+.6*math.sin(u*2*math.pi/t.L*5)
    # horizontal lines, spacing measured on the reference pictures: T = white band with arched heads, t = thin line.
    # They do not repeat evenly: 5-block storeys at the bottom, then 4; near the top the lines pair up 1 or 2 blocks apart.
    def lines(y,seq):
        out={}
        for gap,kind in seq: y+=gap; out[y]=kind
        return out
    LA=lines(PT,[(5,'t'),(5,'T'),(5,'T'),(5,'T')]+[(4,k) for k in 'tTTTtTTTtTTTtTTTt'])
    LT=lines(80,[(4,'t')]*6+[(4,k) for k in 'TTtTtTTTtTTtTtTT']+[(g_,'t') for g_ in (4,4,4,4,4,1,4,2,4,1,4,4,4,4)])
    def skin(w,c,bottom,crest,depth,f0,rise,back_top,roof,LN,ymax=999):
        """below f0: heavy posts, white bands and thin lines; above: thin poplar fences and thin lines only; then the white-to-teal crown"""
        x,z=c; u,k,fr=w.info[c]; out=w.r0[c]; back=w.r2[c]; deep=w.r3[c]; near=c if out else tuple(w.cells[w.ctree.query(c)[1]])
        fin=near in w.fins if not w.r1[c] else c in w.fin1; col=0 if fin else 1+int(fr*w.w>1.5)
        crest,kb=crest; top=int(round(crest))+(1 if fin else -1); fb=int(round(crest-depth))
        fe=f0+rise+(0,3,1,5,2,4)[k%6]; f=0                                      # staggered ends of the heavy posts
        for y in range(bottom,min(top+2,ymax)):
            ln=LN.get(y); f+=ln is not None; low=y<f0; b=None; t=(y-fb)/max(crest-fb,1)          # t: 0 at the crown's foot, 1 at its crest
            band=ln=='T' and low                                               # one row of mirrored stairs, nothing stacked on it
            ceil=LN.get(y+1) is not None
            if out:                                                          # only the uprights stand proud of the glass
                if fin and y<=top: b='post' if y<fe else 'poplar' if y<fb else None           # white posts, then the frame goes on as thin grey-brown fences
            elif deep:
                if y>roof: b='white_concrete' if y<=crest-4 else None      # flush inner face, no ledges behind the crown
                elif y<back_top: b='light_gray_concrete' if ln else GK[2]
            elif back:
                if y>=fb: b=('teal_dark' if t<.16 else 'teal' if t<.34 else 'prismarine' if t<.5 else 'white_concrete') if y<=crest-2 else None
                elif y>=back_top: b='gray_concrete'
                elif ln: b=GK[0]+'_glass'                                       # the outer colour again, so the line does not sit in a dark stripe
                else: b=blind(k,f,0 if ceil else 1 if LN.get(y+2) else 2) or GK[1]+'_glass'
            elif y>top: b='post' if fin and y==top+1 else None                 # needle tip
            elif y>=fb: b=GK[0]+'_glass' if t<.1 else 'white_glass' if t<.55 else 'white_concrete' if t<.7 else 'snow'     # teal shows through milky glass, then solid white
            elif band: b=w.heads[c]
            elif ln: b='plate'                                               # thin line in the glass plane
            else: b=GK[0]+('_pane' if fin else '_glass')
            if b: W.put(x,y,z,b)
    ta,aa=bays(t,crest_t),bays(a,lambda c:lo(c)+2)
    for c in map(tuple,np.argwhere(t.r0|t.r1|t.r2|t.r3)):                               # upper tower
        near=c if t.r0[c] else tuple(t.cells[t.ctree.query(c)[1]]); ct=ta(near)
        skin(t,c,84,ct,11,169,1.1*(ct[0]-UT-4),UT-4,UT-3,LT)
    for c in map(tuple,np.argwhere(a.r0|a.r1|a.r2|a.r3)):                               # lower volume
        near=c if a.r0[c] else tuple(a.cells[a.ctree.query(c)[1]])
        if strip[c]:
            if a.r3[c]: continue
            for y in range(1,SH+1):                                             # dark glass shaft with a fine grid, down to the street
                if a.r2[c]: b=(GK[2] if y%4 else 'light_gray_concrete') if y<SH-1 else None
                elif a.r0[c]: b='poplar' if near in a.fins else None
                else: b='plate' if y%4==0 else GK[0]+('_pane' if c in a.fin1 else '_glass')
                if b: W.put(c[0],y,c[1],b)
            continue
        cr=aa(near); skin(a,c,PT,cr,10,cr[0]-24,0,cr[0]-8,999,LA,84 if T[c] else 999)      # below y 84 the lower facade also runs where the tower stands flush
    for x,z in np.argwhere(strip): W.put(x,SH-1,z,'light_gray_concrete')
    for y in LA:
        if y<84: W.slab(y,a.core)
    for y in LT:
        if 84<y<UT-6: W.slab(y,t.core)
    # roofs
    for x,z in np.argwhere((a.core|a.r3)&~T&~strip):                            # lower roof stays below its own crest
        yy=int(aa(tuple(a.cells[a.ctree.query((x,z))[1]]))[0])-6
        for y in range(PT,yy+1):
            if y in LA or y==yy: W.put(x,y,z,'smooth_stone' if y<yy else 'light_gray_concrete',False)
    for x,z in np.argwhere(t.core|t.r2|t.r3): W.put(x,UT-3,z,'light_gray_concrete')
    Fr=F.copy(); Fr[:,UT+2:]=False                                             # plant stays hidden behind the crest
    rooftop(W,Fr,UT-2,ndimage.binary_erosion(T,CROSS,iterations=4))
    # ---- pink stone base with tall arches, then a recessed glass band under the tower
    p=Wall(A,11); H0=PT-4; U=lambda c: p.tree.query(c)[1]*0.25
    cn=[U(max(map(tuple,p.cells),key=lambda c:a_*c[0]+b_*c[1])) for a_ in (-1,1) for b_ in (-1,1)]
    su=[U(c) for c in map(tuple,p.cells) if strip[c]]
    if max(su)-min(su)>p.L/2: su=[v if v>p.L/2 else v+p.L for v in su]
    cuts=sorted(set(round(v%p.L,1) for v in cn+[min(su)-.5,max(su)+.5])); arches=[]
    for i,u0 in enumerate(cuts):                                             # each face: solid corner piers, one wide arch, then narrow ones
        ln=(cuts[(i+1)%len(cuts)]-u0)%p.L; q=u0+2.5; rem=ln-5
        if rem<6: continue
        if rem>34: arches.append((q+9,7.6,i)); q+=18; rem-=18
        n=max(1,round(rem/9.5)); arches+=[(q+rem/n*(j+.5),rem/n/2-1.1,i) for j in range(n)]
    last={}
    for m,hw,i in arches: last[i]=(m,i)
    closed=set(last.values())                                                # one closed arch at the end of each face
    def opening(u):
        for m,hw,i in arches:
            e=(u-m+p.L/2)%p.L-p.L/2
            if abs(e)<hw: rise=min(hw*1.15,7.5); return H0-3-rise+rise*math.sqrt(1-(e/hw)**2),e+hw,(m,i) not in closed
        return 0,0,True
    for c in map(tuple,np.argwhere(p.r0|p.r1|p.r2|p.r3)):
        u,k,fr=p.info[c]; near=c if p.r0[c] else tuple(p.cells[p.ctree.query(c)[1]])
        if strip[near]: continue
        arc,pos,glazed=opening(U(near))
        for y in range(1,PT):
            if y<=H0:                                                         # plain pale pink stone over a darker plinth, one clean line between them
                st='polished_granite' if y<=7 else 'white_terracotta'
                if y>arc: b=st if p.r0[c] or p.r1[c] else None
                elif p.r0[c] or p.r1[c]: b=None
                elif not glazed: b=('light_gray_concrete' if int(pos)%2 else 'polished_andesite') if p.r2[c] else None
                elif p.r2[c]: b='plate' if y%5==0 else GK[0]+('_pane' if int(pos)%3==0 else '_glass')
                else: b='light_gray_concrete' if y%5==0 else blind(int(U(near))//2,y//5,4-y%5) or GK[2]
            else: b=('clear_pane' if y==H0+1 else 'gray_concrete' if y==PT-1 else None) if p.r0[c] else ('gray_concrete' if y==PT-1 or int(U(near))%9<2 else None) if p.r1[c] else 'gray_concrete' if y==PT-1 else GK[0]+'_glass' if p.r2[c] else GK[2]
            if b: W.put(c[0],y,c[1],b)
    for y in (1,6,11,16,H0): W.slab(y,p.core|p.r3,lights=False)
    for x,z in np.argwhere(p.r2&~strip): W.put(x,H0,z,'white_terracotta')
    for x,z in np.argwhere(p.r1&~strip): W.put(x,H0,z,'white_terracotta')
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
VERSION=(1,1,0)            # raise with every pack that is handed out: the game only replaces an installed pack by a higher version
def write_pack(parts,outp):
    """one behaviour pack holding every building: /function build_<name> each, /function build_tokyo for all, side by side;
    clear_<name> / clear_tokyo empty the same boxes first, because a new version leaves blocks alone where it has none"""
    u=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'tokyo_models/tokyo_towers'+s)); v='.'.join(map(str,VERSION)); allb=[]; allc=[]; x0=0; at=lambda n:f'~{n or ""}'
    man={'format_version':2,'header':{'name':f'Tokyo Towers v{v}','description':'Tokyo Midtown Hibiya + Tokyu Kabukicho Tower. 1 block = 1 m. Based on PLATEAU open data (MLIT Japan)','uuid':u('h'),'version':VERSION,'min_engine_version':[1,21,70]},
         'modules':[{'type':'data','uuid':u('m'),'version':VERSION}]}
    icon=os.path.join(os.path.dirname(os.path.abspath(__file__)),'pack_icon.png')
    with zipfile.ZipFile(outp,'w',zipfile.ZIP_DEFLATED) as zf:
        fn=lambda n,c: zf.writestr(f'functions/{n}.mcfunction','\n'.join(c)+'\n')
        zf.writestr('manifest.json',json.dumps(man,indent=1))
        if os.path.exists(icon): zf.write(icon,'pack_icon.png')
        for name,g in parts:
            X,Y,Z=g.shape; tiles=[]
            for tx in range(0,X,64):
                for tz in range(0,Z,64):
                    s=g[tx:tx+64,:,tz:tz+64]
                    if s.any(): t=f'part_{tx//64}_{tz//64}'; zf.writestr(f'structures/{name}/{t}.mcstructure',mcstructure(s)); tiles.append((t,tx,tz))
            build=lambda o:[f'structure load "{name}:{t}" {at(o+tx)} ~ {at(tz)}' for t,tx,tz in tiles]
            clear=lambda o:[f'fill {at(o+x)} {at(y)} {at(z)} {at(o+min(x+63,X-1))} {at(min(y+7,Y-1))} {at(min(z+63,Z-1))} air' for y in range((Y-1)//8*8,-1,-8) for x in range(0,X,64) for z in range(0,Z,64)]     # 32768 blocks a time, top down
            fn('build_'+name,build(0)); fn('clear_'+name,clear(0)); allb+=build(x0); allc+=clear(x0); print(name,'size',g.shape,'tiles',len(tiles),'offset x',x0); x0+=X+16
        fn('build_tokyo',allb); fn('clear_tokyo',allc)
if __name__=='__main__':
    if sys.argv[1]=='pack': write_pack([(a.split('=')[0],np.load(a.split('=')[1])) for a in sys.argv[3:]],sys.argv[2])
    else:
        name,path,outp=sys.argv[1:4]; F=load(path); g={'hibiya':hibiya,'kabukicho':kabukicho}[name](F)
        ys=np.flatnonzero(g.any((0,2))); g=g[:,:ys.max()+1]; g=g[:,1:]
        np.save(outp+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum()))
