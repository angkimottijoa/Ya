// The White Tiger's claw: one swipe of a great paw. Three claw marks are torn through the air in front of the
// player, side by side as one paw makes them. They come in from the left, bending round toward the player as the
// paw drags through. They hang a moment, glowing, then crack and shatter from where they began.
// The model (bw:tiger_claw, tools/tigerclaw.py) draws the marks; this script follows the same timings, tick by tick.
// It strikes what the claws pass through and throws the pieces (bw:tiger_*, tools/tigerstyle.py) only where the
// claws are: a flash at each claw's tip, sparks and wind behind it, steel shards as it shatters.
import { MolangVariableMap, system } from "@minecraft/server";
import { CLAW, PIECES } from "./tiger_data.js";
import { alive, facing, rightOf, flat, sfx, shake, hurl, knock, after, starburst, clash } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const pick = n => `bw:tiger_${n}${Math.floor(Math.random() * (PIECES[n] ?? 1))}`;
const NAMES = Object.keys(CLAW);
const LAST = Math.max(...NAMES.map(n => CLAW[n][CLAW[n].length - 1][7]));     // (when the last of it has shattered, s)
const DAMAGE = 9;

/** One piece thrown from `at` along `dir` at `speed` blocks/s, `size` blocks across, for `life` seconds. */
function piece(dim, name, at, dir, speed, size, life) {
  const v = new MolangVariableMap();
  const n = Math.hypot(dir.x, dir.y, dir.z) || 1;
  v.setFloat("dx", dir.x / n); v.setFloat("dy", dir.y / n); v.setFloat("dz", dir.z / n);
  v.setFloat("speed", speed); v.setFloat("size", size); v.setFloat("life", life);
  try { dim.spawnParticle(pick(name), at, v); } catch { /* unloaded, or an older pack */ }
}

/** The sample of claw `pts` reached by time t (column 6: when the swipe reaches it; 7: when it shatters there). */
function reached(pts, t, col) {
  let k = -1; while (k < pts.length - 1 && pts[k + 1][col] <= t) k++;
  return k;
}

/**
 * One swipe, `dist` blocks in front of the player at chest height. `help` (from attack.js) lets it strike:
 * { deal(entity, amount), near(location, radius) }. Without it, the swipe is only drawn.
 * Runs on its own for about a second. Returns the claw entity, or null.
 */
