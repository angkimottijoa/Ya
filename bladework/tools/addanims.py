#!/usr/bin/env python3
"""Builds only the named player animations of tools/anims.py into the packs, as the full build would, without the rest of it:
    python3 tools/addanims.py ember.wings ..."""
import json, math, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP"); sys.path.insert(0, os.path.join(ROOT, "tools"))
import anims as A
src = open(os.path.join(ROOT, "tools", "build.py"), encoding="utf-8").read(); i = src.index("from rig import _rot, ground"); exec(src[i:src.index("ANIMS = emit(True)", i)])      # (the build's own `emit`)
DUR = {m.group(1): int(m.group(2)) for m in re.finditer(r'\b(?:m|cast)\("([\w.]+)",\s*(\d+)', open(os.path.join(BP, "scripts", "moves.js"), encoding="utf-8").read())}
A.build_attacks(DUR); A.build_elemental(DUR); names = sys.argv[1:]; A.ANIMS = {n: A.ANIMS[n] for n in names}
f = os.path.join(RP, "animations", "bladework.animation.json"); d = json.load(open(f, encoding="utf-8")); new = emit(True)["animations"]; d["animations"].update({f"animation.bw.{n}": new[f"animation.bw.{n}"] for n in names}); json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
f = os.path.join(BP, "scripts", "generated_anims.js"); s = open(f, encoding="utf-8").read(); k = s.index("{"); t = json.loads(s[k:s.rindex("}") + 1]); t.update({n: math.floor(A.ANIMS[n]["length"] * 20) for n in names}); open(f, "w", encoding="utf-8").write(s[:k] + json.dumps(t) + ";\n"); print(*(f"{n} {t[n]}" for n in names))
