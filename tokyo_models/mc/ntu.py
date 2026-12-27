"""NTU Singapore, southern half of the campus round The Hive, 1.5 blocks = 1 m. Outlines, roads, paths, water and ground heights come from open map data (ntu_land.py).
The Hive, Gaia, the School of Humanities and the South Spine blocks follow photographs; interiors, planting and the buildings without a photograph are estimated.
A storey is 6 blocks (4 m); y0 = floor a person stands on."""
import math,os,numpy as np
from scipy import ndimage
import ntu_land as L
from ntu_land import X,Y,Z,XX,ZZ,CROSS,BOX,UV,raster,dil
from facade import ID,rnd
G=np.zeros((X,Y,Z),np.uint8); S=6
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def box(x0,x1,y0,y1,z0,z1,k): G[max(x0,0):max(x1+1,0),y0:y1+1,max(z0,0):max(z1+1,0)]=ID[k] if k else 0
def lay(m,y,k): G[:,y][m]=ID[k] if k else 0
STEP=((1,0),(-1,0),(0,1),(0,-1)); HF='ewsn'                                       # outward side 0 east 1 west 2 south 3 north
STAIR_IN=(1,0,3,2)                                                                  # stairs whose high side looks inward
class Bld:
    """a building mask with its onion rings, and for each cell near the wall the side it looks to and its place along the wall"""
    def __init__(s,m,y,n,rings=None,ortho=True,depth=30):
        s.m=m; s.y=y; s.n=n; s.r=np.full((X,Z),-1,np.int16); e=m
        for i in range(depth):
            if not e.any(): break
            s.r[e]=i; e=ndimage.binary_erosion(e,BOX,border_value=0)
        s.out=dil(m,1)&~m; near=(s.r<9)|s.out; w=np.full((4,X,Z),99)
        for k,(a,b) in enumerate(STEP):
            c=m.copy(); 
            for d in range(1,12): c=c&np.roll(m,(-a*d,-b*d),(0,1)); w[k][m&~c&(w[k]==99)]=d
        s.f=np.argmin(w,0)
        d,i=ndimage.distance_transform_edt(~m,return_indices=True); s.f[s.out]=s.f[i[0],i[1]][s.out]
        s.q=np.where(s.f<2,np.arange(Z)[None,:],np.arange(X)[:,None])
        if not ortho:                                                               # curved walls: length along the outline
            p=L.samples(rings[0],.5); from scipy.spatial import cKDTree
            c=np.argwhere((s.r>=0)&(s.r<9)|s.out); _,j=cKDTree(p).query(c+.5); s.q=np.zeros((X,Z),int); s.q[c[:,0],c[:,1]]=(j*.5).astype(int)
    def ring(s,*k): return np.isin(s.r,k)
    def clear(s,h): 
        for y in range(s.y-1,min(s.y+h,Y)): lay(s.m,y,None)
    def hatch(s,m,y,kind='hatch'):
        for f in range(4): lay(m&(s.f==f),y,'hatch_'+HF[f])
    def arch(s,m,y,k='arch'):
        for f in range(4): lay(m&(s.f==f),y,f'{k}{STAIR_IN[f]}')
def ortho(rings,ang=None,tol=1.6):
    """turn an outline by a few degrees and pull walls that are nearly in line into one plane"""
    c=np.mean(rings[0],0); e=np.diff(np.array(rings[0]),axis=0); a=-np.angle((np.hypot(*e.T)*np.exp(4j*np.arctan2(e[:,1],e[:,0]))).sum())/4 if ang is None else math.radians(ang); rot=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    P=[(np.array(r)-c)@rot.T+c for r in rings]
    for k in (0,1):
        v=np.concatenate([p[:,k] for p in P]); i=np.argsort(v); g=np.zeros(len(v)); s=0
        for j in range(1,len(v)+1):
            if j==len(v) or v[i[j]]-v[i[j-1]]>tol*.6 or v[i[j]]-v[i[s]]>tol*2: g[i[s:j]]=round(np.median(v[i[s:j]])); s=j
        n=0
        for p in P: p[:,k]=g[n:n+len(p)]; n+=len(p)
    return [p.tolist() for p in P]