export function tigerClaw(player, help = null, dist = 3, opt = {}) {
  const dim = player.dimension;
  // facing: the player's, or one given (o.face: a flat unit vector); the swipe stands `dist` ahead of `o.base` (the player)
  const f = opt.face ?? facing(player), r = rightOf(f), yaw = Math.atan2(-f.x, f.z) * 180 / Math.PI;
  const base = opt.base ?? player.location, size = opt.size ?? 1, roll = opt.roll ?? 0;
  const o = { x: base.x + f.x * dist, y: base.y + (opt.y ?? 1.3), z: base.z + f.z * dist };
  // (local right, up, forward) to the world, as points and as directions: grown by `size`, tilted by `roll` degrees
  // about the line of sight (counter-clockwise as the player sees it: 90 turns the left-to-right rake into a downward one)
  const cr = Math.cos(roll * Math.PI / 180), sr = Math.sin(roll * Math.PI / 180);
  const W = (x, y, z) => { const a = (x * cr - y * sr) * size, b = (x * sr + y * cr) * size, c = z * size; return { x: o.x + r.x * a + f.x * c, y: o.y + b, z: o.z + r.z * a + f.z * c }; };
  const D = (x, y, z) => { const a = x * cr - y * sr, b = x * sr + y * cr; return { x: r.x * a + f.x * z, y: b, z: r.z * a + f.z * z }; };
  let e = null;
  try {
    e = dim.spawnEntity("bw:tiger_claw", o); e.teleport(o, { rotation: { x: 0, y: yaw } }); e.setProperty("bw:yaw", yaw);
    if (roll) e.setProperty("bw:roll", Math.max(-360, Math.min(360, roll)));
    if (size !== 1) e.setProperty("bw:size", Math.max(0.1, Math.min(6, size)));
  } catch { e = null; }
  if (!opt.quiet) { sfx(player, "bw.swing_heavy", 1, 0.65 / Math.sqrt(size)); sfx(player, "bw.el_swish", 1, 0.75); }
  const DMG = opt.dmg ?? DAMAGE;
  const foes = help ? help.near(W(0, -0.4, -0.3), 4.5 * size) : [], struck = new Set();
  const ground = { x: o.x, y: base.y + 0.05, z: o.z };
  const done = NAMES.map(() => -1), broke = NAMES.map(() => -1);
  let tick = 0;
  const step = () => {
    const t = tick / 20;
    try {
      NAMES.forEach((name, j) => {
        const pts = CLAW[name];
        // the swipe: each sample the claw has newly reached this tick
        const k = reached(pts, t, 6);
        for (let q = done[j] + 1; q <= k; q++) {
          const p = pts[q], at = W(p[0], p[1], p[2]), run = D(p[3], p[4], p[5]);
          if (q === k) {
            piece(dim, "glint", at, { x: 0, y: 1, z: 0 }, 0, 0.6, 0.14);                                     // (the claw's tip, flashing as it tears)
            piece(dim, "spark", at, { x: run.x + rnd(-0.3, 0.3), y: run.y + rnd(0, 0.4), z: run.z + rnd(-0.3, 0.3) }, rnd(6, 9), rnd(0.25, 0.35), rnd(0.18, 0.3));
            if (j === 1) piece(dim, "gust", W(p[0] - p[3] * 0.8, p[1] + 0.25, p[2] - p[5] * 0.8), run, rnd(8, 11), 1.7 * size, 0.25);
          }
          // whatever the claw tears through is struck, once, and flung the way the paw drags
          for (const foe of foes) {
            if (struck.has(foe.id) || !alive(foe)) continue;
            const fl = foe.location, dy = fl.y + 0.9 - at.y;
            if (Math.hypot(fl.x - at.x, fl.z - at.z) > 1.1 * Math.max(1, size * 0.8) || dy < -1.6 * size || dy > 1.4 * size) continue;
            struck.add(foe.id);
            help.deal(foe, DMG);
            try { hurl(foe, { x: run.x * 0.7 + f.x * 0.5, z: run.z * 0.7 + f.z * 0.5 }, 1.1, 0.3); } catch { /* gone */ }
            const hit = { x: fl.x, y: fl.y + 1, z: fl.z };
            for (let n = 0; n < 4; n++) piece(dim, "spark", hit, { x: run.x + rnd(-0.6, 0.6), y: rnd(-0.1, 0.7), z: run.z + rnd(-0.6, 0.6) }, rnd(5, 8), 0.3, 0.25);
            piece(dim, "glint", hit, { x: 0, y: 1, z: 0 }, 0, 0.9, 0.18);
            sfx(foe, "bw.hit", 1, 0.8);
          }
        }
        done[j] = Math.max(done[j], k);
        // while it hangs open: now and then a thin wisp of the tiger's spirit lifts off it
        if (t > 0.15 && t < pts[0][7] && (tick + j) % 4 === 0) {
          const p = pts[2 + Math.floor(Math.random() * (pts.length - 5))];
          piece(dim, "wisp", W(p[0], p[1] + 0.1, p[2]), { x: rnd(-0.15, 0.15), y: 1, z: rnd(-0.15, 0.15) }, rnd(0.5, 0.9), rnd(0.35, 0.5), 0.5);
        }
        // shattering from where it began: steel shards drop from where the break has reached, a glint here and there
        const b = reached(pts, t, 7);
        for (let q = broke[j] + 1; q <= b; q++) {
          const p = pts[q];
          for (let n = 0; n < 2; n++) piece(dim, "shard", W(p[0] + rnd(-0.1, 0.1), p[1] + rnd(-0.12, 0.12), p[2]), { x: rnd(-1, 1), y: rnd(-0.2, 0.8), z: rnd(-1, 1) }, rnd(1.5, 3.5), rnd(0.14, 0.24), rnd(0.5, 0.8));
          if (q % 3 === 0) piece(dim, "glint", W(p[0], p[1], p[2]), { x: 0, y: 1, z: 0 }, 0, 0.45, 0.15);
        }
        broke[j] = Math.max(broke[j], b);
      });
      if (tick === 2) {
        // the blow lands: the ring of it over the ground beneath, a little grit, the clash of it
        piece(dim, "ring", ground, { x: 0, y: 1, z: 0 }, 0, 4.5 * size, 0.45);
        for (let q = 0; q < 5; q++) { const a = q / 5 * Math.PI * 2 + rnd(0, 1); piece(dim, "dust", ground, { x: Math.cos(a), y: 0.2, z: Math.sin(a) }, rnd(2, 3.5), rnd(0.6, 0.9), 0.55); }
        sfx(player, "bw.clash", 0.7, 0.55);
        if (alive(player) && !opt.quiet) shake(player, Math.min(1, 0.3 * size), 0.2);
      }
      if (tick === Math.round(NAMES.reduce((a, n) => Math.min(a, CLAW[n][0][7]), 9) * 20)) sfx(player, "bw.el_shatter", 0.8, 1.3);
    } catch { /* keep going */ }
    if (++tick <= Math.ceil(LAST * 20) + 2) system.runTimeout(step, 1);
  };
  step();
  return e;
}

