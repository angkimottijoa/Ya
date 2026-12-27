"""Cuts the southern half of the NTU campus out of open map data and writes it in blocks. usage: ntu_extract.py <folder with Overture layers *.json and terrarium tiles t_<x>_<y>.png> <out prefix>
Map: Overture Maps / (c) OpenStreetMap contributors, ODbL. Heights: Terrain Tiles on AWS (SRTM and others).
The South Spine stands at exactly 45 degrees to north, so the map is turned by 45 degrees: its walls then run along the block grid. x points north-east, z south-east. 1.5 blocks = 1 m."""
import json,math,sys,numpy as np
from PIL import Image
from scipy import ndimage
LON,LAT=103.6828,1.3432; KX=111320*math.cos(math.radians(1.345)); KY=110574; R=math.sqrt(.5); K=1.5; U0,V0,U1,V1=-372,-222,290,244; X,Z=int((U1-U0)*K),int((V1-V0)*K)
D,out=sys.argv[1:3]; L=lambda n: json.load(open(f'{D}/{n}.json'))
def q(c):
    x,z=(c[0]-LON)*KX,(LAT-c[1])*KY; return [round(((x-z)*R-U0)*K,2),round(((x+z)*R-V0)*K,2)]
def rings(g): return [[[q(c) for c in r] for r in p] for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else [])]
def lines(g): return [[q(c) for c in l] for l in ([g['coordinates']] if g['type']=='LineString' else g['coordinates'] if g['type']=='MultiLineString' else [])]
def near(P,m=12): P=np.array(P); return P[:,0].max()>-m and P[:,0].min()<X+m and P[:,1].max()>-m and P[:,1].min()<Z+m
M=dict(size=[X,Z],building=[],road=[],water=[],land=[],tree=[],point=[],line=[])
for b in L('building'):
    for p in rings(b['geometry']):
        if near(p[0],0): M['building'].append(dict(name=b['names'] or '',floors=b['num_floors'],cls=b['class'] or '',rings=p))
for o in L('segment'):
    for l in lines(o['geometry']):
        if near(l): M['road'].append(dict(cls=o['class'],pts=l))
for n in ('water','land','land_use','infrastructure'):
    for o in L(n):
        g=o['geometry']; c=o['class']
        if g['type']=='Point':
            p=q(g['coordinates'])
            if near([p],0): (M['tree'] if c=='tree' else M['point']).append(p if c=='tree' else dict(cls=c,at=p))
        for p in rings(g):
            if near(p[0]): (M['water'] if n=='water' else M['land']).append(dict(cls=c,layer=n,rings=p))
        for l in lines(g):
            if near(l): M['line'].append(dict(cls=c,pts=l))
json.dump(M,open(out+'_map.json','w'),separators=(',',':'))
T=np.vstack([np.hstack([np.asarray(Image.open(f'{D}/t_{x}_{y}.png').convert('RGB')).astype(float) for x in (25820,25821,25822)]) for y in (16260,16261,16262)]); T=T[...,0]*256+T[...,1]+T[...,2]/256-32768
u,v=np.meshgrid(np.arange(0,X+6,6)/K+U0,np.arange(0,Z+6,6)/K+V0,indexing='ij'); lon=LON+(u+v)*R/KX; lat=LAT-(v-u)*R/KY; n=2**15*256
px=(lon+180)/360*n-25820*256; py=(1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*n-16260*256
np.savez_compressed(out+'_dem.npz',e=ndimage.map_coordinates(T,[py-.5,px-.5],order=1,mode='nearest').astype(np.float32))
print(X,Z,{k:len(v) for k,v in M.items()})
