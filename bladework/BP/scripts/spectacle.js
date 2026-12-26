// The great pictures (tools/spectacle.py): what a sword is about, called up whole at the height of its weapon skill - the
// galaxy turning underfoot with planets and constellations circling the swordsman, the moon rising, the lotus opening -
// and the shockwaves of the divine beasts, the Azure Dragon's, the Vermilion Bird's and the White Tiger's.
import { late } from "./load.js";
import { getState } from "./state.js";
import { MolangVariableMap } from "@minecraft/server";
import { after, starburst, seaBurst, rightOf } from "./util.js";
import { FLIGHTS } from "./flights.js";
import { motes } from "./motes.js";

const UP = { x: 0, y: 1, z: 0 }, rnd = (a, b) => a + Math.random() * (b - a);
const lift = (p, y) => ({ x: p.x, y: p.y + y, z: p.z });
const round = (p, a, r, y = 0) => ({ x: p.x + Math.cos(a) * r, y: p.y + y, z: p.z + Math.sin(a) * r });

/** Show picture `id` (with its variant: "galaxy_disc0") at `at`, `size` its half width; it may circle `at` (`r` out, `w` deg/s, from `a`), spin, swell and rise. */
export function show(dim, id, at, size, life, o = {}) {
  const m = new MolangVariableMap(), set = (k, v) => m.setFloat(`variable.${k}`, v), d = o.n ?? UP;
  set("dx", d.x); set("dy", d.y); set("dz", d.z); set("size", size); set("life", life); set("grow", o.grow ?? 0.7); set("swell", o.swell ?? 0);
  set("rot", o.rot ?? 0); set("rate", o.rate ?? 0); set("orad", o.r ?? 0); set("ow", o.w ?? 0); set("oph", o.a ?? 0); set("otilt", o.tilt ?? 0); set("rise", o.rise ?? 0);
  try { dim.spawnParticle(`bw:sp_${id}`, at, m); } catch { /* unloaded, or an older pack */ }
}

// ---- the models (tools/spectacle3d.py): each lives out its own animation and is gone
const LIVES = { fire_wings: 15, tiger_blow: 4.85, blow_night: 5.7, blow_moon: 6.15, blow_ground: 3.4, azure_sweep: 1.25, azure_sweep_l: 1.25, azure_surge: 1.8, azure_cast: 1.75, azure_thunder: 1.75, azure_upwell: 2.7, sky_sea: 6.3, flow_dragon: 3.25, flow_again: 1.7, flow_river: 3.35, flow_river2: 1.7, ember_brush: 1.95, ember_rebirth: 1.75, black_heaven: 2.1, tiger_talons: 1.95, tiger_gorge: 2.8, tiger_upheaval: 2.1, ember_wings: 3.3, ember_dawn: 3.3, ember_galaxy: 5.2, basalt_pen: 6.2, red_sun: 3.2, ember_quill: 1.25, tiger_peak: 3.3, dragon_falls: 4.8, azure_break: 1.15, tiger_rend: 1.15, ember_fan: 1.1, jade_bite: 1.15, black_shatter: 1.05, black_tear: 32, black_mend: 2.3, black_way: 26, black_realm: 26, black_cut: 0.62, black_rift: 1.5, black_scales: 1.3, tiger_art: 6.78, great_wave: 3.9, storm_bolt: 0.95, hex_field: 2.8, stone_eye: 2.7, stone_patch: 1.9, stone_crust: 7, crust_burst: 1.5, tiger_ridge: 3.1, ember_sun: 3.4, black_hole: 2.6, galaxy: 3.4, whale: 2.4, lotus: 2.8, clock: 2.6, azure_wave: 1.6, ember_plumes: 1.6, ember_seal: 3.4, tiger_axe: 2.45, tiger_crag: 1.6, ember_spire: 1.6, tiger_fissure: 2.3, sea_crown: 1.9, tiger_maw: 1.6, tiger_gale: 1.5, ember_crown: 1.9, ember_bloom: 2.6, tiger_fangs: 1.5, tiger_rift: 1.7, tiger_swipe: 0.95, ember_vortex: 1.9, flame_plumes: 1.6, flame_vortex: 1.9, sky_bolt: 0.7, phoenix_chick: 13, black_tortoise: 3.0, jade_spires: 1.9, shell_dome: 5.6, shell_shock: 1.4, storm_cloud: 7.6,
  ice_berg: 2.0, ice_bloom: 2.3, star_dipper: 3.0, star_meteor: 1.35, night_claw: 1.7, drake_sigil: 2.7, tide_crown: 1.9, levi_crown: 1.9, tide_crest: 2.6, tide_shark: 9.0, tide_trident: 2.5, ice_lance: 7.0, ice_prison: 3.7, star_chain: 2.6, star_sphere: 11.0, star_pillar: 1.5, star_seal: 4.2, judge_throw: 7.0, judge_hammer: 2.3, judge_quake: 1.7, judge_bolt: 0.7, night_gate: 2.6, night_eye: 11.0, night_wraith: 6.0, night_hands: 2.5, levi_jaws: 1.5, abyss_maw: 3.1, drake_blade: 9.0, drake_wings: 11.0, drake_fall: 2.6 };
