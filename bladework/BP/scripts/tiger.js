// The White Tiger's claw: one swipe of a great paw, painted (bw:tiger_cut, tools/tigerart.py) - three claws tearing one crescent - and
// laid in the plane the paw really goes in, with a second, slighter one askew behind it. This script lays it, strikes what it passes
// through and throws the pieces (bw:tiger_*, tools/tigerstyle.py): a flash at the tearing point of each claw, sparks, wind, slivers.
import { beastShock, yawOf, spawn3d, colossus } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { MolangVariableMap, system } from "@minecraft/server";
import { PIECES } from "./tiger_data.js";
import { alive, facing, rightOf, flat, sfx, shake, hurl, after, starburst, clash, effect, withPace, lay, plant, lift, knock } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const pick = n => `bw:tiger_${n}${Math.floor(Math.random() * (PIECES[n] ?? 1))}`;
const DAMAGE = 9;
/** One piece thrown from `at` along `dir` at `speed` blocks/s, `size` blocks across, for `life` seconds. */
function piece(dim, name, at, dir, speed, size, life) {
  const v = new MolangVariableMap();
  const n = Math.hypot(dir.x, dir.y, dir.z) || 1;
  v.setFloat("dx", dir.x / n); v.setFloat("dy", dir.y / n); v.setFloat("dz", dir.z / n);
  v.setFloat("speed", speed); v.setFloat("size", size); v.setFloat("life", life);
  try { dim.spawnParticle(pick(name), at, v); } catch { /* unloaded, or an older pack */ }
}

const CLAWS = [[0.78, 2.56, 0.03], [0, 2.88, 0], [-0.78, 2.56, 0.055]];      // (each gash: height, how far out, when it begins - as the model has them, size 1)
const TEAR = 3, BREAK = 8, END = 18;                         // (ticks: torn open; begins to come apart; gone)

/**
 * One swipe round the player. `help` (from attack.js) lets it strike: { deal(entity, amount), near(location, radius) }.
 * Without it, the swipe is only drawn. `dist`: how far ahead it reaches (blocks).
 * opt: ang - the way the claws travel, in degrees as the player sees it (0 to the right, 90 up, -90 straight down,
 *            180 to the left); size; y (height of its middle); base / face (another place and facing than the player's);
 *            dmg; quiet (no swing sound, no shake). Runs on its own for about a second.
 */
