"""Overture Maps extracts ov_<type>.pkl (segment, infrastructure, land, land_use, building; lists of rows) in the current folder -> ov.json"""
import pickle,struct,math,json
LA,LO=35.65950,139.70055; KX=111320*math.cos(math.radians(LA))*1.00335; KY=110948
def wkb(b,o=0):
    e='<' if b[o] else '>'; t=struct.unpack_from(e+'I',b,o+1)[0]%1000; o+=5
    pt=lambda o:[(struct.unpack_from(e+'d',b,o)[0]-LO)*KX,(struct.unpack_from(e+'d',b,o+8)[0]-LA)*KY]
    if t==1: return [[pt(o)]],o+16
    n=struct.unpack_from(e+'I',b,o)[0]; o+=4
    if t==2: return [[pt(o+16*i) for i in range(n)]],o+16*n
    if t==3:
        r=[]
        for _ in range(n):
            k=struct.unpack_from(e+'I',b,o)[0]; o+=4; r.append([pt(o+16*i) for i in range(k)]); o+=16*k
        return r,o
    r=[]
    for _ in range(n): q,o=wkb(b,o); r+=q
    return r,o
out=[]
for t in ('segment','infrastructure','land','land_use','building'):
    for r in pickle.load(open(f'ov_{t}.pkl','rb')):
        g=wkb(r['geometry'])[0]; q=r.get('source_tags') or []
        out.append(dict(t=t,sub=r.get('subtype'),cls=r.get('class'),sc=r.get('subclass'),name=(r.get('names') or {}).get('primary'),h=r.get('height'),g=g,lv=str(r.get('level_rules') or r.get('level') or ''),fl=str(r.get('road_flags') or r.get('rail_flags') or ''),tags=dict(q) if q else {}))
json.dump(out,open('ov.json','w'),ensure_ascii=False)
