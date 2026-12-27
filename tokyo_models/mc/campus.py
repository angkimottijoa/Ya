"""Master plan of a lakeside university campus: MoN Takanawa, The Hive, LASALLE, the Suzhou museum and Ng Teng Fong hospital exactly as they are in the pack,
and empty plots around them that say which building could go where. Roads, lake and covered walks that already belong to the models are joined up.
usage: campus.py <folder with the _blocks.npy> <out.npy>       x east, z south, origin = north-west corner of the site"""
import sys,math,numpy as np
from scipy import ndimage
import facade as f
from facade import ID,rnd,green
X,Y,Z=1400,136,1100; AX,PZ=700,273                                                                          # campus axis (x), lake promenade (z)
PLACE={'suzhou':(60,90),'hive':(914,387),'lasalle':(820,187),'mon':(430,740),'ntfgh':(960,732)}            # where to stand for each /function build_...
XX,ZZ=np.meshgrid(np.arange(X)+.5,np.arange(Z)+.5,indexing='ij'); LAWN=(642,372,758,640)
def line(P,w):
    """mask of a path of half width w"""
    o=np.zeros((X,Z),bool)
    for (a,b),(c,e) in zip(P,P[1:]):
        x0,x1,z0,z1=max(int(min(a,c)-w-1),0),int(max(a,c)+w+2),max(int(min(b,e)-w-1),0),int(max(b,e)+w+2); x,z=XX[x0:x1,z0:z1],ZZ[x0:x1,z0:z1]; v=(c-a,e-b); t=np.clip(((x-a)*v[0]+(z-b)*v[1])/(v[0]**2+v[1]**2+1e-9),0,1); o[x0:x1,z0:z1]|=np.hypot(x-a-t*v[0],z-b-t*v[1])<w
    return o
