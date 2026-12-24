// Sword qi (검기): each qi sword's cuts are drawn as its own qi (painted by tools/qi_*.py, docs/sword_qi_design.md), bent
// round the path the blade really takes (tools/qiwarp.py) and lying in the plane of the cut about the swordsman, as the
// Frost Greatsword's and the Ember Dagger's strokes do. It opens as the blade passes - sweeps out from the body, wheels,
// settles - and every kind of blow is drawn its own way: a crescent for a cut, a spiral for a spin, a lance for a thrust.
// Then each qi does what is its own: it stays, flies, comes back, bursts late, echoes, falls, runs along the ground.
// What it strikes beyond the blade's own blow, it strikes here (help.deal: the same damage path as every element).
import { artPower } from "./balance.js";
import { MolangVariableMap, system } from "@minecraft/server";
import { QI, SWINGS } from "./qi_data.js";
import { qiShock, fling } from "./qi_shock.js";
import { sign, spawn3d, yawOf } from "./spectacle.js";
import { motes, grand } from "./motes.js";
import { CLASSES } from "./moves.js";
import { CFG } from "./config.js";
import { getState } from "./state.js";
import { alive, facing, rightOf, after, sfx, streak, embers, shake, carry, effect } from "./util.js";

export const rnd = (a, b) => a + Math.random() * (b - a);
export const unit = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
export const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const O = { x: 0, y: 0, z: 0 };
// Rex's Masterworks (tools/qi_rex.py): the pieces each throws (rexmotes.py), and what stands up where its finishing blow lands: [the model, its size, how far off]
const REX = { rex_tide: ["rt", "tide_crown", 0.75, 4.2], rex_ice: ["ri", "ice_bloom", 0.5, 3.6], rex_star: ["rs", "star_pillar", 0.55, 0], rex_judge: ["rj", "judge_bolt", 0.8, 3.2], rex_night: ["rn", "night_claw", 0.6, 3.4], rex_levi: ["rl", "levi_crown", 0.6, 3.2], rex_drake: ["rb", "drake_cleft", 0.6, 3.6] };

// How each qi opens: `turn` the degrees it wheels through before it settles, `hold` how hard it brakes, `grow` how far in it starts
// (0..1), `after` the after-images trailing it. A quick blade snaps round; a wave rolls out; a burst jumps; a beast lunges; a machine winds.
const SWIFT = { turn: 70, hold: 11, grow: 0.25, after: 1 }, WAVE = { turn: 48, hold: 3.5, grow: 0.5, after: 1 }, BURST = { turn: 26, hold: 12, grow: 0.75, after: 0 },
  BEAST = { turn: 85, hold: 7, grow: 0.4, after: 2 }, WIND = { turn: 120, hold: 4.5, grow: 0.3, after: 0 };
const OPENS = {
  rex_tide: WAVE,
  whale: WAVE, aurora: WAVE, cloud: WAVE, sand: WAVE, smoke: WAVE, ink: WAVE, galaxy: WAVE, soul: WAVE, silk: WAVE, crane: WAVE, butterfly: WAVE,
  magma: BURST, lotus: BURST, lotus_bloom: BURST, glassrose: BURST, gravity: BURST, void: BURST, earth: BURST, radiant_cross: BURST, resonance: BURST, thorn: BURST, butterfly_wing: BURST, ink_seal: BURST,
  blackdragon: BEAST, qilin: BEAST, qilin_hoof: BEAST, ninetails: BEAST, crimson: BEAST, venom: BEAST, chain: BEAST, flame: BEAST,
  clockwork: WIND, magnet: WIND, wind: WIND, petal: WIND, paper: WIND,
};

// The weapon it comes off has the last word (the shapes of them: tools/qiwarp.py FORM). `life`, `reach`: how long it lies and how far it goes against the rest; `again`: a second,
// smaller cut so many ticks after, turned `fan` degrees; `thump`: how hard it strikes the ground before them on every blow; `bore`: how much longer its thrust is, and how thin.
const FORMS = {
  dagger: { turn: 14, hold: 16, grow: 0.45, after: 0, life: 0.62, reach: 0.86, again: [3, 0.78, 38] },          // in and out again before the first has gone
  saber: { turn: 115, hold: 6, grow: 0.2, after: 2, life: 0.95 },                                                      // one long drawing cut, wheeling after the hand
  longsword: { turn: 18, hold: 9, grow: 0.35, after: 1, life: 0.95, reach: 1.1 },                                    // straight and clean
  greatsword: { turn: 44, hold: 3, grow: 0.55, after: 1, life: 1.25, reach: 1.14 },                                 // slow to come and slow to go
  spear: { turn: 30, hold: 10, grow: 0.3, after: 0, life: 0.85, bore: 1.4 },                                           // everything into the thrust
  axe: { turn: 34, hold: 15, grow: 0.7, after: 0, life: 0.9, thump: 0.5 },                                           // it falls, and stops dead
  mace: { turn: 8, hold: 18, grow: 0.85, after: 0, life: 0.95, thump: 0.8 },                                          // it is simply there, and the ground answers
};

