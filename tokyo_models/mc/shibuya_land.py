"""The buildings round the scramble crossing, drawn one by one from photographs on their surveyed outlines:
Q FRONT (silver ribs, dark curved glass with the screen), the station-front building (board round the corner, red floors, yellow shop frames),
MAGNET (white cylinder, dark glass, grey screen box, stacked signs), the corner of Center-gai (round grey tower with screen and blue and green board,
red strip, white floors with green bands), the white tower with the round blue sign, SHIBUYA 109.
Positions along a curved front are measured as arc length, so pictures keep their proportions round a corner."""
import json,os,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure
from facade import ID,rnd,CROSS
from shibuya import G,H,K,L,X,Z,TOP,put,XX,ZZ
import shibuya_city as C
import shibuya_art as ART
SMALL={k:np.array([[c=='#' for c in r] for r in v.split('/')]) for k,v in dict(                               # narrow letters for round walls
 n109='.#..####..####/##..#..#..#..#/.#..#..#..#..#/.#..#..#..####/.#..#..#.....#/.#..#..#.....#/###.####..####',
 SHOP='###.#.#.###.###/#...#.#.#.#.#.#/###.###.#.#.###/..#.#.#.#.#.#../###.#.#.###.#..',
 BOOK='##..###.###.#.#/#.#.#.#.#.#.#.#/##..#.#.#.#.##./#.#.#.#.#.#.#.#/##..###.###.#.#',
 CAFE='###.###.###.###/#...#.#.#...#../#...###.##..##./#...#.#.#...#../###.#.#.#...###').items()}
SG={k:np.array([[c=='#' for c in r] for r in v]) for k,v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'shibuya_signs.json'),encoding='utf8')).items()}
def word(t): return SG[t] if t in SG else SG[t+'@8'] if len(t)==1 and t not in C.FONT else C.text(t)
def panel(w,h,bg): return np.full((h,w),bg,object)
def ink(im,t,fg,r=None,c=None):
    g=word(t) if isinstance(t,str) else t; r=(im.shape[0]-g.shape[0])//2 if r is None else r; c=(im.shape[1]-g.shape[1])//2 if c is None else c
    for i,j in np.argwhere(g):
        if 0<=r+i<im.shape[0] and 0<=c+j<im.shape[1]: im[r+i,c+j]=fg
    return im
