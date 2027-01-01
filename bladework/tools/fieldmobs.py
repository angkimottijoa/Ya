"""Every plain mob that has been made anew (일반 몹 새 디자인), lot by lot; called by tools/build_arcania.py after the old joints are in."""
import glob, importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fieldkit
def makers():
    out = {}
    for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "field_*.py"))): out.update(importlib.import_module(os.path.basename(f)[:-3]).M)
    return out
def write(rp):
    r = fieldkit.write(rp, makers()); lost = {k: v[3] for k, v in r.items() if v[3]}; assert not lost, lost; return f"{len(r)} of them, {sum(v[0] for v in r.values())} boxes"