export function tigerClaw(player, help = null, dist = 3, opt = {}) {
  const dim = player.dimension, f = opt.face ?? facing(player), r = rightOf(f), size = opt.size ?? 1, SC = size * 0.92;
  const push = Math.max(0, dist - 2.9 * SC) + (opt.base ? 0 : 0.25), hold = !opt.base;                       // (its middle: about the wielder; ahead of them only for the reach the claws lack)
  const origin = () => { const b = opt.base ?? (hold && alive(player) ? player.location : null) ?? o0; return { x: b.x + f.x * push, y: b.y + (opt.y ?? 1.15), z: b.z + f.z * push }; };
  const o0 = { ...(opt.base ?? player.location) }; let o = origin();
  const a = (opt.ang ?? 0) * Math.PI / 180, ca = Math.cos(a), sa = Math.sin(a);
  // a point of the swipe: `t` 0..1 along it, on claw j: from their left round the front to their right, turned by the blow's angle
  const P = (j, t) => {
    const [h, R] = CLAWS[j], q = (168 - 156 * t) * Math.PI / 180, x = -Math.cos(q) * R * SC, z = Math.sin(q) * R * SC, y = h * SC;
    const X = x * ca - y * sa, Y = x * sa + y * ca; return { x: o.x + r.x * X + f.x * z, y: o.y + Y, z: o.z + r.z * X + f.z * z };
  };
  // the pictures: they open along (up x normal), so the plane is given by the normal the paw turns about (f x the way it goes), never quite level, and turned right round when that opens behind them
  const paint = (tilt, k, tint, v) => {
    const b = a + tilt, s0 = Math.sin(b), s_ = Math.abs(s0) < 0.24 ? (s0 < 0 ? -0.24 : 0.24) : s0, c_ = Math.sign(Math.cos(b) || 1) * Math.sqrt(1 - s_ * s_);
    lay(dim, "bw:tiger_cut" + v, o, { x: r.x * s_, y: -c_, z: r.z * s_ }, 3.55 * SC * k, 0.62 / Math.sqrt(k), 24, (s_ < 0 ? 180 : 0) - 8, tint);
  };
  const v0 = Math.random() < 0.5 ? 0 : 1; const show = () => { paint(0, 1, 1, v0); after(1, () => paint(0.26, 0.84, 0.72, 1 - v0)); };
  if (hold && alive(player)) withPace(player, lead => { o = { x: o.x + lead.x, y: o.y, z: o.z + lead.z }; show(); }); else show();
  if (!opt.quiet) { sfx(player, "bw.swing_heavy", 1, 0.65 / Math.sqrt(size)); sfx(player, "bw.el_swish", 1, 0.75); }
  const DMG = opt.dmg ?? DAMAGE, foes = help ? help.near(o, 3 * SC + 2) : [], struck = new Set(), floor = (opt.base ?? player.location).y + 0.05;
  let tick = 0;
  const step = () => {
    try {
      if (tick <= TEAR) for (let j = 0; j < 3; j++) {
        const q = Math.min(1, (tick + 1) / (TEAR + 1)), head = P(j, q), was = P(j, Math.max(0, q - 0.25)), d = { x: head.x - was.x, y: head.y - was.y, z: head.z - was.z };
        piece(dim, "glint", head, { x: 0, y: 1, z: 0 }, 0, 0.5 * Math.sqrt(size), 0.12);
        piece(dim, "spark", head, { x: d.x + rnd(-0.3, 0.3), y: d.y + rnd(0, 0.4), z: d.z + rnd(-0.3, 0.3) }, rnd(6, 9), rnd(0.25, 0.35), rnd(0.18, 0.3));
        if (j === 1 && tick === 1) piece(dim, "gust", head, d, rnd(8, 11), 1.4 * size, 0.25);
        for (const foe of foes) {                             // whatever the claws tear through is struck, once, and flung the way the paw drags
          if (struck.has(foe.id) || !alive(foe)) continue;
          const l = foe.location, chest = { x: l.x, y: l.y + 0.9, z: l.z }; let near = 99;
          for (let u = Math.max(0, q - 0.25); u <= q + 0.01; u += 0.08) { const g = P(j, u), m = { x: g.x - o.x, y: g.y - o.y, z: g.z - o.z }, e = { x: chest.x - o.x, y: chest.y - o.y, z: chest.z - o.z }, k = Math.max(0.25, Math.min(1, (m.x * e.x + m.y * e.y + m.z * e.z) / (m.x * m.x + m.y * m.y + m.z * m.z))); near = Math.min(near, Math.hypot(e.x - m.x * k, e.y - m.y * k, e.z - m.z * k)); }      // (the claw, and all the ground between it and whoever swings)
          if (near > 1.0 + 0.25 * size) continue;
          struck.add(foe.id); help.deal(foe, DMG);
          const n = Math.hypot(d.x, d.z) || 1; try { hurl(foe, { x: d.x / n * 0.7 + f.x * 0.5, z: d.z / n * 0.7 + f.z * 0.5 }, 1.1, 0.3); } catch { /* gone */ }
          for (let q2 = 0; q2 < 4; q2++) piece(dim, "spark", chest, { x: d.x + rnd(-0.6, 0.6), y: rnd(-0.1, 0.7), z: d.z + rnd(-0.6, 0.6) }, rnd(5, 8), 0.3, 0.25);
          piece(dim, "glint", chest, { x: 0, y: 1, z: 0 }, 0, 0.9, 0.18); motes(dim, "jt", "rose", chest, { size: 0.9 * Math.sqrt(size), life: 0.3 }); motes(dim, "jt", "spark", chest, { n: 7, sp: 8, size: 0.28, life: 0.4 }); sfx(foe, "bw.hit", 1, 0.8);
        }
      }
      if (tick >= BREAK - 2 && tick < BREAK + 3) for (let j = 0; j < 3; j++) piece(dim, "shard", P(j, Math.min(1, (tick - BREAK) / 6)), { x: f.x * 0.6 + rnd(-0.7, 0.7), y: rnd(-0.2, 0.8), z: f.z * 0.6 + rnd(-0.7, 0.7) }, rnd(1.5, 3.5), rnd(0.14, 0.24) * Math.sqrt(size), rnd(0.5, 0.8));
      if (tick === 2) {                                         // the blow lands: the ring of it over the ground, a little grit, the clash of it
        const ground = { x: o.x + f.x * 2 * SC, y: floor, z: o.z + f.z * 2 * SC };
        if (size >= 1.7) beastShock(dim, "tiger", ground, 1.7 * size, player.id); else piece(dim, "ring", ground, { x: 0, y: 1, z: 0 }, 0, 4 * size, 0.45);
        for (let q = 0; q < 5; q++) { const an = q / 5 * Math.PI * 2 + rnd(0, 1); piece(dim, "dust", ground, { x: Math.cos(an), y: 0.2, z: Math.sin(an) }, rnd(2, 3.5), rnd(0.6, 0.9), 0.55); }
        motes(dim, "jt", "spark", P(1, 0.6), { n: Math.round(6 + 5 * size), sp: 6 + 2.5 * size, size: 0.2 + 0.08 * size, life: 0.45 }); motes(dim, "jt", "rubble", ground, { n: Math.round(3 + 3 * size), sp: 5 + 1.5 * size, size: 0.14 + 0.09 * size, life: 0.8 });      // (gold struck off the air, and the ground it scores)
        if (size >= 1.3) motes(dim, "jt", "smoke", ground, { n: 3, r: size, h: 1.2, size: 0.5 * size, life: 0.9 });
        sfx(player, "bw.clash", 0.7, 0.55); if (alive(player) && !opt.quiet) shake(player, Math.min(1, 0.3 * size), 0.2);
      }
      if (tick === BREAK) sfx(player, "bw.el_shatter", 0.6, 1.3);
    } catch { /* keep going */ }
    if (++tick <= END) system.runTimeout(step, 1);
  };
  step();
}

