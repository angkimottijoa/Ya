"""Shibuya Stream (180 m, 35 storeys, 2018), 1 block = 1 m.
From the open survey PLATEAU Shibuya-ku 2025 (stream_survey.json): outline and heights, storey lines, and the place of every white panel on the four
fronts of the tower. Two panels of the shady fronts in ten were hidden by reflections and follow the storey above. The base is occluded by its
neighbours in the survey: its volumes are measured, its fronts drawn after the visible parts.
x runs along the river front (front = +z), the great stairs lie at the right end."""
import json,os,numpy as np
from scipy import ndimage
from facade import ID,rnd,CROSS
D=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'stream_survey.json')))
X,Y,Z=122,190,62; x0,z0=62,33                                                                      # cell (x0,z0) = middle of the survey
FR={n:np.array([list(r) for r in v]) for n,v in D['fronts'].items()}
for _r in FR.values():                                                                                # every panel is at least two storeys high; shorter marks are reflections
    _l,_n=ndimage.label(_r=='P')
    for _i,_s in enumerate(ndimage.find_objects(_l),1):
        if _s[0].stop-_s[0].start<6 and _s[0].start>12:
            for _y,_c in np.argwhere(_l==_i): _r[_y,_c]='B' if (_r[_y]=='B').sum()>5 else 'W'
G=np.zeros((X,Y,Z),np.uint8); GL=os.environ.get('GL','cyan_glass,gray_glass,black_glass').split(','); FRAME=os.environ.get('FRAME','light_gray_pane'); DEEP=int(os.environ.get('DEEP','1')); LINES=int(os.environ.get('LINES','0')); HATCH=('hatch_s','hatch_n','hatch_w','hatch_e')
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def box(a,b,y0,y1,c,d,k):
    G[max(a,0):b,max(y0,0):y1,max(c,0):d]=ID[k] if k else 0
XX,ZZ=np.meshgrid(np.arange(X)-x0,np.arange(Z)-z0,indexing='ij')                                       # metres
xs,zs=XX+.5,ZZ+.5
TOWER=(xs>-38)&(xs<38)&(zs<17)&(zs>-23)&~((xs<-14)&(zs<-23+(-xs-14)*.25))
HP=np.zeros((X,Z),int)                                                                               # base: measured volumes, edges straightened
def vol(a,b,c,d,h): HP[(xs>a)&(xs<b)&(zs>c)&(zs<d)]=h
vol(-38,38,-23,17,41); vol(17,44,-23,20,36); vol(38,44,-23,-15,29); vol(38,44,-15,-5,29); vol(17,38,-27,-23,29); vol(44,51,-15,-2,22); vol(-14,17,17,19,29); vol(-38,-14,17,20,36); vol(-60,-38,-10,18,23)
for i in range(22): HP[(xs<-38-i)&(xs>-39-i)&(zs<-14+i*.35)]=0; HP[(xs<-38-i)&(xs>-39-i)&(zs>18-i*.12)]=0
HP[(xs<-38)&(zs<-14)]=0; HP[TOWER]=41; HP[(xs>-60)&(xs<-38)&(zs>-13+(-xs-38)*.35)&(zs<18-(-xs-38)*.12)]=23
ST=[41,48,54,58,62,65,68,72,76,82,86,90,94,98,103,107,111,115,120,124,128,132,137,141,145,150,154,158,162,166,171,176,182]
LOW=[0,5,10,14,19,23,28,32,36,41]
def kind(face,c,y):
    """what the survey shows at column c (metres) and height y of a tower front"""
    r=FR[face]; W=r.shape[1]; c0={'back_pv':-38,'side_pu':-23,'front_mv':-38,'side_mu':-17}[face]; i=min(max(c-c0,0),W-1); return r[y-41,i]