def bez(a,b,c,d,n=24): t=np.linspace(0,1,n)[:,None]; a,b,c,d=map(np.array,(a,b,c,d)); return [tuple(p) for p in (1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d]
PLOTS={'main':(42,'본관 (벽돌 기념회관 추천)',645,228,110,90),                                                                                                      # key -> number, name, x, z, width, depth
 'concert':(6,'콘서트홀',985,122,130,120),'theatre':(7,'극장·영상원',1140,128,110,90),'conserv':(8,'음악원',1275,122,85,95),'design':(9,'디자인·건축 스튜디오',985,262,150,64),'craft':(10,'조형 공방',1155,264,100,62),'amphi':(11,'야외극장',1272,238,96,82),'boat':(12,'보트하우스',795,118,72,38),
 'library':(13,'중앙도서관',505,385,112,112),'human':(14,'인문대학',505,517,112,88),'law':(15,'법과대학',505,624,112,74),'social':(16,'사회과학대학',395,597,95,96),'union':(17,'학생회관',382,452,104,122),'hall':(18,'대강당',785,385,104,104),'clock':(41,'시계탑',646,655,16,16),
 'eng':(19,'공과대학 실험동',1030,385,72,104),'robot':(20,'로봇·전자관',1128,388,110,98),'green':(21,'식물원 온실',1262,385,95,104),'science':(22,'자연과학대학',785,515,188,100),'chem':(23,'화학관',995,517,112,96),'life':(24,'생명과학관',1128,517,112,96),'lecture':(25,'대형 강의동',1262,517,95,96),
 'math':(26,'수학·물리관·천문대',785,632,112,70),'ai':(27,'AI·컴퓨터관',914,632,64,70),'env':(28,'환경대학',995,632,146,70),'mater':(29,'신소재·반도체관',1160,632,84,70),'energy':(30,'에너지센터',1262,632,95,70),
 'dorm1':(31,'기숙사 1관',45,397,112,84),'dorm2':(32,'기숙사 2관',196,452,96,82),'dorm3':(33,'타워 A',45,500,58,58),'dorm4':(34,'타워 B',112,500,56,56),'dining':(35,'학생식당',196,554,96,78),'dorm5':(36,'기숙사 3관',45,580,132,80),'dorm6':(37,'국제학사',196,650,136,62),
 'stadium':(38,'종합운동장',42,763,222,132),'gym':(39,'체육관',285,763,126,62),'swim':(40,'수영장',285,836,126,58),'admin':(57,'입학처·방문자센터',752,768,86,124),'medic':(43,'의과대학',856,766,96,126),'nurse':(44,'간호·약학대학',1278,766,86,126),
 'guest':(45,'컨벤션·게스트하우스',45,944,142,134),'incub':(46,'창업센터',208,944,112,60),'park':(47,'주차장',208,1024,112,56),'biz':(48,'경영대학',342,944,122,134),'rt1':(49,'연구동 1',486,946,92,62),'rt2':(50,'연구동 2',486,1018,92,62),'rt3':(51,'연구동 3',598,946,76,134),
 'hub':(52,'버스·트램 환승센터',742,940,190,50),'house':(53,'교직원 주택',742,1012,200,68),'rehab':(54,'재활·건강센터',990,1012,116,68),'pharma':(55,'신약개발센터',1126,1012,112,68),'bio':(56,'바이오벤처동',1258,1012,106,68)}
ZONES=[('문화·호숫가',(62,120,156),('suzhou','boat')),('예술',(150,84,132),('lasalle','concert','theatre','conserv','design','craft','amphi')),('인문·사회·도서관',(172,88,58),('library','human','law','social','union','clock')),('이공',(52,96,160),('hive','hall','eng','robot','green','science','chem','life','lecture','math','ai','env','mater','energy')),
 ('기숙사·식당',(186,134,40),('dorm1','dorm2','dorm3','dorm4','dining','dorm5','dorm6')),('본관·정문·체육',(78,122,62),('main','mon','admin','stadium','gym','swim')),('의료',(36,126,108),('ntfgh','medic','nurse','rehab','pharma','bio')),('산학·교통·주거',(92,98,110),('guest','incub','park','biz','rt1','rt2','rt3','hub','house'))]
COL={k:z[1] for z in ZONES for k in z[2]}
ROADS={'main':([(0,912),(960,912)],9.5),'main_e':([(1264,912),(1400,912)],9.5),'west':([(22,912)]+bez((22,362),(22,332),(30,316),(62,316)),6),'dorm':(bez((312,424),(345,520),(345,746),(432,746)),5),'middle':([(668,746),(700,746),(962,739.5)],4.5),
 'east':([(1262,739.5),(1382,739.5),(1382,912)],5),'arts':([(1382,740),(1382,352),(985,352)],5),'turn':([(985,352),(985.5,352)],13),'bus':([(968,955),(968,985),(1290,985),(1290,912)],5),'parking':([(197.5,912),(197.5,1014),(325,1014)],4)}
WALKS=[([(967,484),(967,502)],5),([(464,PZ),(832,PZ)],8),([(951,278),(970,252),(1268,252)],6),([(AX,340),(AX,900)],8),([(AX,921),(AX,1090)],8),([(480,362),(985,362)],5),([(372,502),(630,502)],4),([(770,502),(1368,502)],4),([(630,624),(500,614)],3),([(770,624),(1368,624)],4),([(388,715),(1368,715)],4),
 ([(634,362),(634,715)],5),([(766,362),(766,715)],5),([(900,362),(900,502)],4),([(984,502),(984,715)],4),([(1115,362),(1115,502)],4),([(1118,502),(1118,624)],3),([(1150,624),(1150,715)],3),([(1250,362),(1250,715)],4),([(494,440),(494,715)],4),([(1371,360),(1371,715)],3),
 ([(30,490),(172,490)],4),([(30,569),(190,569)],4),([(186,535),(186,738)],4),([(30,725),(350,725)],4),([(276,725),(276,898)],4),([(847,747),(847,900)],3),([(1270,747),(1270,900)],3),([(30,934),(940,934)],4),([(331,934),(331,1090)],4),([(475,934),(475,1090)],4),([(30,1088),(1370,1088)],4),([(588,934),(588,1088)],4),([(965,985),(965,1088)],4),([(1116,995),(1116,1088)],3),([(1248,995),(1248,1088)],3),([(985,1000),(1370,1000)],4),([(812,100),(812,362)],4),([(970,140),(970,362)],4),([(1130,130),(1130,252)],4),([(1262,130),(1262,340)],3),([(700,1001),(970,1001)],4)]
def compose(folder):
    G=np.zeros((X,Y,Z),np.uint8); g0=G[:,0]
    def lay(m,k): g0[m]=ID[k]
    lay(np.ones((X,Z),bool),'grass_block')
    B={n:np.load(f'{folder}/{n}_blocks.npy') for n in PLACE}; at=dict(PLACE)
    own=np.zeros((X,Z),np.uint8)
    for i,(n,(x,z)) in enumerate(at.items(),1):
        b=B[n]; assert x+b.shape[0]<=X and z+b.shape[2]<=Z and b.shape[1]<=Y,n; o=own[x:x+b.shape[0],z:z+b.shape[2]]; m=(b>0).any(1); assert not o[m].any(),n; o[m]=i
    for i,(k,(_,_,x,z,w,d)) in enumerate(PLOTS.items(),len(PLACE)+1): o=own[x:x+w,z:z+d]; assert not o.any(),k; o[:]=i
    lake=(ZZ<np.where(XX<490,92,88+7*np.sin(XX/43)))|(XX<62)&(ZZ<150-XX*.15)|(((XX-677)/98)**2+((ZZ-92)/118)**2<1)|(XX>475)&(XX<520)&(ZZ<266-(XX-475)*1.2)
    beach=ndimage.binary_dilation(lake,np.ones((3,3)),iterations=5)&~lake; lay(beach,'polished_andesite'); lay(ndimage.binary_dilation(lake,np.ones((3,3)))&~lake,'smooth_stone')
    walk=(np.hypot(XX-AX,ZZ-PZ)<74)|(XX>674)&(XX<746)&(ZZ>752)&(ZZ<900)|(XX>640)&(XX<760)&(ZZ>646)&(ZZ<715)
    for P,w in WALKS: walk|=line(P,w)
    lay(walk,'polished_andesite'); lay(walk&~ndimage.binary_erosion(walk,np.ones((3,3))),'smooth_stone'); lay((abs(XX-AX)<1.2)&(ZZ>340)&(ZZ<1090)|(abs(ZZ-PZ)<1.2)&(XX>464)&(XX<832),'polished_diorite')
    a,b,c,e=LAWN; L=(XX>a)&(XX<c)&(ZZ>b)&(ZZ<e); lay(L,'grass_block'); lay(L&(abs(XX-AX)<4)|L&(abs((ZZ-506)-(XX-AX)*.8)<2.2)|L&(abs((ZZ-506)+(XX-AX)*.8)<2.2),'polished_andesite'); d=np.hypot(XX-AX,ZZ-506); lay(d<27,'polished_diorite'); lay(d<21,'polished_andesite'); lay(d<14,'smooth_stone')
    lay(lake,'water'); lay(d<12,'water')
    for x in (807,829,851): lay((abs(XX-x)<2)&(ZZ>76)&(ZZ<120),'spruce_planks')                               # jetties of the boat house
    road=np.zeros((X,Z),bool)
    for P,w in ROADS.values(): road|=line(P,w)
    kerb=ndimage.binary_dilation(road,np.ones((3,3)),iterations=3)&~road; lay(kerb,'smooth_stone'); lay(road,'gray_concrete')
    for k,(P,w) in ROADS.items():
        if k!='turn': lay(line(P,.75)&(((XX+ZZ)//4).astype(int)%2==0),'white_concrete')
    lay(np.hypot(XX-985,ZZ-352)<5,'grass_block')
    for x0,x1,z0,z1 in ((690,710,736,756),(690,710,900,924),(490,498,736,740),(1246,1254,345,359),(1262,1278,732,747),(1372,1392,498,506)):
        m=np.zeros((X,Z),bool); m[x0:x1,z0:z1]=True; m&=road&(own==0); t=(ZZ if x0==1372 else XX).astype(int)%3==0; lay(m,'white_concrete'); lay(m&t,'gray_concrete')
    for i,k in enumerate(PLOTS,len(PLACE)+1): m=own==i; assert not road[m].any() and not lake[m].any(),k; lay(m,'grass_block'); lay(m&~ndimage.binary_erosion(m,np.ones((3,3)),iterations=2),'smooth_stone')
    def put(x,y,z,k):
        if 0<=x<X and 0<=z<Z and y<Y and G[x,y,z]==0 and own[x,z]==0: G[x,y,z]=ID[k]
    def tree(x,z,h,r):
        for i in range(1,h): put(x,i,z,'trunk')
        for a in range(-r,r+1):
            for b in range(-r,r+1):
                for c in range(-r+1,r+1):
                    if math.hypot(a,b,c*1.2)<r+.2-rnd(x+a,h+c,z+b)*.9: put(x+a,h+c,z+b,green(x+a,h+c,z+b))
    free=(g0==ID['grass_block'])&(own==0)&~L; N=5200; spots=[]
    for z in range(378,640,12): spots+=[(647,z),(753,z)]
    for z in range(650,900,14): spots+=[(680,z),(720,z)] if z>756 or z<712 else []
    for z in range(930,1086,14): spots+=[(684,z),(716,z)]
    for x in range(10,1390,15): spots+=[(x,895),(x,929)]
    for z in range(345,890,15): spots+=[(9,z),(35,z),(1394,z)]
    for x in range(985,1370,14): spots+=[(x,340),(x,371)]
    for i in range(N): spots.append((int(rnd(i,1,5)*X),int(rnd(i,7,9)*Z)))
    used=np.zeros((X,Z),bool); wood=np.sin(XX/41+1)+np.sin(ZZ/33)+np.sin((XX+ZZ)/57)
    for i,(x,z) in enumerate(spots):
        if not(3<x<X-4 and 3<z<Z-4) or own[x-3:x+4,z-3:z+4].any() or g0[x,z]==ID['water'] or road[x-2:x+3,z-2:z+3].any() or used[x-4:x+5,z-4:z+5].any(): continue
        if i>=len(spots)-N and (not free[x-1:x+2,z-1:z+2].all() or wood[x,z]<-.6): continue
        if g0[x,z]!=ID['grass_block']: g0[x-1:x+2,z-1:z+2]=ID['grass_block']
        used[x,z]=True; tree(x,z,6+int(rnd(i,3)*4),3+int(rnd(i,4)*2))
    for n,(x,z) in at.items():
        b=B[n]; v=G[x:x+b.shape[0],:b.shape[1],z:z+b.shape[2]]; v[b>0]=b[b>0]
    x,z=PLACE['suzhou']; v=G[x:x+420,0,z:z+340]; s=v==ID['smooth_stone']; e=np.zeros_like(s); e[0]=e[-1]=e[:,0]=True; w=ID['water']                  # the rim that holds the lake in when the museum stands alone
    n=np.zeros_like(s); n[1:-1]|=(v[2:]==w)|(v[:-2]==w); n[0]=v[1]==w; n[-1]=v[-2]==w; n[:,0]|=v[:,1]==w; v[s&e&n]=w; v[0,0]=v[-1,0]=w
    return G,own,list(PLACE)+list(PLOTS)
if __name__=='__main__':
    G,own,names=compose(sys.argv[1]); np.save(sys.argv[2],G); np.save(sys.argv[2].replace('.npy','_own.npy'),own); print(G.shape,int((G>0).sum()),'height',int(np.flatnonzero((G>0).any((0,2))).max())+1)
    K=np.array(['air']+f.KEYS); soft=np.isin(K,('air','fern','tuft','light','daisy','allium','carpet')); l,_=ndimage.label(np.isin(K[G[:,0]],('gray_concrete','white_concrete','black_concrete')),np.ones((3,3)))
    at={'main':(300,908),'west':(24,600),'mon north':(500,744),'middle':(850,744),'hospital north':(1100,739),'hospital west':(968,850),'east':(1380,800),'arts':(1200,350),'bus':(1100,983),'parking':(250,1012)}; r=np.argwhere((l>0)&(own==1)&(XX<250)&(XX>90)); at['suzhou']=tuple(r[len(r)//2]); print('roads',{k:int(l[a-3:a+4,b-3:b+4].max()) for k,(a,b) in at.items()})
    w=soft[G[:,1]]&soft[G[:,2]]&(G[:,0]>0)&(G[:,0]!=ID['water']); l,_=ndimage.label(w); s=l[AX,880]; c=np.bincount(own[l==s],minlength=len(names)+1); print('cells reached on foot from the gate',{n:int(c[i]) for i,n in enumerate(names,1) if n in PLACE},'plots not reached',[n for i,n in enumerate(names,1) if not c[i]])