const up3 = [], MAX3 = 16;                                                // (no more than this many stand at once: the oldest gives way)
/** Calls up the model `bw:<name>` at `at`: `size` times its own size; o: yaw, pitch, roll (degrees), life (s), keep (never made to give way). Returns the entity, or null. */
export function spawn3d(dim, name, at, size = 1, o = {}) {
  if (!o.keep && late() && up3.filter(q => { try { return q.typeId === `bw:${name}`; } catch { return false; } }).length >= 2) return null;      // (lag: of a thing there are two of already, no third while the ticks come late)
  let e; try { e = dim.spawnEntity(`bw:${name}`, at); } catch { return null; }
  try { e.setProperty("bw:size", Math.max(0.05, Math.min(6, size))); if (o.yaw !== undefined) e.setProperty("bw:yaw", ((o.yaw % 360) + 360) % 360); if (o.pitch) e.setProperty("bw:pitch", o.pitch); if (o.roll) e.setProperty("bw:roll", ((o.roll + 540) % 360) - 180); e.teleport(at, { rotation: { x: 0, y: ((((o.yaw ?? 0) + 180) % 360) + 360) % 360 - 180 } }); } catch { /* an older pack */ }
  const drop = () => { const i = up3.indexOf(e); if (i >= 0) up3.splice(i, 1); try { if (e.isValid) e.remove(); } catch { /* gone */ } };
  if (!o.keep) up3.push(e); if (up3.length > MAX3) { const old = up3.shift(); try { if (old.isValid) old.remove(); } catch { /* gone */ } }
  after(Math.ceil((o.life ?? LIVES[name] ?? 2) * 20), drop);
  return e;
}
/**
 * One of the great flights (tools/flightmove.py), set down once at `hub`, going the way `f` faces: the model carries its whole movement in itself. What is here is only for what happens
 * round it: each tick `step()`; then `head`, `way` (where it is going), `body(u)`: 0 its neck, 1 the end of its tail; `tick`, `up`, `hit`: the ticks its head comes out of the ground, and goes into it.
 */
export class Flight {
  constructor(dim, name, hub, f, fit = 1) {
    const D = FLIGHTS[name]; Object.assign(this, { D, dim, hub: { ...hub }, f, r: rightOf(f), fit, tick: 0, up: D.up, hit: D.hit, ticks: D.ticks, off: { x: 0, z: 0 }, glide: null });
    this.S = [0]; for (let i = 1; i < D.ticks; i++) this.S.push(this.S[i - 1] + Math.hypot(...[0, 1, 2].map(k => D.head[i * 3 + k] - D.head[i * 3 - 3 + k])));
    this.entity = spawn3d(dim, name + "_flight", hub, D.size * fit, { yaw: yawOf(f), life: D.life, keep: true });
  }
  at(i) {                                                                 // where its head is at tick `i` (it may lie between two)
    const H = this.D.head, a = Math.max(0, Math.min(this.ticks - 1.001, i)), n = Math.floor(a), w = a - n, [x, y, z] = [0, 1, 2].map(k => (H[n * 3 + k] * (1 - w) + H[n * 3 + 3 + k] * w) * this.fit);
    return { x: this.hub.x + this.off.x + this.r.x * x + this.f.x * z, y: this.hub.y + y, z: this.hub.z + this.off.z + this.r.z * x + this.f.z * z };
  }
  get head() { return this.at(this.tick); }
  get way() { const a = this.at(this.tick - 1), b = this.at(this.tick + 1), l = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z) || 1; return { x: (b.x - a.x) / l, y: (b.y - a.y) / l, z: (b.z - a.z) / l }; }
  body(u) { const S = this.S, t = Math.min(this.ticks - 1, this.tick), want = S[t] - u * this.D.long; let i = t; while (i > 0 && S[i] > want) i--; return want <= 0 ? this.at(0) : this.at(i + (S[i + 1] > S[i] ? (want - S[i]) / (S[i + 1] - S[i]) : 0)); }
  /** All of it shifts by `d` (level, blocks) over `n` ticks, gently: so that where it comes down is where it is wanted. */
  shift(d, n) { this.glide = { d, n, k: 0, from: { ...this.off } }; }
  step() {
    this.tick++; const g = this.glide; if (!g) return;
    g.k++; const q = g.k / g.n, w = q * q * q * (q * (q * 6 - 15) + 10); this.off = { x: g.from.x + g.d.x * w, z: g.from.z + g.d.z * w }; if (g.k >= g.n) this.glide = null;
    try { this.entity?.teleport({ x: this.hub.x + this.off.x, y: this.hub.y, z: this.hub.z + this.off.z }); } catch { /* gone */ }
  }
  remove() { try { if (this.entity?.isValid) this.entity.remove(); } catch { /* gone */ } }
}
/** A ring of the sea or of flame (sea_crown, ember_crown) about `at`, `size` or as much of it as leaves the wielder, and the eye behind them, outside it. */
export function crown(dim, name, at, size, who) {
  let d = 99; try { const l = who.location; d = Math.hypot(l.x - at.x, l.z - at.z); } catch { /* gone */ }
  return spawn3d(dim, name, at, Math.max(0.6, Math.min(size, d / 3.3)), { yaw: Math.random() * 360 });
}
/** One of the sky-filling ones (tools/colossus3d.py) at `at`, going along `f`; under a roof it is only as tall as there is room for (`tall`: its height at size 1). */
export function colossus(dim, name, at, size, f, tall = 7) {
  let room = 40; for (let y = 3; y < tall * size && y < 40; y += 2) { try { const b = dim.getBlock({ x: Math.floor(at.x), y: Math.floor(at.y + y), z: Math.floor(at.z) }); if (b && !b.isAir && !b.isLiquid) { room = y; break; } } catch { break; } }
  return spawn3d(dim, name, at, Math.max(0.5, Math.min(size, room >= 40 ? size : room / tall)), { yaw: yawOf(f), keep: name === "great_wave" });      // (a wave runs its whole way: it is never the one that gives way)
}
/** The yaw that turns something to face along `f`. */
export const yawOf = f => Math.atan2(-f.x, f.z) * 180 / Math.PI;

