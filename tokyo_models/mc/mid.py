"""The ground of the humanities campus round Keio (west part) and up to Korea University (east part). It joins their heights and roads and holds the College of Medicine and hospital of Korea University (med.py)
and ball courts north of Keio, so that the campuses run into each other. The arrangement here is invented.
Region: x from the west edge, 32 + 480 + 64 wide; Keio stands inside it at (32, 231)."""
import os,sys,json,math; os.environ['CAMPUS']='mid'
import numpy as np
W0,W1,W2,DZ=32,480,64,231; X,Z=W0+W1+W2,699; HERE=os.path.dirname(os.path.abspath(__file__))
ROAD=[('residential',[(-6,268),(12,262),(20,236),(40,205),(70,134),(300,133),(500,133)]),('motorway',[(500,-6),(500,236)]),('service',[(363,133),(363,236)]),('residential',[(500,60),(540,44),(582,35)]),
      ('service',[(-6,455),(16,440),(38,419)]),('motorway',[(497,620),(497,705)]),('residential',[(42,620),(42,705)]),('service',[(500,376),(582,376)]),('service',[(500,601),(540,601),(545,640),(545,705)]),
      ('service',[(135,133),(135,118)]),('footway',[(331,133),(331,98)]),('footway',[(60,133),(60,215)]),('footway',[(410,196),(410,236)]),('footway',[(205,133),(205,231)]),('footway',[(60,212),(500,214)]),('footway',[(545,376),(545,601)]),('footway',[(530,50),(530,376)]),('footway',[(42,660),(497,660)]),('footway',[(14,262),(14,440)])]
def heights(D,ID):
    """heights of the neighbours along the seams"""
    soil=[ID[k] for k in ('grass_block','gray_concrete','polished_andesite','smooth_stone','light_gray_concrete','light_gray_wool','cobble') if k in ID]
    def h(e): v=[np.flatnonzero(np.isin(e[:,i],soil)) for i in range(e.shape[1])]; a=np.array([q.max()+1 if len(q) else np.nan for q in v],float); i=np.arange(len(a)); g=~np.isnan(a); return np.interp(i,i[g],a[g])
    k,u=[np.load(f'{D}/{m}_blocks.npy',mmap_mode='r') for m in ('keio','ku')]; E=np.full((X,Z),np.nan); x0,x1,z0,z1=W0,W0+W1-1,DZ,DZ+k.shape[2]-1
    a,b,c,d=h(k[0]),h(k[-1]),h(k[:,:,0].T),h(k[:,:,-1].T); E[0]=np.interp(np.arange(Z),[0,120,231,420,640,698],[26,24,20,10,8,8]); E[-1]=h(u[0])
    E[x0:x1+1,z0:z1+1]=12; E[x0-1,z0:z1+1]=E[x0,z0:z1+1]=a; E[x1+1,z0:z1+1]=E[x1,z0:z1+1]=b; E[x0:x1+1,z0-1]=E[x0:x1+1,z0]=c; E[x0:x1+1,z1+1]=E[x0:x1+1,z1]=d; return E
def mid(D):
    from facade import ID; from scipy import ndimage
    E=heights(D,ID); s=3; F=E[::s,::s].copy(); F[-1]=E[-1,::s]; T=np.where(np.isnan(F),20,F)
    for x in range(T.shape[0]): t=x/(T.shape[0]-1); T[x]=np.where(np.isnan(F[x]),F[0]*(1-t)+F[-1]*t,F[x])
    for _ in range(6000): P=np.pad(T,1,mode='edge'); T=np.where(np.isnan(F),(P[2:,1:-1]+P[:-2,1:-1]+P[1:-1,2:]+P[1:-1,:-2])/4,F)
    i=np.minimum(np.arange(0,X+6,6)//s,T.shape[0]-1); j=np.minimum(np.arange(0,Z+6,6)//s,T.shape[1]-1); np.savez_compressed(HERE+'/mid_dem.npz',e=((T[np.ix_(i,j)]-4)/1.5).astype(np.float32))
    json.dump(dict(size=[X,Z],zero=0.,building=[],road=[dict(cls=c,name='',pts=p) for c,p in ROAD],water=[],land=[],tree=[],point=[dict(cls='crossing',at=[500,180]),dict(cls='crossing',at=[180,133]),dict(cls='crossing',at=[545,376])],line=[]),open(HERE+'/mid_map.json','w'))
    import ntu_land as L,ntu as T_,keio as Q,med,sports; from ntu import dil,G
    L.EDGE=E; KE=Q.rect(W0,W0+W1-1,DZ,DZ+395); MM=med.masks(); built=np.zeros((X,Z),bool); pads=[]
    for n,m in MM.items(): built|=m; pads.append((m,med.PLAN[n][4]))
    cy=22; ct=Q.rect(392,452,16,116); pads.append((ct,cy)); fore=Q.rect(284,379,97,124); pads.insert(0,(fore,25)); front=Q.rect(66,236,116,124); pads.insert(0,(front,26)); terr=Q.rect(68,182,187,190); pads.append((terr,17)); bl=built|ct
    import urban; stay=KE|fore|front|Q.rect(66,186,186,206); UP=urban.plan(bl,pads,stay); built|=bl&~ct
    A=L.land(G,pads,bl|KE); H=A['H']; print('land',H.min(),H.max())
    for x,z in np.argwhere((fore|front)&~bl&~A['road']): G[x,H[x,z]-1,z]=ID['smooth_stone' if x%8==0 or z%8==0 else 'light_gray_concrete']; A['foot'][x,z]=True
    urban.draw(G,UP); med.build(A); sports.courts(G,392,16,cy,2,2)
    P=L.plant(G,A,bl|KE,dil(built,3)|dil(ct,2)|dil(KE,2)|fore|front|Q.rect(66,186,186,204)); print('trees',len(P))
    for x,z in ((W0+W1+6,364),(W0+W1+6,388),(560,364),(560,388),(292,120),(372,120),(80,121),(180,121)): Q.lamp(x,H[x,z],z)
    G[W0:W0+W1,:,DZ:DZ+396]=0; return G
