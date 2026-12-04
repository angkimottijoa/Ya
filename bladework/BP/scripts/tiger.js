// The White Tiger's claw marks: three tears raked through the air in front of the player (bw:tiger_claw, built by
// tools/tigerclaw.py), and everything thrown off them while they bite, open, close and are wiped away (the bw:tiger_*
// pieces, tools/tigerstyle.py). Each tick the script follows the rake's head along each claw, as the model does.
import { MolangVariableMap, system } from "@minecraft/server";
import { CLAW, PIECES } from "./tiger_data.js";
import { alive, facing, rightOf, sfx, shake } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const pick = n => `bw:tiger_${n}${Math.floor(Math.random() * (PIECES[n] ?? 1))}`;

/** One piece thrown from `at` along `dir` at `speed` blocks/s, `size` blocks across, for `life` seconds. */
function piece(dim, name, at, dir, speed, size, life) {
  const v = new MolangVariableMap();
  const n = Math.hypot(dir.x, dir.y, dir.z) || 1;
  v.setFloat("dx", dir.x / n); v.setFloat("dy", dir.y / n); v.setFloat("dz", dir.z / n);
  v.setFloat("speed", speed); v.setFloat("size", size); v.setFloat("life", life);
  try { dim.spawnParticle(pick(name), at, v); } catch { /* unloaded, or an older pack */ }
}

/**
 * The claw marks, `dist` blocks in front of the player at chest height. Returns the entity (or null).
 * Runs on its own for about 1.2 s; nothing it does depends on the player staying put after the strike.
 */
