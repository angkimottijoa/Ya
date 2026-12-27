"""Natural sciences and engineering campus of Korea University, Seoul, 1.5 blocks = 1 m: the modern half of the university, without the Gothic stone halls of the other half.
Outlines, roads, paths: open map data (ku_extract.py), ground by ntu_land.py. Storeys where the map gives them. The facades are estimated: granite, tiles and glass in the manner of the buildings, not measured.
Hana Square: a sunken court with glass walls and seating steps, halls on two levels under the lawn."""
import os; os.environ.setdefault('CAMPUS','ku')
import math,numpy as np
from scipy import ndimage
import ntu_land as L,ntu as T,keio as Q
from ntu import Bld,X,Y,Z,XX,ZZ,BOX,raster,dil,put,box,lay,G,stair,ortho
from keio import shell,rect,door,lamp,xi,zi
from facade import ID,rnd
# ---------------------------------------------------------------- facades; each draws one storey
def piers(wall,trim,bay=6,glass='gray_glass',wide=1):
    """upright piers from bottom to top, spandrels and windows set back between them"""
    def f(b,n,y,S,last):
        p=b.q%bay<wide
        for k in range(-1,S-1): lay(b.ring(0,1)&p,y+k,wall)
        for k in (-1,0): lay(b.ring(1)&~p,y+k,trim)
        lay(b.ring(0)&~p,y,'half_quartz_top')
        for k in range(1,S-1): lay(b.ring(2)&~p,y+k,glass); b.hatch(b.ring(3)&(b.q%bay==wide+2),y+k) if k!=3 else None
        lay(b.ring(1)&~p,y+S-2,'half_quartz_top')
        if last: lay(b.ring(0),y+S-2,wall)
    return f
def punched(wall,trim,bay=5,glass='gray_glass',tall=3):
    """flat wall with upright windows, sill and lintel in the second colour, a course at every floor"""
    def f(b,n,y,S,last):
        w=(b.q%bay>=2)&(b.q%bay<=3)
        for k in range(-1,S-1): lay(b.ring(0),y+k,trim if k==-1 else wall)
        for k in range(1,1+tall): lay(b.ring(0)&w,y+k,None); lay(b.ring(1)&w,y+k,glass); b.hatch(b.ring(2)&(b.q%bay==3),y+k) if k!=2 else None
        lay(b.out&w&(G[:,y]==0),y,'half_quartz_top')
        if n==0: lay(b.ring(0)&~w,y,trim); lay(b.ring(0)&~w,y+1,trim)
    return f
def ribbon(wall,glass='gray_glass',post='post_gray'):
    """long bands: parapet, window, parapet, with a thin ledge above the glass"""
    def f(b,n,y,S,last):
        for k in (-1,0,1): lay(b.ring(0),y+k,wall)
        for k in range(2,S-1): lay(b.ring(1),y+k,glass); lay(b.ring(0)&(b.q%8==0),y+k,post); b.hatch(b.ring(2)&(b.q%4==2),y+k)
        lay(b.ring(0)&(b.q%8!=0),y+S-2,'half_quartz_top')
    return f
def curtain(glass='gray_glass',line='quartz',fin=4,corner=None):
    """glass wall with thin floor lines and upright fins; solid stone at the corners if given"""
    def f(b,n,y,S,last):
        lay(b.ring(0),y-1,line); 
        for k in range(S-1): lay(b.ring(1),y+k,glass); b.hatch(b.ring(2)&(b.q%fin==2),y+k); lay(b.ring(0)&(b.q%(fin*2)==0),y+k,'post')
        lay(b.ring(0)&(b.q%(fin*2)!=0),y,'half_quartz_bottom')
        if corner:
            c=dil(CORNER[id(b)],5)&b.ring(0,1)
            for k in range(-1,S-1): lay(c&b.ring(0),y+k,corner)
    return f
CORNER={}
def corners(b):
    n=ndimage.uniform_filter(b.m.astype(float),7); CORNER[id(b)]=b.ring(0)&(n<.36)
def shafts(b,k=2,h=0):
    """places for stairs: 4 x 8 with room round them, far from each other"""
    e=np.ones((1,1)); ok=b.r>=3; w=ok.copy()
    for a in range(-1,6):
        for c in range(-6,10): w&=np.roll(ok,(-a,-c),(0,1))
    P=np.argwhere(w); 
    if not len(P): return []
    c=P.mean(0); out=[P[np.argmax(((P-c)**2).sum(1))]]
    for _ in range(k-1):
        d=np.min([((P-o)**2).sum(1) for o in out],0); i=np.argmax(d)
        if d[i]>400: out.append(P[i])
    return [(int(x),int(z),0,b.n) for x,z in out]
