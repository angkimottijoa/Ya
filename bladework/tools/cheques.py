"""The cheques' pictures (arcania/add/bp/scripts/trade.js), 32x32, by worth: copper, silver, gold, black with a gold edge.   write(rp): the pictures and their names;   python3 tools/cheques.py <out.png>: all four, large"""
import json, os, sys
from PIL import Image
INKS = [  # dark line, side, paper shade, paper, paper light, band, band light, seal, seal light
    ("3a2014", "7a4a2c", "c79a6c", "e2bd90", "f3dab4", "9a5530", "c47a48", "8c2f22", "c4553c"),
    ("23282f", "5d6772", "aab4bd", "ccd4da", "e9eef1", "66737f", "93a1ad", "2f4a6b", "5479a3"),
    ("3d2808", "8a6118", "d2a743", "ecca70", "fae7a6", "a8741a", "d79e33", "8c2f22", "c4553c"),
    ("120f12", "8a6118", "2c262b", "3b3339", "544a50", "c8962e", "f0cd6a", "c8962e", "f7e3a0")]
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
def one(k):
    """a slip of thick paper lying aslant, a little curled at its far corner: each pixel is asked where on the slip it lies"""
    line, side, shade, paper, light, band, bandl, seal, seall = map(rgb, INKS[k]); im = Image.new("RGBA", (32, 32)); px = im.load(); W, H = 27, 13; words = rgb(INKS[k][5]) if k == 3 else line
    def face(x, y):
        u = (x - 2); v = y - (15 - u * .4)                     # u along the slip, v down it; it climbs to the right
        if u > 21: v += (u - 21) * .35                               # (the curl)
        return u, v
    for y in range(32):
        for x in range(32):
            u, v = face(x, y)
            if not (0 <= u <= W and 0 <= v < H + 3): continue
            if v >= H: px[x, y] = line if v >= H + 2 or u in (0, W) else side; continue      # (its thickness)
            edge = u in (0, W) or v < 1 or v >= H - 1; c = paper
            if edge: c = line
            elif u in (1, W - 1) or v < 2 or v >= H - 2: c = bandl if v < 2 else band
            elif v < 3 or u == 2: c = light
            elif v >= H - 3 or u >= W - 3: c = shade
            else:
                if 4 <= v < 5 and 5 <= u <= 13: c = words            # the sum, and the lines under it
                elif 5 <= v < 6 and 5 <= u <= 11: c = words
                elif 8 <= v < 9 and 5 <= u <= 14 and u % 5 != 4: c = shade if k != 3 else band
                d = ((u - 20) ** 2 + (v - 6.5) ** 2) ** .5           # the seal: a round of wax with a lit side
                if d < 4.4: c = line if d > 3.5 else seall if (u - 20) + (v - 6.5) < -1.6 else seal
                if d < 1.5 and k != 3: c = light
                if d < 1.5 and k == 3: c = line
            px[x, y] = c
    return im
def write(rp):
    d = os.path.join(rp, "textures/items/rpg"); os.makedirs(d, exist_ok=True); f = os.path.join(rp, "textures/item_texture.json"); w = json.load(open(f, encoding="utf-8"))
    for k in range(4): one(k).save(os.path.join(d, f"cheque_{k + 1}.png")); w["texture_data"][f"rpg_cheque_{k + 1}"] = {"textures": f"textures/items/rpg/cheque_{k + 1}"}
    json.dump(w, open(f, "w", encoding="utf-8"), indent=1, ensure_ascii=False); return 4
if __name__ == "__main__":
    im = Image.new("RGBA", (4 * 264, 264), (60, 56, 54, 255))
    for k in range(4): a = one(k).resize((256, 256), 0); im.paste(a, (k * 264 + 4, 4), a)
    im.save(sys.argv[1])
