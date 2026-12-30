"""The whole world seen from straight above, read from its folder: python3 tools/worldtop.py <world folder> <out.npz>
    -> x0, z0, names[], top[x, z] (what is seen; 0: nothing there), high[x, z] (its height), bed[x, z] and deep[x, z] (the ground under water, and how deep)"""
import glob, os, struct, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bedrockworld import block, entries, section, varint
SKIP = ("air", "barrier", "light_block", "structure_void", "short_grass", "tall_grass", "trip_wire", "cave_air")
FAR = 300                                                 # chunks: strays lie thirty million blocks away
def one(path):
    b = open(path, "rb").read(); f = b[-48:]; i = 0; _, i = varint(f, i); _, i = varint(f, i); o, i = varint(f, i); n, i = varint(f, i); names = {"air": 0}; chunks = {}
    for _, h in entries(block(b, o, n)):
        a, j = varint(h, 0); c, _ = varint(h, j)
        for key, v in entries(block(b, a, c)):
            u = key[:-8]
            if len(u) == 10 and u[8] == 0x2f and key[-8] and len(v) > 40 and all(-FAR <= q < FAR for q in struct.unpack("<ii", u[:8])): chunks.setdefault(u[:8], {})[struct.unpack("b", u[9:])[0]] = bytes(v)
    K, T, H, B, D = [], [], [], [], []; none = np.zeros(4096, bool); wet = np.zeros(4096, bool); known = 0
    for k, s in chunks.items():
        t = np.zeros((16, 16), "uint16"); h = np.full((16, 16), -99, "int16"); bd = np.zeros((16, 16), "uint16"); bh = np.full((16, 16), -99, "int16")
        for y in sorted(s, reverse=True):
            L = section(s[y], names); q = L[0]
            if len(L) > 1: q = np.where((L[0] == 0) & (L[1] > 0), L[1], L[0])
            if len(names) > known:
                for w, m in list(names.items())[known:]: e = w.split("|")[0]; none[m] = e.startswith(SKIP) ; wet[m] = "water" in e and "lily" not in e
                known = len(names)
            r = q[:, ::-1]
            for ok, a, c in ((~none[r], t, h), (~none[r] & ~wet[r], bd, bh)):
                j = ok.argmax(1); hit = ok.any(1) & (a == 0) & (c == -99); X, Z = np.nonzero(hit); a[X, Z] = r[X, j[X, Z], Z]; c[X, Z] = y * 16 + 15 - j[X, Z]
            if (bh > -99).all(): break
        K.append(struct.unpack("<ii", k)); T.append(t); H.append(h); B.append(bd); D.append(bh)
    return list(names), np.array(K), np.array(T), np.array(H), np.array(B), np.array(D)
if __name__ == "__main__":
    P = sorted(glob.glob(os.path.join(sys.argv[1], "db", "*.ldb")), key=os.path.getsize, reverse=True); names = {"air": 0}; R = []
    with ProcessPoolExecutor(4) as ex: R = [r for r in ex.map(one, P) if len(r[1])]
    k = np.concatenate([r[1] for r in R]); lo, hi = k.min(0), k.max(0) + 1; print("chunks", len(k), lo * 16, hi * 16); shape = tuple((hi - lo) * 16); top = np.zeros(shape, "uint16"); high = np.full(shape, -99, "int16"); bed = np.zeros(shape, "uint16"); bh = np.full(shape, -99, "int16")
    for n, K, T, H, B, D in R:
        to = np.array([names.setdefault(w.split("|")[0], len(names)) for w in n], "uint16")
        for (x, z), t, h, b, d in zip(K, T, H, B, D):
            s = slice((x - lo[0]) * 16, (x - lo[0]) * 16 + 16), slice((z - lo[1]) * 16, (z - lo[1]) * 16 + 16); m = h > high[s]; top[s][m] = to[t[m]]; high[s][m] = h[m]; m = d > bh[s]; bed[s][m] = to[b[m]]; bh[s][m] = d[m]
    np.savez_compressed(sys.argv[2], x0=lo[0] * 16, z0=lo[1] * 16, names=np.array(list(names)), top=top, high=high, bed=bed, deep=(high - bh).clip(0, 255).astype("uint8"))
