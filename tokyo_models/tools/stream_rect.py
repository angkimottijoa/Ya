"""Shibuya Stream survey, step rect; run in one folder with bldg_53393586.gml, b.gml (the building cut out of it) and its texture images"""
"""orthophoto of every large wall from the open survey textures"""
import re,numpy as np
from PIL import Image,ImageDraw
import sys
s=open('../shib/bldg_53393586.gml',encoding='utf8').read(); b=open('b.gml').read()
LA,LO=35.65950,139.70055; KX=111320*np.cos(np.radians(LA))*1.00335; KY=110948
ring=lambda l:(lambda a:np.stack([(a[:,1]-LO)*KX,(a[:,0]-LA)*KY,a[:,2]],1))(np.array(l.split(),float).reshape(-1,3))
R={m[1]:ring(m[2]) for m in re.finditer(r'<gml:LinearRing gml:id="([^"]*)">\s*<gml:posList[^>]*>([^<]*)',b)}
UV={}
for t in re.findall(r'<app:ParameterizedTexture.*?</app:ParameterizedTexture>',s,re.S):
    u=re.search(r'imageURI>([^<]*)',t)[1].split('/')[-1]
    for m in re.finditer(r'<app:textureCoordinates ring="#([^"]*)">([^<]*)',t):
        if m[1] in R: UV[m[1]]=(u,np.array(m[2].split(),float).reshape(-1,2))
print('rings',len(R),'with texture',len(UV))
im={}; out=[]; PX=8
for k,(u,uv) in UV.items():
    p=R[k]
    if len(p)!=len(uv): continue
    n=np.cross(p[:-1]-p[0],p[1:]-p[0]).sum(0); a=np.linalg.norm(n)/2
    if a<1: continue
    n/=np.linalg.norm(n); out.append((a,k,u,p,uv,n))
import pickle; pickle.dump(out,open('uv.pkl','wb'))
out.sort(key=lambda o:-o[0])
for a,k,u,p,uv,n in out[:45]: print(u[:26],round(a),'n',n.round(2),'z',p[:,2].min().round(1),p[:,2].max().round(1),'c',p.mean(0).round(0),len(p))