/** The ground ring, grit and a flash where something lands hard. */
function slam(dim, at, size) {
  const g = { x: at.x, y: at.y + 0.05, z: at.z };
  beastShock(dim, "tiger", at, 4.2 * size);
  piece(dim, "ring", g, { x: 0, y: 1, z: 0 }, 0, 2.6 * size, 0.35);
  for (let q = 0; q < 8; q++) { const a = q / 8 * Math.PI * 2 + rnd(0, 0.6); piece(dim, "dust", g, { x: Math.cos(a), y: 0.25, z: Math.sin(a) }, rnd(3, 5), rnd(0.8, 1.2) * size, 0.6); }
  starburst(dim, { x: at.x, y: at.y + 0.6, z: at.z }, 2.4 * size, [1, 0.95, 0.85]);
  motes(dim, "jt", "rubble", g, { n: Math.round(9 * size), sp: 8 + 3 * size, size: 0.26 + 0.12 * size, life: 1.1 }); motes(dim, "jt", "ring", g, { n: Math.round(14 * size), r0: 0.6, r1: 4.6 * size, size: 0.3 + 0.12 * size, life: 0.6, h: 0.9 });
  motes(dim, "jt", "smoke", g, { n: Math.round(5 * size), r: 1.8 * size, h: 1.6 * size, size: 0.75 * size, life: 1.3 }); motes(dim, "jt", "spark", { x: g.x, y: g.y + 0.4, z: g.z }, { n: Math.round(10 * size), sp: 9 + 3 * size, size: 0.34, life: 0.6, lo: 0.1 });
}
/**
 * The axe of the White Tiger let fall on `at`, straight down out of the sky (tools/tigeraxe.py: it hangs there a breath, turning, and
 * drops); it strikes STRUCK ticks after this is called and stands there, driven in. The ground splits from it two ways, on past whoever is there
 * (tiger_fissure), rock and gold thrown up all along both. `size` 1: ten blocks of axe. `blow(point, reach)` is told of each length of the rents as they open.
 */
