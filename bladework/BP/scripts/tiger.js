// The White Tiger's claw: one swipe of a great paw. Three claw marks are torn through the air in front of the
// player, side by side as one paw makes them. They come in from the left, bending round toward the player as the
// paw drags through. They hang a moment, glowing, then crack and shatter from where they began.
// The model (bw:tiger_claw, tools/tigerclaw.py) draws the marks; this script follows the same timings, tick by tick.
// It strikes what the claws pass through and throws the pieces (bw:tiger_*, tools/tigerstyle.py) only where the
// claws are: a flash at each claw's tip, sparks and wind behind it, steel shards as it shatters.
import { MolangVariableMap, system } from "@minecraft/server";
import { CLAW, PIECES } from "./tiger_data.js";
import { alive, facing, rightOf, sfx, shake, hurl } from "./util.js";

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
export function tigerClaw(player, help = null, dist = 3) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), yaw = player.getRotation().y;
  const o = { x: player.location.x + f.x * dist, y: player.location.y + 1.3, z: player.location.z + f.z * dist };
  // (local right, up, forward) to the world, as points and as directions
  const W = (x, y, z) => ({ x: o.x + r.x * x + f.x * z, y: o.y + y, z: o.z + r.z * x + f.z * z });
  const D = (x, y, z) => ({ x: r.x * x + f.x * z, y, z: r.z * x + f.z * z });
  let e = null;
  try { e = dim.spawnEntity("bw:tiger_claw", o); e.teleport(o, { rotation: { x: 0, y: yaw } }); e.setProperty("bw:yaw", yaw); } catch { e = null; }
  sfx(player, "bw.swing_heavy", 1, 0.65); sfx(player, "bw.el_swish", 1, 0.75);
  const foes = help ? help.near(W(0, -0.4, -0.3), 4.5) : [], struck = new Set();
  const ground = { x: o.x, y: player.location.y + 0.05, z: o.z };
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
            if (j === 1) piece(dim, "gust", W(p[0] - p[3] * 0.8, p[1] + 0.25, p[2] - p[5] * 0.8), run, rnd(8, 11), 1.7, 0.25);
          }
          // whatever the claw tears through is struck, once, and flung the way the paw drags
          for (const foe of foes) {
            if (struck.has(foe.id) || !alive(foe)) continue;
            const fl = foe.location, dy = fl.y + 0.9 - at.y;
            if (Math.hypot(fl.x - at.x, fl.z - at.z) > 1.1 || dy < -1.6 || dy > 1.4) continue;
            struck.add(foe.id);
            help.deal(foe, DAMAGE);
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
        piece(dim, "ring", ground, { x: 0, y: 1, z: 0 }, 0, 4.5, 0.45);
        for (let q = 0; q < 5; q++) { const a = q / 5 * Math.PI * 2 + rnd(0, 1); piece(dim, "dust", ground, { x: Math.cos(a), y: 0.2, z: Math.sin(a) }, rnd(2, 3.5), rnd(0.6, 0.9), 0.55); }
        sfx(player, "bw.clash", 0.7, 0.55);
        if (alive(player)) shake(player, 0.3, 0.2);
      }
      if (tick === Math.round(NAMES.reduce((a, n) => Math.min(a, CLAW[n][0][7]), 9) * 20)) sfx(player, "bw.el_shatter", 0.8, 1.3);
    } catch { /* keep going */ }
    if (++tick <= Math.ceil(LAST * 20) + 2) system.runTimeout(step, 1);
  };
  step();
  return e;
}
