"""Reads the blocks of a Bedrock world's folder (its db: tables of LevelDB) with nothing but numpy.
    crop(folder, [(x, z), ...], r)  -> {(x, z): (names, blocks[2r, 384, 2r] of numbers into names, y0 = -64)}      names: "stone_brick_stairs|upside_down_bit=0,weirdo_direction=1" """
import bisect, glob, os, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
def varint(b, i):
    v = s = 0
    while True:
        c = b[i]; i += 1; v |= (c & 127) << s; s += 7
        if c < 128: return v, i
def block(b, off, size):
    d = b[off:off + size]; t = b[off + size]
    return zlib.decompress(d, -15) if t == 4 else zlib.decompress(d) if t == 2 else d
def entries(d):
    end = len(d) - 4 - 4 * struct.unpack("<I", d[-4:])[0]; i = 0; key = b""
    while i < end: a, i = varint(d, i); n, i = varint(d, i); v, i = varint(d, i); key = key[:a] + d[i:i + n]; i += n; yield key, d[i:i + v]; i += v
def table(args):                                          # the chunks' parts wanted from one table: {(key): (order, value)}
    path, want = args; b = open(path, "rb").read(); f = b[-48:]; i = 0; _, i = varint(f, i); _, i = varint(f, i); o, i = varint(f, i); n, i = varint(f, i); out = {}; before = b""; W = set(want)
    for last, h in entries(block(b, o, n)):
        k = bisect.bisect_left(want, before[:8]); hit = k < len(want) and want[k] <= last[:8]; before = last
        if not hit: continue
        a, j = varint(h, 0); c, _ = varint(h, j)
        for key, v in entries(block(b, a, c)):
            u = key[:-8]
            if len(u) == 10 and u[8] == 0x2f and u[:8] in W:
                q = struct.unpack("<Q", key[-8:])[0]; old = out.get(u)
                if not old or q > old[0]: out[u] = (q, bytes(v) if q & 255 else b"")
    return out
def nbt(b, i):                                            # one little-endian tag -> (value, where it ends)
    def s(i): n = struct.unpack_from("<H", b, i)[0]; return b[i + 2:i + 2 + n].decode("utf-8", "replace"), i + 2 + n
    def val(t, i):
        if t in (1, 2, 3, 4, 5, 6): f = "?bhiqfd"[t]; return struct.unpack_from("<" + f, b, i)[0], i + struct.calcsize("<" + f)
        if t == 8: return s(i)
        if t == 7: n = struct.unpack_from("<i", b, i)[0]; return None, i + 4 + n
        if t == 9:
            k, n = struct.unpack_from("<Bi", b, i); i += 5; o = []
            for _ in range(n): v, i = val(k, i); o.append(v)
            return o, i
        o = {}
        while b[i]: k = b[i]; name, i = s(i + 1); o[name], i = val(k, i)
        return o, i + 1
    t = b[i]; _, i = s(i + 1); return val(t, i)
def section(v, names):                                    # -> 16 x 16 x 16 (x, y, z) and the water that stands in blocks
    ver = v[0]; n = v[1] if ver >= 8 else 1; i = {1: 1, 8: 2, 9: 3}[ver]; out = []
    for _ in range(n):
        bits = v[i] >> 1; i += 1
        if bits == 0: idx = np.zeros(4096, int); cnt = 1
        else:
            per = 32 // bits; w = -(-4096 // per); a = np.frombuffer(v, "<u4", w, i); i += 4 * w; idx = ((a[:, None] >> (np.arange(per) * bits)) & ((1 << bits) - 1)).reshape(-1)[:4096].astype(int); cnt = struct.unpack_from("<i", v, i)[0]; i += 4
        pal = []
        for _ in range(cnt):
            d, i = nbt(v, i); st = d.get("states") or {}; k = d["name"].replace("minecraft:", "") + ("|" + ",".join(f"{a.replace('minecraft:', '')}={st[a]}" for a in sorted(st)) if st else ""); pal.append(names.setdefault(k, len(names)))
        out.append(np.array(pal)[idx].reshape(16, 16, 16).transpose(0, 2, 1))
    return out
def crop(folder, places, r, workers=4):
    R = r // 16 + 1; want = set(); key = lambda x, z: struct.pack("<ii", x, z)
    for x, z in places: want |= {key(a, b) for a in range((x - r) >> 4, ((x + r) >> 4) + 1) for b in range((z - r) >> 4, ((z + r) >> 4) + 1)}
    want = sorted(want); got = {}
    with ProcessPoolExecutor(workers) as ex:
        for o in ex.map(table, [(p, want) for p in glob.glob(os.path.join(folder, "db", "*.ldb"))]):
            for k, v in o.items():
                if k not in got or v[0] > got[k][0]: got[k] = v
    names = {"air": 0}; done = {}; out = {}
    for x, z in places:
        a = np.zeros((2 * r, 384, 2 * r), "uint16")
        for cx in range((x - r) >> 4, ((x + r) >> 4) + 1):
            for cz in range((z - r) >> 4, ((z + r) >> 4) + 1):
                for sy in range(-4, 20):
                    k = key(cx, cz) + bytes((0x2f, sy & 255))
                    if k not in got or not got[k][1]: continue
                    if k not in done: L = section(got[k][1], names); done[k] = np.where((L[0] == 0) & (L[1] > 0), L[1], L[0]) if len(L) > 1 else L[0]
                    ox, oz = cx * 16 - (x - r), cz * 16 - (z - r); x0, x1, z0, z1 = max(0, ox), min(2 * r, ox + 16), max(0, oz), min(2 * r, oz + 16)
                    if x0 < x1 and z0 < z1: a[x0:x1, sy * 16 + 64:sy * 16 + 80, z0:z1] = done[k][x0 - ox:x1 - ox, :, z0 - oz:z1 - oz]
        out[x, z] = a
    return names, out
