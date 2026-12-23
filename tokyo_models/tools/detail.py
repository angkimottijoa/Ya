"""Procedural detailing for Tokyu Kabukicho Tower: arched curtain-wall facade,
vertical fins, frit-glass 'fountain' crowns at the roof and at the mid setback."""
import bpy, bmesh, math
from mathutils import Vector
BAY=1.8; FLOOR=4.3; LOWZ=14.0

def pip(x,y,poly):
    c=False; n=len(poly)
    for i in range(n):
        x1,y1=poly[i]; x2,y2=poly[(i+1)%n]
        if (y1>y)!=(y2>y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: c=not c
    return c

def zrange(poly,u):
    zs=[]; n=len(poly)
    for i in range(n):
        (u1,z1),(u2,z2)=poly[i],poly[(i+1)%n]
        if (u1>u)!=(u2>u): zs.append(z1+(z2-z1)*(u-u1)/(u2-u1))
    return (min(zs),max(zs)) if len(zs)>=2 else None

def facade_material(photo_img):
    m=bpy.data.materials.new('KabukichoFacade'); m.use_nodes=True
    nt=m.node_tree; N=nt.nodes; L=nt.links; bsdf=N['Principled BSDF']
    def val(v):
        n=N.new('ShaderNodeValue'); n.outputs[0].default_value=v; return n.outputs[0]
    def M(op,a,b=None,c=None,clamp=False):
        n=N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,x in enumerate((a,b,c)):
            if x is None: continue
            if isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L.new(x,n.inputs[i])
        return n.outputs[0]
    def mixc(f,a,b):
        n=N.new('ShaderNodeMix'); n.data_type='RGBA'
        for i,x in ((0,f),(6,a),(7,b)):
            if isinstance(x,tuple): n.inputs[i].default_value=x
            elif isinstance(x,(int,float)): n.inputs[i].default_value=x
            else: L.new(x,n.inputs[i])
        return n.outputs[2]
    def uv(name):
        n=N.new('ShaderNodeUVMap'); n.uv_map=name
        s=N.new('ShaderNodeSeparateXYZ'); L.new(n.outputs[0],s.inputs[0]); return n.outputs[0], s.outputs[0], s.outputs[1]
    _,bu,bv=uv('bay'); _,fx,fy=uv('frit'); puv,_,_=uv('UVMap')
    fdm=M('MULTIPLY',fx,100.0); bw=M('MULTIPLY',fy,10.0)
    xm=M('MULTIPLY',M('ABSOLUTE',M('SUBTRACT',M('FRACT',bu),0.5)),bw)
    a=M('SUBTRACT',M('MULTIPLY',bw,0.5),0.08)
    mull=M('GREATER_THAN',xm,a)
    y=M('MULTIPLY',M('SUBTRACT',1.0,M('FRACT',bv)),FLOOR)
    r=M('DIVIDE',xm,a,clamp=True)
    s=M('SQRT',M('SUBTRACT',1.0,M('MULTIPLY',r,r)))
    yc=M('ADD',0.32,M('MULTIPLY',0.95,M('SUBTRACT',1.0,s)))
    arch=M('LESS_THAN',y,yc)
    sill=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',y,FLOOR*0.72)),0.035)   # thin transom
    geo=N.new('ShaderNodeNewGeometry'); sp=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'],sp.inputs[0])
    fz=N.new('ShaderNodeMapRange'); fz.inputs['From Min'].default_value=140; fz.inputs['From Max'].default_value=196
    fz.inputs['To Min'].default_value=1.0; fz.inputs['To Max'].default_value=0.0; L.new(sp.outputs[2],fz.inputs['Value'])
    frame=M('MULTIPLY',M('MAXIMUM',M('MAXIMUM',mull,arch),sill),fz.outputs['Result'])      # white frame dissolves upwards
    comb=N.new('ShaderNodeCombineXYZ'); L.new(M('FLOOR',bu),comb.inputs[0]); L.new(M('FLOOR',bv),comb.inputs[1])
    wn=N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions='2D'; L.new(comb.outputs[0],wn.inputs['Vector']); rnd=wn.outputs['Value']
    glass=mixc(rnd,(0.012,0.035,0.05,1),(0.05,0.09,0.11,1))
    fe=M('ADD',M('ADD',fdm,M('MULTIPLY',rnd,7.0)),M('MULTIPLY',3.0,M('SINE',M('MULTIPLY',bu,0.55))))
    mr=N.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'
    mr.inputs['From Min'].default_value=24.0; mr.inputs['From Max'].default_value=3.0
    mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0
    L.new(fe,mr.inputs['Value']); frit=mr.outputs['Result']
    gcol=mixc(M('MULTIPLY',frit,0.92),glass,(0.86,0.9,0.92,1))
    grough=M('ADD',M('ADD',0.02,M('MULTIPLY',frit,0.4)),M('MULTIPLY',rnd,0.05))
    col=mixc(frame,gcol,(0.74,0.77,0.79,1))
    rough=M('ADD',M('MULTIPLY',grough,M('SUBTRACT',1.0,frame)),M('MULTIPLY',0.42,frame))
    # keep the aerial photo on the street-level podium
    lowm=N.new('ShaderNodeMapRange'); lowm.inputs['From Min'].default_value=LOWZ; lowm.inputs['From Max'].default_value=LOWZ+2
    lowm.inputs['To Min'].default_value=1.0; lowm.inputs['To Max'].default_value=0.0; L.new(sp.outputs[2],lowm.inputs['Value']); low=lowm.outputs['Result']
    img=N.new('ShaderNodeTexImage'); img.image=photo_img; L.new(puv,img.inputs['Vector'])
    L.new(mixc(low,col,img.outputs['Color']),bsdf.inputs['Base Color'])
    L.new(M('ADD',M('MULTIPLY',rough,M('SUBTRACT',1.0,low)),M('MULTIPLY',0.55,low)),bsdf.inputs['Roughness'])
    L.new(M('MULTIPLY',M('MULTIPLY',frame,0.55),M('SUBTRACT',1.0,low)),bsdf.inputs['Metallic'])
    bsdf.inputs['Specular IOR Level'].default_value=0.9
    L.new(M('MULTIPLY',M('SUBTRACT',1.0,frame),M('SUBTRACT',1.0,frit)),bsdf.inputs['Coat Weight']); bsdf.inputs['Coat Roughness'].default_value=0.02
    bump=N.new('ShaderNodeBump'); bump.inputs['Distance'].default_value=0.12; bump.inputs['Strength'].default_value=1.0
    L.new(M('MULTIPLY',frame,M('SUBTRACT',1.0,low)),bump.inputs['Height']); L.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
    return m

def simple_mat(name,color,rough,metal=0.0,coat=0.0,trans=0.0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=color; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=0.03
    try: b.inputs['Transmission Weight'].default_value=trans
    except Exception: pass
    return m

def apply(ob, col):
    me=ob.data; bm=bmesh.new(); bm.from_mesh(me)
    uvb=bm.loops.layers.uv.new('bay'); uvf=bm.loops.layers.uv.new('frit')
    wall_i={i for i,m in enumerate(me.materials) if m.name.startswith('WallSurface')}
    roof_i={i for i,m in enumerate(me.materials) if m.name.startswith('RoofSurface')}
    photo=None
    for i in wall_i:
        for n in me.materials[i].node_tree.nodes:
            if n.type=='TEX_IMAGE': photo=n.image
    me.materials.append(facade_material(photo)); fac_i=len(me.materials)-1
    roofs=[([(v.co.x,v.co.y) for v in f.verts], sum(v.co.z for v in f.verts)/len(f.verts)) for f in bm.faces if f.material_index in roof_i and abs(f.normal.z)>0.5]
    def covered(p,zlo,zhi=1e9):
        return any(zlo<=rz<=zhi and pip(p.x,p.y,poly) for poly,rz in roofs)
    walls=[]
    for f in bm.faces:
        if f.material_index not in wall_i or abs(f.normal.z)>0.3 or f.calc_area()<0.5: continue
        for lp in f.loops: lp[uvf].uv=(5.0,0.18)
        n=Vector((f.normal.x,f.normal.y,0))
        if n.length<1e-6: continue
        n.normalize(); c=f.calc_center_median(); zs=[v.co.z for v in f.verts]; zmin,zmax=min(zs),max(zs)
        sides=[s for s in (n,-n) if not covered(c+s*0.6, c.z+0.3)]
        if len(sides)==0: continue
        if len(sides)==1: out=sides[0]
        else:
            cov=[covered(c+s*0.6, zmin-0.7, zmax) for s in sides]
            if cov[0] and cov[1]: continue
            out = sides[1] if cov[0] else sides[0] if cov[1] else n
            if (cov[0] and sides[0] is out) or (cov[1] and sides[1] is out): continue
        t=Vector((-out.y,out.x,0)); us=[v.co.dot(t) for v in f.verts]; umin,umax=min(us),max(us); w=umax-umin
        if w<0.05: continue
        nb=max(1,round(w/BAY)); bw=w/nb
        crown = zmax>=212.5 or (85<=zmax<=108.5 and zmax-zmin>=2.5)
        for lp in f.loops:
            co=lp.vert.co
            lp[uvb].uv=((co.dot(t)-umin)/bw, co.z/FLOOR)
            lp[uvf].uv=(((zmax-co.z)/100.0) if crown else 5.0, bw/10.0)
        f.material_index=fac_i
        walls.append(dict(out=out.copy(),t=t.copy(),d=c.dot(out),umin=umin,nb=nb,bw=bw,zmin=zmin,zmax=zmax,crown=crown,c=c.copy(),
                          poly=[(v.co.dot(t),v.co.z) for v in f.verts]))
    bm.to_mesh(me); bm.free()
    # ---- crown height profiles
    up=[w for w in walls if w['zmax']>=212.5]; lo=[w for w in walls if w['crown'] and w['zmax']<212.5]
    def centroid(ws):
        return Vector((sum(w['c'].x for w in ws)/len(ws), sum(w['c'].y for w in ws)/len(ws), 0))
    cu=centroid(up); cl=centroid(walls)
    xs=[w['c'].x for w in up]; ys=[w['c'].y for w in up]
    corners=[math.atan2(y-cu.y,x-cu.x) for x in (min(xs),max(xs)) for y in (min(ys),max(ys))]
    amps=[13.0,8.5,11.0,8.0]
    def adiff(a,b): return abs((a-b+math.pi)%(2*math.pi)-math.pi)
    def h_up(p):
        th=math.atan2(p.y-cu.y,p.x-cu.x)
        h=3.2+1.3*math.sin(3*th+1.0)+0.8*math.sin(7*th+0.4)
        for a,A in zip(corners,amps): h+=A*max(0.0,1-adiff(th,a)/0.42)**2
        return h+2.5*max(0.0,1-adiff(th,corners[0]+1.3)/0.25)**2
    lows=[(w['t']*u+w['out']*w['d'],zr[1],w['bw']) for w in lo for u in (w['umin']+(k+.5)*w['bw'] for k in range(w['nb'])) for zr in [zrange(w['poly'],u)] if zr and 84<=zr[1]]
    def h_lo(p,z):                       # stepped roofs are bridged by one flowing crest line
        ws=[(math.exp(-((q.x-p.x)**2+(q.y-p.y)**2)/(2*7.0**2)+(zz-100)/4.0)*bw,zz) for q,zz,bw in lows]   # biased to the higher side
        crest=sum(a*b for a,b in ws)/sum(a for a,_ in ws)
        th=math.atan2(p.y-cl.y,p.x-cl.x)
        return max(1.5,crest-z+3.5+1.6*math.sin(4*th+0.5))
    # ---- fins + crown geometry
    fv=[];ff=[]; cv=[];cf=[];cuv=[]
    def box(p0,t,out,wd,dp,z0,z1):
        b=len(fv)
        for z in (z0,z1):
            for su,so in ((-1,0),(1,0),(1,1),(-1,1)):
                q=p0+t*(su*wd/2)+out*(so*dp); fv.append((q.x,q.y,z))
        ff.extend([(b,b+1,b+5,b+4),(b+1,b+2,b+6,b+5),(b+2,b+3,b+7,b+6),(b+3,b,b+4,b+7),(b+4,b+5,b+6,b+7)])
    for w in walls:
        t,out=w['t'],w['out']; hf = h_up if w['zmax']>=212.5 else None
        heights=[]
        for k in range(w['nb']):
            uc=w['umin']+(k+0.5)*w['bw']; zr=zrange(w['poly'],uc)
            if not zr: heights.append(None); continue
            pc=t*uc+out*w['d']; H=max(0.8,(hf(pc) if hf else h_lo(pc,zr[1]))+(1.8 if k%2 else 0.0)) if w['crown'] and (zr[1]>=w['zmax']-1.5 or (not hf and zr[1]>=84)) else None
            heights.append((zr,H))
            if H:
                zb=zr[1]; half=w['bw']/2-0.03; ah=min(3.2,H*0.6); b=len(cv); pts=[(-half,zb),(half,zb)]
                for i in range(9):
                    x=half-2*half*i/8; pts.append((x, zb+H-ah*abs(x/half)**1.25))
                for x,z in pts:
                    q=t*(uc+x)+out*(w['d']+0.12); cv.append((q.x,q.y,z)); cuv.append((x/w['bw']+0.5,(z-zb)/H))
                cf.append(tuple(range(b,b+len(pts))))
        if w['bw']<1.1: continue
        for k in range(w['nb']+1):
            u=w['umin']+k*w['bw']; ue=min(max(u,w['umin']+0.02),w['umin']+w['nb']*w['bw']-0.02); zr=zrange(w['poly'],ue)
            if not zr: continue
            z0=max(zr[0],LOWZ+1); z1=zr[1]
            nbH=[h[1] for h in heights[max(0,k-1):k+1] if h and h[1]]
            if nbH: z1+=max(nbH)-0.4
            if z1-z0<1: continue
            p0=t*u+out*w['d']
            if z0<150<z1:                       # upper tower: fins taper away, then return inside the frit crown
                box(p0,t,out,0.14,0.32,z0,155); box(p0,t,out,0.09,0.2,155,175); box(p0,t,out,0.05,0.1,175,192)
                if nbH: box(p0,t,out,0.12,0.28,zr[1]-7,z1-1.2)
            else: box(p0,t,out,0.14,0.32,z0,z1-(1.2 if nbH else 0))
    def mk(name,verts,faces,mat,uvs=None,solid=0.0):
        m=bpy.data.meshes.new(name); m.from_pydata(verts,[],faces); m.update()
        if uvs:
            l=m.uv_layers.new(name='UVMap')
            for li,loop in enumerate(m.loops): l.data[li].uv=uvs[loop.vertex_index]
        m.materials.append(mat); o=bpy.data.objects.new(name,m); col.objects.link(o)
        if solid:
            md=o.modifiers.new('Solidify','SOLIDIFY'); md.thickness=solid; md.offset=0
        return o
    mk('Facade_Fins',fv,ff,simple_mat('FinAluminium',(0.8,0.82,0.84,1),0.38,metal=0.7))
    cm=simple_mat('CrownFritGlass',(0.9,0.93,0.95,1),0.22,coat=1.0,trans=0.25)
    mk('Crown_Glass',cv,cf,cm,cuv,solid=0.1)
    print('detail: facade faces',len(walls),'crown faces',sum(1 for w in walls if w['crown']),'fins',len(ff)//5,'crown panels',len(cf))
