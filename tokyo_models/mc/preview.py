"""Render a voxel grid (from voxelize.py) with Blender/Cycles. usage: preview.py grid.npy out.png [angle_deg ...]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import voxelize as vz
grid=np.load(sys.argv[1]); out=sys.argv[2]; angles=[float(a) for a in sys.argv[3:]] or [215.0]
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
X,Y,Z=grid.shape; glass=np.isin(grid,list(vz.GLASS)); solid=grid>0; opaque=solid&~glass
P=np.pad(grid,1); Pg=np.pad(glass,1); Ps=np.pad(solid,1)
verts=[];faces=[];mats=[]
D=[((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),
   ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)])]
nv=0
for (dx,dy,dz),quad in D:
    nb_s=Ps[1+dx:1+dx+X,1+dy:1+dy+Y,1+dz:1+dz+Z]; nb_g=Pg[1+dx:1+dx+X,1+dy:1+dy+Y,1+dz:1+dz+Z]
    show=(opaque&(~nb_s|nb_g))|(glass&~nb_s)
    idx=np.argwhere(show)
    for q in quad: verts.append(idx+np.array(q))
    n=len(idx); base=nv+np.arange(n)
    faces.append(np.stack([base,base+n,base+2*n,base+3*n],1)); mats.append(grid[show]-1); nv+=4*n
V=np.concatenate(verts).astype(float); F=np.concatenate(faces); M=np.concatenate(mats)
# MC (x,y,z) -> Blender (x,-z,y)
Vb=np.stack([V[:,0],-V[:,2],V[:,1]],1)
me=bpy.data.meshes.new('vox'); me.vertices.add(len(Vb)); me.vertices.foreach_set('co',Vb.ravel())
me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F))
me.polygons.foreach_set('loop_start',np.arange(0,F.size,4)); me.polygons.foreach_set('loop_total',np.full(len(F),4))
for n in vz.NAMES:
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; c=[v/255 for v in vz.BLOCKS[n][1]]
    b.inputs['Base Color'].default_value=(*[x**2.2 for x in c],1); b.inputs['Roughness'].default_value=0.7
    if 'glass' in n:
        b.inputs['Roughness'].default_value=0.06; b.inputs['Alpha'].default_value=0.6; b.inputs['Coat Weight'].default_value=0.6
    if n=='sea_lantern': b.inputs['Emission Color'].default_value=(0.8,1,0.95,1); b.inputs['Emission Strength'].default_value=2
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
ctr=Vector((X/2,-Z/2,Y*0.48)); size=Vector((X,Z,Y)).length
for i,a in enumerate(angles):
    a=math.radians(a); el=math.radians(float(os.environ.get('ELEV',8)))
    cam.location=ctr+Vector((math.cos(a)*math.cos(el),math.sin(a)*math.cos(el),math.sin(el)))*size*float(os.environ.get('DIST',1.55))
    cam.rotation_euler=(ctr-cam.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=out.replace('.png',f'_{i}.png'); bpy.ops.render.render(write_still=True)
