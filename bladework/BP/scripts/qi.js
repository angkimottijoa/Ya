// Sword qi (검기): each qi sword's cuts are drawn as the picture of its own qi (bw:qi_<name><variant>, painted by
// tools/qi_*.py, docs/sword_qi_design.md) laid along the way the blade travels - and each qi moves in its own way:
// it stays, flies, comes back, bursts late, echoes, falls from above, runs along the ground, scatters, rings out.
// What it strikes beyond the blade's own blow, it strikes here (help.deal: the same damage path as every element).
import { MolangVariableMap } from "@minecraft/server";
import { QI } from "./qi_data.js";
import { alive, facing, rightOf, after, sfx } from "./util.js";

// lookat_direction lays the picture's +y on the camera's side of its +x: travelling left, it would be upside down. FLIP 1 turns
// those over (bw:qi_<name><v>f, the picture flipped top to bottom); -1 if the game proves the other way round (untested).
const FLIP = 1;
const rnd = (a, b) => a + Math.random() * (b - a);
const unit = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });

/** One picture of `name` (variant `v`) centred on `at`, lying along `dir`, `len` blocks long; moving along `move` at `speed`, with `acc`. */
export function picture(dim, name, v, at, dir, len, { move = null, speed = 0, acc = null, life = null, bare = false, flip = false } = {}) {
  const q = QI[name]; if (!q) return;
  const m = new MolangVariableMap(), d = unit(dir), mv = move ? unit(move) : d, set = (k, x) => m.setFloat(`variable.${k}`, x);
  set("dx", d.x); set("dy", d.y); set("dz", d.z);
  set("mx", mv.x); set("my", mv.y); set("mz", mv.z);
  set("speed", speed); set("size", len); set("life", life ?? q.life);
  set("ax", acc?.x ?? 0); set("ay", acc?.y ?? 0); set("az", acc?.z ?? 0);
  try { dim.spawnParticle(`bw:qi_${name}${Math.min(v, q.v - 1)}${flip && q.face === "along" ? "f" : ""}`, at, m); } catch { /* unloaded, or an older pack */ }
  if (!bare && q.pieces) companions(dim, name, at, d, len, move && speed ? { v: mv, speed, acc } : null, Math.min(v, q.v - 1));
}

/**
 * The qi's companions (tools/qiart.py piece()): small pictures thrown off it - embers, drops, petals, shards - each
 * from where on the cut its kind belongs, as the edge passes there, and on the way its kind would go.
 * A moving picture carries them with it: each is put where the picture has got to when it comes off.
 */
function companions(dim, name, at, d, len, motion, v = 0) {
  const q = QI[name], L = len / (q.len || 1);
  let up = { x: -d.x * d.y, y: 1 - d.y * d.y, z: -d.z * d.y };            // the cut's face: world up, made square to it
  if (Math.hypot(up.x, up.y, up.z) < 0.2) up = { x: -d.z, y: 0, z: d.x };
  up = unit(up);
  for (const pc of q.pieces) {
    if (pc.only && !pc.only.includes(v)) continue;                     // (only its burst, say)
    const n = Math.floor(pc.count * pc.chance + Math.random());
    for (let i = 0; i < n; i++) {
      const u = pc.at === "tip" ? rnd(0.9, 1) : pc.at === "start" ? rnd(0, 0.1) : pc.at === "centre" ? rnd(0.4, 0.6) : pc.at === "trail" ? rnd(0.3, 0.7) : Math.random();
      const t = Math.max(0, Math.round(pc.delay + u * pc.stagger));
      const side = Math.random() < 0.6 ? 1 : -1;
      let b = pc.dir === "up" ? { x: 0, y: 1, z: 0 } : pc.dir === "down" ? { x: 0, y: -1, z: 0 } : pc.dir === "fwd" ? d : pc.dir === "back" ? add({ x: 0, y: 0, z: 0 }, d, -1)
        : pc.dir === "random" ? unit({ x: rnd(-1, 1), y: rnd(-1, 1), z: rnd(-1, 1) }) : add({ x: 0, y: 0, z: 0 }, up, pc.dir === "in" ? -side : side);
      const j = pc.spread;
      b = unit({ x: b.x + rnd(-j, j), y: b.y + rnd(-j, j), z: b.z + rnd(-j, j) });
      after(t, () => {
        let p = add(at, d, (u - 0.5) * len);
        if (pc.at === "trail") p = add(p, d, -0.3 * L);
        const sp = rnd(pc.speed[0], pc.speed[1]), lf = rnd(pc.life[0], pc.life[1]);
        if (pc.dir === "in") p = add(p, up, side * sp * lf * 0.55);       // (from off its face, pulled into it)
        if (motion) { const s = t / 20; p = add(add(p, motion.v, motion.speed * s), motion.acc ?? { x: 0, y: 0, z: 0 }, 0.5 * s * s); }
        const m = new MolangVariableMap(), set = (k, x) => m.setFloat(`variable.${k}`, x);
        set("dx", b.x); set("dy", b.y); set("dz", b.z);
        set("speed", sp); set("size", rnd(pc.size[0], pc.size[1]) * Math.min(1.6, Math.max(0.6, L))); set("life", lf);
        try { dim.spawnParticle(`bw:qp_${name}_${pc.p}${Math.floor(Math.random() * pc.V)}`, p, m); } catch { /* unloaded, or an older pack */ }
      });
    }
  }
}

