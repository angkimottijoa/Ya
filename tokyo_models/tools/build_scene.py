"""Build an enhanced Blender scene from extracted PLATEAU data.
usage: build2.py main_dir out.blend preview.png [ctx_dir] [--res N] [--samples N] [--views N]"""
import bpy, bmesh, json, sys, os, math
import numpy as np, mapbox_earcut as earcut
from mathutils import Vector
args=[a for a in sys.argv[1:] if not a.startswith('--')]
opt={sys.argv[i][2:]:sys.argv[i+1] for i in range(len(sys.argv)) if sys.argv[i].startswith('--')}
args=[a for a in args if a not in opt.values()]
src, blend, png = args[:3]; ctx = args[3] if len(args)>3 else None
RES=int(opt.get('res',1600)); SAMPLES=int(opt.get('samples',96)); VIEWS=int(opt.get('views',2))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
mats={}
def mat(texdir, tex, kind):
    key=(tex or 'plain_'+kind)
    if key in mats: return mats[key]
    m=bpy.data.materials.new(key[:60]); m.use_nodes=True
    nt=m.node_tree; N=nt.nodes; L=nt.links; bsdf=N['Principled BSDF']
    wall = kind in ('WallSurface','Installation') and not key.startswith('Roof')
    p=texdir+'/tex/'+tex if tex else None
    bev=N.new('ShaderNodeBevel'); bev.samples=4; bev.inputs['Radius'].default_value=0.12
    if p and os.path.exists(p):
        img=N.new('ShaderNodeTexImage'); img.image=bpy.data.images.load(p, check_existing=True)
        hsv=N.new('ShaderNodeHueSaturation'); hsv.inputs['Saturation'].default_value=0.95; hsv.inputs['Value'].default_value=1.0
        L.new(img.outputs['Color'], hsv.inputs['Color'])
        con=N.new('ShaderNodeBrightContrast'); con.inputs['Contrast'].default_value=0.12
        L.new(hsv.outputs['Color'], con.inputs['Color']); L.new(con.outputs['Color'], bsdf.inputs['Base Color'])
        bw=N.new('ShaderNodeRGBToBW'); L.new(img.outputs['Color'], bw.inputs['Color'])
        ramp=N.new('ShaderNodeMapRange')
        ramp.inputs['From Min'].default_value=0.12; ramp.inputs['From Max'].default_value=0.6
        if wall:   # dark pixels = glazing -> glossy, bright pixels = frames/panels -> matte
            ramp.inputs['To Min'].default_value=0.06; ramp.inputs['To Max'].default_value=0.55
        else:
            ramp.inputs['To Min'].default_value=0.55; ramp.inputs['To Max'].default_value=0.9
        L.new(bw.outputs['Val'], ramp.inputs['Value']); L.new(ramp.outputs['Result'], bsdf.inputs['Roughness'])
        bump=N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value=0.35 if wall else 0.6
        bump.inputs['Distance'].default_value=0.08
        L.new(bw.outputs['Val'], bump.inputs['Height']); L.new(bev.outputs['Normal'], bump.inputs['Normal'])
        L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
        if wall:
            bsdf.inputs['Specular IOR Level'].default_value=0.7
            inv=N.new('ShaderNodeMapRange'); inv.inputs['From Min'].default_value=0.15; inv.inputs['From Max'].default_value=0.5
            inv.inputs['To Min'].default_value=0.35; inv.inputs['To Max'].default_value=0.0
            L.new(bw.outputs['Val'], inv.inputs['Value']); L.new(inv.outputs['Result'], bsdf.inputs['Coat Weight'])
            bsdf.inputs['Coat Roughness'].default_value=0.03
    else:
        bsdf.inputs['Base Color'].default_value=(0.42,0.43,0.45,1); bsdf.inputs['Roughness'].default_value=0.7
        L.new(bev.outputs['Normal'], bsdf.inputs['Normal'])
    mats[key]=m; return m
def tri_holes(rings):
    pts=np.array([p for r in rings for p in r['pts']])
    o=np.array(rings[0]['pts']); nn=np.zeros(3)
    for i in range(len(o)):
        a,b=o[i],o[(i+1)%len(o)]; nn+= [(a[1]-b[1])*(a[2]+b[2]),(a[2]-b[2])*(a[0]+b[0]),(a[0]-b[0])*(a[1]+b[1])]
    nn/= (np.linalg.norm(nn) or 1)
    u=np.cross(nn,[0,0,1])
    if np.linalg.norm(u)<1e-6: u=np.array([1.0,0,0])
    u/=np.linalg.norm(u); v=np.cross(nn,u)
    p2=np.stack([pts@u, pts@v],1)
    ends=np.cumsum([len(r['pts']) for r in rings]).astype(np.uint32)
    return earcut.triangulate_float64(p2, ends).reshape(-1,3)
