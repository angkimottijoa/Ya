// Water (and a dragon) that goes where you go. `Ribbon`: the Azure coil's own water (the painting, the three strands and the
// widths of tools/coil3d.py) laid arc by arc (bw:azure_arc) where a point has really been. `Stream`: a jointed model (the Azure
// Dragon, tools/dragon3d.py) whose head is put somewhere new every tick and whose body bends along the way it went.
// Neither has a path of its own: run, turn, jump, fall, and they follow through all of it.
import { CFG } from "./config.js";
import { alive, facing, rightOf, after, now, knock, waterBit } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
export const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
export const sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const len = v => Math.hypot(v.x, v.y, v.z);
export const nrm = v => { const l = len(v) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
export const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });
export const solidAt = (dim, q) => { try { const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) }); return !!b && !b.isAir && !b.isLiquid; } catch { return false; } };
/** The ground under `p` (at most `deep` down). */
export function groundY(dim, p, deep = 12) { let y = Math.floor(p.y); for (let k = 0; k < deep; k++, y--) if (solidAt(dim, { x: p.x, y: y - 0.5, z: p.z })) return y; return Math.floor(p.y); }

export const foam = waterBit;

const face3 = pl => ({ ...facing(pl), y: 0 }), right3 = f => ({ ...rightOf(f), y: 0 });
const TAU = 2 * Math.PI, KEYS = 7;
/**
 * The model takes its bends at KEYS points and runs them straight between (joint i: tools/dragon3d.py, "follow"). This finds the
 * points' values from every joint's own wanted bend, so that what adds up down the chain - where each part of it lies - is as near
 * as it can be: least squares on the summed bends. Worked out once for each length of beast.
 */
