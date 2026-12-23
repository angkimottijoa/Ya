"""PLATEAU building (mesh.json from tools/extract.py) -> Minecraft Bedrock blocks, 1 block = 1 m.

The LOD2 shell is voxelised, then a facade rule set decides each block:
curtain wall = mullion grid + vision glass + opaque spandrel row in front of every floor slab,
masonry = base block picked from the aerial photo colour with punched windows,
roofs / terraces = photo colour (green -> planted terrace), interior = floor slabs with lights.

usage: voxelize.py <extract_dir> <out_prefix> [--name hibiya]
"""
import sys, os, json, math, zipfile, uuid
import numpy as np, mapbox_earcut as earcut
from PIL import Image
from scipy import ndimage

SPACING=0.33; BAY=3; FLOOR=4
BLOCKS={  # name -> (states, preview rgb)
 'white_concrete':({},(207,213,214)), 'light_gray_concrete':({},(125,125,115)), 'gray_concrete':({},(55,58,62)),
 'smooth_stone':({},(160,160,160)), 'stone':({},(126,126,126)), 'polished_andesite':({},(132,135,134)),
 'iron_block':({},(220,220,220)), 'white_terracotta':({},(210,178,161)), 'light_gray_terracotta':({},(135,107,98)),
 'brown_terracotta':({},(77,51,36)), 'hardened_clay':({},(152,94,68)), 'brick_block':({},(150,97,83)),
 'light_blue_stained_glass':({},(96,140,180)), 'gray_stained_glass':({},(50,60,72)), 'light_gray_stained_glass':({},(165,172,178)),
 'white_stained_glass':({},(225,232,236)), 'cyan_stained_glass':({},(60,110,130)),
 'grass_block':({},(110,150,70)), 'moss_block':({},(89,110,45)), 'azalea_leaves':({'persistent_bit':True,'update_bit':False},(70,110,45)),
 'sea_lantern':({},(200,225,220)),
}
NAMES=list(BLOCKS); ID={n:i+1 for i,n in enumerate(NAMES)}      # 0 = empty
GLASS={ID[n] for n in NAMES if 'glass' in n}
def nearest(rgb, names):
    c=np.array([BLOCKS[n][1] for n in names],float); return names[int(((c-np.array(rgb)*255)**2).sum(1).argmin())]
MASONRY=['white_concrete','light_gray_concrete','smooth_stone','polished_andesite','white_terracotta','light_gray_terracotta','brown_terracotta','hardened_clay','brick_block','gray_concrete']
ROOFS=['white_concrete','light_gray_concrete','smooth_stone','stone','gray_concrete','polished_andesite']

def tri_poly(rings):
    pts=np.array([p for r in rings for p in r['pts']],float)
    o=np.array(rings[0]['pts']); nn=np.zeros(3)
    for i in range(len(o)):
        a,b=o[i],o[(i+1)%len(o)]; nn+=[(a[1]-b[1])*(a[2]+b[2]),(a[2]-b[2])*(a[0]+b[0]),(a[0]-b[0])*(a[1]+b[1])]
    ln=np.linalg.norm(nn)
    if ln<1e-9: return pts,np.zeros((0,3),int),nn
    nn/=ln; u=np.cross(nn,[0,0,1.0])
    if np.linalg.norm(u)<1e-6: u=np.array([1.0,0,0])
    u/=np.linalg.norm(u); v=np.cross(nn,u)
    ends=np.cumsum([len(r['pts']) for r in rings]).astype(np.uint32)
    return pts, earcut.triangulate_float64(np.stack([pts@u,pts@v],1),ends).reshape(-1,3), nn

