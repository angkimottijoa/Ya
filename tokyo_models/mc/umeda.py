"""Umeda Sky Building (Osaka), 1 block = 1 m, from the refined SketchUp model (umeda/build.py writes mesh.npz).

voxels(mesh) turns the model into solid cells with the material and the wall direction of the nearest surface.
Curtain wall: four panes of stained glass one behind the other, then an empty inside, no solid block behind them, one tone from top to bottom; one block in
front of the glass hangs a grid of iron chains, tall rectangles 3 wide and 4 high. White walls carry the same chains as panel joints,
with windows set back one block; round windows are 3 x 3 with stairs in the corners.
Steelwork (lift shafts, escalator tubes, bridge) is built by hand: wall posts for the uprights, stairs for chords and cross braces.
"""
import numpy as np, sys, os
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.measure import points_in_poly
from facade import World, rnd, CROSS, ID
CX,CZ,OX,OZ=64.75,32,62,32                                                             # block 0 of the model's axes; z runs south = -y
WHITE='quartz'
# four panes one behind the other and no solid block at all; neighbours differ, because two equal glass blocks that touch are drawn as one
GL=os.environ.get('GL','cyan_glass,blue_glass,black_glass,gray_glass').split(',')      # one tone from top to bottom, from the outer pane inwards
TUBES=('Umeda_Escalator','Umeda_Brace')

def voxels(path):
    d=np.load(path); V=d['v'].copy(); f=d['f']; n=d['n']; m=d['m']; o=np.r_[0,np.cumsum(n)]; V=np.stack([V[:,0]+OX,V[:,2]+1,-V[:,1]+OZ],1)
    names=list(np.unique(m)); P=[];K=[];N=[];F=[]
    for i in range(len(n)):                                                    # an even net of points on every face, also on faces with notches
        q=V[f[o[i]:o[i+1]]]; e=sum(np.cross(q[j]-q[0],q[j+1]-q[0]) for j in range(1,len(q)-1)); a=np.linalg.norm(e)
        if a<1e-6: continue
        e=e/a; w=int(np.argmax(abs(e))); u=[k for k in range(3) if k!=w]; h=q[:,u]; lo,hi=h.min(0),h.max(0); st=.2*max(abs(e[w]),.5)
        c=np.stack(np.meshgrid(*[lo[k]+(hi[k]-lo[k])*(np.arange(t:=int((hi[k]-lo[k])/st)+1)+.5)/t for k in (0,1)]),-1).reshape(-1,2); c=c[points_in_poly(c,h)]
        l=np.concatenate([a_+(b_-a_)*np.linspace(0,1,int(np.linalg.norm(b_-a_)/.25)+2)[:,None] for a_,b_ in zip(q,np.roll(q,-1,0))])     # and along its edges
        p=np.zeros((len(c),3)); p[:,u]=c; p[:,w]=q[0,w]-((c-q[0,u])@e[u])/e[w]; F.append(l); P.append(p); K.append(np.full(len(p),names.index(m[i]))); N.append(np.tile(e,(len(p),1)))
        for j in range(1,len(q)-1):                                            # plain fans as well: they close the notches, only used to find the inside
            A,B,C=q[0],q[j],q[j+1]; k=int(max(np.linalg.norm(B-A),np.linalg.norm(C-B),np.linalg.norm(A-C))/.3)+1; g_=np.arange(k+1)/k; g1,g2=np.meshgrid(g_,g_); t=g1+g2<=1+1e-9; F.append(A+(B-A)*g1[t][:,None]+(C-A)*g2[t][:,None])
    F=np.concatenate(F); P,K,N=np.concatenate(P),np.concatenate(K),np.concatenate(N)
    X,Y,Z=124,176,64; g=np.zeros((2*X,2*Y,2*Z),bool); c=np.clip((np.concatenate([P,F])*2).astype(int),0,np.array(g.shape)-1); g[tuple(c.T)]=1
    g[:,:2]=1; air,_=ndimage.label(~g); out=air==air[0,-1,0]; s=(~out).reshape(X,2,Y,2,Z,2).sum((1,3,5)); solid=s>=5; solid[:,0]=False
    # the lattice parts close the openings they pass through, but are built by hand: take them out again
    x,y,z=[i+.5 for i in np.indices(solid.shape)]; cut=(x>39)&(x<51)&(y>30)&(y<136)&(z>7.5)&(z<12)|(x>75)&(x<84)&(y>26)&(y<81.5)&(z>45)&(z<51)|(x>39.3)&(x<90)&(y>85)&(y<95)&(z>28)&(z<36)
    for a,b in (((50.4,140.4,16.8),(78.4,161.6,35.4)),((46.6,140.4,20.8),(67.2,161.2,46.2))):
        a,b=np.array(a),np.array(b); u=b-a; q=np.clip(((x-a[0])*u[0]+(y-a[1])*u[1]+(z-a[2])*u[2])/(u@u),0,1); cut|=(np.hypot(x-a[0]-q*u[0],z-a[2]-q*u[2])<4)&(abs(y-a[1]-q*u[1])<5)&(y<157)
    solid&=~cut; thin=solid&~ndimage.binary_opening(solid,np.ones((2,2,2))); solid&=~(thin&(x>41)&(x<89)&(y>70)&(y<157.5)); big=ndimage.binary_opening(solid,np.ones((3,3,3))); solid&=~(~big&(x>40)&(x<90)&(y>130)&(y<157)&~((x<56)&(z<23)))     # stubs of braces thinner than a block
    t=np.isin(K,[names.index(q) for q in TUBES if q in names]); P,K,N=P[~t],K[~t],N[~t]
    return solid,P,K,N,names,V

