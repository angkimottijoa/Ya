"""College of Medicine and hospital of Korea University, after photographs, each a facade function for keio.shell plus the parts that stand out of the wall. Sizes counted from storeys on the photographs (4 m = 6 blocks); rears and rooms are estimated, the arrangement is invented."""
import math,numpy as np
import ntu as T,keio as Q,ku as U
from ntu import G,Bld,put,box,lay,X,Z,dil,STEP
from keio import xi,zi,rect
def rounded(x0,x1,z0,z1,r,corners='nw ne sw se'):
    m=rect(x0,x1,z0,z1)
    for c in corners.split():
        cx=x0+r if 'w' in c else x1-r; cz=z0+r if 'n' in c else z1-r; out=((xi<cx) if 'w' in c else (xi>cx))&((zi<cz) if 'n' in c else (zi>cz))
        m&=~(out&((xi-cx)**2+(zi-cz)**2>(r+.4)**2))
    return m
def terracotta(x0,x1):
    """Moonsook Hall: white base, open storey on columns, a box of terracotta panels with narrow teal windows, a glass building growing out of it"""
    def f(b,n,y,S,last):
        q=b.q; r0,r1=b.ring(0),b.ring(1); red=((b.f==2)&(xi<x0+int((x1-x0)*.8))|(b.f==1)&(zi>np.argwhere(b.m)[:,1].min()+8))&(3<=n<=6); slot=(b.f==2)&(abs(xi-(x0+int((x1-x0)*.56)))<=2); red&=~(slot&(n<=4)); red&=~((n==3)&(b.f==2)&(xi<x0+int((x1-x0)*.56)))
        if n<2:
            for k in range(-1,S-1): lay(r0,y+k,'white_concrete')
            lay(r0,y-1,'quartz'); w=(q%16>=5)&(q%16<=8)&(n==1)
            for k in (2,3): lay(r0&w,y+k,None); lay(r1&w,y+k,'gray_glass')
            return
        glass=~red
        lay(r0&glass,y-1,'quartz')
        if n==2 or n==3:
            col=(q%12<=1)&glass
            for k in range(S-1): lay(b.ring(3)&glass if n==2 else b.ring(1)&glass,y+k,'cyan_glass'); lay(r0&col,y+k,'white_concrete')
            if n==2:
                for k in range(S-1): lay(r0&red,y+k,None)
        else:
            for k in range(S-1):
                lay(r1&glass,y+k,'cyan_glass'); lay(r0&glass&(q%12==0),y+k,'quartz'); b.hatch(b.ring(2)&glass&(q%4==2),y+k)
                if k<4: lay(r0&glass&((q//6+n)%5==0)&(q%12!=0),y+k,'white_concrete')
        if red.any():
            w=(q+(n%2)*2)%4==1
            for k in range(-1,S-1): lay(r0&red,y+k,'white_terracotta' if k==-1 else 'copper')
            for k in range(0,4): lay(r0&red&w,y+k,None); lay(r1&red&w,y+k,'cyan_glass')
        if last: lay(b.out,y+S-1,'half_quartz_top')
    return f
def granite():
    """First Medical Hall: grey-brown stone, paired windows between maroon panels, pale string courses, two storeys of glass on top"""
    def f(b,n,y,S,last):
        q=b.q; r0,r1=b.ring(0),b.ring(1); w=(q%6>=2)&(q%6<=3)
        if n>=4:
            for k in range(-1,S-1): lay(r1,y+k,'white_glass'); b.hatch(b.ring(2)&(q%4==1),y+k) if k%3 else None
            for k in range(-1,S-1): lay(r0&(q%4==0),y+k,'post')
            lay(r0&(q%4!=0),y-1,'half_quartz_top'); lay(r0&(q%4!=0),y+2,'half_quartz_top') if n==5 else None; return
        for k in range(-1,S-1): lay(r0,y+k,'light_gray_terracotta')
        lay(r0,y-1,'quartz' if n else 'light_gray_concrete')
        if n==0:
            v=(q%12>=3)&(q%12<=8)
            for k in (1,2): lay(r0&v,y+k,None); lay(r1&v,y+k,'gray_glass')
        else:
            for k in (1,2,3): lay(r0&w,y+k,None); lay(r1&w,y+k,'gray_glass')
            lay(r0&w,y,'brown_terracotta'); lay(r0&w,y+4,'brown_terracotta'); lay(r0&w,y+3,'half_quartz_top')
    return f
def bands(z1):
    """main building of the college: cream parapets and long rows of teal windows with black piers"""
    def f(b,n,y,S,last):
        q=b.q; r0,r1=b.ring(0),b.ring(1)
        for k in (-1,0,1): lay(r0,y+k,'mushroom_stem')
        for k in (2,3,4): lay(r1,y+k,'cyan_glass'); lay(r0&(q%10==0),y+k,'black_concrete'); b.hatch(b.ring(2)&(q%5==2),y+k)
        lay(r0,y+S-1,'mushroom_stem')
    return f
def ribs(x0,x1,z1):
    """ward tower: upright pale ribs on the long sides, a teal glass wall towards the street"""
    def f(b,n,y,S,last):
        q=b.q; r0,r1=b.ring(0),b.ring(1); side=b.f<2; fr=~side
        for k in range(-1,S-1):
            lay(r1,y+k,'cyan_glass'); lay(r0&side&(q%4==0),y+k,'light_gray_concrete');
            lay(r0&fr&(q%6==0),y+k,'gray_pane'); b.hatch(b.ring(2)&(q%4==2),y+k)
        lay(r0&fr&(q%6!=0),y-1,'half_stone_bottom')
        c=((xi<=x0+1)|(xi>=x1-1))&(r0|r1)&fr
        for k in range(-1,S-1): lay(c,y+k,'quartz')
        if last: lay(r0|r1,y+S-1,'quartz'); lay(r0,y+S,'quartz')
    return f
def podium():
    def f(b,n,y,S,last):
        q=b.q; r0,r1=b.ring(0),b.ring(1)
        for k in range(S-1): lay(r1,y+k,'cyan_glass'); lay(r0&(q%6==0),y+k,'gray_pane') if n else lay(r0&(q%12==0),y+k,'light_gray_concrete')
        lay(r0,y-1,'quartz' if n in(1,3) else 'half_stone_top'); lay(b.out,y-1,'half_quartz_top') if n in(1,3) else None; b.hatch(b.ring(2)&(q%4==2),y+2)
        if last: lay(r0,y+S-1,'quartz'); lay(b.out,y+S-1,'half_quartz_top')
    return f
def plant_room(x0,x1,z,y):
    """ducts and coolers on the roof"""
    for i,x in enumerate(range(x0,x1-8,11)): box(x,x+7,y,y+2+i%2*2,z,z+6,'light_gray_concrete'); box(x+1,x+6,y+3+i%2*2,y+3+i%2*2,z+1,z+5,'half_stone_bottom'); box(x+8,x+10,y+1,y+1,z+2,z+3,'iron_block'); box(x,x+7,y+1,y+1,z+7,z+7,'half_stone_top')
def cloudpine(x,y,z,s=0):
    """clipped pine with flat cushions"""
    for j in range(8): put(x,y+j,z,'trunk')
    for h,a,b,r in ((2,2,0,2),(4,-2,1,2),(5,1,-2,2),(8,0,0,3)):
        for i in range(-r,r+1):
            for j in range(-r,r+1):
                if i*i+j*j<=r*r+1: put(x+a+i,y+h,z+b+j,'oak_leaves'); (put(x+a+i,y+h+1,z+b+j,'leaves') if i*i+j*j<=(r-1)**2 else None)
PLAN=dict(tower=(190,236,20,115,26,12),pod=(70,189,58,115,26,4),first=(284,379,66,96,25,6),main=(72,172,160,186,22,6),moon=(383,477,152,196,14,9))
def masks():
    M={n:rect(a,b,c,d) for n,(a,b,c,d,*_) in PLAN.items()}; M['pod']=rounded(70,189,58,115,20,'nw sw'); M['main']=rounded(72,172,160,186,8,'se ne'); return M
def build(A):
    """after the ground is made"""
    H=A['H']; M=masks(); T.S=6; S=6; from facade import ID; info=[]
    def one(n,kind,k=2,**kw):
        a,b_,c,d,y,f=PLAN[n]; b=Bld(M[n],y,f); st=U.shafts(b,k); Q.shell(b,A,S,kind,stairs=st,**kw); info.append((n,len(st))); return b
    # hospital: podium first, the tower over its east end
    p=one('pod',podium()); a,b_,c,d,y,f=PLAN['tower']; t=one('tower',ribs(a,b_,d))
    for k in range(4):                                                              # ways through from the podium into the tower
        for z in (80,81,82): box(186,193,y+6*k,y+6*k+2,z,z,None); box(186,193,y+6*k-1,y+6*k-1,z,z,'smooth_stone')
    for j in range(17):                                                             # the wall of the tower bends in towards its foot on the east side
        i=int(round(11*(1-math.sqrt(max(1-((16-j)/16)**2,0))))); 
        if not i: continue
        box(b_-i+1,b_,y+j,y+j,c,d,None); 
        for z in range(c,d+1): put(b_-i,y+j,z,'light_gray_concrete' if z%4==0 else 'cyan_glass')
        put(b_-i,y+j,d,'quartz'); put(b_-i,y+j,c,'quartz')
    for i in range(b_-10,b_-1): lay((xi==i)&(zi>c)&(zi<d)&(zi%16==4),y,None)
    top=y+4*S; R=16                                                                 # white band: from the podium roof in a quarter circle up the edge of the tower
    for x in range(a-R,a+1):
        h=R-math.sqrt(max(R*R-(x-(a-R))**2,0))
        for r in range(0,int(round(h))+1): put(x,top+r,d,'cyan_glass')
        for r in (int(round(h)),int(round(h))+1): put(x,top+r,d,'quartz'); put(x,top+r,d-1,'quartz')
    for r in range(int(R)-3,R+3): put(a,top+r,d,'quartz')
    box(a+8,a+26,y+12*S+1,y+12*S+8,d-8,d-5,'white_concrete'); box(a+10,a+13,y+12*S+3,y+12*S+6,d-4,d-4,'red_concrete'); box(a+15,a+24,y+12*S+4,y+12*S+5,d-4,d-4,'red_concrete')
    Q.door(p,130,d,2,8,4); Q.door(t,(a+b_)//2-4,d,2,6,4); box(118,142,y+5,y+5,d+1,d+6,'half_quartz_bottom'); [box(x,x,y,y+4,d+6,d+6,'post') for x in (119,141)]
    # first medical hall
    b=one('first',granite()); a,b_,c,d,y,f=PLAN['first']; mx=(a+b_)//2; Q.door(b,mx,d,2,10,4); box(mx-9,mx+9,y+5,y+5,d+1,d+4,'light_gray_terracotta'); [box(x,x,y,y+4,d+4,d+4,'light_gray_concrete') for x in (mx-9,mx+9)]; Q.door(b,mx,c,3)
    for x in (a+6,a+18,a+30,b_-30,b_-18,b_-6): cloudpine(x,int(H[x,d+6]),d+6)
    # main building of the college
    b=one('main',bands(186)); a,b_,c,d,y,f=PLAN['main']
    for n in range(f+1):                                                            # rounded balconies at the east end
        for x in range(b_-3,b_+7):
            for z in range(c+2,d-1):
                r=math.hypot(max(x-(b_-2),0),max(abs(z-(c+d)/2)-5,0)); 
                if r<=8 and x>b_-(1 if c+8<z<d-8 else 9) and not M['main'][x,z]: put(x,y+6*n-1,z,'mushroom_stem'); (put(x,y+6*n,z,'mushroom_stem') if r>7 and n<f else None)
    top=y+6*f; box(a,b_-8,top,top+3,d,d,'mushroom_stem')
    for x0,x1,h in ((a,a+38,14),(a+39,a+66,8),(a+67,b_+8,2)):                             # stone terraces before the lower storeys, small square openings
        for x in range(x0,x1+1):
            lo=int(H[x,d+6]) if d+6<Z else y
            for r in range(lo-3,y+h):
                k=(x%6==2 and (r-y)%6 in(4,)) and h>4; put(x,r,d+4,None if k else 'white_concrete'); (put(x,r,d+3,'gray_concrete') if k else None)
            for z in range(d+1,d+4): put(x,y+h-1,z,'smooth_stone')
            put(x,y+h,d+4,'gray_pane')
    for x in range(a+2,b_,11): cloudpine(x,int(H[x,d+10]),d+10)
    Q.door(b,(a+b_)//2,c,3); Q.door(b,a,(c+d)//2,1)
    # Moonsook hall
    b=one('moon',terracotta(PLAN['moon'][0],PLAN['moon'][1])); a,b_,c,d,y,f=PLAN['moon']; Q.door(b,a+18,d,2,8,4); Q.door(b,(a+b_)//2,c,3); Q.door(b,a,(c+d)//2+4,1); plant_room(a+6,b_-6,c+10,y+6*f); plant_room(a+6,b_-6,c+26,y+6*f)
    print('medical',info)