def find(name,u,v):
    a=np.array(UV(u,v)); c=[b for b in L.M['building'] if name in b['name']]; return min(c,key=lambda b:np.hypot(*(np.mean(b['rings'][0],0)-a)))
FONT={'S':'111100111001111','1':'010110010010111','2':'111001111100111','3':'111001111001111','4':'101101111001001','N':'101111111111101','B':'110101110101110','A':'010101111101101','Y':'101101010010010','G':'111100101101111','U':'101101101101111','I':'111010010010111','E':'111100111100111','H':'101101111101101','O':'111101101101111','L':'100100100100111','C':'111100100100111','T':'111010010010010','D':'110101101101110'}
def text(t,x,y,z,k,face='s'):
    for i,c in enumerate(t):
        if c==' ': continue
        for j,b in enumerate(FONT[c]):
            if b=='1': d=i*4+j%3; put(*((x+d,y-j//3,z) if face=='s' else (x-d,y-j//3,z) if face=='n' else (x,y-j//3,z-d) if face=='e' else (x,y-j//3,z+d)),k)
# ---------------------------------------------------------------- insides
def rooms(b,n0=0,step=12,cor=2,white='quartz'):
    """floors, a corridor along the middle, cross walls with doors, hidden lamps"""
    top=np.max(b.r); 
    for n in range(n0,b.n):
        y=b.y+S*n; lay(b.r>=1,y-1,'smooth_stone')
        mid=ndimage.maximum_filter(b.r,(41,41)); core=(mid-b.r<=cor)&(b.r>=6); wall=dil(core,1)&~core&(b.r>=5)
        side=(b.r>=4)&~core&~wall&(b.q%step==0)&(b.r<9)
        for k in range(S-1): lay(side|(wall&~((b.q%step>=5)&(b.q%step<=6)&(k<3))),y+k,white)
        lay((b.r>=5)&(XX.astype(int)%7==3)&(ZZ.astype(int)%7==3)&(G[:,y+4]==0),y+4,'light')
def stair(b,x,z,n0=0,n1=None):
    """two flights per storey in a shaft 4 wide and 8 deep; x,z = its north-west cell; way in from the north"""
    n1=b.n if n1 is None else n1
    for n in range(n0,n1):
        y=b.y+S*n; box(x-1,x+4,y,y+S-2,z,z+8,'quartz'); box(x,x+3,y,y+S-2,z,z+7,None); box(x,x+3,y,y+2,z-3,z,None); box(x,x+3,y-1,y-1,z,z+7,'smooth_stone')
    for n in range(n0,n1):
        y=b.y+S*n
        if n<n1-1:
            box(x,x+3,y+S-1,y+S-1,z+2,z+7,None)
            for i in range(3):
                box(x,x+1,y+i,y+i,z+2+i,z+2+i,'qst2'); box(x+2,x+3,y+3+i,y+3+i,z+4-i,z+4-i,'qst3'); 
                if i: box(x,x+1,y,y+i-1,z+2+i,z+2+i,'quartz')
                box(x+2,x+3,y+2+i,y+2+i,z+4-i,z+4-i,'quartz')
            box(x,x+3,y+2,y+2,z+5,z+7,'smooth_stone')
        put(x,y+4,z+6,'light')
def solar(b,y,keep,lines=4):
    """rows of tilted panels on the roof"""
    m=(b.r>=4)&~keep; m&=(ZZ.astype(int)%lines==0)&(XX.astype(int)%16<13); blk=(XX.astype(int)//16*7+ZZ.astype(int)//20*5)%11; m&=blk<7; a=m&(ndimage.uniform_filter1d(m.astype(float),5,0)>.5); lay(a,y,'tst3'); 
def base(b,A):
    """foot of the walls down to the ground, and solid wall where the ground outside is higher than the floor"""
    H=ndimage.maximum_filter(np.where(b.m,0,A['H']),5); lo=ndimage.minimum_filter(np.where(b.m,999,A['H']),5)
    for y in range(max(int(lo[b.ring(0)].min())-1,0),b.y): lay(b.ring(0)&(lo<=y+1),y,'light_gray_concrete')
    for y in range(b.y,b.y+3*S):
        m=b.ring(0)&(H>y)
        if not m.any(): break
        lay(m,y,'light_gray_concrete')
# ---------------------------------------------------------------- the white blocks of the South Spine (photographs of S3, S4 and the round end)
def spine(b,A,ground='arcade',vault=None,towers=(),panels=True,stairs=(),blank=None):
    b.clear(b.n*S+3); rooms(b); W='white_concrete'
    for n in range(b.n):
        y=b.y+S*n; q=b.q; r0=b.ring(0); top=n==b.n-1
        lay(r0,y-1,W)
        if n==0:
            col=(q%12<2)&b.ring(0,1)
            solid=blank if blank is not None else np.zeros_like(b.m)
            for k in range(S-1):
                lay(col,y+k,'light_gray_concrete'); 
                wall=b.ring(4)&(q%24>=10); lay(b.ring(4)&(q%24<10),y+k,W); lay(wall&~((q%24>=16)&(q%24<=17)&(k<3)),y+k,'gray_glass'); b.hatch(b.ring(5)&(q%24>=10)&(q%3==1)&~((q%24>=15)&(q%24<=18)),y+k)
                m=solid&b.ring(0,1); lay(m,y+k,'light_gray_concrete' if q is None or k!=4 else W)
                lay(solid&b.ring(2,3,4,5),y+k,None)
            lay(b.ring(1,2,3)&~col,y+S-2,'half_quartz_top'); lay(b.ring(2)&(q%12==6),y+S-2,'light')
        elif not top:
            for k in (0,1): lay(r0,y+k,W)
            for k in (2,3,4): lay(b.ring(1),y+k,'gray_glass'); lay(b.ring(0,1)&(q%12==0),y+k,W); b.hatch(b.ring(2)&(q%3==1),y+k)
            lay(b.ring(2)&(q%12==6),y+1,'light')
        else:                                                                       # last storey: glass set back behind deep slanting fins, a roof that reaches out
            lay(r0,y,W); lay(r0&(q%6!=0),y+1,'half_quartz_bottom')
            for k in range(1,5): lay(b.ring(2),y+k,'gray_glass'); b.hatch(b.ring(3)&(q%3==1),y+k)
            f=q%6==0; lay(f&b.ring(1),y+1,W); lay(f&b.ring(0,1),y+2,W); lay(f&b.ring(0,1),y+3,W); lay(f&b.ring(0,1),y+4,W); b.arch(f&b.out,y+4); lay(b.ring(3)&(q%12==4),y+3,'light')
            lay(b.ring(0,1,2),y+5,W); lay(b.out,y+5,W)
    y=b.y+S*b.n; lay(b.r>=1,y-1,'light_gray_concrete'); lay(b.out,y,'half_quartz_bottom'); lay(b.ring(0),y,W)
    keep=np.zeros_like(b.m)
    if vault is not None:                                                           # the brown barrel roof over the inner street
        d=ndimage.distance_transform_edt(~vault); keep|=d<9
        for x,z in np.argwhere(b.m&(d<=6.6)&(b.r>=1)):
            h=math.sqrt(max(6.6**2-d[x,z]**2,0))*.8; t=int(h); s=(x+z)
            for k in range(max(0,t-1),t+1): put(x,y+k,z,'dripstone' if s%6 else 'polished_granite')
            if d[x,z]>5.4: put(x,y,z,'polished_granite')
    for (x,z,w,d_,name) in towers:                                                  # lift and plant towers with the block's name
        box(x,x+w-1,y,y+7,z,z+d_-1,W); box(x+1,x+w-2,y,y+6,z+1,z+d_-2,None); box(x,x+w-1,y+8,y+8,z,z+d_-1,'half_quartz_bottom'); keep[x-2:x+w+2,z-2:z+d_+2]=True
        for i in range(2,w-2,3): box(x+i,x+i,y+1,y+2,z+d_-1,z+d_-1,'half_stone_bottom'); 
        if name: text(name,x+w-4*len(name)-1,y+6,z+d_-1,'blue_wool')
    if panels: solar(b,y,keep)
    base(b,A)
    for x,z in stairs: stair(b,x,z)
# ---------------------------------------------------------------- School of Humanities / School of Social Sciences (photograph)
def hss(b,A,stairs=()):
    b.clear(b.n*S+4); W='white_concrete'; rooms(b); q=b.q
    for k in range(-1,2*S-1):                                                       # two open storeys on round columns
        y=b.y+k
        if k>=0: lay(b.m&(b.r<9),y,None)
        if k==S-1: lay(b.m&(b.r>=7)&(b.r<9),y,'smooth_stone')
        if k>=0: 
            lay(b.ring(8)&(q%16>=5)&(k%S!=S-1),y,'gray_glass'); lay(b.ring(8)&((q%16<5)|(k%S==S-1)),y,W)
            if k<3: lay(b.ring(8)&(q%16>=9)&(q%16<=10),y,None)
            lay(b.ring(1,2)&(q%14<2),y,'ribbed_quartz')
    lay(b.m&(b.r<9),b.y-1,'bricks'); lay(b.ring(7)&(q%2==0),b.y+S,'fence'); lay(b.ring(7)&(q%2==1),b.y+S,'fence'); lay(b.ring(4)&(q%14==8),b.y+2*S-2,'sea_lantern'); lay(b.m&(b.r<9),b.y+2*S-1,'birch_planks')
    for n in range(2,b.n):
        y=b.y+S*n; lay(b.ring(0,1)|b.out,y-1,W); lay(b.ring(0),y,W)
        lou=((q+n*3)%9<4)
        for k in range(1,5):
            lay(b.ring(1),y+k,'gray_glass'); lay(b.ring(0)&lou,y+k,'half_stone_bottom'); b.hatch(b.ring(2)&(q%3==0)&~lou,y+k); lay(b.ring(0)&((q+n*3)%9==4),y+k,'post')
        lay(b.ring(3)&(q%9==7),y+4,'light')
    y=b.y+S*b.n; lay(b.r>=0,y-1,'light_gray_concrete'); lay(b.ring(0),y,W); o=b.out; e=b.m
    for i in range(1,5):                                                            # open louvres that shade the top windows
        g=dil(e,1)&~e; f=ndimage.distance_transform_edt(~b.m,return_indices=True)[1]; qq=q[f[0],f[1]]; free=g&(G[:,y]==0); lay(free&((qq%2==0)|(i==4)),y,'half_quartz_bottom'); e=e|g
    lay(b.ring(3)&(q%8==0),y,'leaves'); solar(b,y,b.r<7); base(b,A)
    for x,z in stairs: stair(b,x,z)
# ---------------------------------------------------------------- white buildings with bands of windows that follow a curve
def bands(b,A,glass='gray_glass',ledge=True,ground='glass',wall='white_concrete',stairs=()):
    b.clear(b.n*S+3); rooms(b); q=b.q
    for n in range(b.n):
        y=b.y+S*n; lay(b.ring(0),y-1,wall)
        if n==0:
            for k in range(S-1): lay(b.ring(2)&~((q%20>=9)&(q%20<=10)&(k<3)),y+k,glass); b.hatch(b.ring(3)&(q%4==0)&~((q%20>=8)&(q%20<=11)),y+k); lay(b.ring(0)&(q%10==0),y+k,'ribbed_quartz')
            continue
        lay(b.ring(0),y,wall)
        for k in range(1,5): lay(b.ring(1),y+k,glass); b.hatch(b.ring(2)&(q%3==0),y+k)
        for k in range(1,5): lay(b.ring(0)&(q%10==0),y+k,'post')
        if ledge: lay(b.out&(G[:,y+4]==0),y+4,'half_quartz_top'); lay(b.ring(0)&(q%10!=0),y+4,'half_quartz_top')
        lay(b.ring(3)&(q%10==5),y+4,'light')
    y=b.y+S*b.n; lay(b.r>=1,y-1,'light_gray_concrete'); lay(b.ring(0),y-1,wall); lay(b.ring(0),y,wall); lay(b.ring(0),y+1,'half_quartz_bottom'); solar(b,y,b.r<5); base(b,A)
    for x,z in stairs: stair(b,x,z)
# ---------------------------------------------------------------- Gaia, Nanyang Business School (Toyo Ito / RSP): two curved timber bars, stepped courts between them
def gaia(rings,m,A,y0):
    b=Bld(m,y0,6,rings,ortho=False); b.clear(6*S+4); p=L.samples(rings[0],.5); a,c=np.array([566.,417.]),np.array([420.,661.]); t=((p-a)@(c-a))/((c-a)@(c-a)); T=((XX-a[0])*(c-a)[0]+(ZZ-a[1])*(c-a)[1])/((c-a)@(c-a)); ln=np.hypot(*(c-a))
    long=(t>.05)&(t<.95); g=np.ones((X,Z),bool); q=np.floor(p[long]).astype(int); g[q[:,0],q[:,1]]=False; D=ndimage.distance_transform_edt(g); BAR=19; bar=m&(D<BAR); mid=m&~bar; e=np.minimum(ndimage.distance_transform_edt(m|~((T<.05)|(T>.95))),40)       # e: how far from the two ends
    q=b.q; r0=b.ring(0); endw=r0&((T<.06)|(T>.94))&(D>1.5); inner=bar&(D>=BAR-1.1); side=r0&~endw; core=(q%84<7); TW='acacia_planks'; PW='mushroom_stem'
    H=ndimage.maximum_filter(np.where(m,0,A['H']),5)
    for n in range(6):
        y=y0+S*n; court=n>=3; lev=mid&(e>=(0,8,16)[n]) if n<3 else np.zeros_like(m)
        fl=bar|lev; lay(fl,y-1,'smooth_stone' if n else 'andesite'); lay(side,y-1,'quartz'); lay(b.out&(H<y)&(G[:,y-1]==0),y-1,'half_quartz_top')
        if n: lay(mid&~lev&(e>=(0,0,8,16)[n] if n<4 else False),y-1,'andesite')                      # terraces on the roofs of the lower storeys
        for k in range(S-1):
            w=side&core; lay(w,y+k,PW); lay(side&(q%84==3)&(k in (2,3)),y+k,'gray_glass')
            s_=side&~core; lay(s_&(q%12==0),y+k,TW)
            for f in range(4): lay(s_&(q%12!=0)&(q%2==0)&(b.f==f),y+k,'fin_z' if f<2 else 'fin_x')
            bd=b.ring(1)&(D<3.5)&~core; brd=((q//6)*7+n*5)%10<(7,5,2,1,1,0)[n]; lay(bd&brd,y+k,'spruce_planks'); lay(bd&~brd,y+k,'gray_glass')
            lay(endw&bar,y+k,PW); lay(endw&bar&(D>8)&(D<10.5)&(n>=4)&(k in (1,2,3)),y+k,'gray_glass')
            # timber gallery along the court: columns, railing, glass rooms behind
            cz=(XX.astype(int)+ZZ.astype(int)) if False else np.round(T*ln).astype(int); lay(inner&(cz%8<1),y+k,TW); gl=bar&(D>=BAR-5)&(D<BAR-3.6); 
            if court: lay(gl&~((cz%16>=7)&(cz%16<=8)&(k<3)),y+k,'gray_glass')
            if k==0 and court: lay(inner&(cz%8>=1)&~((n==3)&(cz%8>=3)&(cz%8<=5)),y,'fence')
        lay(inner&(G[:,y+4]==0),y+4,'half_spruce_top'); lay(bar&(D>8)&(D<9.5)&(np.round(T*ln).astype(int)%7==0),y+4,'light')
        if n<3:                                                                                      # glazed ends of the hall, set back behind timber posts
            ed=lev&(ndimage.distance_transform_edt(lev|bar)<1.5); cz=np.round(D).astype(int)
            for k in range(S-1): lay(ed&(cz%6!=0),y+k,'gray_glass' if n else None); lay(ed&(cz%6==0),y+k,TW)
            lay(mid&(e<1.5)&(G[:,y]==0)&(n>0)&(G[:,y-1]>0),y,'fence')
            cs=np.round(T*ln).astype(int); lay(lev&(cs%14<1)&(cz%8==0)&(D>BAR+2),y+0,TW)
            for k in range(1,S-1): lay(lev&(cs%14<1)&(cz%8==0)&(D>BAR+2),y+k,TW)
            lay(lev&(cs%14==7)&(cz%8==4),y+4,'light')
            if n==1: hole=lev&(D>BAR+3)&(e>30); lay(hole,y-1,None); lay(hole&~ndimage.binary_erosion(hole),y-1,TW); lay(dil(hole,1)&~hole&lev,y,'fence')
            if n==2: hole=lev&(D>BAR+3)&(e>30); lay(hole,y-1,None); lay(dil(hole,1)&~hole&lev,y,'fence')
    cs=np.round(T*ln).astype(int); y=y0+3*S; sky=mid&(e>30)&(D>BAR+4)&(cs%40<18); lay(sky,y-1,'clear_glass'); lay(sky&(cs%6==0),y-1,TW)
    sn=mid&(e>10)&(np.abs(D-(BAR+6+3*np.sin(cs*.16)))<.8)&(cs%40>=18); lay(sn&(G[:,y]==0),y,'half_spruce_top')         # winding benches
    lay(mid&(e>6)&(D<BAR+2.2)&(cs%40>21)&(cs%40<36)&(D>BAR+1),y,'leaves')
    for n,c0 in ((4,60),(4,190),(5,125)):                                                              # bridges between the bars
        br=mid&(np.abs(cs-c0)<=2); yy=y0+S*n; lay(br,yy-1,'spruce_planks'); lay(br&(np.abs(cs-c0)==2),yy,'fence'); lay(dil(br&(np.abs(cs-c0)<2),1)&inner,yy,None)
    y=y0+6*S; lay(bar,y-1,'light_gray_concrete'); lay(side|inner|(endw&bar),y-1,PW); lay(b.ring(1)&bar,y,'fence'); lay(b.out&(G[:,y-1]==0),y-1,'half_quartz_top')
    pan=bar&(D>4)&(D<BAR-4)&(cs%4==0); lay(pan,y,'half_tile_bottom')
    for x,z in ((553,435),(505,470),(440,600)): pass
    for x,z in np.argwhere(endw&bar&(D>9.5)&(D<10.5)&(ZZ>550))[:1]: text('NBS',x-5,y-3,int(np.argwhere((endw&bar)[x]).max()),'blue_wool')
    lo=ndimage.minimum_filter(np.where(m,999,A['H']),5)
    for y in range(y0-4,y0): lay(r0&(lo<=y+1),y,'light_gray_concrete')
    H2=ndimage.maximum_filter(np.where(m,0,A['H']),3)
    for y in range(y0,y0+2*S): lay(side&(H2>y+1),y,PW)
    s=np.argwhere(bar&(D>7)&(D<8)&(np.abs(cs-100)<1)); s2=np.argwhere(bar&(D>7)&(D<8)&(np.abs(cs-215)<1))
    for s_ in (s,s2):
        for f in (0,-1):
            if len(s_): x,z=s_[f]; stair(b,x,z)
# ---------------------------------------------------------------- small things
def shelter(m,y,h=4,k='half_quartz_bottom',post='post_gray',beam=None):
    r1=m&~ndimage.binary_erosion(m,BOX); i=np.argwhere(ndimage.binary_erosion(m,BOX)&~ndimage.binary_erosion(m,BOX,iterations=2)) if m.sum()>60 else np.argwhere(r1)
    if not len(i): return
    lay(m,y-1,'polished_andesite'); lay(m,y+h,k)
    for n,(x,z) in enumerate(i):
        if (x%5==0 and z%5==0) or n in (0,len(i)-1) or (x+z)%9==0: [put(x,y+j,z,post) for j in range(h)]
    if beam: lay(r1,y+h,beam)
def fountain(cx,z0,y):
    box(cx-26,cx+26,y-3,y-1,z0,z0+7,'polished_diorite'); box(cx-25,cx+25,y-1,y,z0+1,z0+6,'water'); box(cx-26,cx+26,y,y,z0,z0,'polished_diorite'); box(cx-26,cx+26,y,y,z0+7,z0+7,'polished_diorite')
    for x in (cx-26,cx+26): box(x,x,y,y,z0,z0+7,'polished_diorite')
    for x in (cx-13,cx,cx+13): [put(x,y+j,z0+3,'white_pane') for j in (1,2,3)]; [put(x+d,y+1,z0+3+e_,'white_pane') for d,e_ in STEP]; put(x,y+4,z0+3,'end_rod')
def hive_in(cu,cv,y0):
    from hive import hive
    h=hive(); f=ndimage.binary_fill_holes((h[:,20:45]>0).any(1)); l,n=ndimage.label(f); f=l==1+np.argmax(ndimage.sum(f,l,range(1,n+1))); a,b=ndimage.center_of_mass(f); return h,int(round(cu-a)),int(round(cv-b)),y0,f
# ---------------------------------------------------------------- everything in its place
def ntu():
    f=find; core=[f('School of Electrical',-216,-196),f('School of Electrical',-222,-99),f('South Spine',-97,-79),f('S. Rajaratnam',39,-147),f('Nanyang Business School (S3)',37,-50)]
    big=raster(ortho(core[0]['rings']))
    from itertools import chain
    allr=[c['rings'] for c in core]; n=[len(r[0]) for r in allr]; 
    big=np.zeros((X,Z),bool)
    for r in allr: big|=raster(ortho(r,0))
    big=ndimage.binary_closing(np.pad(big,4),BOX,iterations=2)[4:-4,4:-4]
    use=[id(c) for c in core]; J=[]                                                       # mask, floor, storeys, kind, rings
    def add(name,u,v,y,n,kind,snap=True):
        b=f(name,u,v); use.append(id(b)); r=ortho(b['rings']) if snap else b['rings']; J.append((raster(r),y,n,kind,r))
    for a in ((-196,-147,'S2.1'),(-153,-147,'S2.2'),(4,-98,'SAF-NTU')): add(a[2],a[0],a[1],25,5,'wing')
    add('',106,-99,25,5,'wing'); add('School of Humanities',91,0,25,5,'hss'); add('School of Physical',-170,19,25,5,'spms',False); add('Wee Kim Wee',-315,-152,22,5,'wkw',False); add('Student Services',206,-118,61,6,'ssc',False); add('University Health',160,-182,52,2,'ssc',False)
    add('Nanyang Lake',220,87,14,2,'lake',False); add('Maple',-304,138,7,5,'ssc',False); add('',-183,155,22,3,'ssc',False); add('',-151,106,24,3,'ssc',False)
    g=f('Wee Cho Yaw',-51,130); use.append(id(g)); gm=raster(g['rings']); chc=f('Chinese Heritage',143,47); use.append(id(chc)); hv=f('The Hive',-4,-9); use.append(id(hv))
    cx,cz=[int(v) for v in np.mean(np.array([np.array(chc['rings'][0]).min(0),np.array(chc['rings'][0]).max(0)]),0)]
    hp=np.array(hv['rings'][0]); h,hx,hz,hy,hf=hive_in(*hp.mean(0),24); hm=np.zeros((X,Z),bool); hm[hx:hx+h.shape[0],hz:hz+h.shape[2]]=(h[:,:30]>0).any(1); hm=ndimage.binary_fill_holes(hm)
    small=[]; 
    for b in L.M['building']:
        if id(b) in use or b['name']=='Chinese Pavilion': continue
        m=raster(b['rings'])
        if m.sum()<12 or (m&(big|gm|hm)).any(): 
            if not(m.sum()>400): continue
        small.append((b,m&~(big|gm|hm)))
    fz=(abs(XX-cx)<62)&(ZZ>=cz+35)&(ZZ<cz+78)                                               # the lawn with the basin
    side=(XX-420)*(417-661)-(ZZ-661)*(566-420)
    west=dil(gm,4)&(side>0) if side[300,560]>0 else dil(gm,4)&(side<0)
    pads=[(gm,19),(big,25),(hm,25),(fz,17)]+[(m,y) for m,y,*_ in J]; built=big|gm|hm
    for m,*_ in J: built|=m
    yard=((XX>478)&(XX<725)&(ZZ>128)&(ZZ<240)|(XX>400)&(XX<450)&(ZZ>76)&(ZZ<262))&~built; pads.insert(0,(yard,25))
    A=L.land(G,pads,built); H=A['H']; print('land',H.min(),H.max())
    for b,m in small: built|=m
    legs=np.zeros((X,Z),bool); legs[386,0:300]=True; legs[458,76:300]=True
    b=Bld(big,25,5); blank=big&(ZZ>300)&(XX<480)&(XX>360)
    spine(b,A,vault=legs,towers=((472,250,16,13,'S3'),(472,106,16,13,'S4'),(340,29,16,13,'S1'),(340,176,16,13,'S2')),stairs=((478,252),(735,252),(478,108),(735,108),(346,31),(100,31),(346,178),(100,178),(420,318)),blank=blank)
    for m,y,n,k,r in J:
        q=Bld(m,y,n,r,ortho=k in ('wing','hss')); c=np.argwhere(m).mean(0).astype(int)
        if k=='wing': spine(q,A,stairs=((c[0]-2,c[1]-4),))
        elif k=='hss': hss(q,A,stairs=((c[0]-30,c[1]-8),(c[0]+40,c[1]-24)))
        elif k=='spms': bands(q,A,'cyan_glass',stairs=((250,345),(285,375)))
        elif k=='lake': bands(q,A,'gray_glass')
        else: bands(q,A,'gray_glass',ledge=k!='wkw',stairs=((c[0]-2,c[1]-4),))
    gaia(g['rings'],gm,A,19)
    G[hx:hx+h.shape[0],hy:hy+h.shape[1],hz:hz+h.shape[2]]=np.where(np.pad((h>0),0)|(hm[hx:hx+h.shape[0],hz:hz+h.shape[2]][:,None,:]&(np.arange(h.shape[1])[None,:,None]>0)),h,G[hx:hx+h.shape[0],hy:hy+h.shape[1],hz:hz+h.shape[2]])
    for b_,m in small:
        c=np.argwhere(m).mean(0).astype(int) if m.any() else None
        if c is None: continue
        y=int(np.median(H[m])); 
        if m.sum()<330 or c[1]<60 and m.sum()<700: 
            for k in range(8): lay(m,y+k,None)
            shelter(m,y)
        elif abs(c[0]-516)<14 and abs(c[1]-550)<16: [lay(m,y+k,None) for k in range(6)]; shelter(m,y,5,'spruce_planks','acacia_planks','acacia_planks')
        else: bands(Bld(m,y,3 if m.sum()>900 else 2,b_['rings'],ortho=False),A)
    fountain(cx,cz+46,17)
    keep=fz|dil(hm,2); P=L.plant(G,A,built,keep); print('trees',len(P)); G[:,0][G[:,0]==0]=0
    np.savez_compressed('/tmp/ntu_dbg.npz',H=H) if os.environ.get('DBG') else None
    return G
