"""Sports ground, ball courts and student plazas for the campus models. Every function draws on G over a flat pad; y = the level a person stands on. All of them are invented."""
import math,numpy as np
from facade import ID,rnd
def tools(G):
    X,Y,Z=G.shape
    def put(x,y,z,k):
        if 0<=x<X and 0<=y<Y and 0<=z<Z: G[x,y,z]=ID[k] if k else 0
    def box(x0,x1,y0,y1,z0,z1,k): G[max(x0,0):max(x1+1,0),y0:y1+1,max(z0,0):max(z1+1,0)]=ID[k] if k else 0
    return put,box
def mast(put,x,y,z,h=20):
    for j in range(h): put(x,y+j,z,'post_gray')
    for a in (-1,0,1): put(x+a,y+h,z,'sea_lantern'); put(x+a,y+h+1,z,'half_stone_bottom')
def stadium(G,x0,x1,z0,z1,y):
    """red running track with white lanes round a football pitch, stand on the north side, flood lights"""
    put,box=tools(G); box(x0,x1,y,y+24,z0,z1,None); box(x0,x1,y-1,y-1,z0,z1,'grass_block'); zs=z0+15; R=(z1-3-zs)/2; cz=zs+R; a0,a1=x0+4+R,x1-4-R
    for x in range(x0,x1+1):
        for z in range(zs,z1-1):
            d=math.hypot(max(a0-x,0,x-a1),z-cz); i=R-d
            if i<0: put(x,y-1,z,'smooth_stone' if x%8==0 or z%8==0 else 'light_gray_concrete'); continue
            if i<13: put(x,y-1,z,'white_concrete' if int(i) in (0,4,8,12) else 'red_terracotta')
            else: put(x,y-1,z,'green_wool' if int(x-x0)//10%2 else 'lime_wool')
    r=int(R)-15; px0,px1,pz0,pz1=int(a0)-16,int(a1)+16,int(cz)-r,int(cz)+r; W=lambda x,z: put(x,y-1,z,'white_concrete'); mx=(px0+px1)//2; mz=int(cz)
    for x in range(px0,px1+1): W(x,pz0); W(x,pz1)
    for z in range(pz0,pz1+1): W(px0,z); W(px1,z); W(mx,z)
    for t in range(200): a=t*math.pi/100; W(mx+round(13*math.cos(a)),mz+round(13*math.sin(a)))
    for s,p in ((1,px0),(-1,px1)):
        for d,w in ((8,14),(24,30)):
            for q in range(d+1): W(p+s*q,mz-w); W(p+s*q,mz+w)
            for z in range(mz-w,mz+w+1): W(p+s*d,z)
        for z in (mz-5,mz+5): [put(p-s,y+j,z,'post') for j in range(4)]
        for z in range(mz-5,mz+6): put(p-s,y+3,z,'half_quartz_top'); [put(p-s*2,y+j,z,'white_pane') for j in range(3)]
    sx0,sx1=mx-46,mx+46                                                                      # stand with a thin roof
    for i in range(6): box(sx0,sx1,y,y+i,z0+7-i,z0+7-i,'light_gray_concrete'); [put(x,y+i+1,z0+7-i,'half_quartz_bottom') for x in range(sx0,sx1+1) if x%12>1]
    box(sx0,sx1,y,y+7,z0+1,z0+1,'light_gray_concrete')
    for x in range(sx0,sx1+1,12): box(x,x,y+8,y+12,z0+1,z0+1,'post_gray')
    box(sx0,sx1,y+13,y+13,z0+1,z0+9,'half_quartz_bottom')
    for x in range(sx0,sx1+1): put(x,y,z0+9,'gray_pane' if x%12>1 else None)
    for x in range(sx0+6,sx1,12):                                                             # aisles
        for i in range(6): [put(x+q,y+i,z0+7-i,'qst3') for q in (0,1)]
    for x in (x0+6,x1-6):
        for z in (z0+4,z1-3): mast(put,x,y,z)
def courts(G,x0,z0,y,nx=2,nz=2,kind=('green','blue')):
    """basketball courts 22 x 42, long side along z, wire fence round all"""
    put,box=tools(G); w,l=nx*28+4,nz*48+4; box(x0,x0+w,y,y+12,z0,z0+l,None); box(x0,x0+w,y-1,y-1,z0,z0+l,'green_wool')
    for i in range(nx):
        for j in range(nz):
            a,b=x0+4+i*28,z0+4+j*48; box(a,a+22,y-1,y-1,b,b+42,'red_terracotta' if (i+j)%2 else 'cyan_terracotta'); W=lambda x,z: put(x,y-1,z,'white_concrete')
            for x in range(a,a+23): W(x,b); W(x,b+42); W(x,b+21)
            for z in range(b,b+43): W(a,z); W(a+22,z)
            for t in range(60): q=t*math.pi/30; W(a+11+round(4*math.cos(q)),b+21+round(4*math.sin(q)))
            for s,zz in ((1,b),(-1,b+42)):
                for d in range(9): W(a+7,zz+s*d); W(a+15,zz+s*d)
                for x in range(a+7,a+16): W(x,zz+s*8)
                for j_ in range(5): put(a+11,y+j_,zz-s,'post_gray')
                for x in (10,11,12): [put(a+x,y+4+h,zz,'white_pane') for h in (0,1)]
                put(a+11,y+4,zz+s,'half_oak_bottom')
    for x in range(x0,x0+w+1):
        for z in range(z0,z0+l+1):
            if x in(x0,x0+w) or z in(z0,z0+l):
                gate=abs(x-x0-w//2)<2 or abs(z-z0-l//2)<2
                if not gate: [put(x,y+h,z,'post_gray' if (x+z)%8==0 else 'gray_pane') for h in range(3)]
def plaza(G,x0,x1,z0,z1,y,tree,stage='n',seed=0):
    """student plaza: paving in two greys, fountain in the middle, planters with a tree and seats all round, seating steps before a small stage, stalls and lamps"""
    put,box=tools(G); box(x0,x1,y,y+14,z0,z1,None); cx,cz=(x0+x1)//2,(z0+z1)//2
    for x in range(x0,x1+1):
        for z in range(z0,z1+1):
            e=min(x-x0,x1-x,z-z0,z1-z); d=math.hypot(x-cx,z-cz); put(x,y-1,z,'polished_andesite' if e<1 or (x-cx)%12==0 or (z-cz)%12==0 or 16<=d<17.4 else 'bricks' if 13<=d<16 else 'smooth_stone' if d<13 or (x//12+z//12)%2 else 'light_gray_concrete')
    for a in range(-9,10):
        for b in range(-9,10):
            d=math.hypot(a,b)
            if d<9.5: put(cx+a,y-1,cz+b,'polished_andesite'); put(cx+a,y,cz+b,'polished_diorite' if d>=8.3 else 'water')
    for j in range(1,5): put(cx,y+j,cz,'white_pane')
    for t in range(6): a=t*math.pi/3; [put(cx+round(5*math.cos(a)),y+j,cz+round(5*math.sin(a)),'white_pane') for j in (1,2)]
    P=[]
    for x in range(x0+10,x1-8,24):
        for z in (z0+10,z1-10): P.append((x,z))
    for z in range(z0+34,z1-30,24):
        for x in (x0+10,x1-10): P.append((x,z))
    zone=(cx-22,cx+22,z0,z0+18)
    for x,z in P:
        if zone[0]-5<x<zone[1]+5 and z<zone[3]+5: continue
        box(x-3,x+3,y,y,z-3,z+3,'half_spruce_top'); box(x-2,x+2,y,y,z-2,z+2,'grass_block'); tree(G,x,y+1,z,'round',seed)
    box(cx-20,cx+20,y,y,z0+2,z0+12,'spruce_planks'); box(cx-20,cx+20,y,y,z0+13,z0+13,'half_spruce_top')                                      # stage under a thin canopy
    for x in (cx-19,cx,cx+19): box(x,x,y+1,y+7,z0+3,z0+3,'post_gray')
    box(cx-21,cx+21,y+8,y+8,z0+1,z0+11,'half_quartz_bottom')
    for i in range(3):
        for x in range(cx-22,cx+23):
            if abs(x-cx)>2: put(x,y,z0+20+i*4,'half_spruce_top')
    for n,x in enumerate(range(x0+16,x1-14,22)):                                              # stalls along the south side
        if abs(x-cx)<12: continue
        c=('red_wool','white_wool','blue_wool')[n%3]; z=z1-22
        for a in (-3,3):
            for b in (-2,2): box(x+a,x+a,y,y+2,z+b,z+b,'fence')
        box(x-3,x+3,y+3,y+3,z-2,z+2,c); box(x-2,x+2,y,y,z,z,'half_oak_top')
    for x in range(x0+22,x1-6,24):
        for z in (z0+16,z1-8):
            if G[x,y,z]==0 and abs(x-cx)>24: [put(x,y+j,z,'dark_fence') for j in range(4)]; put(x,y+4,z,'sea_lantern'); put(x,y+5,z,'half_tile_bottom')
