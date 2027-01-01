"""The kindreds of the plain mobs (일반 몹의 뼈대들): what all knights, all golems, all skeletons, all great cats have in common. What makes each of them itself is laid on in tools/field_*.py.

  knight  harness   plate after the West, the eyes behind a slit
  golem             four great limbs and a chest
  bare              a skeleton that walks
  cat crab raptor wyvern snake drac     beasts
  sword axe mace spear staff shield cape batwing                          what they bear"""
import math
import numpy as np
from bosskit import A
from fieldkit import Man, Beast, Body, face, hollow, eyeball, aim, round_, spire
from field_a import straps, skirt, bird, L_R
from field_b import tatter, ring
SD = (("l", 1), ("r", -1))
PL = {"pl": ((138, 142, 150), "steel"), "plD": ((88, 90, 98), "iron"), "trim": ((156, 122, 64), "trim"), "mail": ((84, 86, 92), "mail"), "dark": ((20, 18, 22), "flesh2"), "tab": ((120, 48, 42), "linen"), "tabD": ((80, 36, 36), "linen"), "slit": ((20, 18, 22), "flesh2")}
# ---------------------------------------------------------------- what they bear
def sword(R, L=15.0, w=2.2, blade="steel", guard="trim", grip="strapD", gw=5.6, t=0.7, edge="blade", b="weapon", hand=-1, gem=None, flame=0):
    x, y, z = R.hand(hand); R.box(b, (x, y, z + 0.6), (1.1, 1.1, 5.0), grip); R.soft(b, (x, y, z + 3.6), (1.7, 1.7, 1.4), guard); R.box(b, (x, y, z - 2.3), (1.3, gw, 1.1), guard); [R.box(b, (x, y + gw * 0.5 * s, z - 2.7), (1.5, 1.1, 1.7), guard) for s in L_R]; R.box(b, (x, y, z - 2.8 - L * 0.46), (t, w, L * 0.92), blade); R.box(b, (x, y, z - 2.8 - L * 0.42), (t + 0.3, w * 0.30, L * 0.74), guard if gem else "plD" if "plD" in R.pal else blade); R.box(b, (x, y - w * 0.54, z - 2.8 - L * 0.46), (t * 0.6, w * 0.3, L * 0.9), edge)
    R.lock(b, (x, y, z - 2.8 - L * 0.88), (0, 0, -1), L * 0.2, w, w * 0.3, blade, n=2, t=t)
    if gem: R.box(b, (x, y, z - 2.4), (1.9, 1.5, 1.5), gem, (45, 0, 0))
    for i in range(flame): [R.lock(b, (x, y + w * 0.4 * s, z - 4.5 - i * L * 0.8 / flame), (0, s, -0.8), 2.0, 1.2, 0.3, blade, n=1, t=t) for s in L_R]
def axe(R, L=11.0, size=1.0, head="steel", haft="wood", twin=False, b="weapon", hand=-1, edge="blade", bind="strapD"):
    x, y, z = R.hand(hand); R.box(b, (x, y, z + 2.0 - L * 0.5), (1.2, 1.3, L + 4.0), haft); R.box(b, (x, y, z + 0.2), (1.5, 1.6, 3.4), bind); q = z - L + 1.4; R.box(b, (x, y, q), (1.9, 2.2, 3.0), "iron"); k = size
    for s in L_R if twin else (-1,): R.box(b, (x, y + 2.0 * k * s, q), (0.9, 2.6 * k, 3.0 * k), head); R.box(b, (x, y + 3.6 * k * s, q), (0.8, 2.0 * k, 5.2 * k), head); R.box(b, (x, y + 4.7 * k * s, q), (0.5, 0.9 * k, 6.4 * k), edge)
    if not twin: R.lock(b, (x, y + 1.0, q), (0, 1, 0.1), 2.6 * k, 1.5, 0.5, head, n=2, t=0.9)
def mace(R, L=9.0, size=3.6, head="iron", haft="wood", spikes="steel", n=6, b="weapon", hand=-1):
    x, y, z = R.hand(hand); R.box(b, (x, y, z + 1.6 - L * 0.5), (1.1, 1.2, L + 3.0), haft); q = z - L; R.soft(b, (x, y, q), (size, size, size * 1.1), head)
    for i in range(n): a = 2 * math.pi * i / n; R.lock(b, (x + math.cos(a) * size * 0.4, y + math.sin(a) * size * 0.4, q), (math.cos(a), math.sin(a), -0.2), size * 0.5, size * 0.34, 0.3, spikes, n=1)
def spear(R, L=24.0, head="steel", haft="wood", kind="leaf", b="weapon", hand=-1, bind="tab", back=0.36, w=1.1):
    x, y, z = R.hand(hand); R.spar(b, (x, y, z + L * back), aim(0, 0.0, -1), L, w, haft); q = z + L * back - L
    if kind == "leaf": R.lock(b, (x, y, q + 0.4), (0, 0, -1), 5.4, 2.2, 0.5, head, n=3, t=0.7); R.box(b, (x, y, q + 0.6), (1.7, 1.7, 1.6), "iron")
    if kind == "glaive": R.curve(b, (x, y, q + 0.6), aim(0, 0.05, -1), 4, 2.6, 2.6, 0.9, (-9, 0, 0), head, 0.8, 0.5); R.box(b, (x, y, q + 0.9), (1.8, 2.4, 1.6), "trim" if "trim" in R.pal else "brass"); R.lock(b, (x, y + 1.0, q - 1.0), (0, 1, 0.3), 2.0, 1.2, 0.4, head, n=1, t=0.6)
    if kind == "trident": R.box(b, (x, y, q + 0.2), (1.1, 6.0, 1.2), head); [R.lock(b, (x, y + 2.6 * i, q), (0, 0, -1), 5.0 if i else 6.0, 1.1, 0.3, head, n=2, t=0.8) for i in (-1, 0, 1)]
    if bind: R.box(b, (x, y, q + 2.6), (1.6, 1.6, 1.4), bind); R.lock(b, (x, y - 0.5, q + 2.8), (0.2, -1, 0.2), 4.6, 1.5, 1.0, bind, n=2, t=0.3)
def staff(R, L=22.0, haft="wood", top=None, b="weapon", hand=-1, back=0.38, w=1.2, bind=None):
    """Returns where its head is."""
    x, y, z = R.hand(hand); R.spar(b, (x, y, z + L * back), aim(0, 0.02, -1), L, w, haft)
    if bind: [R.box(b, (x, y, z + o), (w + 0.5, w + 0.5, 1.0), bind) for o in (-1.9, 1.9, -L * 0.36)]
    return A(x, y + 0.3, z + L * back - L)
