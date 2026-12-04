// The Vermilion Bird's art (주작), in particles only - in the Ember Dagger's own fire (tools/jujak.py; the design and
// its preview: tools/jujakfx.py, previews/jujak_fx.png). The wielder blinks round the foe, always to its far side, a cut
// through it at every blink, and every blink leaves an afterimage behind: a Minecraft body (head, torso, arms, legs, in
// the pose of the blow, each part apart) made of flames - the head a ball of white fire - that holds a moment, then
// crumbles away from one side to the other into scattering flakes of ember. Then they are gone: lines of fire cut through the foe one after
// another, too fast to follow; the Vermilion Bird rises behind it, wings spread, beats once and bursts, and the
// wielder is back, the fire racing out over the ground in a ring.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, shake, effect, hurl, starburst, glow } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const RED = [1, 0.23, 0.06];
// the blow the wielder plays at each blink
const BLOW = ["ember.c1", "ember.c3", "ember.c4", "ember.c5", "dagger.f1", "dagger.f2", "dagger.f3", "ember.c2"];
const GAPS = [4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2];       // (ticks between the blinks: faster and faster)

const V = (x, y, z) => ({ x, y, z });
const add = (a, b, k = 1) => V(a.x + b.x * k, a.y + b.y * k, a.z + b.z * k);
const sub = (a, b) => V(a.x - b.x, a.y - b.y, a.z - b.z);
const norm = a => { const n = Math.hypot(a.x, a.y, a.z) || 1; return V(a.x / n, a.y / n, a.z / n); };
const UP = V(0, 1, 0), ZERO = V(0, 0, 0);

/**
 * Flames over the segment o..o+a (or the quad o, a, b): n of them, about `size` blocks across, living `life` s once
 * they go, thrown off along v with a jitter j, rising by `rise`. Each holds still till d0 + da*r1 + db*r2 (s), r1 and r2
 * its place along a and b - so the quad can crumble from one edge to the other. kind "flake": flakes of ember.
 */
export function flames(dim, o, a, b, n, { size = 0.12, life = 0.25, v = ZERO, j = 0.15, rise = 2, d0 = 0, da = 0, db = 0, kind = "flame" } = {}) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.n", Math.max(1, Math.round(n))); m.setFloat("variable.size", size * (kind === "flake" ? 1.3 : 2.8)); m.setFloat("variable.life", life);
    m.setFloat("variable.d0", d0); m.setFloat("variable.da", da); m.setFloat("variable.db", db);
    m.setFloat("variable.ax", a.x); m.setFloat("variable.ay", a.y); m.setFloat("variable.az", a.z);
    m.setFloat("variable.bx", b.x); m.setFloat("variable.by", b.y); m.setFloat("variable.bz", b.z);
    m.setFloat("variable.vx", v.x); m.setFloat("variable.vy", v.y); m.setFloat("variable.vz", v.z);
    m.setFloat("variable.j", j); m.setFloat("variable.rise", rise);
    dim.spawnParticle(kind === "flake" ? "bw:jj_flake" : "bw:jj_flame", o, m);
  } catch { /* unloaded, or an older pack */ }
}

/** A cut of cel fire from A to B. */
function cut(dim, A, B, width = 0.16, life = 0.3) {
  try {
    const d = sub(B, A), len = Math.hypot(d.x, d.y, d.z) || 1, m = new MolangVariableMap();
    m.setFloat("variable.len", len / 2); m.setFloat("variable.width", width); m.setFloat("variable.life", life);
    m.setFloat("variable.dx", d.x / len); m.setFloat("variable.dy", d.y / len); m.setFloat("variable.dz", d.z / len);
    dim.spawnParticle("bw:jj_cut", add(A, d, 0.5), m);
  } catch { /* */ }
}

