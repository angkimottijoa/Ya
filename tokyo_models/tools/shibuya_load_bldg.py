"""the same for the buildings: bldg_<mesh>.gml -> b_<mesh>.pkl.   usage: shibuya_load_bldg.py <mesh> <dir>/"""
import re,sys,pickle,numpy as np
S=sys.argv[2]
LA,LO=35.65950,139.70055; KX=111320*np.cos(np.radians(LA))*1.00335; KY=110948
s=open(S+f'bldg_{sys.argv[1]}.gml',encoding='utf8').read(); out=[]
def ring(l): a=np.array(l.split(),float).reshape(-1,3); return np.stack([(a[:,1]-LO)*KX,(a[:,0]-LA)*KY,a[:,2]],1)
for b in s.split('<bldg:Building ')[1:]:
    m=re.search(r'lod0(?:RoofEdge|FootPrint)>.*?<gml:posList[^>]*>([^<]*)',b,re.S)
    if not m: continue
    f=ring(m[1]); c=f.mean(0)
    if not(-280<c[0]<430 and -370<c[1]<200): continue
    h=re.search(r'measuredHeight[^>]*>([\d.-]+)',b); n=re.search(r'<gml:name>([^<]*)',b); st=re.search(r'storeysAboveGround>(\d+)',b)
    P=[]; 
    for typ in('Roof','OuterFloor','Wall','Ground'):
        for t in re.findall(rf'<bldg:{typ}Surface .*?</bldg:{typ}Surface>',b,re.S):
            for p in re.findall(r'<gml:Polygon.*?</gml:Polygon>',t,re.S):
                r=[ring(l) for l in re.findall(r'<gml:posList[^>]*>([^<]*)',p)]
                if r: P.append((typ,r))
    out.append(dict(id=re.search(r'gml:id="([^"]*)',b)[1],name=n and n[1],h=float(h[1]) if h else None,st=st and int(st[1]),foot=f,P=P))
pickle.dump(out,open(S+f'b_{sys.argv[1]}.pkl','wb')); print(sys.argv[1],len(out),[o['name'] for o in out if o['name']][:20])
