// The White Tiger's claw: one swipe of a great paw. Three claw marks are torn through the air in front of the player,
// side by side as one paw makes them - never touching: the middle claw longest and a little ahead, the outer two set
// back and fanned a few degrees. Each mark is one picture (bw:tiger_mark0/1, tools/tigermark.py) lying along the way
// the claw travels: it is ripped in, hangs glowing, then breaks from where it began.
// This script lays them out, strikes what they pass through and throws the pieces (bw:tiger_*, tools/tigerstyle.py)
// only where the claws are: a flash at each claw's tearing point, sparks and wind behind it, steel shards as it breaks.
import { MolangVariableMap, system } from "@minecraft/server";
import { MARK, PIECES } from "./tiger_data.js";
import { alive, facing, rightOf, flat, sfx, shake, hurl, knock, after, starburst, clash } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const pick = n => `bw:tiger_${n}${Math.floor(Math.random() * (PIECES[n] ?? 1))}`;
const DAMAGE = 9;
export const MARK_LEN = 2.6;                                 // (blocks: one mark's length at size 1)
// The picture is drawn entry-left, point-right, and laid along `dir`. Should the game turn it the other way round (the
// tear running from the point back), set this to -1: /scriptevent bw:claw -90 shows a straight-down swipe to check.
const FLIP = 1;

/** One piece thrown from `at` along `dir` at `speed` blocks/s, `size` blocks across, for `life` seconds. */
function piece(dim, name, at, dir, speed, size, life) {
  const v = new MolangVariableMap();
  const n = Math.hypot(dir.x, dir.y, dir.z) || 1;
  v.setFloat("dx", dir.x / n); v.setFloat("dy", dir.y / n); v.setFloat("dz", dir.z / n);
  v.setFloat("speed", speed); v.setFloat("size", size); v.setFloat("life", life);
  try { dim.spawnParticle(pick(name), at, v); } catch { /* unloaded, or an older pack */ }
}

/** One claw mark: its picture `len` blocks long, centred on `at`, lying along `dir` (a unit vector), bowed by `variant`. */
function mark(dim, at, dir, len, variant) {
  const v = new MolangVariableMap();
  v.setFloat("dx", dir.x * FLIP); v.setFloat("dy", dir.y * FLIP); v.setFloat("dz", dir.z * FLIP);
  v.setFloat("size", len); v.setFloat("life", MARK.life);
  try { dim.spawnParticle(`bw:tiger_mark${variant}`, at, v); } catch { /* unloaded, or an older pack */ }
}

/** Distance from p to the segment a-b. */
function toSegment(p, a, b) {
  const ab = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z }, l2 = ab.x * ab.x + ab.y * ab.y + ab.z * ab.z || 1;
  const k = Math.max(0, Math.min(1, ((p.x - a.x) * ab.x + (p.y - a.y) * ab.y + (p.z - a.z) * ab.z) / l2));
  return Math.hypot(p.x - a.x - ab.x * k, p.y - a.y - ab.y * k, p.z - a.z - ab.z * k);
}

/**
 * One swipe, `dist` blocks in front of the player at chest height. `help` (from attack.js) lets it strike:
 * { deal(entity, amount), near(location, radius) }. Without it, the swipe is only drawn.
 * opt: ang - the way the claws travel, in degrees as the player sees it (0 to the right, 90 up, -90 straight down,
 *            180 to the left); size; y (height of the swipe's centre); base / face (another place and facing than the
 *            player's); dmg; quiet (no swing sound, no shake). Runs on its own for about a second.
 */
