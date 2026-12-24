// The Vermilion Bird (주작), the Ember Dagger's sneak-twice art: for ten seconds the wielder is a blur of fire. Every
// jump leaves a Ghost Afterimage where they stood - the body frozen in a blow, burning, that holds a moment and then
// breaks up from one side to the other behind a white-hot edge, scattering flakes of ember, embers left hanging in the
// air (tools/jujak.py) - and puts them a little way behind the nearest foe, facing its back, which is left dazed (with
// none near, a dash ahead); and their blows come in a quick flurry while it burns.
import { artPower } from "./balance.js";
import { beastShock, spawn3d, emberFire, yawOf, colossus } from "./spectacle.js";
import { motes, grand, blaze as blast_ } from "./motes.js";
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, effect, starburst, streak, hurl, elementStroke, sprite, shake, plant, lift, knock } from "./util.js";
import { stun, isStunned } from "./status.js";
import { action } from "./living.js";
import { UNSTOPPABLE } from "./config.js";
import { groundY, solidAt } from "./flow.js";
import { seedsOf, takeSeeds } from "./feel.js";
import { RING_Y, X_TICK, GONE, EVENTS } from "./jujak_ring_data.js";

const rnd = (a, b) => a + Math.random() * (b - a);
// the blow each afterimage is frozen in, and the wielder's own
const BLOW = ["ember.c1", "ember.c3", "ember.graze", "ember.c2", "dagger.f1", "dagger.f2", "dagger.f3", "ember.counter", "dagger.air"];
const AIR = 8;                                          // (the leaping cut, from above)

const V = (x, y, z) => ({ x, y, z });
const add = (a, b, k = 1) => V(a.x + b.x * k, a.y + b.y * k, a.z + b.z * k);
const sub = (a, b) => V(a.x - b.x, a.y - b.y, a.z - b.z);
const norm = a => { const n = Math.hypot(a.x, a.y, a.z) || 1; return V(a.x / n, a.y / n, a.z / n); };
const UP = V(0, 1, 0), ZERO = V(0, 0, 0);

// ---- the fire in pieces (tools/firemotes.py): scraps of flame, scrolls of it, plumes that burn away, cinders, darts, bursts, smoke
const PIECE = { flame: "bw:jf_scrap", flake: "bw:jf_cinder", plume: "bw:jf_plume" };
const after_ = (n, fn) => system.runTimeout(fn, n);
const fire = (dim, how, p, o) => motes(dim, "jf", how, p, o), blaze = (dim, p, s, k) => blast_(dim, "jf", p, s, k);
/** Stands one of its models up (spawn3d), and as it burns away (from `t` s: tools/burnaway.py WHEN) lets the plumes and cinders it breaks into go: over `r` blocks round, up to `h`. */
function stand(dim, name, at, size, o, t, r, h, n = 14) {
  const e = spawn3d(dim, name, at, size, o);
  for (let i = 0; i < 3; i++) system.runTimeout(() => {
    const from = add(at, V(-r, 0.2, -r)), up = 1 - i * 0.25;
    flames(dim, from, V(2 * r, 0, 0), V(0, h * up, 2 * r), n, { kind: i === 1 ? "plume" : "flake", size: 0.2 + 0.02 * r, life: 1.1, v: V(0, 1.6, 0), j: 1.6, rise: 0.6 });
  }, Math.round(t * 20) + i * 4);
  return e;
}
/** A column of fire at `p` - or, where it would stand in the wielder's eyes, only flames leaping up. */
function spire(dim, p, size, o) {
  try { for (const w of dim.getPlayers({ location: p, maxDistance: 2.5 + 3 * size })) if (w) { motes(dim, "jf", "burst", p, { n: 10, r: 5 * size, size: 0.5, life: 0.9, lo: 0.75, up: 3 }); return; } } catch { /* unloaded */ }
  spawn3d(dim, "ember_spire", p, size, o);
}
/** A bird burning away at `p`, `z` its size, `q` how far (0..1): it goes to plumes and cinders from the wing tips in. */
function shed(dim, p, z, q) {
  const w = z * (3.6 - 2.4 * q);
  flames(dim, add(p, V(-w, -1.2 * z, -w)), V(2 * w, 0, 0), V(0, 2.4 * z, 2 * w), 5, { kind: "plume", size: 0.16 + 0.12 * z, life: 1.4, v: V(0, -0.5, 0), j: 2.2 + z, rise: -0.8 });
  flames(dim, add(p, V(-w, -1.2 * z, -w)), V(2 * w, 0, 0), V(0, 2.4 * z, 2 * w), 4, { kind: "flake", size: 0.1 + 0.08 * z, life: 1, v: V(0, 1.2, 0), j: 2.5 + z, rise: 0.8 });
}

/**
 * Flames over the segment o..o+a (or the quad o, a, b): n of them, about `size` blocks across, living `life` s once
 * they go, thrown off along v with a jitter j, rising by `rise`. Each holds still till d0 + da*r1 + db*r2 (s), r1 and r2
 * its place along a and b - so the quad can crumble from one edge to the other. kind "flake": cinders; "plume": burning plumes.
 */
export function flames(dim, o, a, b, n, { size = 0.12, life = 0.25, v = ZERO, j = 0.15, rise = 2, d0 = 0, da = 0, db = 0, kind = "flame" } = {}) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.n", Math.max(1, Math.round(n))); m.setFloat("variable.size", size * (kind === "flame" ? 1.7 : 1.9)); m.setFloat("variable.life", life);
    m.setFloat("variable.d0", d0); m.setFloat("variable.da", da); m.setFloat("variable.db", db);
    m.setFloat("variable.ax", a.x); m.setFloat("variable.ay", a.y); m.setFloat("variable.az", a.z);
    m.setFloat("variable.bx", b.x); m.setFloat("variable.by", b.y); m.setFloat("variable.bz", b.z);
    m.setFloat("variable.vx", v.x); m.setFloat("variable.vy", v.y); m.setFloat("variable.vz", v.z);
    m.setFloat("variable.j", j); m.setFloat("variable.rise", rise);
    dim.spawnParticle(PIECE[kind] ?? PIECE.flame, o, m);
  } catch { /* unloaded, or an older pack */ }
}

// the Ghost Afterimage (tools/jujak.py): the body frozen in the blow, burning, solid; it holds HOLD ticks, then
// dissolves from one side to the other a frame a tick (FRAMES - 1 of them), and the script removes it
const POSES = 9, FRAMES = 11, HOLD = 2;

/** A Ghost Afterimage where `at` stood facing `face` (yaw `yaw`, the blow `pose`), dissolving from the side it went
 *  (`motion`) to the other, shedding flakes of ember in step with the front. Returns the flame calls made. */
export function afterimage(dim, at, face, motion, yaw = null, pose = 0, { hold = HOLD, live = false, rise = 0 } = {}) {
  const HOLD = hold, foot = at;
  at = add(at, UP, rise);                                   // (a leap: it springs up from `foot` to here over the hold)
  const f = norm(V(face.x, 0, face.z)), r = V(f.z, 0, -f.x), m = norm(V(motion.x, 0, motion.z));
  const dir = (m.x * r.x + m.z * r.z) >= 0 ? 0 : 1, side = dir === 0 ? 1 : -1;     // (r is the body's +x: dir 0 goes from there)
  yaw ??= Math.atan2(-f.x, f.z) * 180 / Math.PI;
  try {
    const g = dim.spawnEntity("bw:jujak_ghost", foot);
    g.teleport(foot, { rotation: { x: 0, y: yaw } });
    const UPT = Math.min(HOLD, 3);                          // (up in three ticks, then hanging there as it cuts)
    if (rise > 0) for (let k = 1; k <= UPT; k++) {
      const q = k / UPT, h = rise * (1 - (1 - q) * (1 - q));
      system.runTimeout(() => { try { g.teleport(add(foot, UP, h), { rotation: { x: 0, y: yaw } }); } catch { /* gone */ } }, k);
    }
    g.setProperty("bw:pose", pose % POSES); if (live) g.setProperty("bw:live", true); g.setProperty("bw:yaw", yaw); g.setProperty("bw:f", dir * FRAMES);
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
    flames(dim, o, a, b, 2, { ...T, kind: "flake", size: 0.09, life: 0.6, v: add(v, ZERO, 1.6), j: 1.1, rise: 0.2 });
    flames(dim, o, a, b, 2, { ...T, size: 0.07, life: 0.45, v, j: 0.7, rise: 0.8 });
    flames(dim, o, a, b, 2, { size: 0.08, life: 0.4, v: V(0, 1.4, 0), j: 0.3, rise: 1.5 });     // flames licking up off it at once
    calls += 3;
  }
  // and what it leaves: embers hanging in the air where it stood, drifting, slow to die; a little fire on the ground
  const lo = add(add(at, r, -0.7), add(ZERO, m, -0.4), 1);
  flames(dim, add(lo, UP, 0.1), add(ZERO, r, 1.4), V(0, 2.0, 0), 3, { kind: "plume", size: 0.06, life: 1.2, d0: HOLD / 20, v: add(UP, m, -0.3), j: 0.25, rise: 0.15 });
  flames(dim, add(add(at, r, -0.45), UP, 0.05), add(ZERO, r, 0.9), add(ZERO, m, -0.6), 4, { size: 0.07, life: 0.8, d0: 0.25, v: ZERO, j: 0.05, rise: 0.3 });
  return calls + 2;
}

