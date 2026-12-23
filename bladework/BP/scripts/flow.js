// Water (and a dragon) that goes where you go. `Ribbon`: the Azure coil's own water (the painting, the three strands and the
// widths of tools/coil3d.py) laid arc by arc (bw:azure_arc) where a point has really been. `Stream`: a jointed model (the Azure
// Dragon, tools/dragon3d.py) whose head is put somewhere new every tick and whose body bends along the way it went.
// Neither has a path of its own: run, turn, jump, fall, and they follow through all of it.
//
// azureFlow: the Azure Dragon Spear's art modifier + attack, the same art as coil.js act for act - the coil wound round
// the wielder, the horizontal waves, the knot of water at their side, the dragon out of it, the sweeping waves - only
// that it carries the wielder: a long, fast rush the way they look (pushed along, never moved from place to place, so walls,
// steps and drops all count), the water wheeling round them and trailing behind. Attack lets the dragon go before its time.
import { MolangVariableMap } from "@minecraft/server";
import { CFG } from "./config.js";
import { beastShock, crown } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, elementStroke, wire, directed, sprite, waterBit, seaLeap } from "./util.js";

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
    if (this.dragon) this.set("bw:gape", this.gape); if (this.swim) { this.set("bw:bank", this.bank); this.rush = (this.rush ?? 0) + (Math.max(0, Math.min(1, (this.step - 1.1) / 1.5)) - (this.rush ?? 0)) * 0.25; this.set("bw:rush", this.rush); }      // (its legs trail, the harder it flies)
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

const flows = new Map();                                               // player id -> the flow that is running (attack lets the dragon go)
/** Attack pressed while the water turns: let the dragon go now. */
export function flowRelease(player) { const f = flows.get(player.id); if (!f || f.k < 14 || f.loosed) return false; f.asked = true; return true; }
export const flowing = player => flows.has(player.id);

