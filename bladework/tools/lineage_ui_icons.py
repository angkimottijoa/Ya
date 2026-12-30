"""Line Age's icons drawn again as one family, in the hand of the game's own items: 16 by 16 pixels, a dark line around, each thing in the colours of what it is made of, light from the upper left."""
import math, os
from PIL import Image, ImageDraw
Z, N = 16, 16                                             # pixels a unit while drawing; pixels of the finished picture
A, B = (240, 233, 219, 255), (240, 233, 219, 120)         # the shape; its quieter part
AMB, TEAL, ROSE, VIO, GREEN, BLUE = (226, 176, 98, 255), (112, 186, 182, 255), (214, 112, 96, 255), (168, 138, 222, 255), (134, 188, 132, 255), (118, 164, 220, 255)
IRON, WOOD, STONE = (208, 214, 220, 255), (142, 100, 60, 255), (128, 132, 140, 255)
KIND = {A: ((255, 250, 234), (228, 214, 184), (176, 158, 126)), B: ((166, 152, 132), (126, 112, 96), (88, 76, 66)), AMB: ((255, 224, 130), (232, 170, 62), (170, 104, 32)), TEAL: ((150, 226, 214), (74, 164, 160), (38, 104, 112)), ROSE: ((240, 120, 94), (190, 62, 48), (120, 32, 34)), VIO: ((222, 180, 255), (156, 104, 220), (96, 56, 150)), GREEN: ((160, 226, 120), (86, 164, 76), (44, 104, 52)), BLUE: ((150, 200, 250), (74, 128, 204), (40, 74, 136)),
    IRON: ((255, 255, 255), (198, 206, 214), (120, 130, 144)), WOOD: ((186, 136, 82), (136, 92, 52), (84, 54, 32)), STONE: ((170, 174, 182), (122, 128, 138), (76, 82, 94)), (214, 178, 240, 255): ((246, 220, 255), (206, 160, 246), (150, 100, 206)), (128, 94, 186, 255): ((170, 124, 226), (118, 78, 180), (72, 44, 122)), (214, 178, 240, 185): ((255, 244, 255), (232, 204, 252), (180, 140, 220)), (240, 233, 219, 60): ((120, 90, 60), (96, 68, 44), (66, 46, 30))}      # light, plain, dark of each stuff
class Pen:
    def __init__(s): s.im = Image.new("RGBA", (24 * Z,) * 2); s.d = ImageDraw.Draw(s.im)
    def poly(s, p, c=A): s.d.polygon([(x * Z, y * Z) for x, y in p], fill=c); return s
    def oval(s, x, y, r, c=A, ry=None): ry = ry or r; s.d.ellipse([(x - r) * Z, (y - ry) * Z, (x + r) * Z, (y + ry) * Z], fill=c); return s
    def box(s, x0, y0, x1, y1, r=0, c=A): s.d.rounded_rectangle([x0 * Z, y0 * Z, x1 * Z, y1 * Z], r * Z, fill=c); return s
    def line(s, p, w=2, c=A):
        s.d.line([(x * Z, y * Z) for x, y in p], fill=c, width=round(w * Z), joint="curve"); [s.oval(x, y, w / 2, c) for x, y in p]; return s
    def arc(s, x, y, r, a, b, w=2, c=A): s.d.arc([(x - r) * Z, (y - r) * Z, (x + r) * Z, (y + r) * Z], a, b, fill=c, width=round(w * Z)); [s.oval(x + (r - w / 2) * math.cos(math.radians(t)), y + (r - w / 2) * math.sin(math.radians(t)), w / 2, c) for t in (a, b)] if (b - a) % 360 else None; return s
    def turn(s, a): s.im = s.im.rotate(a, Image.BICUBIC); s.d = ImageDraw.Draw(s.im); return s
    def put(s, o): s.im.alpha_composite(o.im); return s
    def cut(s, o): m = o.im.getchannel("A").point(lambda v: 255 - v); a = s.im.getchannel("A"); from PIL import ImageChops; s.im.putalpha(ImageChops.multiply(a, m)); return s