const STRUCK = 12;
function greatAxe(dim, player, at, f, size, blow = null) {
  const yaw = yawOf(f), g = { x: at.x, y: at.y + 0.05, z: at.z }, r = rightOf(f), H = 12 * size;
  spawn3d(dim, "tiger_axe", g, size, { yaw }); sfx(player, "bw.swing_heavy", 1, 0.4);
  // it takes its place up there: wind drawn in about it, light behind it; its mark upon the ground
  motes(dim, "jt", "burst", { x: g.x + f.x * 2, y: g.y + H + 4 * size, z: g.z + f.z * 2 }, { n: 22, r: (8 * size), size: 0.55, life: 0.6, lo: -0.9, up: 0 }); motes(dim, "jt", "vortex", g, { n: Math.round(26 * size), dur: 0.5, r: 3.2 * size, h: 8 * size, w: 420, size: 0.36 * size, life: 0.6 }); motes(dim, "jt", "ring", { ...g, y: g.y + 0.1 }, { n: 20, r0: 0.5, r1: 4 * size, size: 0.5, life: 0.75, h: 1 });
  // the fall of it: the air torn open straight down
  after(STRUCK - 6, () => { for (let k = 0; k < 5; k++) after(k, () => { const y = g.y + H * (1 - k / 5) + 2; for (const q of [-1, 1]) piece(dim, "gust", { x: g.x + r.x * q * 1.6 * size, y, z: g.z + r.z * q * 1.6 * size }, { x: 0, y: -1, z: 0 }, 16, 2.6 * size, 0.28); motes(dim, "jt", "spark", { x: g.x, y: y + 2, z: g.z }, { n: 5, sp: 6, size: 0.36, life: 0.5 }); }); });
  after(STRUCK, () => {
    const ways = [0.62, -0.62].map(a => ({ x: f.x * Math.cos(a) + r.x * Math.sin(a), y: 0, z: f.z * Math.cos(a) + r.z * Math.sin(a) }));
    for (const w of ways) spawn3d(dim, "tiger_fissure", { x: g.x + w.x * 1.6 * size, y: g.y, z: g.z + w.z * 1.6 * size }, 0.8 * size, { yaw: yawOf(w) });
    grand(dim, "jt", at, 7 * size); blaze(dim, "jt", { x: g.x, y: g.y + 0.8, z: g.z }, 3.6 * size); slam(dim, at, Math.min(1.35, 1.4 * size));
    for (const [a, b, h] of [[4, 0, 9], [1, 4.5, 6], [1, -4.5, 6]]) motes(dim, "jt", "burst", { x: g.x + (f.x * a + r.x * b) * size, y: g.y, z: g.z + (f.z * a + r.z * b) * size }, { n: 9, r: h * 0.8 * size, size: 0.42 * size, life: 1, lo: 0.8, up: -4 });      // (three columns of it thrown up: behind, and to either hand)
    after(4, () => grand(dim, "jt", at, 10 * size));                              // (and the shock of it goes out again, wider)
    sfx(player, "bw.clash", 1, 0.3); sfx(player, "bw.el_shatter", 1, 0.45); try { dim.playSound("random.explode", g, { volume: 0.9, pitch: 0.7 }); } catch { /* */ } if (alive(player)) shake(player, 1, 0.7);
    for (let k = 0; k < 4; k++) after(k * 2, () => { for (const w of ways) {                       // (along the rents, as they run)
      const d = (1.4 + 2.1 * k) * size, p = { x: g.x + w.x * d, y: g.y, z: g.z + w.z * d };
      motes(dim, "jt", "rubble", p, { n: 7, sp: 9 + 3 * size, size: 0.3 + 0.12 * size, life: 1.2, lo: 0.9 }); motes(dim, "jt", "spark", p, { n: 6, sp: 13, size: 0.4, life: 0.7, lo: 0.6 }); if (k % 2) motes(dim, "jt", "smoke", p, { n: 3, r: 1.3 * size, h: 2 * size, size: 0.7 * size, life: 1.2 });
      blow?.(p, 2.4 * size);
    } });
  });
  after(STRUCK + 16, () => motes(dim, "jt", "smoulder", g, { n: 26, dur: 1.2, r: 4.5 * size, h: 3.4, size: 0.26, life: 1 }));
  after(STRUCK + 24, () => { motes(dim, "jt", "vortex", g, { n: Math.round(34 * size), dur: 0.7, r: 2.4 * size, h: 10 * size, w: 260, size: 0.34, life: 1.1 }); motes(dim, "jt", "burst", { x: g.x, y: g.y + 5 * size, z: g.z }, { n: 22, r: (6 * size), size: 0.55, life: 0.6, lo: -0.9, up: 0 }); });      // (it goes to gold dust, and the wind has it)
}
/** The ground under `p` (they may be in the air as this is asked). */
function groundAt(dim, p) { for (let k = 0; k < 8; k++) { try { const b = dim.getBlock({ x: p.x, y: p.y - k - 0.1, z: p.z }); if (b && !b.isAir && !b.isLiquid) return Math.min(p.y, b.location.y + 1); } catch { break; } } return p.y; }
const away = (a, b) => flat({ x: b.x - a.x, z: b.z - a.z });

/**
 * ③ 습격 (Ambush): the leap and the slam are the move itself (axe.skill: lunge up, a quake at tick 13). On landing,
 * the wielder vanishes and comes out behind the nearest foes one after another, raking each with a claw, and at the
 * end every one of them marked bursts. `base`: the weapon's power.
 */
export function ambush(player, help, base) {
  const dim = player.dimension, LAND = 13, marked = [];
  after(LAND - STRUCK, () => { if (alive(player)) { const f = facing(player), l = player.location; greatAxe(dim, player, { x: l.x + f.x * 4, y: groundAt(dim, l), z: l.z + f.z * 4 }, f, 0.7); } });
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
      starburst(dim, { x: back.x, y: back.y + 1, z: back.z }, 1.8, [1, 0.95, 0.85]); motes(dim, "jt", "burst", { x: back.x, y: back.y + 1, z: back.z }, { n: 10, r: 1.8, size: 0.3, life: 0.5 }); motes(dim, "jt", "fall", back, { n: 6, dur: 0.3, r: 1.2, h: 2.4, size: 0.24, life: 1.2 });
            tigerClaw(player, null, 1.2, { base: back, face, ang: -90 + (i % 2 ? 1 : -1) * rnd(20, 50), size: 1.35, quiet: i > 0 });
      sfx(player, "bw.swing_heavy", 1, 0.7);
      help.deal(e, base * 1.5); marked.push(e);
      try { hurl(e, face, 0.6, 0.25); } catch { /* gone */ }
    }));
    // then every marked foe bursts, one on the heels of the last
    after(4 + foes.length * 5 + 6, () => marked.forEach((e, i) => after(1 + i * 2, () => {
      if (!alive(e)) return;
      const at = { x: e.location.x, y: e.location.y + 1, z: e.location.z };
      clash(dim, at, [1, 0.95, 0.8]); starburst(dim, at, 3, [1, 0.9, 0.7]); blaze(dim, "jt", at, 2.2); spawn3d(dim, "tiger_maw", e.location, 0.75, { yaw: 60 * i }); grand(dim, "jt", e.location, 3.6);
      slam(dim, e.location, 0.7);
      help.deal(e, base * 2);
      try { hurl(e, { x: 0, z: 0 }, 0, 0.7); } catch { /* gone */ }
      sfx(e, "bw.clash", 1, 0.6 + i * 0.05);
    })));
  });
}