def shield(R, W=7.0, H=10.5, kind="heater", body="pl", rim="trim", mark=None, b="shield"):
    x, y, z = R.hand(1); X = x + 2.3; y += 1.4; z -= 0.8
    if kind == "round": round_(R, b, (X, y, z), W * 0.56, 1.0, body, "x"); round_(R, b, (X - 0.1, y, z), W * 0.62, 0.7, rim, "x"); R.soft(b, (X + 0.8, y, z), (1.6, 2.6, 2.6), rim); return
    if kind == "tower": R.box(b, (X, y, z), (1.0, H * 1.2, W), body); R.box(b, (X + 0.2, y, z - W * 0.5), (1.2, H * 1.2, 0.9), rim); R.box(b, (X + 0.2, y, z + W * 0.5), (1.2, H * 1.2, 0.9), rim); [R.box(b, (X + 0.2, y + H * 0.6 * s, z), (1.2, 0.9, W + 0.9), rim) for s in L_R]
    else: R.box(b, (X, y + H * 0.14, z), (1.0, H * 0.62, W), body); R.box(b, (X, y - H * 0.28, z), (1.0, H * 0.30, W * 0.74), body); R.box(b, (X, y - H * 0.46, z), (1.0, H * 0.20, W * 0.38), body); R.box(b, (X + 0.2, y + H * 0.46, z), (1.2, 0.8, W + 0.6), rim); [(R.box(b, (X + 0.2, y + H * 0.14, z + W * 0.5 * s), (1.2, H * 0.64, 0.7), rim), R.box(b, (X + 0.2, y - H * 0.32, z + W * 0.30 * s), (1.2, H * 0.40, 0.7), rim, (34 * s, 0, 0))) for s in L_R]
    if mark: R.box(b, (X + 0.7, y + H * 0.1, z), (0.5, W * 0.34, W * 0.34), mark, (45, 0, 0))
def cape(R, kind, y, L=19.0, w=(9.0, 11.5), z=3.4, n=4, lining=None, back=0.2): R.strip("body", (0, y, z), (0, -1, back), [L / n] * n, w, (0.8, 0.6), kind, "cape")
def batwing(R, root, span, web, bone, claw=None, drop=9.0, n=4, lift=0.55, t=0.35, parent="body"):
    """An arm, an elbow, long fingers and the skin between them."""
    for sd, s in SD:
        P = A(root[0] * s, root[1], root[2]); w = R.bone(f"wing_{sd}", parent, tuple(P)); a, f = span; E = P + A(a * 0.86 * s, a * lift, a * 0.16); R.spar(w, tuple(P), aim(*(E - P)), float(np.linalg.norm(E - P)) + 0.5, 1.5 if a > 6 else 1.1, bone, 1.4)
        if claw: R.lock(w, tuple(E), (0.1 * s, 1, -0.35), 2.4, 1.0, 0.3, claw, n=2)
        tips = []
        for i in range(n): u = i / (n - 1); d = A(s * math.cos(u * 1.75 - 0.28), -math.sin(u * 1.75 - 0.28), 0.10 + 0.14 * u); d = d / np.linalg.norm(d); L = f * (1.0 - 0.20 * u); R.spar(w, tuple(E), aim(*d), L, 0.75, bone); tips.append((E + d * L, d, L))
        for (p, d, L), (q, e, M) in zip(tips[:-1], tips[1:]):
            m = d + e; m = m / np.linalg.norm(m)
            for k, (o, r) in enumerate(((0.28, 0.40), (0.62, 0.66), (0.86, 0.60))): c = E + m * min(L, M) * o; R.box(w, tuple(c + A(0, 0, 0.25)), (min(L, M) * 0.36, min(L, M) * r * (1.75 / (n - 1)) * (1.15 if k == 0 else 1.0), t), web, (0, 0, math.degrees(math.atan2(m[1], m[0]))))
        R.box(w, tuple((P + E) / 2 + A(0, -drop * 0.42, 0.8)), (a * 0.92, drop * 0.9, t), web, (0, 0, 12 * s))
# ---------------------------------------------------------------- plate
def knight(pal, hip=14.4, hx=2.7, sh=25.6, sx=7.3, arm=(6.8, 6.4), neck=26.6, nz=-0.5, w=4.2, chest=(11.4, 7.2), waist=(8.4, 6.0), pauld=2, tass=True, keel=True, tabard=False, spur=False, poleyn="pl", lames=3, gaunt="pl"):
    R = Man({**PL, **pal}, hip, hx, sh, sx, arm, neck, nz); b = "body"; k = hip * 0.5; z = nz * 0.5; a, f = arm
    for sd, s in SD:
        u, j = f"leg_{sd}", f"leg_{sd}_jt"; x = hx * s; R.soft(u, (x, hip - k * 0.5 + 0.3, 0), (w * 0.94, k + 1, w), "mail"); R.soft(u, (x + 0.1 * s, hip - k * 0.46, -0.4), (w * 1.06, k * 0.74, w * 1.02), "pl"); R.soft(j, (x, k * 0.5 + 0.9, 0), (w * 0.98, k - 0.8, w * 1.02), "pl"); R.box(j, (x, k * 0.62, -w * 0.52), (w * 0.34, k * 0.72, 0.8), "pl"); R.soft(u, (x, k + 0.3, -0.5), (w * 1.12, 2.6, w * 1.14), poleyn); R.box(u, (x, k + 0.3, -w * 0.62), (1.6, 1.7, 0.9), "trim", (0, 0, 45)); R.box(u, (x + w * 0.58 * s, k + 0.3, 0.2), (0.7, 2.6, 2.8), poleyn, (20, 0, 0))
        r = (0, -7 * s, 0); pv = (x, 0, 0); R.box(j, (x, 1.3, -0.6), (w * 1.04, 2.6, w * 1.15), "pl", r, pv); [R.box(j, (x, 1.05 - 0.16 * i, -1.6 - 1.25 * i), (w * (0.98 - 0.14 * i), 2.1 - 0.42 * i, 1.7), "pl" if i % 2 else "plD", r, pv) for i in range(3)]; R.box(j, (x, 0.3, -1.4), (w * 1.1, 0.6, w * 1.9), "plD", r, pv); R.box(j, (x, k - 1.2, 0), (w * 1.1, 0.8, w * 1.14), "trim")
        if spur: R.lock(j, (x, 1.9, w * 0.55), (0, 0.3, 1), 2.4, 0.8, 0.3, "trim", n=1)
        X = sx * s; u, j = f"arm_{sd}", f"arm_{sd}_jt"; R.soft(u, (X, sh - a * 0.5 + 0.6, z), (w * 0.80, a + 1.2, w * 0.86), "mail"); R.soft(u, (X, sh - a * 0.62, z), (w * 0.94, a * 0.50, w * 0.98), "pl"); y = sh - a; R.soft(u, (X, y + 0.2, z + 0.4), (w * 1.0, 2.1, w * 1.06), poleyn); R.lock(u, (X, y + 0.3, z + w * 0.5), (0.2 * s, 0.2, 1), 1.5, 1.5, 0.5, "trim", n=1); R.soft(j, (X, y - f * 0.40, z), (w * 0.88, f * 0.70, w * 0.94), "pl"); R.soft(j, (X, y - f * 0.60, z), (w * 1.10, 1.7, w * 1.16), gaunt); R.soft(j, (X, y - f + 0.5, z - 0.1), (w * 0.84, 2.5, w * 0.92), "plD"); R.box(j, (X, y - f + 1.0, z - w * 0.46), (w * 0.72, 1.5, 0.7), gaunt); R.box(j, (X - s * w * 0.38, y - f + 0.8, z - w * 0.34), (1.0, 1.7, 1.5), "plD")
        for i in range(pauld + 1): R.soft(u, (X + (0.25 + 0.30 * i) * s, sh + 1.0 - 1.35 * i, z), (w * (1.20 - 0.02 * i) + 0.5, 2.1, w * 1.28 + 0.3), "pl" if i % 2 == 0 else "plD", (0, 0, -(10 + 7 * i) * s))
        R.box(u, (X + 0.2 * s, sh + 2.0, z), (w * 0.9, 0.7, w * 1.36), "trim", (0, 0, -10 * s))
    cw, cd = chest; ww, wd = waist; h = sh - hip; R.soft(b, (0, hip + h * 0.22, 0), (ww, h * 0.50, wd), "mail"); R.soft(b, (0, hip + h * 0.36, -0.1), (ww + 0.9, h * 0.26, wd + 0.6), "plD"); R.soft(b, (0, hip + h * 0.70, nz * 0.3), (cw, h * 0.54, cd), "pl"); R.soft(b, (0, hip + h * 0.50, nz * 0.3), (cw * 0.88, h * 0.26, cd * 0.94), "pl")
    if keel: R.box(b, (0, hip + h * 0.66, -cd * 0.5 - 0.1), (cw * 0.32, h * 0.52, 1.0), "pl", (-3, 0, 0)); R.box(b, (0, hip + h * 0.66, -cd * 0.5 - 0.5), (0.8, h * 0.50, 0.7), "trim", (-3, 0, 0))
    R.soft(b, (0, sh + 1.1, nz * 0.6), (cw * 0.66, 1.8, cd * 0.84), "plD"); R.soft(b, (0, sh + 1.9, nz), (cw * 0.48, 1.6, cd * 0.70), "trim"); R.box(b, (0, hip + h * 0.16, 0), (ww + 1.4, 1.4, wd + 1.2), "strap"); R.box(b, (0, hip + h * 0.16, -wd * 0.5 - 0.8), (2.1, 2.1, 0.7), "trim")
    for i in range(lames): R.soft(b, (0, hip + h * 0.05 - 1.3 * i, 0), (ww + 1.6 + 0.9 * i, 1.7, wd + 1.4 + 0.8 * i), "pl" if i % 2 == 0 else "plD")
    if tass: [R.box(b, (ww * 0.31 * s, hip - 3.6 - 1.3 * (lames - 2), -wd * 0.5 - 1.1), (ww * 0.42, 4.6, 0.8), "pl", (9, 0, 6 * s)) for s in L_R]
    if tabard: R.box(b, (0, hip + h * 0.52, -cd * 0.5 - 0.6), (cw * 0.50, h * 0.66, 0.6), "tab", (-2, 0, 0)); [R.box(b, (0, hip - 3.6, (wd * 0.5 + 1.9) * q), (ww * 0.56, 10.0, 0.6), "tab", (5 * -q, 0, 0), grad=(0, 1.1)) for q in (-1, 1)]
    R.top_ = sh + 2.4; return R
