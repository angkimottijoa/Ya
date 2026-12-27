"""DJI Sky City, Shenzhen (Foster + Partners, 2022): two cores with six hung glass boxes each, the top four storeys of a box stand in a V-truss, a cable bridge joins the towers.
Heights and widths are measured on the published south, east, west and north elevations (they carry a scale); 1.04 blocks = 1 m, so that a storey (4.82 m) is exactly 5 blocks. Rooms, stairs and planting are estimated.
Local frame: u = distance from the axis between the towers (0..108), n = distance north of the south wall of the cores, mirrored for the two towers; y = 8 is the plaza, y = 1 the lower street in the north."""
import math,numpy as np
from facade import ID,rnd
C=108; N0,N1=-50,96; X,Y,Z=2*C+1,246,N1-N0+1; G=np.zeros((X,Y,Z),np.uint8); FR='clay'; DARK='polished_deepslate'
yF=lambda i: 8+5*i
import os
GL=eval(os.environ.get('GL',"(('gray_glass','cyan_glass',None),('gray_glass','black_glass',None))")); LINE=os.environ.get('LINE','half_tile_top'); MU=os.environ.get('MU','black_pane'); MS=int(os.environ.get('MS','4'))
class T:
    """one tower: s = -1 west, +1 east"""
    def __init__(t,s): t.s=s
    def put(t,u,y,n,k):
        x=C+t.s*u; z=N1-n
        if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
    def box(t,u0,u1,y0,y1,n0,n1,k):
        a,b=sorted((C+t.s*u0,C+t.s*u1)); G[max(a,0):b+1,y0:y1+1,max(N1-n1,0):N1-n0+1]=ID[k] if k else 0
    def hatch(t,u,y,n,d):
        """d: way the panel faces, 'n','s','i' (to the axis), 'o' (away from it)"""
        t.put(u,y,n,'hatch_'+({'n':'n','s':'s'}.get(d) or ('e' if (d=='o')==(t.s>0) else 'w')))
def ring(u0,u1,n0,n1,r):
    """cells of ring r with the side they belong to and the run along it"""
    a,b,c,d=u0+r,u1-r,n0+r,n1-r
    for u in range(a,b+1): yield u,c,'s',u-u0; yield u,d,'n',u-u0
    for n in range(c+1,d): yield a,n,'i',n-n0; yield b,n,'o',n-n0
def core(t,R):
    """storeys and walls of the core; R: list of (u0,u1,n0,n1,y1,louvre sides)"""
    M=np.zeros((130,60),bool)
    for y in range(8,max(r[4] for r in R)+1):
        m=np.zeros((130,60),bool)
        for u0,u1,n0,n1,y1,*_ in R:
            if y<=y1: m[u0:u1+1,n0+2:n1+3]=True
        e=m&~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1)&np.roll(m,(1,1),(0,1))&np.roll(m,(1,-1),(0,1))&np.roll(m,(-1,1),(0,1))&np.roll(m,(-1,-1),(0,1)))
        for u,n in np.argwhere(m): t.put(u,y,n-2,DARK if e[u,n] else ('smooth_stone' if (y-8)%5==4 else None))
        for u0,u1,n0,n1,y1,*_ in R:                                                   # grey posts on the corners
            if y<=y1:
                for u in (u0,u1):
                    for n in (n0,n1):
                        if e[u,n+2]: t.put(u,y,n,FR)
def fins(t,R,free):
    """upright fins every third block, horizontal blades on the inner part"""
    for u0,u1,n0,n1,y1,lou in R:
        for u,n,side,q in ring(u0-1,u1+1,n0-1,n1+1,0):
            if (u in(u0-1,u1+1)) and (n in(n0-1,n1+1)): continue
            L=(u1-u0 if side in 'ns' else n1-n0)
            for y in range(8,y1+1):
                if not free(t,u,y,n): continue
                if side in lou:
                    a,b={'n':(0,-1),'i':(1,0)}[side]; t.put(u+a,y,n+b,'half_stone_top' if y%2 else DARK) if 1<q-1<L-1 else None; t.put(u+2*a,y,n+2*b,DARK) if 1<q-1<L-1 else None
                elif 1<q-1<L-1 and (q-1)%3==0: t.put(u,y,n,'post_gray')
        for u,n,side,q in ring(u0,u1,n0,n1,0):                                          # pale rim on top
            t.put(u,y1,n,FR)
