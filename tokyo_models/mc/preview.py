"""Render a voxel grid (*_blocks.npy from facade.py) the way Minecraft Bedrock draws it: the real 16 px textures, a fixed
brightness per face direction, smooth lighting with sky light that fades indoors, and see-through glass. No sun, no reflections.

usage: preview.py blocks.npy out.png [angle_deg ...]      env: TEX (folder from fetch_textures.py) RES SAMPLES DIST CY ELEV
       CAM=x,y,z LOOK=x,y,z FOV ASPECT: a player's view instead, in blocks from the north-west bottom corner; several views separated by ';' (also in LOOK and FOV) give out_0.png ...
       BOX=x0,x1,z0,z1 draws only this part of a large grid, which saves memory
"""
import bpy, sys, os, math, glob, numpy as np
from mathutils import Vector
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import facade as fc
grid=np.load(sys.argv[1]); BOX=[int(v) for v in os.environ.get('BOX','0,99999,0,99999').split(',')]; grid=grid[BOX[0]:BOX[1],:,BOX[2]:BOX[3]]; out=sys.argv[2]; angles=[float(a) for a in sys.argv[3:]] or [215.0]; env=os.environ.get; TEX=env('TEX','textures')
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
grid=np.pad(grid,((2,2),(0,3),(2,2))); X,Y,Z=grid.shape                          # room for light around the building
EDGE=[k for k in fc.KEYS if fc.B[k][2]=='pane']; name=np.array(['air']+[fc.B[k][0] for k in fc.KEYS]+[fc.B[k][0]+'_edge' for k in EDGE]); edge_of=np.array([len(fc.KEYS)+EDGE.index(k) if k in EDGE else 0 for k in fc.KEYS]); GLOW=('end_rod','light_block_15','sea_lantern','glowstone','lantern','ochre_froglight'); shape=np.array(['air']+[fc.B[k][2] for k in fc.KEYS]); S=shape[grid]
clear=np.array([n.endswith('leaves') or n.endswith('grate') for n in name])[grid]
glass=(S=='glass')|clear; cube=(S=='cube')&~clear
# ---- light: open sky 15, one less per block sideways or down; lamps the same
opq=cube
def flood(L):
    for _ in range(15):
        P=np.pad(L,1); M=np.maximum.reduce([P[2:,1:-1,1:-1],P[:-2,1:-1,1:-1],P[1:-1,2:,1:-1],P[1:-1,:-2,1:-1],P[1:-1,1:-1,2:],P[1:-1,1:-1,:-2]])-1
        L=np.where(opq,L,np.maximum(L,M))
    return L
sky=np.where((np.cumsum(opq[:,::-1],1)[:,::-1]==0),15,0); sky=flood(sky)
lampv=np.isin(name[grid],GLOW); blk=np.where(lampv,15,0); blk=flood(blk)
lev=np.maximum(np.where(opq,0,sky),blk)/15.; BR=lev/(4-3*lev)*.93+.07; BR=1-(1-BR)**1.7           # the game's light curve with default gamma
BR=np.pad(np.where(opq&~lampv,-1,BR),1,constant_values=1.); BR[:,0]=-1               # -1 = opaque; the ground counts as opaque
D=[((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)],.6),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)],.6),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)],1.),
   ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)],.5),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)],.8),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)],.8)]
quads=[];mats=[];cols=[];uvs=[]
def uvof(d,p):                                                                 # local block coordinates -> texture coordinates
    x,y,z=p[...,0],p[...,1],p[...,2]
    if d[0]: return np.stack([z if d[0]<0 else 1-z,y],-1)
    if d[2]: return np.stack([x if d[2]>0 else 1-x,y],-1)
    return np.stack([x,1-z],-1)