def helm(R, kind="great", c=None, pl="pl", trim="trim", eye="slit", size=(7.6, 8.4, 8.0)):
    """The head in steel. kinds: great armet sallet barbute. Returns (top, front, middle height)."""
    h = "head"; w, H, d = size; n = R.neck; z = R.nz; y = n + 0.4 + H / 2; F = z - d / 2; E = y + H * 0.10; R.box(h, (0, n + 0.2, z), (w * 0.6, 2.4, d * 0.6), "mail")
    if kind == "great":
        R.soft(h, (0, y, z), (w, H, d), pl); R.soft(h, (0, y + H * 0.5, z), (w * 0.84, 1.0, d * 0.84), pl); R.box(h, (0, y - H * 0.18, F - 0.2), (w * 0.60, H * 0.62, 0.8), pl, (-3, 0, 0)); R.box(h, (0, E, F - 0.35), (w * 0.78, 1.0, 0.7), eye); R.box(h, (0, y, F - 0.7), (0.9, H * 0.94, 0.6), trim); R.box(h, (0, E + 1.0, F - 0.55), (w * 0.9, 0.7, 0.6), trim); R.box(h, (0, E - 1.0, F - 0.55), (w * 0.9, 0.7, 0.6), trim); [R.box(h, (1.5 * s + 0.0, y - 2.0 - 1.1 * i, F - 0.75), (0.5, 0.5, 0.3), "dark") for s in L_R for i in range(2)]
    elif kind == "armet":
        R.soft(h, (0, y, z + 0.2), (w, H * 0.92, d), pl); R.soft(h, (0, y + H * 0.40, z + 0.3), (w * 0.78, H * 0.3, d * 0.82), pl); R.box(h, (0, y + H * 0.42, z + 0.4), (0.9, H * 0.34, d * 0.96), trim); R.box(h, (0, E, F - 0.1), (w * 0.84, 0.9, 1.0), eye); [R.box(h, (1.3 * s, y - H * 0.16, F - 0.9), (3.2, H * 0.42, 2.0), pl, (0, -30 * s, 0)) for s in L_R]; R.lock(h, (0, y - H * 0.12, F - 1.0), (0, -0.25, -1), 1.9, 2.2, 0.7, pl, n=1, t=2.4); R.box(h, (0, E + 1.1, F - 0.5), (w * 0.92, 1.1, 1.2), pl, (12, 0, 0)); [(R.box(h, (w * 0.52 * s, E, z), (0.8, 1.9, 1.9), trim, (45, 0, 0)), [R.box(h, (1.9 * s, y - 1.6 - 0.9 * i, F - 1.3), (0.9, 0.35, 0.5), "dark", (0, -30 * s, 0)) for i in range(2)]) for s in L_R]; R.soft(h, (0, n + 1.0, z - 0.3), (w * 0.9, 1.8, d * 0.98), "plD")
    elif kind == "sallet":
        R.soft(h, (0, y + 0.8, z + 0.2), (w, H * 0.74, d), pl); R.soft(h, (0, y + H * 0.46, z + 0.4), (w * 0.74, 1.6, d * 0.82), pl); R.box(h, (0, E, F - 0.15), (w * 0.80, 0.9, 0.9), eye); R.box(h, (0, E + 1.2, F - 0.4), (w * 0.94, 1.5, 1.1), pl, (10, 0, 0)); R.soft(h, (0, y - H * 0.24, z - 0.5), (w * 0.88, H * 0.44, d * 0.94), "plD"); R.box(h, (0, y - H * 0.20, F - 0.7), (w * 0.42, H * 0.40, 1.2), "plD", (-6, 0, 0)); R.box(h, (0, y - 0.6, z + d * 0.62), (w * 0.84, 1.0, 3.4), pl, (-24, 0, 0)); R.box(h, (0, y + H * 0.50, z + 0.4), (0.8, 1.2, d * 0.9), trim)
    else:
        R.soft(h, (0, y, z), (w, H, d), pl); R.soft(h, (0, y + H * 0.48, z + 0.2), (w * 0.78, 1.8, d * 0.8), pl); R.box(h, (0, E, F - 0.1), (w * 0.74, 1.7, 0.7), "dark"); R.box(h, (0, y - H * 0.18, F - 0.1), (1.5, H * 0.52, 0.7), "dark"); R.box(h, (0, E + 1.3, F - 0.4), (w * 0.86, 0.9, 0.8), trim); [(R.box(h, (w * 0.20 * s, E, F - 0.45), (1.3, 0.7, 0.3), eye), R.box(h, (w * 0.28 * s, y - H * 0.24, F - 0.35), (w * 0.34, H * 0.46, 0.8), pl, (0, 0, 3 * s))) for s in L_R]
    return y + H / 2, F, E
