"""Umeda Sky Building: refine the SketchUp model in Blender.   python build.py UmedaSky.skp out_folder
Arcs drawn with a few straight edges become real curves, corners get a small round, pictures are redrawn sharp."""
import sys,os,re,math,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,bmesh,skp,textures
from mathutils import Matrix,Vector
from mathutils.geometry import tessellate_polygon
IN=.0254; STEP=math.radians(3.75)
SRC,OUT=sys.argv[1:3]; TX=OUT+'/tex'; os.makedirs(TX,exist_ok=True); textures.write(TX)
M=skp.load(SRC); info={v['name']:v for v in M['mats'].values()}
unit=lambda v:v/np.linalg.norm(v)
def axes(n):                                                                  # the file's plane axes follow from the normal alone
    x=np.cross((0,1,0) if abs(n[0])<1/64 and abs(n[1])<1/64 else (0,0,1),n); x=unit(x); return x,np.cross(n,x)
def angle(c,ax,p):
    v=np.asarray(p)-c; v=v-ax*np.dot(v,ax); return v
class Mesh:
    def __init__(s): s.v=[]; s.f=[]; s.uv=[]; s.m=[]
    def add(s,P,UV,mat): b=len(s.v); s.v+=[tuple(p) for p in P]; s.f.append(list(range(b,b+len(P)))); s.uv+=UV; s.m.append(mat)
out=Mesh(); names=[]
def arc_of(seg,a,b,known):
    """true arc under the edge a-b: its own, or a known one in the same column (the file lost some)"""
    c=[seg] if seg else known
    for q in c:
        ce,n,r=np.array(q[:3]),np.array(q[3:6]),q[13]; va,vb=angle(ce,n,a),angle(ce,n,b); ra,rb=np.linalg.norm(va),np.linalg.norm(vb)
        if ra<1 or abs(ra-rb)>.6 or abs(np.dot(np.subtract(a,b),n))>.6: continue
        if not seg and (abs(n[2])<.9 or r<400 or not 600<ra<900): continue
        t=math.acos(np.clip(np.dot(va,vb)/ra/rb,-1,1))
        if (.06<t<math.pi/3+.6 if seg else math.radians(28)<t<math.radians(32)): return ce,n,va,vb,t
def go(ent,T,known):
    kn=ent['arcs']
    for f in ent['faces']:
        front=f['front'] in M['mats']; mt=f['front'] if front else f['back']; name=M['mats'].get(mt,{}).get('name','vUmeda_Gray')
        if name not in names: names.append(name)
        mi=names.index(name); n=np.array(f['plane'][:3]) if len(f['plane'])>=3 else np.array((0,0,1.)); n=unit(n); X,Y=axes(n)
        uv=f['uvf' if front else 'uvb']; H=np.linalg.inv(np.array(uv[0]).reshape(3,3)) if uv and len(uv[0])==9 else np.eye(3)
        xs=[float(re.search(k+r'="([\d.]+)"',info[name]['xml'])[1]) for k in ('xScale','yScale')] if name in info else (1,1)
        def g(p): q=np.array((np.dot(p,X),np.dot(p,Y),1))@H; return (q[0]/q[2]/xs[0],q[1]/q[2]/xs[1])
        L=[]; ruled=[]
        for lp,ar in zip(f['loops'],f['arcs']):
            o=[]
            for i,p in enumerate(lp):
                q=lp[(i+1)%len(lp)]; o.append(np.array(p)); a=arc_of(ar[i],p,q,kn)
                if not a: continue
                ce,ax,va,vb,t=a
                if abs(np.dot(ax,n))>.98:                                       # flat face with a round edge
                    k=max(2,round(t/STEP)); h=np.dot(np.array(p)-ce,ax)
                    o+=[ce+ax*h+(va*math.sin((1-j/k)*t)+vb*math.sin(j/k*t))/math.sin(t) for j in range(1,k)]
                else: ruled.append((t,ce,ax,va,vb))
            L.append(o)
        # triangles or one polygon
        flat=[p for o in L for p in o]
        polys=[flat] if len(L)==1 and (len(flat)==len(f['loops'][0]) or len(flat)<40) else [[flat[i] for i in t] for t in tessellate_polygon([[Vector(p) for p in o] for o in L])]
        if len(polys)>1:                                                        # keep the winding of the face
            polys=[p if np.dot(np.cross(p[1]-p[0],p[2]-p[0]),n)>=0 else p[::-1] for p in polys]
        if ruled:                                                              # facet of a cylinder or cone: cut it into slices and push them out to the true radius
            t,ce,ax,va,vb=max(ruled,key=lambda r:r[0]); k=max(2,round(t/STEP)); mid=unit(unit(va)+unit(vb)); side=unit(np.cross(ax,mid)); new=[]
            bm=bmesh.new()
            for p in polys:
                try: bm.faces.new([bm.verts.new(q) for q in p])
                except ValueError: pass
            for j in range(1,k):
                w=-t/2+j*t/k; no=side*math.cos(w)-mid*math.sin(w); bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=Vector(ce),plane_no=Vector(no),dist=1e-4)
            for q in bm.faces: 
                P=[np.array(v.co) for v in q.verts]; U=[g(p) for p in P]; R=[]
                for p in P:
                    v=angle(ce,ax,p); r=np.linalg.norm(v); w=math.atan2(np.dot(v,side),np.dot(v,mid)); R.append(p+v*(math.cos(w)/math.cos(t/2)-1) if abs(w)<=t/2+1e-3 else p)
                new.append((R,U))
            bm.free()
        else: new=[(p,[g(q) for q in p]) for p in polys]
        for P,U in new: out.add([T@Vector(p)*IN for p in P],U,mi)
    for i in ent['inst']:
        if 'Google' in i['name']: continue                                    # terrain and picture stay out
        q=i['m']; go(M['defs'][i['ref']],T@Matrix([[q[0],q[3],q[6],q[9]],[q[1],q[4],q[7],q[10]],[q[2],q[5],q[8],q[11]],[0,0,0,1]]),known)