O = (0, 0, 0, 255)
def sword(a, c=IRON): return Pen().poly([(10.2, 3.6), (12, .8), (13.8, 3.6), (13.8, 15.4), (10.2, 15.4)], c).box(7.4, 15, 16.6, 17.4, .4, AMB).box(10.9, 17.2, 13.1, 22.6, .5, WOOD).turn(a)
def shield(c=IRON): return Pen().poly([(12, 2), (20, 5), (20, 11.5), (18.6, 15.6), (15.8, 19.2), (12, 22), (8.2, 19.2), (5.4, 15.6), (4, 11.5), (4, 5)], c)
def crossed(c=IRON): return Pen().put(sword(45, c)).cut(Pen().line([(20.5, 3.5), (6, 18)], 4.4, O)).put(sword(-45, c))
def person(x=12, y=0, k=1, c=BLUE): return Pen().oval(x, 7.4 * k + y, 4.4 * k, A if c[3] == 255 and c != O else c).put(Pen().oval(x, 20.6 * k + y, 7.6 * k, c, 7.4 * k).cut(Pen().box(0, min(20.8 * k + y, 24), 24, 24, 0, O)))
def bow(c=WOOD): return Pen().arc(6.5, 12, 10, -78, 78, 2.8, c).line([(8.4, 2.6), (8.4, 21.4)], .9, B).line([(3, 12), (20, 12)], 1.6, A).poly([(23, 12), (18, 8.6), (18, 15.4)], IRON).turn(35)
def staff(c, orb): return Pen().line([(12, 11), (12, 22.6)], 2.2, WOOD).arc(12, 7, 6, 20, 160, 1.9, WOOD).oval(12, 6.2, 4, orb).turn(-28)
def axe(c=IRON): return Pen().line([(12, 3), (12, 22)], 2, WOOD).poly([(12.6, 4), (17, 2.6), (20.6, 5.6), (20.6, 11), (17, 13.6), (12.6, 11.6)], c).poly([(11.4, 5.4), (7.4, 6.8), (7.4, 9.2), (11.4, 10.4)], B).turn(-32)
def mace(c=IRON): p = Pen().line([(12, 11), (12, 22)], 2, WOOD).oval(12, 7, 4.6, c); [p.poly([(12 + 4 * math.cos(t - .36), 7 + 4 * math.sin(t - .36)), (12 + 6.4 * math.cos(t), 7 + 6.4 * math.sin(t)), (12 + 4 * math.cos(t + .36), 7 + 4 * math.sin(t + .36))], c) for t in [k * math.pi / 4 for k in range(8)]]; return p.turn(-32)
def spear(c=IRON): return Pen().line([(12, 9), (12, 22.4)], 1.9, WOOD).poly([(12, 1), (15.4, 7), (12, 11.2), (8.6, 7)], c).box(9.6, 11.4, 14.4, 12.8, .6, B).turn(-35)
def gem(c1, c2): return Pen().poly([(12, 2), (19.5, 8.4), (12, 22), (4.5, 8.4)], c2).poly([(12, 2), (15.8, 8.4), (12, 22), (8.2, 8.4)], c1).poly([(12, 2), (4.5, 8.4), (8.2, 8.4)], c1[:3] + (185,))
def cross(c=GREEN): return shield(c).cut(Pen().box(10.6, 6.4, 13.4, 16.6, .5, O).box(7, 9.6, 17, 12.4, .5, O))
def gear():
    p = Pen(); A = STONE
    for k in range(8): p.put(Pen().box(10.1, 1.6, 13.9, 7, 1.1, A).turn(k * 45))
    return p.oval(12, 12, 7.8, A).cut(Pen().oval(12, 12, 3.3, O))
def compass(): return Pen().oval(12, 12, 10.6, STONE).oval(12, 12, 8, A).cut(Pen().poly([(17.4, 6.6), (13.7, 13.7), (6.6, 17.4), (10.3, 10.3)], O)).put(Pen().poly([(17.4, 6.6), (13.7, 13.7), (10.3, 10.3)], ROSE))
def laurel():                                             # rank and renown: a medal on its ribbon, not a star
    return Pen().poly([(5.4, 1.4), (11, 1.4), (14, 9), (9.6, 11)], ROSE).poly([(18.6, 1.4), (13, 1.4), (10, 9), (14.4, 11)], ROSE).oval(12, 15.4, 7, AMB)
