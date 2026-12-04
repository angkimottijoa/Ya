// The Vermilion Bird's art (주작), in particles only - in the Ember Dagger's own fire (tools/jujak.py; the design and
// its preview: tools/jujakfx.py, previews/jujak_fx.png). The wielder blinks round the foe, always to its far side, a cut
// through it at every blink, and every blink leaves a Ghost Afterimage behind: the body frozen in the blow, burning, tongues
// of flame rising over it, that holds a moment and then dissolves from one side to the other behind a white-hot edge,
// shedding flakes of ember as it goes. Then they are gone: lines of fire cut through the foe one after
// another, too fast to follow; the Vermilion Bird rises behind it, wings spread, beats once and bursts, and the
// wielder is back, the fire racing out over the ground in a ring.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, shake, effect, hurl, starburst } from "./util.js";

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

// the Ghost Afterimage (tools/jujak.py): the body frozen in the blow, burning, solid; it holds HOLD ticks, then
// dissolves from one side to the other a frame a tick (FRAMES - 1 of them), and the script removes it
const POSES = 8, FRAMES = 11, HOLD = 2;
const GHOST_S = (HOLD + FRAMES - 1) / 20;               // (s: the whole life of a ghost)

/** A Ghost Afterimage where `at` stood facing `face` (yaw `yaw`, the blow `pose`), dissolving from the side it went
 *  (`motion`) to the other, shedding flakes of ember in step with the front. Returns the flame calls made. */
export function afterimage(dim, at, face, motion, yaw = null, pose = 0) {
  const f = norm(V(face.x, 0, face.z)), r = V(f.z, 0, -f.x), m = norm(V(motion.x, 0, motion.z));
  const dir = (m.x * r.x + m.z * r.z) >= 0 ? 0 : 1, side = dir === 0 ? 1 : -1;     // (r is the body's +x: dir 0 goes from there)
  yaw ??= Math.atan2(-f.x, f.z) * 180 / Math.PI;
  try {
    const g = dim.spawnEntity("bw:jujak_ghost", at);
    g.teleport(at, { rotation: { x: 0, y: yaw } });
    g.setProperty("bw:pose", pose % POSES); g.setProperty("bw:yaw", yaw); g.setProperty("bw:f", dir * FRAMES);
    for (let k = 1; k < FRAMES; k++) system.runTimeout(() => { try { g.setProperty("bw:f", dir * FRAMES + k); } catch { /* gone */ } }, HOLD + k - 1);
    system.runTimeout(() => { try { g.remove(); } catch { /* gone */ } }, HOLD + FRAMES);
  } catch { /* an older pack */ }
  // as the front passes it breaks up: pieces of the burning body and flakes of ember fly off, scattering, in step with it
  const v = add(add(ZERO, m, -0.9), UP, 0.45);
  const when = p => HOLD / 20 + ((FRAMES - 1) / 20) * Math.min(1, Math.max(0, 0.5 - side * ((p.x - at.x) * r.x + (p.z - at.z) * r.z)));
  let calls = 0;
  for (const [y0, y1, half] of [[1.5, 2.0, 0.25], [0.75, 1.5, 0.3], [0.0, 0.75, 0.25]]) {      // head, torso and arms, legs
    const o = add(add(at, r, -half), UP, y0), a = add(ZERO, r, 2 * half), b = V(0, y1 - y0, 0);
    const d0 = when(o), da = when(add(o, a)) - d0, T = { d0, da, db: 0 };
    flames(dim, o, a, b, 10, { ...T, kind: "flake", size: 0.09, life: 0.6, v: add(v, ZERO, 1.6), j: 1.1, rise: 0.2 });
    flames(dim, o, a, b, 6, { ...T, size: 0.07, life: 0.45, v, j: 0.7, rise: 0.8 });
    flames(dim, o, a, b, 5, { size: 0.08, life: 0.4, v: V(0, 1.4, 0), j: 0.3, rise: 1.5 });     // flames licking up off it at once
    calls += 3;
  }
  // and what it leaves: embers hanging in the air where it stood, drifting, slow to die; a little fire on the ground
  const lo = add(add(at, r, -0.7), add(ZERO, m, -0.4), 1);
  flames(dim, add(lo, UP, 0.1), add(ZERO, r, 1.4), V(0, 2.0, 0), 12, { kind: "flake", size: 0.06, life: 1.2, d0: HOLD / 20, v: add(UP, m, -0.3), j: 0.25, rise: 0.15 });
  flames(dim, add(add(at, r, -0.45), UP, 0.05), add(ZERO, r, 0.9), add(ZERO, m, -0.6), 4, { size: 0.07, life: 0.8, d0: 0.25, v: ZERO, j: 0.05, rise: 0.3 });
  return calls + 2;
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
      const c = centre(), from = { ...player.location }, fromYaw = player.getRotation().y;
      // to the far side of the foe, a little round from straight across; now and then from above
      ang += Math.PI + rnd(-0.9, 0.9);
      const high = k % 4 === 3, rr = high ? 1.1 : rnd(1.3, 1.8);
      let to = { x: c.x + Math.cos(ang) * rr, y: c.y + (high ? 1.8 : 0), z: c.z + Math.sin(ang) * rr };
      if (!free(to)) to = { x: c.x + Math.cos(ang) * 0.9, y: c.y + 2.2, z: c.z + Math.sin(ang) * 0.9 };
      afterimage(dim, from, sub(c, from), sub(to, from), fromYaw, k + POSES - 1);   // the Ghost Afterimage of the blow just struck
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
    afterimage(dim, { ...player.location }, sub(centre(), player.location), ahead, player.getRotation().y, 3);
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
