"""Drawing sheets for the campus plan. usage: campus_sheets.py <campus.npy> <picture prefix> <font folder> <out prefix>"""
import sys,numpy as np; import facade as f, campus as c
from PIL import Image,ImageDraw,ImageFont
G=np.load(sys.argv[1]); own=np.load(sys.argv[1].replace('.npy','_own.npy')); P,FD,O=sys.argv[2:5]; X,Y,Z=G.shape; NAMES=list(c.PLACE)+list(c.PLOTS)
F=lambda s,w='Medium': ImageFont.truetype(f'{FD}/Pretendard-{w}.otf',int(s))
INK,SUB,LINE,PAPER=(28,33,38),(98,106,114),(212,214,212),(250,249,246)
OLD={'mon':(1,'박물관·학생문화관','MoN 다카나와','1.5'),'hive':(2,'공과대학 학습관','더 하이브','1.5'),'lasalle':(3,'예술대학','라살','1.2'),'suzhou':(4,'미술관','쑤저우 현대미술관','1.5'),'ntfgh':(5,'대학병원','응텡퐁 병원','1.5'),'medhall':(43,'의학관','벽돌 기념회관','1.5')}
ZONES=c.ZONES; COL=c.COL; assert set(COL)==set(NAMES)
INFO={}
for i,k in enumerate(NAMES,1):
    m=own==i; x=np.flatnonzero(m.any(1)); z=np.flatnonzero(m.any(0)); h=G[x[0]:x[-1]+1,:,z[0]:z[-1]+1]; h=np.where(m[x[0]:x[-1]+1,z[0]:z[-1]+1][:,None],h,0); H=int(np.flatnonzero((h>0).any((0,2))).max())+1; o=OLD.get(k); n=o[0] if o else c.PLOTS[k][0]
    INFO[k]=dict(n=n,name=o[1] if o else c.PLOTS[k][1],sub=o[2] if o else '',cx=(x[0]+x[-1])/2,cz=(z[0]+z[-1])/2,w=x[-1]-x[0]+1,d=z[-1]-z[0]+1,H=H,pos=c.PLACE[k] if o else c.PLOTS[k][2:4])
def tag(d,x,y,n,a,b,col,s):
    f1,f2=F(27*s,'Bold'),F(22*s); r=int(23*s); w=max(d.textlength(a,f1),d.textlength(b,f2) if b else 0)+r+20*s if a else 0; h=(66 if b else 40)*s; x0=x-(w+r)/2 if a else x-r
    if a: d.rounded_rectangle((x0+r,y-h/2,x0+r+w,y+h/2),int(8*s),fill='white',outline=col,width=max(2,int(3*s)))
    d.ellipse((x0,y-r,x0+2*r,y+r),fill=col,outline='white',width=max(2,int(2*s))); d.text((x0+r,y),str(n),font=F(24*s,'Bold'),fill='white',anchor='mm')
    if a: d.text((x0+2*r+7*s,y-(14*s if b else 0)),a,font=f1,fill=INK,anchor='lm'); b and d.text((x0+2*r+7*s,y+17*s),b,font=f2,fill=SUB,anchor='lm')
def head(d,t,sub): d.text((70,54),t,font=F(80,'Bold'),fill=INK); d.text((73,158),sub,font=F(36),fill=SUB)
# ---- sheet 1: plan
k=3; im=Image.open(P+'plan.png').convert('RGB'); L,T=80,250; PW=1180; W=L+X*k+60+PW+70; H=T+Z*k+110; o=Image.new('RGB',(W,H),PAPER); o.paste(im,(L,T)); d=ImageDraw.Draw(o)
head(d,'호숫가 대학 캠퍼스 배치도',f'기존 건물 6동 + 새 건물 자리 {len(c.PLOTS)}곳 (색칠한 빈 땅)   |   부지 {X} × {Z} 블록   |   위쪽이 북(−z)')
for q,v in INFO.items(): tag(d,L+v['cx']*k,T+v['cz']*k,v['n'],v['name'] if q!='clock' else '',v['sub'] or (f"{v['w']}×{v['d']}" if q!='clock' else ''),COL[q],1.55 if v['sub'] else 1.0 if v['w']>70 else .72)
for t,x,z in (('호수',690,60),('중앙 잔디마당',700,575),('정문 광장',710,835),('예술 거리',1060,252)): d.text((L+x*k,T+z*k),t,font=F(46,'Bold'),fill='white',anchor='mm',stroke_width=5,stroke_fill=(50,70,60))
d.rectangle((L,T,L+X*k,T+Z*k),outline=INK,width=3)
for u in range(0,X+1,100): d.line((L+u*k,T+Z*k,L+u*k,T+Z*k+14),fill=INK,width=3); d.text((L+u*k,T+Z*k+22),str(u),font=F(28),fill=SUB,anchor='mt')
for u in range(100,Z+1,100): d.line((L-14,T+u*k,L,T+u*k),fill=INK,width=3); d.text((L-18,T+u*k),str(u),font=F(26),fill=SUB,anchor='rm')
x=L+X*k+60; y=T
def para(t,s=35,w='Medium',col=INK):
    global y
    fo=F(s,w)
    for ln in t.split('\n'):
        cur=''
        for wd in ln.split(' '):
            if d.textlength(cur+wd,fo)>PW: d.text((x,y),cur,font=fo,fill=col); y+=int(s*1.4); cur=''
            cur+=wd+' '
        d.text((x,y),cur,font=fo,fill=col); y+=int(s*1.4)