const FIT = new Map();
function fitter(J) {
  if (FIT.has(J)) return FIT.get(J);
  const H = [], N = KEYS; for (let i = 0; i < J; i++) { const j = Math.min(N - 2, Math.floor(i * (N - 1) / J)), w = (i - j * J / (N - 1)) / (J / (N - 1)), r = Array(N).fill(0); r[j] = 1 - w; r[j + 1] += w; H.push(r); }
  const S = []; H.forEach((r, i) => S.push(r.map((v, c) => v + (i ? S[i - 1][c] : 0))));                       // (summed down the chain)
  const M = Array.from({ length: N }, (_, a) => Array.from({ length: 2 * N }, (_, b) => b < N ? S.reduce((s, r) => s + r[a] * r[b], 0) + (a === b ? 0.6 : 0) : +(b - N === a)));
  for (let a = 0; a < N; a++) { const d = M[a][a]; for (let b = 0; b < 2 * N; b++) M[a][b] /= d; for (let r = 0; r < N; r++) if (r !== a) { const f = M[r][a]; for (let b = 0; b < 2 * N; b++) M[r][b] -= f * M[a][b]; } }
  const P = Array.from({ length: N }, (_, a) => { const row = Array(J).fill(0); let t = 0; for (let i = J - 1; i >= 0; i--) { for (let b = 0; b < N; b++) t += M[a][b + N] * S[i][b]; row[i] = t; } return row; });
  FIT.set(J, P); return P;
}
export class Stream {
  /** `id`: the model; `joints` of it, `joint` blocks long each at size 1; `size`; it begins at `p`. */
  constructor(dim, id, p, { size = 0.5, joints = 36, joint = 0.5, dragon = false } = {}) {
    Object.assign(this, { dim, id, size, joints, joint, dragon, emerge: 0, shed: 0, pitch: 0, gape: 0, beat: 0, swim: id === "bw:azure_dragon" || id === "bw:black_dragon" ? 1 : 0, hist: [], head: { ...p }, way: { x: 0, y: 0, z: 1 }, step: 0 });
    try { this.ent = dim.spawnEntity(id, p); this.set("bw:size", size); this.set("bw:emerge", 0); if (dragon) { this.set("bw:flat", 1); this.set("bw:sway", 0.25); } } catch { this.ent = null; }
  }
  set(k, v) { try { this.ent?.setProperty(k, v); } catch { /* an older pack */ } }
  /** The point `back` blocks behind the head, along the way it has come (before its beginning: straight on back). */
  behind(back) {
    const H = this.hist, L = H[H.length - 1].s, s = L - back;
    if (s <= H[0].s) { const d = H.length > 1 ? nrm(sub(H[1].p, H[0].p)) : this.way; return add(H[0].p, d, s - H[0].s); }
    let lo = 0, hi = H.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (H[m].s <= s) lo = m; else hi = m; }
    // (a curve through the points it has been at, not a string of straight lines: no corner ever runs down the body)
    const p0 = H[Math.max(0, lo - 1)].p, p1 = H[lo].p, p2 = H[hi].p, p3 = H[Math.min(H.length - 1, hi + 1)].p, t = (s - H[lo].s) / Math.max(1e-6, H[hi].s - H[lo].s), t2 = t * t, t3 = t2 * t;
    const c = k => 0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t3);
    return { x: c("x"), y: c("y"), z: c("z") };
  }
  /**
   * The same, with its swimming: a wave of its own that runs down the body from the neck to the tail, wider the further back, faster than it flies itself - so
   * that it drives itself along through the air, and is not drawn along a rail after its head. (None at the head; none where it goes straight up or down.)
   */
  lay(back) {
    const p = this.behind(back); if (!this.swim) return p;
    const long = this.joints * this.joint * this.size, u = Math.max(0, Math.min(1, back / long)), a = this.behind(Math.max(0, back - 0.8 * this.size)), b = this.behind(back + 0.8 * this.size), t = nrm(sub(a, b)), h = Math.hypot(t.x, t.z);
    const A = 1.15 * this.size * this.swim * u ** 1.1 * Math.min(1, Math.max(0, (h - 0.15) * 2)), w = TAU * back / (0.72 * long) - this.beat; if (A < 0.01) return p;
    const side = A * Math.sin(w) / Math.max(h, 0.15); return { x: p.x - t.z * side, y: p.y + 0.38 * A * Math.sin(w * 0.5 + 0.9) * u, z: p.z + t.x * side };
  }
  /** Where its body is, `u` of the way back from its head (0..1). */
  body(u) { return this.hist.length ? this.lay(Math.min(this.hist.at(-1).s - this.hist[0].s, u * this.joints * this.joint * this.size)) : this.head; }
  /** Its head goes to `p`; the body follows the way it went. */
  go(p) {
    const d = sub(p, this.head), l = len(d);
    if (l > 0.03) {
      const H = this.hist; if (!H.length) H.push({ s: 0, p: { ...this.head } });
      H.push({ s: H[H.length - 1].s + l, p: { ...p } });
      const keep = this.joints * this.joint * this.size + 6; while (H.length > 3 && H[H.length - 1].s - H[1].s > keep) H.shift();
      if (this.emerge < 99) { this.emerge += l / (this.joint * this.size); if (this.emerge > this.joints + 1) this.emerge = 99; }
      this.way = nrm(d); this.head = { ...p };
    }
    this.beat += 0.13 + 0.09 * Math.min(2, l); this.step = l; this.draw(); return this;             // (the harder it flies, the faster it beats)
  }
  /** Which way the head looks: smoothed, and - flying nearly straight up or down, when "which way round" says nothing - kept as it was. */
  aim() {
    const seg = this.joint * this.size, w = this.hist.length > 1 ? nrm(sub(this.head, this.behind(Math.max(0.6, 2.2 * seg)))) : this.way, h = Math.hypot(w.x, w.z), el = Math.atan2(w.y, h);
    let az = this.az ?? Math.atan2(w.z, w.x); const seen = Math.atan2(w.z, w.x); let t = seen - az; while (t > Math.PI) t -= TAU; while (t < -Math.PI) t += TAU;
    const far = Math.abs(t) > 1.7 && Math.abs(el) > 0.9;                                  // (gone over the top: it is upside down now, not turned about)
    if (this.az === undefined) az = seen; else if (!far) az += t * Math.min(1, Math.max(0, (h - 0.08) * 2.2));
    this.bank = (this.bank ?? 0) + (Math.max(-(this.banks ?? 38), Math.min(this.banks ?? 38, t * 57.3 * 2.6)) - (this.bank ?? 0)) * 0.13;
    this.az = az; this.el = el;
  }
  /** The bends (degrees a joint) at KEYS points down the body that lay it, as nearly as can be, along the way it has come. */
  bends() {
    const J = this.joints, seg = this.joint * this.size, fit = fitter(J), K = CFG.DRAGON_COIL;
    // the head's own frame; then joint by joint back down the body: which way is the next one, seen from this one
    const ca = Math.cos(this.az), sa = Math.sin(this.az), ce = Math.cos(this.el), se = Math.sin(this.el);
    let F = { x: ca * ce, y: se, z: sa * ce }, Lf = { x: sa, y: 0, z: -ca }, p = this.head, k = [], q = [];
    for (let i = 0; i < J; i++) {
      const n = this.lay((i + 1) * seg), v = nrm(sub(p, n)); p = n;
      const U = cross(F, Lf), f = v.x * F.x + v.y * F.y + v.z * F.z, l = v.x * Lf.x + v.y * Lf.y + v.z * Lf.z, u = v.x * U.x + v.y * U.y + v.z * U.z;
      const a = Math.atan2(l, f), e = Math.asin(Math.max(-1, Math.min(1, u)));
      k.push(-a * 57.3); q.push(-e * 57.3);
      Lf = nrm({ x: Lf.x * Math.cos(a) - F.x * Math.sin(a), y: Lf.y * Math.cos(a) - F.y * Math.sin(a), z: Lf.z * Math.cos(a) - F.z * Math.sin(a) }); F = v;
    }
    const at = (row, v) => { let s = 0; for (let i = 0; i < J; i++) s += row[i] * v[i]; return Math.max(-30, Math.min(30, s)); };
    return fit.map(row => [at(row, k) * K, at(row, q)]);
  }
  draw() {
    if (!this.ent) return;
    this.aim(); const yaw = Math.atan2(-Math.cos(this.az), Math.sin(this.az)) * 180 / Math.PI;
    try { this.ent.teleport(this.head, { rotation: { x: 0, y: 0 } }); } catch { this.ent = null; return; }
    this.pitch = Math.max(-90, Math.min(90, -this.el * 57.3));
    this.set("bw:yaw", yaw); this.set("bw:pitch", this.pitch); this.set("bw:size", this.size); this.set("bw:emerge", Math.min(99, this.emerge));
    if (this.dragon) this.set("bw:gape", this.gape); if (this.swim) { this.set("bw:bank", this.bank); this.rush = (this.rush ?? 0) + (Math.max(0, Math.min(1, (this.step - 1.1) / 1.5)) - (this.rush ?? 0)) * 0.4; this.set("bw:rush", this.rush); }      // (its legs trail, the harder it flies)
    if (this.hist.length > 1) this.bends().forEach(([k, q], j) => { this.set(`bw:k${j}`, k); this.set(`bw:q${j}`, q); });
  }
  remove() { try { if (alive(this.ent)) this.ent.remove(); } catch { /* gone */ } this.ent = null; }
}

