"""Fits BP/scripts/balance.js: every Arcania weapon class to its place, every art to what its gauge is worth. python3 tools/fit_balance.py <folder with the stand-in>
The folder is one the offline tests run in (node_modules/@minecraft/server); its scripts/ is replaced. Prints the table and writes balance.js."""
import json, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SIM = sys.argv[1]; SRC = os.path.join(ROOT, "BP", "scripts")
BASE, CLEAVE = 2.1, 2.5                    # attack powers a second on one foe that a plain sword should do; what three foes at once are worth to it
# class: (an item of it, its place, the arts' worth: the 30 s with it / without it). Short reach is paid for, long reach costs.
JOB, REX, GOD = dict(skill=1.18), dict(skill=1.18, art=1.26, fall=1.26), dict(skill=1.22, art=1.32, fall=1.36)
PLACE = {
    "sword": ("jt_warrior", 1.0, JOB), "longsword": ("jt_swordmaster", 1.02, JOB), "axe": ("jt_berserker", 1.02, JOB), "mace": ("jt_paladin", 1.0, JOB), "spear": ("jt_archer", .96, JOB),
    "greatsword": ("jt_abyss_knight", 1.02, JOB), "saber": ("jt_chronomancer", 1.02, JOB), "fist": ("jt_spirit_shepherd", 1.12, JOB), "dagger": ("qiongqi_claws", 1.15, JOB),
    "tiger": ("baekho_axe", 1.06, dict(skill=1.22, art=1.36)), "azure": ("cheongryong_sword", 1.0, GOD), "tortoise": ("hyeonmu_shield", .96, GOD), "ember": ("jujak_bow", 1.14, dict(skill=1.22, art=1.4)),
    "blackdragon": ("heukryong_sword", 1.05, dict(skill=1.22, art=1.32, fall=1.05)),
    "rex_balmung": ("rex_balmung", 1.02, REX), "rex_ice": ("rex_ice_spear", .97, REX), "rex_hammer": ("rex_judgment_hammer", 1.03, REX), "rex_staff": ("rex_judgment_staff", .93, REX),
    "rex_levi": ("rex_leviathan", 1.12, REX), "rex_night": ("rex_nightmare", 1.03, REX), "rex_trident": ("rex_trident", .97, REX)}
FIXED = {("azure", "art"): 2.1, ("azure", "fall"): 1.25, ("ember", "art"): .5}      # set by hand: their gain is no line in their factor (it goes in steps, or comes from the gauge)
T = {c: dict(k=1.0, skill=1.0, art=1.0, fall=1.0) for c in PLACE}
for (c, h), x in FIXED.items(): T[c][h] = x
REACH = ("1.4", "2.5", "4")

def text():
    rows = []
    for c, v in T.items():
        rows.append(f'  {c}: {{ ' + ", ".join(f"{n}: {round(x, 2)}" for n, x in v.items() if n == "k" or n in PLACE[c][2]) + " },")
    s = open(os.path.join(SRC, "balance.js"), encoding="utf-8").read(); a = s.index("export const BALANCE = {"); b = s.index("};", a)
    return s[:a] + "export const BALANCE = {\n" + "\n".join(rows) + "\n" + s[b:]

def one(job):
    c, d = job
    r = subprocess.run(["node", "dps.mjs", "rpg:" + PLACE[c][0], d], cwd=SIM, capture_output=True, text=True, timeout=60)
    return c, json.loads(r.stdout)

def measure():
    open(os.path.join(SIM, "scripts", "balance.js"), "w").write(text()); out = {}
    with ThreadPoolExecutor(4) as ex:
        for c, r in ex.map(one, [(c, d) for c in PLACE for d in REACH]): out.setdefault(c, []).append(r)
    return out

def worth(rs):                              # at its best distance, one foe and three
    return max(.7 * r["one"]["dps"] + .3 * r["three"]["dps"] / CLEAVE for r in rs)
def gain(rs, h):
    return max(r[h]["rot"]["dps"] for r in rs) / max(r["one"]["dps"] for r in rs)

if __name__ == "__main__":
    shutil.rmtree(os.path.join(SIM, "scripts"), ignore_errors=True); shutil.copytree(SRC, os.path.join(SIM, "scripts")); shutil.copy(os.path.join(ROOT, "tools/sim/dps.mjs"), SIM)
    if True:
        for _ in range(3):
            for c, rs in measure().items(): T[c]["k"] = min(1.6, max(.4, T[c]["k"] * PLACE[c][1] * BASE / worth(rs)))
        last = {}                           # (the arts: their gain is close to a line in their factor)
        for step in range(5):
            m = measure()
            for c, (_, _, arts) in PLACE.items():
                for h, want in arts.items():
                    if (c, h) in FIXED: continue
                    g, x = gain(m[c], h), T[c][h]
                    if (c, h) in last and abs(last[c, h][0] - x) > .02 and abs(last[c, h][1] - g) > .004:
                        x0, g0 = last[c, h]; new = x + (want - g) * (x - x0) / (g - g0)
                    else: new = x * (1.6 if g < want else .7)
                    last[c, h] = (x, g); top = min(3, x * (80 if h == "fall" else 45) / max(1, max(r[h]["three"] for r in m[c])))      # (never so much that a crowd simply dies)
                    T[c][h] = min(top, max(.4, min(x * 2, max(x * .5, new))))
        s = text(); open(os.path.join(SRC, "balance.js"), "w").write(s)
    m = measure()
    for c, rs in m.items():
        print(f"{c:12} place {worth(rs) / BASE:4.2f} (want {PLACE[c][1]:4.2f}) k {T[c]['k']:4.2f}", *[f"| {h} {gain(rs, h):4.2f} ({w}) x{T[c][h]:4.2f} one {max(r[h]['one'] for r in rs):5.1f} three {max(r[h]['three'] for r in rs):5.1f}" for h, w in PLACE[c][2].items()])