para('설계의 뼈대',48,'Bold'); y+=8
for t in ('① 남북 축: 환승센터 → 정문 광장 → 잔디마당 → 본관 → 호수가 한 직선(x 700)에 놓입니다.','② 동서 축: 미술관 회랑 → 본관 → 예술대학 → 예술 거리로 이어집니다.','③ 잔디마당 서쪽은 인문·도서관, 동쪽은 이공 (더 하이브 포함). 병원 옆에 의대·간호대·신약센터를 모았습니다.','④ 차는 바깥 고리 길로만 다니고, 잔디마당과 호숫가는 걷는 길입니다. 정문 축은 횡단보도 두 곳을 건넙니다.'): para(t); y+=8
y+=26; para('기존 건물 놓는 자리',48,'Bold'); para('부지 북서쪽 모서리에서 더할 값, 높이(y)는 같습니다.',30,col=SUB); y+=10
cw=(0,430,560,700,980)
for t,dx in zip(('건물','x','z','크기','높이'),cw): d.text((x+dx,y),t,font=F(30,'Bold'),fill=SUB)
y+=44; d.line((x,y,x+PW,y),fill=INK,width=3); y+=14
for q in OLD:
    v=INFO[q]; b=np.load(f'{sys.argv[5]}/{q}_blocks.npy',mmap_mode='r').shape if len(sys.argv)>5 else (v['w'],v['H'],v['d']); d.text((x,y),v['sub'],font=F(34,'Bold'),fill=INK); d.text((x,y+42),f'/function build_{q}',font=F(27),fill=SUB)
    for t,dx in ((f"+{v['pos'][0]}",cw[1]),(f"+{v['pos'][1]}",cw[2]),(f'{b[0]}×{b[2]}',cw[3]),(str(v['H']),cw[4])): d.text((x+dx,y),t,font=F(34),fill=INK)
    d.text((x+cw[3],y+42),f'1 m = {OLD[q][3]}블록',font=F(27),fill=SUB); y+=84; d.line((x,y,x+PW,y),fill=LINE,width=2); y+=12
y+=30; para('자리 목록 (가로×세로, 블록)',48,'Bold'); y+=8; y0=y; col=0; fo=F(28); ye=y
for i,(zn,cc,ks) in enumerate(ZONES):
    if i==4: ye=y; y=y0; col=1
    xx=x+col*(PW//2+10); d.rounded_rectangle((xx,y,xx+PW//2-20,y+44),8,fill=cc); d.text((xx+14,y+22),zn,font=F(30,'Bold'),fill='white',anchor='lm'); y+=54
    for q in sorted(ks,key=lambda q:INFO[q]['n']): v=INFO[q]; d.text((xx+50,y),str(v['n']),font=F(28,'Bold'),fill=cc,anchor='ra'); d.text((xx+64,y),v['name'],font=fo,fill=INK); d.text((xx+PW//2-24,y),f"{v['w']}×{v['d']}",font=F(25),fill=SUB,anchor='ra'); y+=40
    y+=16
y=max(y,ye)+24; para('짓는 순서',48,'Bold'); y+=6; para('1단계  호수·길·정문·잔디마당, 기존 6동\n2단계  본관과 잔디마당 양옆 (13~15, 18, 22, 26, 41, 42)\n3단계  예술 거리, 기숙사, 체육 시설\n4단계  의료·산학 지구, 환승센터'); print('text',y,'of',H); o.save(O+'plan.jpg',quality=88)
# ---- sheet 2: bird's eye
b=Image.open(P+'bird.png').convert('RGB'); s=1.5; full=int(Y*1.65); cut=int(Z*1.15+Y*1.65)+8-b.height; b=b.resize((int(b.width*s),int(b.height*s)),Image.LANCZOS); o=Image.new('RGB',(b.width+140,b.height+330),PAPER); o.paste(b,(70,250)); d=ImageDraw.Draw(o); head(d,'남쪽 하늘에서 본 캠퍼스','건물 6동만 서 있고, 색칠한 땅이 새 건물 자리입니다. 번호는 배치도와 같습니다.')
for q,v in INFO.items(): tag(d,70+v['cx']*2*s,250+(full-cut+v['cz']*1.15-v['H']*(1.0 if v['sub'] else 0))*s,v['n'],v['sub'] or ('' if v['w']<80 else v['name'].split(' (')[0]),'',COL[q],1.35 if v['sub'] else .8)
xx=70
for zn,cc,ks in ZONES: d.ellipse((xx,b.height+272,xx+32,b.height+304),fill=cc); d.text((xx+42,b.height+288),zn,font=F(34),fill=INK,anchor='lm'); xx+=int(d.textlength(zn,F(34)))+110
o.save(O+'bird.jpg',quality=88)