// ---- the afterimage: a Minecraft body (1 px = 1/16 block), posed, made of flames -------------------------------------
const PARTS = [   // size [x, y, z], pivot [x, y, z], box centre from the pivot, pitch of the blow (degrees; - swings forward)
  [[0.5, 0.5, 0.5], [0, 1.5, 0], [0, 0.25, 0], 0],              // head
  [[0.5, 0.75, 0.25], [0, 1.125, 0], [0, 0, 0], 0],             // torso
  [[0.25, 0.75, 0.25], [0.375, 1.375, 0], [0, -0.25, 0], -100],  // the striking arm, thrown forward
  [[0.25, 0.75, 0.25], [-0.375, 1.375, 0], [0, -0.25, 0], 45],   // the other, back
  [[0.25, 0.75, 0.25], [0.125, 0.75, 0], [0, -0.375, 0], -30],   // legs in a lunge
  [[0.25, 0.75, 0.25], [-0.125, 0.75, 0], [0, -0.375, 0], 30],
];

const HOLD = 0.1, SWEEP = 0.42;                      // (s: the body holds, then slips away at SWEEP s a block)

/** A body of fire where `at` stands facing `face`, crumbling away from the side it went (`motion`) to the other.
 *  Returns the flame calls made. */
export function afterimage(dim, at, face, motion) {
  const f = norm(V(face.x, 0, face.z)), r = V(f.z, 0, -f.x), m = norm(V(motion.x, 0, motion.z));
  const v = add(add(ZERO, m, -0.55), UP, 0.35);               // (the pieces drifting back the way they came, rising)
  const when = p => HOLD + SWEEP * (0.9 - ((p.x - at.x) * m.x + (p.z - at.z) * m.z));   // the side ahead goes first
  let calls = 0;
  PARTS.forEach(([size, piv, off, pitch], part) => {
    const p = pitch * Math.PI / 180, c = Math.cos(p), s = Math.sin(p);
    const W = (x, y, z) => {                              // a local point of the part (x right, y up, z forward), posed, in the world
      x += off[0]; y += off[1]; z += off[2];
      const yy = y * c + z * s, zz = -y * s + z * c;
      return add(add(add(at, r, piv[0] + x), UP, piv[1] + yy), f, piv[2] + zz);
    };
    const [sx, sy, sz] = size.map(q => q * 0.42);        // (each part a little apart from the next)
    const faces = [                                       // the six faces: a corner and the ends of its two edges
      [W(-sx, -sy, sz), W(sx, -sy, sz), W(-sx, sy, sz)], [W(-sx, -sy, -sz), W(sx, -sy, -sz), W(-sx, sy, -sz)],
      [W(sx, -sy, -sz), W(sx, -sy, sz), W(sx, sy, -sz)], [W(-sx, -sy, -sz), W(-sx, -sy, sz), W(-sx, sy, -sz)],
      [W(-sx, sy, -sz), W(sx, sy, -sz), W(-sx, sy, sz)], [W(-sx, -sy, -sz), W(sx, -sy, -sz), W(-sx, -sy, sz)],
    ];
    for (const [o, A, B] of faces) {
      const a = sub(A, o), b = sub(B, o), area = Math.hypot(a.x, a.y, a.z) * Math.hypot(b.x, b.y, b.z);
      const d0 = when(o), da = when(A) - d0, db = when(B) - d0;
      const T = { d0, da, db, v, j: 0.3, rise: 0.8 };
      flames(dim, o, a, b, 1 + area * 11, { ...T, size: part === 0 ? 0.085 : 0.065, life: 0.38 });
      flames(dim, o, a, b, 1 + area * 5, { ...T, kind: "flake", size: 0.08, life: 0.55, v: add(v, ZERO, 1.4), j: 0.6, rise: 0.3 });
      calls += 2;
    }
  });
  const head = add(at, UP, 1.75);                         // the head: a ball of white-hot fire
  glow(dim, head, 0.75, HOLD + 0.2, [1, 0.78, 0.4]); glow(dim, head, 0.4, HOLD + 0.15, [1, 1, 0.9]);
  return calls;
}

// ---- the bird ----------------------------------------------------------------------------------------------------------
/** The Vermilion Bird drawn in flame at `c`, facing `face`: a head and crest, a breast with a white-hot heart, two
 *  feathered wings along sine curves (flapping by `beat`), three tail plumes along sine curves. */