# ---------------------------------------------------------------- of stone
def golem(pal, a="st", b="stD", j=None, hand=None, hip=9.0, hx=3.8, sh=20.4, sx=9.0, arm=(7.4, 7.6), neck=20.6, nz=-3.0, chest=(14.0, 9.6, 9.8), belly=(9.8, 5.2, 7.6), limb=1.0, fist=1.0, toes=3, fingers=3, hunch=True, legs=1.0):
    """Two stuffs, a lighter and a darker, and what shows at the joints."""
    R = Man(pal, hip, hx, sh, sx, arm, neck, nz); B = "body"; L, Q = limb, legs; hand = hand or a; z = nz * 0.45; u, f = arm
    for sd, s in SD:
        g, q = f"leg_{sd}", f"leg_{sd}_jt"; x = hx * s; R.soft(g, (x, hip * 0.74, 0), (5.2 * Q, hip * 0.62, 5.6 * Q), a); R.soft(q, (x + 0.1 * s, hip * 0.27, -0.3), (6.0 * Q, hip * 0.54, 6.6 * Q), b); [R.box(q, (x + (i - (toes - 1) / 2) * 5.4 * Q / toes, 0.9, -3.6 * Q - 0.4), (5.0 * Q / toes, 1.8, 2.4), a, (8, 0, 0)) for i in range(toes)]
        X = sx * s; g, q = f"arm_{sd}", f"arm_{sd}_jt"; y = sh - u; R.soft(g, (X + 0.5 * s, sh - 0.2, z), (6.6 * L, 6.2 * L, 6.8 * L), a, (0, 0, -9 * s)); R.soft(g, (X + 0.5 * s, y + 1.9, z), (4.4 * L, u * 0.68, 4.6 * L), b); R.soft(q, (X + 0.7 * s, y - f * 0.42, z), (5.6 * fist, f * 0.84, 5.8 * fist), a); R.soft(q, (X + 0.7 * s, y - f + 0.3, z - 0.2), (6.2 * fist, 3.6, 6.4 * fist), hand)
        [R.box(q, (X + 0.7 * s + (i - (fingers - 1) / 2) * 5.6 * fist / fingers, y - f - 1.3, z - 2.6 * fist), (5.0 * fist / fingers, 2.8, 2.4), b, (12, 0, 0)) for i in range(fingers)]
        if j: R.box(f"leg_{sd}_jt", (x, hip * 0.52, -0.2), (4.8 * Q, 0.8, 5.2 * Q), j); R.box(q, (X + 0.6 * s, y + 0.3, z), (4.0 * L, 1.0, 4.2 * L), j)
    cw, ch, cd = chest; bw, bh, bd = belly; c = (0, sh - ch * 0.34, nz * 0.14); R.soft(B, (0, hip + bh * 0.34, 0), belly, b); R.soft(B, c, chest, a)
    if hunch: R.soft(B, (0, sh + ch * 0.18, 1.2), (cw * 0.80, ch * 0.42, cd * 0.80), a, (10, 0, 0))
    R.F_ = c[2] - cd / 2; R.cy = c[1]; return R
# ---------------------------------------------------------------- of bone
def bare(pal, hip=12.6, hx=2.2, sh=22.8, sx=5.6, arm=(6.0, 5.6), neck=23.8, nz=-1.2, k=1.0, skull=True, size=(6.6, 6.2, 6.8), glow=(150, 190, 170), legs=True, arms=True, ribs=True, foot=True):
    """Nothing but what does not rot. k: how stout the bones are."""
    R = Man({"bo": ((196, 186, 158), "bone"), "boD": ((150, 138, 112), "bone"), "hol": ((34, 28, 30), "flesh2"), **pal}, hip, hx, sh, sx, arm, neck, nz); b = "body"; z = nz * 0.5; a, f = arm; m = hip * 0.5
    R.box(b, (0, hip + 0.3, 0), (5.0 * k, 1.9, 2.8 * k), "bo"); [(R.box(b, (2.0 * s * k, hip + 1.3, 0), (2.4 * k, 2.8, 3.0 * k), "bo", (0, 0, -18 * s)), R.box(b, (1.2 * s, hip - 1.0, -0.4), (1.5, 1.6, 1.9), "boD", (0, 0, 14 * s))) for s in L_R]; n = 6
    for i in range(n): yy = hip + 2.0 + (sh - hip - 1.6) * i / (n - 1); R.box(b, (0, yy, 0.9 + 0.3 * math.sin(i)), (1.6 * k, 1.4, 1.8 * k), "bo" if i % 2 else "boD"); R.lock(b, (0, yy, 1.7), (0, -0.4, 1), 1.0, 0.8, 0.4, "boD", n=1)
    if ribs:
        for i in range(4): yy = sh - 1.0 - 1.9 * i; r = (3.9 - 0.30 * abs(i - 1)) * (0.92 + 0.08 * k); [(R.box(b, (r * 0.52 * s, yy + 0.2, 1.9), (r * 0.9, 1.0 * k, 0.9), "bo", (0, 14 * s, -8 * s)), R.box(b, (r * s, yy - 0.4, 0.0), (0.9, 1.0 * k, 3.8), "bo", (14, 0, 0)), R.box(b, (r * 0.62 * s, yy - 1.0, -2.1), (r * 0.72, 0.9 * k, 0.9), "bo", (0, -12 * s, 10 * s))) for s in L_R]
        R.box(b, (0, sh - 3.4, -2.5), (1.3, 5.6, 0.8), "boD"); R.box(b, (0, sh + 0.3, -0.9), (sx * 1.7, 0.9, 1.1), "bo"); [R.box(b, (3.4 * s, sh - 1.4, 2.3), (2.8, 3.6, 0.6), "boD", (0, 0, 12 * s)) for s in L_R]
    R.box(b, (0, neck - 0.6, nz * 0.4), (1.5, 2.4, 1.6), "boD")
    for sd, s in SD:
        if legs:
            g, q = f"leg_{sd}", f"leg_{sd}_jt"; x = hx * s; R.soft(g, (x, hip - 0.6, 0), (2.1 * k,) * 3, "bo"); R.box(g, (x, hip * 0.75, 0), (1.4 * k, m - 0.4, 1.5 * k), "bo"); R.soft(g, (x, m + 0.3, -0.2), (2.3 * k, 1.7, 2.4 * k), "boD"); R.box(q, (x - 0.3 * s, m * 0.5 + 0.6, 0.1), (1.2 * k, m - 0.6, 1.3 * k), "bo"); R.box(q, (x + 0.7 * s * k, m * 0.5 + 0.7, 0.4), (0.6 * k, m - 1.0, 0.7 * k), "boD")
            if foot: R.box(q, (x, 0.9, 0.1), (1.9 * k, 1.5, 2.6 * k), "boD"); [R.box(q, (x + 0.8 * i * k, 0.5, -2.1 * k), (0.6 * k, 0.8, 2.8 * k), "bo", (0, -9 * i, 0)) for i in (-1, 0, 1)]
        if arms:
            g, q = f"arm_{sd}", f"arm_{sd}_jt"; X = sx * s; y = sh - a; R.soft(g, (X, sh, z), (2.1 * k,) * 3, "bo"); R.box(g, (X, sh - a * 0.5, z), (1.3 * k, a, 1.4 * k), "bo"); R.soft(g, (X, y + 0.2, z), (1.9 * k, 1.5, 2.0 * k), "boD"); R.box(q, (X - 0.4 * s * k, y - f * 0.44, z), (0.8 * k, f * 0.84, 0.9 * k), "bo"); R.box(q, (X + 0.5 * s * k, y - f * 0.44, z), (0.8 * k, f * 0.84, 0.9 * k), "boD"); R.box(q, (X, y - f + 0.8, z - 0.2), (1.9 * k, 1.6, 1.9 * k), "bo"); [R.box(q, (X + 0.75 * i * k, y - f - 0.6, z - 0.9), (0.55 * k, 2.2, 0.7 * k), "bo", (24, 0, 0)) for i in (-1, 0, 1)]
    if skull: deadhead(R, (0, neck + 0.9 + size[1] / 2, nz), size, glow)
    return R
