"""Renders contact sheets of the generated animations: python3 tools/sheets.py <out_dir> [name-prefix ...]"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anims as A
from preview import sheet
src = open(os.path.join(os.path.dirname(__file__), "..", "BP", "scripts", "moves.js"), encoding="utf-8").read()
A.build_attacks({m.group(1): int(m.group(2)) for m in re.finditer(r'm\("([\w.]+)",\s*(\d+)', src)})
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for prefix in sys.argv[2:]:
    rows = []
    for name, a in A.ANIMS.items():
        if not name.startswith(prefix): continue
        raw = a.get("raw", set()); n = 9
        times = [a["length"] * i / (n - 1) for i in range(n)]
        rows.append((f"{name}  ({a['length']:.2f}s)", [A.to_rig(A.sample(name, t), lift=not any(abs(t - r) < 0.03 for r in raw) and not (raw and 0.07 < t < 0.6)) for t in times]))
    sheet(os.path.join(out, prefix.replace(".", "_") + ".png"), rows, cell=(120, 130))
