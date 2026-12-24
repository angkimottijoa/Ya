"""Shibuya Stream survey, step ortho; run in one folder with bldg_53393586.gml, b.gml (the building cut out of it) and its texture images"""
import pickle,numpy as np
from PIL import Image,ImageDraw
U=pickle.load(open('uv.pkl','rb')); T=np.radians(-42.2); a=np.array([np.cos(T),np.sin(T)]); v=np.array([-np.sin(T),np.cos(T)])
O=np.array([236,-252.]); im={u:np.asarray(Image.open(u).convert('RGB')) for u in {o[2] for o in U}}
Q=[(np.c_[(p[:,:2]-O)@a,(p[:,:2]-O)@v,p[:,2]],uv,u) for _,_,u,p,uv,_ in U]
allp=np.concatenate([q[0] for q in Q]); print('range',allp.min(0).round(1),allp.max(0).round(1))
PX=8; lim=60
def view(name,ax,sg):
    h,w=(int(184*PX),int(2*lim*PX)) if ax<2 else (2*lim*PX,2*lim*PX); D=np.full((h,w),-1e9); C=np.full((h,w,3),200,np.uint8)
    for p,uv,u in Q:
        if ax==2: x=p[:,0]; y=p[:,1]; d=p[:,2]
        else: r=(-1 if ax==0 else 1)*sg*-1; x=p[:,1-ax]*r; y=p[:,2]-60-0; y=p[:,2]-12; d=p[:,ax]*sg
        X=(x+lim)*PX; Y=(h-(y*PX)) if ax<2 else h-(y+lim)*PX
        x0,x1,y0,y1=[int(t) for t in (max(X.min(),0),min(X.max()+1,w),max(Y.min(),0),min(Y.max()+1,h))]
        if x1-x0<1 or y1-y0<1: continue
        gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); q=np.c_[gx.ravel(),gy.ravel()]; A=np.c_[X,Y,np.ones(len(X))]
        if np.linalg.matrix_rank(A-A.mean(0),tol=1)<2: continue
        m_=Image.new('L',(x1-x0,y1-y0)); ImageDraw.Draw(m_).polygon(list(zip(X-x0,Y-y0)),fill=1); ins=np.asarray(m_).ravel()>0; co=np.linalg.lstsq(A,np.c_[uv,d],rcond=None)[0]; z=np.c_[q,np.ones(len(q))]@co
        iy=q[:,1].astype(int); ix=q[:,0].astype(int); ok=ins&(z[:,2]>D[iy,ix]); I=im[u]; H,W=I.shape[:2]
        D[iy[ok],ix[ok]]=z[ok,2]; C[iy[ok],ix[ok]]=I[np.clip(((1-z[ok,1])*H).astype(int),0,H-1),np.clip((z[ok,0]*W).astype(int),0,W-1)]
    Image.fromarray(C).save(f'o_{name}.png'); np.save(f'd_{name}.npy',D)
view('front_mv',1,-1); view('back_pv',1,1); view('side_pu',0,1); view('side_mu',0,-1); view('top',2,1)
