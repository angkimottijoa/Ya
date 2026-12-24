"""Shibuya streets on a 1 m grid -> mc/shibuya_streets.npz (read by mc/shibuya.py).
Input: d.pkl / ov.json, polygons in metres around the crossing (PLATEAU Shibuya-ku 2025: roads, street furniture, trees, bridges; OpenStreetMap through Overture Maps).
The map is turned by 12 degrees, so that Jingu-dori runs along the blocks and the diagonal crossing at exactly 45 degrees.

usage: shibuya_streets.py <folder with d.pkl, ov.json and b_*.pkl (roads, map objects, buildings)> <out.npz>"""
import pickle,json,sys,numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
from scipy.interpolate import griddata
F=sys.argv[1]+'/'; D=pickle.load(open(F+'d.pkl','rb')); O=json.load(open(F+'ov.json'))
A=np.radians(12); U0,N1,X,Z=-200,125,550,290                                  # x = u-U0, z = N1-n
def T(r): r=np.asarray(r,float); return np.stack([r[:,0]*np.cos(A)-r[:,1]*np.sin(A)-U0,N1-(r[:,0]*np.sin(A)+r[:,1]*np.cos(A))],1)
Q=4
def cover(rings):
    im=Image.new('1',(X*Q,Z*Q)); d=ImageDraw.Draw(im)
    for r in rings:
        p=[tuple(q) for q in T(r)*Q]
        if len(p)>2: d.polygon(p,fill=1)
    return np.asarray(im,np.uint8).reshape(Z,Q,X,Q).sum((1,3),dtype=np.uint8).T/16
out={}
C={'1000':1,'1010':1,'1020':2,'2000':3,'3000':4}
im=Image.new('L',(X*Q,Z*Q)); d=ImageDraw.Draw(im)
for lv in (2,3):
    for t in D:
        if t[0]=='tran' and t[3]==lv:
            for p in t[4]:
                q=[tuple(v) for v in T(p[0])*Q]; d.polygon(q,fill=C.get(t[2],1)) if len(q)>2 else None
a=np.asarray(im).reshape(Z,Q,X,Q).transpose(2,0,1,3).reshape(X,Z,-1); out['kind']=np.stack([(a==k).sum(-1) for k in range(5)],-1).argmax(-1).astype(np.uint8)
P=np.concatenate([r for t in D if t[0]=='tran' and t[3]==3 for p in t[4] for r in p]); g=T(P); m=(g[:,0]>-60)&(g[:,0]<X+60)&(g[:,1]>-60)&(g[:,1]<Z+60)
k=np.round(np.c_[g[m]/2]).astype(int); _,i=np.unique(k,axis=0,return_index=True); pts,z=g[m][i],P[m][i,2]; xx,zz=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij')
h=griddata(pts,z,(xx,zz)); n=griddata(pts,z,(xx,zz),'nearest'); out['h']=ndimage.gaussian_filter(np.where(np.isnan(h),n,h),4).astype(np.float32)
fr=lambda *c:[p[0] for t in D if t[0]=='frn' and t[2] in c for p in t[4]]
out['mark']=cover(fr('1000','1010','1020','1030','1040','1100','1120','1200')).astype(np.float32)
out['tactile']=cover(fr('8150')).astype(np.float32); out['rail']=cover(fr('2000')).astype(np.float32); out['exits']=cover(fr('4020')).astype(np.float32)
def pts_of(c):
    r=[]
    for t in D:
        if t[0]=='frn' and t[2] in c:
            q=np.concatenate([p[0] for p in t[4]]); low=q[q[:,2]<q[:,2].min()+1]; r.append([*T(low.mean(0)[None])[0],*T(q.mean(0)[None])[0],np.ptp(q[:,2])])
    r=np.array(r); return r[(r[:,0]>1)&(r[:,0]<X-1)&(r[:,1]>1)&(r[:,1]<Z-1)] if len(r) else r