def deadhead(R, c, size=(6.6, 6.2, 6.8), glow=(150, 190, 170), b="head", jaw="jaw", bo="bo", boD="boD", hol="hol", drop=0.0):
    """A skull with the jaw hung apart."""
    x, y, z = c; w, h, d = size; F = z - d / 2; col = tuple(R.pal[bo][0]); R.soft(b, (x, y + h * 0.10, z + 0.2), (w, h * 0.86, d), bo); R.soft(b, (x, y + h * 0.42, z + 0.4), (w * 0.78, h * 0.22, d * 0.80), bo); R.box(b, (x, y - h * 0.26, F + d * 0.20), (w * 0.66, h * 0.34, d * 0.42), bo); R.box(b, (x, y + h * 0.20, F + 0.05), (w * 0.94, h * 0.14, 0.8), bo)
    for s in L_R:
        R.box(b, (x + w * 0.22 * s, y - h * 0.02, F - 0.02), (w * 0.27, h * 0.25, 0.6), hol); R.box(b, (x + w * 0.42 * s, y - h * 0.14, F + d * 0.16), (w * 0.14, h * 0.13, d * 0.34), boD)
        if glow is not None: R.pal["gl_"] = (tuple(glow), "lit"); R.box(b, (x + w * 0.22 * s, y - h * 0.03, F - 0.25), (w * 0.11, h * 0.11, 0.4), "gl_")
    R.box(b, (x, y - h * 0.17, F - 0.02), (w * 0.13, h * 0.14, 0.5), hol); n = 4; [R.box(b, (x + (i - (n - 1) / 2) * w * 0.14, y - h * 0.42, F + 0.05), (w * 0.11, h * 0.13, 0.6), bo) for i in range(n)]
    J = R.bone(jaw, b, (x, y - h * 0.36, z + d * 0.1)) if jaw and jaw not in R.bones else jaw or b; R.box(J, (x, y - h * 0.60 - drop, F + d * 0.24), (w * 0.62, h * 0.17, d * 0.50), boD); [R.box(J, (x + w * 0.31 * s, y - h * 0.44 - drop * 0.5, z - d * 0.02), (w * 0.10, h * 0.34, d * 0.24), boD) for s in L_R]; [R.box(J, (x + (i - 1) * w * 0.15, y - h * 0.50 - drop, F + 0.10), (w * 0.11, h * 0.10, 0.5), bo) for i in range(3)]
# ---------------------------------------------------------------- beasts
def cat(pal, leg=10.0, g=1.0, head=1.0, iris="iris", fang=1.6, whisk=True, spots=None):
    """A great cat, long and low: shoulder-blades above the back, a short square muzzle."""
    y = leg; R = Beast({"nose": ((72, 46, 48), "flesh2"), "gum": ((112, 52, 56), "flesh2"), "iris": ((206, 176, 80), "lit"), "whk": ((170, 164, 158), "quill"), **pal}, (0, y, 0), (2.8 * g, y, -6.0, y * 0.47), (2.7 * g, y - 0.2, 7.0, y * 0.47), (0, y + 2.6, -8.6), (0, y + 2.2, 9.6)); b, h = "body", "head"
    R.soft(b, (0, y + 1.0, -5.0), (7.0 * g, 7.2 * g, 7.4), "fur"); R.soft(b, (0, y + 1.0, 1.4), (6.0 * g, 5.8 * g, 8.0), "fur"); R.soft(b, (0, y + 1.1, 7.0), (6.6 * g, 6.6 * g, 6.0), "fur"); R.soft(b, (0, y - 1.8 * g, 0.4), (4.2 * g, 1.8, 11.0), "bel"); R.soft(b, (0, y + 4.3 * g, 1.6), (3.0 * g, 1.2, 13.0), "furD"); R.soft(b, (0, y + 2.6, -8.6), (5.2 * g, 5.4 * g, 4.4), "fur", (-20, 0, 0)); [R.soft(b, (2.2 * s * g, y + 4.5 * g, -5.6), (2.0, 2.0, 4.2), "furD", (0, 0, -12 * s)) for s in L_R]
    k = head; c = (0, y + 4.3, -11.8); q = lambda *p: (c[0] + p[0] * k, c[1] + p[1] * k, c[2] + p[2] * k); z = lambda *v: tuple(a * k for a in v)
    R.soft(h, c, z(6.0, 5.2, 5.4), "fur"); R.soft(h, q(0, 2.3, 0.2), z(4.4, 1.2, 4.0), "furD"); R.soft(h, q(0, -0.9, -3.3), z(3.9, 2.6, 2.6), "bel"); R.box(h, q(0, 0.7, -3.2), z(1.9, 1.4, 2.8), "fur", (14, 0, 0)); R.box(h, q(0, 0.2, -4.7), z(1.6, 1.0, 0.6), "nose"); R.bone("jaw", h, q(0, -1.9, -0.6)); R.soft("jaw", q(0, -2.5, -2.8), z(3.0, 1.1, 3.2), "bel"); R.box("jaw", q(0, -2.0, -3.0), z(2.4, 0.4, 2.8), "gum")
    for s in L_R:
        eyeball(R, h, q(2.1 * s, 0.9, -2.4), 1.35 * k, iris, "furD", s); R.soft(h, q(2.3 * s, 3.0, 0.6), z(2.0, 2.0, 1.0), "furD", (0, -12 * s, -14 * s)); R.box(h, q(2.3 * s, 2.9, 0.1), z(1.1, 1.2, 0.3), "nose", (0, -12 * s, -14 * s)); R.soft(h, q(2.5 * s, -1.4, -0.4), z(2.0, 3.0, 3.0), "fur", (0, 0, -8 * s)); R.curve(h, q(1.1 * s, -1.9, -4.2), aim(0, -1, 0.1), 2, fang * k * 0.62, 0.7, 0.3, (10, 0, 0), "tooth")
        if whisk: [R.spar(h, q(1.6 * s, -0.9 - 0.4 * i, -4.0), aim(s, 0.12 - 0.22 * i, -0.15), 3.0 * k, 0.2, "whk") for i in range(2)]
    R.leg("f", "fur", "furD", "furD", 2.4 * g, 3.3 * g, 3, 3.0 * g, 1.3, out=0.3); R.leg("b", "fur", "furD", "furD", 2.4 * g, 3.8 * g, 3, 2.9 * g, 1.3, out=0.3); R.curve("tail", (0, y + 2.4, 9.4), aim(0, -0.35, 1), 7, 2.1, 1.9 * g, 1.3, (-13, 3, 0), "fur")
    R.y_, R.q, R.k = y, q, k; return R