def main():
    src,outp=sys.argv[1],sys.argv[2]; name=sys.argv[sys.argv.index('--name')+1] if '--name' in sys.argv else 'building'
    d=json.load(open(src+'/mesh.json')); b=d['buildings'][0]
    z0=min(p[2] for pl in b['polys'] for r in pl['rings'] for p in r['pts'])
    polys=[]; 
    for pl in b['polys']:
        if any(len(r['pts'])<3 for r in pl['rings']): continue
        pts,tris,nn=tri_poly(pl['rings'])
        uv=[q for r in pl['rings'] for q in (r.get('uv') or [[0,0]]*len(r['pts']))]
        if len(uv)!=len(pts): uv=[[0,0]]*len(pts)
        polys.append(dict(kind=pl['kind'],tex=pl.get('tex'),pts=pts,tris=tris,n=nn,uv=np.array(uv,float)))
    # --- rotate so the dominant facade direction lines up with the block grid
    s=c=0.0
    for p in polys:
        if p['kind']=='WallSurface' and abs(p['n'][2])<0.3 and len(p['tris']):
            a=sum(np.linalg.norm(np.cross(p['pts'][t[1]]-p['pts'][t[0]],p['pts'][t[2]]-p['pts'][t[0]]))/2 for t in p['tris'])
            th=math.atan2(p['n'][1],p['n'][0]); s+=a*math.sin(4*th); c+=a*math.cos(4*th)
    rot=-math.atan2(s,c)/4; cr,sr=math.cos(rot),math.sin(rot)
    R=np.array([[cr,-sr,0],[sr,cr,0],[0,0,1]])
    print('rotation deg',round(math.degrees(rot),2))
    imgs={}
    def img(t):
        if t not in imgs:
            p=src+'/tex/'+t; imgs[t]=np.asarray(Image.open(p).convert('RGB'),float)/255 if os.path.exists(p) else None
        return imgs[t]
    V=[];K=[];P=[];C=[]
    KIND={'Installation':1,'RoofSurface':2,'WallSurface':3,'GroundSurface':0}
    for pi,p in enumerate(polys):
        pts=(p['pts']-[0,0,z0])@R.T; p['nr']=R@p['n']
        mc=np.stack([pts[:,0],pts[:,2],-pts[:,1]],1)          # MC: x east, y up, z south
        im=img(p['tex']) if p['tex'] else None
        k=KIND.get(p['kind'],1)
        if k==0: mc[:,1]=0.5
        if p['kind']=='WallSurface' and abs(p['n'][2])>0.5: k=2      # sloped wall pieces behave like roof
        for t in p['tris']:
            A,B,Cc=mc[t]; n=int(max(np.linalg.norm(B-A),np.linalg.norm(Cc-A),np.linalg.norm(Cc-B))/SPACING)+2
            i,j=np.meshgrid(np.arange(n+1),np.arange(n+1)); m=(i+j)<=n; a=i[m]/n; bb=j[m]/n; w=1-a-bb
            q=np.outer(w,A)+np.outer(a,B)+np.outer(bb,Cc)
            if im is not None:
                uvq=np.outer(w,p['uv'][t[0]])+np.outer(a,p['uv'][t[1]])+np.outer(bb,p['uv'][t[2]])
                px=np.clip((uvq[:,0]*im.shape[1]).astype(int),0,im.shape[1]-1); py=np.clip(((1-uvq[:,1])*im.shape[0]).astype(int),0,im.shape[0]-1)
                col=im[py,px]
            else: col=np.full((len(q),3),-1.0)
            V.append(np.floor(q).astype(np.int32)); K.append(np.full(len(q),k,np.int8)); P.append(np.full(len(q),pi,np.int32)); C.append(col)
    V=np.concatenate(V);K=np.concatenate(K);P=np.concatenate(P);C=np.concatenate(C)
    V[:,1]=np.maximum(V[:,1],0); mn=V.min(0)-1; V-=mn; dims=V.max(0)+2
    print('dims (x,y,z)',dims,'samples',len(V))
    key=(V[:,0].astype(np.int64)*dims[1]+V[:,1])*dims[2]+V[:,2]
    order=np.lexsort((-K,key)); key=key[order];V=V[order];K=K[order];P=P[order];C=C[order]
    first=np.r_[True,key[1:]!=key[:-1]]; idx=np.flatnonzero(first); grp=np.cumsum(first)-1
    same=K==K[idx][grp]                                              # samples of the winning kind
    ok=same&(C[:,0]>=0); cnt=np.maximum(np.bincount(grp,ok),1)
    col=np.stack([np.bincount(grp,C[:,i]*ok)/cnt for i in range(3)],1); hascol=np.bincount(grp,ok)>0
    vx=V[idx]; vk=K[idx]; vp=P[idx]
    # --- per polygon facade family
    fam={}
    psum=np.zeros((len(polys),4))
    okc=C[:,0]>=0; np.add.at(psum,P[okc],np.c_[C[okc],np.ones(okc.sum())])
    zmax=np.zeros(len(polys)); np.maximum.at(zmax,P,V[:,1])
    for pi,p in enumerate(polys):
        if p['kind']!='WallSurface': continue
        if psum[pi,3]==0: fam[pi]=('masonry','light_gray_concrete'); continue
        r,g,bl=psum[pi,:3]/psum[pi,3]; lum=0.299*r+0.587*g+0.114*bl
        if zmax[pi]>60 or (bl>r+0.025 and lum<0.62): fam[pi]=('curtain',None)
        else: fam[pi]=('masonry',nearest((r,g,bl),MASONRY))
    grid=np.zeros(dims,np.uint8)
    rng=np.random.default_rng(7)
    h=(vx[:,0]*73856093 ^ vx[:,1]*19349663 ^ vx[:,2]*83492791)%1000/1000.0
    lum=0.299*col[:,0]+0.587*col[:,1]+0.114*col[:,2]
    green=hascol&(col[:,1]>col[:,0]*1.06)&(col[:,1]>col[:,2]*1.06)
    out=np.zeros(len(vx),np.uint8)
    H=float(vx[:,1].max()); FADE=float(sys.argv[sys.argv.index('--fade')+1]) if '--fade' in sys.argv else 0.55
    for i in range(len(vx)):
        x,y,z=vx[i]; k=vk[i]; p=polys[vp[i]]
        if k==3:
            f,base=fam[vp[i]]; ax=x if abs(p['nr'][1])>abs(p['nr'][0]) else z
            mull=(ax%BAY==0); row=y%FLOOR
            if green[i] and y<80: nm='moss_block' if h[i]<0.5 else 'azalea_leaves'
            elif f=='curtain':
                fd=min(1.0,max(0.0,(y/H-FADE)/(1.0-FADE)))            # 0 below the fade start, 1 at the top
                if mull: nm='white_concrete' if h[i]>=fd*1.15 else ('white_stained_glass' if h[i]>=fd*fd*0.9 else 'light_blue_stained_glass')
                elif row==0: nm='light_gray_stained_glass' if h[i]>=fd*0.8 else 'light_blue_stained_glass'                    # spandrel in front of the floor slab
                elif hascol[i] and lum[i]<0.2: nm='gray_stained_glass'        # deep-shadow / recessed glazing
                else: nm='light_blue_stained_glass' if h[i]>0.07 else 'white_stained_glass'   # a few drawn blinds
            else:
                win = (not mull) and row in (1,2) and y>1
                nm='gray_stained_glass' if win else base
        elif k==2:
            if k==0 or p['kind']=='GroundSurface': nm='smooth_stone'
            elif green[i]: nm='grass_block' if h[i]<0.7 else 'moss_block'
            else: nm=nearest(col[i],ROOFS) if hascol[i] else 'light_gray_concrete'
        elif k==0: nm='smooth_stone'
        else:
            nm=nearest(col[i],['light_gray_concrete','gray_concrete','smooth_stone','white_concrete','iron_block']) if hascol[i] else 'light_gray_concrete'
            if green[i]: nm='azalea_leaves'
        out[i]=ID[nm]
    grid[vx[:,0],vx[:,1],vx[:,2]]=out
    # planted terraces: shrubs on some grass blocks
    gx=vx[(out==ID['grass_block'])&(h>0.45)&(h<0.7)]
    for x,y,z in gx:
        if y+1<dims[1] and grid[x,y+1,z]==0: grid[x,y+1,z]=ID['azalea_leaves']
    # --- interior: floor slabs + lights
    shell=grid>0; lab,_=ndimage.label(~shell); ext=lab==lab[0,dims[1]-1,0]; inside=(~shell)&(~ext)
    print('shell',int(shell.sum()),'interior',int(inside.sum()))
    ys=np.arange(dims[1])[None,:,None]; xs=np.arange(dims[0])[:,None,None]; zs=np.arange(dims[2])[None,None,:]
    slab=inside&(ys%FLOOR==0)
    grid[slab]=ID['smooth_stone']; grid[slab&(xs%6==3)&(zs%6==3)]=ID['sea_lantern']
    np.save(outp+'_grid.npy',grid)
    write_pack(grid,outp,name)