/**
 * The Vermilion Bird's fire comes in two makings, "ember_*" (its wings) and "flame_*" (flame itself); the menu picks one, or
 * (0) lets them take turns. `what`: "plumes" or "vortex"; `who`: the wielder.
 */
const turns = {};
export function emberFire(what, who = null) { let pick = 0; try { pick = who ? getState(who).ember ?? 0 : 0; } catch { /* */ } if (!pick) pick = 1 + (turns[what] = ((turns[what] ?? 1) + 1) % 2); return (pick === 1 ? "ember_" : "flame_") + what; }

/** Stars let go round `at`: they hang in the air, circle slowly and rise. */
export function stars(dim, at, n, r, life = 1.8) {
  for (let i = 0; i < n; i++) after(i % 6, () => show(dim, `star${i % 2}`, lift(at, rnd(0.3, 2.6)), rnd(0.14, 0.42), life * rnd(0.7, 1.2), { r: r * rnd(0.45, 1.15), a: rnd(0, 360), w: rnd(25, 80), tilt: rnd(-0.5, 0.5), rise: rnd(0.1, 0.6) }));
}

// what each qi calls up as its skill gathers (`open`) and at its last blow (`close`); `f` the way the swordsman faces
const SIGNS = {
  // (the models stand in the round; the moon, the aurora and the sun's seal are pictures)
  galaxy: {
    open: (d, p) => { spawn3d(d, "galaxy", lift(p, 0.1), 0.62); stars(d, p, 10, 3); },
    close: (d, p, f) => {
      spawn3d(d, "galaxy", lift(p, 0.15), 1.15); stars(d, p, 20, 4.2, 2.4);
      after(5, () => { const s = { x: -f.z, z: f.x }; for (const k of [-1, 1]) show(d, `constellation${k > 0 ? 1 : 0}`, { x: p.x + f.x * 2.6 + s.x * k * 2.4, y: p.y + 3.3, z: p.z + f.z * 2.6 + s.z * k * 2.4 }, 1.9, 2.2, { grow: 0, rise: 0.12 }); });
    },
  },
  whale: { close: (d, p, f) => spawn3d(d, "whale", { x: p.x + f.x * 4, y: p.y, z: p.z + f.z * 4 }, 1.25, { yaw: yawOf({ x: -f.x, z: -f.z }) }) },
  moon: { close: (d, p, f) => { show(d, "moon0", { x: p.x + f.x * 5, y: p.y + 3.4, z: p.z + f.z * 5 }, 2.6, 2.4, { rise: 0.5, grow: 0.25 }); stars(d, p, 10, 3.4); } },
  aurora: { open: (d, p) => wall(d, "aurora0", p, 3, 3.2, 2.4, 1.6), close: (d, p) => { wall(d, "aurora0", p, 5, 4.2, 2.8, 2.4); stars(d, p, 12, 3.6); } },
  lotus: { open: (d, p) => spawn3d(d, "lotus", lift(p, 0.05), 0.55), close: (d, p) => { spawn3d(d, "lotus", lift(p, 0.05), 1.15); stars(d, p, 8, 3.4); } },
  clockwork: { open: (d, p, f) => spawn3d(d, "clock", { x: p.x - f.x * 1.6, y: p.y + 0.2, z: p.z - f.z * 1.6 }, 0.55, { yaw: yawOf({ x: -f.x, z: -f.z }) }), close: (d, p, f) => spawn3d(d, "clock", { x: p.x + f.x * 3.6, y: p.y, z: p.z + f.z * 3.6 }, 1.0, { yaw: yawOf({ x: -f.x, z: -f.z }) }) },
  void: { open: (d, p, f) => spawn3d(d, "black_hole", lift(p, 2.0), 0.38, { yaw: yawOf(f) }), close: (d, p, f) => spawn3d(d, "black_hole", { x: p.x + f.x * 3.4, y: p.y + 0.3, z: p.z + f.z * 3.4 }, 1.15, { yaw: yawOf(f) }) },
  gravity: { close: (d, p, f) => spawn3d(d, "black_hole", { x: p.x + f.x * 3.2, y: p.y + 0.2, z: p.z + f.z * 3.2 }, 0.9, { yaw: yawOf(f) }) },
  radiant: { close: (d, p) => { show(d, "sun_seal0", lift(p, 0.12), 3.8, 1.8, { rate: 40 }); show(d, "sun_seal0", lift(p, 4.2), 2.4, 1.8, { rate: -50 }); } },
};
SIGNS.lotus_bloom = SIGNS.lotus; SIGNS.radiant_cross = SIGNS.radiant;