/**
 * ④ 천붕 (Heaven's Fall): the wielder drives the axe into the ground and springs up off it, straight up, and hangs there. Every foe near is thrown up; high beyond them the air is
 * ripped open in three wounds, as by a paw too big to see, and the White Tiger leaps out of the dark in them, comes down on the foes,
 * rakes them and roars over them - and the wielder drops straight down with the axe, and with them the Tiger's own, as tall as a house, straight
 * out of the sky onto the foe: the ground splits from it two ways, stone fangs closing over the rents. Then it turns, slowly, looks to the wound, and
 * goes back the way it came in one leap; and the wound closes behind it.
 */
const RIFT = 1, BURST = 8, LEAP = 18, STAY = 34, TURN = 12, GO = 13;       // (ticks: the air is torn; it bursts; the tiger in the air; it stands over them; turns; leaps back)
export function apex(player, help, base) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), o = { ...player.location }, far = 7;
  const FALL = BURST + LEAP + 8;                                 // (the tick the axe starts down: tiger.art's own)
  plant(player, FALL + 14); lift(player, true); effect(player, "resistance", 60, 3); effect(player, "slow_falling", FALL, 0); knock(player, f, 0, 1.1);
  motes(dim, "jt", "vortex", o, { n: 44, dur: 1.4, r: 3.2, h: 7, w: 340, size: 0.42, life: 1, taper: 0.2 }); motes(dim, "jt", "fall", o, { n: 22, dur: 1.6, r: 6, h: 8, size: 0.3 });
  slam(dim, o, 0.5); sfx(player, "bw.clash", 1, 0.45); shake(player, 0.6, 0.35);
  const foes = help.near(o, 8).filter(alive);
  for (const e of foes) { help.deal(e, base * 0.8); try { hurl(e, { x: 0, z: 0 }, 0, 1.1); } catch { /* gone */ } }
  const lead = foes.find(e => (e.location.x - o.x) * f.x + (e.location.z - o.z) * f.z > 1), c = lead ? { ...lead.location } : { x: o.x + f.x * 5, y: o.y, z: o.z + f.z * 5 }; c.y = o.y;
  // the wind drops, and the ground cracks from under them to the foes; dust hangs where it rose
  spawn3d(dim, "tiger_fissure", { x: o.x + f.x * 2, y: o.y, z: o.z + f.z * 2 }, 1.7, { yaw: yawOf(f) }); motes(dim, "jt", "smoulder", { x: c.x, y: o.y, z: c.z }, { n: 60, dur: 1.4, r: 11, h: 5, size: 0.3, life: 1.6 });
  // a rent as by a claw, and the rock standing up out of it peak by peak, away from the wielder: `a` radians to the side of the way they look
  const rend = (from, a, z, dmg) => {
    const d = { x: f.x * Math.cos(a) + r.x * Math.sin(a), y: 0, z: f.z * Math.cos(a) + r.z * Math.sin(a) }, struck = new Set(); colossus(dim, "tiger_ridge", from, z, d, 7.5);
    for (let q = 0; q < 7; q++) after(1 + Math.round(q * 1.7), () => {
      if (!alive(player)) return; const p = { x: from.x + d.x * (0.5 + 1.56 * q) * z, y: o.y, z: from.z + d.z * (0.5 + 1.56 * q) * z };
      motes(dim, "jt", "rubble", p, { n: 9, sp: 9 + 2 * z, size: 0.45, life: 1.3, lo: 0.7 }); motes(dim, "jt", "ring", p, { n: 12, r0: 0.4, r1: 2.6 * z, size: 0.5, life: 0.6, h: 1 }); if (q % 2) motes(dim, "jt", "smoke", p, { n: 4, r: 1.4 * z, h: 3 * z, size: 0.8, life: 1.5 });
      if (q % 2 === 0) { sfx(player, "bw.el_shatter", 0.9, 0.45 + 0.04 * q); shake(player, 0.45, 0.2); }
      for (const e of help.near({ x: p.x, y: o.y + 1, z: p.z }, 1.7 * z)) { if (struck.has(e.id) || !alive(e)) continue; struck.add(e.id); help.deal(e, dmg); try { hurl(e, d, 0.3, 0.9); } catch { /* gone */ } }
    });
    after(42, () => { for (let q = 0; q < 4; q++) after(q * 3, () => { const p = { x: from.x + d.x * (2 + 3 * q) * z, y: o.y + 2 * z, z: from.z + d.z * (2 + 3 * q) * z }; motes(dim, "jt", "vortex", { ...p, y: o.y }, { n: 22, dur: 0.9, r: 2.2 * z, h: 6 * z, w: 200, size: 0.38, life: 1.3, taper: 0.7 }); motes(dim, "jt", "burst", p, { n: 14, r: 5 * z, size: 0.4, life: 1.3, lo: -0.2, up: 2 }); }); });      // (and the wind, come back, wears it away to nothing)
  };
  // the wounds: beyond the foes, high, facing back over them to the wielder
  const back = { x: -f.x, y: 0, z: -f.z }, H = 14, mouth = { x: c.x + f.x * (5.5 + far) + r.x * 1.5, y: o.y + H * 0.5 + 0.6, z: c.z + f.z * (5.5 + far) + r.z * 1.5 };
  const wound = (phase, life) => lay(dim, "bw:tiger_rend_" + phase, mouth, back, H, life);
  const glints = n => { for (let k = 0; k < n; k++) piece(dim, "glint", { x: mouth.x + r.x * rnd(-3.4, 3.4), y: mouth.y + rnd(-4.5, 4.5), z: mouth.z + r.z * rnd(-3.4, 3.4) }, { x: 0, y: 1, z: 0 }, 0, rnd(1.0, 1.8), 0.18); };
  const TOTAL = BURST + LEAP + STAY + TURN + GO, OPEN = 7;
  after(RIFT, () => { wound("open", OPEN / 20 + 0.05); sfx(player, "bw.el_shatter", 1, 0.5); sfx(player, "bw.swing_heavy", 1, 0.45); for (let k = 0; k < 3; k++) after(1 + k, () => glints(3)); });
  after(RIFT + OPEN, () => wound("hold", (TOTAL - RIFT - OPEN) / 20 + 0.05));
  let tiger = null;
  const put = (at, yaw) => { try { tiger?.teleport(at, { rotation: { x: 0, y: ((yaw + 540) % 360) - 180 } }); } catch { tiger = null; } }, set = (k, v) => { try { tiger?.setProperty(k, v); } catch { /* */ } };
  after(TOTAL + 40, () => { try { tiger?.remove(); } catch { /* gone */ } });                             // (whatever happens, it does not stay)
  after(BURST, () => {
    if (!alive(player)) return;
    sfx(player, "bw.clash", 1, 0.4); sfx(player, "bw.el_roar", 0.8, 0.7); shake(player, 0.7, 0.4); starburst(dim, mouth, 7, [1, 0.95, 0.82]); blaze(dim, "jt", mouth, 5); motes(dim, "jt", "burst", mouth, { n: 22, r: 15, size: 0.55, life: 0.9, lo: -0.9, up: 0 }); after(3, () => motes(dim, "jt", "burst", mouth, { n: 22, r: 10, size: 0.55, life: 0.8, lo: -0.9, up: 0 })); motes(dim, "jt", "fall", { x: c.x, y: o.y, z: c.z }, { n: 40, dur: 2.4, r: 8, h: 9, v: 1.8, size: 0.36, life: 2.6 });
    for (let k = 0; k < 12; k++) piece(dim, k % 3 ? "shard" : "gust", { x: mouth.x + rnd(-3, 3), y: mouth.y + rnd(-3, 3), z: mouth.z + rnd(-3, 3) }, { x: back.x + rnd(-0.6, 0.6), y: rnd(-0.3, 0.5), z: back.z + rnd(-0.6, 0.6) }, rnd(7, 12), k % 3 ? rnd(0.3, 0.5) : 2.4, 0.6);
    const from = { x: mouth.x - f.x * 0.6, y: mouth.y - 3.4, z: mouth.z - f.z * 0.6 }, goal = { x: c.x + f.x * 7.5 + r.x * 6.5, y: o.y, z: c.z + f.z * 7.5 + r.z * 6.5 }, SZ = 3.8, y0 = yawOf({ x: c.x - goal.x, z: c.z - goal.z });       // (it lands beyond them, near enough to reach them with a paw: what falls between is seen)
    try { tiger = dim.spawnEntity("bw:white_tiger", from); } catch { tiger = null; } set("bw:pose", 1); set("bw:size", 1.5); put(from, y0);
    const arc = (A, B, u, h) => ({ x: A.x + (B.x - A.x) * u, y: A.y + (B.y - A.y) * u + h * 4 * u * (1 - u), z: A.z + (B.z - A.z) * u });
    for (let k = 1; k <= LEAP; k++) after(k, () => {
      const u = k / LEAP, top = { x: goal.x + f.x * 0.6, y: o.y + 17, z: goal.z + f.z * 0.6 }, w = Math.min(1, k / 11), sq = 1 - (1 - w) * (1 - w), dn = Math.max(0, (k - 13) / (LEAP - 13)), at = dn > 0 ? { x: top.x + (goal.x - top.x) * dn, y: top.y + (goal.y - top.y) * dn * dn, z: top.z + (goal.z - top.z) * dn } : { x: from.x + (top.x - from.x) * w, y: from.y + (top.y - from.y) * sq, z: from.z + (top.z - from.z) * w };      // (up out of it over the whole field, a breath at the top, and straight down)
      if (k === 13) { sfx(player, "bw.swing_heavy", 1, 0.35); motes(dim, "jt", "ring", { ...top, y: top.y - 1 }, { n: 30, r0: 1, r1: 9, size: 0.55, life: 0.6, h: 0.4 }); } if (dn > 0) motes(dim, "jt", "burst", at, { n: 12, r: 4, size: 0.5, life: 0.7, lo: 0.2, up: 6 }); set("bw:size", 1.5 + (SZ - 1.5) * Math.min(1, k / 4)); put(at, y0);
      if (k % 2) piece(dim, "gust", { x: at.x, y: at.y + 2, z: at.z }, { x: back.x, y: 0.6 - 1.4 * u, z: back.z }, 9, 2.6, 0.3);
      if (k < LEAP) return;
      set("bw:pose", 2); sfx(player, "bw.clash", 1, 0.4); shake(player, 0.9, 0.35); beastShock(dim, "tiger", goal, 5); grand(dim, "jt", goal, 13); after(4, () => grand(dim, "jt", goal, 18)); blaze(dim, "jt", { ...goal, y: goal.y + 1.5 }, 7); for (const q of [-1, 1]) after(q > 0 ? 2 : 1, () => rend(q > 0 ? { x: goal.x + f.x * 3 + r.x * 3, y: o.y, z: goal.z + f.z * 3 + r.z * 3 } : { x: c.x + f.x * 6 - r.x * 4, y: o.y, z: c.z + f.z * 6 - r.z * 4 }, q * 0.7, 3.0, base)); motes(dim, "jt", "rubble", goal, { n: 20, sp: 12, size: 0.5, life: 1.3 }); motes(dim, "jt", "ring", goal, { n: 26, r0: 1, r1: 8, size: 0.6, life: 0.7, h: 1.2 }); motes(dim, "jt", "smoke", goal, { n: 9, r: 3.4, h: 2.6, size: 1.2, life: 1.5 });
      for (let q = 0; q < 10; q++) { const a = q * 0.628; piece(dim, "dust", { x: goal.x, y: o.y + 0.1, z: goal.z }, { x: Math.cos(a), y: 0.25, z: Math.sin(a) }, rnd(4, 7), rnd(1.2, 1.8), 0.7); }
      after(6, () => {                                           // the paw comes down across them (tools/tiger3d.py: strike, 0.24-0.36 s)
        tigerClaw(player, null, 3, { base: { x: c.x + f.x * 2.6, y: o.y, z: c.z + f.z * 2.6 }, face: back, ang: -150, size: 2.4, y: 2.2 });
        clash(dim, { x: c.x, y: o.y + 1.5, z: c.z }); blaze(dim, "jt", { x: c.x, y: o.y + 1.4, z: c.z }, 3.4); motes(dim, "jt", "burst", { x: c.x, y: o.y + 2, z: c.z }, { n: 22, r: 6, size: 0.55, life: 0.55, lo: -0.9, up: 0 }); shake(player, 1, 0.4);
        for (const e of help.near({ x: c.x, y: o.y + 1, z: c.z }, 6)) { help.deal(e, base * 3); try { hurl(e, back, 0.5, 0.25); } catch { /* gone */ } }
      });
      after(15, () => { sfx(player, "bw.el_roar", 1, 1.05); shake(player, 0.5, 0.6); piece(dim, "ring", { x: goal.x, y: o.y + 0.1, z: goal.z }, { x: 0, y: 1, z: 0 }, 0, 9, 0.5); for (let q = 0; q < 3; q++) after(q * 4, () => motes(dim, "jt", "ring", { x: goal.x, y: o.y + 0.1, z: goal.z }, { n: 14, r0: 1.5, r1: 11, size: 0.5, life: 0.8, h: 0.6 })); for (let q = 0; q < 3; q++) after(q * 4, () => motes(dim, "jt", "ring", { x: goal.x, y: o.y + 0.15, z: goal.z }, { n: 20, r0: 0.5, r1: 11 + 2 * q, size: 0.5, life: 0.75, h: 1 })); });      // (the roar goes out over the ground in three rings)
      // it has done: it turns its back on them, unhurried, and goes home - one leap, up into the wound; the dark takes it, and the lips of it close
      for (let q = 1; q <= TURN; q++) after(STAY + q, () => { const x = q / TURN; put(goal, y0 + 180 * x * x * (3 - 2 * x)); });
      const home = { x: mouth.x + f.x * 1.2, y: mouth.y - 2.6, z: mouth.z + f.z * 1.2 };
      after(STAY + TURN + 1, () => { set("bw:pose", 1); sfx(player, "bw.swing_heavy", 1, 0.5); for (let q = 0; q < 8; q++) { const a = q * 0.785; piece(dim, "dust", { x: goal.x, y: o.y + 0.1, z: goal.z }, { x: Math.cos(a), y: 0.2, z: Math.sin(a) }, rnd(3, 5), rnd(1.0, 1.5), 0.7); } });
      for (let q = 1; q <= GO; q++) after(STAY + TURN + 1 + q, () => {
        const x = q / GO, at = arc(goal, home, x, 1.5); put(at, y0 + 180); if (q % 3 === 1) piece(dim, "gust", { x: at.x, y: at.y + 2, z: at.z }, { x: f.x, y: 0.5, z: f.z }, 6, 2.2, 0.35); if (q > GO - 3) glints(3);
        if (q < GO) return;
        try { tiger?.remove(); } catch { /* gone */ } tiger = null; wound("shut", 0.6); motes(dim, "jt", "burst", mouth, { n: 22, r: 13, size: 0.55, life: 0.9, lo: -0.9, up: 0 }); motes(dim, "jt", "burst", mouth, { n: 24, r: 5, size: 0.6, life: 1 }); motes(dim, "jt", "fall", { x: mouth.x, y: o.y, z: mouth.z }, { n: 26, dur: 1, r: 4, h: 9, size: 0.34 }); starburst(dim, mouth, 6, [1, 0.95, 0.82]); sfx(player, "bw.el_roar", 0.7, 0.55); sfx(player, "bw.el_shatter", 0.8, 0.45); shake(player, 0.35, 0.5);
        for (let n = 0; n < 6; n++) piece(dim, "shard", { x: mouth.x + r.x * rnd(-3, 3), y: mouth.y + rnd(-4, 4), z: mouth.z + r.z * rnd(-3, 3) }, { x: rnd(-0.3, 0.3), y: -0.4, z: rnd(-0.3, 0.3) }, rnd(0.5, 1.5), rnd(0.3, 0.5), 0.9);
      });
    });
  });
  // the wielder hangs over the field with the axe drawn back; high over the foe hangs the Tiger's own; then both come down as one, straight down, and the ground is split
  const spot = Math.max(8, Math.min(10, Math.hypot(c.x - o.x, c.z - o.z))), blade = { x: o.x + f.x * spot, y: o.y, z: o.z + f.z * spot };
  after(FALL + 3 - STRUCK, () => {
    if (!alive(player)) return; const hit = new Set();
    // the axe has struck and stands in the ground: only then the claws come up in a ring round the place, and shut on it like a fist
    after(STRUCK + 7, () => {
      const at = { x: blade.x, y: blade.y + 0.05, z: blade.z }; spawn3d(dim, "tiger_maw", at, Math.min(2.3, (spot - 1.1) / 2.3), { yaw: yawOf(f) }); sfx(player, "bw.el_roar", 0.7, 1.15); motes(dim, "jt", "ring", at, { n: 22, r0: 3, r1: 6, size: 0.45, life: 0.6, h: 1 });
      after(9, () => { sfx(player, "bw.clash", 1, 0.55); shake(player, 0.7, 0.3); blaze(dim, "jt", { ...at, y: at.y + 2.6 }, 4); motes(dim, "jt", "rubble", at, { n: 20, sp: 11, size: 0.45, life: 1.2 }); motes(dim, "jt", "smoke", at, { n: 7, r: 3.4, h: 2, size: 0.8, life: 1.2 }); });
    });
    greatAxe(dim, player, blade, f, 1.7, (p, reach) => {
      for (const e of help.near({ x: p.x, y: o.y + 1, z: p.z }, reach)) { if (hit.has(e.id) || !alive(e)) continue; hit.add(e.id); help.deal(e, base * 2); try { hurl(e, away(o, e.location) ?? f, 0.9, 0.8); } catch { /* gone */ } }
    });
  });
  after(FALL + 5, () => { if (alive(player)) for (const q of [-1, 1]) after(q > 0 ? 2 : 1, () => rend({ x: blade.x + r.x * q * 1.6, y: o.y, z: blade.z + r.z * q * 1.6 }, q * 0.78, 1.9, base * 1.2)); });      // (from the axe, two rents more: with the Tiger's own, four)
  after(FALL, () => { if (!alive(player)) return; try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); knock(player, f, 0, -3); });
  after(FALL + 3, () => { if (alive(player)) { slam(dim, player.location, 0.45); for (const e of help.near(blade, 4)) help.deal(e, base); } });
}