/** A way through the air: one curve near all of `pts` (a cubic B-spline: neither its direction nor its bend ever jumps), measured along its length. */
export class Way {
  constructor(pts) { this.set(pts); }
  set(pts) {
    const P = [pts[0], pts[0], ...pts, pts.at(-1), pts.at(-1)], N = 20, S = [], L = [0];
    for (let i = 0; i + 3 < P.length; i++) for (let j = 0; j < N; j++) {
      const t = j / N, t2 = t * t, t3 = t2 * t, w = [(1 - t) ** 3 / 6, (3 * t3 - 6 * t2 + 4) / 6, (-3 * t3 + 3 * t2 + 3 * t + 1) / 6, t3 / 6], c = k => w.reduce((s, v, q) => s + v * P[i + q][k], 0);
      S.push({ x: c("x"), y: c("y"), z: c("z") }); if (S.length > 1) L.push(L.at(-1) + len(sub(S.at(-1), S.at(-2))));
    }
    this.S = S; this.L = L; this.length = L.at(-1);
  }
  at(s) { const { S, L } = this; let lo = 0, hi = L.length - 1; if (s <= 0) return S[0]; if (s >= L[hi]) return S[hi]; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (L[m] <= s) lo = m; else hi = m; } const k = (s - L[lo]) / Math.max(1e-6, L[hi] - L[lo]); return add(S[lo], sub(S[hi], S[lo]), k); }
}