def load(d_dir, colname, origin, skip=()):
    d=json.load(open(d_dir+'/mesh.json'))
    # shift so that every dataset shares the main scene origin
    a=6378137.0; e2=0.00669438002290; s=math.sin(math.radians(d['lat0']))
    Nn=a/math.sqrt(1-e2*s*s); M=a*(1-e2)/(1-e2*s*s)**1.5
    dx=(d['lon0']-origin[1])*math.radians(1)*Nn*math.cos(math.radians(d['lat0'])); dy=(d['lat0']-origin[0])*math.radians(1)*M
    col=bpy.data.collections.new(colname); scene.collection.children.link(col)
    for b in d['buildings']:
        if b['id'] in skip: continue
        zb=min(p[2] for pl in b['polys'] for r in pl['rings'] for p in r['pts'])  # drop each building onto z=0
        bm=bmesh.new(); uvl=bm.loops.layers.uv.new('UVMap'); mlist=[]
        for pl in b['polys']:
            if pl['kind']=='GroundSurface': continue
            rings=pl['rings']
            if any(len(r['pts'])<3 for r in rings): continue
            m=mat(d_dir, pl.get('tex'), pl['kind'])
            if m not in mlist: mlist.append(m)
            allp=[p for r in rings for p in r['pts']]
            alluv=[q for r in rings for q in (r.get('uv') or [[0,0]]*len(r['pts']))]
            if len(alluv)!=len(allp): alluv=[[0,0]]*len(allp)
            vs=[bm.verts.new((p[0]+dx,p[1]+dy,p[2]-zb)) for p in allp]
            faces=[list(range(len(allp)))] if len(rings)==1 else tri_holes(rings).tolist()
            for f in faces:
                try: face=bm.faces.new([vs[i] for i in f])
                except ValueError: continue
                face.material_index=mlist.index(m)
                for lp,i in zip(face.loops,f): lp[uvl].uv=alluv[i]
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.001)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me=bpy.data.meshes.new(b['id']); bm.to_mesh(me); bm.free()
        for m in mlist: me.materials.append(m)
        ob=bpy.data.objects.new(b.get('name') or b['id'], me); col.objects.link(ob)
        ob['plateau_id']=b['id']; ob['height_m']=b['height']; ob['storeys']=b.get('storeys') or ''
    return col, d
main, d = load(src, 'Buildings', None.__class__ and json.load(open(src+'/mesh.json')) and (json.load(open(src+'/mesh.json'))['lat0'], json.load(open(src+'/mesh.json'))['lon0']))
origin=(d['lat0'], d['lon0'])
if opt.get('detail')=='kabukicho':
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import detail; detail.apply(main.objects[0], main)
if ctx: load(ctx, 'Context', origin, skip={b['id'] for b in d['buildings']})
print('main objects',len(main.objects),'faces',sum(len(o.data.polygons) for o in main.objects))
mn=Vector((1e9,)*3); mx=Vector((-1e9,)*3)
for o in main.objects:
    for c in o.bound_box:
        for i in range(3): mn[i]=min(mn[i],c[i]); mx[i]=max(mx[i],c[i])
ctr=(mn+mx)/2; size=(mx-mn).length; tall=(mx.z-mn.z)>size*0.5
# --- world: physical sky with afternoon sun
w=bpy.data.worlds.new('Sky'); scene.world=w; w.use_nodes=True
nt=w.node_tree; sky=nt.nodes.new('ShaderNodeTexSky')
for k,v in (('sun_elevation',math.radians(38)),('sun_rotation',math.radians(215)),('sun_size',math.radians(1.2))):
    try: setattr(sky,k,v)
    except Exception as e: print('sky',k,e)
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value=float(opt.get('sky',0.1))
# --- ground: asphalt with subtle variation
bpy.ops.mesh.primitive_plane_add(size=40000, location=(ctr.x,ctr.y,-0.02)); g=bpy.context.object; g.name='Ground'
gm=bpy.data.materials.new('Asphalt'); gm.use_nodes=True; gn=gm.node_tree; gb=gn.nodes['Principled BSDF']
tc=gn.nodes.new('ShaderNodeTexCoord'); nz=gn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=0.05; nz.inputs['Detail'].default_value=8
nf=gn.nodes.new('ShaderNodeTexNoise'); nf.inputs['Scale'].default_value=6; nf.inputs['Detail'].default_value=4
gn.links.new(tc.outputs['Object'], nz.inputs['Vector']); gn.links.new(tc.outputs['Object'], nf.inputs['Vector'])
mr=gn.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=0.10; mr.inputs['To Max'].default_value=0.16
gn.links.new(nz.outputs['Fac'], mr.inputs['Value'])
comb=gn.nodes.new('ShaderNodeCombineColor'); 
for i in range(3): gn.links.new(mr.outputs['Result'], comb.inputs[i])
gn.links.new(comb.outputs[0], gb.inputs['Base Color']); gb.inputs['Roughness'].default_value=0.85
bp=gn.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=0.2; gn.links.new(nf.outputs['Fac'], bp.inputs['Height']); gn.links.new(bp.outputs['Normal'], gb.inputs['Normal'])
g.data.materials.append(gm)
cam=bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); scene.collection.objects.link(cam); scene.camera=cam
cam.data.lens=40; cam.data.clip_end=30000
scene.render.engine='CYCLES'; scene.cycles.samples=SAMPLES; scene.cycles.device='CPU'
try: scene.cycles.use_denoising=True
except Exception: pass
scene.render.resolution_x=RES; scene.render.resolution_y=int(RES*1.25) if tall else int(RES*0.62)
try: scene.view_settings.view_transform='AgX'; scene.view_settings.look='AgX - Medium High Contrast'
except Exception as e: print('view',e)
scene.view_settings.exposure=float(opt.get('exposure',0.0))
def aim(i):
    ang=math.radians(float(opt.get('angle',150))+ i*65); elev=math.radians(float(opt.get('elev', 12 if tall else 32)))
    dist=size*(1.75 if tall else 1.05)
    cam.location=ctr+Vector((math.cos(ang)*math.cos(elev), math.sin(ang)*math.cos(elev), math.sin(elev)))*dist
    tgt=ctr if tall else Vector((ctr.x,ctr.y,mn.z+(mx.z-mn.z)*0.25))
    cam.rotation_euler=(tgt-cam.location).to_track_quat('-Z','Y').to_euler()
aim(0)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
for i in range(VIEWS):
    aim(i); scene.render.filepath=png.replace('.png',f'_{i}.png'); bpy.ops.render.render(write_still=True)