/**
 * A blow from an afterimage at `from` on `e`: the damage (the game swallows a second blow inside a foe's moment of
 * hurt - the wielder's own blow lands at the same instant - so then it is taken off its health straight), and the
 * blow felt: a hit-stop, a shove away, a burst of fire and the crack of it.
 */
function strike(help, e, from, amount) {
  if (!alive(e)) return;
  let ok = false;
  try { ok = !!help?.deal(e, amount); } catch { /* */ }
  if (!ok) {
    try {
      const h = e.getComponent("minecraft:health");
      if (h) { if (h.currentValue - amount <= 0) e.kill(); else h.setCurrentValue(h.currentValue - amount); }
    } catch { /* */ }
  }
  if (!alive(e)) return;
  const l = e.location, at = V(l.x, l.y + 1, l.z), d = norm(V(l.x - from.x || 0.01, 0, l.z - from.z)), dim = e.dimension;
  if (!UNSTOPPABLE.has(e.typeId)) {
    effect(e, "slowness", 3, 255);
    system.runTimeout(() => { if (alive(e)) hurl(e, d, 0.25, 0.08); }, 1);
  }
  try { e.dimension.spawnParticle("minecraft:critical_hit_emitter", at); } catch { /* */ }
  starburst(dim, at, 2.2, [1, 0.85, 0.5]); starburst(dim, at, 1.5, [1, 0.35, 0.05]);
  streak(dim, at, V(-d.z, rnd(-0.8, 0.8), d.x), 4.5, [1, 0.45, 0.1]); blaze(dim, at, 1.6, 0.4);
  flames(dim, add(at, V(-0.3, -0.3, -0.3)), V(0.6, 0, 0), V(0, 0.6, 0.6), 3, { size: 0.14, life: 0.35, v: add(d, UP, 0.8), j: 1.4, rise: 1 });
  sfx(e, "bw.hit", 1, 0.9 + Math.random() * 0.3); sfx(e, "bw.el_flame", 0.7, 1.4);
}

/** The Ember Dagger's own painted cut of fire, swung by an afterimage at `at` towards `d`, at a slant `tilt` (rad). */
function swing(dim, at, d, tilt = 0, size = 2.0) {
  const r = V(-d.z, 0, d.x), n = norm(add(V(0, Math.cos(tilt), 0), r, Math.sin(tilt)));
  const life = 0.3;
  elementStroke(dim, "ember", add(add(at, UP, 1.05), d, 0.7), n, size, life, 220 * 0.45 / life, Math.atan2(-d.x, d.z) * 180 / Math.PI + rnd(-30, 30), "cut");
}

/** A long cut of fire through `c` along `d` (half `len` blocks each way), `width` across. */
function cut(dim, c, d, len, width = 0.35, life = 0.4) {
  const from = add(c, d, -len); flames(dim, from, V(d.x * len * 2, d.y * len * 2, d.z * len * 2), V(0, width, 0), Math.round(4 + len * 2), { kind: "flake", size: 0.12 + width * 0.35, life, da: 0.06, v: ZERO, j: 0.7, rise: 0.8 });
}

const RING = 8;                                         // (the afterimages round the foe at the finale)
const SLASH = [1, 2, 3, 4, 5, 6];                       // (the blows they are cast in: cuts, not thrusts)

/**
 * When the ten seconds are up, afterimages ring the foe a little way off and cut through it, every one twice in quick
 * succession at its own uneven time: each comes, turns on the foe, flings a great cut of fire through it and past,
 * and breaks up; and comes again.
 */
export function finale(player, help, base = 6) {
  const dim = player.dimension, me = player.location; plant(player, 40);                  // (they stand while the last blows fall)
  let foe = null, best = 99;
  for (const e of help?.near({ x: me.x, y: me.y + 1, z: me.z }, 14) ?? []) {
    const d = Math.hypot(e.location.x - me.x, e.location.z - me.z); if (d < best) { best = d; foe = e; }
  }
  const r0 = player.getRotation().y * Math.PI / 180, ahead = add(me, V(-Math.sin(r0), 0, Math.cos(r0)), 3);
  const centre = () => foe && alive(foe) ? foe.location : ahead;
  sfx(player, "bw.el_fireblast", 1, 1.1);
  const spin = Math.random() * 2 * Math.PI; stand(dim, "ember_seal", add(centre(), UP, 0.06), 1.4, { yaw: spin * 57.3 }, 2.55, 7, 0.6, 18);        // (the wheel opens again, greater, under the foe)
  let n = 0;
  for (let i = 0; i < RING; i++) {
    const A = spin + i * 2 * Math.PI / RING + rnd(-0.25, 0.25), R = rnd(2.4, 3.0);
    const first = 2 + Math.floor(rnd(0, 14)), second = first + 3 + Math.floor(rnd(0, 6));      // (each its own uneven time)
    for (const [w, when] of [[0, first], [1, second]]) {
      n++;
      system.runTimeout(() => {
        const c = centre(), at = V(c.x + Math.cos(A) * R, c.y, c.z + Math.sin(A) * R);
        const leap = (i + w) % 3 === 1, lift = leap ? rnd(1.3, 2.1) : 0;          // (some come leaping, to cut down from above)
        const d = norm(V(c.x - at.x, 0, c.z - at.z)), yaw = yawTo(at, c), pose = leap ? AIR : SLASH[(i * 2 + w) % SLASH.length];
        afterimage(dim, at, d, V(-d.z, 0, d.x), yaw, pose, { hold: 7, live: true, rise: lift });
        flames(dim, add(at, V(-0.3, 0.1, -0.3)), V(0.6, 0, 0), V(0, 1.6, 0.6), 6, { size: 0.09, life: 0.3, v: V(0, 0.6, 0), j: 1.2, rise: 1 });
        system.runTimeout(() => {                    // its blade comes round (the blow's own moment): the cut, and the blow
          const tilt = leap ? rnd(1.1, 1.4) * (Math.random() < 0.5 ? -1 : 1) : rnd(-0.7, 0.7);
          const top = add(at, UP, lift);
          swing(dim, top, d, tilt, 2.3);
          // and the cut flung on from it: through the foe and three blocks past, at the same slant (from above: down through it)
          const far = R + 3, dy = leap ? -lift / R : Math.sin(tilt) * 0.6;
          const mid = add(add(top, d, far / 2), V(0, 1.1 + dy * far / 2, 0));
          cut(dim, mid, norm(V(d.x, dy, d.z)), far / 2 + 0.5, 0.45, 0.45);
          flames(dim, add(at, UP, 1.1), add(ZERO, d, far), V(0, 0.3, 0), 6, { size: 0.12, life: 0.35, v: add(UP, d, 0.6), j: 0.5, rise: 1, da: 0.1 });
          for (const e of help?.near(mid, far / 2 + 1.5) ?? []) {               // whatever stands on the line is cut
            const q = sub(e.location, at), along = q.x * d.x + q.z * d.z, off = Math.abs(q.x * d.z - q.z * d.x);
            if (along > -0.5 && along < far + 0.5 && off < 1.3) strike(help, e, at, Math.max(1, base * 0.45));
          }
          sfx(player, "bw.el_swish", 1, 1.1 + Math.random() * 0.4); if (w === 0 && i % 2 === 0) sfx(player, "bw.el_flame", 0.8, 1.3);
        }, 3);
      }, when);
    }
  }
  system.runTimeout(() => ring(player, help, () => (foe && alive(foe) ? foe.location : null), centre(), base), 1);   // (and round the foe, the ring of fire)
  return n;
}

// the ring's choreography (tools/jujakring.py): every particle it lets fly, by the tick
const BY_TICK = new Map(), LAST_TICK = Math.max(GONE, ...EVENTS.map(e => e[0]));
for (const e of EVENTS) { if (!BY_TICK.has(e[0])) BY_TICK.set(e[0], []); BY_TICK.get(e[0]).push(e); }

/**
 * The Vermilion ring (bw:jujak_ring, tools/jujakring.py), called up round the foe as the afterimages close in: the band
 * of fire whips round it three times, winds itself into a ball about a white heart, holds, comes loose, and bursts.
 * The model moves itself (Molang, from its age); this keeps it on the foe, lets fly its particles tick by tick, and
 * at the burst deals the blow.
 */
