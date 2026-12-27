"""Cuts the natural sciences campus of Korea University (Anam, Seoul) out of open map data and writes it in blocks. usage: ku_extract.py <folder with Overture layers *.json and terrarium tiles t_<x>_<y>.png> <out prefix>
Map: Overture Maps / (c) OpenStreetMap contributors, ODbL. Heights: Terrain Tiles on AWS (SRTM and others).
The campus stands about 30 degrees off north; the map is turned by that angle so that the walls run along the block grid. 1.5 blocks = 1 m."""
import json,math,sys,numpy as np
from PIL import Image
from scipy import ndimage
LON,LAT=127.0295,37.587; KX=111320*math.cos(math.radians(LAT)); KY=110990; A=math.radians(-30.0); C,Sn=math.cos(A),math.sin(A); K=1.5; U0,V0,U1,V1=-566,-120,-142,346; X,Z=int((U1-U0)*K),int((V1-V0)*K)
D,out=sys.argv[1:3]; L=lambda n: json.load(open(f'{D}/{n}.json'))
def q(c):
    x,z=(c[0]-LON)*KX,(LAT-c[1])*KY; return [round((x*C+z*Sn-U0)*K,2),round((z*C-x*Sn-V0)*K,2)]
def rings(g): return [[[q(c) for c in r] for r in p] for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates'] if g['type']=='MultiPolygon' else [])]
def lines(g): return [[q(c) for c in l] for l in ([g['coordinates']] if g['type']=='LineString' else g['coordinates'] if g['type']=='MultiLineString' else [])]
def near(P,m=12): P=np.array(P); return P[:,0].max()>-m and P[:,0].min()<X+m and P[:,1].max()>-m and P[:,1].min()<Z+m
CLS=dict(primary='motorway',secondary='motorway',trunk='motorway',tertiary='residential',pedestrian='footway',living_street='service')
M=dict(size=[X,Z],zero=0.,building=[],road=[],water=[],land=[],tree=[],point=[],line=[])
for b in L('building'):
    for p in rings(b['geometry']):
        if near(p[0],0): M['building'].append(dict(name=b['names'] or '',floors=b['num_floors'],cls=b['class'] or '',rings=p))
for o in L('segment'):
    if o['subtype']!='road' or o['class'] is None: continue
    for l in lines(o['geometry']):
        if near(l): M['road'].append(dict(cls=CLS.get(o['class'],o['class']),name=o['names'] or '',pts=l))
for n in ('land','land_use'):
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
json.dump(M,open(out+'_map.json','w'),separators=(',',':'))
T=np.vstack([np.hstack([np.asarray(Image.open(f'{D}/t_{x}_{y}.png').convert('RGB')).astype(float) for x in (27945,27946)]) for y in (12686,12687,12688)]); T=T[...,0]*256+T[...,1]+T[...,2]/256-32768
u,v=np.meshgrid(np.arange(0,X+6,6)/K+U0,np.arange(0,Z+6,6)/K+V0,indexing='ij'); lon=LON+(u*C-v*Sn)/KX; lat=LAT-(u*Sn+v*C)/KY; n=2**15*256
px=(lon+180)/360*n-27945*256; py=(1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*n-12686*256; e=ndimage.gaussian_filter(ndimage.map_coordinates(T,[py-.5,px-.5],order=1,mode='nearest'),2); e=30+(e-e.min())*.4                       # the relief is lowered to 40 % so that the campus lies level with the hill of Keio next to it
M['road']+=[dict(cls='service',name='',pts=[[-6,376],[24,384],[64,419]])]; M['zero']=float(round(e.min()-10)); json.dump(M,open(out+'_map.json','w'),separators=(',',':')); np.savez_compressed(out+'_dem.npz',e=e.astype(np.float32)); print('heights',e.min(),e.max()); print(e[::12,::12].round().astype(int).T)
print(X,Z,{k:len(v) for k,v in M.items() if isinstance(v,list)})
