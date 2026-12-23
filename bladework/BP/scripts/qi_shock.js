// The shockwaves of the sword qi: where a heavy blow lands, and through a weapon skill, each qi breaks over the ground in a
// form of its own - rock and briar burst up in spikes, water and sound roll out in rings, the lotus opens a crown of
// itself, wind and petals climb in a column, the void draws in before it lets go. All of it is drawn with that qi's own
// pictures (tools/qiwarp.py) and its own flying things (tools/qiart.py piece()), so no two are alike. Only for the eye:
// what a blow strikes is decided by the move (attack.js) and the qi's behaviour (qi.js).
import { QI } from "./qi_data.js";
import { after, ring, starburst } from "./util.js";
import { put, picture, throwPiece, unit, add, rnd } from "./qi.js";

const UP = { x: 0, y: 1, z: 0 };
const around = (f, deg) => { const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return { x: f.x * c - f.z * s, y: 0, z: f.z * c + f.x * s }; };

// qi: [the form of its shockwave, how many of them, its tempo in ticks, the second form its skill ends on]
const FORMS = {
rex_tide: ["rise", 3, 1, "crown"], rex_ice: ["spikes", 7, 1, "crown"], rex_star: ["crown", 5, 1, "column"], rex_judge: ["rise", 3, 1, "crown"], rex_night: ["cross", 4, 2, "spikes"], rex_levi: ["spikes", 6, 1, "cross"], rex_drake: ["spikes", 8, 1, "crown"],
  crane: ["crown", 4, 2, "column"], galaxy: ["draw", 3, 2, "wheels"], lotus: ["crown", 6, 1, "waves"], lotus_bloom: ["crown", 8, 1, "column"], qilin: ["cracks", 6, 1, "waves"], qilin_hoof: ["waves", 2, 2, "cracks"],
  ninetails: ["crown", 9, 1, "draw"], whale: ["waves", 3, 3, "column"], ink: ["splash", 2, 1, "cross"], ink_seal: ["splash", 3, 1, "cracks"], butterfly: ["column", 4, 3, "splash"], butterfly_wing: ["splash", 2, 2, "column"],
  aurora: ["crown", 6, 3, "waves"], glassrose: ["splash", 3, 2, "crown"], wind: ["column", 5, 1, "wheels"], chain: ["cross", 3, 2, "cracks"], earth: ["spikes", 8, 1, "cracks"], venom: ["splash", 2, 3, "spikes"],
  mirror: ["spikes", 6, 1, "cross"], sand: ["column", 5, 2, "waves"], magma: ["cracks", 7, 2, "spikes"], smoke: ["column", 3, 3, "splash"], swordrain: ["splash", 1, 1, "splash"], resonance: ["waves", 4, 3, "wheels"],
  magnet: ["draw", 2, 2, "wheels"], silk: ["wheels", 3, 3, "column"], paper: ["column", 4, 2, "splash"], thorn: ["spikes", 9, 2, "crown"], obsidian: ["spikes", 7, 1, "cross"], soul: ["column", 4, 3, "draw"],
  gravity: ["draw", 4, 2, "waves"], prism: ["cross", 4, 1, "crown"], cloud: ["waves", 2, 4, "column"], clockwork: ["wheels", 4, 2, "cracks"], moon: ["crown", 5, 2, "waves"], flash: ["cross", 5, 1, "cracks"],
  crimson: ["cracks", 5, 1, "spikes"], petal: ["column", 5, 2, "crown"], void: ["draw", 3, 3, "cross"], flame: ["spikes", 8, 2, "column"], radiant: ["crown", 6, 1, "cross"], radiant_cross: ["cross", 4, 1, "crown"], blackdragon: ["cracks", 8, 1, "draw"],
};