def emit(idx,d,q,shade,m,lo=(0,0,0),hi=(1,1,1),smooth=False):
    if not len(idx): return
    lo,hi=np.array(lo,float),np.array(hi,float); c=np.array(q,float); loc=lo+(hi-lo)*c
    quads.append(idx[:,None,:]+loc[None]); mats.append(m); uvs.append(np.broadcast_to(uvof(d,loc)[None],(len(idx),4,2)))
    if not smooth: v=np.maximum(BR[tuple((idx+1).T)],.0)[:,None]*np.ones((1,4))
    else:                                                                       # average of the four cells that touch the corner
        f=idx+1+np.array(d); ax=[a for a in range(3) if not d[a]]; v=[]; fr=BR[tuple(f.T)]; fr=np.where(fr<0,.07,fr)
        for corner in c:
            o1,o2=np.zeros(3,int),np.zeros(3,int); o1[ax[0]]=1 if corner[ax[0]] else -1; o2[ax[1]]=1 if corner[ax[1]] else -1
            t=[BR[tuple(np.clip(f+o,0,np.array(BR.shape)-1).T)] for o in (o1,o2,o1+o2)]
            v.append((fr+sum(np.where(k<0,fr,k) for k in t))/4*(1+sum(np.where(k<0,.2,1.) for k in t))/4)
        v=np.stack(v,1)
    lm=np.where(np.isin(name[m+1],GLOW),1.,0.)[:,None]; cols.append(np.maximum(v*shade,lm))
Pi=np.pad(grid,1); Pc=np.pad(cube,1); Pc[:,0]=True; sh=lambda P,d: P[1+d[0]:1+d[0]+X,1+d[1]:1+d[1]+Y,1+d[2]:1+d[2]+Z]
for d,q,s in D:
    show=(cube|glass)&~sh(Pc,d)&~(glass&(sh(Pi,d)==grid))
    for m,e in ((show&~glass,0),(show&glass,.004)):                             # glass faces a hair inside their block: two panes that touch would share one plane, and the ray would skip the second
        emit(np.argwhere(m),d,q,s,grid[m]-1,[e*(v<0) for v in d],[1-e*(v>0) for v in d],smooth=True)
def boxes(idx,lo,hi,m):
    for d,q,s in D: emit(idx,d,q,s,m,np.array(lo)/16,np.array(hi)/16)
STAIR=[(8,0,0,16,8,16),(0,0,0,8,8,16),(0,0,8,16,8,16),(0,0,0,16,8,8)]
SH={'carpet':[(0,0,0,16,1,16)],'slab_bottom':[(0,0,0,16,8,16)],'slab_top':[(0,8,0,16,16,16)],'lantern':[(5,1,5,11,8,11),(7,8,7,9,16,9)],'post':[(4,0,4,12,16,12)],'fence':[(6,0,6,10,16,10)],'plate':[(.1,.1,.1,15.9,3,15.9)],'plate_top':[(.1,13,.1,15.9,15.9,15.9)]}
SH['rod']=[(7,0,7,9,16,9)]; _g=[(0,5,7,2,16,9),(14,5,7,16,16,9),(6,6,7,10,15,9),(2,6,7,6,9,9),(2,12,7,6,15,9),(10,6,7,14,9,9),(10,12,7,14,15,9)]; SH.update(gate_x=_g,gate_z=[(b[2],b[1],b[0],b[5],b[4],b[3]) for b in _g])      # fence gates, closed
SH.update(hatch_e=[(.1,.1,.1,3,15.9,15.9)],hatch_w=[(13,.1,.1,15.9,15.9,15.9)],hatch_s=[(.1,.1,.1,15.9,15.9,3)],hatch_n=[(.1,.1,13,15.9,15.9,15.9)])
_t=lambda b,d: b if d=='s' else (16-b[5],b[1],b[0],16-b[2],b[4],b[3]) if d=='w' else (b[2],b[1],b[0],b[5],b[4],b[3])      # turn boxes that hang on a wall in the north
for d in 'swe':
    SH['lever_'+d]=[_t(b,d) for b in [(5,4,0,11,12,3)]+[(7,8+i*1.6,2.5+i*1.6,9,10.4+i*1.6,4.6+i*1.6) for i in range(5)]]; SH['lever_low_'+d]=[_t(b,d) for b in [(5,4,0,11,12,3)]+[(7,5.6-i*1.6,2.5+i*1.6,9,8-i*1.6,4.6+i*1.6) for i in range(4)]]; SH['knob_'+d]=[_t((5,6,0,11,10,2),d)]