for n,c in dict(lamps=('4200',),signals=('4900',),posts=('4800',),signs=('3110','3130','3140','3150'),stops=('8010',)).items(): out[n]=pts_of(c)
tr=[T(np.concatenate([p[0] for p in t[4]]).mean(0)[None])[0] for t in D if t[1]=='SolitaryVegetationObject']+[T(o['g'][0])[0] for o in O if o['cls']=='tree']; out['trees']=np.array(tr)
# bridges: footprint and height of the decks
top=np.zeros((X,Z),np.float32); bid=np.zeros((X,Z),np.uint8)
for i,t in enumerate([t for t in D if t[0]=='brid']):
    for p in t[4]:
        r=p[0]; nrm=np.sum(np.cross(r[:-1]-r[0],r[1:]-r[0]),0); 
        if abs(nrm[2])>.7*np.linalg.norm(nrm)>0:
            c=cover([r])>.4
            bid[c]=i+1
out['bridge']=bid
# buildings: id, height of the roof (m above sea level), outline as straight edges, name and height
from skimage.measure import approximate_polygon
import glob
rid=np.zeros((X,Z),np.int16); roof=np.zeros((X,Z),np.float32); E=[]; info=[]; hut=[]; k=0
def plane(r):
    c=r.mean(0); n=np.linalg.svd(r-c)[2][2]; t=T(r); q=np.c_[t,np.ones(len(t))]; return np.linalg.lstsq(q,r[:,2],rcond=None)[0] if abs(n[2])>.05 else None
for f in sorted(glob.glob(F+'b_*.pkl')):
    for o in pickle.load(open(f,'rb')):
        c=cover([o['foot']])>.5; s=int(c.sum())
        if s<6: continue
        k+=1; new=c&(rid==0); rid[new]=k; z=np.zeros((X,Z),np.float32)
        for typ,r in o['P']:
            if typ in('Roof','OuterFloor') and len(r[0])>3:
                p=plane(r[0]); i,j=np.where((cover([r[0]])>=.5)&new)
                if p is not None and len(i): v=np.clip(p[0]*(i+.5)+p[1]*(j+.5)+p[2],r[0][:,2].min(),r[0][:,2].max()); z[i,j]=np.maximum(z[i,j],v)
        i,j=np.where(new); g=out['h'][i,j]; z[i,j]=np.where(z[i,j]<g+2,0,z[i,j]); ok=z[i,j]>0
        z[i,j]=np.where(ok,z[i,j],np.median(z[i,j][ok]) if ok.any() else g.mean()+(o['h'] or 4)); roof[new]=z[new]
        p=approximate_polygon(T(o['foot']),1.0); info.append((k,o['h'] or 0,s,float((out['kind'][c]==3).mean()),*np.argwhere(c).mean(0)))
        a=np.roll(p[:-1],-1,0)-p[:-1]; q=p[:-1]; area=np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]); E+=[(k,*(u if area>0 else v),*(v if area>0 else u)) for u,v in zip(p[:-1],p[1:])]
print('from OpenStreetMap:')
for o in O:                                                                    # what the survey lacks
    if o['t']!='building': continue
    c=cover([o['g'][0]])>.5; n=int(c.sum()); new=c&(rid==0)&(out['kind']==0)
    if n<40 or new.sum()<.6*n: continue
    k+=1; h=o['h'] or {'渋谷マークシティEAST':96,'渋谷マークシティWEST':88}.get((o['name'] or '').replace(' ',''),14); rid[new]=k; roof[new]=np.median(out['h'][new])+h; print(k,o['name'],o['h'],h,n,int(new.sum()),np.round(np.argwhere(c).mean(0)))
    p=approximate_polygon(T(o['g'][0]),1.0); info.append((k,h,n,0,*np.argwhere(new).mean(0))); q=p[:-1]; area=np.sum(q[:,0]*np.roll(q[:,1],-1)-np.roll(q[:,0],-1)*q[:,1]); E+=[(k,*(u if area>0 else v),*(v if area>0 else u)) for u,v in zip(p[:-1],p[1:])]
out.update(lots=rid,roof=roof,edges=np.array(E,np.float32),info=np.array(info,np.float32))
np.savez_compressed(sys.argv[2],**out); print({k:v.shape for k,v in out.items()},out['h'].min(),out['h'].max())