def umeda(path,debug=False):
    solid,P,K,N,names,V=voxels(path); X,Y,Z=solid.shape; W=World(solid.shape); W.g=np.zeros(solid.shape,W.g.dtype); G=W.g; I=ID
    pad=np.pad(solid,1); pad[:,0]=True; sh=lambda d: pad[1+d[0]:1+d[0]+X,1+d[1]:1+d[1]+Y,1+d[2]:1+d[2]+Z]
    DIR=[(1,0),(-1,0),(0,1),(0,-1)]
    # ---- one tree per direction, so a cell at a corner still knows the material of each of its faces
    mat={}
    for d in DIR:
        cells=np.argwhere(solid&~sh((d[0],0,d[1]))); w=(np.abs(N[:,0]*d[0]+N[:,2]*d[1])>.45); t=cKDTree(P[w]); dist,i=t.query(cells+.5+.5*np.array((d[0],0,d[1])),k=5,workers=-1,distance_upper_bound=2.2); kk=np.r_[K[w],0]; ok=np.isfinite(dist[:,0])
        a=np.full(solid.shape,-1,np.int8); votes=np.stack([((kk[i[ok]]==q)&np.isfinite(dist[ok])).sum(1) for q in range(len(names))],1); a[tuple(cells[ok].T)]=votes.argmax(1); mat[d]=a
    for x,y,z in np.argwhere(solid): G[x,y,z]=I['black_glass']
    # tops and undersides
    top=solid&~sh((0,1,0)); bot=solid&~sh((0,-1,0)); G[top]=I['smooth_stone']; G[bot]=I['smooth_stone']
    side=np.zeros(solid.shape,bool)
    for d in DIR: side|=solid&~sh((d[0],0,d[1]))
    chain={}
    def put(x,y,z,k): 
        if 0<=x<X and 0<y<Y and 0<=z<Z: G[x,y,z]=I[k] if k else 0
    def hang(x,y,z,k):                                                          # chains only hang in free air
        if 0<=x<X and 0<y<Y and 0<=z<Z and not solid[x,y,z] and chain.get((x,y,z))!='chain_y': chain[x,y,z]=k
    M=lambda n: names.index(n) if n in names else -9
    GLASS={M('Umeda_Windows'),M('Umeda_Windows5')}; ROUND=M('Umeda_Windows_Round'); STRIP={M('Umeda_Windows1'),M('Umeda_Windows2')}; PAIR={M('Umeda_Windows_Single'),M('Umeda_Windows4')}; LOW=M('Umeda_Lower')
    COL={M('_Red_'):'red_wool',M('_Yellow_'):'yellow_wool',M('_RoyalBlue_1'):'blue_wool'}
    for x,y,z in np.argwhere(bot):                                             # platform from below: white rim, then beige tiles 4 x 4
        q=np.hypot(x+.5-CX,z+.5-CZ)
        if y>140 and 38<x<92: G[x,y,z]=I['quartz' if q<21 else 'polished_andesite' if x%4==0 or z%4==0 else 'poplar_stone']
    for a in mat.values():                                                     # bands of portholes on the towers: 3 rows for the circles and a white one above
        for x,y,z in np.argwhere(a==ROUND):
            if y<140 and a[x,y-1,z]!=ROUND: up=a[x,y+1:y+4,z]; up[up>=0]=ROUND
    pending=[]; xs,zs=np.indices((X,Z))+.5; rad=np.hypot(xs-CX,zs-CZ)
    for d in DIR:
        a=mat[d]; ax=2 if d[0] else 0; al='chain_z' if d[0] else 'chain_x'; st=[(2,3) if d[0] else (0,1)][0]
        for y in range(1,Y):
            for pl in range(X if d[0] else Z):
                row=a[pl,y,:] if d[0] else a[:,y,pl]
                if (row<0).all(): continue
                e=np.flatnonzero(np.diff(np.r_[-2,row,-2])); 
                for s0,s1 in zip(e[:-1],e[1:]):
                    k=row[s0]; L=s1-s0
                    if k<0: continue
                    for v in range(s0,s1):
                        j=v-s0; x,z=(pl,v) if d[0] else (v,pl); C=lambda q:(x-d[0]*q,z-d[1]*q); ox,oz=x+d[0],z+d[1]; r=y%4; f=y//4
                        lay=lambda q,b: pending.append((q,C(q)[0],y,C(q)[1],b))
                        if k in GLASS:
                            ring=y>150 and rad[x,z]<26            # only glass, pane behind pane, nothing pale inside: that gives the deep colour
                            for q,b in enumerate(GL): lay(q,b)
                            if ring and top[x,y,z] and y>=171: lay(0,'smooth_stone')
                            if ring:
                                if int(np.degrees(np.arctan2(z+.5-CZ,x+.5-CX))+360)%15<3: lay(0,'post') if y>168 and rad[x,z]<20.5 and not top[x,y,z] else None
                            elif (v-(1 if d[0] else 0))%3==0: hang(ox,y,oz,'chain_y')
                            elif r==0: hang(ox,y,oz,al)
                        elif k==LOW:
                            if y>=9: 
                                at_=lambda yy,vv:a[(pl,yy,vv) if d[0] else (vv,yy,pl)]==k; c0=v-(v%5-2); wi=y in(10,11) and v%5 in(2,3) and all(at_(yy,vv) for yy in(9,12) for vv in (c0-1,c0,c0+1,c0+2)); lay(0,None if wi else WHITE)
                                if wi: lay(1,'cyan_glass'); lay(2,'gray_glass'); lay(3,'black_glass')
                                if y==9: hang(ox,y,oz,al)
                            else:                                              # colonnade: white piers, a deep dark shop front behind them
                                pier=v%6 in(0,1)
                                lay(0,WHITE if pier else None); lay(1,WHITE if pier and y<9 else None); lay(2,'gray_glass' if y<7 else 'black_glass'); lay(3,'lamp' if y==6 and v%6==3 else 'polished_deepslate')
                                if y==8 and not pier: lay(0,'arch0' if v%6==5 and not d[0] else 'arch1' if v%6==2 and not d[0] else 'arch2' if v%6==5 else 'arch3' if v%6==2 else WHITE)
                        elif k in STRIP or k in PAIR or k==ROUND:
                            win=False; joint=False
                            full=all(y+q<Y and a[(pl,y+q,v) if d[0] else (v,y+q,pl)]==k and not top[x,y+q,z] for q in range(5-r)) and a[(pl,y-r+2,v) if d[0] else (v,y-r+2,pl)]==k
                            deck=y>155 and not d[0]                              # the platform's two window rows with a tan line between them
                            if k==ROUND:                                         # 3 x 3 with stairs in the corners: round windows
                                b=y-min_y(a,pl,v,y,d,k); ref=a[pl,y-b+1,:] if d[0] else a[:,y-b+1,pl]; u0=u1=v
                                while ref[u0-1]==k: u0-=1
                                while ref[u1+1]==k: u1+=1
                                N_=u1-u0+1; c=(v-u0-((N_-1)%4)//2)%4; q=v-u0-c; L=N_
                                if b<3 and c and 0<=q and q+4<=L:
                                    if c!=2 and b!=1: lay(0,('arch' if b else 'qst')+str(st[1] if c==1 else st[0]))
                                    else: lay(0,None)
                                    lay(1,'cyan_glass'); lay(2,'blue_glass'); lay(3,'black_glass')
                                else: lay(0,'white_terracotta' if deck and b==3 else WHITE); hang(ox,y,oz,'chain_y') if c==0 else None
                                continue
                            if deck:
                                c=(j-(L%4)//2)%4; b=y-159; win=c in(1,2) and b in(5,6) and 1<=j-(c-1)<L-2; joint=c==0
                                if b==4: r=1
                            elif k in STRIP and L<=12:
                                same=all((lambda w:w[s0]==k and w[s1-1]==k and (s0==0 or w[s0-1]!=k) and (s1>=len(w) or w[s1]!=k))(a[pl,y-r+q,:] if d[0] else a[:,y-r+q,pl]) for q in (2,3))
                                c=(x-32 if x<62 else x-95) if d[1] else j-(L//2-1); win=c in(0,1) and r in(2,3) and L>4 and same; joint=c in(-2,3) and L>6
                            else: c=(j-(L%4)//2)%4; win=c in(1,2) and r in(2,3) and full and 1<=j-(c-1)<L-2; joint=c==0
                            lay(0,None if win else WHITE)
                            if win: lay(1,'cyan_glass'); lay(2,'gray_glass'); lay(3,'black_glass')
                            elif joint: hang(ox,y,oz,'chain_y')
                            elif r==0: hang(ox,y,oz,al)
                        elif k in COL: lay(0,COL[k])
                        else:                                                  # plain white panels
                            lay(0,WHITE)
                            if names[k]=='Umeda_Windows_Single1':
                                if v%4==0: hang(ox,y,oz,'chain_y')
                                elif r==0: hang(ox,y,oz,al)
    for q,x,y,z,b in sorted(pending,key=lambda t:-t[0]):                       # outer layers win over the inner layers of the next wall
        if 0<=x<X and 0<=z<Z and solid[x,y,z] and not (q and (side[x,y,z] or top[x,y,z])): put(x,y,z,b)
    # corners of the chain grid
    for y in range(1,Y-1):
        q=solid[:,y]; e=np.pad(q,1); c=lambda a,b:e[1+a:1+a+X,1+b:1+b+Z]
        for a,b in ((1,1),(1,-1),(-1,1),(-1,-1)):
            for x,z in np.argwhere(~q&c(-a,-b)&~c(-a,0)&~c(0,-b)):
                if ((x-a,y,z) in chain or (x,y,z-b) in chain) and mat[(a,0)][x-a,y,z-b]>=0: chain[x,y,z]='chain_y'
    for (x,y,z),k in chain.items():
        if G[x,y,z]==0: G[x,y,z]=I[k]
    inner=solid.copy()                                                         # nothing is seen behind the dark backing: leave it hollow
    inner=ndimage.binary_erosion(solid,np.ones((3,3,3)),iterations=len(GL),border_value=1); G[inner]=0; G[top&side&(rad[:,None,:]<26)&(rad[:,None,:]>17.5)&(np.arange(Y)[None,:,None]>157)&(np.arange(Y)[None,:,None]<171)&np.isin(G,[I['smooth_stone']])]=I['light_blue_glass']
    # ---- vaults and other round roofs: stairs instead of whole steps
    w=(abs(N[:,1])>.15)&(abs(N[:,1])<.97)&(P[:,1]>140); t=cKDTree(P[w]); c=np.argwhere(top&side); dd,_=t.query(c+.5,distance_upper_bound=1.); nm=M('Umeda_Windows')
    for (x,y,z),q in zip(c,dd):
        if not np.isfinite(q): continue
        fr=[i for i,d in enumerate(DIR) if not solid[x+d[0],y,z+d[1]]]
        if len(fr)==1 and solid[x,y-1,z]:
            i=fr[0]; d=DIR[i]
            if solid[x-d[0],y,z-d[1]] and mat[d][x,y,z]!=nm: put(x,y,z,'qst'+str((1,0,3,2)[i]))
    steel(put,G,solid,I); extras(put,G,solid,mat,M,I,chain)
    return (G,mat,names) if debug else G
def min_y(a,pl,v,y,d,k):
    while (a[pl,y-1,v] if d[0] else a[v,y-1,pl])==k: y-=1
    return y

ST=lambda up,i: ('arch_gray' if up else 'qst_gray')+str(i)
def frame(put,x0,x1,y0,y1,z0,z1,dark=True):
    """steel lattice shaft: posts at the corners, a ring of stairs' height at every joint, crossed stairs in between, glass behind"""
    BL,PO,SS=('polished_deepslate','post_dark',lambda u,i:('arch_dark' if u else 'qst_dark')+str(i)) if dark else ('polished_andesite','post_gray',ST)
    for axis,lo,hi,pl,inn in (('x',x0,x1,z0,1),('x',x0,x1,z1,-1),('z',z0,z1,x0,1),('z',z0,z1,x1,-1)):
        n=hi-lo-1; parts=max(1,round(n/6)); cuts=[lo+round(i*(hi-lo)/parts) for i in range(parts+1)]; H=max(4,cuts[1]-cuts[0])
        for y in range(y0,y1+1):
            r=(y-y0)%H
            for v in range(lo,hi+1):
                at=(lambda q:(v,pl+inn*q)) if axis=='x' else (lambda q:(pl+inn*q,v)); b=None
                i=max(j for j in range(parts+1) if cuts[j]<=v) if v<hi else parts-1; p,q=cuts[i],cuts[i+1]; w=q-p
                if v in cuts: b=BL if r==0 else PO
                elif r==0 or y==y1: b=BL
                else:
                    u=(v-p)/w*H; pos,neg=(0,1) if axis=='x' else (2,3)          # stair rising towards + and towards -
                    if abs(u-r)<=.5*H/w: b=SS(False,pos) if r<=H/2 else SS(True,neg)
                    elif abs(H-u-r)<=.5*H/w: b=SS(False,neg) if r<=H/2 else SS(True,pos)
                x,z=at(0); put(x,y,z,b)
                if dark and v not in(lo,hi): x,z=at(1); put(x,y,z,'cyan_glass')
    for y in range(y0,y1+1):                                                   # the tall one is a glazed lift shaft with lit landings, the short one is open steel
        for x in range(x0+2,x1-1):
            for z in range(z0+2,z1-1): put(x,y,z,('sea_lantern' if y%8==4 else 'black_glass' if y%8 else 'black_glass') if dark else ('smooth_stone' if y%8==0 else 'light_gray_glass' if x in(x0+3,x1-3) else None))
def tube(put,G,solid,I,a,b):
    """sloping escalator tube between two points: white chords, posts and cross braces, pale glass, steps inside"""
    a,b=np.array(a,float),np.array(b,float); u=b-a; H=np.hypot(u[0],u[2]); e=np.array((u[0],0,u[2]))/H; s=np.array((-e[2],0,e[0])); up=0 if abs(e[0])>abs(e[2]) else 2; i=(0 if e[0]>0 else 1) if up==0 else (2 if e[2]>0 else 3); back=(1,0,3,2)[i]
    lo=np.floor(np.minimum(a,b)-4).astype(int); hi=np.ceil(np.maximum(a,b)+4).astype(int); C={}; FL=set()
    for x in range(lo[0],hi[0]):
        for z in range(lo[2],hi[2]):
            q=np.array((x+.5,0,z+.5))-a*(1,0,1); t=q@e; l=q@s
            if not 0<=t<=H or abs(l)>3: continue
            c=a[1]+u[1]*t/H
            for y in range(int(c-5),int(c+6)):
                v=y+.5-c
                if abs(v)<=3.2: C[x,y,z]=(t,l,v); FL.add((x,z))
    L=lambda x,z:(np.array((x+.5,0,z+.5))-a*(1,0,1))@s
    for (x,y,z),(t,l,v) in C.items():
        if solid[x,y,z]: continue
        side=any((x+d,z+f) not in FL for d,f in ((1,0),(-1,0),(0,1),(0,-1)) if abs(L(x+d,z+f))>3) ; base=(x,y-1,z) not in C; roof=(x,y+1,z) not in C; k=None; r=t%7; m=(v+3.2)/6.4*7
        if side:
            if base or roof: k='polished_andesite'
            elif r<1: k='post_gray'
            elif abs(7-m-r)<.62: k=ST(False,back)
        elif (roof or base) and r<1.1: k='polished_andesite'
        elif abs(l)<2.4 and abs(v)<2.4: k='deepslate_tiles'                     # the escalator's own dark tube
        if k: put(x,y,z,k)
def steel(put,G,solid,I):
    q=lambda x,y,z:(x+OX,z+1,-y+OZ)                                            # model metres -> blocks
    frame(put,39,50,30,136,8,12)                                               # tall lift shaft, up to the escalators
    frame(put,75,83,26,81,46,50,False)                                               # short shaft on the other side
    tube(put,G,solid,I,q(-11.6,15.2,139.4),q(16.4,-3.4,160.6)); tube(put,G,solid,I,q(-15.4,11.2,139.4),q(5.2,-14.2,160.2))
    # bridge between the towers, mirrored about its middle: a low truss with 3 x 3 braces from end to end and a flat bow above the middle
    def set_(x,y,z,k):
        if not solid[x,y,z] and G[x,y,z]==0: put(x,y,z,k)
    P='polished_andesite'
    for x in range(37,94):
        s=1 if x>=66 else -1; j=x-66 if s>0 else 65-x; p=j%4; out,inn=(1,0) if s>0 else (0,1)     # j counts from the middle; out: a stair that falls towards the end
        a=93 if j<=6 else 92 if j<=11 else 91 if j<=15 else 0
        for z in range(29,35):
            e=z in(29,34)
            set_(x,86,z,P if e else 'gray_terracotta'); set_(x,90,z,P if e else None if a else 'light_gray_glass')
            if not e and a and j not in(6,11,15): set_(x,a,z,'light_gray_glass')
            for y in range(87,max(a,90)):
                if y==90: continue
                if e:
                    if p==3: set_(x,y,z,'post_gray')
                    elif y<90 and y-87==2-p: set_(x,y,z,ST(False,out))        # braces lean towards the middle
                elif z in(30,33): set_(x,y,z,'light_gray_glass')
            if e and a:
                if j in(6,11,15): set_(x,a,z,ST(False,out))                    # the bow steps down on stairs, with an upside-down one under each step
                else: set_(x,a,z,P)
                if j in(5,10): set_(x,a-1,z,ST(True,inn))
def extras(put,G,solid,mat,M,I,chain):
    for z in (13,24,40,51):                                                    # white struts from the towers up to the platform
        for s in (0,1):
            for q in range(10):
                x=40+q if not s else 89-q; y=147+q; i=0 if not s else 1
                for zz in (z,z+1):
                    for yy,k in ((y,'qst'+str(i)),(y-1,'arch'+str(1-i))):
                        if 0<yy<solid.shape[1] and not solid[x,yy,zz] and G[x,yy,zz]==0: put(x,yy,zz,k)
    # thin white fins on the glass, the same on both long fronts (the building is symmetric under half a turn), and a pinkish post beside each pier
    Z=solid.shape[2]; B=M("Umeda_Windows"); H=lambda x,z,t:(x,z) if not t else (int(2*CX)-1-x,2*CZ-1-z)
    for t in (0,1):
        d=(0,1) if not t else (0,-1); a=mat[d]
        def at(x,y,k,only=B):
            for z in range(Z-1,Z//2,-1):
                xx,zz=H(x,z,t)
                if solid[xx,y,zz]:
                    if a[xx,y,zz]==only or only is None: put(xx,y,zz+d[1],k) if k!='white_terracotta' else put(xx,y,zz,k)
                    return
        for y in range(14,146):
            if y%2==0 and y<92:
                for x in range(max(19,28-9+y//30),28): at(x,y,'plate')         # west tower: a ladder of long ledges
            if y<118: at(28,y,'white_terracotta',None); at(101,y,'white_terracotta',None)
            elif y%2==0: [at(x,y,'plate') for x in (27,28,100,101)]
            if y>112 and y%4==2: [at(x,y,'plate') for x in (33,34,95,96)]