SH['finial']=[(7,0,7,9,12,9),(6,12,6,10,16,10)]
for i in range(4): SH[f'ustair{i}']=[(0,8,0,16,16,16),STAIR[i]]; SH[f'stair{i}']=[(0,0,0,16,8,16),tuple(v+(8 if j in(1,4) else 0) for j,v in enumerate(STAIR[i]))]
for d in fc.SIDES: SH['nook_'+d]=[(4,0,4,12,16,12)]+[{'e':(12,0,5,16,16,11),'w':(0,0,5,4,16,11),'n':(5,0,0,11,16,4),'s':(5,0,12,11,16,16)}[c] for c in d]
for k,bs in SH.items():
    m=S==k; idx=np.argwhere(m)
    for b in bs: boxes(idx,b[:3],b[3:],grid[m]-1)
pn=S=='pane'; full=cube|(S=='glass'); Pp=np.pad(pn|full,1)
if pn.any():                                                                    # panes: two flat sheets, joined to their neighbours
    con={d:pn&sh(Pp,d) for d in ((1,0,0),(-1,0,0),(0,0,1),(0,0,-1))}; e=.03/16                # e: a hair short, or the end face would hide the block behind it
    QU={d:(q,s) for d,q,s in D}
    def face(m,d,lo,hi,rim): emit(np.argwhere(m),d,*QU[d],edge_of[grid[m]-1] if rim else grid[m]-1,np.array(lo)/16,np.array(hi)/16)
    for d in ((0,1,0),(0,-1,0)): face(pn&(sh(np.pad(grid,1),d)!=grid),d,(7,0,7),(9,16,9),True)
    for d,c in con.items():
        lo=[7,0,7]; hi=[9,16,9]; a=0 if d[0] else 2
        face(pn&~c,d,lo,hi,True)                                               # free end of the pane: the narrow rim
        if d[a]>0: lo[a],hi[a]=9,15.97
        else: lo[a],hi[a]=.03,7
        for s_ in (1,-1): v=[0,0,0]; v[2-a]=s_; face(c,tuple(v),lo,hi,False)  # the two flat sides
        for s_ in (1,-1): face(c&(sh(np.pad(grid,1),(0,s_,0))!=grid),(0,s_,0),lo,hi,True)
fn=S=='fence'; Pf=np.pad(fn|full,1)                                              # fence rails reach solid blocks and glass blocks, not panes or trapdoors
for d,b in (((1,0,0),(10,0,7,16,0,9)),((-1,0,0),(0,0,7,6,0,9)),((0,0,1),(7,0,10,9,0,16)),((0,0,-1),(7,0,0,9,0,6))):
    m=fn&sh(Pf,d)
    for y0,y1 in ((6,9),(12,15)): boxes(np.argwhere(m),(b[0],y0,b[2]),(b[3],y1,b[5]),grid[m]-1)
for ax in range(3):                                                              # chains: two crossed strips 3 px wide, with the holes of the real texture
    m=S=='chain_'+'xyz'[ax]; idx=np.argwhere(m); o1,o2=[a for a in range(3) if a!=ax]
    for u0,(p1,p2) in ((0,(1,1)),(0,(1,-1))):
        q=np.full((4,3),.5); h=1.06/16
        for i,(s_,t_) in enumerate(((-1,0),(1,0),(1,1),(-1,1))): q[i,ax]=t_; q[i,o1]+=s_*p1*h; q[i,o2]+=s_*p2*h
        for w_ in ((0,1,2,3),(3,2,1,0)):
            if len(idx): nv=np.cross(q[w_[1]]-q[w_[0]],q[w_[2]]-q[w_[0]]); quads.append(idx[:,None,:]+q[list(w_)][None]+nv/np.linalg.norm(nv)*.004); mats.append(grid[m]-1); uvs.append(np.broadcast_to(np.array([(u0/16,0),((u0+3)/16,0),((u0+3)/16,1),(u0/16,1)])[list(w_)][None],(len(idx),4,2))); cols.append(np.repeat(np.maximum(BR[tuple((idx+1).T)],0)[:,None]*.9,4,1))
