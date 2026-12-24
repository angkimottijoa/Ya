"""House fronts of Shibuya. Outlines and roof heights are surveyed; the fronts are drawn: a handful of building types, each in thin layers
   -1  outside the wall: iron trapdoors as floor lines, signs
    0  frame or uprights     1  glass, one colour per building     2  what shows through it: blinds, lit rooms, posters     3  dark backing
and the signs of the crossing: letters in blocks and trapdoors on coloured boards, tall projecting signs, boards on roofs with scaffolding behind.
Posters and lettering are made up, apart from the names of the buildings."""
import numpy as np
from scipy import ndimage
from facade import ID,rnd,CROSS
from shibuya import F,G,H,K,L,X,Z,TOP,LOW,wide,walk,road,put,gy
FONT={k:v.split() for k,v in dict(A='01110 10001 11111 10001 10001',B='11110 10001 11110 10001 11110',C='01111 10000 10000 10000 01111',D='11110 10001 10001 10001 11110',E='1111 1000 1110 1000 1111',F='1111 1000 1110 1000 1000',
 G='01111 10000 10011 10001 01111',H='10001 10001 11111 10001 10001',I='1 1 1 1 1',K='1001 1010 1100 1010 1001',L='1000 1000 1000 1000 1111',M='10001 11011 10101 10001 10001',N='10001 11001 10101 10011 10001',O='01110 10001 10001 10001 01110',
 P='1110 1001 1110 1000 1000',Q='01110 10001 10101 10010 01101',R='1110 1001 1110 1010 1001',S='01111 10000 01110 00001 11110',T='11111 00100 00100 00100 00100',U='10001 10001 10001 10001 01110',V='10001 10001 10001 01010 00100',W='10001 10001 10101 11011 10001',
 X='10001 01010 00100 01010 10001',Y='10001 01010 00100 00100 00100').items()}
FONT.update({'0':'0110 1001 1001 1001 0110'.split(),'1':'01 11 01 01 01'.split(),'2':'1110 0001 0110 1000 1111'.split(),'4':'1010 1010 1111 0010 0010'.split(),'9':'0110 1001 0111 0001 0110'.split(),' ':'0 0 0 0 0'.split(),'-':'000 000 111 000 000'.split(),"'":'1 1 0 0 0'.split(),
 'カ':'00100 11111 00101 01001 10011'.split(),'ラ':'11111 00000 11111 00001 01110'.split(),'オ':'00010 11111 00110 01010 10010'.split(),'ケ':'01000 01111 10010 00010 00100'.split(),'ク':'01111 01001 10001 00010 01100'.split(),'ス':'11111 00010 00100 01010 10001'.split(),'リ':'1001 1001 1001 0001 0010'.split(),
 'ビ':'10101 10010 11100 10000 01111'.split(),'ル':'01010 01010 01010 01011 10010'.split(),'シ':'11001 00001 11001 00010 11100'.split(),'ブ':'11101 00010 00010 00100 11000'.split(),'ヤ':'01000 11111 01001 01010 01000'.split()})
def text(t):
    rows=[[] for _ in range(5)]
    for i,ch in enumerate(t):
        for r in range(5): rows[r]+=([0] if i else [])+[int(c) for c in FONT[ch][r]]
    return np.array(rows,bool)

TOWERS=(142,191); BRIDGES=(175,151,200); SKIP=(178,)
T=np.zeros((X,Z),int); m=(L>0)&~np.isin(L,TOWERS+BRIDGES+SKIP); T[m]=np.round(F['roof'][m]-15.2).astype(int)+LOW+1; T=np.where(m,np.maximum(T,H+3),0)
for k in np.unique(L[m]):                                                                               # surveyed roofs without crumbs
    s=L==k; i,j=np.argwhere(s).min(0); u,v=np.argwhere(s).max(0)+1; c=T[i:u,j:v]; q=s[i:u,j:v]; f=np.where(q,c,np.median(c[q])).astype(int); c[q]=ndimage.median_filter(f,5)[q]
s=L==221; dd=ndimage.distance_transform_edt(s); T[s]=np.where((dd[s]>4)&(np.argwhere(s)[:,0]>105),H[s]+96,H[s]+26)       # Mark City: tower on a base (its height is not in the survey)
for k in np.unique(L[T>0]):                                                                             # masts and cranes that the survey counts as houses
    s=L==k; t=int(np.median(T[s]-H[s]))
    if s.sum()<40 and t>30: print('left out: lot',int(k),'cells',int(s.sum()),'height',t); T[s]=0; L[s]=0