def crab(pal, W=13.0, D=9.4, H=4.2, y=6.0, reach=11.0, rise=7.2, leg=1.9, claws=(1.0, 0.72), stalk=2.6, nleg=4, bump=True):
    from field_a import spider
    R = spider({"band": ((120, 110, 110), "chitin"), "iris": ((36, 32, 40), "flesh2"), "wh": ((206, 200, 186), "flesh2"), **pal}, ab=(0.4, 0.4, 0.4), th=(0.4, 0.4, 0.4), rise=rise, reach=reach, w=(leg, leg * 0.5), y=y - 1, eyes=0, hair=False, fang=0.4); b, h = "body", "head"
    for bn in (b, h): R.bones[bn]["cubes"].clear()
    R.soft(b, (0, y, 0.4), (W, H, D), "sh"); R.soft(b, (0, y + H * 0.46, 0.6), (W * 0.77, H * 0.45, D * 0.78), "sh"); R.soft(b, (0, y - H * 0.52, 0.2), (W * 0.82, H * 0.43, D * 0.84), "bel"); R.soft(h, (0, y, -D * 0.5), (W * 0.52, H * 0.76, 1.8), "sh"); R.box(h, (0, y - 1.4, -D * 0.5 - 1), (3.0, 1.6, 0.8), "bel"); [R.box(h, (0.8 * s, y - 1.8, -D * 0.5 - 1.3), (0.9, 1.7, 0.5), "shD", (0, 0, 10 * s)) for s in L_R]
    if bump: [R.lock(b, (W * 0.46 * s, y + 0.3, -D * 0.32 + D * 0.23 * i), (s, 0.15, -0.3 + 0.3 * i), 1.8, 1.4, 0.5, "shD", n=1) for s in L_R for i in range(4)]
    for sd, s in SD:
        e = y + H * 0.5 + stalk; R.box(h, (W * 0.13 * s, y + H * 0.4 + stalk * 0.4, -D * 0.5 - 0.1), (0.9, stalk + 0.4, 0.9), "sh", (-8, 0, -6 * s)); R.soft(h, (W * 0.145 * s, e, -D * 0.5 - 0.3), (1.9,) * 3, "wh"); R.box(h, (W * 0.145 * s, e, -D * 0.5 - 1.3), (1.0, 1.2, 0.4), "iris")
        g = claws[0 if s > 0 else 1]
        if g: c = R.bone(f"claw_{sd}", b, (W * 0.38 * s, y, -D * 0.42)); R.spar(c, (W * 0.38 * s, y - 0.4, -D * 0.4), aim(0.9 * s, 0.1, -0.7), 3.6, 1.9, "leg"); p = (W * 0.38 * s + 2.6 * s, y + 0.2, -D * 0.4 - 3.6); R.soft(c, p, (3.9 * g, 4.4 * g, 4.6 * g), "sh", (0, 14 * s, 0)); R.curve(c, (p[0] - 0.2 * s, p[1] + 1.2 * g, p[2] - 1.9 * g), aim(-0.10 * s, 0.25, -1), 3, 1.7 * g, 2.0 * g, 0.7, (17, 0, 0), "shD"); R.curve(c, (p[0] - 0.2 * s, p[1] - 1.1 * g, p[2] - 1.9 * g), aim(-0.10 * s, -0.2, -1), 2, 1.9 * g, 1.5 * g, 0.6, (-16, 0, 0), "bel")
    R.W, R.D_, R.H_, R.Y = W, D, H, y; return R
def raptor(pal, span=(7.4, 10.6), g=1.0, n=(4, 6), beak=1.0, neck=0.0, legs=True, crest=True, tail=7.4, hk=1.0, hooked=True):
    """A bird of prey in the air. neck: how far it is stretched."""
    R = Body({"beak": ((74, 68, 66), "thorn"), "cere": ((190, 144, 58), "flesh2"), "foot": ((172, 132, 62), "scales"), "iris": ((218, 154, 48), "lit"), "claw": ((40, 36, 38), "thorn"), **pal}); b, h = "body", "head"; R.bone(b, "root", (0, 12, 0)); R.bone(h, b, (0, 14, -3.4)); R.bone("tail", b, (0, 11.6, 5)); N = neck
    R.soft(b, (0, 12.2, -1.0), (6.0 * g, 6.0 * g, 7.0), "br", (14, 0, 0)); R.soft(b, (0, 11.6, 3.2), (4.8 * g, 4.4 * g, 4.8), "brD", (10, 0, 0)); R.soft(b, (0, 10.6, -1.2), (4.8 * g, 3.9 * g, 6.6), "pale", (14, 0, 0)); R.soft(b, (0, 14.0 + N * 0.2, -3.0 - N * 0.3), (4.6 * g, 4.2 + N * 0.5, 3.2 * g), "nape", (24, 0, 0))
    if N: R.spar(h, (0, 14.4, -3.6), aim(0, 0.8, -0.6), N + 2.2, 2.4, "nape")
    c = A(0, 16.2 + N * 0.8, -5.0 - N * 0.6); q = lambda *p: tuple(c + A(*p) * hk); z = lambda *v: tuple(a * hk for a in v); R.soft(h, tuple(c), z(4.0, 3.8, 4.4), "nape"); R.soft(h, q(0, 1.2, 0.2), z(3.0, 1.0, 3.8), "nape"); R.box(h, q(0, -0.1, -2.5), z(1.7, 1.7, 1.2), "cere"); R.curve(h, q(0, 0.1, -2.8), aim(0, 0.05, -1), 3, 1.2 * beak * hk, 1.6 * hk, 0.6, (34 if hooked else 3, 0, 0), "beak"); R.bone("jaw", h, q(0, -1.0, -1.8)); R.box("jaw", q(0, -1.2, -2.5 - 0.4 * beak), z(1.1, 0.6, 1.5 * beak), "beak")
    for s in L_R:
        eyeball(R, h, q(1.75 * s, 0.5, -1.3), 1.2 * hk, lid="brD", out=s)
        if crest: R.lock(h, q(1.0 * s, 1.0, 2.0), (0.3 * s, 0.1, 1), 2.6 * hk, 1.4 * hk, 0.7, "nape", (14, 0, 0), 2, 0.6)
    bird(R, (2.6 * g, 14.2, -1.6), None, "br", None, "q2", "q1", "tip", span, n=n)
    for i in range(5): R.spar("tail", (0.8 * (i - 2), 11.8 - 0.08 * abs(i - 2), 4.6), aim(0.16 * (i - 2), -0.12, 1), tail - 0.5 * abs(i - 2), 1.7, ("q1", "q2")[i % 2], 0.4)
    R.soft("tail", (0, 11.9, 6.0), (4.0, 1.3, 3.4), "brD")
    if legs:
        for sd, s in SD: u = R.bone(f"leg_{sd}", b, (1.7 * s, 9.6, 1)); R.soft(u, (1.7 * s, 8.8, 0.8), (2.2, 3.4, 2.8), "brD", (-10, 0, 0)); R.box(u, (1.7 * s, 6.7, 0.2), (1.0, 2.2, 1.1), "foot"); [(R.lock(u, (1.7 * s + 0.4 * i, 6.0, -0.2), (0.5 * i, -0.4, -1), 1.7, 0.8, 0.6, "foot", n=1), R.lock(u, (1.7 * s + 0.95 * i, 5.4, -1.6), (0.2 * i, -1, -0.5), 1.4, 0.6, 0.25, "claw", n=1)) for i in (-1, 0, 1)]; R.lock(u, (1.7 * s, 6.0, 0.6), (0, -0.6, 1), 1.8, 0.7, 0.3, "claw", n=1)
    R.c_, R.q = c, q; return R
