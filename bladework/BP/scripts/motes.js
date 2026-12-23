// Pieces that fly, fall, whirl and are flung about: many to one call (tools/firemotes.py; tools/tigermotes.py). Each beast has a set of its own:
// "jf" the Vermilion Bird's fire, "jt" the White Tiger's rock, wind and gold; the ways they move are the same for every set.
import { MolangVariableMap } from "@minecraft/server";
const DEF = {                                            // (what each way they move wants, where nothing else is asked)
  burst: { n: 20, r: 3, size: 0.4, life: 0.8, up: 2, lo: -0.6 }, ring: { n: 24, r0: 0.6, r1: 6, size: 0.6, life: 0.7, h: 0.5 },
  vortex: { n: 40, dur: 1.5, r: 3, h: 8, w: 260, size: 0.45, life: 1.2, taper: 0.4 }, fall: { n: 24, dur: 2, r: 6, h: 7, v: 1.6, size: 0.3, life: 2.6 },
  smoulder: { n: 24, dur: 2, r: 5, h: 1.6, size: 0.28, life: 0.8 }, spark: { n: 12, sp: 9, size: 0.35, life: 0.7, lo: -0.2 }, rose: { size: 2, life: 0.4 }, wall: { a0: 0, arc: 360 }, smoke: { n: 5, r: 1.5, h: 4, size: 1.1, life: 1.6 },
  rubble: { n: 12, sp: 9, size: 0.4, life: 1.1, lo: 0.5 } };
/** Lets go pieces of `set` at `p`, moving as `how` says; `o` over its defaults above. One call to the game, however many the pieces. */
export function motes(dim, set, how, p, o = {}) {
  try { const m = new MolangVariableMap(), q = { ...DEF[how], ...o }; for (const k in q) m.setFloat("variable." + k, q[k]); dim.spawnParticle(`bw:${set}_${how}`, p, m); } catch { /* unloaded, or an older pack */ }
}
/**
 * What is thrown over the whole of a great blow (tools/grandmotes.py), one over another: the sunburst, the pillar out of it, two rings running out over the
 * ground, and the wall that stands at their edge. `p`: on the ground; `s`: about the reach of it, in blocks; `o` may leave parts out ({ pillar: 0 }); `o.f`: the way
 * the wielder faces - the wall then stands only before them and to either side, never between them and the eye that follows them.
 */
export function grand(dim, set, p, s, o = {}) {
  const g = { x: p.x, y: p.y + 0.08, z: p.z };
  if (o.rays !== 0) motes(dim, set, "rays", { x: p.x, y: p.y + (o.up ?? s * 0.35), z: p.z }, { n: 1, size: s * 1.25, life: 0.5 + 0.03 * s });
  if (o.pillar !== 0) motes(dim, set, "pillar", g, { n: 1, size: s * 0.42, h: s * (o.pillar ?? 1.1), life: 0.65 + 0.03 * s });
  if (o.halo !== 0) { motes(dim, set, "halo", g, { n: 1, size: s * 1.3, life: 0.6 + 0.03 * s }); motes(dim, set, "halo", { ...g, y: g.y + 0.12 }, { n: 1, size: s * 0.8, life: 0.45 + 0.03 * s }); }
  if (o.wall !== 0) motes(dim, set, "wall", g, { n: Math.round((o.wall ?? 6 + s) * (o.f ? 0.65 : 1)), a0: o.f ? Math.atan2(o.f.z, o.f.x) * 180 / Math.PI : 0, arc: o.f ? 200 : 360, r0: s * 0.35, r1: s, size: 0.7 + s * 0.13, h: 0.6 + s * 0.16, life: 0.55 + 0.04 * s });
}
/** The whole of a burst: the flash, pieces thrown out, darts, and (from `s` 2.5 up) smoke. `s`: about how far it reaches, in blocks. */
export function blaze(dim, set, p, s, k = 1) {
  motes(dim, set, "rose", p, { size: s * 0.8, life: 0.3 + 0.05 * s }); motes(dim, set, "burst", p, { n: Math.round((8 + 5 * s) * k), r: s * 1.25, size: 0.22 + 0.09 * s, life: 0.5 + 0.09 * s });
  motes(dim, set, "spark", p, { n: Math.round((5 + 3.4 * s) * k), sp: 5 + 2.4 * s, size: 0.24 + 0.05 * s, life: 0.45 + 0.07 * s }); if (s >= 2.5) motes(dim, set, "smoke", p, { n: Math.round(1 + s * 0.6), r: s * 0.7, h: s * 0.9, size: 0.45 + 0.07 * s });
}