def chevrons(): return Pen().poly([(12, 3), (20, 10.4), (20, 14.4), (12, 7.2), (4, 14.4), (4, 10.4)], GREEN).poly([(12, 11), (20, 18.4), (20, 22), (12, 15), (4, 22), (4, 18.4)], GREEN)
def tiles(): return Pen().box(2.4, 2.4, 11, 11, 0, ROSE).box(13, 2.4, 21.6, 11, 0, AMB).box(2.4, 13, 11, 21.6, 0, GREEN).box(13, 13, 21.6, 21.6, 0, BLUE)
def bag(): return Pen().arc(12, 7.4, 4.8, 180, 360, 2.2, WOOD).box(3.6, 7, 20.4, 21.8, 3.2, WOOD).cut(Pen().box(4.2, 12.4, 19.8, 13.6, 0, O)).put(Pen().box(10, 11.2, 14, 15.4, 1, O)).cut(Pen().box(10, 11.2, 14, 15.4, 1, O)).put(Pen().box(11, 12.2, 13, 14.4, .5, AMB))
def scroll(c=A): return Pen().box(5.4, 2.4, 18.6, 21.6, 2, c).cut(Pen().line([(8.6, 7.4), (15.4, 7.4)], 1.4, O).line([(8.6, 11), (15.4, 11)], 1.4, O).line([(8.6, 14.6), (12.4, 14.6)], 1.4, O))
def flag(c=A): return Pen().poly([(5.6, 2), (18.4, 2), (18.4, 22), (12, 17.4), (5.6, 22)], c).cut(Pen().line([(8.9, 9.6), (11.2, 12), (15.4, 7.2)], 1.7, O))
def chat(two=False):
    p = Pen()
    if two: p.box(8.6, 2.8, 22, 13, 2.8, B)
    q = Pen().box(2.4, 7.4 if two else 3.4, 17 if two else 21.6, 18 if two else 17.2, 3); q.poly([(6, 16.6), (6, 22), (11.6, 16.8)]); (p.cut(Pen().box(1.6, 6.6, 17.8, 18.8, 3.4, O)) if two else p).put(q)
    return p.cut(Pen().oval(7.4, 10.3, 1.25, O).oval(12, 10.3, 1.25, O).oval(16.6, 10.3, 1.25, O)) if not two else p