def dragonhead(R, c, k=1.0, sk="sk", skD="skD", bel="bel", horn="horn", iris="iris", snout=5.0, horns=2, hl=5.0, h="head", brow=True, teeth=True, frill=0):
    """Long jaws, heavy brow, horns swept back."""
    c = A(*c); q = lambda *p: tuple(c + A(*p) * k); z = lambda *v: tuple(a * k for a in v); R.pal.setdefault("gum", ((118, 52, 48), "flesh2")); R.soft(h, q(0, 0, 0), z(5.4, 4.6, 5.0), sk); R.soft(h, q(0, -0.2, -2.0 - snout * 0.5), z(3.8, 2.8, snout), sk, (5, 0, 0)); R.soft(h, q(0, 1.1, -1.8 - snout * 0.46), z(2.2, 1.0, snout * 0.9), skD, (8, 0, 0)); R.soft(h, q(0, 2.3, 0), z(3.8, 1.2, 4.2), skD); [R.box(h, q(0.9 * s, 0.9, -1.7 - snout), z(0.9, 1.1, 1.3), skD, (0, 0, -18 * s)) for s in L_R]
    R.bone("jaw", h, q(0, -1.6, -0.6)); R.soft("jaw", q(0, -2.5, -1.6 - snout * 0.44), z(3.4, 1.3, snout * 0.98), bel, (7, 0, 0)); R.box("jaw", q(0, -1.9, -1.6 - snout * 0.44), z(2.6, 0.4, snout * 0.86), "gum", (7, 0, 0))
    for s in L_R:
        eyeball(R, h, q(2.2 * s, 0.9, -1.9), 1.35 * k, iris, skD if brow else None, s)
        if brow: R.lock(h, q(2.0 * s, 1.9, -2.2), (0.5 * s, 0.6, 1), 2.4 * k, 1.4 * k, 0.5, skD, n=1)
        for i in range(horns): R.curve(h, q((1.5 + 0.9 * i) * s, 2.0 - 1.5 * i, 1.6), aim((0.35 + 0.3 * i) * s, 0.55 - 0.4 * i, 1), 4, hl * k * (1 - 0.35 * i) / 3.4, (1.6 - 0.4 * i) * k, 0.4, (-9, 0, 0), horn)
        if teeth: [R.box(h, q(1.45 * s * (1 - 0.06 * i), -1.6, -2.2 - snout * 0.24 * (i + 0.6)), z(0.45, 1.1 if i % 2 else 0.8, 0.5), "tooth") for i in range(4)]; [R.box("jaw", q(1.3 * s, -1.5 - 0.1 * i, -2.0 - snout * 0.27 * (i + 0.8)), z(0.4, 0.9, 0.45), "tooth") for i in range(3)]
        for i in range(frill): R.lock(h, q(2.5 * s, 0.6 - 1.1 * i, 1.6), (s, 0.4 - 0.5 * i, 0.9), 3.4 * k, 1.4 * k, 0.5, skD, n=2, t=0.6)
    return q