def write_pack(grid,outp,name):
    from pynbt import NBTFile, TAG_Compound, TAG_Int, TAG_List, TAG_String, TAG_Byte
    ver=int(''.join('%02x'%int(p) for p in '1.21.70.03'.split('.')),16)
    def entry(n):
        st={k:(TAG_Byte(int(v)) if isinstance(v,bool) else TAG_String(v) if isinstance(v,str) else TAG_Int(v)) for k,v in BLOCKS[n][0].items()}
        return TAG_Compound({'name':TAG_String('minecraft:'+n),'states':TAG_Compound(st),'version':TAG_Int(ver)})
    X,Y,Z=grid.shape; cmds=[]; files={}
    for tx in range(0,X,64):
        for tz in range(0,Z,64):
            g=grid[tx:tx+64,:,tz:tz+64]
            if not g.any(): continue
            used=sorted(set(np.unique(g))-{0}); remap=np.full(256,-1,np.int32)
            for i,u in enumerate(used): remap[u]=i
            flat=remap[g].reshape(-1).tolist()                      # x outermost, then y, then z
            tag=TAG_Compound({'format_version':TAG_Int(1),'size':TAG_List(TAG_Int,[TAG_Int(v) for v in g.shape]),
                'structure_world_origin':TAG_List(TAG_Int,[TAG_Int(0)]*3),
                'structure':TAG_Compound({'block_indices':TAG_List(TAG_List,[TAG_List(TAG_Int,[TAG_Int(v) for v in flat]),TAG_List(TAG_Int,[TAG_Int(-1)]*len(flat))]),
                    'entities':TAG_List(TAG_Compound,[]),
                    'palette':TAG_Compound({'default':TAG_Compound({'block_palette':TAG_List(TAG_Compound,[entry(NAMES[u-1]) for u in used]),'block_position_data':TAG_Compound({})})})})})
            fn=f'{name}_{tx//64}_{tz//64}'; import io; bio=io.BytesIO(); NBTFile(value=tag,name='').save(bio,little_endian=True)
            files[fn]=bio.getvalue(); cmds.append(f'structure load {name}:{fn} ~{tx} ~ ~{tz}')
    os.makedirs(outp+'_structures',exist_ok=True)
    for fn,data in files.items(): open(f'{outp}_structures/{fn}.mcstructure','wb').write(data)
    man={'format_version':2,'header':{'name':f'{name} building','description':'Generated from PLATEAU open data, 1 block = 1 m','uuid':str(uuid.uuid4()),'version':[1,0,0],'min_engine_version':[1,21,0]},
         'modules':[{'type':'data','uuid':str(uuid.uuid4()),'version':[1,0,0]}]}
    with zipfile.ZipFile(outp+'.mcpack','w',zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('manifest.json',json.dumps(man,indent=1))
        for fn,data in files.items(): zf.writestr(f'structures/{name}/{fn}.mcstructure',data)
        zf.writestr(f'functions/build_{name}.mcfunction','\n'.join(cmds)+'\n')
    print('tiles',len(files),'size',grid.shape,'blocks',int((grid>0).sum()))
    for n in NAMES: 
        c=int((grid==ID[n]).sum())
        if c: print(f'  {n:28s}{c}')
if __name__=='__main__': main()