export function tigerClaw(player, dist = 3) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), yaw = player.getRotation().y;
  const o = { x: player.location.x + f.x * dist, y: player.location.y + 1.3, z: player.location.z + f.z * dist };
  // (local right, up, forward) to the world
  const W = (x, y, z) => ({ x: o.x + r.x * x + f.x * z, y: o.y + y, z: o.z + r.z * x + f.z * z });
  const D = (x, y, z) => ({ x: r.x * x + f.x * z, y, z: r.z * x + f.z * z });
  let e = null;
  try { e = dim.spawnEntity("bw:tiger_claw", o); e.teleport(o, { rotation: { x: 0, y: yaw } }); e.setProperty("bw:yaw", yaw); } catch { e = null; }
  sfx(player, "bw.swing_heavy", 1, 0.7); sfx(player, "bw.el_swish", 1, 0.8);
  // where the rake's head is on each claw at time t (s), and where along it the wipe has reached
  const at = (pts, t, col) => {
    let k = 0; while (k < pts.length - 1 && pts[k + 1][col] <= t) k++;
    return k;
  };
  const center = W(0, 0, 0), ground = { x: center.x, y: player.location.y + 0.05, z: center.z };
  let tick = 0;
  const job = system.runInterval(() => {
    const t = tick / 20;
    try {
      for (const name in CLAW) {
        const pts = CLAW[name], k = at(pts, t, 6), p = pts[k], head = W(p[0], p[1], p[2]), run = D(p[3], p[4], p[5]);
        const raking = t >= pts[0][6] && t <= pts[pts.length - 1][6] + 0.06;
        if (raking) {
          // sparks struck off the head, flung on the way it runs and out to either side; glints and splinters of steel
          for (let q = 0; q < 3; q++) piece(dim, "spark", head, { x: run.x + rnd(-0.5, 0.5), y: run.y + rnd(-0.2, 0.7), z: run.z + rnd(-0.5, 0.5) }, rnd(6, 12), rnd(0.35, 0.6), rnd(0.2, 0.4));
          piece(dim, "glint", head, { x: 0, y: 1, z: 0 }, 0.1, rnd(0.4, 0.7), 0.2);
          piece(dim, "shard", head, { x: run.x * 0.6 + rnd(-0.6, 0.6), y: rnd(0.2, 1), z: run.z * 0.6 + rnd(-0.6, 0.6) }, rnd(3, 6), rnd(0.18, 0.3), rnd(0.5, 0.8));
          if (tick % 2 === 0) piece(dim, "gust", W(p[0] - p[3] * 0.6, p[1] + rnd(-0.3, 0.3), p[2] - p[5] * 0.6), run, rnd(7, 11), rnd(1.4, 2.1), 0.3);
        }
        // while it stands open: wisps of the tiger's spirit rising off it, fur torn loose, its stripes flung off
        const open = t > 0.12 && t < pts[0][7] + 0.25;
        if (open) {
          const s = pts[Math.floor(Math.random() * pts.length)], ss = W(s[0], s[1] + rnd(-0.1, 0.1), s[2]);
          if (t > s[6] && t < s[7]) {
            if (tick % 2 === 0) piece(dim, "wisp", ss, { x: rnd(-0.2, 0.2), y: 1, z: rnd(-0.2, 0.2) }, rnd(0.6, 1.4), rnd(0.5, 0.9), rnd(0.6, 0.9));
            if (Math.random() < 0.5) piece(dim, "fur", ss, { x: rnd(-1, 1), y: rnd(0, 1), z: rnd(-1, 1) }, rnd(1, 2.5), rnd(0.25, 0.4), rnd(0.8, 1.2));
            if (Math.random() < 0.35) piece(dim, "rake", W(s[0] + rnd(-0.8, 0.8), s[1] + rnd(-0.6, 0.6), s[2] + rnd(-0.5, 0.5)), { x: 0, y: 1, z: 0 }, 0.2, rnd(0.4, 0.7), 0.3);
          }
        }
        // as it is wiped away, the white wind takes what is left of it
        const w = at(pts, t, 7), wp = pts[w];
        if (t > pts[0][7] && t < pts[pts.length - 1][7] + 0.05) {
          const ws = W(wp[0], wp[1], wp[2]);
          piece(dim, "gust", ws, D(wp[3], wp[4] + 0.15, wp[5]), rnd(5, 8), rnd(1.2, 1.8), 0.35);
          if (tick % 2 === 0) piece(dim, "wisp", ws, { x: rnd(-0.3, 0.3), y: 1, z: rnd(-0.3, 0.3) }, rnd(0.8, 1.5), rnd(0.4, 0.7), 0.6);
        }
      }
      if (tick === 2) {
        // the bite: a fang-flash at the heart of it, the ring of the roar over the ground, grit thrown up below
        piece(dim, "fang", center, { x: 0, y: 1, z: 0 }, 0, 2.6, 0.3);
        piece(dim, "ring", ground, { x: 0, y: 1, z: 0 }, 0, 6, 0.55);
        piece(dim, "ring", center, { x: 0, y: 1, z: 0 }, 0, 3.5, 0.4);
        for (let q = 0; q < 8; q++) { const a = q / 8 * Math.PI * 2; piece(dim, "dust", ground, { x: Math.cos(a), y: rnd(0.1, 0.4), z: Math.sin(a) }, rnd(2, 4), rnd(0.9, 1.4), rnd(0.6, 0.9)); }
        for (let q = 0; q < 6; q++) piece(dim, "stripe", W(rnd(-1.4, 1.4), rnd(-0.7, 0.7), rnd(-1, 0.6)), D(rnd(0.2, 1), rnd(-0.3, 0.6), rnd(-1, -0.2)), rnd(4, 8), rnd(0.6, 0.9), rnd(0.4, 0.6));
        for (let q = 0; q < 10; q++) piece(dim, "shard", center, { x: rnd(-1, 1), y: rnd(-0.2, 1), z: rnd(-1, 1) }, rnd(5, 9), rnd(0.2, 0.35), rnd(0.5, 0.9));
        for (let q = 0; q < 4; q++) piece(dim, "glint", W(rnd(-1.6, 1.6), rnd(-0.8, 0.8), rnd(-1.2, 0.8)), { x: 0, y: 1, z: 0 }, 0, rnd(0.5, 0.9), 0.22);
        sfx(player, "bw.clash", 0.8, 0.6); sfx(player, "bw.el_roar", 0.7, 1.2);
        if (alive(player)) shake(player, 0.35, 0.25);
      }
    } catch { /* keep going */ }
    if (++tick > 26) system.clearRun(job);
  }, 1);
  return e;
}