/** `n` of an upright picture standing in a circle round `at`. */
function wall(d, id, at, n, r, life, half) { for (let i = 0; i < n; i++) { const p = round(at, i * 6.283 / n + 0.4, r); show(d, id, lift(p, half * 0.64), half, life, { grow: 0.3 }); } }

/** The sign of qi `name`: as its skill begins (`last` false) or lets go. */
export function sign(dim, name, at, f, last) { const s = SIGNS[name]; s?.[last ? "close" : "open"]?.(dim, at, f); }

const shockAt = new Map();
/**
 * A divine beast's shockwave at `at` (on the ground), `R` blocks out. `beast`: "azure" - a ring of breakers and lightning,
 * waves rearing up round it; "ember" - a wheel of burning feathers, plumes shooting up; "tiger" - the ground raked open, fangs
 * of steel driven up. `key`: no more than one of these in 6 ticks for it (a flurry of blows asks for many).
 */
export function beastShock(dim, beast, at, R, key = null, who = null) {
  const now = Date.now();
  if (key) { if (now - (shockAt.get(key) ?? 0) < 300) return; shockAt.set(key, now); if (shockAt.size > 60) shockAt.clear(); }
  const turn = rnd(0, 360), big = R >= 4;
  // the thing itself, in the round, and pieces flying: nothing painted flat on the ground, nothing stood up like a board
  if (beast === "azure") { seaBurst(dim, at, R); if (big) crown(dim, "sea_crown", at, R / 3.2, who); return; }
  if (beast === "tiger") {
    if (big) after(1, () => spawn3d(dim, "tiger_crag", at, R / 3.1, { yaw: turn }));
    motes(dim, "jt", "rubble", at, { n: Math.round(6 + 2 * R), sp: 6 + R, size: 0.2 + 0.05 * R, life: 1, lo: 0.6 }); motes(dim, "jt", "ring", at, { n: Math.round(8 + 2 * R), r0: 0.3, r1: R, size: 0.24 + 0.06 * R, life: 0.55, h: 0.6 }); motes(dim, "jt", "smoke", at, { n: big ? 6 : 2, r: R * 0.5, h: 1.2, size: 0.35 + 0.1 * R, life: 1.1 }); return;
  }
  if (beast === "ember") { motes(dim, "jf", "ring", at, { n: Math.round(8 + 2.5 * R), r0: 0.4, r1: R, size: 0.28 + 0.07 * R, life: 0.6, h: 0.7 }); motes(dim, "jf", "burst", lift(at, 0.4), { n: Math.round(6 + 3 * R), r: R * 0.8, size: 0.2 + 0.05 * R, life: 0.8, lo: 0.1 }); }
  const [id, span] = { ember: [emberFire("plumes", who), 3.4], tortoise: ["shell_shock", 3.5] }[beast];      // (span: how far out each reaches at size 1, in blocks)
  let yaw = turn; if (beast === "ember" && who) try { yaw = who.getRotation().y; } catch { /* gone */ }                 // (the bird's two wings open to either side of the way they look)
  after(1, () => spawn3d(dim, id, at, R * (beast === "ember" ? 1.1 : 0.9) / span, { yaw }));
}