turn=Matrix.Rotation(math.atan2(.0719,.9974),4,'Z')                            # walls run along the axes
go(M['root'],turn,[])
V=np.array(out.v); c=(V.min(0)+V.max(0))/2; V-=(c[0],c[1],V[:,2].min()); RING=turn@Vector((-132.8*IN,1688.17*IN,0)); RING=Vector((RING.x-c[0],RING.y-c[1]))

np.savez(OUT+'/mesh.npz',v=V,f=np.concatenate(out.f),n=[len(q) for q in out.f],m=[names[i] for i in out.m],uv=np.array(out.uv,dtype=float))      # for the Minecraft version

bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def material(n):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; link=t.links.new
    if n in textures.T:
        I={}
        for k in ('col','glass','height'):
            i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'{TX}/{n}_{k}.png'); I[k]=i
            if k!='col': i.image.colorspace_settings.name='Non-Color'
        link(I['col'].outputs[0],b.inputs['Base Color'])
        r=t.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.6; r.inputs['To Max'].default_value=.09; link(I['glass'].outputs[0],r.inputs[0]); link(r.outputs[0],b.inputs['Roughness'])
        q=t.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=.55; link(I['glass'].outputs[0],q.inputs[0]); link(q.outputs[0],b.inputs['Metallic'])
        u=t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value=.12; u.inputs['Strength'].default_value=.6; link(I['height'].outputs[0],u.inputs['Height']); link(u.outputs[0],b.inputs['Normal'])
    else:
        v=info.get(n); col=[int(re.search(f'color{k}="(\\d+)"',v['xml'])[1])/255 for k in ('Red','Green','Blue')] if v else [.8]*3
        if 'Gray' in n: col=[.79,.80,.79]
        b.inputs['Base Color'].default_value=[x**2.2 for x in col]+[1]; b.inputs['Roughness'].default_value=.5
    return m
me=bpy.data.meshes.new('Umeda Sky Building'); me.from_pydata(V.tolist(),[],out.f); [me.materials.append(material(n)) for n in names]; me.polygons.foreach_set('material_index',out.m)
l=me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv',np.array(out.uv,dtype=float).ravel())
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.004); bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=.004)
W=bm.edges.layers.float.new('bevel_weight_edge'); nb=0
def width(f,e):                                                               # how far the face reaches away from the edge
    a,b=e.verts[0].co,(e.verts[1].co-e.verts[0].co).normalized(); return max(((v.co-a)-b*(v.co-a).dot(b)).length for v in f.verts)
for e in bm.edges:
    if len(e.link_faces)!=2: continue
    t=e.calc_face_angle(0); e.smooth=t<math.radians(28)
    if t<math.radians(35): continue
    near=min(q.calc_length() for v in e.verts for q in v.link_edges); s=min(near*2,width(e.link_faces[0],e),width(e.link_faces[1],e),e.calc_length()*2); r=min(.45,s*.16)
    q=((e.verts[0].co+e.verts[1].co)/2); d=(q.xy-RING).length
    if 17<d<25 and q.z>160: r=min(r,.05)                                       # the ring keeps crisp edges where the bay windows cut into it
    if r>.02: e[W]=r/.45; nb+=1
for f in bm.faces: f.smooth=True
bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new(me.name,me); sc.collection.objects.link(ob)
b=ob.modifiers.new('round corners','BEVEL'); b.limit_method='WEIGHT'; b.width=.45; b.segments=3; b.use_clamp_overlap=False; b.harden_normals=True; b.miter_outer='MITER_ARC'
print('polygons',len(me.polygons),'rounded edges',nb,'size',ob.dimensions[:])
# ---- ground, sky, sun, camera
gm=bpy.data.materials.new('ground'); gm.use_nodes=True; p=gm.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.28,.29,.28,1); p.inputs['Roughness'].default_value=.9
bpy.ops.mesh.primitive_plane_add(size=3000,location=(0,0,.15)); bpy.context.object.name='ground'; bpy.context.object.data.materials.append(gm)
w=bpy.data.worlds.new('sky'); sc.world=w; w.use_nodes=True; t=w.node_tree; g=t.nodes.new('ShaderNodeValToRGB'); s=t.nodes.new('ShaderNodeSeparateXYZ'); q=t.nodes.new('ShaderNodeTexCoord')
t.links.new(q.outputs['Generated'],s.inputs[0]); t.links.new(s.outputs[2],g.inputs[0]); t.links.new(g.outputs[0],t.nodes['Background'].inputs[0]); e=g.color_ramp.elements; e[0].color=(.62,.74,.86,1); e[1].color=(.10,.26,.62,1); e[1].position=.8
su=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); su.data.energy=3.2; su.data.angle=.01; su.data.color=(1,.95,.87); su.rotation_euler=(math.radians(52),0,math.radians(-38)); sc.collection.objects.link(su)
cam=bpy.data.objects.new('camera',bpy.data.cameras.new('camera')); cam.data.clip_end=5000; sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=False; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.35
cam.location=(-230,-230,60); cam.rotation_euler=(Vector((0,0,88))-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.angle=math.radians(40)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/umeda_sky.blend')
