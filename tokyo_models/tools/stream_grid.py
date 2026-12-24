"""Shibuya Stream survey, step grid; run in one folder with bldg_53393586.gml, b.gml (the building cut out of it) and its texture images"""
import numpy as np,json
from PIL import Image
from scipy import ndimage
Zt=[181.5,175.5,171.4,166.5]+[round(162.2-4.2421*i,2) for i in range(20)]+[76.4,71.6,68.4,65.1,61.8,58.5,53.6,47.5,41.2]      # storey lines above the pavement
F={'back_pv':(-37.5,38),'side_pu':(-23,17),'front_mv':(-38,37.5),'side_mu':(-17,23)}
out={}
def otsu(v):
    h,b=np.histogram(v,64); c=(b[1:]+b[:-1])/2; w=np.cumsum(h); m=np.cumsum(h*c); t=(m[-1]*w-m*w[-1])**2/np.maximum(w*(w[-1]-w),1); return c[np.argmax(t)]
sheets=[]
for n,(c0,c1) in F.items():
    im=np.asarray(Image.open(f'o_{n}.png')).astype(float); a=im.mean(2); W=120; g=np.full((182,W),'.',object); x0=int((c0+60)*8); x1=int((c1+60)*8)
    row=lambda z:int(round(1472-z*8)); prof=[]
    for t,b in zip(Zt[:-1],Zt[1:]):
        h=t-b; band=0 if t>172 or b<53 else 1.7 if h>3.8 else 1.3
        r0,r1=row(t-band-.3),row(b+.6); prof.append(np.median(ndimage.uniform_filter(a,(1,5))[r0:r1,x0:x1],0) if band==0 else np.percentile(a[r0:r1,x0:x1],40,0))
    prof=np.array(prof); 
    for i,(t,b) in enumerate(zip(Zt[:-1],Zt[1:])):
        lo,hi=max(i-3,0),min(i+4,len(prof)); p=prof[i]; th=otsu(prof[lo:hi].ravel()); m=ndimage.binary_opening(ndimage.binary_closing(p>th,np.ones(3)),np.ones(5))
        y1,y0=int(round(t)),int(round(b)); 
        lab,k=ndimage.label(m); y=np.arange(y0,y1)
        for r in y: g[r,int(round(c0+60)):int(round(c1+60))]='W'
        if t<172 and b>53: g[y1-1,int(round(c0+60)):int(round(c1+60))]='B'
        if b<53: 
            for r in y: g[r,int(round(c0+60)):int(round(c1+60))]='O'
            rr=im[row(t-.6):row(b+.8),x0:x1]; e=ndimage.uniform_filter1d(np.median(rr[...,1]-rr[...,2],0),7); G=ndimage.binary_opening(e>-2,np.ones(7)); l2,k2=ndimage.label(G)
            for q in range(1,k2+1):
                s=np.where(l2==q)[0]; u=int(round((s[0]+x0)/8)); w=min(max(1,int(round(len(s)/8))),3); g[y0:y1,u:u+w]='G'
        for q in range(1,k+1):
            s=np.where(lab==q)[0]; w=len(s)/8
            if w<.6: continue
            u=(s[0]+x0)/8; w_=max(1,int(round(w))); u_=int(round(u+w/2-w_/2)); g[y0:y1,u_:u_+w_][g[y0:y1,u_:u_+w_]!='G' if b<53 else slice(None)]='P'
    out[n]=g
    C=dict(P=(205,212,212),B=(120,145,155),W=(45,65,85),G=(80,110,50),O=(25,35,50))
    C['.']=(200,200,200); s=np.array([[C[k] for k in r] for r in g[41:182][::-1]],np.uint8); s=np.asarray(Image.fromarray(s).resize((W*8,141*8),0)); p=np.asarray(Image.open(f'o_{n}.png'))[16:16+141*8]
    sheets.append(np.concatenate([p[:,x0-8:x1+8],s[:,x0-8:x1+8]],1))
h=max(s.shape[0] for s in sheets); Image.fromarray(np.concatenate([sheets[0],sheets[1]],1)).save('g1.png'); Image.fromarray(np.concatenate([sheets[2],sheets[3]],1)).save('g2.png')
np.savez('grid.npz',**{k:v.astype('U1') for k,v in out.items()}); print([s.shape for s in sheets])