T=np.minimum(T,TOP-12)
FREE=~((L>0)&~np.isin(L,BRIDGES))

def pick(l,*a): return l[int(rnd(*a)*len(l))%len(l)]
def patch(a,y,b,cols,w=4,h=3):
    """poster-like patches of colour, larger than single blocks"""
    i,j=a//w,y//h; c=min(((a-(i+p)*w-rnd(i+p,j+q,b,1)*w)**2+((y-(j+q)*h-rnd(i+p,j+q,b,2)*h)*1.3)**2,rnd(i+p,j+q,b,3)) for p in(-1,0,1) for q in(-1,0,1)); return cols[int(c[1]*len(cols))]
POST=('red_wool','warped_planks','warped_planks','spruce_planks','bamboo_planks','black_concrete','polished_andesite','lime','teal')
def room(a,q,fl,b,lit=.2):
    """behind the glass: a lit room, a drawn blind or dark"""
    v=rnd(a//3,fl,b,5); return 'lamp' if v<lit and q in(1,2) else 'quartz' if v>.72 and q>=1 else None

# ---- building types: (column, columns, row in the storey 0..3, storey, layer, side wall?) -> block
def s_louvre(c):
    a,N,q,fl,d,b,y=c
    if d==-1: return 'plate' if q==0 else None
    if d==0: return 'quartz' if a in(0,N-1) else 'light_gray_pane' if a%3==0 else 'quartz' if q==0 else 'light_gray_glass'
    if d==1: return 'plate' if q==0 else 'light_gray_glass' if a%3 else None
    if d==2: return patch(a,y,b,POST)
    return 'black_concrete'
def s_grid(c,frame='polished_andesite',glass='gray_glass',sill='plate',bay=4):
    a,N,q,fl,d,b,y=c
    if d==0: return frame if q==0 or a%bay==0 or a==N-1 else sill if q==1 else None
    if d==1: return frame if q==0 or a%bay==0 else glass
    if d==2: return room(a,q,fl,b) or 'gray_glass'
    return 'black_concrete'
def s_curtain(c,glass='light_blue_glass',fin='light_gray_pane'):
    a,N,q,fl,d,b,y=c
    if d==0: return fin if a%3==0 else 'plate_top' if q==0 else None
    if d==1: return 'smooth_stone' if q==0 else glass
    if d==2: return 'plate' if q==0 else room(a,q,fl,b,.14) or 'gray_glass'
    return 'black_concrete'
def s_bands(c):
    a,N,q,fl,d,b,y=c; col=pick(('red_wool','copper','red_wool','brown_terracotta','orange','teal','white_concrete'),fl,b)
    if d==-1: return 'plate' if q==1 and fl%2 else None
    if q<2: return col if d==0 else 'black_concrete' if d>1 else 'smooth_stone'
    if d==0: return 'black_pane' if a%2==0 else None
    if d==1: return 'gray_glass'
    if d==2: return 'lamp' if rnd(a//4,fl,b,7)<.35 else patch(a,y,b,('black_concrete','black_concrete','red_wool','quartz','blue_wool'),3,2)
    return 'black_concrete'
def s_brick(c,wall='bricks'):
    a,N,q,fl,d,b,y=c; p=a%5 in(0,1,4) or a==N-1
    if d==0: return wall if p else None
    if d==1: return wall if p else 'polished_deepslate' if q==0 else 'plate_dark' if q==1 and 0 else 'gray_glass'
    if d==2: return room(a,q,fl,b,.12) or 'black_glass'
    return 'black_concrete'
def s_ribs(c,rib='quartz',glass='gray_glass'):
    a,N,q,fl,d,b,y=c; p=a%3==0 or a==N-1
    if d==0: return rib if p else None
    if d==1: return rib if p else 'white_concrete' if q==0 else glass
    if d==2: return room(a,q,fl,b,.12) or 'black_glass'
    return 'black_concrete'
def s_balcony(c):
    a,N,q,fl,d,b,y=c
    if d==-1: return 'plate' if q==0 else 'light_gray_pane' if q==1 else None
    if d==0: return 'smooth_stone' if q==0 or a%6==0 else None
    if d==1: return 'white_concrete' if a%6==0 or q==0 else 'cyan_glass'
    if d==2: return room(a,q,fl,b,.25) or 'gray_glass'
    return 'black_concrete'
SIDE=('light_gray_concrete','polished_andesite','white_concrete','clay','polished_diorite','smooth_stone','sandstone','polished_tuff')
def s_side(c):
    a,N,q,fl,d,b,y=c; w=pick(SIDE,b,17); hole=a%6 in(2,3) and q in(1,2) and 1<a<N-2 and rnd(b,9)<.75
    if d==0: return ('plate' if q==1 else None) if hole else w
    if d==1: return 'gray_glass' if hole else w
    return ('black_glass' if d==2 else 'black_concrete') if hole else None
def s_109(c):
    a,N,q,fl,d,b,y=c
    if d==0 or d==1: return 'smooth_stone'
    return None
def s_109wing(c):
    a,N,q,fl,d,b,y=c; s=N>14 and .3*N<a<.62*N and fl<5
    if d==0: return ('black_pane' if a%2==0 else None) if s else 'smooth_stone'
    if d==1: return ('blue_glass' if q else 'polished_deepslate') if s else 'smooth_stone'
    return 'black_concrete' if s else None
STY=dict(louvre=s_louvre,grid=s_grid,curtain=s_curtain,bands=s_bands,brick=s_brick,ribs=s_ribs,balcony=s_balcony,side=s_side,t109=s_109,w109=s_109wing,
 gridw=lambda c:s_grid(c,'white_concrete','light_blue_glass','plate',3),gridc=lambda c:s_grid(c,'polished_andesite','gray_glass','copper_sill',4),cyan=lambda c:s_curtain(c,'cyan_glass'),dark=lambda c:s_curtain(c,'gray_glass','white_pane'),
 tuff=lambda c:s_brick(c,'polished_tuff'),tan=lambda c:s_brick(c,'sandstone'),ribg=lambda c:s_ribs(c,'light_gray_concrete','cyan_glass'),green=lambda c:s_curtain(c,'green_glass'))
MIX=('grid','curtain','bands','brick','ribs','balcony','gridw','cyan','dark','tuff','tan','ribg','grid','ribs','louvre','bands')
MAIN={171:'louvre',154:'louvre',117:'ribs',77:'gridc',114:'w109',156:'ribs',92:'balcony',97:'grid',221:'gridw',220:'ribg',219:'tan',129:'dark',197:'ribg',99:'curtain',128:'cyan',205:'cyan',195:'bands',140:'curtain',69:'green',50:'ribg',213:'ribs',125:'dark',159:'dark',133:'ribs',136:'curtain',179:'tuff',148:'ribg',5:'cyan'}

class House:
    def __init__(s,k):
        s.k=k; m=L==k; s.m=m; s.E=[]; idx=np.argwhere(m); s.idx=idx; near=m&ndimage.binary_dilation(walk|road,CROSS,iterations=4); s.g=int(np.median(H[near] if near.any() else H[m])); s.top=int(T[m].max())
        P=idx+.5; best=np.full(len(idx),1e9); s.e=np.zeros(len(idx),int); s.a=np.zeros(len(idx),int)
        for j,(_,x0,z0,x1,z1) in enumerate(F['edges'][F['edges'][:,0]==k]):
            l=np.hypot(x1-x0,z1-z0); t=np.array([x1-x0,z1-z0])/max(l,.01); n=np.array([t[1],-t[0]]); mid=np.array([(x0+x1)/2,(z0+z1)/2]); p=mid+n*1.5
            if 0<=p[0]<X and 0<=p[1]<Z and m[int(p[0]),int(p[1])]: n=-n
            r=np.array([n[1],-n[0]]); ax=0 if abs(r[0])>=abs(r[1]) else 1; sg=1 if r[ax]>0 else -1; ends=sorted((sg*(x0,z0)[ax],sg*(x1,z1)[ax])); lo=int(np.ceil(ends[0]-.5)); N=int(np.floor(ends[1]-.5))-lo+1
            fr=0
            for q in (1.5,3,5,7,9):
                for w in (.25,.5,.75):
                    c=np.array([x0+(x1-x0)*w,z0+(z1-z0)*w])+n*q
                    if 0<=c[0]<X and 0<=c[1]<Z: u=int(c[0]),int(c[1]); fr=max(fr,2 if wide[u] else 1 if road[u] or walk[u] else 0)
            s.E.append(dict(n=n,ax=ax,sg=sg,lo=lo,N=max(N,1),front=fr,l=l,step=(int(np.sign(n[0])),0) if ax==1 else (0,int(np.sign(n[1])))))
            u=np.clip(((P-[x0,z0])@t),0,l); dist=np.hypot(P[:,0]-x0-u*t[0],P[:,1]-z0-u*t[1]); w=dist<best-1e-6; best[w]=dist[w]; s.e[w]=j; s.a[w]=np.clip(sg*idx[w,ax]-lo,0,max(N,1)-1)
        s.best=best; s.em=np.full((X,Z),-1,np.int16); s.am=np.zeros((X,Z),np.int16); s.em[m]=s.e; s.am[m]=s.a
    def style(s,e):
        ed=s.E[e]
        if s.k in MAIN: return MAIN[s.k] if ed['front'] or s.k in(171,154,114,99,221,129,197) else 'side'
        return pick(MIX,s.k,31) if ed['front'] and ed['l']>5 else 'side'
FASC=('red_wool','yellow_wool','blue_wool','lime','orange','white_concrete','light_blue_wool','teal','magenta_wool','black_concrete')
GOODS=('red_wool','white_concrete','yellow_wool','light_blue_wool','magenta_wool','spruce_planks','bamboo_planks','lime','quartz','copper')
def shop(a,N,r,d,b,e):
    """ground floor: pillars, a shop window full of goods, a coloured fascia"""
    i=(a-1)//7; col=pick(FASC,b,e,i,41)
    if a%7==0 or a==N-1: return ('quartz' if b%2 else 'polished_andesite') if d<2 else None
    if r==5: return ('smooth_stone' if b%3 else 'polished_deepslate') if d<3 else None
    if r==4: return col if d==0 else 'light' if d==1 and a%3==0 else 'smooth_stone' if d==3 else None
    if d==0: return None
    if d==1: return None if r<4 and a%7 in(3,4) and r<3 else 'light_gray_glass'
    if d==2: return ('lamp' if r==3 and a%2 else pick(GOODS,a//2,b,e,r) if r<3 and rnd(a//2,b,e,8)<.7 else None)
    return pick(('quartz','bamboo_planks','spruce_planks','white_concrete'),b,i,43)
def cube(D):
    """layer number of every cell of a level: 0 at the wall"""
    s=D; out=np.full(s.shape,9,np.int8); out[s]=4
    for i in range(4): e=ndimage.binary_erosion(s,CROSS,border_value=1); out[s&~e]=np.minimum(out[s&~e],i); s=e
    return out
import shibuya_land as LAND
def fronts(HS):
    owner=np.zeros((X,Z),int)
    for y in range(int(min(h.g for h in HS.values())),int(T.max())+1):
        sol=T>=y; D=cube(sol)
        for x,z in np.argwhere(D<4):
            k=L[x,z]; h=HS[k]
            if T[x,z]==y: continue                                                                      # roof
            r=y-h.g; d=int(D[x,z]); Tr=int(T[x,z])-y; e=h.em[x,z]; ed=h.E[e]; a=int(h.am[x,z]); N=ed['N']
            if r<=0: G[x,y,z]=ID['smooth_stone']; continue
            if k in LAND.A or k==92:
                key=LAND.front(int(k),int(x),int(z),r,d,Tr)
                if key!='':
                    if key: G[x,y,z]=ID[key]
                    continue
            st=h.style(e); inner=h.bm[x,z]>5.5                                                           # penthouses stand back from the street
            if r<=5 and ed['front'] and not inner and h.top-h.g>7 and st not in('t109','w109'): key=shop(a,N,r,d,int(k),int(e))
            else:
                q,fl=(r-6)%4,(r-6)//4
                if k==114 and h.round[x,z]: st='t109'
                elif inner and k!=221: st='side'
                if k==221 and T[x,z]-h.g<40: st='ribg'
                if T[x,z]-y<=1 and T[x,z]-h.g>7: key='smooth_stone' if st in('louvre','grid','gridc','dark','curtain','cyan','t109','w109','green','balcony') else None; key=key or STY[st]((0,9,0,fl,0,int(k),y)) if d==0 else 'smooth_stone' if d==1 else None      # closed band under the roof
                else: key=STY[st]((a,N,q,fl,d,int(k),y))
                if key=='copper_sill': key='plate'
            if key: G[x,y,z]=ID[key]
            if d==0 and r>5 and st in('louvre','bands','balcony') and T[x,z]-y>1:
                o=STY[st]((a,N,(r-6)%4,(r-6)//4,-1,int(k),y)); u,v=x+ed['step'][0],z+ed['step'][1]
                if o and 0<=u<X and 0<=v<Z and T[u,v]<y and G[u,y,v]==0: G[u,y,v]=ID[o]
            if d==0 and r==5 and ed['front']:                                                             # thin canopy over the shops
                u,v=x+ed['step'][0],z+ed['step'][1]
                if 0<=u<X and 0<=v<Z and T[u,v]<y and FREE[u,v] and G[u,y,v]==0: G[u,y,v]=ID['plate']
def roofs(HS):
    D=np.full((X,Z),9,int)
    for y in np.unique(T[T>0]): c=cube(T>=y); w=T==y; D[w]=c[w]
    a=np.argwhere(T>0); G[a[:,0],T[T>0],a[:,1]]=ID['light_gray_concrete']
    e=(T>0)&(D==0); a=np.argwhere(e); G[a[:,0],T[e],a[:,1]]=ID['smooth_stone']; G[a[:,0],T[e]+1,a[:,1]]=ID['polished_andesite']
    for k,h in HS.items():
        if h.top-h.g<8: continue
        ok=h.m&(D>=3); n=0
        for x,z in np.argwhere(ok&(np.add.outer(np.arange(X)*5,np.arange(Z)*3)%7==0)):
            v=rnd(x,z,k,61); t=T[x,z]; w,l,q=(3,2,2) if v<.5 else (2,2,1) if v<.8 else (2,3,3)
            if v>.55 and v<.8 or x+w+1>=X or z+l+1>=Z: continue
            s=slice(x-1,x+w+1),slice(z-1,z+l+1)
            if not ok[s].all() or (T[s]!=t).any() or G[x-1:x+w+1,t+1:t+4,z-1:z+l+1].any(): continue
            c=pick(('white_concrete','light_gray_concrete','polished_andesite','clay'),x,z,k,62)
            G[x:x+w,t+1:t+1+q,z:z+l]=ID[c]; G[x:x+w,t+1+q,z:z+l]=ID['plate']; n+=1
            if q==2: G[x:x+w,t+1,z+l-1]=ID['black_concrete']
            if n>9: break
        c=np.argwhere(ok&(T==h.top))
        if len(c) and rnd(k,63)<.5: x,z=c[len(c)//2]; [put(x,h.top+i,z,'post_gray',False) for i in range(1,7)]

# ---- signs
HATCH={(1,0):'hatch_e',(-1,0):'hatch_w',(0,1):'hatch_s',(0,-1):'hatch_n'}
def wall(h,e,y):
    """outermost cell of every column of a front at height y"""
    ed=h.E[e]; out={}; ax=ed['ax']; sg=ed['step'][1-ax]
    for x,z in np.argwhere((h.em==e)&(T>=y)&(h.bm<5.5)):
        a=int(h.am[x,z]); c=(x,z)
        if a not in out or sg*c[1-ax]>sg*out[a][1-ax]: out[a]=c
    return out
def board(h,e,a0,y0,img,rim=None,relief=None,out=1,back=True,ref=None):
    """picture on a front: img[row from the top][column] = block name; relief: cells that get a trapdoor in front"""
    img=np.asarray(img,object); R,C=img.shape; w=wall(h,e,ref or y0); ed=h.E[e]; sx,sz=ed['step']
    for c in range(C):
        p=w.get(a0+c)
        if p is None: continue
        x,z=p[0]+sx*out,p[1]+sz*out
        for r in range(R):
            k=img[r,c]; y=y0+R-1-r
            if k is None: continue
            put(x,y,z,k)
            if relief is not None and relief[r,c]: put(x+sx,y,z+sz,HATCH[ed['step']])
        if rim: put(x,y0+R,z,rim)
def lettered(t,w,h_,bg,fg,relief=False):
    """text in the middle of a board of w x h_"""
    g=text(t); im=np.full((h_,w),bg,object); r0=(h_-5)//2; c0=max((w-g.shape[1])//2,0); rel=np.zeros((h_,w),bool)
    for r in range(5):
        for c in range(min(g.shape[1],w)):
            if g[r,c] and 0<=r0+r<h_:
                if relief: rel[r0+r,c0+c]=True
                else: im[r0+r,c0+c]=fg
    return im,rel
def roofboard(h,e,t,bg,fg,H_=9,a0=None,w=None,stripe=None,relief=False,img=None):
    """board on the edge of a roof, on scaffolding of posts and chains"""
    ed=h.E[e]; y=int(np.median([T[p] for p in wall(h,e,h.g+8).values()] or [h.top])); W=w or ed['N']-2; a0=(ed['N']-W)//2 if a0 is None else a0
    im,rel=lettered(t,W,H_,bg,fg,relief) if img is None else (img,None)
    if stripe: im[-2:]=stripe
    board(h,e,a0,y+2,im,'plate',rel,out=0,ref=y); cells=wall(h,e,y); sx,sz=ed['step']
    for a in range(a0,a0+W):
        p=cells.get(a)
        if p is None: continue
        put(p[0],y+1,p[1],'post_dark')
        if (a-a0)%4==1:
            for i in range(1,H_+2): put(p[0]-2*sx,y+i,p[1]-2*sz,'post_gray',False)
        if (a-a0)%4==1: [put(p[0]-sx,y+i,p[1]-sz,'chain_x' if sx else 'chain_z',False) for i in range(2,H_+2,3)]
def blade(h,e,a,y0,n,bg,fg,seed):
    """tall sign that stands out from the wall, letters as white blocks and trapdoors on both sides"""
    ed=h.E[e]; p=wall(h,e,y0).get(a)
    if p is None: return
    sx,sz=ed['step']; side=[(sz,sx),(-sz,-sx)]
    for i in range(n):
        y=y0+i
        if T[p]<=y: break
        for o in (1,2):
            x,z=p[0]+sx*o,p[1]+sz*o
            if not(0<=x<X and 0<=z<Z) or T[x,z]>=y or wide[x,z]: return
            ink=0<i<n-1 and i%4!=0 and rnd(i,o,seed,71)<.55; put(x,y,z,fg if ink else bg)
            if ink:
                for u,v in side: put(x+u,y,z+v,HATCH[(u,v)],False)
    put(p[0]+sx,y0+n,p[1]+sz,'plate',False); put(p[0]+2*sx,y0+n,p[1]+2*sz,'plate',False)
def face(w,h_,hair='spruce_planks',seed=1):
    """made-up poster: a face with flowing hair in front of a blue and teal sky"""
    im=np.empty((h_,w),object)
    for r in range(h_):
        for c in range(w):
            u=(c+.5)/w*2-1; v=(r+.5)/h_*2-1; f=(u/.42)**2+((v-.12)/.68)**2; hh=((u-.08*np.sin(v*5))/.78)**2+((v+.05)/1.15)**2
            k=patch(c,r,seed,('blue_wool','light_blue_wool','teal','warped_planks','light_blue_terracotta'),5,4)
            if hh<1: k=patch(c,r,seed+1,(hair,hair,'poplar_planks','stone','polished_andesite'),3,5)
            if f<1 and not(v<-.28+.18*np.sin(u*7+1)): k='sandstone' if u>-.1 else 'bamboo_planks' if (r+c)%5 else 'sandstone'
            im[r,c]=k
    ey=int(h_*.47)
    for s in (-1,1):
        c=int(w*(.5+s*.12)); wd=max(1,w//16)
        for d in range(-wd,wd+1): im[ey-1,c+d]='black_concrete'; im[ey,c+d]='magenta_wool' if abs(d)<wd else 'white_concrete'; im[ey+1,c+d]='rose' if abs(d)<wd else im[ey+1,c+d]
    m_=int(h_*.7); im[m_,int(w*.45):int(w*.56)+1]='red_wool'; im[int(h_*.6),w//2]='copper'
    return im
def screen(w,h_,seed):
    """advertising screen: bands of light on black"""
    im=np.empty((h_,w),object); pal=('blue_wool','light_blue_wool','light_blue_wool','white_concrete','magenta_wool','magenta_wool','rose')
    for r in range(h_):
        for c in range(w): v=np.sin(c/w*3+r/h_*2.2+seed)+.45*np.sin(c*.6-r*.7+seed); im[r,c]=pal[int(np.clip((v+1.4)/2.8,0,.99)*len(pal))]
    im[0]=im[-1]='black_concrete'; im[:,0]=im[:,-1]='black_concrete'; return im
def over(im,t,fg,r0=None,c0=None):
    g=text(t); r0=(im.shape[0]-5)//2 if r0 is None else r0; c0=(im.shape[1]-g.shape[1])//2 if c0 is None else c0
    for r,c in np.argwhere(g):
        if 0<=r0+r<im.shape[0] and 0<=c0+c<im.shape[1]: im[r0+r,c0+c]=fg
    return im
def big(h,want):
    """the front that looks most towards `want` (map direction), long ones first"""
    w=np.array(want,float); w/=np.hypot(*w); return max(range(len(h.E)),key=lambda j:(h.E[j]['n']@w)*1.0+min(h.E[j]['l'],30)/60)
def landmarks(HS):
    LAND.dress(HS); LAND.number109(HS[114]); h=HS[114]
    for want,txt,bg,fg in (((.3,1),'ビル','white_concrete','red_wool'),((.6,-1),'SHOP','red_wool','white_concrete')): e=big(h,want); roofboard(h,e,txt,bg,fg,9,w=min(h.E[e]['N']-2,26 if len(txt)>3 else 14))
def ring(w,h_):
    im=np.full((h_,w),'white_concrete',object)
    for r in range(h_):
        for c in range(w):
            q=np.hypot(c-(w-1)/2,r-(h_-1)/2); im[r,c]='blue_wool' if 2.6<q<4.6 else 'clay' if q<1.2 else 'white_concrete'
    return im
WORDS=('カラオケ','クスリ','BOOK','CAFE','SHOP','RAMEN','カラオケ','GAME','MUSIC','シブヤ','BAR','CURRY','HOTEL','クスリ')
def signs(HS):
    done={171,154,117,77,114,92}
    for k,h in HS.items():
        hh=h.top-h.g
        if hh<10: continue
        for e,ed in enumerate(h.E):
            if not ed['front'] or ed['l']<6: continue
            N=ed['N']; v=rnd(k,e,81)
            for i,a in enumerate(range(1 if v<.5 else 3,N-1,9)):                                             # projecting signs
                if k in done or rnd(k,e,i,82)<(.35 if ed['front']==1 else .5) or k in(221,220,197,129,156,99,148): continue
                n=min(int(6+rnd(k,e,i,83)*11),hh-9); bg,fg=pick((('red_wool','white_concrete'),('blue_wool','white_concrete'),('yellow_wool','black_concrete'),('white_concrete','red_wool'),('lime','white_concrete'),('light_blue_wool','white_concrete'),('black_concrete','yellow_wool'),('orange','white_concrete'),('white_concrete','blue_wool')),k,e,i,84)
                if n>3: blade(h,e,a,h.g+7,n,bg,fg,k*7+i)
            if k in done or k in(221,220,197,129,148): continue
            bg,fg=pick((('red_wool','white_concrete'),('white_concrete','blue_wool'),('yellow_wool','red_wool'),('blue_wool','white_concrete'),('lime','white_concrete'),('orange','white_concrete'),('white_concrete','red_wool')),k,e,85); t=pick(WORDS,k,e,86); w=text(t).shape[1]+2
            if w<=N-2 and hh>=16 and v<.55: im,rel=lettered(t,w,7,bg,fg,v<.2); board(h,e,1+int((N-2-w)*rnd(k,e,87)),h.g+6+4*int(rnd(k,e,88)*max((hh-16)//4,1)),im,'plate',rel if v<.2 else None)      # on the wall
            if w<=N and hh>=14 and rnd(k,e,89)<(.4 if ed['front']==2 else .15) and N<60: roofboard(h,e,t,bg,fg,8,w=min(max(w,int(N*.7)),N-1),relief=rnd(k,e,90)<.35)

def bridges():
    """glazed passages over the streets; the station of the Ginza line under its white ribs"""
    B=F['bridge']
    for k in BRIDGES:
        m=L==k; e=m&~ndimage.binary_erosion(m,CROSS); g=int(np.median(H[m])); top=T0(k); bot=top-(8 if k!=175 else 10); D=ndimage.distance_transform_cdt(np.pad(m,1),'taxicab')[1:-1,1:-1]; ed=F['edges'][F['edges'][:,0]==k]; i=np.argmax(np.hypot(ed[:,3]-ed[:,1],ed[:,4]-ed[:,2])); x0,z0,x1,z1=ed[i,1:]
        l=np.hypot(x1-x0,z1-z0); ux,uz=(x1-x0)/l,(z1-z0)/l; al=lambda x,z:int(np.floor((x+.5-x0)*ux+(z+.5-z0)*uz))
        ac=np.array([abs((x+.5-x0)*uz-(z+.5-z0)*ux) for x,z in np.argwhere(m)]); W=np.percentile(ac,97)
        for (x,z),c in zip(np.argwhere(m),ac):
            s=al(x,z); d=D[x,z]
            G[x,bot:top+8,z]=0; put(x,bot,z,'smooth_stone' if d>1 else 'quartz'); put(x,bot-1,z,'polished_andesite' if s%5==0 or d==1 else None)
            if k==200:                                                                                     # a long white vault of ribs with glass between them
                y=bot+4+int(round(5.5*np.sqrt(max(0,1-(1-min(d,11)/11)**2)))); rib=s%4==0
                put(x,y,z,'white_concrete' if rib else 'white_glass'); put(x,y+1,z,'plate' if rib else None)
                if d<=2:
                    for r in range(bot+1,y): put(x,r,z,('white_concrete' if rib else 'light_gray_glass') if d==1 else None if rib else 'gray_glass')
            else:
                put(x,top,z,'smooth_stone'); 
                if d==1:
                    for r in range(bot+1,top): put(x,r,z,('light_gray_pane' if s%3==0 else 'cyan_glass') if (r-bot)%5 else 'quartz')
                    put(x,top+1,z,'plate')
                if d==2:
                    for r in range(bot+1,top): put(x,r,z,'gray_glass' if (r-bot)%5 else 'smooth_stone')
                if d==3:
                    for r in range(bot+1,top): put(x,r,z,'quartz' if s%7 in(2,3) and (r-bot)%5 in(1,2,3) else 'black_concrete')
            if (K[x,z]==3 or K[x,z]==0) and s%14 in(0,1) and 2<=d<=3: [put(x,r,z,'smooth_stone') for r in range(H[x,z]+1,bot-1)]
def T0(k): return int(round(float(np.median(F['roof'][L==k]))-15.2))+LOW+1

def city():
    LAND.prepare()
    HS={int(k):House(int(k)) for k in np.unique(L[T>0])}
    bm=np.zeros((X,Z),np.float32)
    for h in HS.values(): h.bm=bm; bm[h.m]=h.best
    h=HS[114]; r=h.m&(T>h.g+34); lab,n=ndimage.label(r); s=[((lab==i+1).sum()>40)*np.argwhere(lab==i+1)[:,0].mean() for i in range(n)]; h.round=lab==1+int(np.argmax(s)); c=np.argwhere(h.round).mean(0)
    x,z=np.meshgrid(np.arange(X),np.arange(Z),indexing='ij'); q=np.hypot(x-c[0],z-c[1])<6.6; h.round=q; L[q]=114; h.m|=q; h.em[q]=np.where(h.em[q]<0,0,h.em[q]); T[q]=h.g+44; h.top=h.g+44; bm[q]=0; print('109 tower',c,int(q.sum()))
    fronts(HS); roofs(HS); signs(HS); landmarks(HS); bridges()
    s=(K==0)&(T==0)&~np.isin(L,TOWERS+BRIDGES)&(F['bridge']==0)                                           # open ground of the station site: white hoarding
    e=s&ndimage.binary_dilation(walk|road,CROSS); lab,n=ndimage.label(s); big_=np.isin(lab,1+np.where(ndimage.sum(s,lab,range(1,n+1))>500)[0]); 
    for x,z in np.argwhere(e&big_):
        for i in (1,2,3): put(x,H[x,z]+i,z,'white_concrete',False)