export function ring(player, help, follow, at, base = 6) {
  const dim = player.dimension;
  let c = at, ent = null, t = 0;
  try { ent = dim.spawnEntity("bw:jujak_ring", V(c.x, c.y + RING_Y, c.z)); } catch { /* unloaded */ }
  const step = () => {
    if (t <= X_TICK) {                                     // (it follows the foe till it bursts)
      const f = follow(); if (f) c = f;
      if (ent) try { ent.teleport(V(c.x, c.y + RING_Y, c.z)); } catch { ent = null; }
    }
    for (const [, id, o, vars] of BY_TICK.get(t) ?? []) {
      if (/shock|scorch|lick|puff|halo/.test(id)) continue;                                   // (the flat ones: left out)
      try {
        const m = new MolangVariableMap();
        for (const k in vars) m.setFloat("variable." + k, vars[k]);
        dim.spawnParticle(id, V(c.x + o[0], c.y + o[1], c.z + o[2]), m);
      } catch { /* unloaded, or an older pack */ }
    }
    if (t === X_TICK) burst(player, help, c, base);
    if (t === GONE) { try { ent?.remove(); } catch { /* gone */ } ent = null; }
    if (t++ < LAST_TICK) system.runTimeout(step, 1);
  };
  step();
}

/** The ring bursts at `c`: a flash for the wielder, the crack of it, and whatever stands in it hurt, thrown and set alight. */
function burst(player, help, c, base) {
  if (alive(player)) {
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.957, blue: 0.816 }, fadeTime: { fadeInTime: 0, holdTime: 0.05, fadeOutTime: 0.15 } }); } catch { /* camera API unavailable */ }
    shake(player, 1.3, 0.6);
  }
  const mid = V(c.x, c.y + RING_Y, c.z);
  const l0 = alive(player) ? player.location : c, off = Math.hypot(c.x - l0.x, c.z - l0.z); ascend(player.dimension, V(c.x, c.y, c.z), off > 0.6 ? yawTo(l0, c) : alive(player) ? player.getRotation().y : 0, player);           // (what stands behind it stands beyond it from where they are, never at their back)
  try { player.dimension.playSound("bw.el_fireblast", mid, { volume: 1.4, pitch: 0.75 }); player.dimension.playSound("bw.el_flame", mid, { volume: 1.2, pitch: 0.6 }); } catch { /* */ }
  try { player.dimension.playSound("random.explode", mid, { volume: 1, pitch: 0.9 }); } catch { /* */ }
  for (const e of help?.near(mid, 6.5) ?? []) {
    strike(help, e, V(c.x, c.y, c.z), Math.max(1, base * 1.6 * (1 + 0.1 * Math.min(10, seedsOf(e)))));      // (each seed of fire on it feeds the burst)
    takeSeeds(e);
    if (!alive(e)) continue;
    try { e.setOnFire(5, true); } catch { /* */ }
    const d = norm(V(e.location.x - c.x || 0.01, 0, e.location.z - c.z));
    if (!UNSTOPPABLE.has(e.typeId)) system.runTimeout(() => { if (alive(e)) hurl(e, d, 1.6, 0.55); }, 2);
  }
}

const BURST = 14;                                       // (the old burst's tick: kept for blast(), no longer called)
/** A burst of fire at `c`: flames thrown out every way, a pillar, embers; what stands in it is hurt, set alight. */
function blast(player, help, c, base) {
  if (!alive(player)) return;
  const dim = player.dimension, mid = V(c.x, c.y + 1, c.z);
  sfx(player, "bw.el_fireblast", 1, 0.9); sfx(player, "bw.el_flame", 1, 0.7); shake(player, 0.6, 0.3);
  starburst(dim, mid, 5, [1, 0.8, 0.4]); starburst(dim, mid, 3.5, [1, 0.35, 0.05]);
  spire(dim, c, 0.85, { yaw: rnd(0, 360) });
  for (let k = 0; k < 10; k++) {                                // flames thrown out all round, and up
    const a = k * 2 * Math.PI / 10 + rnd(-0.2, 0.2), d = V(Math.cos(a), 0, Math.sin(a));
    flames(dim, add(mid, V(-0.4, -0.6, -0.4)), V(0.8, 0, 0), V(0, 1.0, 0.8), 6, { size: 0.16, life: 0.5, v: add(add(ZERO, d, 5.5), UP, 1.5), j: 1.2, rise: 2 });
  }
  flames(dim, add(mid, V(-0.6, -0.8, -0.6)), V(1.2, 0, 0), V(0, 1.2, 1.2), 16, { size: 0.2, life: 0.6, v: V(0, 4, 0), j: 2.5, rise: 3 });
  flames(dim, add(mid, V(-1, -0.5, -1)), V(2, 0, 0), V(0, 1, 2), 24, { kind: "flake", size: 0.08, life: 1.1, v: V(0, 2, 0), j: 4, rise: 0.3 });
  for (let i = 0; i < 2; i++) system.runTimeout(() => {          // and the ground round it catching
    for (let j = 0; j < 6; j++) { const a = Math.random() * 2 * Math.PI, r = rnd(0.8, 3); flames(dim, V(c.x + Math.cos(a) * r, c.y + 0.1, c.z + Math.sin(a) * r), V(0.3, 0, 0), V(0, 0, 0.3), 3, { size: 0.12, life: 0.6, v: ZERO, j: 0.2, rise: 1.5 }); }
  }, 2 + i * 4);
  for (const e of help?.near(mid, 3.2) ?? []) { strike(help, e, V(c.x, c.y, c.z), Math.max(1, base * 0.9)); try { e.setOnFire(4, true); } catch { /* */ } }
}

/**
 * The stream of fire a blink leaves along the way it went, from `a` to `b` (the Azure Dragon's twisted stream, burning:
 * tools/jujak.py): links of a flat band laid end to end, each turned a little further about its length so the band
 * twists round as it runs, rolling out from where they stood to where they arrive; each unfurls, then narrows away.
 */