class Arc:
    """arc length round an outline, growing to the right of someone who looks at the wall"""
    def __init__(s,m,start):
        s.m=m; c=max(measure.find_contours(np.pad(m,3).astype(float),.5),key=len)[:-1]-3+.5; c=ndimage.gaussian_filter1d(c,2,axis=0,mode='wrap')
        q=np.r_[c,c[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]; s.len=l[-1]; t=np.arange(0,s.len,.1); p=np.stack([np.interp(t,l,q[:,i]) for i in (0,1)],1)
        cen=np.argwhere(m).mean(0)+.5; tg=np.roll(p,-1,0)-p; n=p-cen; 
        if np.mean(tg[:,0]*n[:,1]-tg[:,1]*n[:,0])<0: p=p[::-1]                                       # right = (n_z, -n_x)
        i=np.argmin(((p-start)**2).sum(1)); p=np.roll(p,-i,0); s.p=p; s.t=cKDTree(p); s.ring=m&~ndimage.binary_erosion(m,CROSS); s.dist=ndimage.distance_transform_edt(~m); s.memo={}; s.row={}
        tg=ndimage.gaussian_filter1d(np.roll(p,-1,0)-p,15,axis=0,mode='wrap'); s.nrm=np.stack([-tg[:,1],tg[:,0]],1); s.nrm/=np.linalg.norm(s.nrm,axis=1)[:,None]
        if np.mean((s.nrm*(p-cen)).sum(1))<0: s.nrm=-s.nrm
    def at(s,x,z):
        if (x,z) not in s.memo: i=s.t.query((x+.5,z+.5))[1]; s.memo[x,z]=(i*.1,s.nrm[i])
        return s.memo[x,z]
    def pos(s,x,z): return s.at(x,z)[0]
    def cells(s,o):
        """one unbroken row of cells o blocks in front of the wall, with their position"""
        if o not in s.row:
            q=s.ring if o==0 else ndimage.binary_dilation(s.m,CROSS,iterations=o)&~(ndimage.binary_dilation(s.m,CROSS,iterations=o-1) if o>1 else s.m)
            s.row[o]=sorted((s.pos(x,z),int(x),int(z)) for x,z in np.argwhere(q))
        return s.row[o]
    def paint(s,s0,y0,im,out=0,back='smooth_stone',relief=None):
        """picture on the wall, centred at arc s0 + half its width, bottom at y0. One column of the picture for every cell of the wall, so that no column is
        lost on slanting and round parts. relief: letters as blocks one step further out"""
        R,W=im.shape; mid=(s0+W/2)%s.len
        def columns(o):
            c=s.cells(o); d=[(p-mid+s.len/2)%s.len-s.len/2 for p,_,_ in c]; k=sorted(range(len(c)),key=lambda i:d[i]); i0=min(range(len(k)),key=lambda i:abs(d[k[i]])); return [(i-i0+W//2,)+c[k[i]][1:] for i in range(max(i0-W//2,0),min(i0-W//2+W,len(k)))]
        for o in range(1,out):
            for c,x,z in columns(o):
                for r in range(R):
                    if back and im[r,c]: put(x,y0+R-1-r,z,back)
        for c,x,z in columns(out):
            for r in range(R):
                if im[r,c]: put(x,y0+R-1-r,z,im[r,c])
        if relief is not None:
            for c,x,z in columns(out+1):
                for r in range(R):
                    if relief[r,c]: put(x,y0+R-1-r,z,relief[r,c])
    def props(s,s0,w,y0,y1):
        """scaffolding behind a board on the roof"""
        inner=ndimage.binary_erosion(s.m,CROSS,iterations=2); e=inner&~ndimage.binary_erosion(inner,CROSS)
        for x,z in np.argwhere(e):
            c=(s.pos(x,z)-s0)%s.len
            if c<w and int(c)%4==1:
                for y in range(y0,y1): put(x,y,z,'post_gray',False)

def disc(cx,cz,r): return np.hypot(XX-cx,ZZ-cz)<r
def rounded(m,r):
    q=np.hypot(*np.meshgrid(np.arange(-r,r+1),np.arange(-r,r+1)))<=r+.3; b=np.zeros_like(m); i,j=np.argwhere(m).min(0)-r-2; u,v=np.argwhere(m).max(0)+r+3; i,j=max(i,0),max(j,0); b[i:u,j:v]=ndimage.binary_opening(m[i:u,j:v],q); return b
A={}; REG={}
def prepare():
    T=C.T
    def shape(k,new):
        old=L==k; L[old&~new]=0; T[old&~new]=0; L[new]=k; return new
    g=lambda k:int(np.median(H[L==k]))
    m=shape(171,rounded(L==171,8)); T[m]=g(171)+45; A[171]=Arc(m,(174,103)); REG['g171']=g(171)
    m=L==117; tip=m&(XX>=143); new=(m&~tip)|(tip&(rounded(m,5)|(XX<147))); shape(117,new); b=g(117); REG['g117']=b
    T[new&(XX>=143)]=b+30; T[new&(XX>=137)&(XX<143)]=b+24; T[new&(XX>=125)&(XX<137)&(ZZ>99)]=b+27; A[117]=Arc(new,(149,111))
    m=L==154; new=m|disc(224.5,101.5,6.6)&((K==0)|(K==3)); shape(154,new); b=g(154); T[new&(ZZ>90)]=b+35; T[new&(XX>=230)&(ZZ>88)]=b+40; T[disc(224.5,101.5,6.6)&new]=b+42; A[154]=Arc(new,(224,108)); REG['g154']=b
    m=L==77; new=shape(77,rounded(m,3)); b=g(77); T[new]=b+30; A[77]=Arc(new,(159,149)); REG['g77']=b
    m=L==92; t=m&(XX>=98)&(XX<105)&(ZZ>=110); b=g(92); T[t]=b+53; T[m&~t]=np.minimum(T[m&~t],b+32); REG['uc']=t; REG['g92']=b
def light(s,fl,sd,p=.45): return rnd(int(s)//4,fl,sd,5)<p

def front(k,x,z,r,d,Tr):
    """block of a wall cell d layers deep, r rows above the pavement; Tr: rows to the roof. None = nothing, '' = use the general rules"""
    a=A.get(k)
    if k==171:
        s,n=a.at(x,z); c=int(s); dark=n[1]>.35 and x>=165
        if Tr<=1: return ('smooth_stone' if d<2 else None)
        if r<=5:                                                                                       # shop floor: tall glass between slanting white columns
            if r==5: return 'light_gray_concrete' if d==0 else 'light' if d==1 and c%4==1 else 'smooth_stone' if d<3 else None
            if d==0: return 'quartz' if c%8==0 else 'light_gray_pane' if c%2==0 else None
            if d==1: return 'light_gray_glass'
            return ('lamp' if light(s,r,3,.5) else C.patch(c,r,5,('white_concrete','black_concrete','warped_planks','lime','spruce_planks'),3,3)) if d==3 else None
        q,fl=(r-6)%4,(r-6)//4; seam=c%4==0                                                             # the whole drum: storeys and fine mullions in front of two layers of glass, lit rooms behind
        if d==0: return 'light_gray_pane' if seam or q==0 else ('plate_top' if q==3 else 'light_gray_pane' if c%2==0 else None)
        if d==1: return 'smooth_stone' if q==0 else ('gray_glass' if dark and r>17 else 'light_gray_glass')
        if d==2: return 'light' if q==0 and c%6==1 else 'gray_glass' if q else 'polished_deepslate'
        if r<=17: return 'lamp' if light(s,fl,7,.5) else C.patch(c,r,8,('acacia_planks','bamboo_planks','orange_terracotta','red_wool','warped_planks','black_concrete'),4,3)
        return C.patch(c,r,9,('gray_wool','cyan_wool','warped_planks','polished_andesite','gray_wool','orange_terracotta','light_gray_wool'),5,4)
    if k==77:
        s,n=a.at(x,z); s=(s+30)%a.len-30; c=int(np.floor(s)); fl,q=(r-1)//4,(r-1)%4
        if Tr<=1: return 'white_concrete' if d<2 else None
        if n[0]>.92 and s<-9:                                                                          # towards the station: white with rows of square windows
            f=c%4==0 or q==0
            if r<=4: return ''
            if d==0: return ('light_gray_wool' if c%4==0 else 'polished_andesite') if f else 'plate_copper' if q==1 else None
            if f: return 'polished_andesite' if d==1 else None
            if d==1: return 'copper' if q<3 and c%4==3 else 'light_gray_glass'
            return 'lamp' if d==2 and light(s,fl,2,.35) else ('gray_glass','spruce_planks')[d-2]
        if s<12:                                                                                       # corner: glazed floors, yellow frames below, red bands above
            low=r<=12; band='yellow_wool' if low else ('warped_planks','red_wool','acacia_planks','warped_planks','red_wool','acacia_planks','white_concrete')[fl%7]
            if low and d==0 and (c%5==0 or q==0): return 'yellow_wool'
            if not low and q==0 and d<2: return band
            if d==0: return 'white_pane' if c%5==0 else 'plate' if not low and q==1 and fl%2 else 'plate_copper' if low and q==1 else None
            if d==1: return 'yellow_glass' if low and q==3 else 'gray_glass' if not low else 'light_gray_glass'
            if d==2: return 'lamp' if (q==3 and c%2) or (not low and fl in(4,6) and q in(1,2) and c%7<5) else None
            return 'lamp' if light(s,fl,4,.35) else C.patch(c,r,6,('bamboo_planks','spruce_planks','black_concrete','red_wool','quartz'),3,2)
        if r<=4: return ''
        if 12<=s<16: return ('white_concrete' if c%2==0 else 'quartz') if d<2 else None                                     # white ribs beside the corner, then coloured storeys
        return C.STY['bands']((c,99,q,fl,d,77,r))
    if k==154:
        s,n=a.at(x,z); c=int(s); fl,q=(r-6)//4,(r-6)%4; cyl=np.hypot(x+.5-224.5,z+.5-101.5)<7.2 and x<230
        if cyl and r>13:                                                                               # white tiled cylinder with dark slits
            slit=Tr>3 and (r-14)%8 in(4,5) and n[1]>-.2
            if d==0: return None if slit else 'white_concrete'
            return 'black_glass' if slit and d==1 else 'black_concrete' if slit else 'white_concrete' if d==1 else None
        if z>88 and r>5 and (x>=230 or r<=13):                                                          # dark glass towards the crossing
            if Tr<=1: return 'polished_deepslate' if d<2 else None
            if r in(6,13): return 'polished_deepslate' if d<2 else None
            if d==0: return 'gray_pane' if c%3==0 else 'plate_top' if q==0 and r>13 else None
            return ('black_glass','lamp' if r<13 and light(s,fl,9) else 'gray_glass','black_concrete')[d-1]
        if r<=5: return ''
        if Tr<=3: return 'white_concrete' if d<2 else None
        w=q in(1,2) and c%9 not in(0,1)                                                                  # white wall with long low windows
        if d==0: return ('plate' if q==1 else None) if w else 'white_concrete'
        return ('white_concrete' if d==1 else None) if not w else ('cyan_glass','gray_glass','black_concrete')[d-1]
    if k==117:
        s,n=a.at(x,z); c=int(s); q=(r-6)%4; fl=(r-6)//4
        if x>=143:
            if r<=4: return ''
            if Tr<=1: return 'polished_andesite' if d<2 else None
            return ('cyan_terracotta' if r%5 else 'polished_deepslate') if d==0 else 'cyan_terracotta' if d==1 else None
        if x>=137 and n[1]>.3: return ('' if r<=4 else ('red_wool' if r<23 else 'white_concrete') if d<2 else None)
        if x>=125 and n[1]>.3:
            if r<=4: return ''
            if Tr<=5: return 'white_concrete' if d<2 else None
            if q==0: return 'teal_dark' if d<2 else None
            if q==1 or c%6==0: return 'white_concrete' if d<2 else None
            return (None,'cyan_glass','lamp' if light(s,fl,5,.4) else 'quartz' if light(s,fl,6,.4) else 'gray_glass','black_concrete')[d]
        return 'light_gray_concrete' if d<2 and r>4 else '' if r<=4 else None
    if k==92:
        if REG['uc'][x,z]: return ('white_concrete' if d<2 else None) if r>4 else ''
        q=(r-6)%4; c=x if K[x,min(z+6,Z-1)] else z                                                         # dark storeys behind horizontal louvres
        if r<=4: return ''
        if Tr<=2: return 'polished_andesite' if d<2 else None
        if d==0: return 'polished_andesite' if q==0 else 'plate_top' if q==1 else 'post_gray' if c%6==0 else None
        return ('smooth_stone' if q==0 else 'black_glass','lamp' if light(c,r//4,12,.2) else 'gray_glass','black_concrete')[d-1]
    return ''

def stack(im,t,fg,c,r=1,step=7):
    for i,ch in enumerate(t): ink(im,ch,fg,r+i*step,c)
    return im
def standing(x0,z,y0,im,scaf=True):
    """free-standing board that faces south"""
    R,W=im.shape
    for c in range(W):
        for r in range(R): put(x0+c,y0+R-1-r,z,im[r,c])
        put(x0+c,y0+R,z,'plate')
        if c%5==1:
            for y in range(H[x0+c,z]+4,y0+R): put(x0+c,y,z-2,'post_gray',False)
            for y in range(max(C.T[x0+c,z],H[x0+c,z])+1,y0): put(x0+c,y,z,'post_gray',False)
            for y in range(y0+1,y0+R,4): put(x0+c,y,z-1,'chain_z',False)
def dress(HS):
    # Q FRONT: a screen in the middle of the glass, a round-cornered board above it
    a=A[171]; g=REG['g171']; sc=a.pos(181,98); frame=lambda p,k='black_concrete': np.pad(p,1,constant_values=k)
    a.paint(sc-9,g+21,frame(ART.portrait(17,12,((226,190,110),(190,140,70),(250,226,160)),((230,110,180),(250,190,220)),(80,130,200),(245,245,250),seed=2)))
    im=panel(18,8,'white_wool'); im[-1]=im[0]='light_gray_wool'; ink(im,SMALL['BOOK'],'red_wool'); a.paint(sc-9,g+36,im)
    # station-front building: board of 62 m round the corner, over the top
    a=A[77]; g=REG['g77']; H_=19; L0=30; im=panel(62,H_,'white_wool')
    im[:,:29]=ART.portrait(29,H_); im[:,29]='gray_concrete'; im[:,48:]=ART.portrait(14,H_,((150,96,60),(104,62,40),(196,140,90)),((90,200,60),(60,150,60)),(200,140,40),(60,170,170),seed=3,k=.8)
    rel=np.full(im.shape,None,object); ink(rel,'渋谷@8','black_concrete',4,31); im[14:16,31:47]='cyan_wool'; im[16,33:45]='warped_planks'
    a.paint(-L0%a.len,g+32,im,0,relief=rel); a.props(-L0%a.len,62,g+31,g+50)
    im=panel(8,24,'light_blue_wool'); im[:4]='white_wool'; im[1:3]='red_wool'; im[16:18]='white_wool'; im[20:22]='white_wool'; rel=np.full(im.shape,None,object); im[5:11]='white_wool'
    for (i,j) in np.argwhere(np.ones((6,8))): im[5+i,j]='light_blue_wool' if 1.4<np.hypot(i-2.5,j-3.5)<2.9 else 'white_wool'
    a.paint((-19)%a.len,g+7,im,1)
    im=panel(18,3,'red_wool'); im[1,1:-1:2]='bamboo_planks'; im[0,3::4]='bamboo_planks'; im[2,2::5]='bamboo_planks'; a.paint(-7%a.len,g+23,im,0); a.paint(-7%a.len,g+15,im[:,::-1],0)
    im=panel(6,25,'red_wool'); stack(im,'カラオケ','white_concrete',0,0,6); a.paint(17,g+5,im,1)
    # MAGNET
    a=A[154]; g=REG['g154']; sc=a.pos(225,108); im=panel(18,11,'red_wool'); im[1:7,2:16]='black_concrete'; im[2:6,3:15]=ART.lagoon(12,4)
    for i,k in enumerate(('red_wool','yellow_wool','lime')): im[8+i]=k
    a.paint(sc-7,g+4,im,1); im=ART.portrait(12,20,((40,36,44),(20,18,24),(90,60,70)),((200,40,50),(120,30,60)),(110,60,30),(200,60,140),seed=7,k=.66); a.paint(a.pos(219,99)-6,g+15,im,1)
    e=a.pos(235,107); im=panel(10,24,'polished_andesite'); im[7:20,1:9]='black_concrete'; im[8:19,2:8]=ART.lagoon(6,11)
    a.paint(e-5,g+14,im,2,'polished_andesite')
    n=a.pos(241,104); pal=('red_wool','white_concrete','green_wool','blue_wool','white_concrete','red_wool','lime','white_concrete','blue_wool'); im=panel(7,36,'white_concrete')
    for i in range(9): im[i*4:i*4+3]=pal[i]; im[i*4+1,2:5]='white_concrete' if pal[i]!='white_concrete' else 'red_wool'
    a.paint(n-3,g+5,im,1)
    # corner of Center-gai
    a=A[117]; g=REG['g117']; sc=a.pos(154,109); w=20; im=panel(w,12,'black_concrete'); im[0]='magenta_wool'; im[1:-1,1:-1]=ART.sunset(w-2,10); a.paint(sc-10,g+19,im,1,'cyan_terracotta')
    im=ART.portrait(12,10,((40,40,90),(24,24,54),(90,90,170)),((60,170,230),(200,230,250)),(60,90,210),(30,30,40),seed=5,k=.95); a.paint(sc-6,g+9,im); im=panel(17,5,'blue_wool'); ink(im,SMALL['BOOK'],'white_concrete',0); a.paint(sc-8,g+4,im,0)
    im=panel(19,16,'blue_wool'); im[8:]='lime_wool'; rel=np.full(im.shape,None,object); ink(rel,'シブヤ','white_concrete',2); ink(rel,'カフェ' if 'カフェ' in SG else 'ビル','white_concrete',10); a.paint(sc-10,g+33,im,0,relief=rel); a.props((sc-11)%a.len,21,g+31,g+49)
    im=panel(5,17,'red_wool'); stack(im,'クスリ','white_concrete',0,0,6); a.paint(a.pos(140,113)-2,g+6,im,0)
    im=panel(16,12,'magenta_wool'); im[1:-1,1:-1]=ART.drink(14,10); a.paint(a.pos(131,116)-8,g+28,im); a.props((a.pos(131,116)-8)%a.len,16,g+28,g+40)
    im=panel(8,31,'white_concrete'); stack(im,'もんじゃ','black_concrete',0,0,8)
    # white tower with the round sign on every side
    t=REG['uc']; g=REG['g92']; b=ndimage.binary_dilation(t,np.ones((3,3)),iterations=2); y0=g+38
    for y in range(y0,y0+17): G[:,y][b]=ID['white_concrete']; G[:,y][ndimage.binary_erosion(b,CROSS,iterations=2)]=0
    G[:,y0+16][b]=ID['light_gray_concrete']; i,j=np.argwhere(b).min(0); u,v=np.argwhere(b).max(0)
    uc=[ '#.#.##','#.#.#.','#.#.#.','#.#.#.','###.##']
    for r in range(14):
        for c in range(-7,7):
            q=np.hypot(c+.5,r-6.5); col='blue_wool' if q<6.2 else None
            if 4<=r<9 and -3<=c<3 and uc[r-4][c+3]=='#': col='white_concrete'
            if not col: continue
            y=y0+15-r
            for x,z in ((u,(j+v)//2-c),(i,(j+v)//2+c)): put(x,y,z,col) if j<=z<=v else None
            for x,z in (((i+u)//2+c,v),((i+u)//2-c,j)): put(x,y,z,col) if i<=x<=u else None
    im=panel(4,24,'white_concrete'); stack(im,'カラオケ','black_concrete',0,0,6); zz=np.argwhere(t); xx=zz[:,0].max()
    # two large boards on the roofs behind
    g=REG['g117']
    for x0,k in ((107,'teal'),(134-2,'red_wool')): im=panel(25,13,k); ink(im,'渋谷@8','white_concrete',1,4); im[-3:-1,3:22]='white_concrete'; standing(x0,101,g+38,im)
def number109(h):
    """SHIBUYA 109 at the head of the round tower"""
    m=h.round; c=np.argwhere(m).mean(0)+.5; a=Arc(m,c+[7,-2]); g=h.g; w=SMALL['n109']; y=h.top-2
    im=np.full((w.shape[0],w.shape[1]),None,object); ink(im,w,'red_wool',0,0); a.paint((-w.shape[1]/2)%a.len,y-w.shape[0],im,1,None); a.paint((a.len/2-w.shape[1]/2)%a.len,y-w.shape[0],im,1,None)
    a.paint(-5%a.len,g+9,np.pad(ART.portrait(9,18,((240,130,170),(200,70,130),(250,190,210)),((60,190,190),(140,220,230)),(60,110,200),(250,200,60),seed=9,k=.55),1,constant_values='white_concrete'))