// ---------------------------------------------------------------- where a cut lies (from the move's strokes)
const rot = (v, k, deg) => {           // Rodrigues: turn v about unit axis k
  const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a), d = v[0] * k[0] + v[1] * k[1] + v[2] * k[2];
  const x = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]];
  return [v[0] * c + x[0] * s + k[0] * d * (1 - c), v[1] * c + x[1] * s + k[1] * d * (1 - c), v[2] * c + x[2] * s + k[2] * d * (1 - c)];
};
const nrm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); };

/**
 * A cut in the player's own frame (x right, y up, z forward), from a move's stroke (attack.js vfx: an arc or a line), or
 * from a blow with no stroke (its `side`: -1 right to left, 1 left to right, else straight down).
 * Returns { c: centre, d: direction of travel, scale } in local coordinates.
 */
export function cutOf(s) {
  if (s?.n) {
    const k = nrm(s.n), f0 = nrm(s.from), d0 = f0[0] * k[0] + f0[1] * k[1] + f0[2] * k[2];
    const st = nrm([f0[0] - k[0] * d0, f0[1] - k[1] * d0, f0[2] - k[2] * d0]), sw = Math.min(s.s ?? 200, 200);
    const en = rot(st, k, sw), mid = rot(st, k, sw / 2), r = s.r;
    return { c: [s.c[0] + mid[0] * r * 0.8, s.c[1] + mid[1] * r * 0.8, s.c[2] + mid[2] * r * 0.8], d: nrm([en[0] - st[0], en[1] - st[1], en[2] - st[2]]), scale: r / 2.9 };
  }
  if (s?.a) return { c: [(s.a[0] + s.b[0]) / 2, (s.a[1] + s.b[1]) / 2, (s.a[2] + s.b[2]) / 2], d: nrm([s.b[0] - s.a[0], s.b[1] - s.a[1], s.b[2] - s.a[2]]), scale: 1 };
  const side = s?.side ?? 0;
  if (side) return { c: [0, 1.25, 2.2], d: nrm([side, -0.25, 0]), scale: 1 };
  return { c: [0.15, 1.3, 2.0], d: [0, -1, 0.15], scale: 1 };
}

/**
 * Lay the qi of sword `w` for one cut. `s`: the stroke (or a blow, see cutOf); `cur`: the running move; `help`:
 * { deal(e, amount), near(at, r) }. Each qi's behaviour (QI[name].beh, from its painter's table) decides the rest.
 */