function phoenix(dim, c, face, beat, span) {
  const f = norm(V(face.x, 0, face.z)), r = V(f.z, 0, -f.x), O = { size: 0.13, life: 0.3, j: 0.08, rise: 0.8 };
  const head = add(add(c, UP, 1.15), f, 0.45);
  flames(dim, add(head, V(-0.15, -0.15, -0.15)), V(0.3, 0, 0), V(0, 0.3, 0), 6, O);
  flames(dim, head, f, ZERO, 3, { ...O, size: 0.08 });                                        // beak
  flames(dim, add(head, UP, 0.15), add(UP, f, -1), ZERO, 5, { ...O, v: add(UP, f, -2) });             // crest, swept back
  flames(dim, add(head, UP, -0.15), add(V(0, -0.55, 0), f, -0.25), ZERO, 6, O);                       // neck
  const breast = add(c, UP, 0.35);
  flames(dim, add(add(breast, r, -0.28), UP, -0.4), add(r, ZERO, 0.56), V(0, 0.8, 0), 18, O);         // breast
  flames(dim, add(breast, UP, -0.15), V(0, 0.3, 0), ZERO, 5, { ...O, size: 0.1 });           // its heart
  for (const side of [1, -1]) {
    // the leading edge: high by the shoulder, y = sin(pi*u) - u^2, raised by the beat; feathers hang from it in 3 rows
    const edge = u => add(add(add(add(c, UP, 0.6), r, side * span * u),
      UP, span * (0.42 * Math.sin(Math.PI * u * 0.9) - 0.1 * u * u + 0.35 * Math.sin(beat) * u)), f, -0.3 * u * span);
    let prev = edge(0);
    for (let k = 1; k <= 8; k++) {
      const u = k / 8, e = edge(u);
      for (let row = 0; row < 3; row++) {
        const L = span * (0.1 + 0.32 * u) * (0.55 + 0.25 * row);
        const d = norm(add(add(add(ZERO, r, side * (0.15 + 0.5 * u)), UP, -(1 - 0.15 * row)), f, -(0.35 + 0.4 * u)));
        flames(dim, add(prev, d, L * (0.25 + 0.3 * row)), sub(e, prev), ZERO, 2, { ...O, v: add(ZERO, d, L * 4) });
      }
      prev = e;
    }
  }
  for (const side of [-1, 0, 1]) {                                                                   // tail plumes
    let prev = null;
    for (let k = 0; k <= 6; k++) {
      const u = k / 6;
      const p = add(add(add(c, UP, -(0.2 + 1.2 * u)), f, -(0.4 + 2.4 * u)), r, side * 0.5 * u + 0.25 * Math.sin(Math.PI * 2 * u + beat + side));
      if (prev) flames(dim, prev, sub(p, prev), ZERO, 3, { ...O, v: add(UP, f, -0.8) });
      prev = p;
    }
  }
}

const yawTo = (from, to) => Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;

/**
 * The art. `help` is { deal(entity, amount), near(location, radius) } (attack.js), `base` the weapon's damage, `play`
 * (name) plays the wielder's body animation, `live` () says whether the art is still going (the wielder not stopped).
 * Returns at once with the tick it ends on; it runs for about three seconds.
 */