/** Throw `n` of the qi's own pieces from `at`: "ring" outward along the ground and up, "up", or "in" from `r` blocks round. */
export function fling(dim, name, at, n, how, r = 0.4, fast = 1) {
  const pcs = QI[name]?.pieces?.filter(x => x.count || x.p === "sliver"); if (!pcs?.length) return;
  for (let i = 0; i < n; i++) {
    const o = around({ x: 1, y: 0, z: 0 }, i * 360 / n + rnd(-14, 14)), pc = pcs[i % pcs.length];
    const d = how === "in" ? unit({ x: -o.x, y: rnd(-0.1, 0.25), z: -o.z }) : how === "up" ? unit({ x: o.x * 0.35, y: 1, z: o.z * 0.35 }) : unit({ x: o.x, y: rnd(0.35, 0.9), z: o.z });
    throwPiece(dim, name, pc, add(add(at, o, how === "in" ? r * rnd(0.8, 1.15) : r), UP, how === "in" ? rnd(0, 1.2) : 0.15), d, how === "in" ? { speed: r * 2.4, life: 0.45 } : { speed: rnd(3, 5.5) * fast });
  }
}

const draw = {
  // rolling out over the ground, ring after ring, each lower and wider
  waves(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => { c.ring(add(c.at, UP, 0.1 + 0.12 * i), UP, (0.7 + 0.25 * i) * k, { swell: (4.6 - 0.8 * i) * k, life: 0.65, rate: 260 * (i % 2 ? -1 : 1) }); fling(c.dim, c.name, c.at, 4, "ring", 0.6 + i * 0.5, 1); }); },
  // standing in a circle, opening outward from the middle like a flower
  crown(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => { const o = around(c.f, i * 360 / n); c.arc(add(add(c.at, o, 0.35 * k), UP, 0.55 * k), { x: -o.z, y: 0, z: o.x }, 1.35 * k, { grow: 0.85, rot: 24, rate: -90, hold: 5, move: o, speed: 2.2, drag: 3, life: 0.8 }); }); after(2 + n * gap, () => fling(c.dim, c.name, c.at, 8, "up", 0.9)); },
  // bursting up through the ground, near first, then further out
  spikes(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + Math.floor(i * gap * 0.7), () => { const o = around(c.f, i * 137.5), r = (0.5 + 1.7 * Math.sqrt(i / n)) * k, p = add(c.at, o, r); c.lance(add(p, UP, 0.35), unit(add(o, UP, rnd(1.6, 2.6))), rnd(0.75, 1.15) * k, { move: UP, speed: 5, drag: 7, life: 0.7 }); if (i % 2) fling(c.dim, c.name, p, 2, "up", 0.1, 0.9); }); },
  // splitting the ground in crooked lines from where it struck
  cracks(c, n, gap, k) { for (let i = 0; i < n; i++) { const a = i * 360 / n + rnd(-12, 12), o = around(c.f, a), o2 = around(c.f, a + rnd(18, 34) * (i % 2 ? -1 : 1)), mid = add(c.at, o, 1.5 * k);
    after(1 + (i % 3) * gap, () => c.lance(add(add(c.at, o, 0.75 * k), UP, 0.14), o, 0.85 * k, { move: o, speed: 3, drag: 8, life: 0.9 }));
    after(3 + (i % 3) * gap, () => { c.lance(add(add(mid, o2, 0.6 * k), UP, 0.12), o2, 0.6 * k, { move: o2, speed: 3, drag: 8, life: 0.75 }); if (i % 2 === 0) fling(c.dim, c.name, mid, 2, "up", 0.2, 0.8); }); } },
  // standing up out of the ground, one before them and one to either hand: the picture that stands across its way (a sea breaking, the ground thrown up)
  rise(c, n, gap, k) { for (let i = 0; i < n; i++) { const q = i ? (i % 2 ? 1 : -1) * Math.ceil(i / 2) * 62 : 0, o = around(c.f, q), len = (i ? 2.7 : 3.6) * k;
    after(1 + i * gap, () => { picture(c.dim, c.name, 0, add(add(c.at, o, (i ? 0.7 : 0.35) * k), UP, len * 0.17), { x: -o.z, y: 0, z: o.x }, len, { move: o, speed: 2.4, drag: 4, life: 0.85 }); fling(c.dim, c.name, c.at, 3, "up", 0.5 * k); }); } },
  // climbing in a column, turn over turn
  column(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => { c.ring(add(c.at, UP, 0.15 + 0.55 * i), { x: rnd(-0.12, 0.12), y: 1, z: rnd(-0.12, 0.12) }, (1.35 - 0.12 * i + 0.22 * (i % 2)) * k, { swell: 0.7, life: 0.8, rate: 620, hold: 1.5, move: UP, speed: 1.6, drag: 1 }); fling(c.dim, c.name, add(c.at, UP, 0.5 * i), 3, "up", 1.0 * k); }); },
  // drawn in from all round, held a moment, and let go
  draw(c, n, gap, k) { fling(c.dim, c.name, c.at, 10, "in", 2.6 * k); for (let i = 0; i < n; i++) after(1 + i * gap, () => c.ring(add(c.at, UP, 0.3 + 0.25 * i), { x: 0.15 * (i - 1), y: 1, z: 0.1 }, (2.5 - 0.3 * i) * k, { grow: 0, swell: -5 * k, life: 0.42, rate: 700, hold: 0.5 }));
    after(9 + n * gap, () => { starburst(c.dim, add(c.at, UP, 0.6), 1.8 * k, c.pale); c.ring(add(c.at, UP, 0.35), UP, 0.8 * k, { swell: 6 * k, life: 0.5, rate: 300 }); fling(c.dim, c.name, add(c.at, UP, 0.4), 10, "ring", 0.3, 1.3); }); },
  // wheels within wheels, turning against each other
  wheels(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => { const o = around(c.f, i * 360 / Math.max(1, n - 1)), p = i ? add(c.at, o, 1.35 * k) : c.at; c.ring(add(p, UP, 0.12 + 0.05 * i), UP, (i ? 0.75 : 1.7) * k, { swell: i ? 0.3 : 0.6, life: 1.0, rate: (i % 2 ? -1 : 1) * 330, hold: 0.8 }); }); after(4, () => fling(c.dim, c.name, c.at, 7, "ring", 1.2 * k, 0.8)); },
  // struck through and through: long blades of it crossing at the middle
  cross(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => { const o = around(c.f, 45 + i * 180 / n * (i % 2 ? -1 : 1)); c.lance(add(add(c.at, UP, 0.2 + 0.18 * i), o, -0.5 * k), unit(add(o, UP, 0.12 * (i % 3))), 2.1 * k, { move: o, speed: 7, drag: 8, life: 0.65 }); }); after(1 + n * gap, () => { ring(c.dim, add(c.at, UP, 0.25), UP, 2.4 * k, 0.3, c.pale); fling(c.dim, c.name, c.at, 8, "ring", 0.4, 1.2); }); },
  // flung every way, one ring of it running after
  splash(c, n, gap, k) { for (let i = 0; i < n; i++) after(1 + i * gap, () => fling(c.dim, c.name, add(c.at, UP, 0.2 * i), 9, i % 2 ? "up" : "ring", 0.3 + 0.35 * i, 1.15 - 0.12 * i)); after(2, () => c.ring(add(c.at, UP, 0.12), UP, 0.9 * k, { swell: 3.4 * k, life: 0.6, rate: 380 })); },
};

/** The qi `name` breaks over the ground at `at`; `f` the way the swordsman faces, `size` 1 = about 2.5 blocks round. `last`: its skill's closing form. */
export function qiShock(dim, name, at, f, size = 1, last = false) {
  const q = QI[name], F = FORMS[name] ?? ["waves", 2, 2, "splash"]; if (!q) return;
  const id = sh => `qa_${name}0_${sh}`, c = { dim, name, at, f, pale: q.cols[0] };
  c.ring = (p, n, s, o) => { if (q.bent) put(dim, id("ring"), p, n, s, { grow: 0.6, rot: rnd(0, 360), hold: 3, ...o }); else ring(dim, p, n, s * 1.6, o.life, q.cols[1]); };
  c.arc = (p, n, s, o) => { if (q.bent) put(dim, id("arc"), p, n, s, o); };
  c.lance = (p, d, s, o) => { if (q.bent) put(dim, id("lance"), p, d, s, { grow: 0.8, ...o }); };
  const form = last ? F[3] : F[0];
  draw[form](c, last ? Math.max(3, Math.min(6, F[1])) : F[1], F[2], size);
}
