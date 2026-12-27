"""Plan and slanted overview of the NTU model from its blocks. usage: ntu_view.py <ntu_blocks.npy> <out prefix>"""
import sys,numpy as np,facade as f
from PIL import Image
G=np.load(sys.argv[1]); G=np.where(G==f.ID['light'],0,G); X,Y,Z=G.shape; C=np.array([(255,255,255)]+[f.B[k][3] for k in f.KEYS],float)
for k,c in (('grass_block',(120,158,80)),('water',(80,135,165)),('gray_concrete',(84,87,92))): C[f.ID[k]]=c
top=Y-1-np.argmax(G[:,::-1]>0,1); k=np.take_along_axis(G,top[:,None],1)[:,0]; sh=np.ones((X,Z))
for i in range(1,50): t=np.zeros((X,Z)); j=i//2; t[i:,j:]=top[:-i,:Z-j]; sh=np.where(t>top+i*1.1,.62,sh)                 # sun from the left
p=C[k]*sh[...,None]*(.86+.3*top/Y)[...,None]; Image.fromarray(np.clip(p,0,255).transpose(1,0,2).astype('uint8')).resize((X*2,Z*2),0).save(sys.argv[2]+'plan.png')
s=2; tz,ty=1.1,1.75; im=np.zeros((int(Z*tz+Y*ty)+8,X*s,3),np.uint8); im[:]=(214,228,240); q=[round(z*tz) for z in range(Z+1)]; u=[round(y*ty) for y in range(Y+2)]; base=int(Y*ty)
lo=np.argmax(G>0,1)
for z in range(Z):
    a=G[:,:,z]; fr=G[:,:,z+1] if z<Z-1 else np.zeros_like(a)
    for y in np.flatnonzero((a>0).any(0)):
        c=a[:,y]; m=c>0; up=G[:,y+1,z] if y+1<Y else np.zeros(X,np.uint8); tm=np.repeat(m&(up==0),s); fm=np.repeat(m&(fr[:,y]==0),s); col=np.repeat(C[c],s,0); l=np.repeat(np.where(top[:,z]==y,sh[:,z],.8),s)
        r0=base+q[z]-u[y+1]; r1=base+q[z+1]-u[y+1]; r2=base+q[z+1]-u[y]; im[r0:max(r1,r0+1),tm]=np.clip(col[tm]*l[tm][:,None]*1.05,0,255); im[r1:max(r2,r1+1),fm]=col[fm]*.82
Image.fromarray(im).save(sys.argv[2]+'bird.png'); print(im.shape)