export function stream(dim, a, b) {
  const dx = b.x - a.x, dz = b.z - a.z, len = Math.hypot(dx, dz);
  if (len < 0.5) return 0;
  const u = V(dx / len, 0, dz / len), n = Math.max(2, Math.ceil(len / 0.55)), step = len / n, yaw = Math.atan2(-dx, dz) * 180 / Math.PI;
  const at = s => V(a.x + u.x * s, a.y + (b.y - a.y) * s / len + 0.75 + 0.2 * Math.sin(s * 1.3), a.z + u.z * s);
  let made = 0;
  for (let i = 0; i < n; i++) {
    const s0 = i * step, s1 = s0 + step, p0 = at(s0), p1 = at(s1), mid = V((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2);
    const dy = p1.y - p0.y, phi = s0 / 4.5 * 360;                                   // (a twist every four and a half blocks)
    made++;
    system.runTimeout(() => {
      let seg = null;
      try {
        seg = dim.spawnEntity("bw:jujak_river", mid); seg.teleport(mid, { rotation: { x: 0, y: yaw } });
        seg.setProperty("bw:len", Math.min(8, Math.hypot(step, dy) * 1.12)); seg.setProperty("bw:pitch", Math.max(-80, Math.min(80, -Math.atan2(dy, step) * 180 / Math.PI)));
        seg.setProperty("bw:phase", phi % 360 - 90); seg.setProperty("bw:v", (s0 / 20) % 1); seg.setProperty("bw:wid", 0.35);
      } catch { seg = null; }
      if (!seg) return;
      for (let q = 2; q <= 22; q += 2) system.runTimeout(() => {                     // unfurling; and at the end it breaks up into flakes
        try { if (!alive(seg)) return; if (q === 22) { motes(dim, "jf", "burst", seg.location, { n: 5, r: 1.1, size: 0.3, life: 0.8, up: 2 }); seg.remove(); return; } seg.setProperty("bw:wid", Math.min(1, 0.35 + q * 0.16)); } catch { /* gone */ }
      }, q);
      if (i % 2 === 0) flames(dim, add(mid, V(-0.2, -0.2, -0.2)), V(0.4, 0, 0), V(0, 0.4, 0.4), 2, { size: 0.1, life: 0.4, v: V(0, 1.2, 0), j: 0.6, rise: 1.5 });
    }, Math.floor(i / 3));                                                            // (rolling out over a tick or two)
  }
  return made;
}

/**
 * While the Vermilion Bird burns, every blow has an echo: a Ghost Afterimage a quarter of the way round the foe (the wielder
 * at six o'clock, it at nine), facing it, that swings the same blow with them, lands it, and then breaks up.
 */
export function echo(player, cur, help) {
  if (!active.has(player.id) || !alive(player)) return;
  const me = player.location, dim = player.dimension;
  let foe = null, best = 99;
  for (const e of help?.near({ x: me.x, y: me.y + 1, z: me.z }, 6) ?? []) {
    const d = Math.hypot(e.location.x - me.x, e.location.z - me.z); if (d < best) { best = d; foe = e; }
  }
  if (!foe) return;
  const c = foe.location, v = norm(V(me.x - c.x, 0, me.z - c.z)), A = Math.PI / 2;
  const w = V(v.x * Math.cos(A) - v.z * Math.sin(A), 0, v.x * Math.sin(A) + v.z * Math.cos(A));      // (six o'clock to nine)
  const at = add(V(c.x, me.y, c.z), w, Math.min(2.6, Math.max(1.6, best)));
  const pose = Math.max(0, BLOW.indexOf(cur.move.anim)), hitT = cur.move.hits?.[0]?.t ?? 3;
  afterimage(dim, at, sub(c, at), V(-w.z, 0, w.x), yawTo(at, c), pose, { hold: hitT + 5, live: true });
  flames(dim, add(at, V(-0.3, 0.1, -0.3)), V(0.6, 0, 0), V(0, 1.6, 0.6), 8, { size: 0.09, life: 0.3, v: V(0, 0.6, 0), j: 1.2, rise: 1 });
  system.runTimeout(() => {
    const d = norm(V(c.x - at.x, 0, c.z - at.z));
    swing(dim, at, d, rnd(-0.6, 0.6));
    sfx(player, "bw.el_swish", 0.9, 1.3 + Math.random() * 0.3);
    if (alive(foe)) strike(help, foe, at, Math.max(1, (cur.w?.rpg ? artPower(cur.w, "art") : cur.w?.dmg ?? 6) * 0.6));
  }, hitT);
}

const yawTo = (from, to) => Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;

const LAST = 250, COOL = 6;                            // (ticks: how long it lasts; between two blinks)
const active = new Map();                               // (player id -> { left: ticks still to go })
const DAZE = 30;                                        // (ticks: the foe it lands behind is stunned this long)
/** Is the Vermilion Bird burning on this player? While it does their blows come in a quick flurry (attack.js). */
export const blazing = id => active.has(id);

const smooth = x => { const q = Math.max(0, Math.min(1, x)); return q * q * (3 - 2 * q); };
const HEART = { phoenix: 8.8, phoenix_chick: 0 };        // (blocks, at size 1: how high over its feet - what it is placed and turned by - each one's body is)
/**
 * The Vermilion Bird itself (bw:phoenix, tools/phoenix3d.py), or a small one. `way`(u) gives where its body is, u 0..1 over
 * `ticks`; `grow`(u) its size; o.yaw the way it faces till it moves, o.lean(u) how far it leans into its climb and its stoop
 * (0: upright, wings spread, as it stands in pictures). It banks into its turns, and sheds fire.
 */
function fly(dim, ticks, way, grow, done = null, { name = "phoenix", yaw = null, lean = () => 1, burn = null } = {}) {
  const up = HEART[name], seat = (c, y, tip, z) => { const a = tip * Math.PI / 180, r = y * Math.PI / 180, h = up * z; return V(c.x + Math.sin(r) * Math.sin(a) * h, c.y - Math.cos(a) * h, c.z - Math.cos(r) * Math.sin(a) * h); };
  let e, was = way(0), yaw0 = yaw, roll = 0; try { e = dim.spawnEntity(`bw:${name}`, seat(was, yaw ?? 0, 0, grow(0))); e.setProperty("bw:size", Math.max(0.02, grow(0))); if (yaw !== null) { e.setProperty("bw:yaw", ((yaw % 360) + 360) % 360); } } catch { done?.(); return null; }
  for (let k = 1; k <= ticks; k++) system.runTimeout(() => {
    try {
      if (!e.isValid) return;
      const u = k / ticks, p = way(u), d = sub(p, was), h = Math.hypot(d.x, d.z), z = Math.max(0.02, grow(u)), w = lean(u); let y = h > 0.12 && w > 0.3 ? yawOf(d) : yaw0 ?? 0, turn = y - (yaw0 ?? y); while (turn > 180) turn -= 360; while (turn < -180) turn += 360;
      if (yaw0 !== null) { turn = Math.max(-24, Math.min(24, turn)); y = yaw0 + turn; }                                  // (it never snaps about)
      const tip = Math.max(-80, Math.min(80, -Math.atan2(d.y, Math.max(h, 0.05)) * 50)) * w; roll += (Math.max(-46, Math.min(46, turn * 2.4)) - roll) * 0.35;
      e.teleport(seat(p, y, tip, z), { rotation: { x: 0, y: ((y + 180) % 360 + 360) % 360 - 180 } }); e.setProperty("bw:yaw", (y % 360 + 360) % 360); e.setProperty("bw:size", Math.min(6, z)); e.setProperty("bw:pitch", tip); e.setProperty("bw:roll", roll);
      const b = burn ? Math.max(0, Math.min(1, burn(u))) : 0; if (b > 0) { e.setProperty("bw:burn", b); if (k % 2) shed(dim, p, z, b); }                 // (it burns away: it does not dwindle)
      if (name === "phoenix") {                                       // (the great one sheds a few plumes and cinders: never so many that they hide it)
        if (k % 6 === 0) flames(dim, add(p, V(-3 * z, -2 * z, -3 * z)), V(6 * z, 0, 0), V(0, 3 * z, 6 * z), 3, { kind: "plume", size: 0.2 + 0.1 * z, life: 1.5, v: V(-d.x * 2, -1.6, -d.z * 2), j: 1.6, rise: -0.6 });
        else if (k % 6 === 3) flames(dim, add(p, V(-2.5 * z, -2 * z, -2.5 * z)), V(5 * z, 0, 0), V(0, 3 * z, 5 * z), 4, { kind: "flake", size: 0.1 + 0.06 * z, life: 1.1, v: V(-d.x * 3, -0.6, -d.z * 3), j: 2, rise: 0.4 });
        if (k % 4 === 0 && h + Math.abs(d.y) > 0.5) fire(dim, "spark", p, { n: 5, sp: 7, size: 0.4, life: 0.7 });
      }
      if (k % (name === "phoenix" ? 3 : 2) === 1) flames(dim, add(p, V(-1.2 * z, -1.2 * z, -1.2 * z)), V(2.4 * z, 0, 0), V(0, 2 * z, 2.4 * z), 3, { size: 0.12 + 0.12 * Math.min(1.5, z), life: 0.6, v: V(-d.x * 3, -0.8, -d.z * 3), j: 0.8 });
      was = p; yaw0 = y; if (k === ticks) done?.();
    } catch { /* gone */ }
  }, k);
  system.runTimeout(() => { try { if (e.isValid) e.remove(); } catch { /* gone */ } }, ticks + 1);
  return e;
}

// ---- the staging: everything in it is as great as the Bird (the models: tools/spectacle3d.py, ember_seal, ember_bloom, ember_vortex; the fire in pieces: tools/firemotes.py)
export const CALL = 46;                                    // (ticks: from the call till the sun is down; they stand planted so long)
const DAWN = 2, FALLS = DAWN + 31, DOWN = DAWN + 40, BIRD = DOWN + 34;      // (the sun comes up; falls; is down: tools/gods3d.py red_sun; and the Bird is in them)
/**
 * 낙일, the Fall of the Sun. A great red sun with bars of cloud across it, as in the old prints, comes up behind the field (bw:red_sun, tools/gods3d.py). While it stands there the feathers of the Bird come down out of it
 * like thrown blades, one into the ground at every foe's feet, and pin it there (bw:ember_quill). Then the sun falls: on the middle of them. And out of the fire the Bird stands up, its wings wider than the field,
 * and stoops into the wielder, who is free from the moment the sun is down: from then on they are fire, and go from back to back (vermilion).
 */
function kindle(player, help, base) {
  const dim = player.dimension, o = { ...player.location }, yaw = player.getRotation().y, r = yaw * Math.PI / 180, f = V(-Math.sin(r), 0, Math.cos(r)), side = V(-f.z, 0, f.x), me = () => alive(player) ? player.location : o;
  let room = 24; for (let k = 3; k <= 24; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 3.5, z: o.z + f.z * k })) { room = Math.max(6, k - 1); break; }      // (indoors all of it is drawn in)
  let roof = 20; for (let y = 5; y <= 20; y++) if (solidAt(dim, { x: o.x + f.x * Math.min(8, room / 2), y: o.y + y, z: o.z + f.z * Math.min(8, room / 2) })) { roof = y; break; }
  const fit = Math.max(0.35, Math.min(1, room / 24, roof / 20)), near0 = help?.near(add(add(o, f, 9), UP, 1), 10) ?? [];
  let far = 0, n = 0; for (const e of near0) { if (!alive(e)) continue; const q = sub(e.location, o), a = q.x * f.x + q.z * f.z; if (a > 0) { far += a; n++; } } far = Math.max(6, Math.min(12, n ? far / n : 10)) * Math.max(0.6, fit);      // (it falls where they are)
  const c = add(o, f, far), high = add(add(c, f, 14.5 * fit), UP, 13.5 * fit), on = fn => () => { if (alive(player) && player.dimension.id === dim.id) fn(); };
  sfx(player, "bw.el_burning", 1, 0.6); fire(dim, "fall", c, { n: 26, dur: 1.6, r: 12, h: 13, v: 2.6, size: 0.42, life: 3 });
  after_(DAWN, on(() => { spawn3d(dim, "red_sun", c, 4 * fit, { yaw: yaw + 180, keep: true }); sfx(player, "bw.el_roar", 0.9, 0.42); sfx(player, "bw.el_fireblast", 0.8, 0.4); shake(player, 0.5, 1.4); }));
  after_(DAWN + 10, on(() => fire(dim, "burst", high, { n: 30, r: 12 * fit, size: 0.55, life: 1.2, lo: -0.9, up: 0 })));
  // the feathers: one for each foe, the rest about them
  const foes = near0.filter(alive).slice(0, 7), M = Math.max(8, foes.length + 3);
  for (let k = 0; k < M; k++) after_(DAWN + 11 + 2 * k, on(() => {
    const e = foes[k], a = k * 2.4 + 0.6, q = (3 + (k % 4) * 1.7) * Math.max(0.6, fit), at = e && alive(e) ? { ...e.location } : V(c.x + Math.cos(a) * q, c.y, c.z + Math.sin(a) * q); at.y = groundY(dim, at, 5);
    spawn3d(dim, "ember_quill", at, 1 + 0.12 * (k % 3), { yaw: k * 77, keep: true }); if (k % 2 === 0) sfx(player, "bw.el_swish", 0.9, 0.9 + 0.05 * k);
    after_(3, on(() => { fire(dim, "burst", at, { n: 8, r: 3, size: 0.5, life: 0.7, lo: 0.6, up: 3 }); if (k % 2) sfx(player, "bw.el_flame", 0.7, 1.3); for (const v of help?.near(add(at, UP, 1), 1.8) ?? []) { if (!alive(v)) continue; strike(help, v, at, Math.max(1, base * 0.7)); if (alive(v) && !UNSTOPPABLE.has(v.typeId)) try { stun(v, Math.max(8, DOWN - DAWN - 14 - 2 * k)); } catch { /* gone */ } } }));
  }));
  // it falls
  after_(FALLS, on(() => { sfx(player, "bw.el_fireblast", 1, 0.7); shake(player, 0.7, 0.5); fire(dim, "smoulder", c, { n: 26, dur: 0.8, r: 7, size: 0.4, h: 2 }); }));
  after_(DOWN, on(() => {
    sfx(player, "bw.el_fireblast", 1, 0.5); sfx(player, "bw.el_roar", 1, 1.4); sfx(player, "bw.el_shatter", 0.8, 0.5); shake(player, 1.5, 0.9); const mid = add(c, UP, 3.5 * fit); starburst(dim, mid, 16, [1, 0.8, 0.35]); blaze(dim, mid, 10 * fit);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.8, blue: 0.45 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.3 } }); } catch { /* */ }
    for (const e of help?.near(add(c, UP, 1), 8) ?? []) { strike(help, e, c, Math.max(1, base * 4.4)); if (!alive(e)) continue; try { e.setOnFire(5, true); } catch { /* */ } if (!UNSTOPPABLE.has(e.typeId)) { const q = sub(e.location, c), l = Math.hypot(q.x, q.z) || 1; after_(1, () => { if (alive(e)) hurl(e, V(q.x / l, 0, q.z / l), 0.5, 0.7); }); } }
    spawn3d(dim, emberFire("plumes", player), c, 2.2 * fit, { yaw }); grand(dim, "jf", c, 16 * fit); after_(5, () => grand(dim, "jf", c, 20 * fit)); fire(dim, "ring", c, { n: 24, r0: 1, r1: 13 * fit, size: 0.8, life: 0.85, h: 1.4 });
    for (let k = 0; k < 9; k++) after_(1 + (k >> 1), () => { const a = r + k * 0.698, q = (k % 2 ? 9.5 : 5.5) * fit; spire(dim, V(c.x + Math.cos(a) * q, c.y, c.z + Math.sin(a) * q), (k % 2 ? 1.7 : 2.4) * fit, { yaw: k * 40 }); });
    for (const q of [0, 5]) after_(1 + q, () => fire(dim, "burst", mid, { n: 34, r: 13 + q, size: 0.58, life: 1.3, lo: -0.4, up: 2 })); fire(dim, "fall", c, { n: 70, dur: 2.2, r: 13, h: 13, v: 3, size: 0.44, life: 3 });
    // and out of it the Bird
    const HANG = 0.52, TOP = 9.5 * fit, S0 = 0.7 * fit, S1 = 1.85 * fit;
    fly(dim, BIRD - DOWN, u => {
      if (u < HANG) { const q = 1 - (1 - u / HANG) ** 3; return add(c, UP, 1 + TOP * q); }
      const q = smooth((u - HANG) / (1 - HANG)), l = me(); return V(c.x + (l.x - c.x) * q, c.y + 1 + TOP + (l.y - c.y - TOP) * q * q + 2.2 * fit * Math.sin(Math.PI * Math.min(1, q * 1.6)) * (1 - q), c.z + (l.z - c.z) * q);
    }, u => u < HANG ? S0 + (S1 - S0) * smooth(u / 0.3) : S1 * (1 - 0.35 * smooth((u - HANG) / (1 - HANG))), on(() => {
      const l = { ...player.location }; spawn3d(dim, emberFire("plumes", player), l, 1.6 * fit, { yaw }); starburst(dim, add(l, UP, 1), 7, [1, 0.8, 0.35]); shake(player, 0.7, 0.4); sfx(player, "bw.el_flame", 1, 0.6); blaze(dim, add(l, UP, 1.2), 5); fire(dim, "ring", l, { n: 18, r0: 0.8, r1: 7, size: 0.6, life: 0.7, h: 1.2 });
    }), { yaw: yaw + 180, lean: u => u < HANG ? 0 : smooth((u - HANG) / 0.14), burn: u => u < 0.1 ? 1 - u / 0.1 : (u - 0.84) / 0.16 });
  }));
}
function pass(dim, from, to, foe) {
  const d = norm(V(to.x - from.x || 0.01, 0, to.z - from.z)), via = foe ? add(foe, UP, 1.1) : add(add(from, sub(to, from), 0.6), UP, 1.2), a = add(add(from, d, -2.2), UP, 1.4), end = add(add(via, d, 9), UP, 7.5);
  fly(dim, 17, u => { const q = u * u * (1.6 - 0.6 * u), k0 = (1 - q) * (1 - q), k1 = 2 * q * (1 - q), k2 = q * q, m = add(add(via, a, 0), sub(via, add(add(ZERO, a, 0.5), end, 0.5)), 1); return V(a.x * k0 + m.x * k1 + end.x * k2, a.y * k0 + m.y * k1 + end.y * k2, a.z * k0 + m.z * k1 + end.z * k2); },
    u => u < 0.2 ? 0.5 + 3 * u : 1.1, () => { starburst(dim, end, 2.6, [1, 0.6, 0.2]); blaze(dim, end, 2, 0.7); }, { name: "phoenix_chick", yaw: yawOf(d), burn: u => (u - 0.55) / 0.45 }); motes(dim, "jf", "burst", end, { n: 22, r: 3, size: 0.55, life: 0.5, lo: -0.9, up: 0 });
}
/** At the end: the ground opens in a flower of fire ten blocks high and more, a whirl of fire climbs round it, and out of it the Bird goes up at its full size, wheeling once, and is gone into the sky. */
function ascend(dim, c, yaw, who = null) {
  const a0 = yaw * Math.PI / 180;
  stand(dim, "ember_bloom", c, 1.15, { yaw }, 1.45, 6, 10, 26); blaze(dim, add(c, UP, 2), 7, 0.8); grand(dim, "jf", c, 17);
  for (let k = 0; k < 8; k++) after_(1 + k, () => { const a = a0 + k * 0.785; if (k % 2) spire(dim, V(c.x + Math.cos(a) * 11, c.y, c.z + Math.sin(a) * 11), 1.7, { yaw: k * 40 }); else motes(dim, "jf", "burst", V(c.x + Math.cos(a) * 11, c.y, c.z + Math.sin(a) * 11), { n: 12, r: 9, size: 0.8, life: 1.2, lo: 0.8, up: 3 }); });      // (eight columns of fire stand up round it, one after another)
  fire(dim, "vortex", c, { n: 60, dur: 2.2, r: 7.5, h: 19, w: 240, size: 0.75, life: 1.6, taper: 0.55 }); fire(dim, "smoulder", c, { n: 36, dur: 3, r: 10, size: 0.42, h: 2.6, life: 0.9 });
  system.runTimeout(() => { fire(dim, "spark", add(c, UP, 3), { n: 34, sp: 22, size: 0.6, life: 1.1, lo: 0.2 }); fire(dim, "fall", c, { n: 60, dur: 3, r: 12, h: 14, v: 1.9, size: 0.44, life: 3.2 }); }, 12);
  for (let k = 0; k < 3; k++) system.runTimeout(() => {                                     // (three waves of fire running out over the ground)
    const R = 5 + 3.2 * k, n = 8 + 3 * k; for (let i = 0; i < n; i++) { const a = i * 6.283 / n + k * 0.3; const p = V(c.x + Math.cos(a) * R, c.y, c.z + Math.sin(a) * R); if (k === 1 && i % 4 === 0) spire(dim, p, 1.5, { yaw: i * 50 }); else if (i % 2 === 0) fire(dim, "burst", p, { n: 6, r: 3.6 - 0.5 * k, size: 0.55, life: 0.8, lo: 0.7, up: 3 }); }
    if (k === 1) stand(dim, "ember_crown", c, 4.2, { yaw }, 1.1, 5, 10, 10); if (k) grand(dim, "jf", c, 14 + 5 * k); fire(dim, "ring", c, { n: 12 + 4 * k, r0: 2 + 2 * k, r1: 7 + 3.5 * k, size: 1 - 0.12 * k, life: 0.7, h: 1.2 }); if (who && alive(who)) shake(who, 0.7 - 0.15 * k, 0.3);
  }, 3 + k * 5);
  system.runTimeout(() => {
    if (who && alive(who)) { sfx(who, "bw.el_fireblast", 1, 0.55); sfx(who, "bw.el_roar", 0.8, 1.5); }
    fly(dim, 58, u => { const e = Math.max(0, (u - 0.3) / 0.7), a = a0 + Math.PI / 2 + e * e * 4.6, R = 9 * smooth(e); return V(c.x + Math.cos(a) * R, c.y - 4 + 17 * smooth(u / 0.34) + 34 * e * e, c.z + Math.sin(a) * R); },
      u => u < 0.34 ? 0.5 + 1.0 * smooth(u / 0.34) : 1.5, () => { const a = a0 + Math.PI / 2 + 4.6; const p = V(c.x + Math.cos(a) * 9, c.y + 47, c.z + Math.sin(a) * 9); starburst(dim, p, 14, [1, 0.8, 0.35]); blaze(dim, p, 9, 0.8); for (const q of [0, 4, 9]) after_(q, () => motes(dim, "jf", "burst", p, { n: 22, r: (15 + q), size: 0.55, life: 1.1, lo: -0.9, up: 0 })); }, { yaw: yaw + 180, lean: u => 0.75 * smooth((u - 0.32) / 0.2), burn: u => (u - 0.74) / 0.26 });
  }, 6);
  // and it is ash, that comes down grey and slow; and the ash takes light again where it lies, and goes up after it, spark by spark
  after_(66, () => { fire(dim, "smoke", c, { n: 14, r: 11, h: 9, size: 0.85, life: 2.6 }); fire(dim, "fall", c, { n: 60, dur: 2.4, r: 15, h: 13, v: 1.2, size: 0.32, life: 4 }); });
  for (let k = 0; k < 4; k++) after_(92 + 12 * k, () => { fire(dim, "smoulder", c, { n: 40, dur: 1.2, r: 13 - 2 * k, size: 0.3, h: 3 + 3 * k, life: 1.6 }); fire(dim, "vortex", c, { n: 26, dur: 1.6, r: 9 - 1.6 * k, h: 14 + 3 * k, w: 70, size: 0.3, life: 2.2, taper: 0.7 }); });
}

