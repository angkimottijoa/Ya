"""Mode Gakuen Cocoon Tower, Shinjuku (1 block = 1 m). Shape, storeys and the lens windows come from a plain structure of the user's
(three flat fronts, three bulging fronts with a tall lens window); this adds the lattice of open iron trapdoors, the bands of the windows
and the depth of the glass.
The lattice is laid out along the wall itself (metres along the smoothed outline, from the middle of each flat front), not along the axes
of the world, so it stays whole when a slanted front is seen square on; where the wall steps, the panel turns with it.
"""
import numpy as np, os
PEN=float(os.environ.get('PEN','.3'))                                       # how much a panel's broad side is preferred where the wall steps
from scipy import ndimage
from skimage.measure import find_contours
from facade import ID
def dense(u,y):
    """panels two rows tall: every second metre, then every fourth, then every second, then the fourths between; the gaps are plus signs"""
    b=(y//2)%4
    return u%2==1 if b%2==0 else u%4==(0 if b==1 else 2)
def honeycomb(u,y):
    """large cells: two rows upright, then one step sideways a row until the lines meet half a cell further"""
    v=y%8; r=v%4; k=(u-(0 if v<4 else 3))%6; k=min(k,6-k)
    return k==0 if r<2 else k==r-1
SIDES=(((-1,0),'e'),((1,0),'w'),((0,-1),'s'),((0,1),'n'))                        # where the wall is, seen from the panel, and the way the panel faces
def outline(f,cx,cz):
    """smooth outline of a storey (f: the plan, blurred over the rows around it): points, metres along it, the total, and the angle seen from the middle"""
    c=max(find_contours(np.pad(f,1),.5),key=len)[:-1]-1
    c=np.stack([ndimage.gaussian_filter1d(c[:,i],2.2,mode='wrap') for i in (0,1)],1)
    c=np.concatenate([c+(np.roll(c,-1,0)-c)*t for t in np.arange(0,1,.1)],1).reshape(-1,2); s=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    return c,s,s[-1]+np.hypot(*(c[0]-c[-1])),np.arctan2(c[:,1]-cz,c[:,0]-cx)
def modetower(base):
    f=np.load(base); a=f['a']; nm=[n.split(':')[1] for n in f['names']]
    conv={'air':0,'smooth_stone':ID['smooth_stone'],'black_stained_glass':ID['black_glass'],'cyan_stained_glass':ID['cyan_glass']}
    g=np.zeros(a.shape,np.uint8)
    for i,n in enumerate(nm): g[a==i]=conv[n]
    g=np.pad(g,((2,2),(0,3),(2,2))); X,Y,Z=g.shape; I=ID
    inside=np.stack([ndimage.binary_fill_holes(g[:,y]>0) for y in range(Y)],1)
    cr=np.ones((3,3),bool); lens=g==I['cyan_glass']; rim=ndimage.binary_dilation(lens,np.ones((3,3,3),bool))&~lens; out=g.copy()
    # the middle: where the axes of the three flat fronts meet (the west front runs along x, so its middle row is the axis)
    cx,cz=np.argwhere(inside[:,62]).mean(0); w=np.flatnonzero(inside[np.flatnonzero(inside[:,62].any(1))[0],62]); cz=(w[0]+w[-1])/2
    soft=ndimage.gaussian_filter1d(inside.astype(float),2.5,axis=1,mode='nearest'); FL=(180,60,-60); wall={}
    for y in range(Y):
        m=inside[:,y]
        if not m.any(): continue
        e=[m]                                                                                     # depth: an empty metre, dark glass, another empty metre, dark glass
        for _ in range(5): e.append(ndimage.binary_erosion(e[-1],cr))
        for k in (2,4): q=e[k]&~e[k+1]&(out[:,y]==0); out[:,y][q]=I['black_glass']
        faces=[(x,z,x+d[0],z+d[1],n) for x,z in np.argwhere(ndimage.binary_dilation(m)&~m) for d,n in SIDES if m[x+d[0],z+d[1]]]
        c,s,L,an=outline(soft[:,y] if (soft[:,y]>.5).sum()>20 else m.astype(float),cx,cz)
        mid=np.array([[(x+p)/2,(z+q)/2] for x,z,p,q,n in faces]); at=s[np.argmin(((mid[:,None]-c[None])**2).sum(-1),1)]
        for ang in FL+(0,120,-120):
            t=np.radians(ang); i=np.argmin(np.abs(np.angle(np.exp(1j*(an-t))))); u=(at-s[i]+L/2)%L-L/2
            wall[y,ang]={f:(u[j],0 if abs(np.cos(t)*(f[0]-f[2])+np.sin(t)*(f[1]-f[3]))>.6 else PEN) for j,f in enumerate(faces) if abs(u[j])<L/6+.5}
        for x,z,p,q,n in faces:
            if lens[p,y,q]:
                if y%15==0: out[p,y,q]=I['quartz']
                elif y%5==0: out[x,y,z]=I['plate']
            elif y>150 and rim[p,y,q] and min(abs(np.angle(np.exp(1j*(np.arctan2(q-cz,p-cx)-np.radians(t))))) for t in FL)<.42: out[x,y,z]=I['hatch_'+n]     # frame of the small windows
    def best(w,k):
        c=[(abs(v[0]-k)+v[1],f) for f,v in w.items() if abs(v[0]-k)<=.8]
        return min(c) if c else None
    for y in range(0,Y,2):
        for ang in FL:                                                                            # both rows of a panel stay on one line wherever the wall allows it
            a_,b_=wall.get((y,ang),{}),wall.get((y+1,ang),{}); both={f:((a_[f][0]+b_[f][0])/2,a_[f][1]) for f in a_ if f in b_}
            for k in range(-40,41):
                p0,p1=[(dense if ang==180 else honeycomb)(k,r) for r in (y,y+1)]                  # the front that runs straight along the axis gets the dense pattern
                if not (p0 or p1): continue
                lo,hi,one=best(a_,k) if p0 else None,best(b_,k) if p1 else None,best(both,k) if p0 and p1 else None
                if one and lo and hi and one[0]<min(lo[0],hi[0])+.75: lo=hi=one
                for r,c_ in ((y,lo),(y+1,hi)):
                    if c_:
                        x,z,p,q,n=c_[1]
                        if not lens[p,r,q] and out[x,r,z]==0: out[x,r,z]=I['hatch_'+n]
    for (y,ang),w in wall.items():
        if ang in FL or y%5==0: continue
        for k in range(-12,13,3):
            c_=best(w,k)
            if c_ and lens[c_[1][2],y,c_[1][3]] and out[c_[1][0],y,c_[1][1]]==0: out[c_[1][0],y,c_[1][1]]=I['light_gray_pane']
    return out
