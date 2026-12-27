"""Cuts the Mita campus of Keio University out of open map data and writes it in blocks. usage: keio_extract.py <folder with Overture layers *.json and dem.npy (points east, south, height)> <out prefix>
Map: Overture Maps / (c) OpenStreetMap contributors, ODbL. Heights: PLATEAU DEM (Minato ward, MLIT, CC BY 4.0).
The campus stands 5.3 degrees off north; the map is turned back by that angle so that the walls run along the block grid. x points about east, z about south. 1.5 blocks = 1 m."""
import json,math,sys,numpy as np
from scipy.interpolate import griddata
LON,LAT=139.7426,35.6489; KX=111320*math.cos(math.radians(LAT)); KY=110950; A=math.radians(5.3256); C,Sn=math.cos(A),math.sin(A); K=1.5; U0,V0,U1,V1=-128,-160,192,104; X,Z=int((U1-U0)*K),int((V1-V0)*K)
D,out=sys.argv[1:3]; L=lambda n: json.load(open(f'{D}/{n}.json'))
def q(c):
    x,z=(c[0]-LON)*KX,(LAT-c[1])*KY; return [round((x*C+z*Sn-U0)*K,2),round((z*C-x*Sn-V0)*K,2)]
def rings(g): return [[[q(c) for c in r] for r in p] for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else [])]
def lines(g): return [[q(c) for c in l] for l in ([g['coordinates']] if g['type']=='LineString' else g['coordinates'] if g['type']=='MultiLineString' else [])]
def near(P,m=12): P=np.array(P); return P[:,0].max()>-m and P[:,0].min()<X+m and P[:,1].max()>-m and P[:,1].min()<Z+m
CLS=dict(primary='motorway',secondary='motorway',trunk='motorway',tertiary='residential',pedestrian='footway',living_street='service')
M=dict(size=[X,Z],zero=5.,building=[],road=[],water=[],land=[],tree=[],point=[],line=[])
for b in L('building'):
    for p in rings(b['geometry']):
        if near(p[0],0): M['building'].append(dict(name=b['names'] or '',floors=b['num_floors'],cls=b['class'] or '',rings=p))
for o in L('segment'):
    if o['subtype']!='road' or o['class'] is None: continue
    for l in lines(o['geometry']):
        if near(l): M['road'].append(dict(cls=CLS.get(o['class'],o['class']),name=o['names'] or '',pts=l))
for n in ('land','land_use','infrastructure'):
    for o in L(n):
        g=o['geometry']; c=o['class']
        if g['type']=='Point':
            p=q(g['coordinates'])
            if near([p],0): (M['tree'] if c=='tree' else M['point']).append(p if c=='tree' else dict(cls=c,at=p))
        if c in ('land','residential','commercial'): continue
        for p in rings(g):
            if near(p[0]): M['land'].append(dict(cls=c,layer=n,name=o['names'] or '',rings=p))
        for l in lines(g):
            if near(l): M['line'].append(dict(cls=c,pts=l))
M['road']+=[dict(cls='footway',name='',pts=p) for p in ([[173,-6],[173,60],[150,100],[60,112]],[[173,60],[225,62]],[[-6,40],[80,45],[173,60]])]   # paths over the lawn in the north-west (not in the map)
json.dump(M,open(out+'_map.json','w'),separators=(',',':'))
P=np.load(f'{D}/dem.npy'); u,v=np.meshgrid(np.arange(0,X+6,6)/K+U0,np.arange(0,Z+6,6)/K+V0,indexing='ij'); at=np.stack([u*C-v*Sn,u*Sn+v*C],-1)
np.savez_compressed(out+'_dem.npz',e=griddata(P[:,:2],P[:,2],at,method='linear').astype(np.float32))
print(X,Z,{k:len(v) for k,v in M.items() if isinstance(v,list)})
