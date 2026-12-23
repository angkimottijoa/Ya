// Pieces that fly, fall, whirl and are flung about: many to one call (tools/firemotes.py; tools/tigermotes.py). Each beast has a set of its own:
// "jf" the Vermilion Bird's fire, "jt" the White Tiger's rock, wind and gold; the ways they move are the same for every set.
import { MolangVariableMap } from "@minecraft/server";
import { ration } from "./load.js";
const DEF = {                                            // (what each way they move wants, where nothing else is asked)
  burst: { n: 20, r: 3, size: 0.4, life: 0.8, up: 2, lo: -0.6 }, ring: { n: 24, r0: 0.6, r1: 6, size: 0.6, life: 0.7, h: 0.5 },
  vortex: { n: 40, dur: 1.5, r: 3, h: 8, w: 260, size: 0.45, life: 1.2, taper: 0.4 }, fall: { n: 24, dur: 2, r: 6, h: 7, v: 1.6, size: 0.3, life: 2.6 },
  smoulder: { n: 24, dur: 2, r: 5, h: 1.6, size: 0.28, life: 0.8 }, spark: { n: 12, sp: 9, size: 0.35, life: 0.7, lo: -0.2 }, rose: { size: 2, life: 0.4 }, smoke: { n: 5, r: 1.5, h: 4, size: 1.1, life: 1.6 },
  rubble: { n: 12, sp: 9, size: 0.4, life: 1.1, lo: 0.5 } };
/** (No piece is ever so big that its dots show like bricks: a greater art has more of them, not larger.)
 * Lets go pieces of `set` at `p`, moving as `how` says; `o` over its defaults above. One call to the game, however many the pieces. */
export function motes(dim, set, how, p, o = {}) {
  try { const m = new MolangVariableMap(), q = { ...DEF[how], ...o }; if (how !== "rose") q.size = Math.min(q.size, how === "smoke" ? 0.85 : 0.58); if (q.n > 4) q.n = ration(q.n, q.life); for (const k in q) m.setFloat("variable." + k, q[k]); dim.spawnParticle(`bw:${set}_${how}`, p, m); } catch { /* unloaded, or an older pack */ }
}
/**
 * What goes out over the ground from a great blow: two rings of the beast's own pieces running to its edge, one behind the other, what it throws up, and the
 * dust or spray behind. All of it pieces in the air, nothing painted flat on the ground or stood up like a board. `p`: on the ground; `s`: its reach, in blocks.
 */
export function grand(dim, set, p, s) {
  const g = { x: p.x, y: p.y + 0.08, z: p.z };
  motes(dim, set, "ring", g, { n: Math.round(12 + 1.6 * s), r0: s * 0.15, r1: s, size: 0.35 + 0.045 * s, life: 0.5 + 0.035 * s, h: 0.5 + 0.12 * s }); motes(dim, set, "ring", g, { n: Math.round(8 + s), r0: 0.4, r1: s * 0.6, size: 0.45 + 0.05 * s, life: 0.6 + 0.04 * s, h: 0.8 + 0.18 * s });
  motes(dim, set, "rubble", g, { n: Math.round(6 + s), sp: 7 + 0.8 * s, size: 0.26 + 0.03 * s, life: 0.9 + 0.03 * s, lo: 0.5 }); motes(dim, set, "smoke", g, { n: Math.round(3 + s * 0.35), r: s * 0.5, h: 1.5 + s * 0.12, size: 0.6 + 0.06 * s, life: 1.2 });
}
/** The whole of a burst: the flash, pieces thrown out, darts, and (from `s` 2.5 up) smoke. `s`: about how far it reaches, in blocks. */
export function blaze(dim, set, p, s, k = 1) {
  motes(dim, set, "rose", p, { size: s * 0.8, life: 0.3 + 0.05 * s }); motes(dim, set, "burst", p, { n: Math.round((8 + 5 * s) * k), r: s * 1.25, size: 0.22 + 0.09 * s, life: 0.5 + 0.09 * s });
  motes(dim, set, "spark", p, { n: Math.round((5 + 3.4 * s) * k), sp: 5 + 2.4 * s, size: 0.24 + 0.05 * s, life: 0.45 + 0.07 * s }); if (s >= 2.5) motes(dim, set, "smoke", p, { n: Math.round(1 + s * 0.6), r: s * 0.7, h: s * 0.9, size: 0.45 + 0.07 * s });
}
