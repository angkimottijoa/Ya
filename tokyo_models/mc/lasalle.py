"""LASALLE College of the Arts, McNally campus, Singapore (RSP Architects, 2007), 2 blocks = 1 m so that the black lines of the glass stay slender.
Outline of the site, lengths of the six black walls and widths of the openings: OpenStreetMap / Overture Maps footprint ((c) OpenStreetMap contributors, ODbL).
Height (38 m walls, seven storeys), glass facets, bridges and roof are estimated from photographs; no plan of the inner canyon is open.
x runs along the park front, z from the park (north-east) to the street (south-west)."""
import math,numpy as np
from scipy import ndimage
from skimage.draw import polygon as fillpoly
from facade import ID,rnd,green
M=2; O=12; W=192; X=Z=W+2*O; Y=96; G=np.zeros((X,Y,Z),np.uint8); CROSS=ndimage.generate_binary_structure(2,1); BOX=np.ones((3,3))
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); H=9; ROOF=7*H; TOP=76
def put(x,y,z,k,over=True):
    if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or G[x,y,z]==0): G[x,y,z]=ID[k] if k else 0
def lay(y,m,k): G[:,y][m]=ID[k] if k else 0
def er(m,n=1,b=BOX): return ndimage.binary_erosion(m,b,iterations=n) if n else m
def di(m,n=1,b=BOX): return ndimage.binary_dilation(m,b,iterations=n)
def poly(P):
    P=np.array(P)*M+O; m=np.zeros((X*4,Z*4),bool); rr,cc=fillpoly(P[:,0]*4,P[:,1]*4,m.shape); m[rr,cc]=True
    d=ndimage.distance_transform_edt(~m)-ndimage.distance_transform_edt(m); return d[2::4,2::4]/4
# six blocks: plan in metres; black walls as (axis, position, from, to); lean of the glass at heights 0, 2, 3.5, 5, 7 storeys, outwards positive (blocks)
BL={ 'a1':([(0,0),(30,0),(34,12),(24,23),(0,23)],[('x',0,0,22),('z',0,0,31)],(-2.2,1.6,-.6,2.4,.2)),
     'a2':([(0,34),(18,33),(38,43),(33,60),(0,60)],[('x',0,34,60)],(-3.,.4,2.2,-.4,1.8)),
     'a3':([(0,70),(24,69),(40,80),(37,96),(0,96)],[('x',0,70,96),('z',96,0,40)],(-1.6,2.,.2,2.4,-.4)),
     'b1':([(96,0),(63,0),(59,12),(70,23),(96,22)],[('x',96,0,21),('z',0,62,96)],(-1.6,1.8,2.6,-.2,1.6)),
     'b2':([(96,34),(75,33),(59,45),(66,63),(96,63)],[('x',96,34,63)],(-2.6,1.8,-.4,2.2,.4)),
     'b3':([(96,75),(72,73),(55,85),(58,96),(96,96)],[('x',96,75,96),('z',96,57,96)],(-2.,.2,2.4,.6,2.))}
SD={k:poly(v[0]) for k,v in BL.items()}
def lean(k,y):
    """the glass is plane within a storey and steps only at the floors, where the black band covers the step"""
    y=(y-1)//H*H+4.5; return 1.75*float(np.interp(y/H,(0,2,3.5,5,7),BL[k][2]))
HALF=5; CW=6                                                                                              # black wall + open walkway behind it
def outer(k):
    """cells that belong to the walkway zone behind the black walls"""
    m=np.zeros((X,Z),bool)
    for a,p,_,_ in BL[k][1]:
        c=(XX if a=='x' else ZZ)-O; m|=(c<CW) if p==0 else (c>W-CW)
    return m
def inside(): return (XX>O)&(XX<O+W)&(ZZ>O)&(ZZ<O+W)
STONE=('smooth_basalt',)*12+('polished_deepslate','gray_concrete','cobbled_deepslate')
def edge(k,i,end,y):
    """the free ends of the black walls are cut in a zigzag"""
    s=ord(k[1])*7+ord(k[0])+i*3+end; n=[(rnd(s,j,3)-.35)*5 for j in range(5)]; n[4]=0; return float(np.interp(y/TOP,(0,.25,.5,.75,1),n))