/** The ground ring, grit and a flash where something lands hard. */
function slam(dim, at, size) {
  const g = { x: at.x, y: at.y + 0.05, z: at.z };
  piece(dim, "ring", g, { x: 0, y: 1, z: 0 }, 0, 4.5 * size, 0.5);
  piece(dim, "ring", g, { x: 0, y: 1, z: 0 }, 0, 2.6 * size, 0.35);
  for (let q = 0; q < 8; q++) { const a = q / 8 * Math.PI * 2 + rnd(0, 0.6); piece(dim, "dust", g, { x: Math.cos(a), y: 0.25, z: Math.sin(a) }, rnd(3, 5), rnd(0.8, 1.2) * size, 0.6); }
  starburst(dim, { x: at.x, y: at.y + 0.6, z: at.z }, 2.4 * size, [1, 0.95, 0.85]);
}
const away = (a, b) => flat({ x: b.x - a.x, z: b.z - a.z });

/**
 * ③ 습격 (Ambush): the leap and the slam are the move itself (axe.skill: lunge up, a quake at tick 13). On landing,
 * the wielder vanishes and comes out behind the nearest foes one after another, raking each with a claw, and at the
 * end every one of them marked bursts. `base`: the weapon's power.
 */
export function ambush(player, help, base) {
  const dim = player.dimension, LAND = 13, marked = [];
  after(LAND, () => {
    if (!alive(player)) return;
    slam(dim, player.location, 1.1); sfx(player, "bw.clash", 1, 0.5); shake(player, 0.5, 0.3);
    const home = { ...player.location };
    const foes = help.near(home, 12).filter(alive)
      .sort((a, b) => Math.hypot(a.location.x - home.x, a.location.z - home.z) - Math.hypot(b.location.x - home.x, b.location.z - home.z)).slice(0, 4);
    foes.forEach((e, i) => after(4 + i * 5, () => {
      if (!alive(player) || !alive(e)) return;
      const to = away(player.location, e.location) ?? facing(player);
      const back = { x: e.location.x + to.x * 1.6, y: e.location.y, z: e.location.z + to.z * 1.6 };
      const face = { x: -to.x, z: -to.z }, yaw = Math.atan2(-face.x, face.z) * 180 / Math.PI;
      // gone in a flash, out of a flash behind it, facing its back
      starburst(dim, { x: player.location.x, y: player.location.y + 1, z: player.location.z }, 1.6, [1, 0.95, 0.85]);
      try { player.teleport(back, { rotation: { x: 10, y: yaw } }); } catch { /* blocked */ }
      starburst(dim, { x: back.x, y: back.y + 1, z: back.z }, 1.8, [1, 0.95, 0.85]);
      const roll = (i % 2 ? 1 : -1) * rnd(40, 70);
      tigerClaw(player, null, 1.2, { base: back, face, roll, size: 1.35, quiet: i > 0 });
      sfx(player, "bw.swing_heavy", 1, 0.7);
      help.deal(e, base * 1.5); marked.push(e);
      try { hurl(e, face, 0.6, 0.25); } catch { /* gone */ }
    }));
    // then every marked foe bursts, one on the heels of the last
    after(4 + foes.length * 5 + 6, () => marked.forEach((e, i) => after(1 + i * 2, () => {
      if (!alive(e)) return;
      const at = { x: e.location.x, y: e.location.y + 1, z: e.location.z };
      clash(dim, at, [1, 0.95, 0.8]); starburst(dim, at, 3, [1, 0.9, 0.7]);
      slam(dim, e.location, 0.7);
      help.deal(e, base * 2);
      try { hurl(e, { x: 0, z: 0 }, 0, 0.7); } catch { /* gone */ }
      sfx(e, "bw.clash", 1, 0.6 + i * 0.05);
    })));
  });
}