/** Set one particle going: `dir` its normal (arc, ring) or the way it points (lance, strip). */
export function put(dim, id, at, dir, size, o = {}) {
  const m = new MolangVariableMap(), d = unit(dir), mv = o.move ? unit(o.move) : d, set = (k, x) => m.setFloat(`variable.${k}`, x), c = o.tint ?? 1;
  set("dx", d.x); set("dy", d.y); set("dz", d.z); set("mx", mv.x); set("my", mv.y); set("mz", mv.z);
  set("speed", o.speed ?? 0); set("drag", o.drag ?? 0); set("size", size); set("life", o.life ?? 1);
  set("ax", o.acc?.x ?? 0); set("ay", o.acc?.y ?? 0); set("az", o.acc?.z ?? 0);
  set("rot", o.rot ?? 0); set("rate", o.rate ?? 0); set("hold", o.hold ?? 0); set("grow", o.grow ?? 0); set("swell", o.swell ?? 0);
  m.setColorRGBA("variable.color", { red: c, green: c, blue: c, alpha: 1 });
  try { dim.spawnParticle(`bw:${id}`, at, m); } catch { /* unloaded, or an older pack */ }
}

/** One straight strip of `name` (falling blades, a wave along the ground), `len` blocks long, lying along `dir`. */
export function picture(dim, name, v, at, dir, len, o = {}) {
  const q = QI[name]; if (!q) return;
  put(dim, `qi_${name}${Math.min(v, q.v - 1)}`, at, dir, len, { life: q.life, ...o });
}

/** One of the qi's flying things `pc` (QI[name].pieces) from `p`, going the way `d`; its own speed, life and size where none is given. */
export function throwPiece(dim, name, pc, p, d, o = {}) {
  const m = new MolangVariableMap(), set = (k, x) => m.setFloat(`variable.${k}`, x);
  set("dx", d.x); set("dy", d.y); set("dz", d.z);
  set("speed", o.speed ?? rnd(pc.speed[0], pc.speed[1])); set("life", o.life ?? rnd(pc.life[0], pc.life[1])); set("size", o.size ?? rnd(pc.size[0], pc.size[1]));
  try { dim.spawnParticle(`bw:qp_${name}_${pc.p}${Math.floor(Math.random() * pc.V)}`, p, m); } catch { /* unloaded, or an older pack */ }
}

/**
 * The qi's companions (tools/qiart.py piece()): small pictures thrown off it - embers, drops, petals, shards - each
 * from where on the cut its kind belongs, as the edge passes there, and on the way its kind would go.
 * `on(u)`: where the cut is at u (0 its start, 1 its end): { p, out (off its face), tan (the way it travels) }.
 * A moving qi carries them with it: each is put where the picture has got to when it comes off.
 */
function companions(dim, name, on, L, motion, v = 0) {
  const q = QI[name];
  for (const pc of q.pieces ?? []) {
    if (pc.only && !pc.only.includes(v)) continue;                     // (only its burst, say)
    const n = Math.floor(pc.count * pc.chance + Math.random());
    for (let i = 0; i < n; i++) {
      const u = pc.at === "tip" ? rnd(0.9, 1) : pc.at === "start" ? rnd(0, 0.1) : pc.at === "centre" ? rnd(0.4, 0.6) : pc.at === "trail" ? rnd(0.3, 0.7) : Math.random();
      const t = Math.max(0, Math.round(pc.delay + u * pc.stagger)), c = on(u);
      const side = Math.random() < 0.8 ? 1 : -1;
      let b = pc.dir === "up" ? { x: 0, y: 1, z: 0 } : pc.dir === "down" ? { x: 0, y: -1, z: 0 } : pc.dir === "fwd" ? c.tan : pc.dir === "back" ? add(O, c.tan, -1)
        : pc.dir === "random" ? unit({ x: rnd(-1, 1), y: rnd(-1, 1), z: rnd(-1, 1) }) : add(O, c.out, pc.dir === "in" ? -side : side);
      const j = pc.spread;
      b = unit({ x: b.x + rnd(-j, j), y: b.y + rnd(-j, j), z: b.z + rnd(-j, j) });
      after(t, () => {
        let p = pc.at === "trail" ? add(c.p, c.tan, -0.3 * L) : c.p;
        const sp = rnd(pc.speed[0], pc.speed[1]), lf = rnd(pc.life[0], pc.life[1]);
        if (pc.dir === "in") p = add(p, c.out, side * sp * lf * 0.55);       // (from off its face, pulled into it)
        if (motion?.ride) p = add(p, motion.ride(t)); else if (motion) { const s = t / 20; p = add(add(p, motion.v, motion.speed * s), motion.acc ?? O, 0.5 * s * s); }
        throwPiece(dim, name, pc, p, b, { speed: sp, life: lf, size: rnd(pc.size[0], pc.size[1]) * Math.min(1.6, Math.max(0.6, L)) });
      });
    }
  }
}

