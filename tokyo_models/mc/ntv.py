"""Nippon Television Tower, Shiodome, Tokyo (2003), 1 m = 1.25 blocks along the ground and 1.2 blocks up, so that a window (1.6 m) is 2 blocks and a storey 5.
Outline, heights, node levels of the corner trusses, roof plant, dishes and masts are measured on the open PLATEAU survey of Minato ward (LOD2 and its facade images).
x runs from the railway side (west front) to the plaza side, z along the tower from the hotel end; both follow the building, not north. y = 0 is the ground surface, OX/OZ the corner of the measured outline."""
import math,numpy as np
from facade import ID,rnd
OX,OZ=22,14; X,Y,Z=118,256,160; G=np.zeros((X,Y,Z),np.uint8); OUT='cyan_glass'; BZ0,BZ1=25,104          # body between the two end cores
def put(x,y,z,k):
    x,y,z=int(round(x))+OX,int(round(y)),int(round(z))+OZ
    if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
def box(x0,x1,y0,y1,z0,z1,k): G[max(x0+OX,0):x1+OX+1,max(y0,0):y1+1,max(z0+OZ,0):z1+OZ+1]=ID[k] if k else 0
def get(x,y,z): return G[x+OX,y,z+OZ]
# ---------------------------------------------------------------- walls: f(u,y) gives the blocks from outside inwards
def wall(side,at,u0,u1,y0,y1,f,mitre=(0,0)):
    """side w/e/n/s: the way the wall looks; at: position of its outer glass; index 0 of the list stands one block in front of it"""
    for u in range(u0,u1+1):
        for y in range(y0,y1+1):
            for d,k in enumerate(f(u-u0,y-y0)):
                if k is None or (mitre[0] and u-u0<d-1) or (mitre[1] and u1-u<d-1): continue
                e=d-1; x,z={'w':(at+e,u),'e':(at-e,u),'n':(u,at+e),'s':(u,at-e)}[side]; put(x,y,z,k or None)
CH={'w':'chain_z','e':'chain_z','n':'chain_x','s':'chain_x'}
def upper():
    """offices: 2 blocks a window, 5 a storey; thin dark uprights behind the pane, bluer floor bands"""
    def f(u,v):
        s=v%5<2; m=u%2==0
        return [None,OUT,'post_dark' if m else ('light_blue_glass' if s else 'white_glass'),'polished_andesite' if s else 'snow']
    return f
def louvre(u,v):
    """end cores: glass over thin level slats, one a block, a broader one at each floor"""
    return [None,OUT,'post_dark' if u%4==0 else ('half_stone_bottom' if v%5==0 else 'plate'),'light_blue_glass','polished_andesite']
def dim(u,v): return louvre(u,v)[:3]+['gray_glass','polished_andesite']                    # the middle bay of the narrow fronts is darker
def panels(u,v):
    """studios, railway side: steel panels behind glass, a thin bright shelf every second block"""
    return ['plate' if v%2==0 else None,OUT,'post_dark' if u%4==0 else 'light_blue_glass','polished_andesite']
