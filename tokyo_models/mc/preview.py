"""Render a voxel grid (*_blocks.npy from facade.py) with Blender/Cycles. usage: preview.py grid.npy out.png [angle_deg ...]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import facade as fc
grid=np.load(sys.argv[1]); out=sys.argv[2]; angles=[float(a) for a in sys.argv[3:]] or [215.0]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
X,Y,Z=grid.shape
shape=np.array(['air']+[fc.B[k][2] for k in fc.KEYS]); S=shape[grid]
glass=S=='glass'; cube=S=='cube'
Pc=np.pad(cube,1); Pg=np.pad(glass,1); full=Pc|Pg
D=[((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),
   ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)])]
quads=[];mats=[]
sh=lambda P,d: P[1+d[0]:1+d[0]+X,1+d[1]:1+d[1]+Y,1+d[2]:1+d[2]+Z]
for d,q in D:
    show=(cube&~sh(Pc,d))|(glass&~sh(full,d)); idx=np.argwhere(show)
    quads.append(np.stack([idx+np.array(p) for p in q],1).astype(float)); mats.append(grid[show]-1)
def boxes(idx,lo,hi,m):
    lo=np.array(lo)/16;hi=np.array(hi)/16
    for d,q in D: quads.append(np.stack([idx+lo+(hi-lo)*np.array(p) for p in q],1)); mats.append(m)
SPR=[(3,0,7,13,11,9),(7,0,3,9,11,13)]
STAIR=[(8,0,0,16,8,16),(0,0,0,8,8,16),(0,0,8,16,8,16),(0,0,0,16,8,8)]
SH={'sprig':SPR,'carpet':[(0,0,0,16,1,16)],'lantern':[(5,1,5,11,8,11),(7,8,7,9,16,9)],'post':[(4,0,4,12,16,12)],'fence':[(6,0,6,10,16,10)],'plate':[(0,0,0,16,3,16)],'plate_top':[(0,13,0,16,16,16)],'chain_x':[(0,6.5,6.5,16,9.5,9.5)],'chain_y':[(6.5,0,6.5,9.5,16,9.5)],'chain_z':[(6.5,6.5,0,9.5,9.5,16)]}
for i in range(4): SH[f'ustair{i}']=[(0,8,0,16,16,16),STAIR[i]]; SH[f'stair{i}']=[(0,0,0,16,8,16),tuple(v+(8 if j in(1,4) else 0) for j,v in enumerate(STAIR[i]))]
for k,bs in SH.items():
    m=S==k; idx=np.argwhere(m)
    for b in bs: boxes(idx,b[:3],b[3:],grid[m]-1)
pn=S=='pane'; Pp=np.pad(pn|full[1:-1,1:-1,1:-1],1); boxes(np.argwhere(pn),(7,0,7),(9,16,9),grid[pn]-1)      # panes / bars join their neighbours
for d,b in (((1,0,0),(9,0,7,16,16,9)),((-1,0,0),(0,0,7,7,16,9)),((0,0,1),(7,0,9,9,16,16)),((0,0,-1),(7,0,0,9,16,7))):
    m=pn&sh(Pp,d); boxes(np.argwhere(m),b[:3],b[3:],grid[m]-1)
fn=S=='fence'; Pf=np.pad(fn|full[1:-1,1:-1,1:-1],1)                                                          # fence rails
for d,b in (((1,0,0),(10,0,7,16,0,9)),((-1,0,0),(0,0,7,6,0,9)),((0,0,1),(7,0,10,9,0,16)),((0,0,-1),(7,0,0,9,0,6))):
    m=fn&sh(Pf,d)
    for y0,y1 in ((6,9),(12,15)): boxes(np.argwhere(m),(b[0],y0,b[2]),(b[3],y1,b[5]),grid[m]-1)
Q=np.concatenate(quads); M=np.concatenate(mats); V=Q.reshape(-1,3); F=np.arange(len(V)).reshape(-1,4)
Vb=np.stack([V[:,0],-V[:,2],V[:,1]],1)
me=bpy.data.meshes.new('vox'); me.vertices.add(len(Vb)); me.vertices.foreach_set('co',Vb.ravel())
me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F))
me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.polygons.foreach_set('loop_total',np.full(len(F),4))
for n in fc.KEYS:
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; c=[v/255 for v in fc.B[n][3]]
    b.inputs['Base Color'].default_value=(*[x**2.2 for x in c],1); b.inputs['Roughness'].default_value=0.75
    if 'glass' in n or 'pane' in n or 'grate' in n: b.inputs['Roughness'].default_value=0.04; b.inputs['Alpha'].default_value=0.42
    if 'leaves' in n or n in('moss_block','grass_block','leaves','flowers','tuft','fern'):          # 16px mottling like the real textures
        nt=m.node_tree; N=nt.nodes; geo=N.new('ShaderNodeNewGeometry'); sn=N.new('ShaderNodeVectorMath'); sn.operation='SNAP'; sn.inputs[1].default_value=(.125,)*3
        of=N.new('ShaderNodeVectorMath'); of.inputs[1].default_value=(.0131,.0137,.0129); wn=N.new('ShaderNodeTexWhiteNoise'); mp=N.new('ShaderNodeHueSaturation'); mr=N.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.45; mr.inputs[4].default_value=1.35
        mp.inputs['Color'].default_value=b.inputs['Base Color'].default_value; L=nt.links.new
        L(geo.outputs['Position'],of.inputs[0]); L(of.outputs[0],sn.inputs[0]); L(sn.outputs[0],wn.inputs[0]); L(wn.outputs['Value'],mr.inputs[0]); L(mr.outputs[0],mp.inputs['Value']); L(mp.outputs[0],b.inputs['Base Color'])
    if n=='bars': b.inputs['Alpha'].default_value=0.55      # grille texture is mostly holes
    if n=='clear_pane': b.inputs['Alpha'].default_value=.16
    if n=='glowstone': b.inputs['Emission Color'].default_value=(1,.75,.35,1); b.inputs['Emission Strength'].default_value=1.5
    if n=='sea_lantern': b.inputs['Emission Color'].default_value=(0.8,1,0.95,1); b.inputs['Emission Strength'].default_value=1
    me.materials.append(m)
me.polygons.foreach_set('material_index',M.astype(np.int32)); me.update(); me.validate()
ob=bpy.data.objects.new('vox',me); sc.collection.objects.link(ob)
w=bpy.data.worlds.new('W'); sc.world=w; w.use_nodes=True; nt=w.node_tree; sky=nt.nodes.new('ShaderNodeTexSky')
for k,v in (('sun_elevation',math.radians(40)),('sun_rotation',math.radians(float(os.environ.get('SUN',215))))):
    try: setattr(sky,k,v)
    except Exception: pass
nt.links.new(sky.outputs[0],nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value=0.1
bpy.ops.mesh.primitive_plane_add(size=5000,location=(X/2,-Z/2,0)); g=bpy.context.object
gm=bpy.data.materials.new('g'); gm.use_nodes=True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.35,0.36,0.37,1); g.data.materials.append(gm)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; cam.data.lens=45; cam.data.clip_end=5000
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SAMPLES',48)); sc.cycles.device='CPU'; sc.cycles.transparent_max_bounces=12
R=int(os.environ.get('RES',1100)); sc.render.resolution_x=R; sc.render.resolution_y=int(R*1.3)
sc.view_settings.exposure=float(os.environ.get('EXP',-0.7))
ctr=Vector((X/2,-Z/2,Y*float(os.environ.get('CY',0.48)))); size=Vector((X,Z,Y)).length
for i,a in enumerate(angles):
    a=math.radians(a); el=math.radians(float(os.environ.get('ELEV',8)))
    cam.location=ctr+Vector((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)))*size*float(os.environ.get('DIST',1.55))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=out.replace('.png',f'_{i}.png'); bpy.ops.render.render(write_still=True)
