"""Tokyo Midtown Nihonbashi, 252 blocks high (1 block = 1.127 m, the same scale in every direction; one storey is 4 blocks), from the outlines in ../nihonbashi/shape.py (x east along the south street, z runs south).

Curtain wall: panes of stained glass one behind the other and an empty inside. One block in front stand the fins (white
glass panes). At every storey the outer pane leaves a gap two blocks high with iron trapdoors in it, light gray over light blue glass behind, so the gap reads as a bluish gray. No lamps, nothing else solid behind the glass.
At the upper row of the gap lies the floor of the storey. Crown: calcite wall posts in front of a dark screen. Podium: white ribbed bands (quartz pillars) that follow the curve.
"""
import numpy as np, os, sys
from scipy import ndimage
from skimage.measure import points_in_poly
from facade import ID, CROSS
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','nihonbashi')); import shape as sp
K=252/284; OX,OZ=74,96; NX,NY,NZ=148,256,99          # K = blocks per metre; plans stay in metres, y and all patterns are in blocks
GL=os.environ.get('GL','cyan_glass,light_blue_glass,gray_glass').split(','); CR=os.environ.get('CR','post'); BAY=int(os.environ.get('BAY','2')); H=4; GAPH=int(os.environ.get('GAPH','2')); GAP=os.environ.get('GAP','light_gray_glass,light_blue_glass').split(','); FIN=os.environ.get('FIN','white_pane')
Z0,T1,T2,T3=12,180,216,228; MID0,MID1,WING1,POD=33,46,95,27; CORE=104; HY=lambda m:int(round(m*K))
W_,S_,N_=79,8,86
ix,ks=np.meshgrid(np.arange(NX),np.arange(NZ),indexing='ij'); xs=(ix+.5-OX)/K; ys=(OZ-(ks+.5))/K; PT=np.stack([xs.ravel(),ys.ravel()],1)
def mask(poly): return points_in_poly(PT,np.array(poly)).reshape(NX,NZ)
def er(m,n=1,s=CROSS): return ndimage.binary_erosion(m,s,iterations=n)
def di(m,n=1,s=CROSS): return ndimage.binary_dilation(m,s,iterations=n)
snap=lambda w:[(max(x,0),y) for x,y in w]
def tower(west=None):
    if west is None: return sp.fillet([(0,N_),(0,S_),(W_,S_),(W_,N_)],[7,9,7,7])
    w=sp.spline(snap(west)); return sp.fillet(w+[(W_,S_),(W_,N_),(0,N_)],[0]*(len(w)-1)+[6,7,7,7])
def neigh(m):
    """how many of the west/east and north/south neighbours lie in m"""
    p=np.pad(m,1); return p[2:,1:-1]|p[:-2,1:-1],p[1:-1,2:]|p[1:-1,:-2]
def fins_at(f,wx,wz,bay):
    """every bay-th cell on straight walls; round corners are filled up at the same distance, so fins never bunch"""
    o=np.zeros_like(f); rest=[]
    for i,k in np.argwhere(f):
        a=wx[i,k] and not wz[i,k]; b=wz[i,k] and not wx[i,k]; n=1
        for d in (1,-1):
            for t in range(1,9):
                p=(i,k+d*t) if a else (i+d*t,k)
                if not(0<=p[0]<NX and 0<=p[1]<NZ and f[p]): break
                n+=1
        if (a or b) and n>=8: o[i,k]=(k if a else i)%bay==0
        else: rest.append((i,k))
    have=[tuple(p) for p in np.argwhere(o)]
    for p in sorted(rest):
        if all((p[0]-q[0])**2+(p[1]-q[1])**2>=(bay-.4)**2 for q in have): o[p]=1; have.append(p)
    return o