def wyvern(pal, span=(9.0, 13.0), g=1.0, neck=6.0, tail=6, hk=1.0, snout=5.0, horns=2, hl=5.0, spine="horn", drop=9.0, n=4, tip="horn", frill=0, lift=0.55, legs=1.0):
    R = Body({"horn": ((70, 60, 58), "thorn"), "iris": ((214, 160, 60), "lit"), **pal}); b, h = "body", "head"; R.bone(b, "root", (0, 12, 0)); R.soft(b, (0, 12.2, -1.4), (6.4 * g, 6.2 * g, 7.4), "sk", (16, 0, 0)); R.soft(b, (0, 11.2, 3.6), (5.0 * g, 4.8 * g, 5.6), "sk", (8, 0, 0)); R.soft(b, (0, 10.4, -1.2), (4.6 * g, 3.8 * g, 8.0), "bel", (14, 0, 0)); R.soft(b, (0, 15.0 * (0.9 + 0.1 * g), -1.0), (3.0 * g, 1.2, 8.0), "skD", (14, 0, 0)); P = A(0, 14.0, -4.4); m = 4
    R.bone(h, b, tuple(P))
    for i in range(m): u = (i + 0.5) / m; p = P + A(0, neck * 0.72 * u ** 0.8, -neck * 0.78 * u); w = (4.4 - 1.5 * u) * g; R.soft(h, tuple(p), (w, w, neck / m + 1.8), "sk", (40 - 46 * u, 0, 0)); R.soft(h, tuple(p + A(0, -w * 0.42, -0.2)), (w * 0.6, w * 0.3, neck / m + 1.6), "bel", (40 - 46 * u, 0, 0)); spine and R.lock(h, tuple(p + A(0, w * 0.45, 0.3)), (0, 0.9, 0.9), 1.9, 1.0, 0.3, spine, n=1)
    c = P + A(0, neck * 0.78 + 0.6, -neck * 0.82 - 1.4); R.q = dragonhead(R, c, hk, snout=snout, horns=horns, hl=hl, frill=frill); R.c_ = c
    if spine: [R.lock(b, (0, 15.2 * (0.9 + 0.1 * g) - 0.5 * i, -3.0 + 2.1 * i), (0, 0.9, 0.9), 2.2, 1.2, 0.35, spine, n=1) for i in range(4)]
    R.bone("tail", b, (0, 11.4, 5.6)); p = A(0, 11.2, 6.2); w = 3.6 * g
    for i in range(tail): d = A(0.10 * math.sin(i * 1.0), -0.34 + 0.10 * i, 1); d = d / np.linalg.norm(d); L = 2.9 * (0.9 + 0.1 * g); k = w * (1 - i / (tail + 1.2)); R.soft("tail", tuple(p + d * L / 2), (k, k, L + 0.8), "sk" if i % 2 == 0 else "skD", aim(*d) if False else (-math.degrees(math.atan2(d[1], d[2])) * -1, 0, 0)); spine and i % 2 == 0 and R.lock("tail", tuple(p + d * L / 2 + A(0, k * 0.45, 0)), (0, 0.9, 0.9), 1.5, 0.9, 0.3, spine, n=1); p = p + d * L
    if tip: [R.lock("tail", tuple(p), (0.7 * s, 0.1, 1), 3.2, 1.6, 0.4, tip, n=2, t=0.6) for s in L_R]
    for sd, s in SD:
        u = R.bone(f"leg_{sd}", b, (1.9 * s * g, 9.8, 2)); R.soft(u, (2.0 * s * g, 8.6, 1.8), (2.8 * legs, 4.4, 3.6 * legs), "sk", (-14, 0, 0)); R.soft(u, (2.0 * s * g, 5.8, 2.2), (1.6 * legs, 3.6, 1.8 * legs), "skD", (16, 0, 0)); [(R.lock(u, (2.0 * s * g + 0.5 * i, 4.2, 1.6), (0.5 * i, -0.3, -1), 2.2, 1.0, 0.7, "skD", n=1), R.lock(u, (2.0 * s * g + 1.2 * i, 3.6, -0.3), (0.1 * i, -1, -0.6), 1.5, 0.6, 0.25, "horn", n=1)) for i in (-1, 0, 1)]; R.lock(u, (2.0 * s * g, 4.2, 2.6), (0, -0.5, 1), 1.9, 0.8, 0.3, "horn", n=1)
    batwing(R, (2.9 * g, 14.4, -2.4), span, "web", "skD", "horn", drop, n, lift); return R
def snake(pal, W=(2.0, 3.4, 4.6, 5.2, 4.6), y=2.0, band=True, crest=None, belly="bel", tip=4, hump=0.0):
    """Five lengths, the head put on by another hand. Returns the Body; R.par, R.z0: what the head hangs on, and where."""
    R = Body({"iris": ((208, 168, 60), "lit"), **pal}); R.need = (); Z = (13.0, 8.0, 3.0, -2.0, -7.0); par = "root"; u = lambda c: hump * max(0.0, math.cos((c - 2) * 0.32)) 
    for i, (z, w) in enumerate(zip(Z, W)):
        n = R.bone(f"seg_{i + 1}", par, (0, y, z)); par = n; w0 = W[i - 1] if i else 1.0
        if i == 0: [R.soft(n, (0, W[0] * 0.74 - 0.2 * k, 9.6 + 2.4 * k), (W[0] * 1.1 - W[0] * 0.24 * k, W[0] * 1.0 - W[0] * 0.2 * k, 2.9), "sk" if k % 2 == 0 else "skD") for k in range(tip)]
        for k in range(2): q = w0 + (w - w0) * (k + 1) / 2; c = z - 1.25 - 2.5 * k; (i or k) and R.soft(n, (0, q * 0.50, c), (q, q * 0.92, 2.9), "sk" if k or not band else "skD"); R.box(n, (0, 0.35, c), (q * 0.62, 0.6, 2.8), belly); R.soft(n, (0, q * 0.93, c), (q * 0.44, 0.6, 2.7), "skD"); crest and R.lock(n, (0, q * 0.95, c), (0, 1, 0.8), crest[1] * (0.6 + 0.12 * i), 1.3, 0.4, crest[0], n=1, t=0.7)
    R.par, R.W = par, W; return R
def drac(pal, y=9.0, g=1.0, neck=(0, 13.0, -10.0), tail=6, spine="horn", legw=3.2, claws=3):
    """Four legs, scales, a tail as long as the rest of it."""
    R = Beast({"horn": ((70, 60, 58), "thorn"), "bel": ((176, 146, 100), "belly"), "iris": ((220, 160, 60), "lit"), **pal}, (0, y, 0), (3.6 * g, y - 0.4, -5.6, y * 0.47), (3.5 * g, y - 0.6, 6.0, y * 0.47), (0, y + 3.0, -7.4), (0, y + 1.0, 8.4)); b = "body"; R.soft(b, (0, y + 1.2, -4.0), (9.0 * g, 8.0 * g, 8.4), "sk"); R.soft(b, (0, y + 0.8, 3.6), (8.2 * g, 7.4 * g, 9.0), "sk"); R.soft(b, (0, y - 2.5 * g, -0.6), (6.0 * g, 1.8, 13.0), "bel"); R.soft(b, (0, y + 4.8 * g, 0), (4.4 * g, 1.5, 15.0), "skD")
    if spine: [R.lock(b, (0, y + 5.2 * g - 0.10 * (i - 2) ** 2, -6.4 + 2.5 * i), (0, 0.9, 0.9), 2.6, 1.5, 0.4, spine, n=1) for i in range(6)]
    P = A(0, y + 2.4, -7.0); N = A(*neck)
    for i in range(3): u = (i + 0.6) / 3; p = P + (N + A(0, 0, 2.0) - P) * u; w = (6.2 - 1.6 * u) * g; R.soft("head", tuple(p), (w, w, 3.6), "sk", (22, 0, 0)); R.soft("head", tuple(p + A(0, -w * 0.4, -0.3)), (w * 0.62, w * 0.3, 3.4), "bel", (22, 0, 0)); spine and R.lock("head", tuple(p + A(0, w * 0.46, 0.4)), (0, 0.9, 0.9), 2.0, 1.2, 0.4, spine, n=1)
    p = A(0, y + 1.0, 8.0); w = 5.2 * g
    for i in range(tail): d = A(0.16 * math.sin(i * 1.1), -0.46 + 0.10 * i, 1); d = d / np.linalg.norm(d); k = w * (1 - i / (tail + 1.0)); R.soft("tail", tuple(p + d * 1.5), (k, k * 0.94, 3.9), "sk" if i % 2 == 0 else "skD", (math.degrees(math.atan2(d[1], d[2])), 0, 0)); spine and R.lock("tail", tuple(p + d * 1.5 + A(0, k * 0.44, 0)), (0, 0.9, 0.9), 1.9 - 0.15 * i, 1.1, 0.3, spine, n=1); p = p + d * 3.0
    R.tipz = p; R.leg("f", "sk", "skD", "skD", legw * g, legw * 1.36 * g, claws, legw * 1.2 * g, 1.5, out=0.5); R.leg("b", "sk", "skD", "skD", legw * g, legw * 1.55 * g, claws, legw * 1.15 * g, 1.5, out=0.4); return R