def house(): return Pen().box(4.8, 9, 19.2, 21.6, 0, WOOD).poly([(12, 1.6), (22.6, 11.6), (1.4, 11.6)], ROSE).cut(Pen().box(9.9, 14, 14.1, 21.2, .8, O))
def castle(): return Pen().poly([(3, 6), (6, 6), (6, 8.4), (8.6, 8.4), (8.6, 3), (10.8, 3), (10.8, 5), (13.2, 5), (13.2, 3), (15.4, 3), (15.4, 8.4), (18, 8.4), (18, 6), (21, 6), (21, 21), (3, 21)], STONE).cut(Pen().box(9.8, 14.4, 14.2, 21.2, 0, O).oval(12, 14.4, 2.2, O))
def shop(): p = Pen().box(4.4, 9, 19.6, 21, 0, WOOD).cut(Pen().box(7, 14, 11, 21.2, .4, O).box(13, 13.8, 17.2, 17.6, .4, O)); [p.put(Pen().poly([(2 + 4 * k + (1.2 if k == 0 else 0), 3), (6 + 4 * k - (1.2 if k == 4 else 0), 3), (6 + 4 * k, 9.4), (2 + 4 * k, 9.4)], ROSE if k % 2 == 0 else A).oval(4 + 4 * k, 9.4, 2, ROSE if k % 2 == 0 else A)) for k in range(5)]; return p
def folded(): return Pen().poly([(2, 5), (8.4, 2.8), (8.4, 19), (2, 21.2)]).poly([(8.4, 2.8), (15.6, 5), (15.6, 21.2), (8.4, 19)], B).poly([(15.6, 5), (22, 2.8), (22, 19), (15.6, 21.2)]).put(Pen().oval(12.4, 9, 3.6, ROSE).poly([(9.6, 10.6), (15.2, 10.6), (12.4, 16.6)], ROSE))
def loop(): return Pen().arc(12, 12, 9.2, 200, 335, 2.8, TEAL).poly([(22.6, 4), (22, 12), (15.2, 8.2)], TEAL).arc(12, 12, 9.2, 20, 155, 2.8, TEAL).poly([(1.4, 20), (2, 12), (8.8, 15.8)], TEAL)
def sun(): p = Pen().oval(12, 12, 5.2, AMB); [p.put(Pen().line([(12, 2.2), (12, 4.6)], 2.1, AMB).turn(k * 45)) for k in range(8)]; return p
def bolt(): return Pen().poly([(13.8, 1.6), (4.6, 13.6), (10.6, 13.6), (9.4, 22.4), (19.4, 9.8), (13, 9.8)], AMB)
def leaf(): return Pen().line([(12, 22), (12, 12)], 2, GREEN).poly([(12, 13), (4.4, 11.4), (3, 4.8), (9.6, 6.2)], GREEN).poly([(12, 12), (13.6, 5.2), (21, 3), (19.4, 10)], GREEN)
def lock(): return Pen().arc(12, 8.6, 5.6, 180, 360, 2.2, B).box(6.4, 8.4, 8.6, 12, 0, B).box(15.4, 8.4, 17.6, 12, 0, B).box(4.4, 10.8, 19.6, 21.6, 1.6, STONE).cut(Pen().oval(12, 15.2, 1.6, O).box(11.2, 15.4, 12.8, 18.6, .6, O))
def coin(): return Pen().oval(12, 12, 10, AMB).cut(Pen().poly([(12, 7.4), (15.4, 12), (12, 16.6), (8.6, 12)], O))
def meal(): return Pen().oval(12, 12.6, 7.6, ROSE, 2.6).poly([(3, 13), (21, 13), (19.6, 17.4), (16, 20.8), (8, 20.8), (4.4, 17.4)], WOOD).line([(8.4, 10), (8.4, 7), (9.6, 5), (9.6, 3)], 1.7, A).line([(14.4, 10), (14.4, 7), (15.6, 5), (15.6, 3)], 1.7, A)
def spark(c): return Pen().poly([(12, 1.6), (18.4, 12), (12, 22.4), (5.6, 12)], c).cut(Pen().poly([(12, 6.6), (15.3, 12), (12, 17.4), (8.7, 12)], O)).put(Pen().poly([(12, 8.6), (14, 12), (12, 15.4), (10, 12)], A))
def crew(): return Pen().put(person(5.4, 5, .74, GREEN)).put(person(18.6, 5, .74, ROSE)).cut(person(12, 1.2, 1.12, O)).put(person(12, 2, 1))
def wrench(): return Pen().line([(12, 9), (12, 20)], 3.6, IRON).oval(12, 6.4, 5.4, IRON).cut(Pen().box(10, 0, 14, 6.6, .4, O)).turn(-40)
def chest(): return Pen().box(2.4, 4, 21.6, 21, 1, WOOD).cut(Pen().box(2.4, 10.6, 21.6, 12, 0, O)).put(Pen().box(10, 9.4, 14, 14.6, .4, IRON))
def ore(): return Pen().poly([(6.6, 9), (11, 2), (15, 9.8), (12.8, 21.6), (7.2, 21.6)], TEAL).poly([(15.4, 11.4), (18.6, 8), (21, 13), (19.4, 21.6), (14, 21.6)], BLUE).poly([(5.4, 13), (3, 16), (3.6, 21), (6.4, 21.6)], BLUE)
def plus(): return Pen().line([(12, 4.4), (12, 19.6)], 4, GREEN).line([(4.4, 12), (19.6, 12)], 4, GREEN)
def tick(): return Pen().oval(12, 12, 10, GREEN).cut(Pen().line([(7.4, 12.4), (10.6, 15.6), (16.8, 8.8)], 2.1, O))
SET = {"admin": wrench, "all": tiles, "archer": bow, "armor": shield, "axe": axe, "back": lambda: Pen().line([(14.6, 5), (7.8, 12), (14.6, 19)], 2.4), "bag": bag, "chat": chat, "check": tick, "class": crossed, "cleric": cross, "close": lambda: Pen().line([(6.4, 6.4), (17.6, 17.6)], 2.2).line([(17.6, 6.4), (6.4, 17.6)], 2.2),
    "crossbow": lambda: Pen().arc(12, 15, 9.6, 200, 340, 2.8, IRON).line([(12, 5), (12, 22)], 2.8, WOOD).line([(3.6, 12.4), (12, 16), (20.4, 12.4)], .9, A).poly([(12, 1), (14.4, 5.6), (9.6, 5.6)]).turn(-35), "daily": sun, "dm": lambda: chat(True), "food": meal, "gold": coin, "home": house, "job_archer": bow, "job_cleric": lambda: cross(AMB), "job_mage": lambda: staff(A, VIO), "job_warrior": crossed,
    "level": chevrons, "lock": lock, "mace": mace, "mage": lambda: staff(A, AMB), "map": folded, "material": ore, "misc": chest, "nav": compass, "novice": leaf, "npc": person, "nstar": lambda: spark(VIO), "party": crew, "plus": plus, "profile": person, "quest": lambda: flag(ROSE), "relic": lambda: gem((214, 178, 240, 255), (128, 94, 186, 255)), "repeat": loop, "room": castle, "settings": gear, "shop": shop, "skill": bolt, "spear": spear, "star": laurel, "warrior": lambda: sword(-45)}
