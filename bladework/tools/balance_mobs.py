"""Balance of the Arcania monsters and bosses (docs/balance.md): health from how long a fight should last, blows from the share of health they should cost.
Everything is reckoned for a reference player of the monster's level: a job weapon, most points in the attack stat, armour and enhancement of the level."""
import glob, json, math, os, re
OK = [1, 6, 11, 16, 26, 40, 46, 54, 66, 81, 96, 100]; NK = [1, 10, 18, 29, 37, 46, 54, 63, 77, 87, 100, 120]

def line(pts, x):
    if x <= pts[0][0]: return pts[0][1]
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if x <= b: return u + (v - u) * (x - a) / (b - a)
    return pts[-1][1]
def legacy(lv): return line(list(zip(NK, OK)), lv) if lv <= 120 else 100 + lv - 120
def power(lv):                               # one unit of a blow (attack power x stat x enhancement)
    s = 5 + 3.4 * (legacy(lv) - 1); return line([(1, 75), (8, 105), (35, 120), (50, 160), (75, 178), (92, 210)], lv) * (1 + 3 * s / (s + 200)) * (1 + .04 * min(10, lv / 12))
def body(lv):                                # its health, and the share of a blow its armour lets through
    c = legacy(lv); v = 3 + .8 * (c - 1); d = line([(1, 60), (15, 160), (45, 330), (75, 450), (105, 740)], lv) + .2 * v
    return 100 + 50 * c + 40 * v, 1 - d / (d + 740 + 2 * c)
HITS = [(1, 1.1), (6, 2.2), (18, 3.6), (35, 4.6), (60, 5.2), (120, 5.8)]          # blows of 1.12 to fell a common monster
def mob_hp(lv): return round(power(lv) * 1.12 * line(HITS, lv))
def mob_dmg(lv): h, t = body(lv); return round(line([(1, 5), (20, 4.4), (120, 4.6)], lv) / 100 * h / t / 1.1)
ELITE_HP, ELITE_DMG = 1.9, 1.3
SECS = [(10, 60), (25, 70), (35, 80), (42, 105), (55, 120), (75, 135), (95, 150), (120, 165)]
LONG = {"baekho_boss": 175, "cheongryong": 175, "hyeonmu_boss": 175, "jujak_boss": 175, "hwangryong": 200, "heukryong": 300, "hundun": 165, "qiongqi": 165, "taowu": 165, "dochul": 165}
def boss_hp(lv, key=""): return int(round(power(lv) * 2.45 * .75 * LONG.get(key, line(SECS, lv)) * .45 / 10) * 10)      # (45%: how much of a fight one can be striking)

def _table(js, name):
    s = open(js, encoding="utf-8").read(); return json.JSONDecoder().raw_decode(s[s.index(name + " = ") + len(name) + 3:])[0]

def apply(bp):
    sc, en = os.path.join(bp, "scripts"), os.path.join(bp, "entities"); mt = os.path.join(sc, "mob_table.js"); n = [0, 0]
    def entity(key, hp, dmg=None):
        p = os.path.join(en, key + ".json")
        if not os.path.exists(p): return False
        j = json.load(open(p, encoding="utf-8")); c = j["minecraft:entity"]["components"]; h = c["minecraft:health"]; was = h["max"]; h["value"] = h["max"] = hp
        for g in j["minecraft:entity"].get("component_groups", {}).values():
            if "minecraft:health" in g: q = g["minecraft:health"]; q["value"] = q["max"] = max(1, round(q["max"] * hp / was))
        if dmg and "minecraft:attack" in c: c["minecraft:attack"]["damage"] = dmg
        json.dump(j, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False); return True
    for m in _table(mt, "MOB_TABLE"):
        e = m["elite"]; n[0] += entity("m_" + m["key"], round(mob_hp(m["lv"]) * (ELITE_HP if e else 1)), round(mob_dmg(m["lv"]) * (ELITE_DMG if e else 1)))
    for m in _table(os.path.join(sc, "dboss_table.js"), "DBOSS"): n[1] += entity(m["id"].split(":")[1], boss_hp(m["lv"]))
    for k, lv in _table(mt, "BOSS_LV").items(): n[1] += entity(k, boss_hp(lv, k))
    s = open(mt, encoding="utf-8").read()
    for name, f in (("mobHp", mob_hp), ("mobDmg", mob_dmg)):
        s, k = re.subn(r"export const %s = .*" % name, "export const %s = (lv) => %s[Math.max(1, Math.min(150, Math.round(lv) || 1)) - 1];" % (name, json.dumps([f(i) for i in range(1, 151)])), s); assert k == 1, name
    open(mt, "w", encoding="utf-8").write(s); return n
