"""Download the vanilla textures preview.py needs from Mojang's public bedrock-samples repository into a local folder.
They stay Mojang's property: keep the folder out of the repository. usage: fetch_textures.py <dir>"""
import json,re,sys,os,urllib.request,concurrent.futures as cf
import facade as f
R='https://raw.githubusercontent.com/Mojang/bedrock-samples/main/resource_pack/'
def rd(p): return urllib.request.urlopen(R+p,timeout=30).read()
js=lambda p: json.loads(re.sub(r'^\s*//.*$','',rd(p).decode('utf-8-sig'),flags=re.M))
OVER={'grass_block':'textures/blocks/grass_carried','sea_lantern':'textures/blocks/sea_lantern','iron_chain':'textures/blocks/chain1','short_grass':'textures/blocks/tallgrass'}
def main(out):
    os.makedirs(out,exist_ok=True); b,t=js('blocks.json'),js('textures/terrain_texture.json')['texture_data']
    def path(n):
        if n in OVER: return OVER[n]
        edge=n.endswith('_edge'); x=b.get(n[:-5] if edge else n,{}).get('textures')
        x=x['east'] if edge else (x.get('side') or x.get('north') or x.get('up')) if isinstance(x,dict) else x
        y=t[x]['textures']; y=y[0] if isinstance(y,list) else y; return y['path'] if isinstance(y,dict) else y
    def get(n):
        if any(os.path.exists(f'{out}/{n}.{e}') for e in ('png','tga')): return
        for e in ('png','tga'):
            try: d=rd(f'{path(n)}.{e}'); open(f'{out}/{n}.{e}','wb').write(d); return
            except Exception: pass
        print('no texture for',n)
    with cf.ThreadPoolExecutor(12) as ex: list(ex.map(get,sorted({v[0] for v in f.B.values()}|{v[0]+'_edge' for v in f.B.values() if v[2]=='pane'})))
if __name__=='__main__': main(sys.argv[1])
