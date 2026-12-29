#!/usr/bin/env python3
"""Puts the three knights alone into the packs that are already built (a full tools/build.py makes everything anew and takes long): the writer of tools/build.py ("def knight"),
their clips (rival.*) and their names. Then tools/repack.py zips."""
import json, math, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); L = open(os.path.join(HERE, "build.py"), encoding="utf-8").read().split("\n")
cut = lambda a, b: "\n".join(L[a:b]); find = lambda s, k=0: next(i for i in range(k, len(L)) if L[i].startswith(s))
G = {"__file__": os.path.join(HERE, "build.py"), "__name__": "part", "undwindle": lambda d: None}
w = find("def write("); a = find("import re, sys"); e = find("ANIMS = emit("); k = find("# The three knights who"); z = find('knight("garrod"')
exec(cut(find("import json"), find("import shutil")) + "\n" + cut(w, w + 8) + "\nLANG = {}\n" + cut(a, e + 1) + "\nimport json\n" + cut(k, z + 1), G)
RP, BP, A = G["RP"], G["BP"], G["A"]
p = os.path.join(RP, "animations", "bladework.animation.json"); d = json.load(open(p, encoding="utf-8")); own = {n: c for n, c in G["ANIMS"].items() if n.startswith("animation.bw.rival.")}
for n in [n for n in d["animations"] if n.startswith("animation.bw.rival.")]: del d["animations"][n]
d["animations"].update(own); json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
p = os.path.join(BP, "scripts", "generated_anims.js"); s = open(p, encoding="utf-8").read(); i, j = s.index("{"), s.rindex("}") + 1; t = {n: v for n, v in json.loads(s[i:j]).items() if not n.startswith("rival.")}
t.update({n: math.floor(c["length"] * 20) for n, c in A.ANIMS.items() if n.startswith("rival.")}); open(p, "w", encoding="utf-8").write(s[:i] + json.dumps(t) + s[j:])
for i, l in enumerate(("en_US", "ko_KR")):
    p = os.path.join(RP, "texts", l + ".lang"); s = [x for x in open(p, encoding="utf-8").read().rstrip("\n").split("\n") if x.split("=")[0] not in G["LANG"]]; open(p, "w", encoding="utf-8").write("\n".join(s + [f"{n}={v[i]}" for n, v in G["LANG"].items()]) + "\n")
print(len(own), "clips,", len(G["LANG"]), "names")
