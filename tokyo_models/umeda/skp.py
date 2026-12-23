"""Read the geometry of a SketchUp 2021+ file (.skp) without SketchUp.

The file is a zip behind a short header; its model.dat is a tree of records: u16 tag, u32 length, payload. Only what a building
model needs is read: vertices, edges, faces with holes, materials, texture matrices, groups and components.
load(path) -> dict(defs, root, mats, files); lengths are inches, as in the file.
"""
import io,re,struct,zipfile

def rec(d,a,b):
    while a<b:
        t,n=struct.unpack_from('<HI',d,a); yield t,a+6,a+6+n; a+=6+n
def get(d,s,*path):
    """first record under s=(start,end) along the path of tags, or None"""
    for p in path:
        if s is None: return None
        s=next(((x,y) for t,x,y in rec(d,*s) if t==p),None)
    return s
def every(d,s,tag): return [(x,y) for t,x,y in rec(d,*s) if t==tag] if s else []
num=lambda d,s: int.from_bytes(d[s[0]:s[1]],'little') if s else None
dbl=lambda d,s: struct.unpack(f'<{(s[1]-s[0])//8}d',d[s[0]:s[1]]) if s else ()
txt=lambda d,s: d[s[0]:s[1]].decode('utf8','replace') if s else ''

def entities(d,s):
    """s: a 0x1388 record"""
    eid=lambda q,*p: num(d,get(d,q,*p,0x5dc,0x5de))
    V={eid(q):dbl(d,get(d,q,0x9c5)) for q in every(d,get(d,s,0x1389),0x9c4)}
    E={eid(q,0x7d0):(num(d,get(d,q,0xbb9)),num(d,get(d,q,0xbba))) for q in every(d,get(d,s,0x138a),0xbb8)}
    crv={eid(q,0x7d0):num(d,get(d,q,0xbbb)) for q in every(d,get(d,s,0x138a),0xbb8)}
    A={eid(q,0x4a38):dbl(d,get(d,q,0x4c2d)) for q in every(d,get(d,s,0x1397),0x4c2c)}            # true arcs: centre, normal, distance, x axis, y axis, radius, angles
    F=[]
    for q in every(d,get(d,s,0x138b),0xdac):
        loops=[]; arcs=[]
        for l in every(d,get(d,q,0xdae),0x1194):
            lp=[]; ar=[]
            for e in every(d,get(d,l,0x1195),0xfa0):
                a,b=E[num(d,get(d,e,0xfa1))]; lp.append(b if num(d,get(d,e,0xfa2)) else a)
                ar.append(A.get(crv[num(d,get(d,e,0xfa1))]))
            loops.append([V[v] for v in lp]); arcs.append(ar)
        uv=get(d,q,0x7d0,0x5dc,0x5dd,0x36b1,0x36b2,0x2710)
        side=lambda t: tuple(dbl(d,get(d,uv,t,0x2713,k)) for k in (0x2715,0x2716)) if uv else None
        F.append(dict(loops=loops,arcs=arcs,front=num(d,get(d,q,0x7d0,0x7d1)),back=num(d,get(d,q,0xdaf)),plane=dbl(d,get(d,q,0xdad))[:4],uvf=side(0x2711),uvb=side(0x2712)))
    I=[]
    for q in every(d,get(d,s,0x138c),0x1964)+[get(d,g,0x1964) for g in every(d,get(d,s,0x138d),0x1d4c)]:
        I.append(dict(name=txt(d,get(d,q,0x1965)),m=dbl(d,get(d,q,0x1966)),ref=num(d,get(d,q,0x1967)),mat=num(d,get(d,q,0x7d0,0x7d1))))
    return dict(faces=F,inst=I,arcs=list(A.values()))

def load(path):
    raw=open(path,'rb').read(); z=zipfile.ZipFile(io.BytesIO(raw)); d=z.read('model.dat'); top=get(d,(0,len(d)),0x1f4)
    root=entities(d,get(d,top,0x1f6,0x1388)); defs={}
    for q in every(d,get(d,top,0x1f9,0x1770,0x1771),0x157c):
        body=get(d,q,0x1388); g=entities(d,body); g['names']=[txt(d,(x,y)) for t,x,y in rec(d,*q) if t!=0x1388 and 2<y-x<60]
        defs[num(d,get(d,body,0x7d0,0x5dc,0x5de))]=g
    mats={}
    for q in every(d,get(d,top,0x1f7,0x30d4,0x30d5),0x32c8):
        n=txt(d,get(d,q,0x32cc)); x=next((f for f in z.namelist() if f==f'materials/{n}/material.xml'),None)
        mats[num(d,get(d,q,0x5dc,0x5de))]=dict(name=n,xml=z.read(x).decode() if x else '',img=next((f for f in z.namelist() if f.startswith(f'materials/{n}/') and not f.endswith('.xml')),None))
    return dict(defs=defs,root=root,mats=mats,zip=z)
