// The Vermilion Bird (주작), the Ember Dagger's sneak-twice art: for ten seconds the wielder is a blur of fire. Every
// jump leaves a Ghost Afterimage where they stood - the body frozen in a blow, burning, that holds a moment and then
// breaks up from one side to the other behind a white-hot edge, scattering flakes of ember, embers left hanging in the
// air (tools/jujak.py) - and puts them a little way behind the nearest foe, facing its back, which is left dazed (with
// none near, a dash ahead); and their blows come in a quick flurry while it burns.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, effect } from "./util.js";
import { stun, isStunned } from "./status.js";
import { UNSTOPPABLE } from "./config.js";

const rnd = (a, b) => a + Math.random() * (b - a);
// the blow each afterimage is frozen in, and the wielder's own
const BLOW = ["ember.c1", "ember.c3", "ember.c4", "ember.c5", "dagger.f1", "dagger.f2", "dagger.f3", "ember.c2"];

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

// the Ghost Afterimage (tools/jujak.py): the body frozen in the blow, burning, solid; it holds HOLD ticks, then
// dissolves from one side to the other a frame a tick (FRAMES - 1 of them), and the script removes it
const POSES = 8, FRAMES = 11, HOLD = 2;

/** A Ghost Afterimage where `at` stood facing `face` (yaw `yaw`, the blow `pose`), dissolving from the side it went
 *  (`motion`) to the other, shedding flakes of ember in step with the front. Returns the flame calls made. */
export function afterimage(dim, at, face, motion, yaw = null, pose = 0, { hold = HOLD, live = false } = {}) {
  const HOLD = hold;
  const f = norm(V(face.x, 0, face.z)), r = V(f.z, 0, -f.x), m = norm(V(motion.x, 0, motion.z));
  const dir = (m.x * r.x + m.z * r.z) >= 0 ? 0 : 1, side = dir === 0 ? 1 : -1;     // (r is the body's +x: dir 0 goes from there)
  yaw ??= Math.atan2(-f.x, f.z) * 180 / Math.PI;
  try {
    const g = dim.spawnEntity("bw:jujak_ghost", at);
    g.teleport(at, { rotation: { x: 0, y: yaw } });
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

/** A long cut of fire through `c` along `d` (half `len` blocks each way), `width` across. */
function cut(dim, c, d, len, width = 0.35, life = 0.4) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.len", len); m.setFloat("variable.width", width); m.setFloat("variable.life", life);
    m.setFloat("variable.dx", d.x); m.setFloat("variable.dy", d.y); m.setFloat("variable.dz", d.z);
    dim.spawnParticle("bw:jj_cut", c, m);
  } catch { /* */ }
}

const RING = 8;                                         // (the afterimages round the foe at the finale)
const SLASH = [1, 2, 3, 4, 5, 6];                       // (the blows they are cast in: cuts, not thrusts)

/**
 * When the ten seconds are up, afterimages ring the foe a little way off and cut through it, every one twice in quick
 * succession at its own uneven time: each comes, turns on the foe, flings a great cut of fire through it and past,
 * and breaks up; and comes again.
 */