NODE = {"done": lambda: tick(), "ready": lambda: Pen().oval(12, 12, 10, AMB).cut(Pen().box(10.8, 5.8, 13.2, 13.6, 1, O).oval(12, 17, 1.6, O)), "active": lambda: Pen().oval(12, 12, 10, AMB).cut(Pen().oval(12, 12, 7.8, O)).put(Pen().oval(12, 12, 4.4, AMB)), "avail": lambda: Pen().oval(12, 12, 10, TEAL).cut(Pen().oval(12, 12, 7.8, O)), "lock": lambda: lock()}
QUEST = {"q_main": lambda: flag(AMB), "q_sub": lambda: flag(BLUE), "q_daily": sun, "q_repeat": loop, "q_event": lambda: spark(VIO), "q_none": lambda: Pen().oval(12, 12, 4, B)}
def dots(im):                                             # the drawing set in 14 by 14 pixels, each of one of its own colours, then lit and outlined
    g = im.resize((14 * 8, 14 * 8), Image.LANCZOS).load(); C = {}; out = Image.new("RGBA", (N, N)); o = out.load(); lum = lambda c: c[0] * .3 + c[1] * .6 + c[2] * .1
    for y in range(14):
        for x in range(14):
            n = {}
            for j in range(8):
                for i in range(8):
                    p = g[x * 8 + i, y * 8 + j]
                    if p[3] > 60: k = min(KIND, key=lambda c: sum((c[t] - p[t]) ** 2 for t in range(3)) + ((c[3] - p[3]) * 1.2) ** 2); n[k] = n.get(k, 0) + 1
            if sum(n.values()) >= 27: C[x, y] = max(n, key=n.get)
    for (x, y), c in C.items():
        a, b, d = KIND[c]; up, lf, dn, rt = ((x, y - 1) in C, (x - 1, y) in C, (x, y + 1) in C, (x + 1, y) in C); t = a if (not up or not lf) and dn and rt else d if (not dn or not rt) and up and lf else b; o[x + 1, y + 1] = t + (255,)
        for i, j in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            if (x + i, y + j) not in C: o[x + 1 + i, y + 1 + j] = tuple(int(v * .30) for v in d) + (255,)
    return out
