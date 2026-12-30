"""Rule-based Minecraft (Bedrock) facades for the PLATEAU towers, 1 block = 1 m.

The wall is a few thin layers, each in one glass colour:
  r0 outside  uprights only (Hibiya: pale oak fences; Kabukicho: white posts that go on as poplar fences higher up)
  r1 middle   the outer glass with iron trapdoors as floor lines; panes of the same colour behind a fence, so it grows no arms;
              Kabukicho's window heads are mirrored pairs of upside-down stairs
  r2          the inner glass; runs of quartz (drawn blinds) and a few lamps stand here, so lighter windows come from behind the glass
  r3          solid dark backing, pale at the floors
Bays are counted in cells along the outline: one upright, two panes, also on curved and diagonal walls.

usage: facade.py hibiya|kabukicho|hikarie <grid.npy from voxelize.py> <out_prefix>     -> <out_prefix>_blocks.npy
       facade.py pack <out.mcpack> hibiya=<blocks.npy> kabukicho=<blocks.npy> hikarie=<blocks.npy> umeda=<blocks.npy>      (Hikarie's rules are in hikarie.py, Umeda's in umeda.py)
"""
import sys, math, os, json, zipfile, uuid, struct
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage import measure

# ---------------------------------------------------------------- palette
LEAF={'persistent_bit':True,'update_bit':False}
B={}   # key -> (block, states, shape, rgb)
def add(key,rgb,block=None,states=None,shape='cube'): B[key]=(block or key,states or {},shape,rgb)
for k,c in dict(white_concrete=(207,213,214),light_gray_concrete=(125,125,115),gray_concrete=(55,58,62),smooth_stone=(160,160,160),
    polished_andesite=(132,135,134),mud_bricks=(137,104,79),packed_mud=(142,107,80),white_terracotta=(210,178,161),
    grass_block=(110,150,70),moss_block=(89,110,45),sea_lantern=(200,225,220)).items(): add(k,c)
for k,c in dict(light_blue=(70,110,150),gray=(38,46,56),light_gray=(165,172,178),white=(232,238,242),cyan=(45,85,100),blue=(35,50,90)).items():
    add(k+'_glass',c,k+'_stained_glass',None,'glass')