m=S=='sprig'; idx=np.argwhere(m)                                                 # plants: two crossed sheets
for q in ([(.05,0,.05),(.95,0,.95),(.95,1,.95),(.05,1,.05)],[(.05,0,.95),(.95,0,.05),(.95,1,.05),(.05,1,.95)]):
    if len(idx): quads.append(idx[:,None,:]+np.array(q)[None]); mats.append(grid[m]-1); uvs.append(np.broadcast_to(np.array([(0,0),(1,0),(1,1),(0,1)],float)[None],(len(idx),4,2))); cols.append(np.repeat(np.maximum(BR[tuple((idx+1).T)],0)[:,None],4,1))
Q=np.concatenate(quads); M=np.concatenate(mats); V=Q.reshape(-1,3); F=np.arange(len(V)); C=np.concatenate(cols).ravel(); U=np.concatenate(uvs).reshape(-1,2); print('quads',len(Q))
me=bpy.data.meshes.new('vox'); me.vertices.add(len(V)); me.vertices.foreach_set('co',np.stack([V[:,0],-V[:,2],V[:,1]],1).ravel())
me.loops.add(len(F)); me.loops.foreach_set('vertex_index',F); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start',np.arange(0,len(F),4)); me.polygons.foreach_set('loop_total',np.full(len(Q),4))
me.uv_layers.new(name='uv').data.foreach_set('uv',U.ravel())
me.color_attributes.new('lit','FLOAT_COLOR','CORNER').data.foreach_set('color',np.repeat(C[:,None],4,1).ravel())
TINT={'oak_leaves':(119,171,47),'dark_oak_leaves':(119,171,47),'jungle_leaves':(119,171,47),'mangrove_leaves':(146,193,71),'short_grass':(145,189,89),'fern':(145,189,89),'grass_block':(255,)*3,'water':(68,175,245)}   # plains
def texture(n):
    f=glob.glob(f'{TEX}/{n}.png')+glob.glob(f'{TEX}/{n}.tga')
    a=np.asarray(Image.open(f[0]).convert('RGBA')).astype(np.float32)/255 if f else np.ones((16,16,4),np.float32)*np.array([*[v/255 for v in next(b[3] for b in fc.B.values() if b[0]==n.removesuffix('_edge'))],1],np.float32)
    if n=='lever': a=np.ones((16,16,4),np.float32)*np.array([.47,.40,.31,1],np.float32)
    if n=='end_rod': a=np.ones((16,16,4),np.float32)*np.array([.93,.91,.86,1],np.float32)      # its picture is an unfolded rod
    a=a[:a.shape[1]].copy(); a[...,:3]*=np.array(TINT.get(n,(255,)*3))/255
    if n.endswith('leaves') or n in TINT: a[...,3]=1. if n in('grass_block','water') else a[...,3]>.5
    im=bpy.data.images.new(n,a.shape[1],a.shape[0],alpha=True,float_buffer=True); im.colorspace_settings.name='Non-Color'; im.alpha_mode='CHANNEL_PACKED'; im.pixels.foreach_set(a[::-1].ravel()); im.update(); return im
def material(n,scale=None):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    t=N('ShaderNodeTexImage'); t.image=texture(n); t.interpolation='Closest' if not scale else 'Linear'; o=N('ShaderNodeOutputMaterial'); e=N('ShaderNodeEmission'); tr=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader')
    if scale: g=N('ShaderNodeNewGeometry'); L(g.outputs['Position'],t.inputs['Vector']); L(t.outputs['Color'],e.inputs['Color'])
    else:
        a=N('ShaderNodeVertexColor'); a.layer_name='lit'; mu=N('ShaderNodeVectorMath'); mu.operation='MULTIPLY'; L(t.outputs['Color'],mu.inputs[0]); L(a.outputs['Color'],mu.inputs[1]); L(mu.outputs[0],e.inputs['Color'])
    if n.endswith(('coral','leaves','fern','short_grass','daisy','allium')): L(t.outputs['Alpha'],mx.inputs[0])
    else:                                                                       # only faces that look at the camera are drawn
        g2=N('ShaderNodeNewGeometry'); k=N('ShaderNodeMath'); k.operation='SUBTRACT'; k.inputs[0].default_value=1; L(g2.outputs['Backfacing'],k.inputs[1]); k2=N('ShaderNodeMath'); k2.operation='MULTIPLY'; L(k.outputs[0],k2.inputs[0]); L(t.outputs['Alpha'],k2.inputs[1]); L(k2.outputs[0],mx.inputs[0])
    L(tr.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); L(mx.outputs[0],o.inputs['Surface']); return m