/**
 * Three small ones of its kind (bw:phoenix_chick) that fly with the wielder while the art lasts, each on its own ring round them, high
 * and wide enough never to meet; by turns they stoop on a foe, burst into flame on it, and come back round. At the end they go up together.
 */
function fledglings(player, help, base, on) {
  const dim = player.dimension, N = 3, A0 = Math.random() * 6.283, flock = [];
  for (let i = 0; i < N; i++) system.runTimeout(() => {
    if (!alive(player) || !on()) return;
    const R = i ? 6.0 + 1.5 * i : 9, H = i ? 2.6 + 1.7 * i : 7.5, SZ = i ? 0.95 : 2.4;          // (one leads, more than twice as great as the two that follow it)
    let e, k = 0, ang = A0 + i * 6.283 / N, at = add(player.location, UP, 1.2), way = V(Math.cos(ang), 0.4, Math.sin(ang)), prey = null, dive = 0, next = 30 + i * 22, yaw = 0, roll = 0, out = 0, sp = 0.3;
    try { e = dim.spawnEntity("bw:phoenix_chick", at); e.setProperty("bw:size", SZ * 0.55); e.setProperty("bw:burn", 1); } catch { return; }
    const step = () => {
      if (!e.isValid) { flock[i] = null; return; } k++;
      if (!alive(player) || player.dimension.id !== dim.id || out > 22) { try { e.remove(); } catch { /* gone */ } return; }
      if (!on()) out++;
      const c = player.location; ang += 0.08; let to = V(c.x + Math.cos(ang) * R, c.y + H + 0.3 * Math.sin(k * 0.11 + i * 2), c.z + Math.sin(ang) * R), want = 0.42 + 0.09 * i;
      if (out) { to = add(at, V(-Math.sin(ang), 1.6, Math.cos(ang)), 2); want = 0.8; if (out === 22) { starburst(dim, at, 3.2, [1, 0.6, 0.2]); blaze(dim, at, i ? 2 : 4); flames(dim, add(at, V(-0.5, -0.5, -0.5)), V(1, 0, 0), V(0, 1, 1), 10, { size: 0.18, life: 0.6, v: V(0, 1.5, 0), j: 3, rise: 1 }); } }          // (they go up, and out in a burst of fire: they do not dwindle)
      else if (!prey && k >= next) { const near = (help?.near(add(c, UP, 1), 9) ?? []).filter(alive); prey = near.length ? near[(i + k) % near.length] : null; dive = 0; next = k + (prey ? 66 : 12); if (prey) sfx(player, "bw.el_swish", 0.5, 1.8); }
      if (prey && !out) {
        if (!alive(prey) || ++dive > 24) prey = null;
        else { const l = prey.location; to = V(l.x, l.y + 1.0, l.z); want = 0.95;
          const d = sub(to, at); if (Math.hypot(d.x, d.y, d.z) < (i ? 1.6 : 2.4)) { strike(help, prey, at, Math.max(1, base * 0.35)); starburst(dim, to, 3, [1, 0.55, 0.15]); motes(dim, "jf", "burst", to, { n: 22, r: (i ? 3 : 6), size: 0.55, life: 0.5, lo: -0.9, up: 0 }); if (!i) { grand(dim, "jf", prey.location, 5.5); blaze(dim, to, 3.2, 0.5); fire(dim, "ring", prey.location, { n: 16, r0: 0.5, r1: 4.5 }); } flames(dim, add(to, V(-0.6, -0.6, -0.6)), V(1.2, 0, 0), V(0, 1.2, 1.2), 12, { size: 0.2, life: 0.5, v: add(ZERO, norm(d), 2), j: 3.4, rise: 2 }); prey = null; } }
      }
      const d = sub(to, at), l = Math.hypot(d.x, d.y, d.z) || 1; sp += (Math.min(want, Math.max(0.16, l)) - sp) * 0.25; way = norm(add(way, sub(norm(d), way), prey ? 0.4 : 0.28));
      for (const [j, q] of flock.entries()) if (q && j !== i) { const o = sub(at, q), w = Math.hypot(o.x, o.y, o.z); if (w < 6.5) way = norm(add(way, w > 0.05 ? V(o.x / w, o.y / w + (i > j ? 0.4 : -0.1), o.z / w) : UP, 0.35 * (6.5 - w))); }      // (they keep out of each other's way)
      at = add(at, way, sp); if (at.y < c.y + 0.5 && !prey) at = V(at.x, c.y + 0.5, at.z); flock[i] = at;
      const y = yawOf(way); let t = y - yaw; while (t > 180) t -= 360; while (t < -180) t += 360; if (k === 1) t = 0; yaw = y; roll += (Math.max(-48, Math.min(48, t * 3)) - roll) * 0.3;
      try { e.teleport(at, { rotation: { x: 0, y } }); e.setProperty("bw:yaw", y); e.setProperty("bw:pitch", Math.max(-75, Math.min(75, -Math.asin(Math.max(-1, Math.min(1, way.y))) * 55))); e.setProperty("bw:roll", roll); if (k <= 14) { e.setProperty("bw:size", SZ * (0.55 + 0.45 * k / 14)); e.setProperty("bw:burn", 1 - k / 14); } else if (out > 8) { e.setProperty("bw:burn", Math.min(1, (out - 8) / 13)); if (out % 2) shed(dim, at, SZ, (out - 8) / 13); } } catch { return; }
      if (!i && k > 14 && k % 4 === 0) flames(dim, add(at, V(-2.2, -0.8, -2.2)), V(4.4, 0, 0), V(0, 0.8, 4.4), 2, { kind: k % 8 ? "plume" : "flake", size: 0.24, life: 1.6, v: V(-way.x, -1.1, -way.z), j: 0.8, rise: -0.4 });      // (the leader's plumes come down over them)
      if (k % 3 === i) flames(dim, add(at, way, -1.6), V(0.5, 0, 0), V(0, 0.3, 0.5), 2, { size: 0.16, life: 0.7, v: V(-way.x, -0.3, -way.z), j: 0.2 });
      system.runTimeout(step, 1);
    };
    step();
  }, BIRD + i * 9);                                          // (once the great one is gone into them)
}