def write(out, items): os.makedirs(out, exist_ok=True); [dots(f().im).save(os.path.join(out, k + ".png"), optimize=True) for k, f in items.items()]
INKS = {"k": (28, 20, 18), "w": (240, 230, 206), "e": (206, 190, 156), "r": (190, 62, 48), "R": (120, 32, 34), "p": (240, 120, 94), "b": (74, 128, 204), "B": (40, 74, 136), "l": (150, 200, 250), "g": (86, 164, 76), "G": (44, 104, 52), "n": (136, 92, 52), "N": (84, 54, 32), "m": (186, 136, 82), "s": (228, 176, 136), "S": (186, 128, 94), "h": (70, 44, 30), "H": (104, 68, 44), "i": (198, 206, 214), "I": (255, 255, 255), "d": (120, 130, 144), "y": (232, 170, 62), "Y": (255, 224, 130), "o": (170, 104, 32)}
HAND = {                                                  # set by hand, where the shape is too fine to be reduced
"person": """......kkkk......|.....kHHHHk.....|....kHhhhhhk....|....khhsshhk....|....khssssSk....|....kskssksk....|....kssssssk....|.....kssSSk.....|....kkkSSkkk....|...klbbkkbbBk...|..klbbbbbbbbBk..|..kbbbbyybbbBk..|..kbbbbyybbbBk..|..kbkbbbbbbkBk..|..kskbbbbbbksk..|...kkkkkkkkkk...""",
"party": """................|.....kkkkkk.....|....kHHHHHhk....|.kkkkhhsshhkkkk.|kyyokssssSSkRrrk|kooskskksskksRRk|kosskssssSkssSRk|kssSkkssSkksSSkk|.kkkkkkkkkkkkkk.|kgggkbbbbbbkrrrk|kgggklbyybBkrrRk|kgGgkbbyybBkrRRk|kgGGkbbbbbBkrRRk|kGGGkbbbbBBkRRRk|kkkkkkkkkkkkkkkk|................""",
"bow": """........kkkkk...|......kkmmmnkkk.|.....kmnkkkkkIk.|....kmnk...kIIk.|...kmnk...keIkk.|..kmnk...kekkek.|..kmk...kek.kek.|.kmnk..kek..kek.|.kmk..kek...kek.|.kmkkkek...kek..|.knkkek...kek...|.kNkek...kek....|.kkek..kkek.....|kikkkkkeek......|kiikeeekk.......|.kkkkkk.........""",
"horned": """................|.kk..........kk.|kmmk........kmmk|kmnk.kkkkkk.knmk|kmnnkwwwwwwknnmk|.knkwwwwwwwwknk.|..kwwwwwwwwwwk..|..kwkkwwwwkkwk..|..kwkrkwwkrkwk..|..kwkkkwwkkkwk..|..kewwwkkwwwek..|...kewwwwwwek...|...kkwkwwkwkk...|....kwkwwkwk....|....kkkkkkkk....|................""",
"map": """................|kkkk........kkkk|kweekkkkkkkkeewk|kwgggwwllwwgggwk|kwggggwllwggggwk|kweggwlllwwggewk|kwwewwllwwrrwwwk|kwbbwwewwrwwrwwk|kwbbbweewwrrwwwk|kwwbbwewrwwrwwwk|kegwwwewwrrwwgek|keggwweewwwwggek|keeggwewwwwggeek|kkkeeekkkkeeekkk|..kkkkk..kkkkk..|................""",
"all": """................|.kkkkkkkkkkkkkk.|kmmmmmmmmmmmmmmk|kmkkkkkmmkkkkknk|kmkyYkkmmkiIkknk|kmkoykkmmkdikknk|kmkkkkkmmkkkkknk|kmmmmmmmmmmmmnnk|kmkkkkkmmkkkkknk|kmkrpkkmmkglkknk|kmkRrkkmmkGgkknk|kmkkkkkmmkkkkknk|kmnnnnnnnnnnnnNk|knNNNNNNNNNNNNNk|.kkkkkkkkkkkkkk.|................""",
"coin": """................|.....kkkkkk.....|...kkYYYYYYkk...|..kYYyyyyyyyok..|..kYyyookkyyok..|.kYyyokYYkkyyok.|.kYyykYyyykkyok.|.kYyykYyykkyyok.|.kYyykYyyykkyok.|.kYyyokYyykyyok.|.kYyyyokkkyyyok.|..kYyyyyyyyyok..|..kyyyyyyyyook..|...kkooooookk...|.....kkkkkk.....|................"""}
def hand(k): rows = [r.ljust(16, ".")[:16] for r in HAND[k].split("|")]; im = Image.new("RGBA", (N, N)); [im.putpixel((x, y), INKS[c] + (255,)) for y, r in enumerate(rows) for x, c in enumerate(r) if c != "."]; return im
GHOST = {                                                 # what belongs in an empty place, as a hollow pressed into it
"e_head": """................|................|...##########...|..############..|..############..|..############..|..####....####..|..###......###..|..###......###..|..###......###..|..##........##..|................|................""",
"e_chest": """................|.###........###.|.####......####.|.##############.|.##############.|.##.########.##.|....########....|....########....|....########....|....########....|....########....|....########....|.....######.....|................""",
"e_legs": """................|...##########...|...##########...|...##########...|...####..####...|...####..####...|...###....###...|...###....###...|...###....###...|...###....###...|...###....###...|...###....###...|...###....###...|................""",
"e_feet": """................|................|................|...###....###...|...###....###...|...###....###...|...###....###...|...###....###...|..####....####..|.#####....#####.|.#####....#####.|................""",
"e_weapon": """................|............###.|...........####.|..........####..|.........####...|........####....|.......####.....|.##...####......|.###.####.......|..#######.......|...####.........|..######........|.###..##........|.##.............|................""",
"e_off": """................|..####....####..|..############..|..############..|..############..|..############..|..############..|...##########...|...##########...|....########....|.....######.....|......####......|.......##.......|................""",
"e_relic": """................|......####......|.....#....#.....|.....#....#.....|......####......|....########....|...##########...|..####....####..|..###......###..|..###......###..|..####....####..|...##########...|....########....|................"""}
def ghost(k):
    import numpy as np; o = np.zeros((16, 16, 4))
    for y, r in enumerate(GHOST[k].split("|")[:16]):
        for x, c in enumerate(r[:16]):
            if c == "#": o[y + 1 if y < 15 else y, x] = (150 / 255, 122 / 255, 86 / 255, 1)
    return o
