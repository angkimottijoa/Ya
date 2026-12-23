"""PLATEAU CityGML -> JSON mesh (local metres, Z up) + textures.
usage: extract.py out_dir base_url lat0 lon0 radius|id:<gmlid>[,..] file.gml [file.gml...]
"""
import sys, os, math, json, re, subprocess
from lxml import etree
GML='{http://www.opengis.net/gml}'
out, base, lat0, lon0, sel = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
files = sys.argv[6:]
ids = set(sel[3:].split(',')) if sel.startswith('id:') else None
rad = None if ids else float(sel)
os.makedirs(out+'/tex', exist_ok=True)
a=6378137.0; e2=0.00669438002290; s=math.sin(math.radians(lat0))
N=a/math.sqrt(1-e2*s*s); M=a*(1-e2)/(1-e2*s*s)**1.5
def loc(v):
    return [((v[i+1]-lon0)*math.radians(1)*N*math.cos(math.radians(lat0)), (v[i]-lat0)*math.radians(1)*M, v[i+2]) for i in range(0,len(v),3)]
bldgs=[]; ringmap={}
for fi,f in enumerate(files):
    for ev, el in etree.iterparse(f, tag='{*}cityObjectMember', huge_tree=True):
        b=el[0]
        if etree.QName(b).localname=='Building':
            bid=b.get(GML+'id'); keep=False
            if ids: keep = bid in ids
            else:
                pl=b.find('.//{*}posList')
                if pl is not None:
                    v=list(map(float,pl.text.split())); c=loc(v)
                    keep = math.hypot(sum(p[0] for p in c)/len(c), sum(p[1] for p in c)/len(c)) < rad
            if keep:
                polys=[]
                def grab(node, kind):
                    for p in node.iter(GML+'Polygon'):
                        rings=[]
                        for r in p.iter(GML+'LinearRing'):
                            pts=loc(list(map(float,r.find(GML+'posList').text.split())))
                            if pts[0]==pts[-1]: pts=pts[:-1]
                            rid=r.get(GML+'id'); rings.append({'id':rid,'pts':pts})
                            if rid: ringmap[rid]=(fi,len(bldgs),len(polys),len(rings)-1)
                        polys.append({'kind':kind,'rings':rings})
                has3 = b.find('.//{*}lod3MultiSurface') is not None
                tagn = 'lod3MultiSurface' if has3 else 'lod2MultiSurface'
                for bb in b.iter('{*}boundedBy'):
                    for surf in bb:
                        k=etree.QName(surf).localname
                        for ms in surf.iter('{*}'+tagn): grab(ms,k)
                        for op in surf.iter('{*}opening'):
                            for o in op: grab(o, etree.QName(o).localname)
                for inst in b.iter('{*}BuildingInstallation'):
                    g = inst.find('{*}lod3Geometry') if has3 else None
                    if g is None: g = inst.find('{*}lod2Geometry')
                    if g is not None: grab(g,'Installation')
                bldgs.append({'id':bid,'name':b.findtext(GML+'name'),'height':float(b.findtext('{*}measuredHeight') or 0),
                              'storeys':b.findtext('{*}storeysAboveGround'),'lod':3 if has3 else 2,'polys':polys,'file':fi})
        el.clear()
        while el.getprevious() is not None: del el.getparent()[0]
    print(f, 'buildings so far', len(bldgs), file=sys.stderr)
    # textures
    need=set()
    for ev, el in etree.iterparse(f, tag='{*}ParameterizedTexture', huge_tree=True):
        uri=el.findtext('{*}imageURI')
        for tc in el.iter('{*}textureCoordinates'):
            rid=tc.get('ring','').lstrip('#')
            m=ringmap.get(rid)
            if m and m[0]==fi:
                uv=list(map(float,tc.text.split())); uv=[[uv[i],uv[i+1]] for i in range(0,len(uv),2)]
                r=bldgs[m[1]]['polys'][m[2]]['rings'][m[3]]
                if len(uv)==len(r['pts'])+1: uv=uv[:-1]
                r['uv']=uv; bldgs[m[1]]['polys'][m[2]]['tex']=os.path.basename(uri); need.add(uri)
        el.clear()
    gmlname=re.sub(r'^[a-z]+_','',os.path.basename(f))
    urls=[]
    for u in sorted(need):
        dst=out+'/tex/'+os.path.basename(u)
        if not os.path.exists(dst): urls.append((base[fi if len(base.split('|'))>1 else 0] if False else base.split('|')[min(fi,len(base.split('|'))-1)]+'/'+u, dst))
    print('textures to fetch', len(urls), file=sys.stderr)
    if urls:
        cfg=''.join(f'url = "{u}"\noutput = "{d}"\n' for u,d in urls)
        subprocess.run(['curl','-s','--fail','--retry','3','-Z','--parallel-max','16','-K','-'],input=cfg.encode())
zmin=min(p[2] for b in bldgs for pl in b['polys'] for r in pl['rings'] for p in r['pts'])
json.dump({'lat0':lat0,'lon0':lon0,'zmin':zmin,'buildings':bldgs}, open(out+'/mesh.json','w'))
print('done', len(bldgs), 'zmin', zmin, 'polys', sum(len(b['polys']) for b in bldgs),
      'textured', sum(1 for b in bldgs for p in b['polys'] if 'tex' in p), file=sys.stderr)