/**
 * The art: ten seconds of blinks. `help` is { deal(entity, amount), near(location, radius) } (attack.js) - for finding
 * the foe to get behind; `play` (name) plays the wielder's body animation. Casting again while it lasts renews it.
 * Returns the number of ticks it lasts.
 */
export function vermilion(player, help, base = 6, play = null, live = () => alive(player)) {
  const id = player.id;
  sfx(player, "bw.el_flame", 1, 0.7); sfx(player, "bw.el_burning", 0.8, 1.2);
  flames(player.dimension, add(player.location, V(-0.6, 0.1, -0.6)), V(1.2, 0, 0), V(0, 0, 1.2), 18, { size: 0.12, life: 0.35, v: V(0, 1.5, 0), j: 0.6, rise: 2 });
  effect(player, "speed", LAST, 0);
  if (active.has(id)) { active.get(id).left = LAST; return LAST; }           // (already burning: renewed)
  const run = { left: LAST }; active.set(id, run); plant(player, CALL); kindle(player, help, base); fledglings(player, help, base, () => active.get(id) === run && run.left > 0);
  let tick = 0, was = false, ready = 0, k = 0, bird = 0;
  const free = (dim, p) => { try { const a = dim.getBlock(p), b = dim.getBlock({ x: p.x, y: p.y + 1, z: p.z }); return (!a || a.isAir || a.isLiquid) && (!b || b.isAir || b.isLiquid); } catch { return true; } };
  const step = () => { try { beat(); } catch (err) { active.delete(id); console.warn(`[bladework] vermilion: ${err}`); } };      // (an error never leaves it burning for good)
  const beat = () => {
    if (run.left-- <= 0 || !live()) { active.delete(id); if (alive(player)) { sfx(player, "bw.el_burning", 0.6, 0.8); finale(player, help, base); } return; }
    const dim = player.dimension, at = { ...player.location };
    if (tick % 8 === 0) flames(dim, add(at, V(-0.25, 0.1, -0.25)), V(0.5, 0, 0), V(0, 0.2, 0.5), 2, { size: 0.08, life: 0.35, v: V(0, 1, 0), j: 0.2 });   // (it burns on them while it lasts)
    if (tick >= CALL + 4 && (tick - CALL - 4) % 60 === 0 && run.left > 30) stand(dim, "ember_seal", add(at, UP, 0.06), 0.9, { yaw: tick * 7 }, 2.55, 5, 0.5, 9);       // (the wheel goes on burning under them, wherever they have got to)
    if (tick >= CALL && run.left > 12 && (tick - CALL) % 24 === 0) { fire(dim, "vortex", at, { n: 14, dur: 1.2, r: 2.2, h: 3.4, w: 240, size: 0.24, life: 1, taper: 0.1 }); if ((tick - CALL) % 48 === 0) { fire(dim, "fall", at, { n: 16, dur: 2.2, r: 8, h: 6.5, size: 0.28 }); fire(dim, "smoulder", at, { n: 18, dur: 2.2, r: 6 }); } }      // (fire circles them, plumes drift down, the ground smoulders)
    let jumping = false;
    try { jumping = !!player.isJumping; } catch { /* */ }
    if (tick < CALL) jumping = false;                                // (the sun is not down yet)
    if (jumping && !was && tick >= ready) {
      ready = tick + COOL;
      // where to: behind the nearest foe (its far side from here), facing it; with none near, a dash ahead
      let foe = null, best = 99;
      for (const e of help?.near({ x: at.x, y: at.y + 1, z: at.z }, 9) ?? []) {
        const d = Math.hypot(e.location.x - at.x, e.location.z - at.z); if (d < best) { best = d; foe = e; }
      }
      let to, yaw;
      if (foe) {
        const c = foe.location, d = norm(V(c.x - at.x, 0, c.z - at.z));
        to = add(V(c.x, c.y, c.z), d, 2.3);                    // (a little way off its back)
        if (!free(dim, to)) to = add(V(c.x, c.y, c.z), d, 1.4);
        yaw = yawTo(to, c);
      } else {
        const r = player.getRotation().y * Math.PI / 180, d = V(-Math.sin(r), 0, Math.cos(r));
        to = add(at, d, 4.5); for (let q = 4.5; q > 1 && !free(dim, to); q -= 0.5) to = add(at, d, q - 0.5);
        yaw = player.getRotation().y;
      }
      afterimage(dim, at, V(to.x - at.x || 0.01, 0, to.z - at.z), sub(to, at), player.getRotation().y, k);
      stream(dim, at, to); blaze(dim, add(at, UP, 1), 1.8, 0.8); flames(dim, add(at, UP, 0.5), sub(to, at), V(0, 1.6, 0), 9, { kind: "plume", size: 0.17, life: 1.1, da: 0.15, v: V(0, -0.5, 0), j: 1.1, rise: -0.5 }); fire(dim, "ring", to, { n: 12, r0: 0.4, r1: 2.8, size: 0.4, life: 0.45, h: 0.2 }); if (tick >= bird) { bird = tick + 14; pass(dim, at, to, foe ? { ...foe.location } : null); if (foe) beastShock(dim, "ember", foe.location, 3.4, id, player); }
      try { player.teleport(to, { keepVelocity: false, rotation: { x: 20, y: yaw } }); } catch { /* blocked */ }      // (looking a little down at it)
      play?.(BLOW[k % BLOW.length]); k++;
      if (foe && !UNSTOPPABLE.has(foe.typeId) && !isStunned(foe.id)) { try { stun(foe, DAZE); } catch { /* gone */ } }   // (dazed: it never saw them go)
      flames(dim, add(to, V(-0.3, 0.1, -0.3)), V(0.6, 0, 0), V(0, 1.6, 0.6), 8, { size: 0.09, life: 0.3, v: V(0, 0.6, 0), j: 1.2, rise: 1 });
      sfx(player, "bw.el_swish", 0.9, 1.3 + Math.random() * 0.3); sfx(player, "bw.el_flame", 0.6, 1.5);
    }
    was = jumping; tick++;
    system.runTimeout(step, 1);
  };
  system.runTimeout(step, 1);
  return LAST;
}