HAND["heart"] = """................|................|..kkkk....kkkk..|.kppprk..krrrrk.|kpwwprrkkrrrrrRk|kpwprrrrrrrrrrRk|kpprrrrrrrrrrrRk|krrrrrrrrrrrrRRk|.krrrrrrrrrrRRk.|..krrrrrrrrRRk..|...krrrrrrRRk...|....krrrrRRk....|.....krrRRk.....|......kRRk......|.......kk.......|................"""
def build(rp):
    R = os.path.join(rp, "textures/ui/rpg"); write(R + "/icons", SET); [hand(k).save(f"{R}/icons/{n}.png") for n, k in (("boss", "horned"), ("npc", "person"), ("profile", "person"), ("party", "party"), ("archer", "bow"), ("job_archer", "bow"), ("map", "map"), ("all", "all"), ("gold", "coin"), ("hp", "heart"))]; [Image.fromarray((ghost(k) * 255).astype("uint8"), "RGBA").save(f"{R}/icons/{k}.png") for k in GHOST]; write(R + "/quest", QUEST); write(R + "/forge", {"node_" + k: f for k, f in NODE.items()})
    c = lambda c, k: tuple(int(v * k) for v in c[:3]) + (255,)      # the forge's fifteen steps and its chance: beads and a bar in the game's pixels
    def bar(im, x0, x1, h, on):
        d = ImageDraw.Draw(im); d.rectangle([x0, 0, x1, h - 1], fill=(40, 26, 21, 255)); d.rectangle([x0 + 1, 1, x1 - 1, h - 2], fill=on or (150, 126, 94, 255))
        if on: d.line([(x0 + 1, 1), (x1 - 1, 1)], fill=c(on, 1.25)); d.line([(x0 + 1, h - 2), (x1 - 1, h - 2)], fill=c(on, .65))
    for n in range(16): im = Image.new("RGBA", (104, 9)); [bar(im, 7 * k, 7 * k + 5, 9, (204, 150, 58, 255) if k < n else None) for k in range(15)]; im.save(f"{R}/forge/pips_{n}.png", optimize=True)
    for v in range(0, 101, 5): im = Image.new("RGBA", (200, 9)); bar(im, 0, 199, 9, None); v and bar(im, 0, max(4, 2 * v - 1), 9, (104, 178, 78, 255) if v >= 70 else (204, 150, 58, 255) if v >= 30 else (180, 66, 50, 255)); im.save(f"{R}/forge/bar_{v}.png", optimize=True)
if __name__ == "__main__":
    import sys; build(sys.argv[1])