def walls():
    for k,(_,L,_) in BL.items():
        for i,(a,p,f,t) in enumerate(L):
            f0,t0=O+f*M,O+t*M; q=O if p==0 else O+W-1
            corner=[f==0 and len(L)==2 or f in(0,) , t==96]                                              # ends on a corner of the site stay straight
            holes={}
            for y in range(4,TOP-4):                                                                     # long low slots, scattered but never one above the other
                c=f0+2+rnd(y,i,ord(k[0]),1)*22
                while c<t0-5:
                    n=3+int(rnd(int(c),y,p,2)*5); dens=.5 if y%3==0 else .2
                    if rnd(int(c),y,ord(k[1]),6)<dens and not any((int(c)+j,y-1) in holes for j in range(-1,n+1)):
                        lit=rnd(int(c),y,9); two=rnd(int(c),y,12)>.8
                        for j in range(n):
                            holes[int(c)+j,y]=lit
                            if two: holes[int(c)+j,y+1]=lit
                    c+=n+4+rnd(int(c),y,3)*9
            for y in range(0,TOP):
                a0=f0+(0 if corner[0] else edge(k,i,0,y)); a1=t0-(0 if corner[1] else edge(k,i,1,y))
                for c in range(int(round(a0)),int(round(a1))):
                    lit=holes.get((c,y)); w=5+int(rnd(y,i,p,4)*6); r=rnd((c+int(rnd(y,7)*9))//w,y,i,5); v=STONE[0 if r<.95 else 13] if y>26 or r<.5 else STONE[int(r*r*15)]
                    if lit is not None and a0+1<c<a1-2: v='black_glass' if lit<.8 else 'light_gray_pane'; lit<.8 and put(*((q+(1 if p==0 else -1),y,c) if a=='x' else (c,y,q+(1 if p==0 else -1))),'black_concrete')
                    put(*((q,y,c) if a=='x' else (c,y,q)),v)
                c0=int(round(a0)); c1=int(round(a1))-1
            for g in range(int(f0)+9,int(t0)-6,17):                                                      # ways in at street level
                if rnd(g,i,p)<.45:
                    for y in range(1,6):
                        for c in range(g,g+4): put(*((q,y,c) if a=='x' else (c,y,q)),None)
import os; GLASS=os.environ.get('GL','cyan_pane'); TR=os.environ.get('TR','chain'); BAR=os.environ.get('BAR','nether_fence'); IN=os.environ.get('IN','green_glass'); ARC={}
def arc(k):
    """length along the outline of a block (in blocks) of the nearest point, so that a mullion keeps its place when the wall leans in or out"""
    if k in ARC: return ARC[k]
    P=np.array(BL[k][0])*M+O; best=np.full((X,Z),1e9); A=np.zeros((X,Z)); l=0
    for p,q in zip(P,np.roll(P,-1,0)):
        d=q-p; n=np.hypot(*d); t=np.clip(((XX-p[0])*d[0]+(ZZ-p[1])*d[1])/n/n,0,1); r=np.hypot(XX-p[0]-t*d[0],ZZ-p[1]-t*d[1]); m=r<best; best[m]=r[m]; A[m]=l+t[m]*n; l+=n
    ARC[k]=A,l; return A,l
def corners(k):
    P=np.array(BL[k][0])*M; return np.concatenate([[0],np.cumsum(np.hypot(*(np.roll(P,-1,0)-P).T))])
def mullions(k,s):
    """foot and slope of the black lines of one storey. They run up the whole block as one line per bay that leans to and fro from storey to storey;
    one on every corner, the rest a little unevenly in between, and here and there a raking one"""
    C=corners(k); o=[]
    for i,(a,b) in enumerate(zip(C,C[1:])):
        o.append((a,0)); n=max(1,round((b-a)/6.2)); sh=lambda f: (rnd(f,i,ord(k[1]),ord(k[0]))-.5)*3*(1 if f%2 else -1)*(.6+.4*rnd(f,i))
        for j in range(1,n):
            p=a+(j+(rnd(i,j,7)-.5)*.22)/n*(b-a); o.append((p+sh(s),sh(s+1)-sh(s)))
            if rnd(s,i,j,5)<.07 and j<n-1: o.append((p+sh(s)+1,sh(s+1)-sh(s)+4.4))
    return o
def blocks():
    for n,(k,(_,L,_)) in enumerate(BL.items()):
        sd=SD[k]; out=outer(k); ins=inside(); last={}; A,per=arc(k); ok=ins&~out; cut=k in('a2','b3')                 # cut: the first storey stands back on round columns under a white soffit
        def shape(y): return (sd<lean(k,y)-(4 if cut and y<H else 0))&ok
        for y in range(1,ROOF+1):
            m=shape(y); up=shape(y+1) if y<ROOF else m; dn=shape(y-1) if y>1 else m; s=y%H; f=y//H
            ring=m&~er(m&up&dn); side=ring&di(out)
            if s==0:
                full=di(m,1,CROSS)&ok; lay(y,full,'quartz' if y<ROOF else 'light_gray_concrete'); edge_=full&~er(full); lay(y,edge_,'half_black_top'); lay(y,full&di(out),'quartz')
                if cut and y==H: lay(y,full&~shape(H-1)&er(full,2),'quartz')
                near=er(m,2)&~er(m,3); deep=er(m,7)
                for x,z in np.argwhere(near): (int(A[x,z])%3==0) and put(x,y-1,z,'lamp')
                for x,z in np.argwhere(deep): (x%6==0 and z%6==0) and put(x,y-1,z,'lamp')
                continue
            in_=er(m,2)&~er(m,3)&~di(out,4); IN and lay(y,in_&(G[:,y]==0),IN); lay(y,ring,GLASS); lay(y,side,'quartz')
            back=er(m,5); back&=~er(back); lay(y,back,'quartz')                                    # rooms behind an open gallery
            if s in(3,7):
                for x,z in np.argwhere(er(m,1)&~er(m,2)|er(m,3)&~er(m,4)): (int(A[x,z])%4==0) and put(x,y,z,'light',False)       # invisible light: the rooms glow behind the lines
            col=er(m,3)&(XX.astype(int)%9==4)&(ZZ.astype(int)%9==4); lay(y,col,'quartz')
            if cut and y<H: lay(y,(sd<lean(k,H)-2)&(sd>=lean(k,H)-3)&ok&(A.astype(int)%11==0),'quartz')
            front=di(m,1,CROSS)&~m&ok&(G[:,y]==0); c=np.argwhere(front)                                     # slender black bars stand free in front of the panes: 4/16 upright, 3/16 across
            if not len(c): continue
            av=A[c[:,0],c[:,1]]
            if s==HALF and TR:
                for x,z in c: put(x,y,z,'chain_x' if front[max(x-1,0),z] or front[x+1,z] else 'chain_z')
            for a,t in mullions(k,f):
                e=abs((av-(a+t*(s-1)/(H-2))+per/2)%per-per/2); i=int(e.argmin())
                if e[i]>=2: continue
                x,z=int(c[i,0]),int(c[i,1]); put(x,y,z,BAR); q=last.get((f,a,t)); last[f,a,t]=(x,z)
                if q and s>1 and q!=(x,z):                                                                 # where a bar moves over by a cell, both cells of the row are filled: the bars join hands
                    for g in ([q] if abs(q[0]-x)+abs(q[1]-z)==1 else [q,(q[0],z),(x,q[1])]):
                        if abs(g[0]-x)+abs(g[1]-z)<=2 and front[g]: put(*(g[0],y,g[1]),BAR)
        lay(0,shape(1),'quartz')
        top=shape(ROOF); lay(ROOF+1,di(top,1,CROSS)&ok&~er(top),'black_concrete')
        for y in range(1,ROOF):                                                                          # doors: gallery to walkway, gallery to rooms, glass doors at street level
            if 1<=y%H<=4:
                m=shape(y); side=m&di(out)&~er(m); b=er(m,5); b&=~er(b)
                for x,z in np.argwhere(side):
                    if ((x if abs(ZZ[x,z]-ZZ[m].mean())>np.ptp(ZZ[m])/2-3 else z)%16) in(7,8): put(x,y,z,None)
                for x,z in np.argwhere(b):
                    if x%11 in(4,5) and z%7<5: put(x,y,z,None)
        C=corners(k); mid=(C[2]+C[3])/2
        for y in range(1,5):
            m=shape(y); lay(y,di(m,1,CROSS)&~er(m)&ok&(abs(A-mid)<1.5),None); lay(y,er(m)&~er(m,4)&(abs(A-mid)<1.5),None); fr=m&~er(m)&(abs(abs(A-mid)-2)<.5); lay(y,fr,'black_concrete')
        walkway(k,n)
def walkway(k,n):
    """open galleries behind the black walls, with a stair from floor to floor"""
    for i,(a,p,f,t) in enumerate(BL[k][1]):
        lo,hi=int(O+f*M),int(O+t*M)
        if a=='z': lo,hi=(lo+CW,int(O+(28 if f==0 and p==0 else 38)*M)) if f==0 else (int(O+(65 if p==0 else 58)*M),hi-CW)
        P=lambda c,d,y,b: put(*(((O+d if p==0 else O+W-1-d),y,c) if a=='x' else (c,y,(O+d if p==0 else O+W-1-d))),b)
        for s in range(1,8):
            for c in range(lo,hi):
                for d in range(1,CW): P(c,d,s*H,'light_gray_concrete' if s<7 else 'gray_concrete')
            for c in (lo,hi-1):
                if s<7 and not(a=='z' and ((f==0 and c==lo) or (t==96 and c==hi-1))) and not(a=='x' and len(BL[k][1])==2 and ((f==0 and c==lo) or (t==96 and c==hi-1))):
                    for d in range(1,CW): P(c,d,s*H+1,'black_pane')
            if s<7: P(hi-3,2,s*H+H-1,'lamp')
        if a=='x':                                                                                       # flights
            st=lo+6; o='qst_gray2'
            for s in range(0,6):
                for j in range(H):
                    for d in (1,2):
                        P(st+j,d,s*H+1+j,o); (j>2) and P(st+j,d,(s+1)*H,None) if j<H-1 else None
                        if j==H-1: P(st+j,d,(s+1)*H,o); P(st+j,d,(s+1)*H+1,None)
                    if 2<j<H-1: P(st+j,3,(s+1)*H+1,'black_pane')
def bridge(p,q,y,w,big):
    p,q=np.array(p)*M+O,np.array(q)*M+O; L=np.linalg.norm(q-p); e=(q-p)/L; n=np.array([-e[1],e[0]]); t=(XX-p[0])*e[0]+(ZZ-p[1])*e[1]; s=(XX-p[0])*n[0]+(ZZ-p[1])*n[1]; m=(t>-1)&(t<L+1)&(abs(s)<w/2)&(G[:,y+1]==0)
    ed=m&(abs(s)>=w/2-1)
    lay(y,m,'black_concrete' if big else 'white_concrete')
    if big:
        lay(y,m&~ed,'cyan_glass'); low=m&(abs(s)<w/2-1)&(abs(t-L/2)<L*.42); lay(y-1,m&ed,'black_concrete'); lay(y-1,low&(t.astype(int)%4==0),'black_concrete')
        for c in (.3,.7):
            for d in range(0,5):                                                                         # V-struts under the bridge
                for g in (-1,1):
                    for u in (max(d-1,0),d): x,z=np.floor(p+e*(L*c+g*u)).astype(int); put(x,y-6+d,z,'nether_fence',False)
    for x,z in np.argwhere(ed): put(x,y+1,z,'light_gray_pane' if big else 'black_pane',False)
def canyon():
    bridge((33,45),(63,14),4*H,5,True); bridge((62,45),(36,75),3*H,4,False)
    for a,b,h in (((14,20),(14,36),(2,4,6)),((24,20),(25,37),(3,5)),((14,59),(14,72),(2,3,5)),((25,57),(27,74),(4,6)),((82,20),(82,36),(2,4,5)),((72,18),(73,37),(3,6)),((82,62),(82,76),(3,4,6)),((71,60),(70,77),(2,5))):
        for s in h: bridge(a,b,s*H,3.4,False)
    for cx,cz in ((35.5,41.5),(61,54)):                                                                  # glass lifts in open black frames
        x,z=int(cx*M+O),int(cz*M+O)
        for y in range(1,ROOF+4):
            for a in range(-2,3):
                for b in range(-2,3):
                    c=abs(a)==2 and abs(b)==2; e=abs(a)==2 or abs(b)==2
                    put(x+a,y,z+b,'post_dark' if c else 'half_black_top' if e and y%H==0 else 'light_gray_pane' if e and y<ROOF else None)
        for s in range(0,7): put(x,s*H+1+(s*3)%5,z,'lamp') if s in(1,4) else None
    P=poly([(40,30),(52,27),(58,36),(56,47),(59,58),(54,67),(45,69),(41,60),(43,50),(39,42)])            # campus green: a lawn with a dark rim, steps on two sides
    for y in (1,2): lay(y,(P<0)&(G[:,y]==0),'smooth_basalt')
    lay(2,(P<-1.2)&(G[:,2]==ID['smooth_basalt']),'grass_block'); lay(1,(P>=0)&(P<1.6)&(ZZ<O+33*M)&(G[:,1]==0),'half_quartz_bottom'); lay(1,(P>=0)&(P<1.6)&(ZZ>O+63*M)&(G[:,1]==0),'half_quartz_bottom')
    lay(2,(P>-1.6)&(P<0)&((ZZ<O+33*M)|(ZZ>O+63*M)),'half_quartz_bottom')
    r=(P<-.2)&~(er(P<-.2))&(ZZ>O+36*M)&(ZZ<O+60*M)
    for x,z in np.argwhere(r): put(x,3,z,'light_gray_pane',False)
    for a in range(9):                                                                                   # the steel sculpture at the entrance: leaning shards
        x,z=O+44*M+rnd(a,1)*16,O+15*M+rnd(a,2)*7; dx,dz=(rnd(a,3)-.5)*2.2,(rnd(a,4)-.5)*1.4; n=3+int(rnd(a,5)*5)
        for y in range(1,n): [put(int(x+dx*y+w),y,int(z+dz*y),'light_gray_concrete' if a%3 else 'smooth_stone',False) for w in range(max(1,3-y//2))]
def canopy():
    """the membrane: high arches over the openings, pulled down to masts in between; laid in half blocks"""
    gap=np.ones((X,Z),bool)
    for k in BL: gap&=SD[k]>-9
    u,v=(XX-O)/M,(ZZ-O)/M; ins=inside()&(u>4.2)&(u<91.8)&(v>.4)&(v<95.6); m=gap&ins; m=ndimage.binary_opening(ndimage.binary_closing(m,BOX,iterations=3),BOX,iterations=2)&ins
    c=np.interp(v,(0,48,96),(46.5,48,48.5)); w=np.interp(v,(0,25,70,96),(17,24,24,12)); arch=np.clip(1-((u-c)/w)**2,0,1); endf=np.interp(v,(0,14,82,96),(1,.55,.55,1)); h=ROOF+3+9*arch*endf
    CAN=os.environ.get('CAN','white_glass')
    masts=((22,12),(74,12),(27,46),(68,48),(30,82),(68,84),(47,30),(48,64))
    for a,b in masts: d=np.hypot(u-a,v-b); h=h-(3.2 if b in(30,64) else -2)*np.exp(-(d/5)**2)
    h=ndimage.gaussian_filter(h,1.2); t=np.floor(h*2+.5).astype(int)
    lo=np.minimum(t,ndimage.minimum_filter(t,footprint=CROSS)+1)                                         # close the steps
    for x,z in np.argwhere(m):
        if CAN!='quartz':
            seam=int(abs(v[x,z]-48)*M)%30==15 or int(abs(u[x,z]-c[x,z])*M)==14
            for y in range(min(lo[x,z],t[x,z])//2,t[x,z]//2+1): G[x,y,z]==0 and put(x,y,z,'quartz' if seam else CAN)
            continue
        for q in range(min(lo[x,z],t[x,z]),t[x,z]+1):
            y=q//2
            if q%2==0 and q+1<=t[x,z]: put(x,y,z,'quartz')
            elif G[x,y,z]==0: put(x,y,z,'half_quartz_'+('top' if q%2 else 'bottom'))
    for a,b in masts:
        x,z=int(a*M+O),int(b*M+O)
        if G[x,ROOF,z]: [put(x,y,z,'white_concrete',False) for y in range(ROOF+1,int(h[x,z]))]
    for x,z in np.argwhere(m):                                                                           # invisible light under the membrane so that it glows as in the photographs
        if x%7==3 and z%7==3: put(x,ROOF+1 if G[x,ROOF+1,z]==0 else ROOF+2,z,'light',False)
    for zz,a,b,yy in ((O,30.5,62.5,1),(O+W-1,39.5,57.5,-1)):                                             # white trusses along both free edges
        x0,x1=a*M+O,b*M+O; cc,ww=(x0+x1)/2,(x1-x0)/2
        for x in range(int(x0),int(x1)+1):
            f=1-((x+.5-cc)/ww)**2; y=int(round(ROOF+2+9.5*max(f,0))); 
            for d,o in ((0,0),(-3,0)): put(x,y+d,zz-yy*1,'white_concrete')
            g=1-((x+1.5-cc)/ww)**2; y2=int(round(ROOF+2+9.5*max(g,0)))
            for q in range(min(y,y2),max(y,y2)): put(x,q,zz-yy,'white_concrete'); put(x,q-3,zz-yy,'white_concrete')
            r=x%6; put(x,y-(1 if r in(0,5) else 2 if r in(1,4) else 2),zz-yy,'fence',False)
def roofs():
    for k in BL:
        top=(SD[k]<-11)&inside()&~outer(k)&(G[:,ROOF+1]==0)
        for x,z in np.argwhere(top):
            a,b=x//7,z//7
            if rnd(a,b,3)<.34 and x%7<5 and z%7<5: put(x,ROOF+1,z,'light_gray_concrete' if x%7 in(0,4) or z%7 in(0,4) else 'plate')
            elif .34<=rnd(a,b,3)<.6: put(x,ROOF+1,z,'grass_block') ; rnd(x,z,2)<.35 and put(x,ROOF+2,z,green(x,ROOF+2,z),False)
FONT={'L':'1000100010001111','A':'0110100111111001','S':'0111110000111110','E':'1111111010001111'}
def sign():
    """LASALLE at the top of the corner towards the street, letters four blocks high standing off the wall"""
    x=int(O+96*M)-3
    for ch in reversed('LASALLE'):
        for r in range(4):
            for c in range(4):
                if FONT[ch][r*4+c]=='1': put(x-3+c,TOP-3-r,O+W,'white_concrete')
        x-=5
def tree(x,z,h,r):
    for y in range(1,h): put(x,y,z,'trunk')
    for a in range(-r,r+1):
        for b in range(-r,r+1):
            for d in range(-r+1,r):
                if math.hypot(a,b,d*1.25)<r-.1-rnd(x+a,h+d,z+b)*.9: put(x+a,h+d,z+b,green(x+a,h+d,z+b),False)
def site():
    ins=inside()
    for x in range(X):
        for z in range(Z):
            k='mushroom_stem'
            if not ins[x,z]: k='polished_andesite' if z>O+W or x<O or x>O+W else ('stone_bricks' if (x+z)%7 else 'polished_andesite')
            elif x%12==0 or z%12==0: k='polished_diorite'
            put(x,0,z,k)
    for x,z in np.argwhere(~ins):
        d=max(O-x,x-(O+W-1),O-z,z-(O+W-1)); op=(z<O and O+30*M<x<O+63*M) or (z>=O+W and O+39*M<x<O+58*M) or (x<O and (O+22*M<z<O+34*M or O+60*M<z<O+70*M)) or (x>=O+W and (O+21*M<z<O+34*M or O+63*M<z<O+75*M))
        if op: continue
        c=x if z<O or z>=O+W else z
        if 2<=d<=6 and c%24>3:
            put(x,0,z,'grass_block')
            if d in(2,3) or rnd(x,z,3)<.45: put(x,1,z,'flowers' if rnd(x//3,z//3,5)<.25 else 'leaves')
            if d==3 and rnd(x,z,8)<.3: put(x,2,z,'leaves')
        if d==5 and c%24==14: tree(x,z,7+int(rnd(c,d)*3),4)
def lasalle():
    site(); blocks(); walls(); canyon(); canopy(); roofs(); sign()
    l,n=ndimage.label(G>0,np.ones((3,3,3))); c=np.bincount(l.ravel()); G[(c[l]<8)&(G>0)]=0; return G
