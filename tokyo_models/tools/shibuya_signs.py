"""Lettering of the signs as bitmaps -> mc/shibuya_signs.json. Font: Fusion Pixel (SIL Open Font License), npm packages @fontsource/fusion-pixel-{8,10,12}px-proportional-jp
unpacked to <dir>/f8, f10, f12.      usage: shibuya_signs.py <dir> <out.json>"""
import sys,glob,re,json,numpy as np
from PIL import Image,ImageDraw,ImageFont
W={8:['書店','渋谷','カラオケ','龍角散','もんじゃ','薬','居酒屋','寿司','焼肉','本','酒','食堂','歌うなら','カフェ','ゲーム','ラーメン','時計','眼鏡','靴','歌','カ','ラ','オ','ケ','も','ん','じ','ゃ','く','す','り','居','屋','焼','肉','寿','司'],
   10:['渋谷','東京','カラオケ','寿司','薬'],12:['渋谷','シブヤ','109']}
out={}
for px,ws in W.items():
    fonts=[ImageFont.truetype(f,px) for f in glob.glob(f'{sys.argv[1]}/f{px}/files/*400-normal.woff')]
    def glyph(c):
        for f in fonts:
            if c in cov(f): im=Image.new('1',(px*2,px*2)); ImageDraw.Draw(im).text((0,0),c,1,font=f); a=np.asarray(im); return a[:, :max(int(round(f.getlength(c))),1)]
        raise KeyError(c)
    memo={}
    def cov(f):
        if f.path not in memo:
            from fontTools.ttLib import TTFont
            memo[f.path]={chr(k) for k in TTFont(f.path).getBestCmap()}
        return memo[f.path]
    for w in ws:
        a=np.concatenate([glyph(c) for c in w],1); r=np.where(a.any(1))[0]; q=np.where(a.any(0))[0]; a=a[r[0]:r[-1]+1,q[0]:q[-1]+1]; out[f'{w}@{px}']=[''.join('#' if v else '.' for v in l) for l in a]
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
for k in ('渋谷@12','龍角散@8','カラオケ@8'): print('\n'.join(out[k])); print()