def sheet(u,v): return [None,OUT,'light_blue_glass','polished_tuff' if v%6 else 'stone']                 # plain steel walls behind the trusses
def steel(u,v): return [None,'clay' if u%4 else 'polished_andesite']
# ---------------------------------------------------------------- thin round steel: half a block of precision upwards
def bar(a,b,t=.95,fam='tile',keep=True):
    """straight member from a to b (x,y,z); drawn in half blocks so that slopes are smooth"""
    a,b=np.array(a,float),np.array(b,float); h=0 if abs(b[0]-a[0])>abs(b[2]-a[2]) else 2; full,top,bot={'tile':('polished_deepslate','half_pdeep_top','half_pdeep_bottom'),'white':('quartz','half_quartz_top','half_quartz_bottom')}[fam]
    d=b-a; du=d[h]; o=2-h; L=math.hypot(du,d[1]); H={}
    lo,hi=min(a[h],b[h]),max(a[h],b[h])
    for u in range(int(math.floor(lo-.5)),int(math.ceil(hi+.5))+1):
        for q in range(int(2*(min(a[1],b[1])-1)),int(2*(max(a[1],b[1])+1))+1):
            y=q/2-.25                                                                  # centre of the half block (block y covers y-.5 .. y+.5)
            s=((u-a[h])*du+(y-a[1])*d[1])/(L*L+1e-9)
            if not -.02<=s<=1.02: continue
            e=abs((u-a[h])*d[1]-(y-a[1])*du)/(L+1e-9)
            if e<=t/2: w=round(a[o]+d[o]*min(max(s,0),1)); H.setdefault((u,(q)//2,w),set()).add(q%2)
    for (u,y,w),v in H.items():
        x,z=(u,w) if h==0 else (w,u)
        if keep and 0<=x+OX<X and 0<=y<Y and 0<=z+OZ<Z and G[x+OX,y,z+OZ] in SOLID: continue
        put(x,y,z,full if len(v)==2 else (top if 1 in v else bot))
SOLID={ID[k] for k in ('polished_deepslate','cyan_glass','clay','polished_andesite','light_gray_concrete')}
NODES=[(6,99.8),(18.3,99.5),(30.4,99.3),(44.2,99.),(56.3,98.7),(69.3,98.2),(83.3,97.2),(94.3,96.4),(103.3,95.7),(112.3,94.9),(121,94.),(129.7,93.1),(138.3,92.2),(147.3,91.1),(155.9,89.9),(165.3,88.4),(172.5,87.2)]
def truss(north,xf,xr,xw):
    """corner mast: an upright chord by the body, one behind it, a bowed leaning chord; xf/xr front and rear plane, xw the wall of the core"""
    zz=lambda m: (130-(m*1.25)) if north else m*1.25                                   # measured on the south one, the other mirrors it
    v1=zz(85.2); yy=lambda m:m*1.2; g=1 if xf>xr else -1
    P=[(0,100.1)]+NODES+[(180,86.2),(188,85.3)]; Y0=np.array([yy(p[0]) for p in P]); Z0=np.array([zz(p[1]) for p in P]); pz=lambda y: float(np.interp(y,Y0,Z0))
    for y in range(0,232):                                                            # uprights
        put(xf,y,v1,'polished_deepslate')
        if y<206: put(xr,y,v1,'polished_deepslate')
    for a,b in zip(P,P[1:]): bar((xf,yy(a[0]),zz(a[1])),(xf,yy(b[0]),zz(b[1])),1.05,keep=False)
    for y in range(232,236): put(xf,y,v1,'post_dark')
    put(xf,236,v1,'chain_y')
    N=[yy(n[0]) for n in NODES]
    for i,y in enumerate(N):
        y=round(y); p=pz(y); w=abs(p-v1)
        if w>1.5: bar((xf,y,p),(xf,y,v1),.95)                                        # level strut, tie down to the upright, long diagonal behind
        if w>2: bar((xf,y,p),(xf,y-min(5.4,1.6+w*.33),v1),.95)
        if i: q=N[i-1]; bar((xr,y-1,v1),(xf,q,pz(q)),.95)
        for x in range(min(xf,xr)+1,max(xf,xr)): put(x,y,v1,'polished_deepslate')
    for x in (xf,):
        for dx in (-1,0,1):
            for dz in (-1,0,1): put(x+dx,0,pz(0)+dz,'polished_deepslate'); put(x+dx,0,v1+dz,'polished_deepslate')
# ---------------------------------------------------------------- body
def floors(x0,x1,z0,z1,ys,h,lamp=True):
    for y in ys:
        box(x0,x1,y,y,z0,z1,'smooth_stone')
        if lamp:
            for x in range(x0+3,x1-1,7):
                for z in range(z0+3,z1-1,7): put(x,y,z,'sea_lantern')
def body():
    LO=[13+5*i for i in range(20)]                                                    # studios
    floors(3,50,BZ0,BZ1,LO+[113],5)
    floors(9,42,BZ0,BZ1,[128+5*i for i in range(16)],5)
    box(2,51,118,118,BZ0,BZ1,'smooth_stone'); box(6,45,127,127,BZ0,BZ1,'smooth_stone')
    # studio block, railway side
    wall('w',0,BZ0,BZ1,13,111,panels)
    for a,b,y in ((87,102,102),(27,51,71),(84,102,71),(27,36,47),(93,102,47),(93,102,41),(93,102,33)):           # the few rows that are windows
        h=3 if y==102 else 1
        for z in range(a,b):
            for q in range(y,y+h): put(1,q,z,'post_dark' if z%4==1 else ('gray_glass' if y==102 else 'white_glass')); put(2,q,z,None if y==102 else 'clay')
    wall('w',0,BZ0,BZ1,112,118,lambda u,v:['plate' if v in (0,3,6) else None,OUT,'post_dark' if u%4==0 else 'light_blue_glass','polished_andesite']); box(0,1,119,119,BZ0,BZ1,'half_stone_bottom')
    # studio block, plaza side: flat glass, a fine net of lines behind it
    def net(u,v):
        if v>=97: return [None,OUT,'post_dark' if u%4==0 else 'light_blue_glass','clay']
        if v in (69,70): return [None,OUT,'post_dark' if u%4==0 else 'light_blue_glass','stone']
        return [None,OUT,'post_dark' if u%4==0 else ('chain_z' if v%2==0 else 'white_glass'),'light_blue_glass','clay']
    wall('e',53,BZ0,BZ1,14,118,net); box(52,53,119,119,BZ0,BZ1,'half_stone_bottom')
    for z,s in ((BZ0,'n'),(BZ1,'s')):                                                 # ends of the studio block: glass corner, then dark panels behind the trusses
        i=1 if s=='n' else -1
        for y in range(0,119):
            for x in list(range(0,10))+list(range(40,54)):
                e=min(x,53-x)
                if e<3: put(x,y,z,OUT); (x not in (0,53)) and put(x,y,z+i,'half_stone_bottom' if e<2 else 'post_dark')
                else: put(x,y,z,OUT); put(x,y,z+i,'gray_glass'); put(x,y,z+2*i,'polished_andesite')
    # terrace storey on columns
    for y in range(119,127):
        for z in range(BZ0,BZ1+1):
            for x in (11,40): put(x,y,z,OUT if z%4 else 'post_dark'); put(x+(1 if x==11 else -1),y,z,'gray_glass')
    for z in range(36,100,12):
        for x in (6,44): box(x,x+1,119,126,z,z+1,'clay')
    box(1,5,119,119,26,103,'half_stone_bottom'); box(46,51,119,119,BZ0+1,BZ1-1,'half_stone_bottom'); box(46,50,119,119,52,76,'grass_block')
    for z in range(BZ0,BZ1+1):
        for x in (0,53): put(x,120,z,'light_gray_pane')
    for z in range(53,76,3): put(47+z%3,120,z,'leaves')
    # offices
    wall('w',6,BZ0,BZ1,128,202,upper()); wall('w',6,BZ0,BZ1,203,208,lambda u,v:[None,OUT,'post_dark' if u%2==0 else 'light_blue_glass','clay'])
    wall('e',45,BZ0,BZ1,128,202,upper()); wall('e',45,BZ0,BZ1,203,208,steel)
    box(6,45,209,209,BZ0,BZ1,'smooth_stone')
    for z,i in ((BZ0,1),(BZ1,-1)):
        for y in range(119 if 0 else 127,209):
            for x in list(range(6,10))+list(range(40,46)): put(x,y,z,OUT); put(x,y,z+i,'light_blue_glass' if 6<x<45 else None); put(x,y,z+2*i,'polished_andesite') if 7<x<44 else None
    for i in range(15):                                                               # stack of balconies on the plaza side
        y=130+5*i
        box(43,45,y,y+2,61,80,None); box(42,42,y,y+2,61,80,'gray_glass')
        for z in list(range(61,65))+list(range(77,81)): put(45,y,z,'light_gray_glass'); put(45,y+2,z,OUT); put(45,y+1,z,'gray_pane')
        for z in range(65,77): put(45,y+2,z,'half_quartz_top')
        for z in (61,64,68,72,76,80): box(44,44,y,y+2,z,z,'post_dark')
    wall('w',6,BZ0,BZ1,127,127,lambda u,v:['plate','smooth_stone']); wall('e',45,BZ0,BZ1,127,127,lambda u,v:['plate','smooth_stone'])
def cores():
    for n,(x0,x1,z0,z1,top,in0,in1) in enumerate(((10,39,0,24,216,12,24),(10,41,105,130,221,105,117))):
        z_out=(z0,in0-1) if n==0 else (in1+1,z1)
        floors(x0+3,x1-3,z0+3,z1-3,[q for q in range(13,top-2,5)],5)
        for s,at in (('w',x0),('e',x1)):
            wall(s,at,z_out[0],z_out[1],0,top,louvre,(n==0,n==1))
            wall(s,at,in0,in1,0,229,sheet)
            for y in range(0,230): put(at,y,in0 if n==0 else in1,'polished_deepslate')
        s,at=('n',z0) if n==0 else ('s',z1)
        for a,b in ((x0,18),(21,29),(32,x1)): wall(s,at,a,b,0,top,dim if a==21 else louvre,(a==x0,b==x1))
        i=1 if n==0 else -1
        for x in (19,20,30,31):                                                       # the two deep dark joints
            for y in range(0,top+1):
                for d in range(0,4): put(x,y,at+i*d,None)
                put(x,y,at+i*4,'black_concrete' if y%2 else 'gray_concrete')
        for x in (18,21,29,32):
            for y in range(0,top+1):
                for d in range(1,4): put(x,y,at+i*d,'black_concrete')
        box(x0+1,x1-1,top,top,z_out[0]+1 if n==0 else z_out[0],z_out[1] if n==0 else z_out[1]-1,'smooth_stone')
        wall('n' if n else 's',in1 if n==0 else in0,x0,x1,119,229,steel) if 0 else None
        c=in0-1 if n==0 else in1+1                                                    # step up to the inner part
        for x in range(x0,x1+1):
            for y in range(top,230): put(x,y,in0 if n==0 else in1,'clay' if (x-x0)%4 else 'polished_andesite')
        box(x0+1,x1-1,230,230,min(in0,in1),max(in0,in1),'smooth_stone')
        for a,b in ((x0,18),(21,29),(32,x1)):                                         # parapet
            for x in range(a,b+1): put(x,top+1,at,'half_dior_bottom')
        for z in range(z_out[0],z_out[1]+1):
            for x in (x0,x1): put(x,top+1,z,'half_dior_bottom')
        for x in range(x0+2,x1-2,5):                                                  # frames on the lower roof
            for z in range(z_out[0]+3,z_out[1]-2): put(x,top+1,z,'half_stone_bottom')
# ---------------------------------------------------------------- roof
def dish(x,y,z,az,el,r,stand=3,k='white_concrete'):
    """parabolic aerial; az: 0 looks to +x, 90 to +z; el: tilt up"""
    c,s=math.cos(math.radians(az)),math.sin(math.radians(az)); m=math.tan(math.radians(90-el)); R=r+.35; rim={}
    for i in range(-r-1,r+2):
        for l in range(-r-1,r+2):
            q=math.hypot(i,l)
            if q>R: continue
            h=[]
            for a in (-.42,0,.42):
                for b in (-.42,0,.42): u=(i+a)*c+(l+b)*s; h.append(-m*u+((i+a)**2+(l+b)**2)/(3.2*r))
            lo,hi=math.floor(2*min(h)+.5),math.floor(2*max(h)+.5); hi=max(hi,lo+1)                                         # half blocks lo..hi-1
            for w in range(lo,hi):
                rim.setdefault((x+i,y+w//2,z+l),set()).add(w%2)
    for (a,b,d),v in rim.items(): put(a,b,d,'quartz' if len(v)==2 else 'half_quartz_top' if 1 in v else 'half_quartz_bottom')
    n=(math.cos(math.radians(el))*c,math.sin(math.radians(el)),math.cos(math.radians(el))*s)
    for q in range(1,r+1): put(x+n[0]*q,y+n[1]*q,z+n[2]*q,'post_dior' if q==r else 'fence')
    for q in range(1,stand+1): put(x,y-q,z,'post_dior' if q<stand else 'polished_andesite')
def ring(cx,cz,y,r,k,n=400):
    for t in range(n): a=2*math.pi*t/n; put(cx+r*math.cos(a),y,cz+r*math.sin(a),k)
def mast(cx,cz,cage):
    """red and white broadcast mast with its dark steel galleries (heights from the survey: 20 m above the roof)"""
    R8=[(math.cos(a*math.pi/4),math.sin(a*math.pi/4)) for a in range(8)]
    box(cx-2,cx+2,231,232,cz-2,cz+2,'polished_andesite')
    for y in range(233,252 if cage else 251):
        k='red_concrete' if (y//3)%2==0 else 'white_concrete'
        for dx in (-1,0,1):
            for dz in (-1,0,1):
                if abs(dx)+abs(dz)<2: put(cx+dx,y,cz+dz,k)
                elif y<247 : put(cx+dx,y,cz+dz,'post_dior')
    def deck(y,r,inner,rail):
        for q in range(2*inner,2*r+1): ring(cx,cz,y,q/2,'half_tile_bottom')
        for c,s in R8:
            for q in range(2,r): put(cx+q*c,y,cz+q*s,'half_tile_bottom')
        if rail: ring(cx,cz,y+1,r,'gray_pane')
    if cage:                                                                          # south: drum gallery below, wheel cage widest near the top
        deck(236,4,2,False); ring(cx,cz,237,4,'post_dark',16); deck(238,4,3,True)
        for c,s in R8: put(cx+3*c,235,cz+3*s,'half_tile_top')
        ring(cx,cz,243,3,'half_tile_bottom')
        for c,s in R8: put(cx+4*c,244,cz+4*s,'post_dark'); put(cx+3*c,243,cz+3*s,'polished_deepslate')
        deck(245,5,5,False); deck(249,5,5,False)
        for n in range(16):
            a=n*math.pi/8; c,s=math.cos(a),math.sin(a)
            for y in range(246,249): put(cx+5*c,y,cz+5*s,'post_dark' if n%2==0 else 'chain_y')
        for c,s in R8[::2]:
            put(cx+2*c,250,cz+2*s,'white_concrete'); put(cx+2*c,251,cz+2*s,'white_concrete'); put(cx+2*c,247,cz+2*s,'white_concrete'); put(cx+2*c,248,cz+2*s,'white_concrete')
        put(cx,252,cz,'white_concrete'); put(cx,253,cz,'red_concrete')
    else:                                                                             # north: one wide gallery on brackets, stout white head above it
        deck(236,3,2,True)
        ring(cx,cz,242,4,'half_tile_bottom')
        for c,s in R8: put(cx+3*c,241,cz+3*s,'post_dark'); put(cx+5*c,243,cz+5*s,'post_dark'); put(cx+4*c,242,cz+4*s,'polished_deepslate')
        deck(244,6,4,True)
        for y in range(245,251):
            for dx in (-1,0,1):
                for dz in (-1,0,1): put(cx+dx,y,cz+dz,'red_concrete' if y in (245,246) else 'white_concrete')
        for c,s in R8[::2]:
            for y in (247,248): put(cx+2*c,y,cz+2*s,'white_concrete')
        put(cx,251,cz,'red_concrete'); put(cx,252,cz,'white_concrete'); put(cx,253,cz,'post_dior')
    for y in (254,255): put(cx,y,cz,'end_rod')
def CR(y): return 6+(y>224)+(y>228)+(y>230)
def crown():
    S='smooth_stone'
    for z in range(BZ0,BZ1+1):                                                       # curved steel screen of the railway side over a shadow gap
        j=(z-BZ0)%4==0
        for y in range(210,214): put(9,y,z,'gray_concrete'); put(6,210,z,'light_gray_pane')
        for y in range(213,232):
            x=CR(y); k='polished_andesite' if j else 'clay'
            put(x,y,z,k); put(x+1,y,z,k)
            if y>213 and CR(y-1)<x: put(x-1,y,z,'half_stone_bottom')
        for x in range(7,10): put(x,213,z,'half_stone_bottom')
    for z in (BZ0,BZ1):
        for y in range(213,231): box(CR(y),9,y,y,z,z,'clay')
    box(10,32,231,231,BZ0,BZ1,S); box(12,37,231,231,7,24,S); box(12,40,231,231,105,123,S)    # roof deck, with its ends over the cores
    for z in range(7,124):
        for x in ((12,37) if z<25 else (11,32) if z<105 else (12,40)): put(x,232,z,'light_gray_pane')
    for z in (7,123):
        for x in range(12,38 if z==7 else 41): put(x,232,z,'light_gray_pane')
    for x in range(33,38): put(x,232,24,'light_gray_pane')
    for x in range(33,41): put(x,232,105,'light_gray_pane')
    for z in (7,8): box(12,37,230,230,7,11,None) if 0 else None
    # plant pits
    for x0,x1,z0,z1 in ((15,24,43,87),(16,24,29,37),(16,24,39,41)):
        box(x0,x1,231,231,z0,z1,None); box(x0,x1,226,226,z0,z1,'gray_concrete')
        for y in range(227,231):
            for z in range(z0,z1+1): put(x0-1,y,z,'polished_deepslate'); put(x1+1,y,z,'polished_deepslate')
            for x in range(x0-1,x1+2): put(x,y,z0-1,'polished_deepslate'); put(x,y,z1+1,'polished_deepslate')
        for z in range(z0+3,z1,5): bar((x0,231,z),(x1,231,z),.45,'white')
        if z1-z0>20: bar((19,231,z0),(19,231,z1),.45,'white')
    for z in (57,63,68,74):                                                          # cooling fans
        for i in range(-3,4):
            for j in range(-3,4):
                q=math.hypot(i,j)
                if q<3.4: put(19+i,228,z+j,'light_gray_concrete' if q>2.4 else ('chain_x' if j==0 and i else 'chain_z' if i==0 and j else 'polished_deepslate' if q==0 else None))
    # emergency hover pad
    box(22,39,231,231,57,74,'polished_andesite'); box(22,39,232,232,57,74,S); box(24,37,232,232,59,72,'prism')
    for x in range(24,38):
        for z in (59,72): put(x,232,z,'red_concrete')
    for z in range(59,73):
        for x in (24,37): put(x,232,z,'red_concrete')
    ring(30.5,65.5,232,4.6,'red_concrete')
    for j,row in enumerate(('1111','1..1','1..1','111.','1.1.','1..1')):
        for i,q in enumerate(row):
            if q=='1': put(29+i,232,63+j,'white_concrete')
    for x in (22,39):
        for z in range(57,75): put(x,233,z,'light_gray_pane')
    for z in (57,74):
        for x in range(33,40): put(x,233,z,'light_gray_pane')
    # plaza side: open steel frame, plant rooms set back
    for y in range(210,231):
        for z in range(BZ0,BZ1+1): put(26,y,z,'clay' if z%4 else 'polished_andesite')
    for z in list(range(26,57,10))+[57,74]+list(range(84,105,10)):
        for y in range(210,231): put(32,y,z,'light_gray_concrete')
        for x in range(27,32): put(x,221,z,'half_stone_top')
    for z in range(BZ0,BZ1+1): put(32,221,z,'half_stone_top'); put(32,230,z,'light_gray_concrete')
    for a in (26,36,46,74,84,94):
        bar((29,222,a),(29,230,a+5),.95,'white'); bar((29,230,a+5),(29,222,a+10),.95,'white')
    for x in (38,39):
        for z in (57,74): box(x,x,210,230,z,z,'light_gray_concrete')
    bar((39,212,57),(39,230,74),.95,'white'); bar((39,230,57),(39,212,74),.95,'white')
    for z in range(BZ0,BZ1+1): put(45,209,z,'half_dior_bottom'); put(44,210,z,'light_gray_pane')
    for z in (34,50,66): dish(39,213,z,0,62,3,3)
    for z in range(26,104,13): box(35,36,210,210,z,z+3,'half_stone_bottom')
    dish(50,122,62,0,60,2,2)
    # aerials
    mast(17,22,False); mast(18,108,True)
    dish(17,236,11,-90,89,2,4); dish(18,236,119,90,89,3,4); dish(27,236,119,90,89,3,4); dish(35,236,119,90,89,2,4); dish(28,235,112,60,89,2,3)
    dish(12,236,99,180,70,2,4)
    for z in range(28,103,12): put(12,232,z,'post_dior'); put(12,233,z,'end_rod')
    for x,z,h in ((30,9,1),(34,20,2),(25,9,1),(32,112,2),(27,110,1),(24,96,2),(29,30,1),(28,92,1)): box(x,x+2,232,231+h,z,z+2,'light_gray_concrete' if h==1 else S)
# ---------------------------------------------------------------- foot of the tower
def tree(x,z,h=6,k='leaves'):
    for y in range(1,h): put(x,y,z,'bark')
    for i in range(-3,4):
        for j in range(-2,4):
            for l in range(-3,4):
                if i*i+l*l+1.3*j*j<8.5+2*rnd(x+i,j+z,l) and not (i==l==0 and j<0): put(x+i,h+j,z+l,k)
def base():
    for x in range(-OX,X-OX):
        for z in range(-OZ,Z-OZ): put(x,0,z,'polished_andesite' if (x%8==0 or z%8==0) else 'smooth_stone')
    box(-OX,-10,0,0,-OZ,Z-OZ-1,'gray_concrete'); box(-10,-10,0,0,-OZ,Z-OZ-1,'smooth_stone')
    for z in range(-OZ,Z-OZ):
        if z%7<4: put(-16,0,z,'white_concrete')
    box(1,52,0,0,0,130,'smooth_stone')
    # railway side: tall grey panels, one glazed stretch, glass porch
    for z in range(BZ0,BZ1+1):
        g=z>=84 and z<103
        for y in range(1,13):
            put(1,y,z,('post_dark' if z%2==0 else 'white_glass') if g else ('clay' if z%2 else 'polished_andesite')); 
            if g: put(0,y,z,'light_blue_glass'); put(2,y,z,None); put(1,5,z,'chain_z')
        put(0,13,z,'plate_top')
    for z in range(41,57):
        for y in range(1,13):
            for x in range(-7,1):
                if x==-7 or z in (41,56): put(x,y,z,OUT if (x+z)%4 else 'post_dark')
    box(-7,0,13,13,41,56,'light_gray_glass')
    for z in range(41,57,5):
        for x in range(-7,1): put(x,13,z,'half_tile_bottom')
    for z in range(47,51): box(-7,-7,1,3,z,z,None); box(1,2,1,3,z,z,None)
    # plaza side: two-storey hall behind the clock
    for z in range(BZ0,BZ1+1):
        for y in range(1,14):
            put(50,y,z,'post_dark' if z%4==0 else 'light_gray_glass')
            if z%4==0 and y in (6,): put(50,y,z,'polished_deepslate')
    for z in range(BZ0+1,BZ1,13): box(52,53,1,13,z,z+1,'clay')
    for a in (58,30): box(50,50,1,4,a,a+4,None)
    box(3,50,13,13,BZ0,BZ1,'smooth_stone')
    for x in range(6,52,6):
        for z in range(BZ0+3,BZ1,6): put(x,13,z,'sea_lantern')
    for x in range(7,50,7):
        for z in range(BZ0+4,BZ1,7): put(x,5,z,'light')                              # invisible light, the hall is deep
    # glass roof over the lower plaza, hung from four masts
    za=lambda x:35.4+(x-54)*.515; zb=lambda x:78.4+(x-54)*.5
    for x in range(54,80):
        a,b=round(za(x)),round(zb(x))
        for z in range(a,b+1):
            y=19-(x-54)//9; ln=(x-54)%3==0 or (z-a)%4==0
            put(x,y,z,'light_blue_glass' if not ln else 'light_gray_glass')
            if (z-a)%12==0: put(x,y-1,z,'half_dior_top')
            if x in (54,66,78): put(x,y-1,z,'half_dior_top')
    for x in (59,72):
        for z in (50,68):
            z+=(x-59)//2
            for y in range(1,29): put(x,y,z,'post_dior' if y>12 else 'quartz')
            put(x,29,z,'end_rod')
    for z,h in ((-9,6),(-4,7),(136,6),(142,7)):
        for x in range(4,50,11): tree(x,z,h)
    for z in range(6,130,14): tree(-6,z,5+z%3,'dark_oak_leaves') if not 34<z<62 else None
    for z in range(108,130,10): tree(70,z,6)
    for z in range(-6,28,11): tree(70,z,6)
    for z in range(106,132): put(66,0,z,'grass_block'); put(66,1,z,'leaves')
def clock():
    """the giant copper clock on the plaza wall (18 m wide, 12 m high): middle at z=91, stands on four claws"""
    c='copper'; g='polished_granite'; t='teal'; cz=91; x0=54
    def ball(x,y,z,rx,ry,rz,f):
        for i in range(-rx,rx+1):
            for j in range(-ry,ry+1):
                for l in range(-rz,rz+1):
                    if (i/(rx+.3))**2+(j/(ry+.3))**2+(l/(rz+.3))**2<=1: put(x+i,y+j,z+l,f(i,j,l))
    cu=lambda i,j,l: t if rnd(i*3+j,l,41)<.16 else (g if (j%3==0) else c)
    ball(x0+3,10,cz-9,3,4,3,cu); ball(x0+3,10,cz+9,3,4,3,cu); ball(x0+3,10,cz,4,5,5,cu)                    # two turrets and the body
    box(x0,x0+3,7,8,cz-9,cz+9,g)
    for i in range(-4,5):                                                            # the dial
        for j in range(-4,5):
            q=math.hypot(i,j)
            if q<4.4: put(x0+7,10+j,cz+i,'snow' if q<3.4 else 'yellow_terracotta'); put(x0+6,10+j,cz+i,c)
    for k in range(12): a=k*math.pi/6; put(x0+7,10+3*math.cos(a),cz+3*math.sin(a),'dark_oak_planks')
    for q in range(0,3): put(x0+7,10+q,cz,'black_concrete')
    put(x0+7,10,cz-1,'black_concrete'); put(x0+7,11,cz-2,'black_concrete')
    for z,s in ((cz-9,1),(cz+9,-1),(cz-4,0),(cz+4,0)):                               # legs and claws
        for y in range(1,7): put(x0+4+(6-y)//2,y,z,g if y%2 else c); put(x0+3+(6-y)//2,y,z,c)
        for d in (-1,0,1): put(x0+7,1,z+d,'dark_oak_planks'); put(x0+8,1,z+d,'half_tile_bottom')
    for z in (cz-9,cz+9):                                                            # wheels and hatches on the turrets
        for a in range(16): put(x0+7,10+2*math.cos(a*math.pi/8),z+2*math.sin(a*math.pi/8),'brown_terracotta')
        put(x0+7,10,z,'yellow_terracotta'); put(x0+3,15,z,'copper'); put(x0+3,16,z,'rod_cu')
    for i in range(-4,5):                                                            # gabled roof with chimneys and bells
        for x in range(x0,x0+6): put(x,17-abs(i)//2,cz+i,'teal' if (x+i)%5==0 else g); put(x,16-abs(i)//2,cz+i,c)
    for z in (cz-3,cz+3): box(x0+2,x0+2,17,19,z,z,c); put(x0+2,20,z,'lantern' if 0 else 'half_cu_bottom')
    for q in range(6): put(x0+3+q//2,14+q,cz+12-q//2,'dark_fence')                   # crane arm
    box(x0,x0+10,1,1,cz-13,cz+13,None) if 0 else None
    for z in range(cz-13,cz+14):
        if abs(z-cz)>11: put(x0+6,0,z,'grass_block'); put(x0+6,1,z,'leaves')
def inside():
    """stairs in the northern core, doors from both cores to every floor"""
    LV=[0]+list(range(13,209,5))+[231]
    for i,(f,g) in enumerate(zip(LV,LV[1:])):
        z=15 if i%2==0 else 18
        for k in range(g-f):
            x=13+k; y=f+1+k; put(x,y,z,'qst_gray0'); put(x,y,z+1,'qst_gray0')
            for q in range(1,4): put(x,y+q,z,None); put(x,y+q,z+1,None)
            if g==231:
                for q in range(1,5):
                    for d in (0,1): put(x,min(y+q,234),z+d,None)
    for f in LV[:-1]:
        for a,b,x0,x1 in ((22,28,22,24),(102,108,22,24)):
            box(x0,x1,f,f,a,b,'smooth_stone'); box(x0,x1,f+1,f+3,a,b,None)
    for x in (11,12,39,40): box(x,x,119,121,62,64,None)
    for z in (0,):
        box(24,26,1,4,-1,5,None)
def ntv():
    base(); body(); cores(); crown()
    truss(False,5,8,10); truss(True,5,8,10); truss(False,48,45,41); truss(True,48,43,39)
    inside(); clock(); return G