export function qiCut(player, cur, s, help, name = cur.w.qi, depth = 0) {
  const q = QI[name]; if (!q || !alive(player)) return;
  const b = q.beh, step = (cur.step ?? 0) + 1;
  const plain = b.every && !b.every.includes(step) && !cur.isSkill;       // (its behaviour only on those blows of the chain: the rest just lie along the cut)
  if (plain && depth > 0) return;                                          // (a paired qi with its own blows: on the others, none of it)
  const dim = player.dimension, f = facing(player), r = rightOf(f), o = player.location;
  const W = p => ({ x: o.x + r.x * p[0] + f.x * p[2], y: o.y + p[1], z: o.z + r.z * p[0] + f.z * p[2] });
  const pic = (n, v, at_, d_, ln, o = {}) => picture(dim, n, v, at_, d_, ln, { ...o, flip: FLIP * (d_.x * r.x + d_.z * r.z) < -0.05 });   // (a cut going right to left: its picture turned over, so its top stays up)
  const D = p => unit({ x: r.x * p[0] + f.x * p[2], y: p[1], z: r.z * p[0] + f.z * p[2] });
  const cut = cutOf(s), big = cur.isSkill || cur.move?.heavy ? 1.15 : 1;
  const len = q.len * Math.min(1.5, Math.max(0.75, cut.scale)) * big, at = W(cut.c), dir = D(cut.d);
  const dmg = (cur.w.dmg ?? 7) * (cur.isSkill ? 1 : 0.6);
  const fwd = { x: f.x, y: 0, z: f.z };
  const strikeNear = (p, rad, k = 1, hit = null) => {
    for (const e of help.near(p, rad)) {
      if (hit) { if (hit.has(e.id)) continue; hit.add(e.id); }
      help.deal(e, dmg * k);
    }
  };
  const v0 = Math.floor(Math.random() * Math.max(1, b.b === "delay" ? 1 : q.v));
  switch (plain ? "stay" : b.b) {
    case "fly": case "boomerang": {
      const sp = b.speed ?? 12, range = b.range ?? 10;
      if (b.b === "fly") {
        const life = Math.min(q.life, range / sp + 0.15);
        pic(name, v0, at, dir, len, { move: fwd, speed: sp, life });
        const hit = new Set(); let pierced = 0;
        for (let k = 1; k <= Math.ceil(life * 20); k++) after(k, () => {
          if (pierced > (b.pierce ?? 1)) return;
          const p = add(at, fwd, sp * k / 20);
          for (const e of help.near(p, len * 0.45)) { if (hit.has(e.id)) continue; hit.add(e.id); pierced++; help.deal(e, dmg); }
        });
      } else {
        const a = sp * sp / (2 * range), T = 2 * sp / a;           // out to `range`, and back again
        pic(name, v0, at, dir, len, { move: fwd, speed: sp, acc: add({ x: 0, y: 0, z: 0 }, fwd, -a), life: Math.min(T, q.life * 3) });
        const out = new Set(), back = new Set();
        for (let k = 1; k <= Math.ceil(T * 20); k++) after(k, () => {
          const t = k / 20, x = sp * t - a * t * t / 2, p = add(at, fwd, x);
          strikeNear(p, len * 0.4, 1, t < T / 2 ? out : back);
        });
      }
      break;
    }
    case "delay": {
      pic(name, 0, at, dir, len);
      after(b.ticks ?? 8, () => { pic(name, 1, at, dir, len); strikeNear(at, len * 0.5, 1.4); sfx(player, "bw.clash", 0.8, 1.4); });
      break;
    }
    case "echo": {
      pic(name, v0, at, dir, len);
      const mc = [-cut.c[0], cut.c[1], cut.c[2]], md = [-cut.d[0], cut.d[1], cut.d[2]];
      after(b.ticks ?? 10, () => { if (!alive(player)) return; pic(name, v0, W(mc), D(md), len); strikeNear(W(mc), len * 0.45, 0.8); });
      break;
    }
    case "fall": {
      const n = b.count ?? 5, h = b.height ?? 6, life = q.life, sp = h / Math.max(0.2, life * 0.55);
      for (let i = 0; i < n; i++) after(i * 2, () => {
        const g = W([rnd(-2.2, 2.2), 0, rnd(1.5, 5)]), top = { x: g.x, y: g.y + h, z: g.z };
        pic(name, i % q.v, top, { x: 0, y: -1, z: 0 }, len, { move: { x: 0, y: -1, z: 0 }, speed: sp, life });
        after(Math.round(h / sp * 20), () => strikeNear(g, 1.3, 0.7));
      });
      break;
    }
    case "ground": {
      const sp = b.speed ?? 10, range = b.range ?? 10, life = Math.min(q.life * 1.5, range / sp + 0.1);
      const g = add(W([0, 0, 1.2]), { x: 0, y: 0.25, z: 0 });
      const hd = Math.hypot(dir.x, dir.z) > 0.3 ? unit({ x: dir.x, y: 0, z: dir.z }) : r;   // (it stands across its path, as the blade crossed: a wall rolling on, not a line seen end-on)
      pic(name, v0, g, hd, len, { move: fwd, speed: sp, life });
      const hit = new Set();
      for (let k = 1; k <= Math.ceil(life * 20); k++) after(k, () => strikeNear(add(g, fwd, sp * k / 20), 1.4, 1, hit));
      break;
    }
    case "scatter": {
      const n = b.count ?? 6, sp = b.speed ?? 4;
      for (let i = 0; i < n; i++) {
        const u = rnd(-0.5, 0.5), p = add(at, dir, u * len);
        const mv = unit({ x: dir.x * rnd(-0.3, 0.3) + rnd(-1, 1), y: rnd(-0.2, 1), z: dir.z * rnd(-0.3, 0.3) + rnd(-1, 1) });
        pic(name, i % q.v, p, mv, len, { move: mv, speed: sp * rnd(0.5, 1.2) });
      }
      if (depth === 0) strikeNear(at, len * 0.6 + 1, 0.5);
      break;
    }
    case "ring": {
      const c = b.at === "self" ? add(o, { x: 0, y: 1.1, z: 0 }) : W([0, 1.25, 2.4]);
      pic(name, v0, c, fwd, len);
      strikeNear(c, len * 0.5, 0.8);
      break;
    }
    case "multi": {
      // across: perpendicular to the cut within the plane facing the player
      const view = fwd, ac = unit({ x: dir.y * view.z - dir.z * view.y, y: dir.z * view.x - dir.x * view.z, z: dir.x * view.y - dir.y * view.x });
      for (const [i, along, ln, fan, delay] of b.layout ?? [[0, 0, 1, 0, 0]]) {
        const fa = fan * Math.PI / 180, dd = unit(add({ x: dir.x * Math.cos(fa), y: dir.y * Math.cos(fa), z: dir.z * Math.cos(fa) }, ac, Math.sin(fa)));
        const p = add(add(at, dir, along * len), ac, i * 0.15 * len);
        after(Math.max(1, delay), () => pic(name, Math.floor(Math.random() * q.v), p, dd, len * ln));
      }
      break;
    }
    default:                                                   // "stay": it lies where it was cut
      pic(name, v0, at, dir, len);
  }
  if (b.pair && depth === 0) qiCut(player, cur, s, help, b.pair, 1);
}

/** Every qi sword, for the test kit (/scriptevent bw:qikit [page]). */
export const QI_SWORDS = Object.keys(QI).filter(n => QI[n].item).map(n => QI[n].item);