// ---------------------------------------------------------------- where a cut lies (from the move's strokes)
const rot = (v, k, deg) => {           // Rodrigues: turn v about unit axis k
  const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), d = v[0] * k[0] + v[1] * k[1] + v[2] * k[2];
  const x = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]];
  return [v[0] * c + x[0] * s + k[0] * d * (1 - c), v[1] * c + x[1] * s + k[1] * d * (1 - c), v[2] * c + x[2] * s + k[2] * d * (1 - c)];
};
const nrm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };

/**
 * A cut in the player's own frame (x right, y up, z forward), from its stroke (an arc or a line).
 * Returns { c: centre, d: direction of travel, scale } in local coordinates.
 */
export function cutOf(s) {
  if (s.n) {
    const k = nrm(s.n), f0 = nrm(s.from), d0 = f0[0] * k[0] + f0[1] * k[1] + f0[2] * k[2];
    const st = nrm([f0[0] - k[0] * d0, f0[1] - k[1] * d0, f0[2] - k[2] * d0]), sw = Math.min(s.s ?? 200, 200);
    const en = rot(st, k, sw), mid = rot(st, k, sw / 2), r = s.r;
    return { c: [s.c[0] + mid[0] * r * 0.8, s.c[1] + mid[1] * r * 0.8, s.c[2] + mid[2] * r * 0.8], d: nrm([en[0] - st[0], en[1] - st[1], en[2] - st[2]]), scale: r / 2.9 };
  }
  return { c: [(s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2, (s.a[2] + s.b[2]) / 2], d: nrm([s.b[0] - s.a[0], s.b[1] - s.a[1], s.b[2] - s.a[2]]), scale: 1 };
}

/**
 * Where the qi of a blow lies: the stroke its animation really makes (SWINGS, tools/swings.py). A spin or a thrust drawn in
 * moves.js stays as drawn there, and a cut drawn there keeps its radius; a clip nobody measured is cut by its side.
 */
function strokeOf(s, cur) {
  const list = SWINGS[cur.move?.anim], hits = cur.move?.hits ?? [];
  if (s?.a || (s?.n && s.s > 300)) return s;
  let i = hits.indexOf(s);
  if (i < 0 && s?.t !== undefined) i = hits.findIndex(h => h.t >= s.t);                      // (a stroke is drawn a moment before its blow)
  const w = list?.[i < 0 ? 0 : i];
  if (w?.n && w.s < 300) return s?.n ? { ...w, r: s.r } : w;
  if (w && !s?.n) return w;
  return s?.n ? s : s?.side ? { n: [0.12, s.side < 0 ? -1 : 1, 0], from: [-0.85 * s.side, 0.15, -0.5], c: [0, 1.25, 0.3], r: 3.1, s: 200 }
    : { n: [0.908, -0.42, 0], from: [0.38, 0.82, -0.42], c: [0, 1.45, 0.35], r: 3.3, s: 220 };
}

// The picture's crescent opens along (up x normal): with the normal leaning to the swordsman's right that is ahead of them, and
// behind them if it leans left. So a plane that leans left is given by its other normal, or (one near level) by leaning it the other way.
const face = n => n[0] >= 0 ? n : Math.abs(n[1]) > 0.7 ? [-n[0], n[1], n[2]] : [-n[0], -n[1], -n[2]];

/**
 * What the edge itself throws as it goes by, in the qi's own two colours: slivers of light torn off along its way and a little out,
 * thinner toward the end; then sparks left hanging where it passed.
 */
function wake(dim, name, on, R, big, ride) {
  const [pale, deep] = QI[name].cols, n = big ? 8 : 6;
  for (let i = 0; i < n; i++) after(1 + Math.floor(i * 4 / n), () => {
    const c = on((i + Math.random()) / n), d = unit(add(c.tan, c.out, rnd(0.05, 0.45)));
    c.p = add(c.p, ride(1 + Math.floor(i * 4 / n))); streak(dim, add(c.p, c.out, R * rnd(0.02, 0.14)), d, (1.5 - 0.7 * i / n) * (big ? 1.2 : 1), i % 2 ? pale : deep);
    if (i % 2) after(2 + i, () => embers(dim, add(c.p, c.out, rnd(-0.3, 0.3)), i % 4 === 1 ? deep : pale));
  });
}

const EYE_GAP = 1.15;
/**
 * What goes with the blow beyond its cut. A blow brought down, a leap landing, a finisher: the qi's shockwave where it strikes.
 * A dash: its things left hanging down the way it came. A weapon skill is staged: it gathers the qi in as it begins, breaks
 * it round the swordsman on every turn, and on the last blow lets go the greatest one - the qi's own form, then its closing form.
 */
function stage(player, cur, s, st, name, W, fwd) {
  const dim = player.dimension, clip = cur.move?.anim ?? "", list = cur.move?.vfx?.length ? cur.move.vfx : cur.move?.hits ?? [], i = list.indexOf(s), last = i === list.length - 1;
  const down = st.n && Math.abs(st.n[1]) < 0.7, spin = st.n && (st.s ?? 0) > 300, reach = st.n ? st.r : 3.4, land = st.a ? W([0, 0.05, Math.min(4.5, st.b[2])]) : W([0.1, 0.05, reach * 0.75]);
  const go = (t, fn) => after(t, () => { if (alive(player)) fn(); });
  if (cur.isSkill) {
    if (i === 0) { sign(dim, name, W([0, 0, 0]), fwd, false); fling(dim, name, W([0, 0.4, 0]), 12, "in", 3); go(2, () => fling(dim, name, W([0, 0.2, 0]), 8, "up", 0.8)); }
    if (!last) { if (list.length <= 3 || i % 2) go(3, () => qiShock(dim, name, W([0, 0.05, 0]), fwd, 0.75 + 0.15 * Math.min(i, 3))); }
    else {
      go(3, () => { qiShock(dim, name, land, fwd, 1.35); sign(dim, name, W([0, 0, 0]), fwd, true); shake(player, 0.7, 0.25); });
      go(11, () => qiShock(dim, name, spin ? W([0, 0.05, 0]) : land, fwd, 1.6, true));
      go(18, () => fling(dim, name, land, 12, "up", 1.4, 0.8));
    }
    return;
  }
  if (/\.dash$/.test(clip)) for (let k = 0; k < 5; k++) after(1 + k, () => { if (alive(player)) { const o = player.location; fling(dim, name, { x: o.x, y: o.y + 0.5, z: o.z }, 2, "ring", 0.4, 0.35); } });
  if (/\.air$/.test(clip)) go(3, () => qiShock(dim, name, land, fwd, 1));
  else if (last && (cur.move?.heavy || down)) go(3, () => qiShock(dim, name, land, fwd, 0.85));
}

/**
 * Lay the qi of sword `w` for one cut. `s`: the stroke (or a blow, see cutOf); `cur`: the running move; `help`:
 * { deal(e, amount), near(at, r) }. Each qi's behaviour (QI[name].beh, from its painter's table) decides the rest.
 */
export function qiCut(player, cur, s, help, name = cur.w.qi, depth = 0) {
  const q = QI[name]; if (!q || !alive(player)) return;
  const rex = REX[name], chain = rex && CLASSES[cur.w.cls]?.combo, fin = !!rex && (cur.isSkill || cur.move === chain?.at(-1) || /\.air$/.test(cur.move?.anim ?? "")), b = fin && q.beh.fin ? q.beh.fin : q.beh, step = (cur.step ?? 0) + 1;
  const plain = b.every && !b.every.includes(step) && !cur.isSkill;       // (its behaviour only on those blows of the chain: the rest just lie along the cut)
  if (plain && depth > 0) return;                                          // (a paired qi with its own blows: on the others, none of it)
  const dim = player.dimension, f = facing(player), r = { ...rightOf(f), y: 0 }, l_ = player.location, C = carry(player), o = add(l_, C.lead);
  // struck at a run or in a dash, the whole of it - the cut, what flies off it - goes on with the swordsman and slows as they do
  const pace = Math.hypot(C.v.x, C.v.z), ride = t => add(O, C.v, pace ? (1 - Math.exp(-C.drag * Math.max(0, t) / 20)) / C.drag : 0);
  const W = p => ({ x: o.x + r.x * p[0] + f.x * p[2], y: o.y + p[1], z: o.z + r.z * p[0] + f.z * p[2] });
  const V = p => ({ x: r.x * p[0] + f.x * p[2], y: p[1], z: r.z * p[0] + f.z * p[2] });
  const st = strokeOf(s, cur), cut = cutOf(st), heavy = cur.isSkill || cur.move?.heavy, big = heavy ? 1.15 : 1;
  const len = q.len * Math.min(1.5, Math.max(0.75, cut.scale)) * big, at = W(cut.c);
  const dmg = (cur.isSkill ? artPower(cur.w, cur.artKind) || 7 : (cur.w.dmg ?? 7) * 0.6) * (cur.w.qiK ?? 1);
  const fwd = { x: f.x, y: 0, z: f.z };
  const strikeNear = (p, rad, k = 1, hit = null) => {
    for (const e of help.near(p, rad)) {
      if (hit) { if (hit.has(e.id)) continue; hit.add(e.id); }
      help.deal(e, dmg * k);
    }
  };
  const flurry = cur.isSkill && (cur.move?.vfx ?? cur.move?.hits ?? []).length > 3 && Math.random() < 0.6;      // (a skill of many cuts: not every one throws its things)
  const M = { ...(OPENS[name] ?? SWIFT), ...FORMS[q.kind] }, kl = M.life ?? 1, pivot = st.n ? W(st.c) : at;

  /** The cut itself. `o`: { v, mirror, fan (degrees its plane is turned about the way ahead), k (size), up, tint, life, move, speed, acc, trail } */
  const draw = (o = {}) => {
    const v = Math.min(o.v ?? 0, q.bent - 1), k = (o.k ?? 1) * big, fly = o.speed ? { move: o.move ?? fwd, speed: o.speed + (o.acc ? 0 : pace * 0.5), acc: o.acc } : pace ? { move: C.v, speed: pace, drag: C.drag } : {}, w0 = o.wait ?? 0, gone = ride(w0), tint = o.tint ?? 1;
    const motion = o.speed ? { v: o.move ?? fwd, speed: o.speed, acc: o.acc } : pace ? { ride: t => add(ride(w0 + t), gone, -1) } : null, id = sh => `qa_${name}${v}_${sh}`;
    if (st.a) {                                    // --- a thrust: a lance drawn out ahead, and rings of the qi opening round it as it bores through
      const fa = (o.fan ?? 0) * 0.6 * Math.PI / 180, a = st.a, d0 = [st.b[0] - a[0], st.b[1] - a[1], st.b[2] - a[2]], ln = Math.hypot(...d0);
      const d = nrm([d0[0] * Math.cos(fa) + d0[2] * Math.sin(fa) * (o.mirror ? -1 : 1), d0[1], d0[2] * Math.cos(fa) - d0[0] * Math.sin(fa) * (o.mirror ? -1 : 1)]), D = V(d), half = Math.max(1.7, ln * 0.55) * k * (M.bore ?? 1);
      const from = add(W([a[0], a[1] + (o.up ?? 0), a[2]]), gone), life = (o.life ?? q.life * kl) * 0.7;
      put(dim, id("lance"), add(from, D, half * 0.8), D, half, { grow: 0.7, tint, life, ...(o.speed ? fly : { move: add(C.v, D, 9), speed: Math.hypot(C.v.x + D.x * 9, D.y * 9, C.v.z + D.z * 9), drag: 6 }) });
      if (M.bore && !o.bare) after(3, () => put(dim, id("lance"), add(add(from, D, half * 1.15), ride(3)), D, half * 0.8, { grow: 0.5, tint: tint * 0.8, life: life * 0.8, move: add(C.v, D, 16), speed: Math.hypot(C.v.x + D.x * 16, D.y * 16, C.v.z + D.z * 16), drag: 5 }));      // (and through, out of the back of it)
      if (name === "blackdragon") {                    // (nothing turns about it: it is simply through; and a second one stands crosswise in the first, so that it has depth from wherever it is seen; then the splinters go on without it)
        if (!o.bare) { after(1, () => put(dim, id("lance"), add(add(from, D, half * 0.62), ride(1)), D, half * 0.72, { grow: 0.6, tint: tint * 0.75, life: life * 0.8, move: add(C.v, D, 5), speed: Math.hypot(C.v.x + D.x * 5, D.y * 5, C.v.z + D.z * 5), drag: 6 })); after(3, () => { const tip = add(add(from, D, half * 1.7), ride(3)); for (let i = 0; i < 9; i++) throwPiece(dim, name, q.pieces[i % 2], tip, unit(add(D, { x: rnd(-1, 1), y: rnd(-1, 1), z: rnd(-1, 1) }, 0.55)), { speed: rnd(4, 9) }); }); }
      } else if (!o.bare) for (const [w, u, sz] of heavy ? [[1, 0.35, 0.5], [2, 0.7, 0.75], [4, 1.05, 1.05]] : [[1, 0.4, 0.45], [3, 0.95, 0.75]])
        after(w, () => put(dim, id("ring"), add(add(from, D, ln * u), ride(w)), D, sz * k, { grow: 0.8, swell: 1.6, rot: rnd(0, 360), rate: 500, hold: 5, life: Math.min(0.6, life), move: D, speed: 4, drag: 4, tint }));
      if (!o.trail && !flurry) companions(dim, name, u => ({ p: add(from, D, ln * u), out: unit(add(add(O, r, rnd(-1, 1)), { x: 0, y: 1, z: 0 }, rnd(-1, 1))), tan: D }), k, motion, v);
      return;
    }
    // --- a cut: its plane, and the way round it (as attack.js draws every stroke)
    let n = nrm(st.n), fr = nrm(st.from);
    if (o.mirror) { n = [n[0], -n[1], -n[2]]; fr = [-fr[0], fr[1], fr[2]]; }
    if (o.fan) { n = rot(n, [0, 0, 1], o.fan); fr = rot(fr, [0, 0, 1], o.fan); }
    const dt = fr[0] * n[0] + fr[1] * n[1] + fr[2] * n[2], S0 = nrm([fr[0] - n[0] * dt, fr[1] - n[1] * dt, fr[2] - n[2] * dt]);
    const T0 = [n[1] * S0[2] - n[2] * S0[1], n[2] * S0[0] - n[0] * S0[2], n[0] * S0[1] - n[1] * S0[0]], N = V(face(n)), S = V(S0), T = V(T0);
    // seen by the swordsman a cut's plane must not run through their own eye, or it is only a line: it is let down (and aside) till it is
    // EYE_GAP off the eye, and then the whole width of the crescent opens out in front of them
    const spin = (st.s ?? 200) > 300, nf = face(n), sg = nf[1] < 0 ? -1 : 1, gap = (1.62 - st.c[1]) * nf[1] * sg - st.c[0] * nf[0] * sg, go = Math.max(0, EYE_GAP - gap);
    const c = add(add(add(pivot, gone), N, -sg * go), { x: 0, y: (o.up ?? 0) + Math.max(0, 0.35 - (st.c[1] - go * Math.abs(nf[1]))), z: 0 }), R = st.r * k * (M.reach ?? 1);
    if (spin) {                                    // --- a turn on the spot: a spiral running out of the body and on past the blade; its second turn climbs round the first
      const second = s !== (cur.move?.vfx?.[0] ?? cur.move?.hits?.[0]), rate = M.turn * M.hold * 1.6;
      put(dim, id("ring"), c, N, R * 1.04, { grow: 0.65, swell: o.swell ?? (second ? (cur.isSkill ? 0.5 : 1.1) : 0.3), rot: rnd(0, 360), rate, hold: M.hold, life: (o.life ?? q.life) * 0.85, tint, ...fly });
      if (!o.bare) after(2, () => put(dim, id("ring"), add(add(c, ride(2)), { x: 0, y: second ? 0.55 : -0.45, z: 0 }), add(N, fwd, second ? 0.22 : -0.2), R * (second ? 0.72 : 0.85),
        { grow: 0.8, swell: 0.6, rot: rnd(0, 360), rate: rate * 1.2, hold: M.hold, life: q.life * 0.6, tint: tint * 0.7, ...(o.speed ? {} : fly) }));
    } else {                                       // --- a crescent: out from the body along the blade's own path, after-images behind it in planes a little askew
      const rate = M.turn * M.hold, life = (o.life ?? q.life * kl) * 0.8;
      for (let i = o.bare ? 0 : M.after; i >= 0; i--) {
        const lag = () => put(dim, id("arc"), add(c, ride(i)), i ? V(face(rot(n, [0, 0, 1], (i % 2 ? 13 : -11) * i))) : N, R * (1.1 - 0.13 * i),
          { grow: M.grow, swell: o.speed ? 0 : 0.25, rot: -M.turn * 0.6 - 14 * i, rate, hold: M.hold, life: i ? life * 0.6 : life, tint: i ? tint * (0.62 - 0.14 * i) : tint, ...fly });
        i ? after(i, lag) : lag();
      }
      if (M.again && !o.bare) { const [t, z, fan] = M.again, n2 = V(face(rot(n, [0, 0, 1], fan * (Math.random() < 0.5 ? 1 : -1)))); after(t, () => put(dim, id("arc"), add(add(c, ride(t)), fwd, 0.35), n2, R * z, { grow: 0.5, swell: 0, rot: 180 + rnd(-25, 25), rate: 0, hold: 0, life: life * 0.9, tint, ...fly })); }
    }
    const turn = Math.min(spin ? 360 : 235, st.s ?? 200) * Math.PI / 180;
    const on = u => {
      const a = turn * u, C = Math.cos(a), Z = Math.sin(a), out = { x: S.x * C + T.x * Z, y: S.y * C + T.y * Z, z: S.z * C + T.z * Z };
      return { p: add(c, out, R * 0.92), out, tan: { x: T.x * C - S.x * Z, y: T.y * C - S.y * Z, z: T.z * C - S.z * Z } };
    };
    if (!o.trail && !flurry) { companions(dim, name, on, k, motion, v); if (!depth) wake(dim, name, on, R, spin || heavy, ride); }
  };

  const v0 = Math.floor(Math.random() * q.v), k = depth ? 1.14 : 1, up = depth ? 0.12 : 0;      // (a paired qi opens just outside its partner)
  if (!q.bent) {                                               // falling blades: no cut of their own
    if (plain) { picture(dim, name, v0, at, { x: 0, y: -1, z: 0 }, len); return; }
  }
  if (rex) {                                                   // on the finishing blow something of it standing where the blow lands
    const set = rex[0];
    if (fin && b.b !== "beam" && s === (cur.move?.vfx?.at(-1) ?? cur.move?.hits?.at(-1) ?? s)) after(3, () => { if (!alive(player)) return; const g = W([0, 0.05, rex[3]]); spawn3d(dim, rex[1], g, rex[2], { yaw: yawOf(fwd) }); grand(dim, set, g, 4.5); shake(player, 0.5, 0.2); strikeNear(add(g, { x: 0, y: 1, z: 0 }), 2.6, 0.8); if (name === "rex_ice") for (const e of help.near(g, 3)) effect(e, "slowness", 50, 2); });
  }
  switch (plain ? "stay" : b.b) {
    case "beam": {                                               // the staff cuts nothing: a small ring of light opens at its head, and a shaft of light goes from it; its last blow is a ray, fine as a thread, through everything on its line
      const great = !!b.great, set = rex?.[0] ?? "rs", range = b.range ?? 16, see = (() => { try { return player.getViewDirection().y || 0; } catch { return 0; } })(), wheel = `qa_${name}0_ring`;
      const off = e => { const d = { x: e.location.x - o.x, z: e.location.z - o.z }, l = Math.hypot(d.x, d.z) || 1; return Math.acos(Math.max(-1, Math.min(1, (d.x * fwd.x + d.z * fwd.z) / l / (Math.hypot(fwd.x, fwd.z) || 1)))); };
      const foe = help.near(add(o, fwd, range * 0.5), range * 0.6).filter(e => alive(e) && off(e) < 0.5).sort((a, c) => off(a) - off(c))[0], tip = W([0.3, 1.55, 1.2]);
      const bit = (p, at, d, o_) => { const pc = q.pieces?.find(x => x.p === p); if (pc) throwPiece(dim, name, pc, at, d, o_); }, dust = (at, n, sp, sz = 0.2) => { for (let i = 0; i < n; i++) bit("sliver", at, unit({ x: rnd(-1, 1), y: rnd(-0.6, 1), z: rnd(-1, 1) }), { speed: sp * rnd(0.3, 1), life: rnd(0.4, 1.0), size: sz * rnd(0.5, 1.2) }); };
      const D = unit(foe ? { x: foe.location.x - tip.x, y: foe.location.y + 1 - tip.y, z: foe.location.z - tip.z } : { x: fwd.x, y: see, z: fwd.z }), life = 0.6, L = 3.6, wait = great ? 4 : 1;
      let far = range; for (let k = 1; k < range; k++) { const p = add(tip, D, k); try { const c = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }); if (c && !c.isAir && !c.isLiquid) { far = k; break; } } catch { far = k; break; } }
      put(dim, wheel, tip, D, great ? 1.35 : 0.8, { grow: 0.6, rot: rnd(0, 360), rate: 260, hold: 1.2, life: life + wait / 20 + 0.15 });
      for (let i = 0, m = great ? 10 : 4; i < m; i++) { const d = unit({ x: rnd(-1, 1), y: rnd(-1, 1), z: rnd(-1, 1) }); bit("sliver", add(tip, d, great ? 1.5 : 0.9), add(O, d, -1), { speed: great ? 6 : 5, life: 0.25, size: rnd(0.1, 0.22) }); }      // (drawn in to the head of it)
      after(wait, () => {
        if (!alive(player)) return; sfx(player, "bw.el_zap", great ? 0.8 : 0.5, great ? 0.9 : 1.5);
        const burst = (at, z) => { put(dim, wheel, at, add(O, D, -1), z, { grow: 0.8, swell: 0.8, rot: rnd(0, 360), rate: 300, hold: 4, life: 0.35 }); dust(at, great ? 11 : 7, great ? 4 : 3); };
        const fed = e => { help.deal(e, dmg * (great ? 3.8 : 4.9)); if (cur.fed || cur.isSkill) return; cur.fed = true; const g = getState(player); g.gauge = Math.min(CFG.GAUGE_MAX, g.gauge + (CLASSES[cur.w.cls]?.gain ?? 8)); g.lastCombat = system.currentTick; };      // (what it strikes fills the bar, as a blow would)
        if (!great) {                                              // a slim beam, there at once, to the first thing on its line, and a bolt of light that runs down it
          let end = far, got = []; for (let k = 0; k <= far && !got.length; k += 0.8) { got = help.near(add(tip, D, k), 1.1).filter(alive); if (got.length) end = Math.max(1.2, k); }
          const l = 2.3, m = Math.max(1, Math.ceil(end / l)); for (let k = 0; k < m; k++) picture(dim, name, 0, add(tip, D, Math.min(end, l * (k + 0.5))), D, l * 1.06, { life: 0.34 });
          put(dim, `qa_${name}0_lance`, add(tip, D, 1.2), D, 1.7, { grow: 0.35, move: D, speed: Math.max(12, end / 0.14), life: 0.14 }); put(dim, wheel, tip, D, 1.1, { grow: 0.5, swell: 0.7, rot: rnd(0, 360), rate: 420, hold: 3, life: 0.3 }); shake(player, 0.16, 0.12);
          for (let k = 1; k < end; k += 1.5) dust(add(tip, D, k), 1, 0.9, 0.15); after(1, () => { if (got.length || far < range) { burst(add(tip, D, end), 0.75); dust(add(tip, D, end), 5, 5, 0.22); } for (const e of got) if (alive(e)) fed(e); }); return;
        }
        const n = Math.max(1, Math.ceil(far / L)); for (let k = 0; k < n; k++) after(Math.floor(k / 3), () => picture(dim, name, 0, add(tip, D, L * (k + 0.5)), D, L, { life }));      // (length after length of it, end to end)
        const hit = () => { const done = new Set(); for (let k = 1; k <= far; k += 1.4) for (const e of help.near(add(tip, D, k), 1.3)) if (!done.has(e.id) && alive(e)) { done.add(e.id); fed(e); burst({ ...e.location, y: e.location.y + 1 }, 0.7); } };
        for (const k of [1, 5, 9]) after(k, hit); shake(player, 0.25, 0.2); for (let k = 0.6; k < far; k += 0.9) after(3 + Math.floor(rnd(0, 9)), () => dust(add(tip, D, k), 2, 1.0, 0.17));      // (and dust of it drifting off all down the line)
        if (great && foe) after(9, () => { if (alive(foe)) { spawn3d(dim, "star_pillar", { ...foe.location }, 0.55, { yaw: yawOf(fwd) }); grand(dim, set, { ...foe.location }, 4); help.deal(foe, dmg); } });
      });
      return;
    }
    case "fly": case "boomerang": {
      const sp = b.speed ?? 12, range = b.range ?? 10, spin = (st.s ?? 0) > 300;
      draw({ k, up, swell: spin ? 2.4 : undefined, tint: 0.85, life: q.life * 0.7 });           // the cut stays where it was made ...
      after(2, () => {                                                                             // ... and its edge comes away and flies
        if (!alive(player)) return;
        if (b.b === "fly") {
          const life = Math.min(q.life, range / sp + 0.15) / (st.a ? 0.7 : 0.8);
          draw({ k: k * (spin ? 0.8 : 1), up, bare: true, trail: true, speed: sp, life, wait: 2 });
          const hit = new Set(); let pierced = 0;
          for (let i = 1; i <= Math.ceil(life * 16); i++) after(i, () => {
            if (pierced > (b.pierce ?? 1)) return;
            for (const e of help.near(add(at, fwd, sp * i / 20), len * 0.45)) { if (hit.has(e.id)) continue; hit.add(e.id); pierced++; help.deal(e, dmg); }
          });
        } else {
          const a = sp * sp / (2 * range), life = 2 * sp / a;           // out to `range`, and back again
          draw({ k: k * 0.85, up, bare: true, trail: true, speed: sp, acc: add(O, fwd, -a), life: Math.min(life, q.life * 3) / 0.8 });
          const out = new Set(), back = new Set();
          for (let i = 1; i <= Math.ceil(life * 20); i++) after(i, () => {
            const t = i / 20; strikeNear(add(at, fwd, sp * t - a * t * t / 2), len * 0.4, 1, t < life / 2 ? out : back);
          });
        }
      });
      break;
    }
    case "delay": {
      draw({ k, up, v: 0 });
      after(b.ticks ?? 8, () => { draw({ k: k * 1.08, up, v: 1, bare: true, wait: b.ticks ?? 8 }); strikeNear(add(at, ride(20)), len * 0.5, 1.4); sfx(player, "bw.clash", 0.8, 1.4); });
      break;
    }
    case "echo": {
      draw({ k, up });
      const mc = [-cut.c[0], cut.c[1], cut.c[2]];
      after(b.ticks ?? 10, () => { if (!alive(player)) return; draw({ k: k * 1.05, up: up + 0.15, mirror: true, bare: true, wait: b.ticks ?? 10 }); strikeNear(add(W(mc), ride(20)), len * 0.45, 0.8); });
      break;
    }
    case "fall": {
      const n = b.count ?? 5, h = b.height ?? 6, life = q.life, sp = h / Math.max(0.2, life * 0.55);
      for (let i = 0; i < n; i++) after(i * 2, () => {
        const g = W([rnd(-2.2, 2.2), 0, rnd(1.5, 5)]), top = { x: g.x, y: g.y + h, z: g.z };
        picture(dim, name, i % q.v, top, { x: 0, y: -1, z: 0 }, len, { speed: sp, life });
        after(Math.round(h / sp * 20), () => strikeNear(g, 1.3, 0.7));
      });
      break;
    }
    case "ground": {
      draw({ k, up });                                             // the cut, and the wave it sets running along the ground, standing across its path
      const sp = b.speed ?? 10, range = b.range ?? 10, life = Math.min(q.life * 1.5, range / sp + 0.1), g = add(W([0, 0, 1.6]), { x: 0, y: 0.3, z: 0 });
      after(2, () => picture(dim, name, v0, g, r, len, { move: fwd, speed: sp, life }));      // (laid left to right, so its top is up)
      const hit = new Set();
      for (let i = 1; i <= Math.ceil(life * 20); i++) after(i + 2, () => strikeNear(add(g, fwd, sp * i / 20), 1.4, 1, hit));
      break;
    }
    case "multi":                                                  // several at once, fanned: each in a plane of its own
      (b.layout ?? [[0, 0, 1, 0, 0]]).forEach(([across, , ln, fan, delay], i) =>
        after(delay, () => { if (alive(player)) draw({ k: k * ln, up: up + across * 0.12, fan: fan * 1.6, bare: i > 0, trail: i > 0, wait: delay }); }));
      break;
    default:                                                       // "stay": it lies where it was cut
      draw({ k, up });
  }
  if (M.thump && depth === 0 && !cur.isSkill && !st.a && !plain) after(2, () => {       // (a heavy head: the ground before them is struck with every blow)
    if (!alive(player)) return; const g = W([0.1, 0.05, Math.min(3.4, st.r * 0.8)]); qiShock(dim, name, g, fwd, M.thump); shake(player, 0.18 + 0.2 * M.thump, 0.15);
  });
  if (depth === 0) stage(player, cur, s, st, name, W, fwd);
  if (b.pair && depth === 0) after(1, () => qiCut(player, cur, s, help, b.pair, 1));
}

/** Every qi sword, for the test kit (/scriptevent bw:qikit [page]). */
export const QI_SWORDS = Object.keys(QI).filter(n => QI[n].item).map(n => QI[n].item);
