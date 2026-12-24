"""PLATEAU Shibuya-ku 2025 CityGML (tran, frn, veg, brid of mesh 5339358x/9x) in <dir> -> <dir>/d.pkl, metres from the scramble crossing.   usage: shibuya_load_gml.py <dir>/"""
import re,numpy as np,pickle,collections
import sys; S=sys.argv[1]
LA,LO=35.65950,139.70055; KX=111320*np.cos(np.radians(LA))*1.00335; KY=110948
def polys(t):
    out=[]
    for p in re.findall(r'<gml:Polygon.*?</gml:Polygon>',t,re.S):
        r=[]
        for l in re.findall(r'<gml:posList[^>]*>([^<]*)',p):
            a=np.array(l.split(),float).reshape(-1,3); r.append(np.stack([(a[:,1]-LO)*KX,(a[:,0]-LA)*KY,a[:,2]],1))
        if r: out.append(r)
    return out
def lod(t,ns):
    for n in (3,2,1):
        m=re.findall(rf'<{ns}:lod{n}(?:MultiSurface|Geometry|Solid|MultiSolid)>.*?</{ns}:lod{n}(?:MultiSurface|Geometry|Solid|MultiSolid)>',t,re.S)
        if m: return n,[q for x in m for q in polys(x)]
    return 0,[]
D=[]
for f in ('tran_53393585','tran_53393586','tran_53393595','tran_53393596'):
    s=open(S+f+'.gml',encoding='utf8').read()
    for ri,rd in enumerate(re.findall(r'<tran:Road .*?</tran:Road>',s,re.S)):
        sec=re.search(r'sectionType[^>]*>(\w+)',rd); 
        for k in ('TrafficArea','AuxiliaryTrafficArea'):
            for a in re.findall(rf'<tran:{k} .*?</tran:{k}>',rd,re.S):
                n,p=lod(a,'tran'); fn=re.search(r'function[^>]*>(\d+)',a)
                D.append(('tran',k,fn and fn[1],n,p,ri))
s=open(S+'frn_53393596.gml',encoding='utf8').read()
for a in re.findall(r'<frn:CityFurniture .*?</frn:CityFurniture>',s,re.S):
    n,p=lod(a,'frn'); D.append(('frn','',re.search(r'function[^>]*>(\d+)',a)[1],n,p,0))
s=open(S+'veg_53393596.gml',encoding='utf8').read()
for k in ('SolitaryVegetationObject','PlantCover'):
    for a in re.findall(rf'<veg:{k} .*?</veg:{k}>',s,re.S):
        n,p=lod(a,'veg'); D.append(('veg',k,None,n,p,0))
s=open(S+'brid_53393596.gml',encoding='utf8').read()
for a in re.findall(r'<brid:Bridge .*?</brid:Bridge>',s,re.S):
    n=re.search(r'<gml:name>([^<]*)',a); D.append(('brid',n and n[1],None,2,polys(a),0))
pickle.dump(D,open(S+'d.pkl','wb')); print(collections.Counter((d[0],d[1],d[2],d[3]) for d in D))
