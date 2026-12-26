#!/usr/bin/env python3
"""When only scripts, the version or the Line Age patches changed: stamps the version of tools/build.py on the packs that are already built and zips them again,
then packages Line Age (tools/build_arcania.py). Models, textures and tables stay as the last full build left them."""
import json, os, re, subprocess, sys, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); src = open(os.path.join(ROOT, "tools", "build.py"), encoding="utf-8").read()
V = json.loads(re.search(r"^VERSION = (\[.*?\])", src, re.M)[1]); LABEL = re.search(r'^LABEL = "(.*?)"', src, re.M)[1]; old = None
for pack in ("BP", "RP"):
    p = os.path.join(ROOT, pack, "manifest.json"); m = json.load(open(p, encoding="utf-8")); old = m["header"]["name"].split()[-1]; m["header"].update(name=f"Bladework {LABEL}", version=V)
    for q in m["modules"]: q["version"] = V
    for q in m["dependencies"]:
        if "uuid" in q: q["version"] = V
    json.dump(m, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for l in ("en_US", "ko_KR"):
        f = os.path.join(ROOT, pack, "texts", l + ".lang"); t = open(f, encoding="utf-8").read(); open(f, "w", encoding="utf-8").write(t.replace(old, LABEL))
safe = open(os.path.join(ROOT, "BP/scripts/config.js"), encoding="utf-8").read(); own = [json.load(open(os.path.join(ROOT, "BP/entities", f)))["minecraft:entity"] for f in os.listdir(os.path.join(ROOT, "BP/entities"))]      # (no blow may ever strike a picture of its own: the thrust once killed its wave)
bare = [e["description"]["identifier"] for e in own if "bw_effect" in e["components"].get("minecraft:type_family", {}).get("family", []) and f'"{e["description"]["identifier"]}"' not in safe]; assert not bare, bare
dist = os.path.join(ROOT, "dist"); [os.remove(os.path.join(dist, f)) for f in os.listdir(dist) if f.startswith("Bladework_v")]
with zipfile.ZipFile(os.path.join(dist, f"Bladework_{LABEL}.mcaddon"), "w", zipfile.ZIP_DEFLATED) as z:
    for pack in ("BP", "RP"):
        for d, _, fs in sorted(os.walk(os.path.join(ROOT, pack))):
            for f in sorted(fs): full = os.path.join(d, f); z.write(full, os.path.join("Bladework_" + pack, os.path.relpath(full, os.path.join(ROOT, pack))))
print(old, "->", LABEL); subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_arcania.py")], check=True)
