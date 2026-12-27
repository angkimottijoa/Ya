"""Plan and bird's-eye (plan oblique, seen from the south) pictures of the campus from its blocks. usage: campus_view.py <campus.npy> <out prefix>"""
import sys,numpy as np; import facade as f
from PIL import Image
G=np.load(sys.argv[1]); G=np.where(G==f.ID['light'],0,G); X,Y,Z=G.shape; K=['air']+f.KEYS
C=np.array([(255,255,255)]+[f.B[k][3] for k in f.KEYS],float); 
for k,c in (('grass_block',(132,168,92)),('water',(88,150,190)),('polished_andesite',(203,199,190)),('smooth_stone',(214,211,204)),('polished_diorite',(224,221,214)),('gray_concrete',(96,99,104)),('stone',(190,187,180)),('bricks',(188,98,76)),('white_concrete',(240,241,240))): C[f.ID[k]]=c
top=Y-1-np.argmax(G[:,::-1]>0,1); k=np.take_along_axis(G,top[:,None],1)[:,0]; sh=np.ones((X,Z)); 
for i in range(1,46): t=np.zeros((X,Z)); j=i//2; t[i:,j:]=top[:-i,:Z-j]; sh=np.where(t>top+i*1.15,.62,sh)                    # sun from the west-north-west
rng=np.random.default_rng(3); n=1+rng.normal(0,.018,(X,Z))
import campus as cp; own=np.load(sys.argv[1].replace('.npy','_own.npy')); names=list(cp.PLACE)+list(cp.PLOTS); ground=C[k].copy()
for i,n_ in enumerate(names,1):
    if n_ in cp.PLOTS: m=(own==i)&(top==0)&(k==f.ID['grass_block']); ground[m]=np.array(cp.COL[n_])*.55+115; m=(own==i)&(k==f.ID['smooth_stone']); ground[m]=(250,250,247)
p=ground*(sh*n)[...,None]*(1+.10*np.clip(top/60,0,1))[...,None]; Image.fromarray(np.clip(p,0,255).transpose(1,0,2).astype('uint8')).resize((X*3,Z*3),0).save(sys.argv[2]+'plan.png')
s=2; tz,ty=1.15,1.65; H=int(Z*tz+Y*ty)+8; im=np.zeros((H,X*s,3),np.uint8); im[:]=(226,236,243); q=[int(round(z*tz)) for z in range(Z+1)]; u=[int(round(y*ty)) for y in range(Y+2)]; base=int(Y*ty)
for z in range(Z):
    a=G[:,:,z]; front=G[:,:,z+1] if z<Z-1 else np.zeros_like(a); ys=np.flatnonzero((a>0).any(0))
    for y in ys:
        c=a[:,y]; m=c>0; up=G[:,y+1,z] if y+1<Y else np.zeros(X,np.uint8); tm=np.repeat(m&(up==0),s); fm=np.repeat(m&(front[:,y]==0),s); col=np.repeat(C[c],s,0); col=np.repeat(ground[:,z],s,0) if y==0 else col; shade=np.repeat(sh[:,z] if y>=0 else 1,s); r0=base+q[z]-u[y+1]; r1=base+q[z+1]-u[y+1]; r2=base+q[z+1]-u[y]
        im[r0:max(r1,r0+1),tm]=np.clip(col[tm]*np.where(np.repeat(top[:,z]==y,s),shade,.8)[tm][:,None]*1.03,0,255); im[r1:max(r2,r1+1),fm]=col[fm]*.80
im=im[max(int(np.argmax((im!=im[0,0]).any((1,2))))-4,0):]; print('cropped top',H-len(im)); Image.fromarray(im).save(sys.argv[2]+'bird.png'); print(im.shape)