def low(face,c,y):
    """fronts of the base: the same panels over two storeys, strips of plants, metal walls"""
    s=sum(y>=t for t in LOW)-1; pair=s//2; f={'back_pv':0,'side_pu':1,'front_mv':2,'side_mu':3}[face]; q=c+60+(0,3,1,4,2)[(pair+f)%5]; i=q//6; o=int(rnd(i,pair,f,3)*3); w=1 if rnd(i,pair,f,5)<.25 else 2; p=o<=q-i*6<o+w
    if face=='side_pu' and y<23: return 'P' if (c+60)%4<2 else 'B' if y+1 in LOW else 'W'                                     # white ribs behind the ball court
    if face=='side_pu' and y<41: return 'P' if y in(35,36) or p and y>36 else 'L' if y<35 and c%9 not in(3,4) else 'W'
    if p: return 'P'
    if y>=28 and face in('back_pv','front_mv') and c in{'back_pv':(-20,-19,-10,-9,-2,-1,7,8,14,15),'front_mv':(-24,-23,-9,-8,6,7,21,22)}[face]: return 'G'
    if (face=='back_pv' and ((c<-20 and y>=36) or (-20<=c<-4 and y>=28) or (c<-10 and 23<=y<28))) or (face=='front_mv' and y>=23 and (c//13)%2==0): return 'L'
    return 'B' if y+1 in LOW else 'W'
def lamp_at(i,s,f): return rnd(i//3,s,f,11)<.22
def cells(S,y,tower):
    """walls of one level, seven layers deep"""
    P=np.pad(S,7)
    n=[np.zeros_like(S,int) for _ in range(4)]
    for k,(dx,dz) in enumerate(((0,1),(0,-1),(-1,0),(1,0))):
        q=np.full(S.shape,9)
        for i in range(7,0,-1): q[~P[7+dx*i:7+dx*i+X,7+dz*i:7+dz*i+Z]]=i-1
        n[k]=q
    N=np.stack(n); m=N.min(0); b=N.argmin(0)
    for x,z in np.argwhere(S&(m<9)):
        yield x,z,int(m[x,z]),int(b[x,z]),N[:,x,z]
FACE=('back_pv','front_mv','side_pu','side_mu')
def col(f,x,z): return (x-x0,-(x-x0)-1,z-z0,-(z-z0)-1)[f]
def wall(x,y,z,d,f,N,tower,St):
    """block d layers behind the face"""
    s=sum(y>=t for t in St)-1; face=FACE[f]; c=col(f,x,z); get=(lambda f_,c_:kind(FACE[f_],c_,y)) if tower else (lambda f_,c_:low(FACE[f_],c_,y)); k=get(f,c); f0=y-St[s]; up=St[s+1]-1-y
    if d==0:                                                                                         # corners belong to two fronts
        e=[i for i in range(4) if N[i]==0]
        if len(e)>1:
            ks=[get(i,col(i,x,z)) for i in e]; return 'white_concrete' if 'P' in ks else 'white_pane'
    if k=='P':
        if d==0: return 'white_concrete'
        k='W' if up or not 54<=y<171 else 'B'
    if k=='G' and d==0: return ('moss_block' if rnd(c,y,f)<.35 else 'oak_leaves')
    if k=='L': return 'clay' if d==1 else 'light_gray_pane' if d==0 and c%3==0 else None
    if tower and y>=171:                                                                             # open screen round the roof: steel rails and slim uprights
        if d==0: return 'plate_top' if y in(174,178) else 'white_concrete' if y==181 else 'white_pane' if c%3==0 else None
        if d==1: return 'light_gray_glass' if y<181 else 'plate'
        return None
    if tower and y<54:                                                                               # two storeys of planted terraces: deep openings, dark glass far behind
        if k=='G' and d==1: return 'oak_leaves'
        if f0==0: return 'smooth_stone'
        if up==0: return 'smooth_stone'
        if d==0 and f0==1: return 'light_gray_pane'
        return None
    if d==0: return 'white_pane' if c%3==0 else None                                                  # slim uprights, unbroken from the terraces to the roof
    shop=y<5
    if d==1: return GL[0]                                                                             # outer glass: one plane across windows and floors
    if d>1 and sorted(N)[1]<7 and not shop: return GL[1] if d==2 else 'black_concrete'                  # dark post in the corner, or the sky shines through both fronts
    if d==2:                                                                                         # air gap with slim inner uprights
        if k=='B': return GL[1] if DEEP else HATCH[f]
        return FRAME if c%3==0 else 'plate_top' if up==1 and LINES else None
    if d==3: return HATCH[f] if DEEP and k=='B' else GL[1]                                            # second glass, the trapdoors stand behind it
    if shop: return 'lamp' if lamp_at(c,s,f+7) else ('black_concrete','spruce_planks','quartz','black_concrete')[int(rnd(c//3,s,f,9)*4)]
    if d==4: return 'polished_deepslate' if k=='B' else 'plate_top' if up==1 else None                 # the ceiling runs on into the room
    if d==5: return GL[2]
    return 'black_concrete'
def level(S,y,tower,St):
    for x,z,d,f,N in cells(S,y,tower): put(x,y+1,z,wall(x,y,z,d,f,N,tower,St))
def er(m,n): return ndimage.binary_erosion(m,CROSS,iterations=n)
def base():
    G[:,0]=0; g=(xs>-61)&(xs<56)&(zs>-29)&(zs<27); G[:,0][g]=ID['polished_andesite']; e=g&~er(g,1); G[:,0][e]=ID['smooth_stone']
    for y in range(0,41):
        S=HP>y; level(S,y,False,LOW); c=er(S,7)&~er(S,8); G[:,y+1][c]=ID['black_concrete']
        if y+1 in LOW: G[:,y+1][er(S,6)]=ID['polished_deepslate']
    top=np.where(HP>0)                                                                               # flat roofs with a thin edge
    for h in np.unique(HP[HP>0]):
        m=(HP==h); G[:,h][m&er(HP>=h,1)]=ID['light_gray_concrete']; e=m&~er(HP>=h,1); G[:,h][e]=ID['smooth_stone']; 
        if h<41: G[:,h+1][e&(G[:,h+1]==0)]=ID['plate']
def terraces():
    """two open storeys between base and hotel"""
    for y in range(41,54):
        for x,z in np.argwhere(er(TOWER,4)&~er(TOWER,5)): put(x,y+1,z,'smooth_stone' if y in(41,47,48,53) else 'black_glass' if (x+z)%5 else 'light_gray_concrete')
        for x,z in np.argwhere(er(TOWER,5)&~er(TOWER,6)): put(x,y+1,z,'lamp' if y in(43,44,50,51) and (x+z)//4%3==0 else 'gray_concrete')
    for y in (41,47,48,53): G[:,y+1][er(TOWER,1)&~er(TOWER,5)]=ID['smooth_stone' if y!=41 else 'polished_andesite']
    for y in (46,52):
        m=er(TOWER,2)&~er(TOWER,3)&((XX+ZZ)%5==0); G[:,y+1][m]=ID['light']
def body():
    for y in range(41,182):
        level(TOWER,y,True,ST)
        if 54<=y<167: c=er(TOWER,7)&~er(TOWER,8); G[:,y+1][c]=ID['black_concrete']
        if y+1 in ST[2:-3]: G[:,y+1][er(TOWER,6)&~er(TOWER,8)]=ID['polished_deepslate']
def court():
    """ball court on the southern base under a high net"""
    m=HP==23; m&=xs<-38; e=m&~er(m,1); G[:,23][er(m,1)]=ID['green_wool']; G[:,24][m]=0; G[:,23][e]=ID['smooth_stone']
    li=er(m,3)&~er(m,4); G[:,23][li]=ID['white_concrete']; G[:,23][er(m,3)&((XX==-48)|(ZZ==4)&(abs(XX+48)<0))]=ID['white_concrete']
    q=np.hypot(xs+47.5,zs-4); G[:,23][er(m,3)&(q>=2.5)&(q<3.6)]=ID['white_concrete']
    for x,z in np.argwhere(e):
        p=(XX[x,z]%7==0) or (ZZ[x,z]%7==0 and XX[x,z]<-55); 
        for y in range(24,38): put(x,y,z,'post' if p else 'light_gray_pane' if y<27 else 'chain_y' if (XX[x,z]+ZZ[x,z])%3==0 else None)
        put(x,38,z,'plate')
    for x,z in np.argwhere(er(m,1)):
        if XX[x,z]%7==0: put(x,38,z,'chain_z')
        elif ZZ[x,z]%7==0: put(x,38,z,'chain_x')
def stairs():
    """the great stairs to the river square, under the glass box at the northern end"""
    a,b=x0+18,x0+28
    for x in range(a,b):
        for i in range(17):                                                                          # i metres into the building
            z=z0+19-i; h=min(int(i*.7),10)
            for y in range(1,19): put(x,y,z,None)
            for y in range(1,h+1): put(x,y,z,'smooth_stone')
            if x in(a+5,) and i: put(x,h+1,z,'post')
            put(x,19,z,'smooth_stone'); put(x,18,z,'light' if x%4==0 and i%4==2 else None)
        for y in range(11,19): put(x,y,z0+2,'light_gray_glass' if (x-a)%3 else 'white_concrete')
    for z in range(z0+3,z0+20):
        for y in range(1,19): put(a-1,y,z,'light_gray_glass' if y%5 else 'smooth_stone'); put(b,y,z,'light_gray_glass' if y%5 else 'smooth_stone')
    for x in range(x0-37,x0+17):                                                                      # shops on the ground floor behind slim columns
        for y in range(1,5):
            for z in range(z0+15,z0+20):
                if HP[x,z]>0: put(x,y,z,'white_concrete' if (x%6==0 and HP[x,min(z+1,Z-1)]==0) else 'light_gray_glass' if z==z0+15 else None)
            if HP[x,z0+13]>0: put(x,y,z0+14,'lamp' if y==3 and x%3 else ('quartz','spruce_planks','bamboo_planks')[int(rnd(x//4,2,5)*3)] if y<3 else 'smooth_stone')
    for i,x in enumerate(range(x0-34,x0+16,8)):
        z=z0+23; put(x,0,z,'grass_block'); [put(x,y,z,'trunk') for y in range(1,5)]
        for u in range(-2,3):
            for v in range(-2,3):
                for w in range(-1,3):
                    if u*u+v*v+(w-.5)**2*1.3<5.4 and rnd(x+u,z+v,w)<.85: put(x+u,5+w,z+v,'oak_leaves',False)
def roof():
    """deck 14 m below the top of the screen; plant, walkway and helipad where the aerial photograph shows them"""
    t=er(TOWER,2); G[:,167][t]=ID['light_gray_concrete']; w=t&~er(TOWER,7); G[:,168:171][:, :,:]=G[:,168:171]
    for y in (168,169,170,171): G[:,y][w&~er(TOWER,3)]=ID['smooth_stone']; G[:,y][er(TOWER,6)&~er(TOWER,7)]=ID['light_gray_concrete']
    G[:,172][w]=ID['smooth_stone']; G[:,173][er(TOWER,6)&~er(TOWER,7)]=ID['plate']
    for x,z in np.argwhere(er(TOWER,2)&~er(TOWER,3)):                                                   # steel frames that hold the screen
        a=min(abs(z-z0-15),abs(z-z0+21)); u=XX[x,z] if a<2 or XX[x,z]<-14 and z<z0-8 else ZZ[x,z]
        if u%7==3:
            for y in range(173,182): put(x,y,z,'post')
    for x,z in np.argwhere(er(TOWER,2)&~er(TOWER,6)):
        if XX[x,z]%7==3 and (z<z0-10 or z>z0+9) or ZZ[x,z]%7==3 and (x<x0-31 or x>x0+31): put(x,181,z,'chain_z' if (z<z0-10 or z>z0+9) and abs(XX[x,z])<32 else 'chain_x')
    def b(a0,a1,c0,c1,h,k='white_concrete',top='plate'):
        """box given by picture coordinates of the aerial photograph (u to the right, v up)"""
        i0,i1=x0-int(round(a1)),x0-int(round(a0)); j0,j1=z0+int(round(c0)),z0+int(round(c1)); box(i0,i1,168,168+h,j0,j1,k); box(i0,i1,168+h,169+h,j0,j1,top) if top else None; return i0,i1,j0,j1
    b(-11.6,-8.6,-5.6,8.4,9,'white_concrete'); b(-6,.5,0,3.7,4); b(-7.8,-5,-5.3,-1.6,4); b(-21,-14.4,5.6,8.7,4); b(-26.4,-23.4,-13,-7.5,4); b(-14.2,-12.5,-5.5,-.8,3); b(-26.5,-23,4.8,6.8,3)
    for a0,a1,c0,c1 in ((7,24,4.2,8),(6.6,21,-3.2,1)):                                                    # rows of cooling towers
        i0,i1,j0,j1=b(a0,a1,c0,c1,4,'clay',None)
        for x in range(i0,i1):
            for z in range(j0,j1): put(x,172,z,'black_concrete' if (x-i0)%3==1 and (z-j0) in(1,2) else 'plate')
    b(20,24,-11,-7,4,'clay'); b(-4,15,-13,-6,5,'light_gray_concrete','polished_andesite'); b(1,7,-12,-7.5,6,'gray_concrete'); b(-15,-6,-17,-12.5,14,'light_gray_concrete','smooth_stone')
    i0,i1,j0,j1=b(-14,14,-20,-17.7,3,'smooth_stone','plate_dark')
    i0,i1,j0,j1=x0+17,x0+28,z0-6,z0+5                                                                 # helipad on its frame, level with the top of the screen
    for x in range(i0,i1):
        for z in range(j0,j1):
            e=x in(i0,i1-1) or z in(j0,j1-1); u,v=x-i0-5,z-j0-5; H=abs(u)==1 and abs(v)<=2 or v==0 and abs(u)<=1; r=3.4<=np.hypot(u,v)<4.4
            put(x,181,z,'orange' if e or r else 'white_concrete' if H else 'warped_planks')
            if (x-i0)%5==0 and (z-j0)%5==0: [put(x,y,z,'post') for y in range(168,181)]
            if e: put(x,180,z,'plate_top')
def stream():
    base(); body(); terraces(); court(); stairs(); roof(); return G