def glassbox(t,u0,u1,n0,n1,i0,iT,i1,apex,long_,cor):
    """box from storey i0 to roof i1; from iT on the truss storeys. long_: sides with a V; apex: run of its foot; cor(u,y,n): cell of the core"""
    yb,yT,yt=yF(i0)-2,yF(iT)-1,yF(i1)-1; long_n=u1-u0 if long_=='ns' else n1-n0
    for u in range(u0,u1+1):
        for n in range(n0,n1+1):
            if cor(u,n): continue
            for y in range(yb,yt+1): t.put(u,y,n,None)
            line=(n-n0)%7==3 if long_=='io' else (u-u0)%7==3
            t.put(u,yb,n,'black_concrete' if line else 'mushroom_stem')                      # soffit: cream panels with dark joints
            for i in list(range(i0,iT+1))+[(iT+i1)//2]:
                if i==(iT+i1)//2 and i>iT and not (n>n1-9 if n1<0 else u<u0+8 if u0==73 else u>u1-10): continue     # the hall in the truss storeys has a gallery along the core only
                t.put(u,yF(i)-1,n,'black_concrete' if min(u-u0,u1-u,n-n0,n1-n)<4 else 'smooth_stone')
            t.put(u,yt,n,'smooth_stone')
    louvre=range(yF((i0+iT)//2),yF((i0+iT)//2)+4)                                       # plant storey behind dark blades
    out={'s':(0,-1),'n':(0,1),'i':(-1,0),'o':(1,0)}
    def shown(u,n,sd): a,b=out[sd]; return not cor(u+a,n+b)
    for r in (0,1,2,3):
        for u,n,sd,q in ring(u0,u1,n0,n1,r):
            if cor(u,n): continue
            pu,pn=(u,n0 if sd=='s' else n1) if sd in 'ns' else (u0 if sd=='i' else u1,n)
            if not shown(pu,pn,sd): continue
            corner=(u in(u0+r,u1-r)) and (n in(n0+r,n1-r)); V=sd in long_
            for y in range(yb,yt+1):
                lab=y>yT; k=None; L=u1-u0 if sd in 'ns' else n1-n0
                if y in(yb,yb+1,yT,yt):
                    if r==0: t.put(u,y,n,FR)
                    continue
                fl=(y-7)%5==0
                mull=q%MS==0 and 0<q<L
                if r==0:                                                                 # frame, V, thin ledges and mullions, nothing upright behind them
                    if corner: k=FR
                    elif V and q==apex: k=FR
                    elif lab:
                        if V:
                            f=(y-yT)/(yt-yT); a,b=apex*(1-f),apex+(L-apex)*f
                            if abs(q-a)<=1.01 or abs(q-b)<=1.01 or (y-yT<=2 and abs(q-apex)<=3-(y-yT)): k=FR
                    if k is None and mull and MU and (y not in louvre) and not (V and abs(q-apex)<2): k=MU
                    t.put(u,y,n,k)
                elif r==1:
                    if lab and corner: k=FR
                    elif y in louvre: k='half_tile_top'
                    elif fl and not lab: k=LINE if not corner else FR
                    elif lab and ((y-yT)%5==0): k=LINE
                    else: k=GL[1][0] if lab else GL[0][0]
                    t.put(u,y,n,k)
                elif r==2: t.put(u,y,n,DARK if y in louvre else (GL[1][1] if lab else GL[0][1]))
                elif r==3:
                    k=GL[1][2] if lab else GL[0][2]
                    if y in louvre: k='black_concrete'
                    if k: t.put(u,y,n,k)
    for i in range(i0,iT):                                                              # rows of lights and desks
        for u in range(u0+5,u1-3,6):
            for n in range(n0+5,n1-3,5):
                if cor(u,n): continue
                t.put(u,yF(i+1)-1,n,'light')
                if rnd(u,n,i)<.55: t.put(u,yF(i),n,'half_oak_top'); t.put(u,yF(i),n+1,'half_oak_top') if not cor(u,n+1) else None
    for u in range(u0+6,u1-4,7):
        for n in range(n0+6,n1-4,7):
            if not cor(u,n): t.put(u,yt,n,'light')
def bush(t,u,y,n,h):
    for a in range(-2,3):
        for b in range(-2,3):
            for c in range(3):
                if a*a+b*b+c*c*1.5<h+rnd(u+a,n+b,c): t.put(u+a,y+c,n+b,('leaves','jungle_leaves','oak_leaves')[int(rnd(u,n,7)*3)])
def tree(t,u,y,n,h=8,cone=False):
    for c in range(h): t.put(u,y+c,n,'trunk')
    for c in range(3 if cone else h-3,h+3):
        r=(h+3-c)*.55 if cone else 3.4-abs(c-h)*.55
        for a in range(-4,5):
            for b in range(-4,5):
                if a*a+b*b<=r*r*(.75+.5*rnd(u+a,c,n+b)) and not (a==b==0 and c<h): t.put(u+a,y+c,n+b,'oak_leaves' if rnd(u+a,c+3,n+b)<.7 else 'jungle_leaves')
def garden(t,u0,u1,n0,n1,y,seed,clear=lambda u,n:False,trees=True,rail=True):
    """roof garden: lawn, a winding path, clipped bushes, a wooden deck and a glass rail"""
    for u in range(u0,u1+1):
        for n in range(n0,n1+1):
            if clear(u,n): continue
            e=min(u-u0,u1-u,n-n0,n1-n); p=abs((n-n0)-((n1-n0)/2+math.sin((u-u0)/4+seed)*(n1-n0)*.22)); t.put(u,y-1,n,FR if e==0 else 'smooth_stone' if e==1 or p<1.1 else 'grass_block')
            if e==1 and rail: t.put(u,y,n,'light_gray_pane')
            elif e>3 and p>3 and rnd(u,n,seed)<.05: bush(t,u,y,n,1.5+3*rnd(u,n,seed+1))
            elif e>2 and p>1.6 and rnd(u,n,seed+2)<.1: t.put(u,y,n,'fern' if rnd(u,n)<.5 else 'tuft')
    if trees:
        for q in (.25,.75): tree(t,int(u0+(u1-u0)*q),y,int(n0+(n1-n0)*(.8 if q<.5 else .2)),5)
def tower(s,B,low,top):
    t=T(s); inner,south,outer=B['inner'],B['south'],B['outer']; yl,yp,yi=yF(low),yF(top),yF(inner[1][2])-1
    R=[(41,72,0,17,yl,''),(54,72,17,40,yp,''),(41,53,17,39,yi,'ni')]
    core(t,[r[:5] for r in R]); incore=lambda u,n,y: any(a<=u<=b and c<=n<=d and y<=yy for a,b,c,d,yy,_ in R)
    boxes=[]
    for k,(u0,u1,n0,n1,long_,apex) in dict(south=(42,78,-20,-1,'ns',12),inner=(18,53,18,39,'ns',24),outer=(73,89,18,54,'io',13)).items():
        for i0,iT,i1 in B[k]: boxes.append((k,u0,u1,n0,n1,i0,iT,i1)); 
    hit=lambda t_,u,y,n: not incore(u,n,y) and not any(a<=u<=b and c<=n<=d and yF(i0)-2<=y<=yF(i1)-1 for _,a,b,c,d,i0,iT,i1 in boxes)
    fins(t,R,hit)
    for k,u0,u1,n0,n1,i0,iT,i1 in boxes:
        long_,apex={'south':('ns',12),'inner':('ns',24),'outer':('io',13)}[k]
        cor=(lambda u,n: (54<=u<=72 and 17<=n<=40) or (41<=u<=72 and 0<=n<=17)) if k!='inner' else (lambda u,n: 54<=u<=72 and 17<=n<=40)
        glassbox(t,u0,u1,n0,n1,i0,iT,i1,apex,long_,cor)
    for y in (yl,):                                                                    # garden on the low roof
        garden(t,41,72,0,16,y+1,3+s,trees=False)
    for k,u0,u1,n0,n1,i0,iT,i1 in boxes:
        y=yF(i1); lower=(i0,iT,i1)==B[k][0]
        if k=='inner' and lower:                                                       # black pool under the bridge
            for u in range(u0,u1+1):
                for n in range(n0,n1+1):
                    if u>40: continue
                    e=min(u-u0,n-n0,n1-n); path=25<=n<=32 and u>=30 or u>=38
                    t.put(u,y-1,n,FR if e==0 else 'smooth_stone' if e==1 or path else 'water'); t.put(u,y-2,n,'black_concrete') if e>1 and not path else None
                    if e==1 and not 26<=n<=31: t.put(u,y,n,'light_gray_pane')
        elif k=='inner': garden(t,u0,53,n0,n1,y,5+s,trees=False)
        else: garden(t,u0,u1,n0,n1,y,(9 if k=='south' else 14)+s,trees=not lower)
    # ---- ways from the core into the boxes and onto their roofs
    def way(k,i,roof=False):
        y=yF(i); h=2
        if k=='south': t.box(56,59,y,y+h,-1,0,None); t.box(56,59,y-1,y-1,-1,0,'smooth_stone')
        if k=='outer': t.box(72,73,y,y+h,27,30,None); t.box(72,73,y-1,y-1,27,30,'smooth_stone')
        if k=='inner':
            if y<yi-5 or roof: t.box(53,54,y,y+h,27,30,None)
            else: t.box(54,54,y,y+h,27,30,None)
            t.box(53,54,y-1,y-1,27,30,'smooth_stone')
    for k,u0,u1,n0,n1,i0,iT,i1 in boxes:
        for i in [*range(i0,iT+1),(iT+i1)//2,i1]:
            way(k,i,i==i1)
        if k=='outer' or k=='south':                                                    # rail and leaves away from the door
            y=yF(i1); (t.box(56,59,y,y+2,-3,-1,None) if k=='south' else t.box(73,75,y,y+2,27,30,None))
            (t.box(56,59,y-1,y-1,-3,-1,'smooth_stone') if k=='south' else t.box(73,75,y-1,y-1,27,30,'smooth_stone'))
    y=yF(B['inner'][0][2]); t.box(41,41,y,y+2,27,30,None); t.box(40,41,y-1,y-1,27,30,'smooth_stone'); t.box(40,40,y,y+2,27,30,None)
    # ---- open plan inside the core: shaft and front part joined on every floor, lifts, stairs
    for i in range(0,low):
        y=yF(i); t.box(56,69,y,y+2,17,17,None); t.box(56,69,y-1,y-1,17,17,'smooth_stone')
        if y<yi: t.box(54,54,y,y+2,20,37,None) if not any(a[0]<=i<a[2] for a in B['inner']) else None
        for u in range(45,72,6):
            for n in (4,9,14): t.put(u,yF(i+1)-1,n,'light')
    t.box(45,52,8,yl-6,4,12,DARK)                                                      # lift shaft
    for i in range(0,low):
        for n in (5,8,11): t.box(52,52,yF(i),yF(i)+2,n,n,'iron_block')
    def flight(y,c):
        for q in range(c):
            t.box(64,66,y+q,y+q,24+q,24+q,'qst3'); t.box(64,66,y+q+1,y+q+4,24+q,24+q,None)
        t.box(64,66,y+c-1,y+c-1,24+c,24+c+1,'smooth_stone')
    for i in range(0,top-1): flight(yF(i),5)
    for i in range(0,top-1):
        for n in (21,34): t.put(60,yF(i+1)-1,n,'light')
    # lobby below the plaza, down to the lower street
    t.box(41,72,1,7,0,40,None); t.box(41,72,0,0,0,40,'polished_andesite'); 
    for u,n,sd,q in ring(41,72,0,40,0): t.box(u,u,1,7,n,n,'light_gray_concrete')
    t.box(42,71,7,7,1,39,'smooth_stone'); flight(1,7); t.box(64,66,6,7,24,30,None)
    for q in range(7): t.box(64,66,1+q,1+q,24+q,24+q,'qst3')
    t.box(64,66,7,7,31,32,'smooth_stone')
    for u in range(46,70,6):
        for n in range(4,38,6): t.put(u,7,n,'light')
    t.box(56,61,8,11,0,0,None); t.box(56,61,8,11,-1,-1,None); t.box(54,63,12,12,-4,-1,'half_quartz_bottom')
    return t
def bridge():
    t=T(1); y0=yF(22); 
    for x in range(-40,41):
        u=x; h=2.6*max(0,1-(u/33)**2); y=y0-1+h; f=math.floor(y*2+.5)/2; b=int(math.floor(f)); half=f-b>.4
        for n in range(26,32):
            if abs(u)<=33:
                if half: t.put(u,b+1,n,'half_stone_bottom')
                t.put(u,b,n,'smooth_stone' if n not in(26,31) else FR)
        s=b+1
        if abs(u)<=33:
            for n in (26,31): t.put(u,s,n,'gray_pane'); t.put(u,s+1,n,'gray_pane')
            for n in (27,30):
                if abs(u)<=26: t.put(u,b-1,n,FR)                                       # arched tubes under the deck
        c=y0+4.5+8*(u/41)**2; c=int(round(c)); t.put(u,c,29,'chain_x'); t.put(u,c,28,None)
        d=int(round(y0+4.5+8*((abs(u)+1)/41)**2)); 
        for y in range(c+1,d): t.put(u,y,29,'chain_y')
        if u%8==0 and abs(u)<=33:                                                     # pairs of hangers spread to both sides of the deck
            top=c-1; bot=s+2; 
            for y in range(bot,top+1):
                w=1 if y-bot<(top-bot)*.55 else 0
                for n in ((26,31) if w else (27,30)): t.put(u,y,n,'chain_y')
def site(ts):
    hs=lambda n: 8 if n<=0 else 1 if n>=78 else 8-7*n/78
    for t in ts:
        for n in range(N0,N1+1):
            f=hs(n); g=int(math.floor(f+.5)); up=n<N1 and int(math.floor(hs(n+1)+.5))<g
            for u in range(0,C+1):
                road=u<=4; strip=5<=u<=7; court=9<=u<=18 and 4<=n<=84; pod=19<=u<=90 and 0<=n<=80; h=g
                if pod: continue
                if n<0 or n>84: k='gray_concrete' if (road or n>=N1-1 or n<=N0+1) else 'smooth_stone' if (u%6==0 or n%6==0) else 'light_gray_concrete'
                elif court: h=1; k='polished_andesite' if (u+n)%5 else 'smooth_stone'
                elif road: k='gray_concrete'
                elif strip: h=g+1; k='grass_block' if u<7 else 'light_gray_concrete'
                elif u==8: h=g+1; k='light_gray_concrete'
                elif u>=104: k='gray_concrete'
                else: k='smooth_stone' if (u>101 or n%6==0) else 'light_gray_concrete' if u>98 or u<93 else 'grass_block'
                t.box(u,u,0,max(h-2,0),n,n,'stone'); t.put(u,h-1,n,k)
            if n%6<3: t.put(0,g-1,n,'white_concrete')
        # podium: solid, with leaning panel walls, forecourt cut in on the north side
        for n in range(0,81):
            top=8+int(round(3*n/80)); 
            for u in range(19,91):
                incore=41<=u<=72 and n<=40; fc=36<=u<=77 and 41<=n<=76; lob=incore
                if lob: continue
                if fc: t.put(u,0,n,'smooth_stone' if (u%5==0 or n%5==0) else 'polished_andesite'); continue
                e=u in(19,90) or n==80; w=(35<=u<=78 and 40<=n<=77)
                t.box(u,u,0,top-2,n,n,'light_gray_concrete' if (e or w) else 'stone'); t.put(u,top-1,n,'smooth_stone' if e or w or u in(20,89) else 'grass_block')
                if (e or w) and (u+n)%9==0: t.box(u,u,1,top-2,n,n,'polished_andesite')
                if e: t.put(u,top,n,'half_stone_bottom')
        for n in range(8,78,14):                                                        # upright slots in the side walls
            for q in range(0,6,2): t.box(19,19,2,5,n+q,n+q,None); t.box(20,20,2,5,n+q,n+q,'black_concrete'); t.box(90,90,3,5,n+q,n+q,'black_concrete') if n<60 else None
        t.box(44,69,1,5,76,80,None); t.box(44,69,0,0,76,80,'polished_andesite')                                                          # low wide opening in the north wall
        for u in range(46,69,4): t.put(u,6,78,'light')
        for u in (30,33,80,83): t.box(u,u,2,6,80,80,'black_concrete')
        # glass porch before the core
        for u in range(38,76):
            for n in range(41,56): t.put(u,10,n,FR if (u-38)%6==0 or (n-41)%5==0 or u==75 else 'light_gray_glass')
            t.box(u,u,1,9,55,55,'light_gray_pane'); 
            if (u-38)%6==0: t.box(u,u,1,9,55,55,FR); t.box(u,u,9,9,41,55,FR)
        for n in range(41,56):
            for u in (38,75): t.box(u,u,1,9,n,n,'light_gray_pane' if (n-41)%5 else FR)
        t.box(53,60,1,4,55,55,None); t.box(52,61,5,5,55,58,'half_quartz_bottom'); t.box(52,61,5,5,55,55,FR); t.box(51,62,1,5,40,40,None); t.box(63,70,1,6,41,41,'smooth_stone')
        for a in range(-3,4):                                                           # moss bed with a pine
            for b in range(-2,3):
                if a*a/9+b*b/4<=1.1: t.put(68+a,1,46+b,'moss_block')
        for y in range(2,6): t.put(68,y,46,'trunk')
        for a,b,c in ((0,0,6),(1,1,5),(-2,0,4),(2,-1,4)): 
            for p in (-1,0,1):
                for q in (-1,0,1): t.put(68+a+p,c,46+b+q,'dark_oak_leaves')
        # gardens on the podium
        for (a,b) in ((21,34),(79,88)):
            for n in range(3,78):
                top=8+int(round(3*n/80)); mid=(a+b)/2+math.sin(n/7+t.s)*(b-a)*.28
                for u in range(a,b+1):
                    if abs(u-mid)<1.2: t.put(u,top-1,n,'smooth_stone')
                    elif n%26 in range(4,10) and abs(u-(a+b)/2)<4 : t.put(u,top-1,n,'spruce_planks')
                    elif rnd(u,n,21)<.035: bush(t,u,top,n,1.5+4*rnd(u,n,22))
                    elif rnd(u,n,23)<.1: t.put(u,top,n,'fern' if rnd(u,n)<.4 else 'tuft')
                if n%9==0 and n%26 not in range(3,12): tree(t,int(a+2+rnd(n,a)*(b-a-4)),top,n,7)
        for n in range(3,78): 
            top=8+int(round(3*n/80))
            if 40<=n<=77: [t.put(u,top,n,'light_gray_pane') for u in (35,78)]
        for u in range(35,79): t.put(u,11,77,'light_gray_pane')
        # trees: street rows and the plaza
        for n in range(8,84,7): g=int(math.floor(hs(n)+.5)); tree(t,6,g+1,n,7)
        for n in range(4,92,8): g=int(math.floor(hs(n)+.5)); tree(t,96,g,n,8,True)
        for u in range(12,100,8):
            tree(t,u,1,91,8,True); 
            for n in (-44,-37): (t.box(u-1,u+1,7,7,n-1,n+1,'grass_block'),tree(t,u,8,n,8,True))
        for n in range(-30,-2,8): t.box(95,97,7,7,n-1,n+1,'grass_block'); tree(t,96,8,n,8,True)
        for u in range(1,5):                                                            # crossings
            if u%2: [t.put(u,(1 if n>0 else 8)-1,n,'white_concrete') for n in (*range(86,90),*range(-34,-30))]
        for n in range(-48,-20,9): 
            for q in range(4): t.put(24,8+q,n,'dark_fence')
            t.put(24,12,n,'sea_lantern'); t.put(24,13,n,'half_tile_bottom')
        # way round the lower court up to the road: stairs at its south end
        for q in range(7): t.box(10,14,1+q,1+q,10-q,10-q,'qst2'); t.box(10,14,1,q,10-q,10-q,'light_gray_concrete') if q else None
        t.box(9,18,0,7,0,3,'light_gray_concrete'); 
def dji():
    a=tower(-1,dict(south=((4,12,16),(18,27,31)),outer=((6,14,18),(20,32,36)),inner=((7,18,22),(25,35,39))),32,42)
    b=tower(1,dict(south=((5,14,18),(20,30,34)),outer=((7,16,20),(22,35,39)),inner=((7,18,22),(25,39,43))),35,46)
    site([a,b]); bridge(); return G