/** The water of the Azure coil drawn after a moving point. go(p, out): the point is at p, `out` the way out from the middle it turns about. */
const LIE = -1;                                                       // (which edge of the band is the outer one: the foam's)
export class Ribbon {
  constructor(dim, hold = 0.8) { Object.assign(this, { dim, hold, pts: [], n: 0, arcs: [] }); }
  go(p, out) {
    this.pts.push({ p: { ...p }, out: nrm(out) });
    if (this.pts.length < 3) return;
    const [a, b, c] = this.pts; this.pts = [c]; this.lay(a, b, c);
  }
  /** One arc from a through b to c: the circle through the three, bent into eight joints (tools/coil3d.py arc_models). */
  lay(a, b, c) {
    const chord = sub(c.p, a.p), L = len(chord); if (L < 0.15) return;
    const d = nrm(chord), m = sub(b.p, add(a.p, chord, 0.5)); let sag = add(m, d, -(m.x * d.x + m.y * d.y + m.z * d.z)), h = len(sag), n = sag;
    const o = add(b.out, d, -(b.out.x * d.x + b.out.y * d.y + b.out.z * d.z));      // (the band's face looks out from the middle: the bend bows that way, or - on a sudden turn - the other)
    if (h < 0.02) { n = o; h = 0; } n = nrm(n); const s = h && (n.x * o.x + n.y * o.y + n.z * o.z) < 0 ? -1 : 1; if (s < 0) n = { x: -n.x, y: -n.y, z: -n.z };
    const TH = Math.min(4.4, 4 * Math.atan2(h, L / 2)) * s, arc = Math.abs(TH) > 0.01 ? L * (TH / 2) / Math.sin(TH / 2) : L, N = 8, st = TH / N, q = TH / 2 - st / 2, cq = Math.cos(q), sq = Math.sin(q);
    const T = add({ x: d.x * cq, y: d.y * cq, z: d.z * cq }, n, sq), U = add({ x: n.x * cq, y: n.y * cq, z: n.z * cq }, d, -sq);         // (its first joint: the way it runs, the way its face looks)
    // into the model's axes (x -> -x, z -> -z), then turned by yaw, tipped, rolled: T is its +z, U its +y
    const t = { x: -T.x, y: T.y, z: -T.z }, u = { x: -U.x, y: U.y, z: -U.z }, w = cross(u, t), pit = Math.asin(Math.max(-1, Math.min(1, -t.y))), yaw = Math.atan2(t.x, t.z), roll = Math.atan2(w.y, u.y), D = 180 / Math.PI;
    let e = null; const i = this.n++, v = (i === 0 ? 0 : 1 + (i - 1) % 14) / 16;
    try {
      e = this.dim.spawnEntity("bw:azure_arc", a.p); const set = (k, x) => e.setProperty(`bw:${k}`, x);
      set("yaw", -yaw * D); set("pitch", -pit * D); set("roll", roll * D); set("bend", Math.max(-45, Math.min(45, -st * D))); set("len", Math.max(0.05, Math.min(4, arc * 16 / (N * 10.6)))); const lie = j => 90 * LIE + 24 * Math.sin(j * 0.62 + 0.4); set("tilt", lie(i)); set("turn", lie(i + 1) - lie(i)); set("v", v); set("hold", this.hold);
    } catch { e = null; }
    const R = { e, at: b.p, out: b.out, way: d }; this.arcs.push(R); if (this.arcs.length > 60) this.arcs.shift();
    after(Math.round(this.hold * 20), () => { this.breaks?.(R); }); after(Math.round(this.hold * 20) + 9, () => { try { if (e?.isValid) e.remove(); } catch { /* gone */ } this.arcs = this.arcs.filter(x => x !== R); });
  }
  /** Lets go at once of all that is laid. */
  end() { for (const a of this.arcs) try { if (a.e?.isValid) a.e.remove(); } catch { /* gone */ } this.arcs = []; }
}

/**
 * Pushes the wielder on along `f`, `force` hard: call it every other tick for a rush that holds its speed. It goes up single steps,
 * lets them stop at a wall and will not carry them out over a deep drop. True while they are being carried.
 */
export function drive(player, f, force) {
  const dim = player.dimension, p = player.location, at = (k, y) => solidAt(dim, { x: p.x + f.x * k, y: p.y + y, z: p.z + f.z * k });
  if (at(0.9, 1.4) || at(1.6, 1.4)) return false;
  const step = at(0.9, 0.3) || at(1.7, 0.3); if (step && at(0.9, 2.3)) return false;
  const q = { x: p.x + f.x * 2.6, y: p.y + 0.6, z: p.z + f.z * 2.6 }, g = groundY(dim, q, 9); if (!step && !solidAt(dim, { ...q, y: g - 0.5 })) return false;
  knock(player, f, force, step ? 0.42 : 0.03); return true;
}
