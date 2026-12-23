"""Mode Gakuen Cocoon Tower, Shinjuku (1 block = 1 m). Shape, storeys and the lens windows come from a plain structure of the user's
(three flat fronts, three bulging fronts with a tall lens window); this adds the lattice of open iron trapdoors, the bands of the windows
and the depth of the glass.
"""
import numpy as np, os
from scipy import ndimage
from facade import ID
P=int(os.environ.get('CELL','6'))
def honeycomb(u,y):
    """the lattice: two rows upright, then one step sideways a row until the lines meet half a cell further"""
    h=P//2; H=2*(h+1); v=y%H; r=v%(h+1); off=0 if v<h+1 else h
    k=(u-off)%P; k=min(k,P-k)
    return k==0 if r<2 else k==r-1
def modetower(base):
    f=np.load(base); a=f['a']; nm=[n.split(':')[1] for n in f['names']]
    conv={'air':0,'smooth_stone':ID['smooth_stone'],'black_stained_glass':ID['black_glass'],'cyan_stained_glass':ID['cyan_glass']}
    g=np.zeros(a.shape,np.uint8)
    for i,n in enumerate(nm): g[a==i]=conv[n]
    g=np.pad(g,((2,2),(0,3),(2,2))); X,Y,Z=g.shape; I=ID
    inside=np.stack([ndimage.binary_fill_holes(g[:,y]>0) for y in range(Y)],1); cx,cz=(np.argwhere(inside[:,62]).mean(0)+.5).astype(int)
    lens=np.isin(g,[I['cyan_glass']]); cr=np.ones((3,3),bool); cross=ndimage.generate_binary_structure(2,1)
    rim=ndimage.binary_dilation(lens,np.ones((3,3,3),bool))&(g==I['black_glass'])                        # the dark glass next to a window
    out=g.copy()
    for y in range(Y):
        m=inside[:,y]
        if not m.any(): continue
        # depth: an empty metre, dark glass, another empty metre, dark glass
        e=[m]
        for _ in range(5): e.append(ndimage.binary_erosion(e[-1],cr))
        for k in (2,4): q=e[k]&~e[k+1]&(out[:,y]==0); out[:,y][q]=I['black_glass']
        nx=m.any(1); xs=np.flatnonzero(nx)
        for x,z in np.argwhere(ndimage.binary_dilation(m,cross)&~m):
            ang=np.degrees(np.arctan2(z-cz,x-cx)); s=int(((ang+30)%360)//60)                       # six fronts: 0 east lens, 1 south-east, 2 south-west lens, 3 west, 4 north-west lens, 5 north-east
            sup=[(d,n) for d,n in (((-1,0),'e'),((1,0),'w'),((0,-1),'s'),((0,1),'n')) if m[x+d[0],z+d[1]]]
            ew=s in (0,3); pick=[q for q in sup if (q[0][1]==0)==ew]
            if not pick and s==3: pick=sup; ew=False
            if not pick: continue                                                                 # only panels that face the way their front faces
            d,n=pick[0]; u=(z-cz) if ew else (x-cx); w=lens[x+d[0],y,z+d[1]]
            if w:
                if y%5==0 and y%15: out[x,y,z]=I['plate']
                elif y%15==0: out[x+d[0],y,z+d[1]]=I['quartz']
                elif u%3==0: out[x,y,z]=I['light_gray_pane']
                continue
            if rim[x+d[0],y,z+d[1]] or honeycomb(u,y): out[x,y,z]=I['hatch_'+n]
    return out
