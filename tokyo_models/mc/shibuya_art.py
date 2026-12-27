"""Pictures for the big boards of Shibuya: drawn large with simple shapes, then reduced to one block a pixel in the colours of wool, planks, stone and
terracotta. All of them are made up."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from facade import B
PAL=['white_wool','white_concrete','light_gray_wool','gray_wool','black_concrete','gray_concrete','stone','stone_bricks','cobbled_deepslate','polished_deepslate','polished_andesite','birch_planks','oak_planks','acacia_planks','dark_oak_planks','jungle_planks','spruce_planks','bamboo_planks','sandstone',
 'pink_wool','magenta_wool','purple_wool','red_wool','orange_wool','yellow_wool','lime_wool','green_wool','cyan_wool','light_blue_wool','blue_wool','brown_wool','rose','warped_planks','diamond_block','packed_ice','prismarine','teal','white_terracotta','pink_terracotta','orange_terracotta','yellow_terracotta','red_terracotta','brown_terracotta','light_blue_terracotta','blue_terracotta','purpur_block']
def lab(c):
    c=np.asarray(c,float)/255; c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92); x=c@np.array([[.4124,.2126,.0193],[.3576,.7152,.1192],[.1805,.0722,.9505]])/[.9505,1,1.089]; f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116); return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
PAL=[k for k in PAL if k in B]; RGB=np.array([B[k][3] for k in PAL]); LP=lab(RGB); U=32
def blocks(im,w,h):
    a=np.asarray(im.convert('RGB').resize((w,h),Image.BOX)); d=((lab(a)[:,:,None]-LP)**2).sum(-1); return np.array(PAL,object)[d.argmin(-1)]
def canvas(w,h,top,bot):
    t=np.linspace(0,1,h*U)[:,None,None]; a=np.array(top)*(1-t)+np.array(bot)*t; im=Image.fromarray(np.broadcast_to(a,(h*U,w*U,3)).astype(np.uint8)); return im,ImageDraw.Draw(im)
def E(d,x,y,rx,ry,c): d.ellipse([(x-rx)*U,(y-ry)*U,(x+rx)*U,(y+ry)*U],fill=c)
def G(d,p,c): d.polygon([(x*U,y*U) for x,y in p],fill=c)
def lock(d,x0,y0,x1,y1,bend,w0,w1,c):
    """a strand: tapering curve"""
    t=np.linspace(0,1,40); n=np.array([-(y1-y0),x1-x0])/max(np.hypot(x1-x0,y1-y0),.1); px=x0+(x1-x0)*t+n[0]*bend*np.sin(np.pi*t); py=y0+(y1-y0)*t+n[1]*bend*np.sin(np.pi*t); w=w0+(w1-w0)*t
    G(d,list(zip(px-n[0]*w/2,py-n[1]*w/2))+list(zip(px+n[0]*w/2,py+n[1]*w/2))[::-1],c)
def portrait(w,h,hair=((92,92,98),(60,62,68),(138,140,146)),sky=((62,96,200),(40,150,160)),eye=(170,70,190),dress=(40,140,140),cx=None,seed=0,k=1.0):
    """close-up of a face with long flowing hair"""
    R=np.random.default_rng(seed); im,d=canvas(w,h,*sky); cx=cx or w*.47; s=h/20*k; X=lambda v:cx+v*s; Y=lambda v:v*s; q=s*1.0
    for i in range(10): x,y=R.uniform(0,w),R.uniform(0,h); lock(d,x,y,x+R.uniform(3,8)*q,y+R.uniform(-2,2)*q,1,1.6*q,.5,tuple(int(v) for v in (np.array(sky[i%2])*R.uniform(.7,1.3)).clip(0,255)))
    base,dark,lite=hair
    E(d,X(0),Y(8.5),8.2*q,9*q,base)
    for i in range(16):
        a=R.uniform(-1,1); lock(d,X(a*6),Y(2+3*abs(a)),X(a*12+R.uniform(-1.5,1.5)),Y(21),R.uniform(-2,2)*q,2.4*q,1.2*q,(base,dark,lite)[i%3])
    skin=(226,190,152); shade=(190,138,104)
    G(d,[(X(-2.2),Y(14)),(X(2.4),Y(14)),(X(3),Y(20)),(X(-3),Y(20))],shade); G(d,[(X(-7),Y(20.5)),(X(-3),Y(17.6)),(X(3),Y(17.6)),(X(7),Y(20.5))],dress)
    E(d,X(0),Y(9),5.3*q,6*q,skin); G(d,[(X(-4.9),Y(11)),(X(4.9),Y(11)),(X(1.2),Y(16.3)),(X(-1.2),Y(16.3))],skin); G(d,[(X(3),Y(8)),(X(5.3),Y(9)),(X(4.6),Y(11.6)),(X(1.2),Y(16.2)),(X(1.8),Y(13))],shade)
    for sg in (-1,1):
        x=X(sg*2.6); E(d,x,Y(10),1.6*q,1.25*q,(250,250,250)); E(d,x,Y(10.1),1.0*q,1.2*q,eye); E(d,x,Y(10.2),.5*q,.6*q,(40,20,50)); G(d,[(X(sg*2.6-1.9),Y(9.1)),(X(sg*2.6+1.9),Y(9.1)),(X(sg*2.6+1.7),Y(8.35)),(X(sg*2.6-1.7),Y(8.35))],(24,20,28))
        E(d,X(sg*3.4),Y(12.3),1*q,.5*q,(228,150,140))
    G(d,[(X(-.9),Y(14)),(X(.9),Y(14)),(X(.4),Y(14.7)),(X(-.4),Y(14.7))],(180,50,60))
    for i,(a,b,c) in enumerate(((-5.5,-3.6,8),(-3.6,-1.6,7.4),(-1.8,.2,7),(.2,2.6,7.2),(2.4,4.4,7.8),(4.2,5.8,9.5))): lock(d,X((a+b)*.32),Y(1.2),X((a+b)/2),Y(c),(a+b)*-.12*q,3*q,.7*q,(lite,base,dark,base,lite,dark)[i])
    for sg in (-1,1): lock(d,X(sg*4.6),Y(4),X(sg*6),Y(18),-sg*1.2*q,2.3*q,1*q,dark if sg>0 else base)
    return blocks(im,w,h)
def sunset(w,h):
    im,d=canvas(w,h,(70,60,150),(250,170,90)); E(d,w*.62,h*.55,h*.2,h*.2,(255,235,150))
    for i,(y,c) in enumerate(((.3,(190,90,150)),(.4,(235,120,120)),(.2,(120,80,170)))): G(d,[(0,h*y),(w*.5,h*(y-.04)),(w,h*(y+.05)),(w,h*(y+.09)),(w*.4,h*(y+.05)),(0,h*(y+.07))],c)
    G(d,[(w*.05,h*.78),(w*.3,h*.36),(w*.38,h*.36),(w*.68,h*.78)],(60,70,130)); G(d,[(w*.23,h*.48),(w*.3,h*.36),(w*.38,h*.36),(w*.46,h*.48),(w*.38,h*.45),(w*.33,h*.5)],(245,245,250))
    d.rectangle([0,h*.78*U,w*U,h*U],fill=(40,70,130)); d.rectangle([w*.5*U,h*.8*U,w*.74*U,h*.86*U],fill=(250,200,130)); d.rectangle([w*.55*U,h*.9*U,w*.7*U,h*.96*U],fill=(240,160,110)); return blocks(im,w,h)
def lagoon(w,h):
    im,d=canvas(w,h,(60,150,225),(170,225,240)); d.rectangle([0,h*.42*U,w*U,h*U],fill=(30,150,170)); d.rectangle([0,h*.42*U,w*U,h*.52*U],fill=(30,90,170))
    G(d,[(0,h*.95),(w*.5,h*.8),(w,h*.6),(w,h),(0,h)],(238,220,170)); G(d,[(0,h*.88),(w*.5,h*.74),(w,h*.53),(w,h*.62),(w*.5,h*.82),(0,h*.97)],(245,250,250)); G(d,[(w*.72,h*.44),(w*.84,h*.24),(w,h*.2),(w,h*.55),(w*.8,h*.5)],(50,100,50))
    E(d,w*.25,h*.16,w*.13,h*.06,(250,250,250)); E(d,w*.38,h*.2,w*.12,h*.05,(250,250,250)); return blocks(im,w,h)
def drink(w,h,bg=((235,110,160),(250,180,200))):
    """a bottle among fruit"""
    im,d=canvas(w,h,*bg); s=h/16; cx=w*.5
    for x,y,r in ((.12,.8,2.4),(.3,.95,2),(.85,.78,2.5),(.7,.95,2)): E(d,w*x,h*y,r*s,r*s,(230,70,60)); E(d,w*x-.6*s,h*y-.6*s,.7*s,.7*s,(255,170,150))
    for i in range(7): lock(d,cx,h*.5,cx+np.cos(i*.9)*w*.6,h*.5+np.sin(i*.9)*h*.6,1,.3*s,1.6*s,(250,215,225))
    d.rounded_rectangle([(cx-1.9*s)*U,h*.3*U,(cx+1.9*s)*U,h*.98*U],s*U,fill=(170,30,50)); d.rectangle([(cx-.8*s)*U,h*.08*U,(cx+.8*s)*U,h*.34*U],fill=(170,30,50)); d.rectangle([(cx-.95*s)*U,h*.04*U,(cx+.95*s)*U,h*.13*U],fill=(245,245,245)); d.rectangle([(cx-1.9*s)*U,h*.5*U,(cx+1.9*s)*U,h*.76*U],fill=(248,248,248)); E(d,cx,h*.63,.9*s,.9*s,(200,40,60)); return blocks(im,w,h)
if __name__=='__main__':
    import sys
    Q=[portrait(30,20),portrait(14,22,((150,96,60),(104,62,40),(196,140,90)),((90,200,60),(40,160,160)),(200,140,40),seed=3,k=.8),portrait(12,18,((40,40,90),(24,24,54),(90,90,170)),((60,170,230),(200,230,250)),(60,90,210),(30,30,40),seed=5,k=.68),sunset(26,16),lagoon(22,9),drink(16,12)]
    C={k:tuple(B[k][3]) for k in PAL}; o=Image.new('RGB',(1600,760),(30,30,30)); x=y=10
    for im in Q:
        a=Image.fromarray(np.array([[C[k] for k in r] for r in im],np.uint8)).resize((im.shape[1]*16,im.shape[0]*16),0)
        if x+a.size[0]>1590: x=10; y+=370
        o.paste(a,(x,y)); x+=a.size[0]+20
    o.save(sys.argv[1])
