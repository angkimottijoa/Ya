"""Sharp replacements for the model's small pictures, same layout and proportions, each as colour, glass mask and height."""
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
WALL=(214,215,209); JOINT=(150,151,147); GLASS=(74,104,152); SILL=(150,151,140); FRAME=(196,200,202)
def draw(W,H,f,seed=1):
    k=2; c=Image.new('RGB',(W*k,H*k),WALL); m=Image.new('L',c.size,0); h=Image.new('L',c.size,200); D=[ImageDraw.Draw(i) for i in (c,m,h)]; rng=np.random.default_rng(seed)
    def rect(x0,y0,x1,y1,col,gl,hi): 
        b=[x0*W*k,y0*H*k,x1*W*k-1,y1*H*k-1]
        if b[2]>=b[0] and b[3]>=b[1]: [d.rectangle(b,fill=v) for d,v in zip(D,(col,gl,hi))]
    def pane(x0,y0,x1,y1,fr=3):
        rect(x0,y0,x1,y1,FRAME,0,230); a,b=fr/W,fr/H; t=rng.uniform(.88,1.1); rect(x0+a,y0+b,x1-a,y1-b,tuple(int(v*t) for v in GLASS),255,90)
    def joint(x=None,y=None,a=0,b=1,w=2):
        if x is not None: rect(x-w/2/W,a,x+w/2/W,b,JOINT,0,120)
        else: rect(a,y-w/2/H,b,y+w/2/H,JOINT,0,120)
    f(rect,pane,joint,D,W*k,H*k); return [i.resize((W,H),Image.LANCZOS) for i in (c,m,h)]
def curtain(r,p,j,D,W,H):                                                      # two panes wide, seven rows
    r(0,0,1,1,(44,58,84),0,170)
    for y in range(7):
        for x in range(2): p(x/2+.012,y/7+.006,x/2+.488,(y+1)/7-.006,2)
def pairs(q):
    def f(r,p,j,D,W,H):
        L=(.067,.35,.637,.93); L=[1-v for v in L] if q else L
        for x in L: j(x=x)
        for y in (.063,.552): j(y=y)
        e=(0,.067) if not q else (.93,1)
        for y in (.19,.44,.69,.95): j(y=y,a=e[0],b=e[1])
        a,b=(.35,.637) if not q else (.363,.65)
        for y in (.155,.66):
            r(a,y+.25,b,y+.28,SILL,0,235); p(a,y,(a+b)/2,y+.25); p((a+b)/2,y,b,y+.25)
    return f
def two(r,p,j,D,W,H):
    for x in (.18,.835): j(x=x)
    for a,b in ((.18,.483),(.545,.835)): r(a,.5,b,.55,SILL,0,235); p(a,.01,b,.5)
def strip(r,p,j,D,W,H):
    for x in (.19,.52,.85): j(x=x)
    r(0,0,1,.56,FRAME,0,230); r(0,.51,1,.56,SILL,0,235)
    for a,b in ((-.14,.19),(.19,.52),(.52,.85),(.85,1.18)): p(max(a,0),.02,min(b,1),.51,2)
def single(r,p,j,D,W,H):
    for x in (.155,.845): j(x=x)
    j(y=.955); r(.155,.665,.845,.74,SILL,0,235); p(.155,.155,.845,.665)
def porthole(r,p,j,D,W,H):
    for g,v in ((.36,(FRAME,0,235)),(.335,(GLASS,255,90))):
        for d,c in zip(D,v): d.ellipse([W*.5-g*W,H*.5-g*W,W*.5+g*W,H*.5+g*W],fill=c)
def cladding(r,p,j,D,W,H):
    for x in (.23,.75): j(x=x)
    j(y=.085)
def truss(cross):
    def f(r,p,j,D,W,H):                                                        # glazed tube of the escalators and the bridge: white bars over grey glass
        r(0,0,1,1,(134,150,160),255,90)
        for y in (.25,.52,.75): r(.05,y,.95,y+.012,(176,184,188),0,150)
        def bar(a,b,w):
            for d,c in zip(D,((226,228,228),0,240)): d.line([a[0]*W,a[1]*H,b[0]*W,b[1]*H],fill=c,width=int(w*W))
        bar((0,1),(1,0),.045)
        if cross: bar((0,0),(1,1),.045)
        for a,b in (((0,0),(1,0)),((0,1),(1,1)),((0,0),(0,1)),((1,0),(1,1))): bar(a,b,.11)
    return f
def lower(r,p,j,D,W,H):                                                        # colonnade under one storey of windows
    for x in (.12,.58): j(x=x,b=.46)
    j(y=.12); j(y=.38)
    p(.14,.18,.52,.35); p(.64,.18,1,.35); r(0,.46,1,1,(38,40,44),0,60)
    for x in range(4): p(.15+x*.21,.56,.35+x*.21,.97,3)
    r(0,.46,.13,1,(205,207,204),0,240)
def concrete(r,p,j,D,W,H): r(0,0,1,1,(176,178,170),0,200); j(x=0,w=3); j(y=0,w=3)
T={'Umeda_Windows':(256,1024,curtain),'Umeda_Windows2':(1024,816,pairs(0)),'Umeda_Windows1':(1024,816,pairs(1)),'Umeda_Windows4':(768,463,two),'Umeda_Windows5':(768,472,strip),
   'Umeda_Windows_Single':(512,676,single),'Umeda_Windows_Round':(768,627,porthole),'Umeda_Windows_Single1':(512,432,cladding),'Umeda_Brace':(384,497,truss(0)),'Umeda_Escalator':(384,389,truss(1)),
   'Umeda_Lower':(512,1147,lower),'Umeda_Concrete':(512,512,concrete)}
def write(folder):
    for n,(w,h,f) in T.items():
        for i,k in zip(draw(w,h,f),('col','glass','height')): i.save(f'{folder}/{n}_{k}.png')