const COILS = 16, WAVES = 44, KNOT = 46, FLOW = 62, FLY = 42;          // (ticks: the coil; the horizontal waves - the wielder rushes on through both; the knot winding in; the dragon out of it; its flight)
export function azureFlow(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, run = { k: 0, asked: false, loosed: false };
  flows.set(player.id, run);
  const hitAt = new Map();
  const strike = (p, r, dmg, gap, then) => { const t = now(); for (const e of h.near(p, r)) { if ((hitAt.get(e.id) ?? -99) > t - gap) continue; hitAt.set(e.id, t); h.deal(e, dmg); effect(e, "slowness", 40, 1); then?.(e); } };
  const mid = () => { const l = player.location; return { x: l.x, y: l.y + 1.25, z: l.z }; };
  // the middle the point wheels about comes after the wielder on a spring, so the water swings wide on a turn and gathers again at a stop
  const f0 = face3(player), r0 = right3(f0);
  let c = mid(), last = mid(), vel = { x: 0, y: 0, z: 0 }, ang = -Math.PI / 2, axis = nrm(add(add({ x: 0, y: 0.55, z: 0 }, f0), r0, 0.35)), u = r0, knot = null, K = null;
  const W = new Ribbon(dim, 0.85);
  // each stretch of it breaks like a wave when its time is up: white crests off it, clumps, drops falling
  W.breaks = a => { if (!a.e) return; foam(dim, Math.random() < 0.5 ? "crown" : "fan", a.at, jit(add(a.out, { x: 0, y: 0.5, z: 0 }), 0.6), rnd(0.9, 1.5), rnd(0.8, 2), rnd(0.35, 0.5)); if (Math.random() < 0.6) foam(dim, "dissolve", a.at, a.way, rnd(1.0, 1.6), rnd(0.6, 1.4), rnd(0.4, 0.55)); };
  effect(player, "resistance", FLOW + 40, 2);
  st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 10); sfx(player, "bw.el_wave", 1, 0.9);
  const drop = () => { try { if (knot?.isValid) knot.remove(); } catch { /* gone */ } knot = null; };
  const stop = () => { if (flows.get(player.id) === run) flows.delete(player.id); };
  let point = add(c, r0, 0.8), run_ = f0;
  const step = () => {
    if (!live() || st.cur !== cur) { stop(); drop(); W.end(); return; }
    const k = ++run.k, m = mid(), v = sub(m, last); last = m;
    vel = { x: vel.x * 0.7 + v.x * 0.3, y: vel.y * 0.7 + v.y * 0.3, z: vel.z * 0.7 + v.z * 0.3 };
    if (k >= 3 && k < WAVES && !run.asked) {                                                  // the rush: it takes hold, runs at full speed, lets go
      const f = face3(player); run_ = nrm(add(run_, sub(f, run_), 0.45));
      if (k % 2) { const x = (k - 3) / (WAVES - 3); drive(player, run_, 0.6 + 0.5 * Math.min(1, x * 6) - 0.45 * Math.max(0, x - 0.8) / 0.2); }
    }
    c = add(c, sub(m, c), 0.6); if (len(sub(m, c)) > 2.5) c = add(m, nrm(sub(c, m)), 2.5);
    const speed = len(vel), fast = Math.min(1, speed / 0.35), way = speed > 0.06 ? nrm({ x: vel.x, y: vel.y * 0.5, z: vel.z }) : null;
    if (k <= WAVES) {
      // first a coil: the point wheels round an axis that lies along the way they go (as they were facing, until they go anywhere),
      // leaning; then flat, wave upon wave, the axis upright and swaying - and still tipping into a run
      const want = k <= COILS ? add(add({ x: 0, y: 0.5, z: 0 }, way ?? f0), r0, 0.3) : add({ x: 0.2 * Math.sin(k * 0.17), y: 1, z: 0.2 * Math.cos(k * 0.21) }, way ?? { x: 0, y: 0, z: 0 }, 0.3 * fast);
      axis = nrm(add(axis, nrm(want), k <= COILS ? 0.1 : 0.16)); u = nrm(add(u, axis, -(u.x * axis.x + u.y * axis.y + u.z * axis.z))); const w = cross(axis, u);
      const x = k <= COILS ? k / COILS : (k - COILS) / (WAVES - COILS), R = k <= COILS ? 2.9 * (0.3 + 0.7 * Math.min(1, k / 7)) : 2.35 * (1 + 0.14 * Math.sin(k * 0.29)) + 0.25 * x; ang += k <= COILS ? 0.98 : 0.86 + 0.16 * x;
      const o = add({ x: u.x * Math.cos(ang), y: u.y * Math.cos(ang), z: u.z * Math.cos(ang) }, w, Math.sin(ang)), rise = k <= COILS ? 0.55 : 0.35 * Math.sin(k * 0.23), was = point;
      let p = add(add(add(c, o, R), axis, rise), vel, 3.5); const floor = groundY(dim, m, 4) + 0.35; if (p.y < floor && solidAt(dim, { x: m.x, y: floor - 0.85, z: m.z })) p = { ...p, y: floor };
      point = p; W.go(p, o); const t = nrm(sub(p, was));
      if (Math.random() < 0.5) foam(dim, "fan", p, add(t, o, 0.4), rnd(0.9, 1.4), rnd(2, 3.5), rnd(0.4, 0.55)); if (k % 3 === 0) foam(dim, k % 2 ? "puff" : "crown", p, add(o, { x: 0, y: 0.4, z: 0 }), rnd(0.8, 1.3), rnd(1, 2), rnd(0.4, 0.6));
      strike(p, 1.9, base * 0.24, 8); strike(m, 2.6, base * 0.24, 8);
      if (k > COILS && k % 7 === 3) { const rot = -(Math.atan2(o.z, o.x)) * 180 / Math.PI + 90; elementStroke(dim, "azure", add(m, vel, 3), axis, rnd(3.0, 3.7), 0.36, 300, rot, ["cut", "mosaic", "streak", "twin"][Math.floor(k / 7) % 4]); }
      if (k % 5 === 1) sfx(player, "bw.el_swish", 0.7, rnd(0.85, 1.15)); if (k % 13 === 2) sfx(player, "bw.el_wave", 0.6, 0.95 + 0.2 * x);
      if (k % 9 === 4) wire(dim, add(m, jit({ x: 0, y: 0.2, z: 0 }, 4)), jit({ x: 0, y: 0, z: 0 }, 2), rnd(1.2, 2.2), 0.25);
      if (fast > 0.4 && k % 3 === 0) { const g = { x: m.x - run_.x * 0.8, y: floor - 0.33, z: m.z - run_.z * 0.8 }, r = right3(run_), s_ = k % 2 ? 1 : -1; if (m.y - g.y < 2.2) foam(dim, "crown", add(g, r, 0.9 * s_), { x: 0, y: 1, z: 0 }, rnd(1.0, 1.5), 0, 0.5); }      // (a wake thrown up either side of them)
      if (k > 4 && k % 8 === 0 && fast > 0.4) directed(dim, "bw:el_surge", add({ x: m.x, y: floor + 0.45, z: m.z }, right3(run_), k % 16 ? 1.7 : -1.7), run_, 5.2, 0.6);      // (waves running with them)
    } else {
      // the knot: threads of water winding in at their left, a little ahead - and it stays by them
      const f = face3(player), r = right3(f), at = add(add(m, r, -1.9), f, 0.9);
      if (k === KNOT) { K = at; try { knot = dim.spawnEntity("bw:azure_knot", at); knot.setProperty("bw:yaw", player.getRotation().y); knot.setProperty("bw:fit", 0.8); } catch { knot = null; } sfx(player, "bw.el_wave", 0.8, 0.7); }
      if (K) { K = add(K, sub(at, K), 0.4); try { knot?.teleport(K); } catch { knot = null; } point = K; const a = k * 0.9, o = { x: Math.cos(a), y: 0.5 * Math.sin(k * 0.6), z: Math.sin(a) };
        if (k % 3 === 0) foam(dim, "fan", add(K, o, 1.5), { x: -o.x - o.z, y: -o.y, z: -o.z + o.x }, 1.0, 3, 0.4); if (k % 4 === 0) foam(dim, "puff", add(K, o, 0.9), o, rnd(0.8, 1.2), 0.8, 0.5); strike(K, 2.0, base * 0.2, 8); }
    }
    if (k >= FLOW || (run.asked && k >= 14)) { loose(); return; }
    after(1, step);
  };
  // out of the knot (or, let go before its time, out of the running water) comes the dragon: round behind the wielder, its body
  // pouring after it, up at their other side - then it flies where they look, and they go after it, wave on wave sweeping round them
  const loose = () => {
    run.loosed = true; const from = { ...point }, HUB = 15, f1 = facing(player), a0 = Math.atan2(from.z - player.location.z, from.x - player.location.x), side = rightOf(f1), sgn = Math.sign((from.x - player.location.x) * side.x + (from.z - player.location.z) * side.z) || -1;
    if (!knot) for (let j = 0; j < 8; j++) if (j % 2) foam(dim, "dissolve", from, jit({ x: 0, y: 0.4, z: 0 }, 1.4), rnd(1.0, 1.5), rnd(0.8, 1.6), 0.5);
    st.busyUntil = now() + 12; action(player, st, "azure.loose", now());
    const D = new Stream(dim, "bw:azure_dragon", from, { size: 0.42, joints: 40, joint: 0.5625, dragon: true });
    D.gape = 0.8; D.size = 0.3; D.draw();
    motes(dim, "jw", "burst", from, { n: 22, r: 7, size: 0.55, life: 0.7, lo: -0.9, up: 0 }); blaze(dim, "jw", from, 3.4); sfx(player, "bw.el_roar", 1, 1.0); sfx(player, "bw.el_splash", 0.9, 0.8); shake(player, 0.4, 0.3);
    for (let j = 0; j < 14; j++) if (j % 2) foam(dim, j % 4 === 1 ? "fan" : "puff", from, jit({ x: 0, y: 0.5, z: 0 }, 1.6), rnd(1.0, 1.7), rnd(1.5, 4), rnd(0.4, 0.6));
    let k = 0, speed = 0.6, dead = false, wound = 0, hub = mid(), bend = { x: 0, y: 0, z: 0 };      // (`hub`, `bend`: the middle it rounds and the way it turns, both eased, so its head never jerks)
    const end = at => {
      if (dead) return; dead = true;
      const g = { x: at.x, y: groundY(dim, { x: at.x, y: at.y + 1, z: at.z }, 5), z: at.z };
      sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.el_wave", 1, 0.6); shake(player, 0.7, 0.35); beastShock(dim, "azure", g, 5); crown(dim, "sea_crown", g, 2.1, player); grand(dim, "jw", g, 8); blaze(dim, "jw", { ...g, y: g.y + 1 }, 4); motes(dim, "jw", "rubble", g, { n: 16, sp: 14, size: 0.5, life: 1.2 }); motes(dim, "jw", "fall", g, { n: 30, dur: 1.4, r: 6, h: 7, size: 0.34 }); after(6, () => grand(dim, "jw", g, 11));
      for (let j = 0; j < 22; j++) { const a = rnd(0, TAU), d = { x: Math.cos(a), y: rnd(0.3, 1.5), z: Math.sin(a) }; if (j % 2) foam(dim, j % 4 === 1 ? "fan" : "puff", add(at, d, 0.4), d, rnd(1.2, 2.0), rnd(3, 8), rnd(0.5, 0.85)); }
      for (let j = 0; j < 6; j++) { const a = j * TAU / 6; seaLeap(dim, add(g, { x: Math.cos(a) * 2.6, y: 0, z: Math.sin(a) * 2.6 }), 3.6 + (j % 2)); } elementStroke(dim, "azure", { ...g, y: g.y + 0.12 }, { x: 0, y: 1, z: 0 }, 5.2, 0.9, 0, 0, "flood");
      for (const e of h.near(at, 4.6)) { h.deal(e, base * 2.2); effect(e, "slowness", 60, 2); const o = sub(e.location, at), l = Math.hypot(o.x, o.z); after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: o.x / l, z: o.z / l } : { x: D.way.x, z: D.way.z }, 1.1, 0.5); }); }
    };
    const fly = () => {
      k++;
      if (!live()) { D.remove(); drop(); W.end(); stop(); return; }
      if (k <= HUB) {                                                  // (round behind them, on a ring about where they are now)
        const u_ = k / HUB, a = a0 + sgn * Math.PI * 1.15 * Math.pow(u_, 1.2), R = 2.5, m = hub = add(hub, sub(mid(), hub), 0.35), p = { x: m.x + Math.cos(a) * R, y: m.y + 0.1 + 0.5 * Math.sin(Math.PI * u_), z: m.z + Math.sin(a) * R };
        D.size = 0.3 + 0.12 * u_; D.go(k === 1 ? add(from, sub(p, from), 0.6) : p); speed = Math.max(0.6, D.step); const o = nrm(sub(p, m));
        if (k % 2) foam(dim, "fan", p, jit(add(o, { x: 0, y: 0.5, z: 0 }), 0.5), rnd(1.0, 1.6), rnd(2, 4), rnd(0.35, 0.5));
        if (k % 3 === 0) elementStroke(dim, "azure", add(m, { x: 0, y: -0.3, z: 0 }), { x: rnd(-0.08, 0.08), y: 1, z: rnd(-0.08, 0.08) }, 3.6, 0.35, -240, rnd(0, 360), "streak");
        strike(p, 2.2, base * 0.5, 8);
        if (k === HUB - 2 && knot) {                                   // (the knot bursts as its tail comes clear)
          const at = K; drop(); sfx(player, "bw.el_splash", 1, 0.6); shake(player, 0.5, 0.3);
          for (let j = 0; j < 18; j++) { const q = rnd(-1, 1), z = rnd(0, TAU), d = { x: Math.sqrt(1 - q * q) * Math.cos(z), y: q * 0.7, z: Math.sqrt(1 - q * q) * Math.sin(z) }; if (j % 2) foam(dim, ["fan", "puff"][(j >> 1) % 2], add(at, d, 0.6), d, rnd(1.2, 2.0), rnd(3, 7), rnd(0.4, 0.65)); }
        }
        after(1, fly); return;
      }
      // the wielder lays wave after wave flat round them as it goes, each a little wider, wherever they run
      if (!dead && k % 3 === 0) {
        const x = Math.min(1, (k - HUB) / 30), n_ = Math.floor(k / 3), big = n_ % 4 === 0, ta = rnd(-1, 1) * (0.1 + 0.16 * x), tb = rnd(0, TAU), life = (big ? 6 : 3) / 20 + 0.2, sweep = big ? 360 : 260;
        elementStroke(dim, "azure", mid(), nrm({ x: Math.cos(tb) * Math.sin(ta), y: 1, z: Math.sin(tb) * Math.sin(ta) }), (2.8 + 1.4 * x + (big ? 0.5 : 0)) * 1.25, life, sweep * 0.45 / life, n_ * 140 % 360, big ? "twin" : ["cut", "mosaic", "streak"][n_ % 3]);
        sfx(player, "bw.el_swish", 0.8, 0.9 + x * 0.4); strike(mid(), 3.4 + x, base * 0.3, 6);
      }
      if (!dead) {
        let to = { x: 0, y: 0, z: 1 }, eye = mid(); try { to = player.getViewDirection(); eye = player.getHeadLocation(); } catch { /* */ }
        const aim = add(eye, to, 5 + 0.95 * (k - HUB));
        for (const e of h.near(D.head, 6)) { const o = sub(e.location, D.head); if (o.x * D.way.x + o.y * D.way.y + o.z * D.way.z > 0) { aim.x = (aim.x + e.location.x) / 2; aim.y = (aim.y + e.location.y + 1) / 2; aim.z = (aim.z + e.location.z) / 2; break; } }   // (it leans to a foe before it)
        speed = Math.min(1.4, speed + 0.04); const want = sub(nrm(sub(aim, D.head)), D.way); bend = add({ x: bend.x * 0.6, y: bend.y * 0.6, z: bend.z * 0.6 }, want, 0.055);
        const way = nrm(add(D.way, bend)); let p = add(D.head, way, speed);
        D.size = 0.42 + 0.5 * Math.min(1, (k - HUB) / 24); D.gape = k < HUB + 8 ? 0.8 : 0.35 + 0.35 * Math.sin(k * 0.4);
        if (k > HUB + 6 && solidAt(dim, p)) { D.go(p); end(D.head); } else D.go(p);
        const back = { x: -way.x, y: -way.y, z: -way.z };
        if (k % 2) foam(dim, "fan", D.head, jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(1.1, 1.8), rnd(2, 5), rnd(0.4, 0.6));
        if (k % 4 === 0) { const q = D.body(rnd(0.2, 0.8)); foam(dim, "puff", q, jit({ x: 0, y: 0.2, z: 0 }, 1), rnd(1.0, 1.5), 0.8, 0.6); wire(dim, q, jit(way, 1.2), rnd(1.2, 2.2), 0.22); }
        if (k % 6 === 2) motes(dim, "jw", "burst", add(D.head, back, 1.2), { n: 8, r: 2, size: 0.34, life: 0.8, lo: -0.5, up: -4 });
        strike(D.head, 2.4, base * 0.8, 6, e => { after(1, () => { if (alive(e)) hurl(e, { x: way.x, z: way.z }, 0.9, 0.35); }); });
        if (k >= HUB + FLY) end(D.head);
        // a ribbon of the same water winds round the dragon as it goes
        wound += 0.8; const a = nrm(cross(Math.abs(way.y) > 0.9 ? { x: 1, y: 0, z: 0 } : { x: 0, y: 1, z: 0 }, way)), b = cross(way, a), R = 1.0 + D.size * 0.7, o = add({ x: a.x * Math.cos(wound), y: a.y * Math.cos(wound), z: a.z * Math.cos(wound) }, b, Math.sin(wound));
        W.hold = 0.35; if (k === HUB + 1) W.pts = []; W.go(add(add(D.head, back, 0.8), o, R), o);
        if (k === HUB + 12) stop();
        after(1, fly);
      } else {                                                          // (into the ground, nose first, its body after it)
        D.gape = 0.2; D.go(add(D.head, nrm(add(D.way, { x: 0, y: -0.42, z: 0 })), speed));
        if (k % 3 === 0 && solidAt(dim, D.head)) { const i = [0.15, 0.3, 0.45, 0.6, 0.75, 0.9].map(u => D.body(u)).find(q => !solidAt(dim, q)); if (i) { foam(dim, "crown", { ...i, y: groundY(dim, { ...i, y: i.y + 1 }, 5) }, { x: 0, y: 1, z: 0 }, rnd(1.5, 2.2), 0, 0.5); } }
        fly.left = (fly.left ?? 22) - 1; if (fly.left > 0) after(1, fly); else { D.remove(); stop(); }
      }
    };
    after(1, fly);
  };
  after(1, step);
}