for k in ('gray','light_gray','cyan','light_blue','blue'): add(k+'_pane',B[k+'_glass'][3],k+'_stained_glass_pane',None,'pane')   # behind a fence: fences reach out to glass blocks, not to panes
add('post',(223,224,221),'calcite_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
for i in range(4): add(f'arch{i}',(225,225,222),'smooth_quartz_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
add('plate_top',(205,204,203),'iron_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top')
add('teal_grate',(92,165,140),'waxed_oxidized_copper_grate',None,'glass'); add('teal',(82,150,130),'waxed_oxidized_copper'); add('teal_dark',(51,91,75),'dark_prismarine')
add('fence',(228,219,214),'pale_oak_fence',None,'fence')
for a in 'xyz': add('chain_'+a,(62,68,82),'iron_chain',{'pillar_axis':a},'chain_'+a)
add('poplar',(150,137,127),'poplar_fence',None,'fence'); add('snow',(249,254,254)); add('prism',(99,156,151),'prismarine'); add('poplar_planks',(150,137,127))
add('poplar_stone',(165,153,140),'stripped_poplar_wood',{'pillar_axis':'y'}); add('lamp',(250,245,206),'pearlescent_froglight',{'pillar_axis':'y'})     # a pale blind by day, a lit room at night
add('ribbed_quartz',(236,231,224),'quartz_pillar',{'pillar_axis':'y'}); add('rose',(215,145,149),'stripped_cherry_wood',{'pillar_axis':'y'}); add('black_concrete',(8,10,15))
add('plate',(205,204,203),'iron_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':False},'plate')      # 3/16 thick floor line
for k,c in dict(oak_leaves=(62,98,38),dark_oak_leaves=(48,78,30),mangrove_leaves=(84,122,46),cherry_leaves=(229,172,194)).items(): add(k,c,None,LEAF)
add('dripstone',(134,107,92),'dripstone_block'); add('quartz',(225,225,222),'smooth_quartz',{'pillar_axis':'y'}); add('mushroom_stem',(203,196,185),None,{'huge_mushroom_bits':15}); add('prismarine',(99,171,158),'prismarine_bricks'); add('polished_granite',(154,107,89))
add('post_gray',(136,136,137),'andesite_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
add('spruce_planks',(114,84,48)); add('polished_diorite',(192,193,194)); add('plate_dark',(66,43,21),'dark_oak_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top')
for k,c,b in (('tuft',(86,130,56),'short_grass'),('fern',(74,112,50),'fern'),('daisy',(225,226,215),'oxeye_daisy'),('allium',(160,110,195),'allium')): add(k,c,b,None,'sprig')
add('carpet',(233,236,236),'white_carpet',None,'carpet'); add('lantern',(250,205,130),'lantern',{'hanging':True},'lantern')
for i in range(4): add(f'chair{i}',(192,175,121),'birch_stairs',{'upside_down_bit':False,'weirdo_direction':i},f'stair{i}')
add('trunk',(100,76,45),'spruce_fence',None,'fence'); add('clear_pane',(205,225,228),'glass_pane',None,'pane')
add('leaves',(70,110,45),'azalea_leaves',LEAF); add('flowers',(120,110,80),'azalea_leaves_flowered',LEAF)
for k,c,b in (('black_glass',(25,25,25),'black_stained_glass'),): add(k,c,b,None,'glass')                                # Shibuya Hikarie
for k,c in dict(polished_tuff=(98,104,100),clay=(161,166,179),deepslate_tiles=(55,55,55),polished_deepslate=(72,73,73),smooth_basalt=(73,72,78),cyan_terracotta=(87,91,91),gray_terracotta=(58,42,36),bamboo_planks=(194,173,81)).items(): add(k,c)
add('clear_glass',(205,225,228),'glass',None,'glass'); add('white_pane',B['white_glass'][3],'white_stained_glass_pane',None,'pane'); add('warped_planks',(43,104,99)); add('stone',(126,126,126)); add('plate_poplar',(149,136,126),'poplar_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top'); add('light_blue_terracotta',(113,109,138)); add('mud',(60,57,61)); add('light_gray_wool',(142,142,135)); add('green_glass',(102,127,51),'green_stained_glass',None,'glass'); add('sandstone',(223,214,170),'smooth_sandstone'); add('powder',(77,81,85),'gray_concrete_powder'); add('ochre_lamp',(250,245,206),'ochre_froglight',{'pillar_axis':'y'}); add('light',(255,255,255),'light_block_15',None,'none')   # light: invisible, only brightens the rooms behind the glass
for i in range(4):                                                                    # Umeda Sky Building
    add(f'qst{i}',(225,225,222),'smooth_quartz_stairs',{'upside_down_bit':False,'weirdo_direction':i},f'stair{i}'); add(f'qst_gray{i}',(132,135,134),'polished_andesite_stairs',{'upside_down_bit':False,'weirdo_direction':i},f'stair{i}'); add(f'arch_gray{i}',(132,135,134),'polished_andesite_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
    add(f'qst_dark{i}',(72,73,73),'polished_deepslate_stairs',{'upside_down_bit':False,'weirdo_direction':i},f'stair{i}'); add(f'arch_dark{i}',(72,73,73),'polished_deepslate_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
add('post_dark',(72,73,73),'polished_deepslate_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
add('yellow_glass',(229,229,51),'yellow_stained_glass',None,'glass')
for k,c in dict(red_wool=(142,33,33),yellow_wool=(241,175,21),blue_wool=(45,47,143)).items(): add(k,c)
add('brown_terracotta',(77,51,35)); add('dark_fence',(66,43,21),'dark_oak_fence',None,'fence'); add('nether_fence',(44,21,26),'nether_brick_fence',None,'fence')                                                      # Tokyo Midtown Nihonbashi
add('black_pane',(25,25,25),'black_stained_glass_pane',None,'pane')                    # Shibuya Scramble Square
for _i,_d in enumerate('ewsn'): add('hatch_'+_d,(205,204,203),'iron_trapdoor',{'direction':_i,'open_bit':True,'upside_down_bit':False},'hatch_'+_d)   # open trapdoor: an upright perforated panel
add('lime',(94,169,24),'lime_concrete'); add('orange',(224,97,1),'orange_concrete')          # Nagoya Station: landing fields
for k,c,b in (('bricks',(150,97,83),'brick_block'),('light_blue_wool',(58,175,217),None),('magenta_wool',(189,68,179),None),('copper',(192,107,79),'waxed_copper'),('green_wool',(84,109,27),None),('cyan_wool',(21,137,145),None),('red_terracotta',(143,61,46),None)): add(k,c,b)          # Shibuya
for k,c in dict(birch_planks=(192,175,121),oak_planks=(162,130,78),acacia_planks=(168,90,50),dark_oak_planks=(66,43,20),jungle_planks=(160,115,80),pink_wool=(237,141,172),orange_wool=(240,118,19),lime_wool=(112,185,25),purple_wool=(121,42,172),white_wool=(233,236,236),brown_wool=(114,71,40),gray_wool=(62,68,71),stone_bricks=(122,121,122),diamond_block=(98,237,228),emerald_block=(42,203,87),purpur_block=(169,125,169),pink_terracotta=(161,78,78),orange_terracotta=(161,83,37),yellow_terracotta=(186,133,35),blue_terracotta=(74,59,91),light_gray_terracotta=(135,106,97),cobbled_deepslate=(77,77,80),packed_ice=(141,180,250),iron_block=(220,220,220)).items(): add(k,c)
add('plate_copper',(192,107,79),'waxed_copper_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':False},'plate')
add('water',(50,75,140),'water',{'liquid_depth':0},'glass')
add('plate_birch',(207,194,157),'birch_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top')     # MoN Takanawa: boards
for i in range(4): add(f'lip_birch{i}',(192,175,121),'birch_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}'); add(f'lip_sand{i}',(223,214,170),'smooth_sandstone_stairs',{'upside_down_bit':True,'weirdo_direction':i},f'ustair{i}')
for k,c,b in (('birch',(192,175,121),'birch_slab'),('sand',(223,214,170),'smooth_sandstone_slab'),('oak',(162,130,78),'oak_slab')):      # MoN Takanawa: the real boards are half a metre high
    for h in ('bottom','top'): add(f'half_{k}_{h}',c,b,{'minecraft:vertical_half':h},'slab_'+h)
add('plate_birch_low',(207,194,157),'birch_trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':False},'plate'); add('plate_oak',(150,120,72),'trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':True},'plate_top'); add('plate_oak_low',(150,120,72),'trapdoor',{'direction':0,'open_bit':False,'upside_down_bit':False},'plate')
add('birch_fence',(192,175,121),'birch_fence',None,'fence')
add('pale_planks',(228,217,216),'pale_oak_planks'); add('brown_pane',(102,76,51),'brown_stained_glass_pane',None,'pane'); add('spruce_log',(115,85,49),'stripped_spruce_wood',{'pillar_axis':'y'})      # The Hive: ribbed concrete, bronze screens
for k,c,b in (('pale',(228,217,216),'pale_oak_slab'),('poplar',(149,136,126),'poplar_slab')):
    for h in ('bottom','top'): add(f'half_{k}_{h}',c,b,{'minecraft:vertical_half':h},'slab_'+h)
add('calcite',(223,224,221))
SIDES=[''.join(d for i,d in enumerate('ensw') if n>>i&1) for n in range(1,16)]
for k,c,b in (('calcite',(223,224,221),'calcite_wall'),):           # The Hive: round drums. A wall fills about 0.7 of a block, an open trapdoor 0.2
    for d in SIDES: add(f'w_{k}_{d}',c,b,{f'wall_connection_type_{n}':'tall' if n[0] in d else 'none' for n in ('east','north','south','west')}|{'wall_post_bit':True},'nook_'+d)
for h in ('bottom','top'): add(f'half_quartz_{h}',(236,230,223),'smooth_quartz_slab',{'minecraft:vertical_half':h},'slab_'+h)      # LASALLE: the membrane roof
for h in ('bottom','top'): add(f'half_black_{h}',(53,49,57),'polished_blackstone_slab',{'minecraft:vertical_half':h},'slab_'+h)
add('half_spruce_top',(114,84,48),'spruce_slab',{'minecraft:vertical_half':'top'},'slab_top')      # Suzhou: soffits
for h in ('bottom','top'): add(f'half_stone_{h}',(158,158,158),'smooth_stone_slab',{'minecraft:vertical_half':h},'slab_'+h); add(f'half_dior_{h}',(192,193,194),'polished_diorite_slab',{'minecraft:vertical_half':h},'slab_'+h)
add('post_teal',(99,156,151),'prismarine_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')      # Ng Teng Fong: blades
add('teal_glass',(76,127,153),'cyan_stained_glass',None,'glass'); add('dark_green',(73,91,36),'green_concrete'); add('sand',(223,214,170),'smooth_sandstone')
add('diorite',(188,188,189)); add('cobble',(127,127,127),'cobblestone'); add('andesite',(136,136,137)); add('deepslate_bricks',(70,70,71))      # medical hall (Yokohama Port Opening Memorial Hall): brick, stone, slate, copper
add('post_dior',(188,188,189),'diorite_wall',{f'wall_connection_type_{d}':'none' for d in ('east','north','south','west')}|{'wall_post_bit':True},'post')
for i in range(4):
    for k,c,b,u in (('dst',(188,188,189),'diorite_stairs',False),('dar',(188,188,189),'diorite_stairs',True),('tst',(54,54,55),'deepslate_tile_stairs',False),('pst',(51,91,75),'dark_prismarine_stairs',False)): add(f'{k}{i}',c,b,{'upside_down_bit':u,'weirdo_direction':i},('ustair' if u else 'stair')+str(i))
for k,c,b in (('rdior',(188,188,189),'diorite_slab'),('tile',(54,54,55),'deepslate_tile_slab'),('dprism',(51,91,75),'dark_prismarine_slab')):
    for h in ('bottom','top'): add(f'half_{k}_{h}',c,b,{'minecraft:vertical_half':h},'slab_'+h)
add('half_cu_bottom',(79,153,126),'waxed_oxidized_cut_copper_slab',{'minecraft:vertical_half':'bottom'},'slab_bottom'); add('end_rod',(236,232,220),'end_rod',{'facing_direction':1},'rod')
for k,c,b in (('teal',(43,104,99),'warped_fence_gate'),('pink',(226,178,172),'cherry_fence_gate'),('dark',(66,43,20),'dark_oak_fence_gate')):
    for a_,d in (('x','south'),('z','east')): add(f'gate_{k}_{a_}',c,b,{'in_wall_bit':False,'minecraft:cardinal_direction':d,'open_bit':False},'gate_'+a_)
# ornaments of the medical hall. Block numbers are one byte (255 at most), so most of these take the places of keys no building uses.
_orn={'coral':((150,143,137),'dead_fire_coral',{},'sprig'),'rod_cu':((100,160,140),'waxed_oxidized_lightning_rod',{'facing_direction':1,'powered_bit':False},'finial')}
for _k,_d,_o in (('lever_s','south',False),('lever_low_s','south',True),('lever_w','west',False),('lever_e','east',False)): _orn[_k]=((120,104,82),'lever',{'lever_direction':_d,'open_bit':_o},('lever_low_' if _o else 'lever_')+_d[0])
for _i,_d in enumerate('ewsn'):
    if _d!='n': _orn['cuh_'+_d]=((79,153,126),'waxed_oxidized_copper_trapdoor',{'direction':_i,'open_bit':True,'upside_down_bit':False},'hatch_'+_d)
for _d,_f in (('s',3),('w',4)): _orn['knob_'+_d]=((126,126,126),'stone_button',{'button_pressed_bit':False,'facing_direction':_f},'knob_'+_d)
_free=['blue_pane','emerald_block','half_pale_bottom','cherry_leaves','pale_planks','plate_oak','teal_glass','ochre_lamp']; _swap=dict(zip(_free,_orn))
B={_swap.get(k,k):((_orn[_swap[k]][1],_orn[_swap[k]][2],_orn[_swap[k]][3],_orn[_swap[k]][0]) if k in _swap else v) for k,v in B.items()}
for _k in list(_orn)[len(_free):]: _c,_b,_s0,_sh=_orn[_k]; add(_k,_c,_b,_s0,_sh)
# NTU campus: red Chinese railings, upright timber fins, tropical leaves, bark
_ntu={'purpur_block':('red_fence',(117,54,48),'mangrove_fence',{},'fence'),'diamond_block':('red_concrete',(142,33,33),'red_concrete',{},'cube'),'packed_ice':('fin_x',(168,90,50),'acacia_trapdoor',{'direction':0,'open_bit':True,'upside_down_bit':False},'hatch_e'),
      'purple_wool':('fin_z',(168,90,50),'acacia_trapdoor',{'direction':2,'open_bit':True,'upside_down_bit':False},'hatch_s'),'pink_wool':('bark',(96,76,46),'oak_wood',{'pillar_axis':'y'},'cube'),'jungle_planks':('jungle_leaves',(74,128,34),'jungle_leaves',LEAF,'cube')}
B={(_ntu[k][0] if k in _ntu else k):((_ntu[k][2],_ntu[k][3],_ntu[k][4],_ntu[k][1]) if k in _ntu else v) for k,v in B.items()}
for _o,_n,_h in (('cuh_w','half_pdeep_bottom','bottom'),('w_calcite_ensw','half_pdeep_top','top')):                # two keys no building uses give their numbers to these slabs
    B={(_n if k==_o else k):((('polished_deepslate_slab',{'minecraft:vertical_half':_h},'slab_'+_h,(72,73,73))) if k==_o else v) for k,v in B.items()}
KEYS=list(B); ID={k:i+1 for i,k in enumerate(KEYS)}; assert len(KEYS)<256
# One layer, one colour: every glass plane of a tower uses a single colour. Lighter windows come from quartz behind the glass.
GH=os.environ.get('GH','light_blue,gray,gray_concrete').split(','); GK=os.environ.get('GK','cyan,gray,gray_concrete').split(',')      # outer glass, inner glass, backing
CROSS=ndimage.generate_binary_structure(2,1)

# ---------------------------------------------------------------- helpers
def rnd(*a):
    v=0
    for x,p in zip(a,(73856093,19349663,83492791,2654435)): v^=int(x)*p
    v=(v*1103515245+12345)&0x7fffffff; return ((v>>8)%1000)/1000
def biggest(m):
    l,n=ndimage.label(m); return l==(1+np.argmax(ndimage.sum(m,l,range(1,n+1)))) if n else m
class Wall:
    """Arc-length description of one footprint outline."""
    def __init__(s,mask,bay):
        s.mask=mask; inner=ndimage.binary_erosion(mask,CROSS); inner2=ndimage.binary_erosion(inner,CROSS)
        s.r0=mask&~inner; s.r1=inner&~inner2; in3=ndimage.binary_erosion(inner2,CROSS); in4=ndimage.binary_erosion(in3,CROSS); s.r2=inner2&~in3; s.r3=in3&~in4; s.core=in4
        c=max(measure.find_contours(np.pad(mask,2).astype(float),0.5),key=len)[:-1]-2
        n=len(c); c=ndimage.gaussian_filter1d(c,1.5,axis=0,mode='wrap')
        seg=np.linalg.norm(np.roll(c,-1,0)-c,axis=1); cum=np.r_[0,np.cumsum(seg)]; s.L=cum[-1]
        t=np.arange(0,s.L,0.25); cc=np.vstack([c,c[:1]]); s.pts=np.stack([np.interp(t,cum,cc[:,i]) for i in (0,1)],1)
        s.tree=cKDTree(s.pts); s.bay=bay; s.nb=round(s.L/bay); s.w=s.L/s.nb
        nrm=np.stack(np.gradient(-ndimage.gaussian_filter(np.pad(mask,8).astype(float),2.5)),-1)[8:-8,8:-8]; s.nrm=nrm
        s.cells=np.argwhere(s.r0); s.ctree=cKDTree(s.cells)
        s.fins={}
        for k in range(s.nb):
            p=s.pts[min(int(k*s.w/0.25),len(s.pts)-1)]; s.fins[tuple(s.cells[s.ctree.query(p)[1]])]=k
        s.fincells=np.array(list(s.fins)); s.ftree=cKDTree(s.fincells)
        s.info={}
        for ring in (s.r0,s.r1,s.r2,s.r3):
            for c in np.argwhere(ring):
                u=s.tree.query(c)[1]*0.25; k=int(u/s.w)%s.nb; s.info[tuple(c)]=(u,k,u/s.w-int(u/s.w))
        if bay==3:                                                            # count cells instead of metres, so every bay is one fin + two panes
            od=sorted(map(tuple,s.cells),key=lambda c:s.info[c][0]); N=len(od); s.nb=round(N/3); s.w=3; st=[round(i*N/s.nb) for i in range(s.nb+1)]
            pos={}
            for i in range(s.nb):
                for j in range(st[i],st[i+1]): pos[od[j]]=(i,(j-st[i])/(st[i+1]-st[i]))
            s.fins={od[st[i]]:i for i in range(s.nb)}; s.fincells=np.array(list(s.fins)); s.ftree=cKDTree(s.fincells)
            for c in s.info: s.info[c]=(s.info[c][0],)+pos[c if s.r0[c] else tuple(s.cells[s.ctree.query(c)[1]])]
        s.fin1={}; s.edge0=set(); s.edge1=set(); r1=np.argwhere(s.r1); t1=cKDTree(r1)                          # glass-plane cells right behind a fin
        for (x,z),k in s.fins.items():
            adj=[(x+a,z+b) for a,b in ((1,0),(-1,0),(0,1),(0,-1)) if 0<=x+a<mask.shape[0] and 0<=z+b<mask.shape[1] and s.r1[x+a,z+b]]
            for c in adj or [tuple(r1[t1.query((x,z))[1]])]: s.fin1[c]=k
            if not adj: s.edge0.add((x,z)); s.edge1.add(tuple(r1[t1.query((x,z))[1]]))      # upright on an outer corner: it moves back to the glass
    def axis(s,c):                     # direction in which the wall runs at this cell
        n=s.nrm[c]; return 'z' if abs(n[0])>abs(n[1]) else 'x'
    def arches(s):
        """arched window heads: in every bay the first and last pane cell carry an upside-down stair, full side against
        its own fin, so the two always mirror each other (^ shape). Bays without a clean pair on one straight line get none."""
        c1=sorted(map(tuple,np.argwhere(s.r1)),key=lambda c:s.info[c][0]); near={c:tuple(s.cells[s.ctree.query(c)[1]]) for c in c1}
        runs=[]; cur=[]
        i0=next(i for i,c in enumerate(c1) if c in s.fin1)
        for c in c1[i0+1:]+c1[:i0+1]:
            if c in s.fin1: runs.append(cur); cur=[]
            else: cur.append(c)
        def inward(c):                                                        # no clean pair possible: plain lip, full side to the building
            n=s.nrm[near[c]]; ax=0 if abs(n[0])>abs(n[1]) else 1
            return (('arch1','arch0') if ax==0 else ('arch3','arch2'))[int(n[ax]<0)]
        out={c:'quartz' for c in c1 if c in s.fin1}
        for q in runs:
            for c in q: out[c]=inward(c)
            if len(q)<2: continue
            a,b=q[0],q[-1]; d=(b[0]-a[0],b[1]-a[1])
            if abs(d[0])==abs(d[1]): continue                                 # pure diagonal
            ax=0 if abs(d[0])>abs(d[1]) else 1; pos=d[ax]>0
            lo,hi=(('arch1','arch0') if ax==0 else ('arch3','arch2'))          # full side to -x/-z and to +x/+z
            out[a],out[b]=(lo,hi) if pos else (hi,lo)
            for c in q[1:-1]: out[c]='plate_top'
        return out
def blind(k,f,down,p=.38,glow=0,mats=('quartz','quartz')):
    """what stands behind the glass, `down` rows below the ceiling: runs of 2 to 6 bays with blinds, two thirds of them drawn all the way"""
    if glow and down<3 and rnd(k//3,f,7)<glow: return 'lamp'
    n=2+int(rnd(f,9)*4); g=(k+int(rnd(f,3)*n))//n
    if rnd(g,f,11)>=p: return None
    return mats[int(rnd(g,f,13)<.3)] if rnd(g,f,5)<.67 or down==0 or down==1 and rnd(g,f,6)<.5 else None
class World:
    def __init__(s,shape): s.g=np.zeros(shape,np.uint8)
    def put(s,x,y,z,k,over=True):
        X,Y,Z=s.g.shape
        if 0<=x<X and 0<=y<Y and 0<=z<Z and (over or s.g[x,y,z]==0): s.g[x,y,z]=ID[k] if k else 0
    def slab(s,y,mask,lights=True):
        for x,z in np.argwhere(mask): s.put(x,y,z,'sea_lantern' if lights and x%7==3 and z%7==3 else 'smooth_stone',False)
def load(path):
    g=np.load(path); sh=g>0; lab,_=ndimage.label(~sh); F=~(lab==lab[0,-1,0]); F=np.pad(F,((3,3),(0,24),(3,3))); return F
def smooth_ring(w,vals,sigma):
    """circular gaussian smoothing of a per-r0-cell value along the wall"""
    n=len(w.pts); cell=np.array([w.ctree.query(p)[1] for p in w.pts]); a=ndimage.gaussian_filter1d(vals[cell].astype(float),sigma/0.25,mode='wrap')
    return lambda c: a[w.tree.query(c)[1]]
def rooftop(W,F,y0,mask,mat='light_gray_concrete'):
    """plant rooms etc. standing on a roof: louvred boxes"""
    for y in range(y0,F.shape[1]):
        m=F[:,y]&mask
        if not m.any(): break
        e=m&~ndimage.binary_erosion(m,CROSS); top=m&~F[:,min(y+1,F.shape[1]-1)]
        for x,z in np.argwhere(e|top): W.put(x,y,z,'polished_andesite' if (x+z)%3==0 and e[x,z] else mat,False)

# ---------------------------------------------------------------- planting
def noise(x,z,y=0): return math.sin(x*.31+y*.5)+math.sin(z*.37+1-y*.3)+math.sin((x+z)*.19+y)
def green(x,y,z):                                                              # species change in soft patches, not per block
    v=noise(x,z)*.2+rnd(x,z)*.6+rnd(x,y,z)*.3
    return 'dark_oak_leaves' if v<.12 else 'oak_leaves' if v<.42 else 'leaves' if v<.8 else 'mangrove_leaves'
def tree(W,x,y,z,h,kind=None):
    """slim multi-stem tree: thin trunk, loose crown"""
    for i in range(h): W.put(x,y+i,z,'trunk')
    if not kind:                                                             # terrace tree: loose crown three to four wide
        for a in range(-2,3):
            for b in range(-2,3):
                for c in range(-1,3):
                    d=math.sqrt(a*a+b*b+(1.1*(c-.4))**2); r=rnd(x+a,y+h+c,z+b)
                    if (a or b or c>=0) and d<1.15+.95*r: W.put(x+a,y+h+c,z+b,'leaves' if rnd(x+a,z+b,c)<.3 else green(x+a,y,z+b),False)
        return
    R=2
    for a in range(-R,R+1):
        for b in range(-R,R+1):
            for c in range(-1,R+1):
                d=math.sqrt(a*a+b*b+(c*.7)**2)
                if (a or b or c>=0) and d<=R+.1 and rnd(x+a,y+c,z+b)>d/(R+.2)*.5: W.put(x+a,y+h+c,z+b,kind,False)
def dome(W,x,y,z,big):
    """clipped azalea ball"""
    for a in range(-2,3):
        for b in range(-2,3):
            q=a*a+b*b
            if q<=(5 if big else 2): W.put(x+a,y,z+b,green(x+a,y,z+b),False)
            if q<=(2 if big else 0): W.put(x+a,y+1,z+b,green(x+a,y+1,z+b),False)
def garden(W,p,built,PT):
    """podium roof: azalea balls along the edge, a curved path, a lawn, timber deck along the glass"""
    roof=p.mask&~p.r0; dout=ndimage.distance_transform_edt(np.pad(p.mask,1))[1:-1,1:-1]; din=ndimage.distance_transform_edt(~built)
    for x,z in np.argwhere(roof&~built):
        d=dout[x,z]+1.6*math.sin((x-z)*.09); W.put(x,PT-1,z,'smooth_stone')
        g=rnd(x,z,8); W.put(x,PT,z,'spruce_planks' if din[x,z]<4 else 'smooth_stone' if 9.5<d<12.5 else 'moss_block' if d<=9.5 else 'grass_block')
    for i in range(0,roof.shape[0],4):
        for j in range(0,roof.shape[1],4):
            x=i+int(rnd(i,j,1)*2)+(j//4%2)*2; z=j+int(rnd(i,j,2)*2)
            if not(x<roof.shape[0] and z<roof.shape[1] and roof[x,z]) or din[x,z]<3.5: continue
            d=dout[x,z]+1.6*math.sin((x-z)*.09)
            if 3<=d<8.5 and rnd(i,j,4)<.88: dome(W,x,PT+1,z,rnd(i,j,3)<.6)
            elif d>13 and din[x,z]>4 and rnd(i,j,5)<.10: tree(W,x,PT+1,z,3,'oak_leaves')
    for x,z in np.argwhere(roof&~built):
        y=PT+1; g=rnd(x,z,8)
        if W.g[x,y,z]: continue
        k=KEYS[W.g[x,PT,z]-1]
        if k=='grass_block' and g<.16: W.put(x,y,z,'tuft' if g<.11 else 'daisy')
        elif k=='moss_block' and g<.30: W.put(x,y,z,'fern' if g<.2 else 'allium')
        elif k=='spruce_planks' and 1.5<din[x,z]<3 and x%5==2 and z%4==1: cafe(W,x,y,z)
def cafe(W,x,y,z):
    W.put(x,y,z,'trunk'); W.put(x,y+1,z,'carpet',False)
    if (x+z)%2: W.put(x+1,y,z,'chair0',False); W.put(x-1,y,z,'chair1',False)
    else: W.put(x,y,z+1,'chair2',False); W.put(x,y,z-1,'chair3',False)
def solid_ring(m):                                                             # 4-connected rim, so panes join up without gaps
    return m&~ndimage.binary_erosion(m,np.ones((3,3)))
def terrace(W,m,tower,up,y0,H,i,dout):
    """one planted storey, bottom to top: recessed glazing, a thin pale lip with low shrubs, a hanging green wall set one
    block back, a pale coping and an unbroken glass rail; behind it the planter with slim trees, a walk and cafe tables"""
    full=m|tower; T=ndimage.binary_dilation(tower,CROSS); e=[full]
    for _ in range(7): e.append(ndimage.binary_erosion(e[-1],CROSS))
    ring=[m&e[j]&~e[j+1] for j in range(7)]; rail=m&solid_ring(e[2])&~T
    nrm=np.stack(np.gradient(-ndimage.gaussian_filter(full.astype(float),2.5)),-1); y1=y0+H; G=H-3                   # G glazed rows
    for x,z in np.argwhere(m):
        n=nrm[x,z]; R=next((j for j in range(7) if ring[j][x,z]),9); g=rnd(x,z,i)
        cove=n[0]<0.03 and (n[1]<0.12 or n[0]<-0.03) or dout[x,z]>7 or i==0
        s_=z if abs(n[0])>abs(n[1]) else x; W.put(x,y0-1,z,'smooth_stone',False)
        for r in range(H):
            y=y0+r; b=None
            if cove:
                if R==0: b='plate_top' if r==G else green(x,y,z) if r==G+1 and g<.55 else None
                elif R==1: b='plate_top' if r==G else green(x,y,z) if r>G else None
                elif R==2: b='gray_concrete' if r==G else 'moss_block' if r>G else None
                elif R==3: b='gray_concrete' if r>=G else GH[0]+'_pane' if s_%4==0 else GH[0]+'_glass'
                elif r==G: b='lamp' if s_%9==4 and R==5 else 'light_gray_concrete'
                elif R==4 and r<G and s_%8==3: b='post_gray'
                elif R==6 and r<G: b='smooth_stone' if rnd(s_//6,i,4)<.5 else 'gray_concrete'
            else:                                                             # closed flank: ribbed grey metal
                if R==0: b='post_gray' if s_%2==0 else None
                elif R==1: b='smooth_stone'
                elif r==H-1: b='light_gray_concrete'
            if b: W.put(x,y,z,b)
        if up[x,z]: continue
        if not cove and R<2: W.put(x,y1,z,'carpet' if R==1 else None); continue
        if R==0: continue
        if R==1: W.put(x,y1,z,'carpet')
        elif rail[x,z]: W.put(x,y1-1,z,'moss_block'); W.put(x,y1,z,'clear_pane')
        elif R in(3,4) or R==2:
            q=rnd(x,z,i+3); W.put(x,y1-1,z,'grass_block' if g<.6 else 'moss_block')
            W.put(x,y1,z,green(x,y1,z) if q<.38 else 'fern' if q<.6 else 'tuft' if q<.82 else 'daisy' if q<.86 else None,False)
        else: W.put(x,y1-1,z,'spruce_planks' if R in(5,6) else 'grass_block' if noise(x,z,i)>.3 else 'smooth_stone')
    for x,z in np.argwhere(ring[3]&~up&~rail):                                # slim trees behind the rail
        if (3*x+5*z+i)%11==0 and not T[x,z]: W.put(x,y1,z,None); tree(W,x,y1,z,2+(x+z)%2)
    for x,z in np.argwhere(m&~np.any(ring,0)&~up):
        if T[x,z]: continue
        if x%6==1 and z%5==2 and rnd(x,z,i)<.5: cafe(W,x,y1,z)
        elif noise(x,z,i)>.4 and x%4==1 and z%4==1 and rnd(x,z,i)<.7: dome(W,x,y1,z,rnd(x,z)<.5)

# ---------------------------------------------------------------- Tokyo Midtown Hibiya
def hibiya(F):
    W=World(F.shape); FL=5; PT=31
    disc=lambda r: np.hypot(*np.indices((2*r+1,2*r+1))-r)<=r+.3
    T=biggest(F[:,120]); P=F[:,25]; top=int(np.max(np.flatnonzero((F&T[:,None,:]).sum((0,2))>1500)))
    T=biggest(ndimage.binary_opening(np.pad(ndimage.gaussian_filter(T.astype(float),2.)>.5,12),disc(9))[12:-12,12:-12])        # broad round corners, smooth folds
    w=Wall(T,3); X,Z=np.indices(T.shape); cx,cz=np.argwhere(T).mean(0)
    # crown: only the screen undulates - one storey high in the middle of each face, two at the rounded corners
    rad=np.hypot(w.cells[:,0]-cx,w.cells[:,1]-cz); cor=smooth_ring(w,((rad-rad.min())/(rad.max()-rad.min()))**1.3,4); roof=top-9
    crown=lambda c: roof+4+5.5*cor(c); DECK=roof+8
    south=lambda c: w.nrm[c][1]>abs(w.nrm[c][0])
    xs=[c[0] for c in map(tuple,w.cells) if south(c)]; x0,x1=min(xs),max(xs); L=x1-x0
    q1=x0+int(.335*L); rb=x0+int(.52*L); sl=x0+int(.745*L)                     # pale pier | ribbed strip | black slot with a second pier
    zw=[c[1] for c in map(tuple,w.cells) if w.nrm[c][0]<-abs(w.nrm[c][1])]; zm=(min(zw)+max(zw))//2                 # slot in the west face
    def zone(c):
        if south(c):
            d=c[0]
            return 'pier' if q1<=d<q1+3 or sl+2<=d<sl+4 else 'rib' if rb<=d<rb+6 else 'slot' if sl<=d<sl+2 else 'dark' if q1+3<=d<sl else ''
        return 'slot' if w.nrm[c][0]<-abs(w.nrm[c][1]) and c[1]==zm else ''
    zones={tuple(c):zone(tuple(c)) for c in w.cells}
    sw=min(map(tuple,w.cells),key=lambda c:c[0]-1.3*c[1]); LOB=(PT+1,PT+38)     # tall recess under the south-west corner
    def skin(w,use,recess):
        for c in map(tuple,np.argwhere(w.r0|w.r1|w.r2|w.r3)):
            x,z=c; u,k,fr=w.info[c]; out=w.r0[c]; mid1=w.r1[c]; back=w.r2[c]; near=c if out else tuple(w.cells[w.ctree.query(c)[1]])
            fin=near in w.fins if not mid1 else c in w.fin1; col=int(fr*w.w+1e-6)
            if recess:                                                        # smooth curtain wall: flush glass, fine grey mullions, one straight spandrel a floor
                for y in range(*LOB):
                    if not use(c,y): continue
                    r=y%FL; f=y//FL
                    if out: b='quartz' if r==0 else GH[0]+('_pane' if fin else '_glass')
                    elif mid1: b='light_gray_concrete' if r==0 else None
                    elif back: b='light_gray_concrete' if r==0 else blind(k,f,4-r,.34,.10) or GH[1]+'_glass'
                    else: b='light_gray_concrete'
                    if b: W.put(x,y,z,b)
                y=LOB[1]
                if use(c,y): W.put(x,y,z,'gray_concrete')
                continue
            zo=zones[near]; ct=int(round(crown(near)))
            for y in range(PT,max(ct+1,DECK)+1):
                if not use(c,y): continue
                r=y%FL; f=y//FL; b=None; gap=r in(4,0)
                if y>roof:                                                    # screen: fins end under one thin rail that follows the curve, a dark wall two blocks behind
                    if y==ct+1 and (out or mid1): b='plate'
                    elif out: b='fence' if fin and y<=ct else None
                    elif mid1: b=None                                         # open louvre: the fins stand free in front of the dark wall
                    elif back: b='gray_concrete' if y<=ct else None
                    else: b='smooth_stone' if y==DECK else 'gray_concrete' if y<DECK else None      # ring wall of the roof deck
                elif zo=='pier': b=('quartz' if gap else 'ribbed_quartz') if out else None
                elif zo=='slot': b='black_concrete' if back else None
                elif zo=='rib': b='mushroom_stem' if mid1 and x%2 else 'light_gray_concrete' if back else None      # fine louvre
                elif zo=='dark':                                              # strip of upright fins only, twice as dense, one block back
                    if mid1: b='fence' if x%2 else None
                    elif back: b=GH[0]+('_pane' if x%2 else '_glass')
                    elif not out: b='light_gray_concrete' if r==0 else blind(k,f,4-r,.2) or GH[2]
                elif out: b='fence' if fin else None
                elif mid1:
                    if gap: b='plate' if r==4 else 'plate_top'                 # two open rows between the storeys, an iron trapdoor line above and below
                    else: b=GH[0]+('_pane' if fin else '_glass')
                elif back:
                    if w.ctree.query(c)[0]>2.1: b=GH[2]                        # closes the outer corners, so no sky shows through them
                    elif gap: b='light_gray_glass'                             # pale glass in front of the grey at the back of the gap
                    else: b=blind(k,f,3-r) or GH[1]+'_glass'
                else: b='light_gray_concrete' if gap else GH[2]            # one plain grey behind the gap
                if b: W.put(x,y,z,b)
    we=np.array([np.argmax(T[:,z]) if T[:,z].any() else 999 for z in range(T.shape[1])]); se=np.array([T.shape[1]-1-np.argmax(T[x,::-1]) if T[x].any() else -999 for x in range(T.shape[0])])
    lx=q1+3-x0                                                                # opening: to the pale pier on the south face, a little way up the west face
    dx=np.clip((X-we[None,:])/lx,0,9); dz=np.clip((se[:,None]-Z)/22,0,9)
    lob=T&(dx**1.35+dz**1.35<1)&(X<q1+4)&(Z>sw[1]-25); lob=biggest(ndimage.binary_opening(np.pad(lob,3),CROSS,iterations=2)[3:-3,3:-3]); Tin=biggest(ndimage.binary_opening(T&~lob,np.ones((4,4)))); lob=T&~Tin      # no slivers of wall left on the rim
    wi=Wall(Tin,3); nearlob=ndimage.binary_dilation(lob,CROSS,iterations=5); inlob=lambda y: LOB[0]<=y<=LOB[1]
    skin(w,lambda c,y: not(nearlob[c] and inlob(y)) or (not lob[c] and not any(lob[min(c[0]+a,T.shape[0]-1),min(c[1]+b,T.shape[1]-1)] for a in(-1,0,1) for b in(-1,0,1)) and w.r0[c]),False)
    skin(wi,lambda c,y: nearlob[c] and inlob(y),True)
    if os.environ.get('DUMP'): np.savez(os.environ['DUMP'],T=T,lob=lob,Tin=Tin,near=nearlob)
    for y in range(PT,roof+1):
        if y%FL==0: W.slab(y,w.core&~(lob if inlob(y) else np.zeros_like(lob)),lights=False)
    # ---- roof: a broad flat deck all round, a sunken plant court in the middle
    for x,z in np.argwhere(w.core|w.r1|w.r2|w.r3): W.put(x,roof,z,'light_gray_concrete')
    E=ndimage.binary_erosion(T,CROSS,iterations=10); xx,zz=np.nonzero(E); bx=[xx.min(),xx.max(),zz.min(),zz.max()]           # largest upright rectangle: a clean court
    while not E[bx[0]:bx[1]+1,bx[2]:bx[3]+1].all():
        q=[(~E[bx[0],bx[2]:bx[3]+1]).mean(),(~E[bx[1],bx[2]:bx[3]+1]).mean(),(~E[bx[0]:bx[1]+1,bx[2]]).mean(),(~E[bx[0]:bx[1]+1,bx[3]]).mean()]; i=int(np.argmax(q)); bx[i]+=1 if i in(0,2) else -1
    ax,bx_,az,bz=bx; box=lambda q:(X>=ax-q)&(X<=bx_+q)&(Z>=az-q)&(Z<=bz+q); inner=box(0)
    for x,z in np.argwhere(w.core&~inner): W.put(x,DECK,z,'polished_andesite' if (box(5)&~box(4)|box(2)&~box(1))[x,z] else 'light_gray_concrete' if box(1)[x,z] else 'smooth_stone')
    for x,z in np.argwhere(box(1)&~inner):
        for y in range(roof+1,DECK): W.put(x,y,z,'light_gray_concrete' if (x+z)%5 else 'polished_andesite')
    def plant(x0,z0,lx,lz,h,mat='white_concrete',cap='smooth_stone'):
        for a in range(lx):
            for b in range(lz):
                e=a in(0,lx-1) or b in(0,lz-1)
                for y in range(roof+1,roof+1+h):
                    if inner[min(x0+a,T.shape[0]-1),min(z0+b,T.shape[1]-1)]: W.put(x0+a,y,z0+b,(mat if e else cap) if y==roof+h else 'gray_concrete' if e and mat!='quartz' and (a+b)%3==1 and y>roof+1 else mat)
    Lx,Lz=bx_-ax+1,bz-az+1; plant(ax+2,az+1,Lx-4,4,5,'white_concrete','gray_concrete')                          # long cooling-tower row on the north side
    plant(ax+int(.34*Lx),az+int(.38*Lz),int(.36*Lx),int(.32*Lz),6,'quartz','prismarine')                          # box with the teal floor
    for fx,fz,lx,lz,h in ((.04,.30,7,5,4),(.04,.55,5,7,3),(.17,.32,6,8,5),(.18,.70,8,4,3),(.42,.80,7,4,4),(.60,.78,5,5,3),(.76,.34,6,6,5),(.78,.62,8,5,4),(.90,.30,3,9,3),(.90,.72,4,4,2)):
        plant(ax+int(fx*Lx),az+int(fz*Lz),lx,lz,h,'white_concrete' if lx%2 else 'light_gray_concrete')
    # ---- soffit and the one big column
    for x,z in np.argwhere(lob):
        W.put(x,LOB[1]+1,z,'quartz' if w.r0[x,z] else 'lamp' if x%6==2 and z%6==2 and not w.r1[x,z] else 'polished_andesite' if x%3==0 else 'gray_concrete'); W.put(x,PT,z,'smooth_stone')
    pk=max((c for c in map(tuple,w.cells) if lob[c]),key=lambda c:cor(c)); q=w.nrm[pk]/np.hypot(*w.nrm[pk])
    px,pz=int(round(pk[0]-2.6*q[0])),int(round(pk[1]-2.6*q[1]))
    # ---- stone podium: piers three wide, groups of three tall windows between them, thin string courses, one wide metal portal at the south-west end
    p=Wall(P,8); zs=max(c[1] for c in map(tuple,p.cells)); st='mushroom_stem'
    for c in map(tuple,np.argwhere(p.r0|p.r1|p.r2|p.r3)):
        x,z=c; u,k,fr=p.info[c]; out=p.r0[c]; m1=p.r1[c]; m2=p.r2[c]; d=fr*p.w; pier=d<3.02; di=int(d); mull=di in(4,6)
        for y in range(1,PT+1):
            r=(y-14)%5; b=None
            if y>=PT-1: b=('smooth_stone' if y==PT-1 else 'plate') if out else 'smooth_stone' if y==PT-1 and m1 else None
            elif pier: b=st if out or m1 else GH[2] if p.r3[c] else None
            elif y<14:                                                        # arcade
                if m1: b='plate' if y==8 else None
                elif m2: b='smooth_stone' if y==1 else 'gray_pane' if mull else 'gray_glass'
                elif not out: b=blind(k*2,1,abs(12-y),.3) or GH[2]
            elif r==0: b='poplar_stone' if out or m1 else GH[2]
            elif m1: b='poplar_stone' if mull else None
            elif m2: b='gray_glass'
            elif not out: b=blind(k*3+di//2,y//5,4-r,.3) or GH[2]
            if b: W.put(x,y,z,b)
    for y in (1,8,14,19,24): W.slab(y,p.core,lights=False)
    for z in range(zs-27,zs-6):                                               # portal: thin frame, five blocks deep, white balcony, glass above it, dark entrance below
        x0_=int(np.argmax(P[:,z])); e=z in(zs-27,zs-7)
        for d in range(7):
            for y in range(1,14):
                if y==13 or e: b='polished_andesite' if d<6 else 'gray_concrete'
                elif d==5: b='quartz' if y in(7,8) else ('light_blue' if y>8 else 'gray')+('_pane' if (z-zs)%4==0 else '_glass')
                elif d==6: b='lamp' if y in(5,11) and (z-zs)%4==2 else 'gray_concrete'
                else: b='quartz' if y==7 and d>1 else 'clear_pane' if y==8 and d==2 else None
                W.put(x0_+d,y,z,b)
    for x,z in np.argwhere(p.mask&solid_ring(p.mask)): W.put(x,PT+1,z,'clear_pane')
    # ---- roof garden and four planted terraces that sweep into the recess
    A=ndimage.binary_dilation(T,CROSS,iterations=1); D=np.hypot(*np.indices((19,19))-9)<=9; pad=lambda m:np.pad(m,12); H=7
    lev=[]; dout=ndimage.distance_transform_edt(np.pad(P,1))[1:-1,1:-1]
    dT=ndimage.distance_transform_edt(~T); zj=min(c[1] for c in map(tuple,w.cells) if lob[c]); taper=np.clip((Z-zj)/14,0,1)              # the two lowest ones start at the left jamb and pass in front of the column
    for i,(y0,ys) in enumerate(((PT+1,34),(PT+8,43),(PT+15,51),(PT+22,58))):
        m=ndimage.binary_opening(F[:,ys],CROSS)&~A
        if m.sum()<150: continue
        if i<2: m|=P&~A&(dT<=(8.5,5)[i]*taper+.5)&(Z>=zj)&(X<px+40)
        m=(ndimage.binary_closing(pad(m|Tin),D)[12:-12,12:-12]&~Tin&(m|lob|~T))&(m|(lob&((X>px+4)|(i<2)))|ndimage.binary_dilation(m,CROSS,iterations=8))&P
        full=ndimage.gaussian_filter(pad(m|Tin).astype(float),2.2)[12:-12,12:-12]>.5; m=full&~Tin&P&(lob|~T)      # round off the survey's steps
        if lev: m&=lev[-1][1]|lob
        lev.append((y0,biggest(m)))
    garden(W,p,T&~lob|lev[0][1],PT)
    for i,(y0,m) in enumerate(lev): terrace(W,m,Tin,lev[i+1][1] if i+1<len(lev) else np.zeros_like(m),y0,H,i,dout)
    for a,b in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):                             # the one big column, a slim round shaft
        for y in range(LOB[0],LOB[1]+1): W.put(px+a,y,pz+b,'ribbed_quartz')
    g=W.g; f_=g==ID['fence']; f_[:,:PT+1]=False; cube=np.isin(g,[ID[k] for k in KEYS if B[k][2]=='cube' and not k.endswith('leaves')]); glas=np.isin(g,[ID[k] for k in KEYS if B[k][2]=='glass'])
    for ax_ in (0,2):                                                         # no fence may reach for a neighbour: glass beside it becomes a pane, a fence beside a wall goes
        for sg in (1,-1):
            g[f_&np.roll(cube,sg,ax_)]=0; t_=glas&np.roll(f_&(g==ID['fence']),sg,ax_)
            for k in ('gray','light_gray','cyan','light_blue','blue'): g[t_&(g==ID[k+'_glass'])]=ID[k+'_pane']
    return W.g

# ---------------------------------------------------------------- Tokyu Kabukicho Tower
def kabukicho(F):
    W=World(F.shape); FL=5; PT=29; SH=112
    T=biggest(ndimage.binary_opening(F[:,150],np.ones((7,7)))); A=biggest(F[:,50]); X,Z=np.indices(T.shape)
    A=ndimage.binary_closing(ndimage.binary_closing(np.pad(A,9),np.ones((1,13))),np.ones((9,1)))[9:-9,9:-9]                    # levels the survey's shallow dents, so the walls run straight
    strip=A&~ndimage.binary_opening(A,np.ones((19,19)))&(Z>np.argwhere(A)[:,1].max()-4)          # dark glass shaft on the south end
    disc=lambda q: np.hypot(*np.indices((2*q+1,2*q+1))-q)<=q+.3
    A=A|T; A=strip|biggest(ndimage.binary_opening(np.pad(A&~strip,9),disc(5))[9:-9,9:-9]); T0=T      # rounded corners
    T=biggest(ndimage.binary_opening(np.pad(T&(Z>=9)&(Z<=61),9),disc(4))[9:-9,9:-9])                 # the tower stands back, so the lower crown runs on in front of it, up to the glass shaft
    h=np.where(F[:,:125].any(1),124-np.argmax(F[:,:125][:,::-1],1),0); h=np.where(T0,0,h)
    a,t=Wall(A,3),Wall(T,3)                                                     # fin + two panes
    # crest of the lower volume follows the surveyed roof steps, swept into one line: low at the north-west corner with a
    # small peak a third along, a sweep up to a level plateau beside the glass shaft, a level lower crest east of it,
    # and a deep valley on the east face
    hv=ndimage.grey_dilation(h,size=(5,5)); v=np.array([hv[tuple(c)]*(not T0[tuple(c)]) or (90+13*(c[0]-10)/24 if c[1]<20 else 98) for c in a.cells]).astype(float); v=np.clip(v,87,107)
    for i,(x,z) in enumerate(a.cells):
        if x<16 and z>=46: v[i]=107
        if x>29 and z>56: v[i]=98
    lo0=smooth_ring(a,v,5); wk=min(map(tuple,a.cells),key=lambda c:(c[0]>20)*99+abs(c[1]-30)); uk=a.tree.query(wk)[1]*.25
    def lo(c):
        d=abs(a.tree.query(c)[1]*.25-uk); d=min(d,a.L-d); return lo0(c)+4.5*math.exp(-d/4)
    def bays(w,f):                                                             # one height per bay, the point sits over the fin
        by={k:f(c) for c,k in w.fins.items()}
        def g(near):
            u,k,fr=w.info[near]; return by[(k+(fr>.5))%w.nb],(k+(fr>.5))%w.nb
        return g
    cz=np.argwhere(T).mean(0); th=np.arctan2(t.cells[:,1]-cz[1],t.cells[:,0]-cz[0]); rad=np.hypot(*(t.cells-cz).T)
    a.heads,t.heads=a.arches(),t.arches(); UT=213
    # crest: one sharp main peak at the corner by the glass shaft, lower ones at the others, long shallow sweeps between them
    sx,sz=np.argwhere(strip).mean(0); cs=[max(map(tuple,t.cells),key=lambda c:a_*c[0]+b_*c[1]) for a_ in (-1,1) for b_ in (-1,1)]; cs.sort(key=lambda c:math.hypot(c[0]-sx,c[1]-sz))
    pk=[(t.tree.query(c)[1]*0.25,h_) for c,h_ in zip(cs,(13,11,9,9))]
    def crest_t(c):
        u=t.tree.query(c)[1]*0.25; q=0
        for v,h_ in pk: d=abs(u-v); d=min(d,t.L-d); q=max(q,h_*math.exp(-(d/11)**1.2))
        return UT+4+q+.6*math.sin(u*2*math.pi/t.L*5)
    # horizontal lines, spacing measured on the reference pictures: T = white band with arched heads, t = thin line.
    # They do not repeat evenly: 5-block storeys at the bottom, then 4; near the top the lines pair up 1 or 2 blocks apart.
    def lines(y,seq):
        out={}
        for gap,kind in seq: y+=gap; out[y]=kind
        return out
    LA=lines(PT,[(5,'t'),(5,'T'),(5,'T'),(5,'T')]+[(4,k) for k in 'tTTTtTTTtTTTtTTTt'])
    LT=lines(80,[(4,'t')]*6+[(4,k) for k in 'TTtTtTTTtTTtTtTT']+[(g_,'t') for g_ in (4,4,4,4,4,1,4,2,4,1,4,4,4,4)])
    def skin(w,c,bottom,crest,fb,f0,ends,back_top,roof,LN,ymax=999):
        """below f0: heavy posts, white bands and thin lines; above: thin poplar fences and thin lines only; then the white-to-teal crown"""
        x,z=c; u,k,fr=w.info[c]; out=w.r0[c]; back=w.r2[c]; deep=w.r3[c]; near=c if out else tuple(w.cells[w.ctree.query(c)[1]])
        fin=near in w.fins if not w.r1[c] else c in w.fin1; col=0 if fin else 1+int(fr*w.w>1.5)
        crest,kb=crest; top=int(round(crest))-(0 if fin else 2); fb=int(round(fb))+(not fin)                 # crown: every bay is one fin, the two cells beside it step in one row later and stop two rows lower
        fe=f0+ends[k%6]; f=0                                                    # staggered ends of the heavy posts
        gap_=any(strip[min(x+i,X.shape[0]-1),min(z+j,X.shape[1]-1)] for i in(-1,0,1) for j in(-1,0,1)); d0=0 if out else w.ctree.query(c)[0]
        for y in range(bottom,min(top+2,ymax)):
            ln=LN.get(y); f+=ln is not None; low=y<f0; b=None; t=(y-fb)/max(crest-fb,1)          # t: 0 at the crown's foot, 1 at its crest
            band=ln=='T' and low                                               # one row of mirrored stairs, nothing stacked on it
            down=next((j for j in range(5) if LN.get(y+1+j)),9)
            if gap_ and (w is a or y<=SH): b=None if out else (GK[0]+'_glass' if w.r1[c] else GK[2]) if y<fb else 'snow' if y<=crest-2 else None      # glazed joint beside the glass shaft
            elif out:                                                        # only the uprights stand proud of the glass
                if fin and y<=top: b='post' if y<fe else 'poplar' if y<fb else None           # white posts, then the frame goes on as thin grey-brown fences
            elif deep:
                if y>=fb: b='snow' if y<=crest-3 else None                    # flush inner face
                else: b='light_gray_concrete' if ln else GK[2]
            elif back:
                if y>=fb:
                    if y<=crest-3: b='snow'
                elif d0>2.1: b=GK[2]                                           # closes the outer corners, so no sky shows through them
                elif ln: b=GK[0]+'_glass'                                      # the outer colour again, so the line does not sit in a dark stripe
                else: b=blind(k,f,down,.13 if low else .30,.02,('light_gray_concrete','quartz')) or GK[1]+'_glass'
            elif y>=fb:
                if y<=top:                                                     # the front is one flat plane; only the top edge is jagged
                    n_=y-fb-(0 if fin else 1 if col==1 else 0)*(t>.2); H_=crest-fb        # opaque, one colour per height; the middle cell of a bay changes one row later, so the tones interlock
                    b='teal_dark' if y==fb and fin else 'prismarine' if n_<.15*H_ else 'prism' if n_<.33*H_ else 'white_concrete' if n_<.33*H_+1 else 'snow'
                elif fin: b='post'                                             # needle tip
            elif band: b=w.heads[c]
            elif ln: b='plate'                                               # thin line in the glass plane
            else: b=GK[0]+('_pane' if fin and y>=fe else '_glass')                    # a pane only behind the fences, or they would grow arms into the glass
            if b: W.put(x,y,z,b)
    ta,aa=bays(t,crest_t),bays(a,lambda c:lo(c)+2)
    for c in map(tuple,np.argwhere(t.r0|t.r1|t.r2|t.r3)):                               # upper tower
        near=c if t.r0[c] else tuple(t.cells[t.ctree.query(c)[1]]); ct=ta(near)
        low_=ct[0]-UT-4; skin(t,c,84,ct,UT-7+.62*low_,169+1.1*low_,(0,3,1,5,2,4),UT-4,UT-3,LT)
    for c in map(tuple,np.argwhere(a.r0|a.r1|a.r2|a.r3)):                               # lower volume
        near=c if a.r0[c] else tuple(a.cells[a.ctree.query(c)[1]])
        if strip[c]:
            if a.r3[c]: continue
            for y in range(1,SH+1):                                             # glass shaft: same glass over black, a fine grid, down to the street
                if a.r2[c]: b='gray_concrete'
                elif a.r0[c]: b='fence' if near in a.fins and c not in a.edge0 and y<SH and not any(A[min(c[0]+i,X.shape[0]-1),min(c[1]+j,X.shape[1]-1)] and not strip[min(c[0]+i,X.shape[0]-1),min(c[1]+j,X.shape[1]-1)] for i in(-1,0,1) for j in(-1,0,1)) else None
                else: b='quartz' if y==SH else 'post' if c in a.edge1 else 'plate' if y%4==0 else GK[0]+('_pane' if c in a.fin1 else '_glass')
                if b: W.put(c[0],y,c[1],b)
            continue
        cr=aa(near); skin(a,c,PT,cr,cr[0]-11,cr[0]-18,(1,0,2,0,1,3),cr[0]-8,999,LA)
    for x,z in np.argwhere(strip&~a.r0): W.put(x,SH,z,'quartz')
    for y in LA:
        if y<84: W.slab(y,a.core)
    for y in LT:
        if 84<y<UT-6: W.slab(y,t.core)
    # roofs
    for x,z in np.argwhere((a.core|a.r3)&~T&~strip):                            # lower roof stays below its own crest
        yy=int(aa(tuple(a.cells[a.ctree.query((x,z))[1]]))[0])-6
        for y in range(PT,yy+1):
            if y in LA or y==yy: W.put(x,y,z,'smooth_stone' if y<yy else 'light_gray_concrete',False)
    for x,z in np.argwhere(t.core): W.put(x,UT-3,z,'light_gray_concrete')
    Fr=F.copy(); Fr[:,UT+2:]=False                                             # plant stays hidden behind the crest
    rooftop(W,Fr,UT-2,ndimage.binary_erosion(T,CROSS,iterations=4))
    # ---- pink stone base: arches only on straight stretches of wall, each mirrored about its own axis; then an open band under the tower
    p=Wall(A,11); H0=PT-5; sc=np.argwhere(strip).mean(0); core4=p.core&~ndimage.binary_erosion(p.core,CROSS)
    for c in map(tuple,np.argwhere((p.r0|p.r1|p.r2|p.r3|core4)&~strip)):
        x,z=c; out=p.r0[c]
        for y in range(1,PT):
            if y<=H0: b=('rose' if y<=7 else 'white_terracotta') if out or p.r1[c] else 'white_terracotta' if y==H0 else GK[2]
            elif y==PT-1: b='plate_top' if out else 'smooth_stone'              # thin pale edge of the tower's floor
            elif out: b='clear_pane' if y==H0+1 else None
            elif p.r1[c]: b='post' if int(p.info[c][0])%7==0 else None          # slim columns in the open band
            elif p.r2[c]: b=None
            else: b=GK[0]+'_glass' if p.r3[c] else GK[2]
            if b: W.put(x,y,z,b)
    runs=[]
    for ax in (0,1):                                                           # straight stretches: cells of the outline that share x (ax 0) or z (ax 1)
        for v in range(A.shape[ax]):
            ln_=(p.r0&~strip)[v] if ax==0 else (p.r0&~strip)[:,v]; e=np.flatnonzero(np.diff(np.r_[0,ln_.astype(int),0]))
            for s0,s1 in zip(e[::2],e[1::2]):
                mid=(s0+s1)//2; sg=next((g for g in (1,-1) if (p.r1[v+g,mid] if ax==0 else p.r1[mid,v+g])),0)
                if s1-s0>=8 and sg: runs.append((ax,v,s0,s1,sg))
    if os.environ.get("DUMP"): print("runs",runs)
    for ax,v,s0,s1,sg in runs:
        L=s1-s0; west=ax==0 and sg==1; pier=2
        if west: ws=[14] if L>=20 else [4]*3 if L>=17 else [L-4]                # street front: one wide arch, three slim ones, one in between
        elif ax==1 and v>40: ws=[5,11] if L>=20 else [4,L-9] if L>=15 else [L-4]                      # south: slim one beside the shaft, then a wide one
        else: n=max(1,round((L-2)/9)); ws=[(L-4-2*(n-1))//n]*n
        spare=L-sum(ws)-pier*(len(ws)-1); q=s0+spare//2; far=[]
        for i,wd in enumerate(ws):
            m=q+wd/2; P0=(v,m) if ax==0 else (m,v); far.append((math.hypot(P0[0]-sc[0],P0[1]-sc[1]),i,q,wd)); q+=wd+2
        # glazed arches on the street front; the other sides and the arch beside the shaft are louvred
        for _,i,q,wd in far:
            hw=wd/2; shut=not west; mull=(lambda j:abs(j+.5-hw)%3==1.5 and 0<j<wd-1) if wd>9 else (lambda j:wd>4 and j in(1,wd-2))
            for j in range(wd):
                off=abs(j+.5-hw)/hw; top=H0-3-int(round((6 if wd<8 else 8)*(1-math.sqrt(1-off*off))))      # steep sides, flat crown
                for d in range(-3,4):
                    x,z=(v+sg*d,q+j) if ax==0 else (q+j,v+sg*d)
                    if d<0:
                        if wd>9 and not shut: W.put(x,7,z,'quartz')            # solid pale canopy over the big entrance arch
                        continue
                    for y in range(1,top+1):
                        if shut: b=None if d==0 else 'light_gray_concrete' if y%2 else 'smooth_stone'
                        elif d==0: b=None
                        elif d==1: b='quartz' if wd>9 and y==13 else 'poplar' if mull(j) and y<top else None     # white beam across the big arch, thin mullions
                        elif d==2: b='polished_andesite' if y==1 else GK[0]+('_pane' if mull(j) else '_glass')
                        else: b=GK[2]
                        W.put(x,y,z,b)
    for ax,v,s0,s1,sg in runs:                                                 # low glazed entrance hall in front of the three slim arches: brown deck, pale edge
        if ax==0 and sg==1 and 17<=s1-s0<20:
            for z in range(s0,s1):
                for y in range(1,7):
                    e=z in(s0,s1-1)
                    for x in range(v-4,v):
                        if y==6: b='quartz' if x==v-4 or e else 'spruce_planks'
                        elif x==v-4: b=None
                        elif x==v-3: b='gray_concrete' if e or (z-s0)%4==0 or y==1 else 'gray_glass'
                        else: b='gray_concrete' if e else 'lamp' if x==v-2 and y==5 and (z-s0)%4==2 else GK[2] if x==v-2 else None
                        W.put(x,y,z,b)
    return W.g

# ---------------------------------------------------------------- .mcstructure / .mcpack
def _s(t): b=t.encode(); return struct.pack('<H',len(b))+b
def _tag(tp,name): return bytes([tp])+_s(name)
def mcstructure(g):
    used=[u for u in np.unique(g) if u]; remap=np.full(256,-1,'<i4')
    for i,u in enumerate(used): remap[u]=i
    if not used: remap[0]=0
    flat=remap[g].tobytes(); n=g.size; ver=struct.unpack('>i',bytes((1,21,70,3)))[0]; I=lambda v:struct.pack('<i',v); E=b'\0'
    pal=b'' if used else _tag(8,'name')+_s('minecraft:air')+_tag(10,'states')+E+_tag(3,'version')+I(ver)+E
    for u in used:
        nm,st,_,_=B[KEYS[u-1]]; pal+=_tag(8,'name')+_s('minecraft:'+nm)+_tag(10,'states')
        for k,v in st.items(): pal+=_tag(1,k)+bytes([v]) if isinstance(v,bool) else _tag(8,k)+_s(v) if isinstance(v,str) else _tag(3,k)+I(v)
        pal+=E+_tag(3,'version')+I(ver)+E
    return (_tag(10,'')+_tag(3,'format_version')+I(1)+_tag(9,'size')+b'\3'+I(3)+b''.join(I(v) for v in g.shape)
        +_tag(9,'structure_world_origin')+b'\3'+I(3)+I(0)*3+_tag(10,'structure')
        +_tag(9,'block_indices')+b'\x09'+I(2)+b'\3'+I(n)+flat+b'\3'+I(n)+b'\xff'*(4*n)
        +_tag(9,'entities')+b'\x0a'+I(0)+_tag(10,'palette')+_tag(10,'default')+_tag(9,'block_palette')+b'\x0a'+I(max(len(used),1))+pal
        +_tag(10,'block_position_data')+E+E+E+E+E)
SITES=('ntu','keio','ku')        # whole campuses with their ground
VERSION=(1,26,0)            # raise with every pack that is handed out: the game only replaces an installed pack by a higher version
def humanities(zf,fn,at,mid,keio,ku,tk,tu,KX=32,KZ=231):
    """Keio and Korea University as one campus: the ground between them in strips that never lie over Keio, then both sites; as one function and in numbered pieces of 256 x 256"""
    X0,X1,Z0,Z1=KX,KX+keio.shape[0],KZ,KZ+keio.shape[2]; X,Y,Z=mid.shape; tiles=[]
    for a,b,c,d in ((0,X0,0,Z),(X0,X1,0,Z0),(X0,X1,Z1,Z),(X1,X,0,Z)):
        for x in range(a,b,64):
            for z in range(c,d,64):
                s=mid[x:min(x+64,b),:,z:min(z+64,d)]; h=np.flatnonzero(s.any((0,2)))
                if len(h): t=f'ground_{x}_{z}'; zf.writestr(f'structures/humanities/{t}.mcstructure',mcstructure(s[:,h[0]:h[-1]+1])); tiles.append((f'humanities:{t}',x,int(h[0]),z))
    tiles+=[('keio:'+t,KX+x,y,KZ+z) for t,x,y,z in tk]+[('ku:'+t,X+x,y,z) for t,x,y,z in tu]; W=X+ku.shape[0]; Y=max(Y,keio.shape[1],ku.shape[1])
    load=lambda T,x0,z0:[f'structure load "{t}" {at(x-x0)} {at(y)} {at(z-z0)}' for t,x,y,z in T]; zf.writestr('structures/humanities/air.mcstructure',mcstructure(np.zeros((64,Y,64),np.uint8)))
    fn('build_humanities',load(tiles,0,0)+['tp @s ~ ~30 ~']); fn('clear_humanities',[f'structure load "humanities:air" {at(x)} ~ {at(z)}' for x in range(0,W,64) for z in range(0,Z,64)])
    P=[(x,z) for x in range(0,W,256) for z in range(0,Z,256)]
    for i,(x,z) in enumerate(P):
        n=P[(i+1)%len(P)]; fn(f'build_humanities_{i+1}',load([t for t in tiles if x<=t[1]<x+256 and z<=t[3]<z+256],x,z)+[f'tp @s {at(n[0]-x)} ~ {at(n[1]-z)}'])
    print('humanities campus',W,Y,Z,'tiles',len(tiles),'pieces',len(P))
def write_pack(parts,outp):
    """one behaviour pack holding every building: /function build_<name> each, /function build_tokyo for all, side by side;
    clear_<name> / clear_tokyo empty the same boxes first, because a new version leaves blocks alone where it has none"""
    u=lambda s:str(uuid.uuid5(uuid.NAMESPACE_URL,'tokyo_models/tokyo_towers'+s)); v='.'.join(map(str,VERSION)); allb=[]; allc=[]; x0=0; sites={}; at=lambda n:f'~{n or ""}'
    man={'format_version':2,'header':{'name':f'Tokyo Towers v{v}','description':'Tokyo Midtown Hibiya + Tokyu Kabukicho Tower + Shibuya Hikarie + Umeda Sky Building (Osaka) + Shibuya Scramble Square, 1 block = 1 m, + Tokyo Midtown Nihonbashi, 252 blocks high, + Mode Gakuen Cocoon Tower. Based on PLATEAU open data (MLIT Japan) and OpenStreetMap + Nagoya Station (JR Central Towers, JR Gate Tower, JP Tower) + Shibuya scramble crossing: streets and bare building masses with Hikarie, Scramble Square and Stream in place + Shibuya Stream + Takanawa Gateway City (THE LINKPILLAR 1, MoN Takanawa) + Jewel Changi Airport with the control tower (Singapore) + Nippon Television Tower (Shiodome, Tokyo)','uuid':u('h'),'version':VERSION,'min_engine_version':[1,26,70]},
         'modules':[{'type':'data','uuid':u('m'),'version':VERSION}]}
    icon=os.path.join(os.path.dirname(os.path.abspath(__file__)),'pack_icon.png')
    with zipfile.ZipFile(outp,'w',zipfile.ZIP_DEFLATED) as zf:
        fn=lambda n,c: zf.writestr(f'functions/{n}.mcfunction','\n'.join(c)+'\n')
        zf.writestr('manifest.json',json.dumps(man,indent=1))
        if os.path.exists(icon): zf.write(icon,'pack_icon.png')
        ground=None
        for name,g in parts:
            if name=='mid': ground=g; continue
            X,Y,Z=g.shape; tiles=[]
            for tx in range(0,X,64):
                for tz in range(0,Z,64):
                    s=g[tx:tx+64,:,tz:tz+64]
                    if s.any():
                        t=f'part_{tx//64}_{tz//64}'; ty=0
                        if name in SITES: h=np.flatnonzero(s.any((0,2))); ty=int(h[0]); s=s[:,ty:h[-1]+1]        # a site is wide and mostly low: store only the height a tile needs
                        zf.writestr(f'structures/{name}/{t}.mcstructure',mcstructure(s)); tiles.append((t,tx,ty,tz))
            build=lambda o:[f'structure load "{name}:{t}" {at(o+tx)} {at(ty)} {at(tz)}' for t,tx,ty,tz in tiles]
            clear=lambda o:[f'fill {at(o+x)} {at(y)} {at(z)} {at(o+min(x+63,X-1))} {at(min(y+7,Y-1))} {at(min(z+63,Z-1))} air' for y in range((Y-1)//8*8,-1,-8) for x in range(0,X,64) for z in range(0,Z,64)]     # 32768 blocks a time, top down
            if name in SITES:                                                     # too wide to be loaded at once: the game queues tiles until their chunks load; the numbered functions do it piece by piece and walk the player on
                top=int(np.flatnonzero(g[0,:,0]).max())+2; zf.writestr(f'structures/{name}/air.mcstructure',mcstructure(np.zeros((64,Y,64),np.uint8)))
                fn('build_'+name,build(0)+[f'tp @s ~ {at(top)} ~']); fn('clear_'+name,[f'structure load "{name}:air" {at(x)} ~ {at(z)}' for x in range(0,X,64) for z in range(0,Z,64)])
                P=[(x,z) for x in range(0,X,256) for z in range(0,Z,256)]
                for i,(x,z) in enumerate(P):
                    n=P[(i+1)%len(P)]; fn(f'build_{name}_{i+1}',[f'structure load "{name}:{t}" {at(tx-x)} {at(ty)} {at(tz-z)}' for t,tx,ty,tz in tiles if x<=tx<x+256 and z<=tz<z+256]+[f'tp @s {at(n[0]-x)} ~ {at(n[1]-z)}'])
                sites[name]=(g,tiles,top)
                print(name,'size',g.shape,'tiles',len(tiles),'pieces',len(P)); continue
            fn('build_'+name,build(0)); (fn(f'build_{name}_y{320-Y}',[f'execute positioned ~ {320-Y} ~ run '+c for c in build(0)]) if Y>235 else None); fn('clear_'+name,clear(0)); allb+=build(x0); allc+=clear(x0); print(name,'size',g.shape,'tiles',len(tiles),'offset x',x0); x0+=X+16
        fn('build_tokyo',allb); fn('clear_tokyo',allc)
        if ground is not None: humanities(zf,fn,at,ground,sites['keio'][0],sites['ku'][0],sites['keio'][1],sites['ku'][1])
if __name__=='__main__':
    if sys.argv[1]=='pack': write_pack([(a.split('=')[0],np.load(a.split('=')[1])) for a in sys.argv[3:]],sys.argv[2])
    else:
        name,path,outp=sys.argv[1:4]
        if name=='umeda':
            sys.modules['facade']=sys.modules['__main__']; from umeda import umeda; g=umeda(path); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1][:,1:]
            np.save(outp+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='nagoya':
            sys.modules['facade']=sys.modules['__main__']; from nagoya import nagoya; g=nagoya(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='shibuya':
            sys.modules['facade']=sys.modules['__main__']; import shibuya; g=shibuya.shibuya(); np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='stream':
            sys.modules['facade']=sys.modules['__main__']; from stream import stream; g=stream(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='mon':
            sys.modules['facade']=sys.modules['__main__']; from mon import mon; g=mon(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='ntfgh':
            sys.modules['facade']=sys.modules['__main__']; from ntfgh import ntfgh; g=ntfgh(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='suzhou':
            sys.modules['facade']=sys.modules['__main__']; from suzhou import suzhou; g=suzhou(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='medhall':
            sys.modules['facade']=sys.modules['__main__']; from medhall import medhall; g=medhall(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='lasalle':
            sys.modules['facade']=sys.modules['__main__']; from lasalle import lasalle; g=lasalle(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='mid':
            sys.modules['facade']=sys.modules['__main__']; from mid import mid; g=mid(path); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='ku':
            sys.modules['facade']=sys.modules['__main__']; from ku import ku; g=ku(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='keio':
            sys.modules['facade']=sys.modules['__main__']; from keio import keio; g=keio(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name in('keioeast','keiooffice','keiospeech'):
            sys.modules['facade']=sys.modules['__main__']; import keio_halls as kh; g=getattr(kh,name[4:])()[0]; np.save(sys.argv[3]+'_blocks.npy',g); print(g.shape); sys.exit()
        if name=='keiolib':
            sys.modules['facade']=sys.modules['__main__']; from keio_library import library; g=library(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='ntu':
            sys.modules['facade']=sys.modules['__main__']; from ntu import ntu; g=ntu(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='dji':
            sys.modules['facade']=sys.modules['__main__']; from dji import dji; g=dji(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='ntv':
            sys.modules['facade']=sys.modules['__main__']; from ntv import ntv; g=ntv(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='jewel':
            sys.modules['facade']=sys.modules['__main__']; from jewel import jewel; g=jewel(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='hive':
            sys.modules['facade']=sys.modules['__main__']; from hive import hive; g=hive(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='takanawa':
            sys.modules['facade']=sys.modules['__main__']; from takanawa import takanawa; g=takanawa(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='modetower':
            sys.modules['facade']=sys.modules['__main__']; from modetower import modetower; g=modetower(sys.argv[2]); np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='scramble':
            sys.modules['facade']=sys.modules['__main__']; from scramble import scramble; g=scramble(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1]; np.save(sys.argv[3]+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        if name=='nihonbashi':
            sys.modules['facade']=sys.modules['__main__']; from nihonbashi import nihonbashi; g=nihonbashi(); g=g[:,:np.flatnonzero(g.any((0,2))).max()+1][:,1:]
            np.save(outp+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum())); sys.exit()
        F=load(path)
        if name=='hikarie': sys.modules['facade']=sys.modules['__main__']; from hikarie import hikarie
        g=globals()[name](F)
        ys=np.flatnonzero(g.any((0,2))); g=g[:,:ys.max()+1]; g=g[:,1:]
        np.save(outp+'_blocks.npy',g); print('size',g.shape,'blocks',int((g>0).sum()))