def ways_in(b,A,k=2):
    """doors where a straight wall comes closest to a path"""
    way=ndimage.distance_transform_edt(~(A['foot']|A['road'])); C=[]
    for s,(dx,dz) in enumerate(T.STEP):
        m=b.ring(0)&(b.f==s)
        for t in range(-4,5): m&=np.roll(b.ring(0),(t*abs(dz),t*abs(dx)),(0,1))
        o=np.argwhere(m)
        for x,z in o:
            p,q=x+dx*3,z+dz*3
            if 0<=p<X and 0<=q<Z and not b.m[p,q] and abs(int(A['H'][p,q])-b.y)<=1: C.append((way[p,q],x,z,s))
    C.sort(); out=[]
    for d,x,z,s in C:
        if all((x-a)**2+(z-c)**2>900 for _,a,c,_ in out): out.append((d,x,z,s)); door(b,x,z,s,6,4)
        if len(out)==k: break
    return out
def ku():
    P={'공학관':(7,piers('bricks','quartz',6)),'신공학관':(8,piers('light_gray_concrete','smooth_stone',7,'gray_glass')),'창의관':(8,punched('mushroom_stem','light_gray_concrete',5)),
       '산학관':(7,punched('bricks','quartz',5)),'기초과학관':(5,punched('light_gray_concrete','quartz',5)),'아산이학관':(6,punched('quartz','light_gray_concrete',5)),
       '메디힐지구환경관':(7,curtain('gray_glass','light_gray_concrete')),'하나과학관 A동':(7,curtain('gray_glass','quartz',4,'mushroom_stem')),'하나과학관 B동':(7,curtain('gray_glass','quartz',4,'mushroom_stem')),
       '과학도서관':(5,piers('quartz','white_concrete',4)),'생명과학관 서관':(5,piers('white_concrete','light_gray_concrete',5)),'생명과학관 동관':(4,piers('mushroom_stem','light_gray_concrete',6)),'CJ 식품과학관':(5,ribbon('quartz')),
       '우정정보관':(6,curtain('light_gray_glass','white_concrete')),'미래융합기술관':(6,curtain('gray_glass','light_gray_concrete',3,'light_gray_concrete')),'정보전산처':(4,punched('light_gray_concrete','smooth_stone',5)),'실험관':(3,ribbon('light_gray_concrete')),
       '자연계 생활관':(3,piers('quartz','light_gray_concrete',5)),'환경실험관':(4,punched('light_gray_concrete','quartz',5)),'제2실험관':(3,ribbon('light_gray_concrete')),'안암변전소':(2,punched('light_gray_concrete','smooth_stone',6))}
    e=np.load('/'.join(__file__.split('/')[:-1]+['ku_dem.npz']) if '/' in __file__ else 'ku_dem.npz')['e']; J=[]; built=np.zeros((X,Z),bool); pads=[]
    for b in L.M['building']:
        n=b['name']
        if n not in P: continue
        turned=n in('자연계 생활관','안암변전소'); r=b['rings'] if turned else ortho(b['rings'],0 if n!='CJ 식품과학관' else 0); m=raster(r)&~dil(built,2)
        g=e[(xi//6).clip(0,e.shape[0]-1),(zi//6).clip(0,e.shape[1]-1)][m]; y=int(round(4+(np.median(g)-L.E0)*1.5)); J.append((n,m,y,r,turned or n=='CJ 식품과학관')); built|=m; pads.append((m,y))
    # ---- Hana Square: court (x 238..302, z 220..286), halls round it, glass hall to the west
    top=25; low=13; court=rect(238,302,220,286); hall=rect(222,318,206,286)&~court; gl=rect(144,196,236,269); pads+=[(gl,top)]; pads.insert(0,(rect(218,322,202,292)&~built,top)); built|=court|gl
    fld=rect(196,436,462,580); sq=rect(204,346,378,452); yf,ys=[int(round(4+(np.median(e[c,d])-L.E0)*1.5)) for c,d in (np.ix_(range(33,72),range(77,96)),np.ix_(range(34,57),range(63,75)))]; pads+=[(fld,yf),(sq,ys)]; built|=fld|sq; print('sports ground y',yf,'plaza y',ys)
    import urban; UP=urban.plan(built,pads,rect(204,336,190,300))
    A=L.land(G,pads,built); H=A['H']; print('land',H.min(),H.max())
    for y in range(low-1,top): lay(court|hall,y,None); 
    lay(court,low-1,'smooth_stone'); lay(hall,low-1,'polished_andesite'); lay(court&((xi-238)%8==0)|court&((zi-220)%8==0),low-1,'polished_andesite')
    lay(hall,top-1,'grass_block'); lay(hall,top-2,'smooth_stone'); lay(hall&~ndimage.binary_erosion(hall|court,BOX),low,'light_gray_concrete')
    out=(hall|court)&~ndimage.binary_erosion(hall|court,BOX)
    for y in range(low-1,top-1): lay(out,y,'light_gray_concrete')
    lay(hall,low+5,'smooth_stone'); edge=hall&dil(court,1); deep=hall&dil(court,2)&~edge
    for y in range(low,top-2):
        if y==low+5: lay(edge,y,'quartz'); continue
        lay(edge,y,'gray_glass'); lay(edge&((xi+zi)%6==0),y,'quartz'); d=deep&((xi+zi)%6==3); 
        for x,z in np.argwhere(d): put(x,y,z,'hatch_w' if x<238 else 'hatch_e' if x>302 else 'hatch_n')
    for x,z in ((268,219),(272,219)): 
        for a in (0,1): box(x+a,x+a,low,low+2,z,z,None); box(x+a,x+a,low,low+2,z-1,z-1,None)
    for s in (237,303): box(s,s,low,low+2,244,247,None); box(s-1,s+1,low,low+2,244,247,None)
    lay(hall&(xi%8==0)&(zi%8==4)&~out,top-3,'light'); lay(hall&(xi%8==0)&(zi%8==4)&~out,low+4,'light')
    for z in range(210,218,4):
        for x in range(244,300,4): put(x,low,z,'half_spruce_top')
    for i in range(12):                                                             # seating steps along the south side, half of them seats, half of them stairs
        z=286-i*2; h=low+11-i
        box(238,302,low,h,z-1,z,'light_gray_concrete'); box(238,302,h,h,z-1,z,'smooth_stone')
        for x0 in (244,268,292): box(x0,x0+4,h,h,z-1,z-1,'half_stone_bottom'); 
        for x in range(238,303):
            if not any(x0<=x<=x0+4 for x0 in (244,268,292)) and i%2==0 and (x//5)%3: put(x,h+1,z,'half_spruce_top')
    lay(court,low-1,'smooth_stone')
    for x in range(222,319):                                                        # glass rail round the edge of the lawn
        for z in range(206,287):
            if hall[x,z] and edge[x,z]: put(x,top,z,'gray_pane' if (x+z)%6 else 'post_gray')
    for x0,z0 in ((226,226),(312,226)):                                             # stairs between the two levels of the halls and up to the lawn
        for lv,(y0,k) in enumerate(((low,6),(low+6,6))):
            zz=z0+lv*18; box(x0,x0+2,y0+5,y0+5,zz,zz+7,None)
            for i in range(k): box(x0,x0+2,y0+i,y0+i,zz+i,zz+i,'qst2'); box(x0,x0+2,y0+i+1,y0+i+3,zz+i,zz+i,None); box(x0,x0+2,y0,y0+i-1,zz+i,zz+i,'quartz') if i else None
        zz=z0+18; box(x0-1,x0+3,top,top+3,zz-1,zz+9,None); 
        for y in range(top,top+4): box(x0-1,x0-1,y,y,zz-1,zz+8,'gray_glass'); box(x0+3,x0+3,y,y,zz-1,zz+8,'gray_glass'); box(x0-1,x0+3,y,y,zz-1,zz-1,'gray_glass')
        box(x0-1,x0+3,top+4,top+4,zz-1,zz+9,'half_quartz_bottom'); box(x0,x0+2,top-2,top-1,zz,zz+5,None); box(x0,x0+2,top-1,top-1,zz+6,zz+8,'smooth_stone')
        for i in range(5,6): box(x0,x0+2,top-1,top-1,zz+5,zz+5,'qst2')
    g=Bld(gl,top,2); shell(g,A,7,curtain('light_gray_glass','quartz',4),stairs=((182,248,0,2),)); ways_in(g,A,2)
    # ---- buildings
    T.S=6
    for n,m,y,r,turned in J:
        c,kind=P[n]; b=Bld(m,y,c,r,ortho=not turned); corners(b); S=6; st=shafts(b,2); 
        shell(b,A,S,kind,stairs=st); w=ways_in(b,A,2); print(n,'y',y,'stairs',len(st),'doors',len(w))
        if not w:                                                                   # curved or turned walls: a glass porch where the wall meets the path
            way=ndimage.distance_transform_edt(~(A['foot']|A['road'])); o=np.argwhere(b.out&(abs(H-y)<=2)); x,z=min(o,key=lambda p:way[p[0],p[1]]); ix=np.argwhere(b.r==4); i=min(ix,key=lambda p:(p[0]-x)**2+(p[1]-z)**2)
            for t in np.linspace(-.6,1.3,30):
                p,q=int(round(x+(i[0]-x)*t)),int(round(z+(i[1]-z)*t))
                for a in (-1,0,1):
                    for c_ in (-1,0,1): box(p+a,p+a,y,y+3,q+c_,q+c_,None); put(p+a,y-1,q+c_,'polished_andesite')
    # ---- planting, lamps round the court
    urban.draw(G,UP)
    import sports; sports.stadium(G,196,436,462,580,yf); sports.plaza(G,204,346,378,452,ys,L.tree,seed=2)
    for x,z in np.argwhere(rect(204,346,453,461)): put(x,H[x,z]-1,z,'smooth_stone' if x%8==0 or z%8==0 else 'light_gray_concrete'); A['foot'][x,z]=True
    keep=dil(built,2)|rect(218,322,202,292); tr=L.plant(G,A,built,keep); print('trees',len(tr))
    for x in range(226,316,18):
        for z in (204,290):
            if H[x,z]==top and not G[x,top,z]: lamp(x,top,z)
    return G
