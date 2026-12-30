"""Pictures of fewer than eight bits a dot (few colours) saved again with eight: run after maptiles.py.   python3 eightbits.py <folder>
(on a tablet the open sea, sixteen colours at four bits, came out in the magenta of a missing picture)"""
import glob, sys
import numpy as np
from PIL import Image
n = 0
for f in glob.glob(sys.argv[1] + "/**/*.png", recursive=True):
    if open(f, "rb").read(26)[24] < 8:
        a = np.array(Image.open(f).convert("RGBA")); im = Image.fromarray(a if a[..., 3].min() < 255 else a[..., :3]); im.save(f, optimize=True); assert (np.array(Image.open(f).convert("RGBA")) == a).all() and open(f, "rb").read(26)[24] == 8; n += 1
print("to eight bits:", n)