/**
 * 염익낙화 (Wings of Flame; the art modifier + jump, v6.29): the wielder springs into the air, and behind the foes the Vermilion Bird comes up out of the earth, looking at them, its wings wider than the field
 * (bw:ember_wings, tools/leap3d.py: one unbroken animation, this only keeps time with it). It beats its wings: a gale of fire, and its feathers come down like blades. It beats them again: the ground takes fire
 * under every foe, and throws them up. Then it rears, and shuts its wings on the field, and between them the wielder comes down head first; and all of it goes up. The sun that has come
 * down out of the sky behind the Bird meanwhile (bw:ember_dawn) bursts with it, and its fire is flung out, wheeling, into a galaxy over the field (bw:ember_galaxy).
 */
const WING = { up: 4, beat1: 21, beat2: 33, stoop: 43, land: 48 };          // (ticks: the Bird is called; and the rest as tools/leap3d.py has them, after that)
export function wings(player, st, help, base) {
  const dim = player.dimension, o = { ...player.location }, yaw = player.getRotation().y, r = yaw * Math.PI / 180, f = V(-Math.sin(r), 0, Math.cos(r)), side = V(-f.z, 0, f.x), t0 = system.currentTick, on = fn => () => { if (alive(player) && player.dimension.id === dim.id) fn(); };
  let room = 24; for (let k = 3; k <= 24; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 3.5, z: o.z + f.z * k })) { room = Math.max(6, k - 1); break; }
  let roof = 22; for (let y = 3; y <= 22; y++) if (solidAt(dim, { x: o.x, y: o.y + y, z: o.z }) || solidAt(dim, { x: o.x + f.x * Math.min(8, room / 2), y: o.y + y, z: o.z + f.z * Math.min(8, room / 2) })) { roof = y; break; }
  const fit = Math.max(0.35, Math.min(1, room / 24, roof / 19)); let far = 0, n = 0;
  for (const e of help.near(add(add(o, f, 8), UP, 1), 10)) { if (!alive(e)) continue; const q = sub(e.location, o), a = q.x * f.x + q.z * f.z; if (a > 0) { far += a; n++; } } far = Math.max(6, Math.min(11, n ? far / n : 9)) * Math.max(0.6, fit);
  const c = add(o, f, far); c.y = groundY(dim, { ...c, y: o.y + 1 }, 6); const R = 10 * Math.max(0.8, fit), foes = (q = R) => help.near(add(c, UP, 1.5), q).filter(alive), behind = add(c, f, 11 * fit), ground = p => V(p.x, groundY(dim, V(p.x, c.y + 2, p.z), 6), p.z);
  plant(player, WING.land + 8); lift(player, true); action(player, st, "ember.wings", t0); st.busyUntil = Math.max(st.busyUntil, t0 + WING.land + 6); st.iframeUntil = Math.max(st.iframeUntil ?? 0, t0 + WING.land + 10);
  effect(player, "resistance", 66, 3); effect(player, "slow_falling", WING.stoop, 0); knock(player, f, 0, roof < 9 ? 0.5 : 1.1);
  sfx(player, "bw.el_fireblast", 1, 0.8); sfx(player, "bw.el_swish", 1, 0.6); shake(player, 0.5, 0.3); grand(dim, "jf", o, 7); fire(dim, "vortex", o, { n: 34, dur: 1, r: 2.4, h: 8, w: 380, size: 0.45, life: 1, taper: 0.3 }); stand(dim, "ember_crown", o, 1.3, { yaw }, 1.1, 2.5, 4, 6);
  // it comes up
  after_(WING.up - 2, on(() => { fire(dim, "smoulder", behind, { n: 34, dur: 0.8, r: 9 * fit, size: 0.5, h: 3 }); shake(player, 0.6, 0.6); sfx(player, "bw.el_burning", 1, 0.5); }));
  after_(WING.up, on(() => {
    spawn3d(dim, "ember_wings", behind, 1.6 * fit, { yaw: yaw + 180, keep: true }); spawn3d(dim, "ember_dawn", behind, 5 * fit, { yaw: yaw + 180, keep: true });      // (and out of the sky, behind it, the sun)
    sfx(player, "bw.el_roar", 1, 1.25); sfx(player, "bw.el_fireblast", 1, 0.45); grand(dim, "jf", behind, 16 * fit); fire(dim, "burst", add(behind, UP, 3), { n: 34, r: 14 * fit, size: 0.6, life: 1.1, lo: 0.4, up: 3 });
    for (let k = 0; k < 6; k++) after_(1 + k, () => { const q = (k % 2 ? 1 : -1) * (4 + 3 * (k >> 1)) * fit; spawn3d(dim, "ember_spire", ground(add(behind, side, q)), (2.6 - 0.25 * k) * fit, { yaw: k * 50, keep: true }); });      // (columns of fire to either side of it)
    for (const e of foes(12)) if (!UNSTOPPABLE.has(e.typeId)) effect(e, "slowness", 60, 3);
  }));
  /** A gale off its wings, over the field and on past the wielder: `z` how great. */
  const gale = z => { shake(player, 0.9 * z, 0.5); sfx(player, "bw.el_fireblast", 1, 0.6); sfx(player, "bw.swing_heavy", 1, 0.34); for (let k = 0; k < 5; k++) after_(k * 2, on(() => { for (const q of [-7, 0, 7]) { const p = ground(add(add(behind, f, -(2 + 3.6 * k) * fit), side, q * fit)); fire(dim, "burst", p, { n: 9, r: 4.6 * z, size: 0.6, life: 0.8, lo: 0.4, up: 2 }); if (k % 2 === 0) fire(dim, "ring", p, { n: 9, r0: 0.6, r1: 4.5 * z, size: 0.55, life: 0.6, h: 1 }); } })); };
  // the first beat: its feathers
  after_(WING.beat1, on(() => {
    gale(1); const F = foes().slice(0, 8), M = Math.max(12, F.length + 5); for (const e of F) { strike(help, e, behind, Math.max(1, base)); const q = sub(c, e.location), l = Math.hypot(q.x, q.z); if (l > 2) after_(1, () => { if (alive(e)) hurl(e, V(q.x / l, 0, q.z / l), Math.min(0.9, 0.12 * l), 0.08); }); }
    for (let k = 0; k < M; k++) after_(1 + (k >> 1), on(() => {
      const e = F[k], a = k * 2.4 + 0.4, q = (2.5 + (k % 5) * 1.7) * Math.max(0.6, fit), at = e && alive(e) ? { ...e.location } : V(c.x + Math.cos(a) * q, c.y, c.z + Math.sin(a) * q); at.y = groundY(dim, V(at.x, at.y + 1, at.z), 6);
      spawn3d(dim, "ember_quill", at, 1 + 0.16 * (k % 3), { yaw: k * 77, keep: true }); if (k % 3 === 0) sfx(player, "bw.el_swish", 0.9, 0.9 + 0.04 * k); after_(3, on(() => { if (k % 2) fire(dim, "burst", at, { n: 7, r: 3, size: 0.5, life: 0.7, lo: 0.6, up: 3 }); if (e && alive(e)) { strike(help, e, at, Math.max(1, base * 0.6)); if (alive(e) && !UNSTOPPABLE.has(e.typeId)) try { stun(e, 8); } catch { /* gone */ } } }));
    }));
  }));
  // the second: the ground takes fire under them, and throws them up
  after_(WING.beat2, on(() => {
    gale(1.25); stand(dim, emberFire("vortex", player), c, 2.1 * fit, { yaw }, 1.2, 5, 9, 10); fire(dim, "vortex", c, { n: 60, dur: 1, r: 7 * fit, h: 14 * fit, w: 340, size: 0.7, life: 1.2, taper: 0.5 });
    foes().slice(0, 10).forEach((e, k) => { strike(help, e, c, Math.max(1, base * 1.5)); if (!alive(e)) return; try { e.setOnFire(6, true); } catch { /* */ } if (k < 6) spire(dim, { ...e.location }, 1.2, { yaw: k * 60 }); if (!UNSTOPPABLE.has(e.typeId)) after_(1, () => { if (alive(e)) { hurl(e, V(0, 0, 0), 0, 0.95); effect(e, "slow_falling", 10, 0); } }); });
  }));
  // its wings shut, and the wielder comes down between them
  after_(WING.stoop - 6, on(() => { sfx(player, "bw.el_roar", 1, 1.0); fire(dim, "ring", c, { n: 30, r0: 13 * fit, r1: 1.5, size: 0.7, life: 0.55, h: 1.6 }); starburst(dim, add(player.location, UP, 1), 5, [1, 0.8, 0.35]); }));
  after_(WING.stoop, () => { if (!alive(player)) { lift(player, false); return; } try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); const l = player.location, d = Math.max(0, (c.x - l.x) * f.x + (c.z - l.z) * f.z - 1.5); knock(player, f, Math.min(2.4, d * 0.27), -1.5); sfx(player, "bw.swing_heavy", 1, 0.6); });
  for (let k = 1; k < WING.land - WING.stoop; k++) after_(WING.stoop + k, on(() => { const l = player.location; flames(dim, add(l, V(-0.5, 0, -0.5)), V(1, 0, 0), V(0, 1.6, 1), 10, { size: 0.3, life: 0.7, v: V(-f.x * 3, 1.5, -f.z * 3), j: 1.4, rise: 1 }); fire(dim, "spark", l, { n: 6, sp: 9, size: 0.5, life: 0.6 }); }));
  after_(WING.land, on(() => {
    const mid = add(c, UP, 2.5 * fit); sfx(player, "bw.el_fireblast", 1, 0.42); sfx(player, "bw.el_shatter", 0.9, 0.45); try { dim.playSound("random.explode", c, { volume: 1, pitch: 0.6 }); } catch { /* */ } shake(player, 1.6, 0.9);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.8, blue: 0.45 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.3 } }); } catch { /* */ }
    for (const e of foes(R + 1)) { const q = sub(e.location, c), l = Math.hypot(q.x, q.z) || 1; strike(help, e, c, Math.max(1, base * (l < 5 ? 4.6 : 3.2))); if (!alive(e)) continue; try { e.setOnFire(6, true); } catch { /* */ } if (!UNSTOPPABLE.has(e.typeId)) after_(1, () => { if (alive(e)) hurl(e, V(q.x / l, 0, q.z / l), 0.8, 0.7); }); }
    starburst(dim, mid, 16 * fit, [1, 0.8, 0.35]); blaze(dim, mid, 10 * fit); grand(dim, "jf", c, 16 * fit); after_(5, () => grand(dim, "jf", c, 22 * fit)); spawn3d(dim, "ember_galaxy", behind, 5 * fit, { yaw: yaw + 180, keep: true }); stand(dim, "ember_bloom", c, 0.62 * fit, { yaw, keep: true }, 1.45, 6, 9, 16); after_(4, on(() => stand(dim, "ember_crown", c, 3.6 * fit, { yaw: yaw + 20 }, 1.1, 6, 8, 8)));
    for (let k = 0; k < 8; k++) after_(1 + (k >> 1), () => { const a = r + k * 0.785 + 0.39; spire(dim, ground(V(c.x + Math.cos(a) * 9.5 * fit, c.y, c.z + Math.sin(a) * 9.5 * fit)), (k % 2 ? 1.7 : 2.3) * fit, { yaw: k * 40 }); });
    fire(dim, "ring", c, { n: 28, r0: 1, r1: 14 * fit, size: 0.85, life: 0.85, h: 1.4 }); for (const q of [0, 5]) after_(1 + q, () => fire(dim, "burst", mid, { n: 34, r: (13 + q) * fit, size: 0.6, life: 1.3, lo: -0.3, up: 2 }));
    fire(dim, "fall", c, { n: 80, dur: 2.6, r: 14 * fit, h: 14 * fit, v: 2, size: 0.46, life: 3.2 });      // (its plumes come down like petals)
  }));
  for (const k of [18, 36, 54, 72]) after_(WING.land + k, on(() => fire(dim, "fall", c, { n: 40, dur: 0.9, r: 13 * fit, h: 15 * fit, v: 2.2, size: 0.36, life: 2.8 })));      // (under the galaxy, embers go on falling)
  for (const k of [12, 24, 36, 48, 60, 72]) after_(WING.land + k, on(() => { fire(dim, "smoulder", c, { n: 26, dur: 0.6, r: 8 * fit, size: 0.36, h: 2.4 }); for (const e of foes(8)) strike(help, e, c, Math.max(1, base * 0.2)); }));      // (and the ground burns on)
}