export function tigerClaw(player, help = null, dist = 3, opt = {}) {
  const dim = player.dimension;
  const f = opt.face ?? facing(player), r = rightOf(f);
  const base = opt.base ?? player.location, size = opt.size ?? 1, L = MARK_LEN * size;
  const o = { x: base.x + f.x * dist, y: base.y + (opt.y ?? 1.3), z: base.z + f.z * dist };
  // the swipe's plane faces the player: x along their right, y up. (x, y) in it to the world:
  const P = (x, y) => ({ x: o.x + r.x * x, y: o.y + y, z: o.z + r.z * x });
  const Dir = (x, y) => { const l = Math.hypot(x, y) || 1; return { x: r.x * x / l, y: y / l, z: r.z * x / l }; };
  const a = (opt.ang ?? 0) * Math.PI / 180, d = [Math.cos(a), Math.sin(a)], n = [-d[1], d[0]];
  const variant = Math.floor(Math.random() * MARK.variants);
  // the three marks: where each lies (start, tip, centre, direction), and when it tears in
  const marks = MARK.layout.map(([i, along, len, fan, delay]) => {
    const ln = L * len * rnd(0.95, 1.05), fa = a + (fan + rnd(-1.5, 1.5)) * Math.PI / 180, dd = [Math.cos(fa), Math.sin(fa)];
    const c = [(d[0] * (along + rnd(-0.02, 0.02)) + n[0] * i * MARK.gap) * L, (d[1] * (along + rnd(-0.02, 0.02)) + n[1] * i * MARK.gap) * L];
    return { at: P(c[0], c[1]), dir: Dir(dd[0], dd[1]), start: P(c[0] - dd[0] * ln / 2, c[1] - dd[1] * ln / 2), tip: P(c[0] + dd[0] * ln / 2, c[1] + dd[1] * ln / 2), len: ln, delay };
  });
  if (!opt.quiet) { sfx(player, "bw.swing_heavy", 1, 0.65 / Math.sqrt(size)); sfx(player, "bw.el_swish", 1, 0.75); }
  const DMG = opt.dmg ?? DAMAGE;
  const foes = help ? help.near(o, L * 0.8 + 1.5) : [], struck = new Set();
  const ground = { x: o.x, y: base.y + 0.05, z: o.z };
  const TEAR = Math.max(2, Math.round(MARK.tear * 20)), BREAK = Math.round(MARK.breakAt * 20), END = Math.ceil(MARK.life * 20);
  let tick = 0;
  const step = () => {
    try {
      marks.forEach((m, j) => {
        const k = tick - m.delay;
        if (k === 0) mark(dim, m.at, m.dir, m.len, variant);
        if (k >= 0 && k <= TEAR) {
          // the tear: its point runs from the start to the tip - a flash there, sparks thrown on, the middle claw's wind
          const q = Math.min(1, (k + 1) / (TEAR + 1)), head = { x: m.start.x + (m.tip.x - m.start.x) * q, y: m.start.y + (m.tip.y - m.start.y) * q, z: m.start.z + (m.tip.z - m.start.z) * q };
          piece(dim, "glint", head, { x: 0, y: 1, z: 0 }, 0, 0.55 * Math.sqrt(size), 0.14);
          piece(dim, "spark", head, { x: m.dir.x + rnd(-0.3, 0.3), y: m.dir.y + rnd(0, 0.4), z: m.dir.z + rnd(-0.3, 0.3) }, rnd(6, 9), rnd(0.25, 0.35), rnd(0.18, 0.3));
          if (j === 1 && k === 1) piece(dim, "gust", m.at, m.dir, rnd(8, 11), 1.6 * size, 0.25);
          // whatever the claw tears through is struck, once, and flung the way the paw drags
          const seg = { x: m.start.x, y: m.start.y, z: m.start.z };
          for (const foe of foes) {
            if (struck.has(foe.id) || !alive(foe)) continue;
            const fl = foe.location, chest = { x: fl.x, y: fl.y + 0.9, z: fl.z };
            if (toSegment(chest, seg, head) > 1.0 + 0.25 * size) continue;
            struck.add(foe.id);
            help.deal(foe, DMG);
            try { hurl(foe, { x: m.dir.x * 0.7 + f.x * 0.5, z: m.dir.z * 0.7 + f.z * 0.5 }, 1.1, 0.3); } catch { /* gone */ }
            const hit = { x: fl.x, y: fl.y + 1, z: fl.z };
            for (let q2 = 0; q2 < 4; q2++) piece(dim, "spark", hit, { x: m.dir.x + rnd(-0.6, 0.6), y: rnd(-0.1, 0.7), z: m.dir.z + rnd(-0.6, 0.6) }, rnd(5, 8), 0.3, 0.25);
            piece(dim, "glint", hit, { x: 0, y: 1, z: 0 }, 0, 0.9, 0.18);
            sfx(foe, "bw.hit", 1, 0.8);
          }
        }
        // while it hangs: now and then a thin wisp of the tiger's spirit lifts off it
        if (k > TEAR && k < BREAK && (k + j) % 4 === 0) {
          const q = rnd(0.2, 0.7);
          piece(dim, "wisp", { x: m.start.x + (m.tip.x - m.start.x) * q, y: m.start.y + (m.tip.y - m.start.y) * q + 0.1, z: m.start.z + (m.tip.z - m.start.z) * q }, { x: rnd(-0.15, 0.15), y: 1, z: rnd(-0.15, 0.15) }, rnd(0.5, 0.9), rnd(0.3, 0.45) * Math.sqrt(size), 0.5);
        }
        // it breaks from where it began: steel shards fall from where the break has reached (real gravity on them)
        if (k >= BREAK && k < END && (k - BREAK) % 2 === 0) {
          const q = Math.min(1, (k - BREAK) / Math.max(1, END - BREAK - 2) * 1.25);
          const at = { x: m.start.x + (m.tip.x - m.start.x) * q, y: m.start.y + (m.tip.y - m.start.y) * q, z: m.start.z + (m.tip.z - m.start.z) * q };
          for (let q2 = 0; q2 < 2; q2++) piece(dim, "shard", at, { x: rnd(-1, 1), y: rnd(-0.2, 0.8), z: rnd(-1, 1) }, rnd(1.5, 3.5), rnd(0.14, 0.24) * Math.sqrt(size), rnd(0.5, 0.8));
        }
      });
      if (tick === 2) {
        // the blow lands: the ring of it over the ground beneath, a little grit, the clash of it
        piece(dim, "ring", ground, { x: 0, y: 1, z: 0 }, 0, 4.5 * size, 0.45);
        for (let q = 0; q < 5; q++) { const an = q / 5 * Math.PI * 2 + rnd(0, 1); piece(dim, "dust", ground, { x: Math.cos(an), y: 0.2, z: Math.sin(an) }, rnd(2, 3.5), rnd(0.6, 0.9), 0.55); }
        sfx(player, "bw.clash", 0.7, 0.55);
        if (alive(player) && !opt.quiet) shake(player, Math.min(1, 0.3 * size), 0.2);
      }
      if (tick === BREAK) sfx(player, "bw.el_shatter", 0.8, 1.3);
    } catch { /* keep going */ }
    if (++tick <= END + 2) system.runTimeout(step, 1);
  };
  step();
  return marks;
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
            tigerClaw(player, null, 1.2, { base: back, face, ang: -90 + (i % 2 ? 1 : -1) * rnd(20, 50), size: 1.35, quiet: i > 0 });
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
        tigerClaw(player, null, 2, { base: base2, face, ang: -145, size: 2.6, y: 1.6 });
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
    tigerClaw(player, null, 1.6, { ang: -90, size: 2.2, y: 1.6 });
    slam(dim, at, 1.6); clash(dim, { x: at.x, y: at.y + 0.5, z: at.z });
    sfx(player, "bw.clash", 1, 0.35); shake(player, 1, 0.5);
    for (const e of help.near(at, 5)) { help.deal(e, base * 2); try { hurl(e, away(at, e.location) ?? f, 1.4, 0.6); } catch { /* gone */ } }
  });
  after(34, () => { try { tiger?.triggerEvent("bw:despawn"); } catch { /* */ } try { tiger?.remove(); } catch { /* */ } });
}