export function vermilion(player, help, base = 6, play = null, live = () => alive(player)) {
  const dim = player.dimension, start = { ...player.location }, yaw0 = player.getRotation().y * Math.PI / 180;
  const ahead = V(-Math.sin(yaw0), 0, Math.cos(yaw0));
  const free = p => { try { const a = dim.getBlock(p), b = dim.getBlock({ x: p.x, y: p.y + 1, z: p.z }); return (!a || a.isAir || a.isLiquid) && (!b || b.isAir || b.isLiquid); } catch { return true; } };
  // the foe: the nearest in front; with none, a point ahead stands in for them
  let foe = null, best = 99;
  for (const e of help?.near({ x: start.x + ahead.x * 3, y: start.y + 1, z: start.z + ahead.z * 3 }, 7) ?? []) {
    const d = Math.hypot(e.location.x - start.x, e.location.z - start.z); if (d < best) { best = d; foe = e; }
  }
  const spot = { x: start.x + ahead.x * 3.5, y: start.y, z: start.z + ahead.z * 3.5 };
  const centre = () => (alive(foe) ? { ...foe.location } : spot);
  const chest = () => add(centre(), UP, 1.1);
  if (alive(foe)) effect(foe, "slowness", 80, 255);                         // (held where they stand while it lasts)
  effect(player, "resistance", 80, 4); effect(player, "slow_falling", 90, 0);
  sfx(player, "bw.el_flame", 1, 0.7); sfx(player, "bw.draw", 0.9, 1.3); sfx(player, "bw.el_burning", 0.8, 1.2);
  // the gathering: fire round the wielder
  flames(dim, add(start, V(-0.6, 0.1, -0.6)), V(1.2, 0, 0), V(0, 0, 1.2), 24, { size: 0.12, life: 0.35, v: V(0, 1.5, 0), j: 0.6, rise: 2 });

  // the blur of blinks
  let t = 0, ang = Math.atan2(start.z - centre().z, start.x - centre().x);
  GAPS.forEach((gap, k) => {
    t += gap;
    system.runTimeout(() => {
      if (!live()) return;
      const c = centre(), from = { ...player.location };
      // to the far side of the foe, a little round from straight across; now and then from above
      ang += Math.PI + rnd(-0.9, 0.9);
      const high = k % 4 === 3, rr = high ? 1.1 : rnd(1.3, 1.8);
      let to = { x: c.x + Math.cos(ang) * rr, y: c.y + (high ? 1.8 : 0), z: c.z + Math.sin(ang) * rr };
      if (!free(to)) to = { x: c.x + Math.cos(ang) * 0.9, y: c.y + 2.2, z: c.z + Math.sin(ang) * 0.9 };
      if (k % 2 === 0 || k >= GAPS.length - 2) afterimage(dim, from, sub(c, from), sub(to, from));   // a body of fire left behind (every other blink: room to see each go)
      try { player.teleport(to, { keepVelocity: false, rotation: { x: high ? 30 : 0, y: yawTo(to, c) } }); } catch { /* blocked */ }
      play?.(BLOW[k % BLOW.length]);
      // the blow: a cut of fire across the foe, a burst of flame
      const hit = chest(), across = norm(add(V(-(c.z - to.z), 0, c.x - to.x), UP, rnd(-0.8, 0.8)));
      cut(dim, add(hit, across, -1.6), add(hit, across, 1.6), 0.18, 0.2);
      flames(dim, hit, ZERO, ZERO, 10, { size: 0.1, life: 0.22, j: 3, rise: 1 });
      for (const e of help?.near(hit, 2.2) ?? []) {
        help.deal(e, base * 0.35);
        try { e.setOnFire(3, true); } catch { /* fire immune */ }
      }
      if (alive(foe)) hurl(foe, { x: 0, z: 0 }, 0, 0.06);
      sfx(player, k % 2 ? "bw.swing" : "bw.el_swish", 0.9, 1.2 + k * 0.04); sfx(player, "bw.hit", 0.7, 1.1 + Math.random() * 0.3);
      if (k % 3 === 2) shake(player, 0.15, 0.1);
    }, t);
    for (let q = 1; q < gap; q++) system.runTimeout(() => {                  // fire on the body in between
      if (live()) flames(dim, add(player.location, V(-0.25, 0.2, -0.25)), V(0.5, 0, 0), V(0, 1.4, 0.5), 2, { size: 0.08, life: 0.3, v: V(0, 1.2, 0), j: 0.3 });
    }, t + q);
  });

  // gone: the last body of fire, and the wielder vanishes
  t += 3;
  system.runTimeout(() => {
    if (!live()) return;
    afterimage(dim, { ...player.location }, sub(centre(), player.location), UP);
    effect(player, "invisibility", 40, 0);
    sfx(player, "bw.el_fireblast", 0.7, 1.4);
  }, t);

  // lines of fire through the foe, one after another
  t += 1;
  for (let k = 0; k < 7; k++) {
    system.runTimeout(() => {
      if (!live()) return;
      const a = k / 7 * Math.PI + rnd(-0.15, 0.15), tl = rnd(-0.45, 0.45);
      const d = V(Math.cos(a) * Math.cos(tl), Math.sin(tl), Math.sin(a) * Math.cos(tl));
      const mid = add(chest(), V(rnd(-0.15, 0.15), rnd(-0.15, 0.15), rnd(-0.15, 0.15)));
      const A = add(mid, d, -7), B = add(mid, d, 7);
      cut(dim, A, B, 0.3, 0.5);
      flames(dim, add(mid, d, -1.5), add(ZERO, d, 3), ZERO, 8, { size: 0.1, life: 0.3, v: V(0, 1.6, 0), j: 0.4 });   // the cut burns
      if (k === 0) { flames(dim, mid, ZERO, ZERO, 24, { size: 0.13, life: 0.25, j: 5, rise: 0 }); starburst(dim, mid, 2.2, RED); }
      const end = { x: B.x, y: Math.max(centre().y, B.y - 1), z: B.z };
      if (free(end)) try { player.teleport(end, { keepVelocity: false, rotation: { x: 0, y: yawTo(end, centre()) } }); } catch { /* */ }
      for (const e of help?.near(mid, 2.0) ?? []) help.deal(e, base * 0.3);
      sfx(player, "bw.el_swish", 1, 1.6 + Math.random() * 0.3); if (k % 2) sfx(player, "bw.swing", 0.8, 1.9);
      if (k === 6) shake(player, 0.3, 0.2);
    }, t + (k >> 1));
  }
  t += 4 + 5;

  // the bird rises behind the foe, wings spread, one wingbeat
  const birdAt = () => add(add(centre(), UP, 3.8), ahead, 1.6);
  for (let q = 0; q < 8; q++) system.runTimeout(() => {
    if (!live()) return;
    phoenix(dim, birdAt(), add(ZERO, ahead, -1), 0.6 + 0.5 * Math.cos(q / 7 * Math.PI), 2.2 + 0.15 * q);
    if (q === 0) { sfx(player, "bw.el_roar", 0.8, 1.3); sfx(player, "bw.el_flame", 1, 0.8); }
  }, t + q);
  t += 8;

  // it bursts, the wielder back, fire racing out over the ground
  system.runTimeout(() => {
    if (!live()) return;
    const c = centre(), hit = chest();
    const back = { x: c.x - ahead.x * 3, y: c.y, z: c.z - ahead.z * 3 }, land = free(back) ? back : start;
    try { player.teleport(land, { keepVelocity: false, rotation: { x: 0, y: yawTo(land, c) } }); } catch { /* */ }
    try { player.removeEffect("invisibility"); } catch { /* */ }
    play?.("ember.c5");
    sfx(player, "bw.el_fireblast", 1, 0.9); sfx(player, "bw.clash", 1, 0.6); shake(player, 0.8, 0.4);
    flames(dim, birdAt(), ZERO, ZERO, 60, { size: 0.15, life: 0.35, j: 5, rise: 1 });
    flames(dim, hit, ZERO, ZERO, 20, { size: 0.14, life: 0.25, j: 4, rise: 0 });
    starburst(dim, hit, 3, RED);
    for (let q = 0; q < 24; q++) {                                           // the ring
      const a = q / 24 * Math.PI * 2, a2 = (q + 1) / 24 * Math.PI * 2, d = V(Math.cos(a), 0, Math.sin(a));
      const p = add(add(c, d, 1.3), UP, 0.15), p2 = add(add(c, V(Math.cos(a2), 0, Math.sin(a2)), 1.3), UP, 0.15);
      flames(dim, p, sub(p2, p), ZERO, 3, { size: 0.12, life: 0.35, v: add(ZERO, d, 7), j: 0.1, rise: 1.5 });
    }
    for (const e of help?.near(hit, 3.5) ?? []) {
      help.deal(e, base * 1.5);
      try { e.setOnFire(6, true); } catch { /* fire immune */ }
      try { e.removeEffect("slowness"); } catch { /* */ }
      const d = { x: e.location.x - player.location.x, z: e.location.z - player.location.z }, n = Math.hypot(d.x, d.z) || 1;
      hurl(e, { x: d.x / n, z: d.z / n }, 1.4, 0.55);
    }
  }, t);
  return t;
}