def nihonbashi():
    G=np.zeros((NX,NY,NZ),np.uint8); I=ID
    TW,TI2,TI3=mask(tower()),mask(tower(sp.T2W[1:])),mask(tower(sp.T3W[1:])); TI2&=TW; TI3&=TI2
    A=[(0,58),(0,38),(-62,38),(-62,0),(30,0),(30,58)]; WI=mask(sp.fillet(A,[0,12,13,0,0,0])); MI=mask(sp.fillet([(0,64),(0,48),(-63,48),(-63,0),(30,0),(30,64)],[0,10,17,0,0,0]))
    PO=mask(sp.fillet([(0,64),(0,48),(-63,48),(-63,29),(-79,29),(-79,0),(30,0),(30,64)],[0,10,14,3,6,0,0,0]))
    CO=mask([(0,0),(59,0),(59,12),(0,12)]); CO2=mask([(59,0),(74,0),(74,10),(59,10)]); BASE=mask([(30,0),(79,0),(79,12),(30,12)])
    def lay(m,y,k): G[:,y][m]=I[k] if k else 0
    def cell(X,Y): return int(np.floor(X*K+OX)),int(np.floor(OZ-Y*K))
    def rings(m,full,n=4):
        r=[]; c=full
        for _ in range(n): e=er(c); r.append(c&~e&m); c=e
        return r
    # ---- curtain wall
    FLOORS=[]
    south=ys<1
    def curtain(m,y0,y1,skip=None,mep=None,fins=True,glass=GL,bay=BAY,line='plate',fin=FIN,covered=None):
        """m = floor plan; skip = cells that are no wall; covered = plan of a lower neighbour that hides the front"""
        r=rings(m,m,len(glass)+1); f=di(m)&~m; wx,wz=neigh(m); no=np.zeros_like(m) if skip is None else skip; f&=~no&~di(no&m)
        fin_=fins_at(f,wx,wz,bay) if fins else None
        for y in range(y0,y1):
            q=(y-Z0)%H
            for c,k in zip(r,glass): lay(c&~no,y,k)
            if q<GAPH and line:                                             # the gap: open in front, gray glass behind, trapdoors on its floor
                if q==0: lay(r[0]&~no,y,line)
                else: G[:,y][r[0]&~no]=0
                lay(r[1]&~no,y,GAP[0]); lay(r[2]&~no,y,GAP[1])
                if q==GAPH-1: FLOORS.append((y,m))
            if mep is not None:
                d=mep(y)&r[0]&~no
                if d.any(): lay(d,y,'black_concrete')
            if fins:
                lay(f&(G[:,y]==0)&fin_,y,fin)
    def wall_x(m):                                                           # does the nearest front face east or west?
        a=ndimage.distance_transform_edt(m,return_indices=True)[1]; return abs(a[0]-np.arange(NX)[:,None])>abs(a[1]-np.arange(NZ)[None])
    X=xs
    def mep(y):
        o=np.zeros_like(TW); nf=ys>N_-2; ef=X>W_-3; wf=(X<2)&(ys<78)
        if HY(112)<=y<HY(112)+4: o|=nf&(X>=20)&(X<52)|ef&(abs(ys-46)>4)&(ys>16)&(ys<78)
        if HY(108)<=y<HY(108)+4: o|=wf&(ys>34)&(ys<50)
        if y in(29,30): o|=nf&(X>=10)&(X<66)|ef&(ys>18)&(ys<76)
        if 44<=y<48: o|=ef&((ys<27)&(ys>16)|(ys>58)&(ys<73))|nf&np.isin(ix-OX,[12,13,26,30,34,39,40,53,54])
        if 183<=y<185: o|=nf&(((X>=46)&(X<52))|((X>=33)&(X<36))|((X>=18)&(X<23)))
        return o
    inwing=lambda y: MI if MID0<=y<MID1 else WI if y<WING1 else np.zeros_like(WI)
    # the wing first, then the tower; where one stands inside the other there is no wall
    dw=lambda y:(X<-59)&(((ys>4)&(ys<22)&(y>=48)&(y<54))|((ys>12)&(ys<19)&(y>=54)&(y<58)))
    U=lambda a:a|TW|CO
    def part(m,y0,y1,**k):
        full=U(m); curtain(full,y0,y1,skip=~di(m&~TW&~CO,1)|(south&(X<59)),**k)
    part(WI,MID1,WING1,mep=dw)
    part(MI,MID0,MID1,line='plate')
    for y in range(Z0,WING1):                                                # clear what the wing left inside the tower
        G[:,y][er(TW)]=0
    for a,b,m in ((Z0,MID0,er(PO|TW|CO)&PO),(MID0,MID1,MI),(MID1,WING1,WI),(WING1,CORE,None),(CORE,T1,None)):
        u=np.zeros_like(TW) if m is None else m&~TW; core=CO if b<=CORE else np.zeros_like(CO)
        t=TW.copy(); hid=di(u,1)&TW|di(core&~TW,1)&TW
        curtain(t,a,b,skip=(hid|u|core)&~(TW&~hid),mep=mep)
    curtain(TI2,T1,T2,mep=mep); curtain(TI3,T2,T3)
    for y in (219,221,223,225):                                           # the four dark lines under the crown: dark glass, no hole
        a,b_=rings(TI3,TI3,2)[:2]; w=((ys>N_-3)&(X>=7)&(X<68)|(X>W_-4)&(ys>19)&(ys<78)); lay(a&w,y,'gray_glass'); lay(b_&w,y,'black_glass')
    # roofs
    def roof(m,y,k='smooth_stone',rim='polished_andesite',h=1):
        lay(m,y,k); [lay(m&~er(m),y+i,rim) for i in range(h)]
    roof(TW,T1); roof(TI2,T2); roof(TI3,T3)
    lay(TI2&~er(TI2),T1,'cyan_glass') ; lay(TI3&~er(TI3),T2,'cyan_glass')
    # ---- crown: opaque white louvres in front of a dark screen under one unbroken rim, glass on the round corners
    top=np.minimum(np.ceil(sp.crown(xs,ys)*K),252).astype(int); r0=TI3&~er(TI3); r1=er(TI3)&~er(TI3,2); cor=(abs(X-W_/2+.5)>W_/2-7)&(abs(ys-47)>39-7)&~((X<30)&(ys<30))
    top=np.where(r1,ndimage.maximum_filter(np.where(r0,top,0),3),top); wx=wall_x(TI3); par=np.where(wx,ks%2==0,ix%2==0)
    for y in range(T3,int(top.max())+1):
        on=y<top
        lay(r0&on&~cor,y,None); lay(r0&on&~cor&par,y,CR); lay(r1&on&~cor,y,'smooth_basalt')
        lay(r0&on&cor,y,'cyan_glass'); lay(r1&on&cor,y,'gray_glass')
        lay((r0|r1)&(y==top),y,'smooth_stone')
    lay(r0,T3,'smooth_stone')
    pe=mask([(29,60),(52,60),(52,36),(29,36)])
    for y in range(T3+1,238): lay(pe&~er(pe),y,'polished_andesite' if (y-T3)%4 else 'light_gray_concrete')
    roof(pe,238); cx,cz=cell(40.5,48); d=np.hypot(np.arange(NX)[:,None]-cx,np.arange(NZ)[None]-cz); lay(pe&(d<8),238,'gray_concrete'); lay(pe&(abs(d-7)<.6),238,'yellow_wool'); lay(pe&((abs(np.arange(NX)[:,None]-cx)==2)&(abs(np.arange(NZ)[None]-cz)<4)|(abs(np.arange(NX)[:,None]-cx)<2)&(np.arange(NZ)[None]==cz)),238,'white_concrete')
    for a,b,c,e,h in ((58,66,20,60,4),(24,28,40,70,3),(40,56,18,28,5)):         # plant on the roof behind the crown
        m=mask([(a,c),(b,c),(b,e),(a,e)])&er(TI3,3)
        for y in range(T3+1,T3+1+h): lay(m&~er(m)|(m if y==T3+h else m&False),y,'polished_andesite' if y<T3+h else 'smooth_stone')
    # ---- wing roof
    w=WI&~TW&~CO; roof(w,WING1); roof(MI&~TW&~CO,MID1,'polished_andesite'); lay(WI&~TW&~di(TW)&~er(WI),MID1,GL[0])
    def boxy(x0,x1,y0,y1,b,h,k,cap='smooth_stone'):
        m=mask([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])&~TW
        for y in range(b,b+h): lay(m&~er(m),y,k)
        lay(m,b+h,cap)
    for a,b in ((-58,-53),(-31,-17),(-6,-1)): boxy(a,b,2,11,WING1+1,4,'polished_andesite')
    gm=mask([(-50,30),(-15,30),(-15,36),(-50,36)])&er(WI,2); lay(gm,WING1+1,'moss_block'); r=np.random.RandomState(4)
    for i,k in np.argwhere(gm): G[i,WING1+2,k]=I[('azalea' if False else 'leaves') if (i//3+k)%4==0 else 'tuft' if (i*7+k*3)%5<2 else 'fern']
    sc=mask([(-58,20),(-1,20),(-1,21),(-58,21)])
    for y in range(WING1+1,WING1+4): lay(sc&(ix%2==0),y,'post_gray')
    lay(sc,WING1+4,'plate')
    # ---- south side: plain grey stone panels with fine joints and a few slits; the service core stands higher than the wing
    panel=lambda y,k='polished_andesite':'stone' if y%4==0 else k
    sw=(WI|MI)&(ys<1)&(X>=-63)&~CO
    for y in range(POD+1,WING1+1):
        lay(sw,y,panel(y))
        if y%4==2 and y>POD+4: lay(sw&((X+63)%31>=22)&((X+63)%31<26),y,'gray_concrete')
    c=CO&~TW
    for y in range(1,CORE+1): lay(c&~er(CO),y,'polished_andesite' if y%4==0 else 'smooth_stone')
    for y in range(POD+6,CORE-4): lay(c&~er(CO)&(ys<1)&(X>=50)&(X<52),y,'gray_concrete')
    lay(c,CORE,'smooth_stone'); lay(c&~er(CO),CORE+1,'polished_andesite')
    for y in range(Z0,34):
        c=CO2&~TW; lay(c&~er(c),y,'polished_andesite' if (y-Z0)%4==0 else 'polished_tuff')
    lay(CO2&~TW,34,'smooth_stone')
    c=BASE&~TW
    for y in range(1,15): lay(BASE&(ys<1)|BASE&(X>77)&~TW,y,'polished_andesite' if y%4 else 'stone'); f=di(BASE)&~(BASE|TW)&(ys>-1.6); lay(f&np.where(X>=79,ks%2==0,ix%2==0)&(y>4)&(G[:,y]==0),y,'post_gray')
    lay(c,15,'smooth_stone')
    podium(G,I,lay,er,di,PO,MI,TW,CO,X,rings)
    for y,m in FLOORS:                                                       # the floor slabs, behind the glass
        k=er(m,3)&(G[:,y]==0); lay(k,y,'smooth_stone')
    # ---- west side, where the upper storeys step back: the glass at the foot of the upper part follows another line than the glass above it.
    # At the south end both meet, towards the north it turns inwards and the gap between them opens; its upper edge is level, the dark is shadow
    for m,t,a,b,h1,D in ((TI2,T1,14,64,5,6),(TI3,T2,30,69,4,5)):
        w=(ys>a)&(ys<b)&(X<45); u=(ys-a)/(b-a); dt=np.where(w,np.ceil(D*u),0).astype(int); hh=np.where(w,h1,0); ri=np.full(m.shape,99)
        for n,c in enumerate(rings(m,m,D+5)): ri[c]=n
        end=di(w&(ri<D+3)&(ys>b-2))&~w&(ri<D+3); front=di(m)&~m&w; lay(w&(ri<dt),t,'smooth_stone')
        for i in range(1,h1+2):
            y=t+i; o=w&(i<=hh); lay(front&o,y,None); lay(o&(ri<99),y,None)
            for n,k in enumerate(GL): lay(o&(ri==dt+n),y,k)
            lay(o&(ri==dt-1)&(ks%2==0),y,FIN)
            if i<=h1: lay(end,y,'cyan_glass')
            e=w&(i==hh+1); lay(e&(ri>0)&(ri<=dt),y,'polished_andesite'); lay(e&(ri==0),y,'plate')
    foot(G,I,lay,TW,PO,BASE,CO,CO2,X,mask,cell)
    return G

DK=7                                                                         # deck level
def podium(G,I,lay,er,di,PO,MI,TW,CO,X,rings):
    P=PO&~TW&~CO; full=PO|TW|CO; inn=er(PO|TW|CO); r=[]; c=er(full)
    for _ in range(4): e=er(c); r.append(c&~e&PO&~TW&~CO); c=e
    outer=full&~er(full)&P; so=ys<1; body=[k for k in r]
    m0=er(MI|TW|CO); rm=[]; c=m0
    for _ in range(4): e=er(c); rm.append(c&~e&MI&~TW&~CO); c=e
    wx,wz=neigh(full); f=di(full)&~full
    band=lambda y:24<=y<=27 or 14<=y<=17 or 9<=y<=12
    par=np.where(wx,ks%2==0,ix%2==0)
    for y in range(1,MID0):
        R,rr=(r,P) if y<POD else (rm,MI)
        for c,k in zip(R,('cyan_glass','gray_glass','black_glass')): lay(c&~so,y,k)
        gx,_=neigh(er(full) if y<POD else m0); u=di(R[0])&~di(TW)&rr&~er(rr)&~so                 # mullions in the reveal in front of the glass
        if y<POD and not band(y) and not (20<=y<=22): lay(u&(np.where(gx,ks%3==0,ix%3==0)),y,'chain_y')
        if y in (23,13,8,32): lay(R[2]&~so,y,'bamboo_planks')
        if band(y): lay(outer&~so,y,'ribbed_quartz')
        if 20<=y<=22: lay(outer&~so&(X<-57),y,'ribbed_quartz')
        lay((PO|MI if y<=POD else MI)&so&~TW&(X<59),y,'polished_andesite' if y%4 else 'stone')
    for y in (POD,): lay(P,y,'smooth_stone'); lay(outer,y,'quartz')
    for y in (17,12): lay((outer|r[0])&~so,y,'smooth_stone'); lay(outer&~so,y,'ribbed_quartz')
    lay(MI&~TW&~CO&~so,MID0,'black_concrete'); lay(er(MI|TW|CO)&MI&~TW&~CO&~so,MID0,'smooth_stone')
    g=P&~di(MI,2)&er(P,2)&(X<-66); lay(g,POD+1,'moss_block')
    for i,k in np.argwhere(g): G[i,POD+2,k]=I['leaves' if (i+2*k)%5<2 else 'fern' if (i+k)%2 else 'tuft']
    # planted screen with the name plate beside the main street
    s=outer&(X<-76)&(ys>6)&(ys<22)
    for y in range(2,8):
        for i,k in np.argwhere(s): G[i,y,k]=I['azalea_' if False else 'leaves' if (k*3+y*5)%7 else 'flowers']; G[i-1,y,k]=I['quartz'] if y in(4,5) and 9<ys[i,k]<19 else 0
def foot(G,I,lay,TW,PO,BASE,CO,CO2,X,mask,cell):
    solid=BASE|CO|CO2; low=er(TW,3); r=[]; c=low&~solid
    for _ in range(3): e=er(c); r.append(c&~e); c=e
    for y in range(1,Z0):
        for q,k in zip(r,('cyan_glass','gray_glass','black_glass')): lay(q&~PO&~solid,y,k)
    ring=TW&~er(TW)&~solid&~PO; lay(TW&~solid,Z0-1,'polished_deepslate'); lay(er(TW)&~er(TW,3)&(ix%4==0)&(ks%4==0),Z0-1,'polished_andesite'); lay(ring,Z0-1,'smooth_stone')
    wx,wz=neigh(TW); col=er(TW)&~er(TW,2)&~solid&~PO&((ix%8<2)&((ys>82)|(ys<12))|(ks%8<2)&((X>74)|(X<3)))
    for y in range(1,Z0-1): lay(col,y,'poplar_stone')
    # deck at the third floor level with the footbridge to block B
    d=mask([(10,84),(10,87),(42,103),(46,104),(55,100),(76,100),(79,97),(79,84)])&~er(TW,3); lay(d,DK,'smooth_stone'); lay(d&(ix%3==0),DK,'polished_andesite'); e=d&~er(d,1,np.ones((3,3)))&~TW
    lay(e,DK-1,'ribbed_quartz'); lay(e,DK,'ribbed_quartz'); lay(e,DK+1,'clear_pane'); pl=er(d,2)&~di(TW,2)&(ys>89)&(ys<99)&(X>45); lay(pl,DK,'moss_block')
    for i,k in np.argwhere(pl): G[i,DK+1,k]=I['leaves' if (i+k)%4==0 else 'tuft' if (i+k)%3 else 'fern']
    for x,y in ((30,94),(48,97),(62,97),(74,96)):
        i,k=cell(x,y); G[i:i+2,1:DK-1,k:k+2]=I['poplar_stone']
    l=mask([(-24,-3),(-15,-3),(-15,0),(-24,0)]); lay(l,9,'polished_andesite'); lay(l,13,'polished_andesite')          # stub of the footbridge to COREDO
    for y in range(10,13): lay(l&~er(l),y,'light_gray_glass')