/**
 * ④ 천붕 (Heaven's Fall): the wielder and every foe near are flung high; the White Tiger comes down out of the sky at
 * the upper right, giant, in its pounce, and rakes them with one enormous claw; then the wielder falls with the axe
 * and the ground breaks under it.
 */
export function apex(player, help, base) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), o = { ...player.location };
  // t0: the blow that launches it all
  slam(dim, o, 1.3); sfx(player, "bw.clash", 1, 0.45); shake(player, 0.6, 0.35);
  const foes = help.near(o, 7).filter(alive);
  for (const e of foes) { help.deal(e, base * 0.8); try { hurl(e, { x: 0, z: 0 }, 0, 1.25); } catch { /* gone */ } }
  knock(player, f, 0.15, 1.25);
  // the target the tiger falls on: the nearest foe, or a point ahead
  const tgt = () => { const e = foes.find(alive); return e ? { ...e.location } : { x: o.x + f.x * 4, y: o.y + 4, z: o.z + f.z * 4 }; };
  let tiger = null;
  after(8, () => {
    if (!alive(player)) return;
    const from = { x: o.x + r.x * 9 - f.x * 3, y: o.y + 13, z: o.z + r.z * 9 - f.z * 3 };
    try {
      tiger = dim.spawnEntity("bw:white_tiger", from);
      tiger.setProperty("bw:size", 3); tiger.setProperty("bw:pose", 1);
    } catch { tiger = null; }
    sfx(player, "bw.el_swish", 1, 0.5); sfx(player, "bw.clash", 0.6, 0.4);
    const FLY = 10;
    for (let k = 1; k <= FLY; k++) after(k, () => {
      if (!tiger) return;
      const to = tgt(), q = k / FLY, e2 = 1 - (1 - q) * (1 - q);
      const at = { x: from.x + (to.x - from.x) * e2, y: from.y + (to.y + 1.5 - from.y) * e2, z: from.z + (to.z - from.z) * e2 };
      const d = away(from, to) ?? f, yaw = Math.atan2(-d.x, d.z) * 180 / Math.PI;
      try { tiger.teleport(at, { rotation: { x: 0, y: yaw } }); } catch { /* gone */ }
      if (k % 2 === 0) piece(dim, "gust", at, { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z }, 10, 3, 0.3);
      if (k === FLY) {
        // the great claw: one paw raked down through all of them
        const face = d, base2 = { x: to.x - face.x * 2, y: to.y - 0.6, z: to.z - face.z * 2 };
        tigerClaw(player, null, 2, { base: base2, face, roll: -35, size: 2.6, y: 1.6 });
        clash(dim, { x: to.x, y: to.y + 1, z: to.z }); shake(player, 0.9, 0.4);
        for (const e of help.near(to, 4.5)) { help.deal(e, base * 3); try { hurl(e, face, 1.2, 0.4); } catch { /* gone */ } }
      }
    });
  });
  // t24: the wielder falls with the axe; the ground breaks
  after(24, () => { if (alive(player)) knock(player, f, 0.25, -3); });
  let landed = false;
  for (let k = 25; k <= 45; k++) after(k, () => {
    if (landed || !alive(player)) return;
    let ground = false; try { ground = player.isOnGround; } catch { /* */ }
    if (!ground && k < 45) return;
    landed = true;
    const at = { ...player.location };
    tigerClaw(player, null, 1.6, { roll: 90, size: 2.2, y: 1.6 });
    slam(dim, at, 1.6); clash(dim, { x: at.x, y: at.y + 0.5, z: at.z });
    sfx(player, "bw.clash", 1, 0.35); shake(player, 1, 0.5);
    for (const e of help.near(at, 5)) { help.deal(e, base * 2); try { hurl(e, away(at, e.location) ?? f, 1.4, 0.6); } catch { /* gone */ } }
  });
  after(34, () => { try { tiger?.triggerEvent("bw:despawn"); } catch { /* */ } try { tiger?.remove(); } catch { /* */ } });
}
