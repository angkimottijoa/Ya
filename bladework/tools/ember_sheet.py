import os, re, sys
sys.path.insert(0, "/home/user/Ya/bladework/tools")
import anims as A
from preview import sheet
src = open("/home/user/Ya/bladework/BP/scripts/moves.js", encoding="utf-8").read()
D = {m.group(1): int(m.group(2)) for m in re.finditer(r'm\("([\w.]+)",\s*(\d+)', src)}
A.build_attacks(D); A.build_elemental(D)
out = sys.argv[1]
names = sys.argv[2:]
rows = []
for name in names:
    a = A.ANIMS[name]; n = int(round(a["length"] * 20 / 2)) + 1
    times = [min(a["length"], i * 0.1) for i in range(n)]
    rows.append((f"{name} ({a['length']:.2f}s) every 2 ticks", [A.to_rig(A.sample(name, t)) for t in times]))
sheet(out, rows, cell=(120, 140))