for k in fc.KEYS: me.materials.append(bpy.data.materials.get(fc.B[k][0]) or material(fc.B[k][0]))
for k in EDGE: me.materials.append(material(fc.B[k][0]+'_edge'))
me.polygons.foreach_set('material_index',M.astype(np.int32)); me.update(); sc.collection.objects.link(bpy.data.objects.new('vox',me))
# ---- sky and a flat grass world that fades into the horizon
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; tc=nt.nodes.new('ShaderNodeTexCoord'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); cr=nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'],sp.inputs[0]); nt.links.new(sp.outputs[2],cr.inputs[0]); nt.links.new(cr.outputs[0],nt.nodes['Background'].inputs[0])
cr.color_ramp.elements[0].position=.10; cr.color_ramp.elements[0].color=(.66,.82,1,1); cr.color_ramp.elements[1].position=.42; cr.color_ramp.elements[1].color=(.50,.67,1,1)
bpy.ops.mesh.primitive_plane_add(size=6000,location=(X/2,-Z/2,0)); g=bpy.context.object; gm=material('grass_block',1); g.data.materials.append(gm); nt=gm.node_tree
em=next(n for n in nt.nodes if n.type=='EMISSION'); src=em.inputs['Color'].links[0].from_socket; cd=nt.nodes.new('ShaderNodeCameraData'); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=380; mr.inputs[2].default_value=760
mc=nt.nodes.new('ShaderNodeMix'); mc.data_type='RGBA'; nt.links.new(cd.outputs['View Distance'],mr.inputs[0]); nt.links.new(mr.outputs[0],mc.inputs[0]); nt.links.new(src,mc.inputs[6]); mc.inputs[7].default_value=(.66,.82,1,1); nt.links.new(mc.outputs[2],em.inputs['Color'])
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.clip_end=5000
sc.render.engine='CYCLES'; sc.cycles.samples=int(env('SAMPLES',16)); sc.cycles.device='CPU'; sc.cycles.transparent_max_bounces=64; sc.cycles.min_transparent_bounces=64; sc.cycles.max_bounces=0; sc.cycles.use_denoising=False; sc.cycles.use_adaptive_sampling=False; sc.cycles.pixel_filter_type='BOX'
sc.view_settings.view_transform='Raw'; sc.view_settings.look='None'; sc.view_settings.exposure=0; sc.view_settings.gamma=1
R=int(env('RES',1100)); vec=lambda s: [float(v) for v in s.split(',')]; P3=lambda v: Vector((v[0]-BOX[0]+2,-(v[2]-BOX[2])-2,v[1]))
if env('CAM'):
    sc.render.resolution_x=R; sc.render.resolution_y=int(R/float(env('ASPECT','1.432'))); cam.data.sensor_fit='VERTICAL'; cs,ls,fs=(env(k,d).split(';') for k,d in (('CAM',''),('LOOK',''),('FOV','70')))
    for i,c in enumerate(cs):
        cam.data.angle=math.radians(float(fs[i%len(fs)])); cam.location=P3(vec(c)); cam.rotation_euler=(P3(vec(ls[i]))-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=out if len(cs)==1 else out.replace('.png',f'_{i}.png'); bpy.ops.render.render(write_still=True)
    sys.exit()
sc.render.resolution_x=R; sc.render.resolution_y=int(R*1.3); cam.data.lens=45
ctr=Vector((X/2,-Z/2,Y*float(env('CY',0.48)))); size=Vector((X,Z,Y)).length
for i,a in enumerate(angles):
    a=math.radians(a); el=math.radians(float(env('ELEV',8)))
    cam.location=ctr+Vector((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)))*size*float(env('DIST',1.55))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=out.replace('.png',f'_{i}.png'); bpy.ops.render.render(write_still=True)