export function finale(player, help, base = 6) {
  const dim = player.dimension, me = player.location;
  let foe = null, best = 99;
  for (const e of help?.near({ x: me.x, y: me.y + 1, z: me.z }, 14) ?? []) {
    const d = Math.hypot(e.location.x - me.x, e.location.z - me.z); if (d < best) { best = d; foe = e; }
  }
  const r0 = player.getRotation().y * Math.PI / 180, ahead = add(me, V(-Math.sin(r0), 0, Math.cos(r0)), 3);
  const centre = () => foe && alive(foe) ? foe.location : ahead;
  sfx(player, "bw.el_fireblast", 1, 1.1);
  const spin = Math.random() * 2 * Math.PI;
  let n = 0;
  for (let i = 0; i < RING; i++) {
    const A = spin + i * 2 * Math.PI / RING + rnd(-0.25, 0.25), R = rnd(2.4, 3.0);
    const first = 2 + Math.floor(rnd(0, 14)), second = first + 3 + Math.floor(rnd(0, 6));      // (each its own uneven time)
    for (const [w, when] of [[0, first], [1, second]]) {
      n++;
      system.runTimeout(() => {
        const c = centre(), at = V(c.x + Math.cos(A) * R, c.y, c.z + Math.sin(A) * R);
        const d = norm(V(c.x - at.x, 0, c.z - at.z)), yaw = yawTo(at, c);
        afterimage(dim, at, d, V(-d.z, 0, d.x), yaw, SLASH[(i * 2 + w) % SLASH.length], { hold: 3, live: true });
        // the cut: from the afterimage through the foe and three blocks past, tilted its own way
        const far = R + 3, mid = add(add(at, d, far / 2), UP, 1.1);
        cut(dim, mid, norm(V(d.x, rnd(-0.5, 0.5), d.z)), far / 2 + 0.5, 0.45, 0.45);
        flames(dim, add(at, UP, 1.1), add(ZERO, d, far), V(0, 0.3, 0), 12, { size: 0.09, life: 0.35, v: add(UP, d, 0.6), j: 0.5, rise: 1, da: 0.1 });
        for (const e of help?.near(mid, far / 2 + 1.5) ?? []) {                 // whatever stands on the line is cut
          const q = sub(e.location, at), along = q.x * d.x + q.z * d.z, off = Math.abs(q.x * d.z - q.z * d.x);
          if (along > -0.5 && along < far + 0.5 && off < 1.3) { try { help.deal(e, Math.max(1, base * 0.45)); } catch { /* */ } }
        }
        sfx(player, "bw.el_swish", 1, 1.1 + Math.random() * 0.4); if (w === 0 && i % 2 === 0) sfx(player, "bw.el_flame", 0.8, 1.3);
      }, when);
    }
  }
  return n;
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
    if (!alive(foe)) return;
    try { help.deal(foe, Math.max(1, (cur.w?.dmg ?? 6) * 0.6)); } catch { /* */ }
    const f = foe.location, d = norm(sub(f, at));
    flames(dim, add(add(V(f.x, f.y, f.z), d, -0.6), UP, 1.0), add(ZERO, d, 1.2), V(0, 0.5, 0), 10, { size: 0.1, life: 0.3, v: add(d, UP, 0.3), j: 0.6, rise: 1 });
    sfx(foe, "bw.el_flame", 0.7, 1.4);
  }, hitT);
}

const yawTo = (from, to) => Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;

const LAST = 200, COOL = 6;                            // (ticks: how long it lasts; between two blinks)
const active = new Map();                               // (player id -> { left: ticks still to go })
const DAZE = 30;                                        // (ticks: the foe it lands behind is stunned this long)
/** Is the Vermilion Bird burning on this player? While it does their blows come in a quick flurry (attack.js). */
export const blazing = id => active.has(id);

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
  const run = { left: LAST }; active.set(id, run);
  let tick = 0, was = false, ready = 0, k = 0;
  const free = (dim, p) => { try { const a = dim.getBlock(p), b = dim.getBlock({ x: p.x, y: p.y + 1, z: p.z }); return (!a || a.isAir || a.isLiquid) && (!b || b.isAir || b.isLiquid); } catch { return true; } };
  const step = () => {
    if (run.left-- <= 0 || !live()) { active.delete(id); if (alive(player)) { sfx(player, "bw.el_burning", 0.6, 0.8); finale(player, help, base); } return; }
    const dim = player.dimension, at = { ...player.location };
    if (tick % 8 === 0) flames(dim, add(at, V(-0.25, 0.1, -0.25)), V(0.5, 0, 0), V(0, 0.2, 0.5), 2, { size: 0.08, life: 0.35, v: V(0, 1, 0), j: 0.2 });   // (it burns on them while it lasts)
    let jumping = false;
    try { jumping = !!player.isJumping; } catch { /* */ }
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
      try { player.teleport(to, { keepVelocity: false, rotation: { x: 0, y: yaw } }); } catch { /* blocked */ }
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
