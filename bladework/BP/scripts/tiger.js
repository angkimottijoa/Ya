// The White Tiger's claw: one swipe of a great paw, painted (bw:tiger_cut, tools/tigerart.py) - three claws tearing one crescent - and
// laid in the plane the paw really goes in, with a second, slighter one askew behind it. This script lays it, strikes what it passes
// through and throws the pieces (bw:tiger_*, tools/tigerstyle.py): a flash at the tearing point of each claw, sparks, wind, slivers.
import { beastShock, yawOf, spawn3d, colossus } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { MolangVariableMap, system } from "@minecraft/server";
import { PIECES } from "./tiger_data.js";
import { UNSTOPPABLE } from "./config.js";
import { stun } from "./status.js";
import { action } from "./living.js";
import { groundY, solidAt } from "./flow.js";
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
 * ④ 산군 강림 (The Lord of the Mountain; staged anew in v6.26): the wielder drives the axe into the ground and springs up off it, and hangs there - and before their eyes a mountain comes up
 * out of the earth behind the foes (bw:tiger_peak, tools/gods3d.py), the White Tiger on its ledge. It crouches; what it looks at dares not move. It leaps, and the peak bursts under its feet and comes
 * down in pieces about them; it lands on the field as the wielder does, the Tiger's own axe with them, as tall as a house, out of the sky: rents run from both of them, stone fangs close over the place.
 * The Tiger rears, and rakes them - whoever is nearly done it finishes; it roars over them; then it gathers, and springs over them all, and the wind takes it.
 * The Tiger's part is one unbroken animation (tools/tigermove.py): it is set down once, where it lands, and this only keeps time with it.
 */
const BURST = 3, TIGER = { leap: 17, land: 39, hit: 58, roar: 77, off: 109, gone: 133 };       // (ticks: the mountain comes up; and from then: tools/tigermove.py LEAD, LAND, HIT, ROAR, OFF, GONE)
/** Whether little is left of it, and it is nothing great. */
const spent = e => { if (UNSTOPPABLE.has(e.typeId)) return false; try { const q = e.getComponent("minecraft:health"); return q.currentValue > 0 && q.currentValue < q.effectiveMax * 0.3; } catch { return false; } };
export function apex(player, help, base) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), o = { ...player.location }, far = 7;
  const FALL = BURST + TIGER.land + 2;                                 // (the tick the axe starts down: tiger.art's own)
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
  // where it lands: beyond the foes and to the wielder's right, looking at them across the wielder's own line (so its whole side is seen); the wounds: behind it, on the line of its leap
  const SZ = 3.8, d = { x: f.x * 0.82 + r.x * 0.57, y: 0, z: f.z * 0.82 + r.z * 0.57 }, side = rightOf(d), back = { x: -d.x, y: 0, z: -d.z }, goal = { x: c.x + d.x * 9, y: o.y, z: c.z + d.z * 9 }, top = { x: goal.x + d.x * 12.8, y: o.y + 11, z: goal.z + d.z * 12.8 }, foot = { ...top, y: o.y };
  after(BURST, () => {
    if (!alive(player)) return;
    // the mountain: up in a third of a second, the ground thrown off it
    spawn3d(dim, "tiger_peak", goal, SZ, { yaw: yawOf(back), keep: true }); sfx(player, "bw.el_shatter", 1, 0.32); sfx(player, "bw.clash", 1, 0.3); sfx(player, "bw.el_geyser", 0.9, 0.4); shake(player, 1.2, 0.7);
    for (const [q, z] of [[0, 15], [4, 20]]) after(1 + q, () => grand(dim, "jt", foot, z)); motes(dim, "jt", "rubble", foot, { n: 34, sp: 20, size: 0.58, life: 1.6, lo: 0.8 }); motes(dim, "jt", "smoke", foot, { n: 14, r: 10, h: 7, size: 0.85, life: 2.2 });
    after(7, () => { if (!alive(player)) return; sfx(player, "bw.el_roar", 1, 0.62); shake(player, 0.6, 0.5); motes(dim, "jt", "burst", top, { n: 26, r: 9, size: 0.5, life: 1, lo: -0.4, up: 1 }); motes(dim, "jt", "ring", { x: c.x, y: o.y + 0.1, z: c.z }, { n: 24, r0: 9, r1: 1.5, size: 0.45, life: 0.8, h: 0.8 });
      for (const e of help.near({ x: c.x, y: o.y + 1, z: c.z }, 11)) { if (!alive(e)) continue; effect(e, "slowness", TIGER.hit, 4); effect(e, "weakness", 100, 1); if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, TIGER.land - 8); } catch { /* gone */ } } });      // (it looks at them, and they dare not move)
    // it leaves it: the peak bursts, and comes down in pieces
    after(TIGER.leap, () => { sfx(player, "bw.el_shatter", 1, 0.42); sfx(player, "bw.swing_heavy", 1, 0.4); shake(player, 0.9, 0.6); motes(dim, "jt", "rubble", { ...top, y: top.y - 2 }, { n: 34, sp: 22, size: 0.58, life: 1.7, lo: 0.3 }); motes(dim, "jt", "smoke", { ...foot, y: o.y + 3 }, { n: 12, r: 9, h: 6, size: 0.85, life: 2 }); });
    for (let q = 0; q < 5; q++) after(TIGER.leap + 13 + 3 * q, () => { const p = { x: foot.x + rnd(-11, 11), y: o.y, z: foot.z + rnd(-11, 11) }; motes(dim, "jt", "ring", p, { n: 10, r0: 0.4, r1: 3.6, size: 0.45, life: 0.5, h: 0.8 }); motes(dim, "jt", "rubble", p, { n: 8, sp: 9, size: 0.45, life: 1.1 }); sfx(player, "bw.el_shatter", 0.5, 0.45 + 0.06 * q); for (const e of help.near(p, 4)) help.deal(e, base * 0.5); });
    spawn3d(dim, "tiger_art", goal, SZ, { yaw: yawOf(back), keep: true });
    const on = (z, y = 0, x = 0) => ({ x: goal.x + d.x * z + side.x * x, y: o.y + y, z: goal.z + d.z * z + side.z * x });      // (`z` behind where it stands, `x` to the side)
    // in the air: the wind it tears after it
    for (let k = TIGER.leap; k < TIGER.land; k += 2) after(k, () => { const u = (k - TIGER.leap) / (TIGER.land - TIGER.leap), at = on(12.5 * (1 - u), 3 + 11 * (1 - u) + 17 * u * (1 - u)); if (k % 4 === 1) piece(dim, "gust", at, { x: d.x, y: 0.7 - 1.4 * u, z: d.z }, 9, 2.6, 0.3); motes(dim, "jt", "burst", at, { n: 6, r: 3.4, size: 0.45, life: 0.7, lo: -0.3, up: u > 0.5 ? 5 : 0 }); });
    // the landing: forefeet, then the haunches after them
    after(TIGER.land, () => {
      sfx(player, "bw.clash", 1, 0.4); shake(player, 0.9, 0.35); beastShock(dim, "tiger", goal, 5); grand(dim, "jt", goal, 13); after(3, () => { grand(dim, "jt", goal, 18); shake(player, 0.6, 0.3); }); motes(dim, "jt", "rubble", goal, { n: 20, sp: 12, size: 0.5, life: 1.3 }); motes(dim, "jt", "ring", goal, { n: 26, r0: 1, r1: 8, size: 0.6, life: 0.7, h: 1.2 }); motes(dim, "jt", "smoke", goal, { n: 9, r: 3.4, h: 2.6, size: 1.2, life: 1.5 });
      for (const q of [-1, 1]) after(q > 0 ? 2 : 1, () => rend(on(7, 0, 5 * q), 0.61 + q * 0.42, 3.0, base));
      for (let q = 0; q < 10; q++) { const a = q * 0.628; piece(dim, "dust", { x: goal.x, y: o.y + 0.1, z: goal.z }, { x: Math.cos(a), y: 0.25, z: Math.sin(a) }, rnd(4, 7), rnd(1.2, 1.8), 0.7); }
    });
    // it has reared: the paw comes down across them
    after(TIGER.hit - 5, () => sfx(player, "bw.swing_heavy", 1, 0.38));
    after(TIGER.hit, () => {
      tigerClaw(player, null, 3, { base: { x: c.x + d.x * 2.6, y: o.y, z: c.z + d.z * 2.6 }, face: back, ang: -150, size: 2.4, y: 2.2 });
      clash(dim, { x: c.x, y: o.y + 1.5, z: c.z }); blaze(dim, "jt", { x: c.x, y: o.y + 1.4, z: c.z }, 3.4); motes(dim, "jt", "burst", { x: c.x, y: o.y + 2, z: c.z }, { n: 22, r: 6, size: 0.55, life: 0.55, lo: -0.9, up: 0 }); shake(player, 1, 0.4);
      for (const e of help.near({ x: c.x, y: o.y + 1, z: c.z }, 6.5)) { help.deal(e, base * 3); if (spent(e)) { help.deal(e, base * 4); motes(dim, "jt", "burst", { ...e.location, y: e.location.y + 1 }, { n: 16, r: 3, size: 0.5, life: 0.6 }); } try { hurl(e, back, 0.5, 0.25); } catch { /* gone */ } }
      after(5, () => { const p = on(-6); motes(dim, "jt", "rubble", p, { n: 12, sp: 9, size: 0.45, life: 1.1 }); motes(dim, "jt", "ring", p, { n: 16, r0: 0.6, r1: 6, size: 0.5, life: 0.6, h: 0.8 }); });      // (the paw finds the ground)
    });
    after(TIGER.roar, () => { const p = on(-7, 0.12); sfx(player, "bw.el_roar", 1, 0.8); shake(player, 0.7, 0.7); piece(dim, "ring", p, { x: 0, y: 1, z: 0 }, 0, 9, 0.5); for (let q = 0; q < 3; q++) after(q * 4, () => motes(dim, "jt", "ring", p, { n: 26, r0: 1, r1: 11 + 2 * q, size: 0.5, life: 0.8, h: 0.9 })); for (const e of help.near(p, 9)) effect(e, "slowness", 40, 2); });      // (the roar goes out over the ground in three rings)
    // it has done: it gathers, springs over them all, and the wind takes it apart in the air
    after(TIGER.off - 1, () => { sfx(player, "bw.swing_heavy", 1, 0.5); shake(player, 0.4, 0.25); motes(dim, "jt", "ring", on(2), { n: 18, r0: 0.8, r1: 6, size: 0.55, life: 0.6, h: 0.8 }); for (let q = 0; q < 8; q++) { const a = q * 0.785; piece(dim, "dust", on(2, 0.1), { x: Math.cos(a), y: 0.2, z: Math.sin(a) }, rnd(3, 5), rnd(1.0, 1.5), 0.7); } });
    for (let k = 6; k <= TIGER.gone - TIGER.off; k += 2) after(TIGER.off + k, () => { const s = k / 20, p = on(-21.8 * s, 5 + 45 * s - 28 * s * s); motes(dim, "jt", "burst", p, { n: k > 10 ? 16 : 5, r: 5, size: 0.42, life: 1.4, lo: -0.4, up: 2 }); if (k > 12) motes(dim, "jt", "fall", { ...p, y: o.y }, { n: 6, dur: 0.6, r: 3.5, h: p.y - o.y, v: 1.4, size: 0.34, life: 2.4 }); if (k === 14) sfx(player, "bw.el_swish", 0.9, 0.45); });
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

/**
 * ⑤ 천조파산 (The Talons of Heaven; the art modifier + jump, v6.29): the wielder springs up and hangs over the field. Out of the sky beyond the foes come three claws, eleven blocks long (bw:tiger_talons,
 * tools/leap3d.py): they strike and are dragged back through the ground, from the right; and three more from the left, across them. The earth opens after them (bw:tiger_gorge), and whoever is there is
 * dragged along to the one place where the two rakes cross: and on that the wielder comes straight down, and the ground is flung up round it (bw:tiger_upheaval). It gathers what is scattered, then breaks it.
 */
const TALON = { first: 4, second: 11, strike: 10, drag: 12, end: 25, falls: 38, down: 42 };       // (ticks: the two sets are called; and from each call: they strike, are dragged, are there: tools/leap3d.py; the wielder falls, is down)
export function talons(player, st, help, base) {
  const dim = player.dimension, f = { ...facing(player), y: 0 }, r = rightOf(f), o = { ...player.location }, t0 = system.currentTick, on = fn => () => { if (alive(player) && player.dimension.id === dim.id) fn(); };
  let room = 19; for (let k = 3; k <= 19; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 2.5, z: o.z + f.z * k })) { room = Math.max(6, k - 1); break; }      // (indoors all of it is drawn in)
  let roof = 16; for (let y = 3; y <= 16; y++) if (solidAt(dim, { x: o.x, y: o.y + y, z: o.z })) { roof = y; break; }
  const fit = Math.max(0.4, Math.min(1, room / 19, roof / 13)), Z = 4 * fit, c = { x: o.x + f.x * 5 * Math.max(0.7, fit), y: o.y, z: o.z + f.z * 5 * Math.max(0.7, fit) }; c.y = groundY(dim, { ...c, y: o.y + 1 }, 6);
  plant(player, TALON.down + 8); lift(player, true); action(player, st, "tiger.fall", t0); st.busyUntil = Math.max(st.busyUntil, t0 + TALON.down + 8); st.iframeUntil = Math.max(st.iframeUntil ?? 0, t0 + TALON.down + 10);
  effect(player, "resistance", 60, 3); effect(player, "slow_falling", TALON.falls, 0); knock(player, f, 0, roof < 9 ? 0.5 : 1.1);
  slam(dim, o, 0.6); motes(dim, "jt", "vortex", o, { n: 40, dur: 1.2, r: 3, h: 8, w: 360, size: 0.42, life: 1, taper: 0.2 }); sfx(player, "bw.clash", 1, 0.45); sfx(player, "bw.el_roar", 0.9, 0.6); shake(player, 0.6, 0.35);
  const rake = (sd, first) => {
    const a = sd * 38 * Math.PI / 180, d = { x: f.x * Math.cos(a) + r.x * Math.sin(a), y: 0, z: f.z * Math.cos(a) + r.z * Math.sin(a) }, s = rightOf(d), struck = new Set(), at = (z, x = 0) => ({ x: c.x + d.x * z * fit + s.x * x * fit, y: c.y, z: c.z + d.z * z * fit + s.z * x * fit });      // (`z` blocks out from where they meet, `x` aside)
    spawn3d(dim, "tiger_talons", c, Z, { yaw: yawOf(d), keep: true }); spawn3d(dim, "tiger_gorge", c, Z, { yaw: yawOf(d), keep: true });
    for (let q = 0; q < 8; q += 2) after(q, on(() => motes(dim, "jt", "burst", { ...at(14.5), y: c.y + (20 - q) * fit }, { n: 10, r: 7, size: 0.5, life: 0.8, lo: -0.5, up: -3 })));
    after(TALON.strike - 3, on(() => sfx(player, "bw.swing_heavy", 1, 0.36)));
    after(TALON.strike, on(() => {
      const g = at(14.5); sfx(player, "bw.clash", 1, 0.32); sfx(player, "bw.el_shatter", 1, 0.4); shake(player, 1, 0.45); grand(dim, "jt", g, 12 * fit); blaze(dim, "jt", { ...g, y: g.y + 1 }, 5 * fit); beastShock(dim, "tiger", g, 6 * fit);
      for (const x of [-3.7, 0, 3.7]) { const p = at(14.5, x); motes(dim, "jt", "rubble", p, { n: 12, sp: 14, size: 0.5, life: 1.4, lo: 0.8 }); starburst(dim, { ...p, y: p.y + 0.8 }, 3.4 * fit, [1, 0.95, 0.85]); }
      for (const e of help.near({ ...g, y: g.y + 1 }, 6)) { if (!alive(e)) continue; help.deal(e, base * 0.7); }
    }));
    const N = TALON.end - TALON.drag; for (let k = 0; k <= N; k++) after(TALON.drag + k, on(() => {
      const u = k / N, z = 14.5 - 11.2 * u * u * (3 - 2 * u), g = at(z);                                   // (as they come)
      if (k % 2 === 0) for (const x of [-3.7, 0, 3.7]) { const p = at(z, x); motes(dim, "jt", "spark", { ...p, y: p.y + 0.5 }, { n: 4, sp: 12, size: 0.42, life: 0.6, lo: 0.5 }); if (k % 4 === 0) motes(dim, "jt", "rubble", p, { n: 4, sp: 10, size: 0.42, life: 1.1, lo: 0.8 }); }
      if (k % 4 === 1) { sfx(player, "bw.el_shatter", 0.8, 0.42 + 0.02 * k); shake(player, 0.45, 0.22); motes(dim, "jt", "smoke", g, { n: 4, r: 4, h: 3, size: 0.8, life: 1.4 }); }
      for (const e of help.near({ x: g.x + d.x * 3, y: c.y + 1.5, z: g.z + d.z * 3 }, 9.5 * Math.max(0.6, fit))) {
        if (!alive(e)) continue; const q = { x: e.location.x - c.x, z: e.location.z - c.z }, out = (q.x * d.x + q.z * d.z) / fit, side = (q.x * s.x + q.z * s.z) / fit, l0 = Math.hypot(q.x, q.z); if (!(k === N && l0 < 5) && (out < z - 1.6 || Math.abs(side) > 6.4)) continue;
        if (!struck.has(e.id)) { struck.add(e.id); help.deal(e, base * 1.3); effect(e, "slowness", 50, 2); motes(dim, "jt", "spark", { ...e.location, y: e.location.y + 1 }, { n: 8, sp: 9, size: 0.36, life: 0.5 }); }
        const l = Math.hypot(q.x, q.z); after(1, () => { if (alive(e) && l > 1.4) hurl(e, { x: -q.x / l, z: -q.z / l }, Math.min(1.25, 0.25 + 0.10 * l), 0.06); });        // (dragged along to where the rakes meet)
      }
    }));
  };
  after(TALON.first, on(() => rake(1))); after(TALON.second, on(() => rake(-1)));
  // whoever has been dragged there is held till the wielder is
  for (let k = TALON.second + TALON.end - 4; k < TALON.down; k += 2) after(k, on(() => { for (const e of help.near({ ...c, y: c.y + 1 }, 7)) { const q = { x: c.x - e.location.x, z: c.z - e.location.z }, l = Math.hypot(q.x, q.z); if (l > 1.6) hurl(e, { x: q.x / l, z: q.z / l }, 0.3, 0.02); } }));
  after(TALON.falls - 8, on(() => { sfx(player, "bw.el_roar", 1, 0.75); motes(dim, "jt", "ring", { ...c, y: c.y + 0.1 }, { n: 28, r0: 9 * fit, r1: 1.5, size: 0.5, life: 0.5, h: 1 }); motes(dim, "jt", "vortex", c, { n: 30, dur: 0.5, r: 4 * fit, h: 9 * fit, w: 420, size: 0.4, life: 0.6 }); }));
  after(TALON.falls, () => { if (!alive(player)) { lift(player, false); return; } try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); const l = player.location; knock(player, f, Math.min(1, Math.max(0, (c.x - l.x) * f.x + (c.z - l.z) * f.z - 2) * 0.25), -3); });
  after(TALON.down, on(() => {
    spawn3d(dim, "tiger_upheaval", c, Z, { yaw: yawOf(f), keep: true }); sfx(player, "bw.clash", 1, 0.28); sfx(player, "bw.el_shatter", 1, 0.3); try { dim.playSound("random.explode", c, { volume: 1, pitch: 0.55 }); } catch { /* */ } shake(player, 1.5, 0.9);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.97, blue: 0.88 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.25 } }); } catch { /* */ }
    const near = new Set(); for (const e of help.near({ ...c, y: c.y + 1 }, 7)) { if (!alive(e)) continue; near.add(e.id); help.deal(e, base * 4.2); after(1, () => { if (alive(e)) hurl(e, away(o, e.location) ?? f, 0.5, 0.95); }); if (alive(e) && !UNSTOPPABLE.has(e.typeId)) try { stun(e, 30); } catch { /* gone */ } }
    for (const e of help.near({ ...c, y: c.y + 1 }, 13)) if (alive(e) && !near.has(e.id)) { help.deal(e, base * 1.8); hurl(e, away(c, e.location) ?? f, 0.9, 0.6); }
    grand(dim, "jt", c, 15 * fit); after(4, () => grand(dim, "jt", c, 21 * fit)); blaze(dim, "jt", { ...c, y: c.y + 1.4 }, 7 * fit); starburst(dim, { ...c, y: c.y + 1 }, 9 * fit, [1, 0.95, 0.85]); beastShock(dim, "tiger", c, 9 * fit);
    motes(dim, "jt", "rubble", c, { n: 40, sp: 20, size: 0.6, life: 1.7, lo: 0.7 }); motes(dim, "jt", "smoke", c, { n: 14, r: 9 * fit, h: 5, size: 0.9, life: 2 }); motes(dim, "jt", "burst", { ...c, y: c.y + 2 }, { n: 30, r: 13 * fit, size: 0.6, life: 1.1, lo: 0.1, up: 1 });
    // and the mountain runs on from it, three ways
    for (const q of [-0.72, 0, 0.72]) after(3 + (q ? 2 : 0), on(() => { const d = { x: f.x * Math.cos(q) + r.x * Math.sin(q), y: 0, z: f.z * Math.cos(q) + r.z * Math.sin(q) }; colossus(dim, "tiger_ridge", { x: c.x + d.x * 5 * fit, y: c.y, z: c.z + d.z * 5 * fit }, (q ? 2 : 2.7) * fit, d, 7.5); }));
    after(4, () => tigerClaw(player, null, 3, { base: { x: c.x, y: c.y, z: c.z }, face: f, ang: -90, size: 2.4 * fit, y: 2.4 }));
  }));
  for (const k of [22, 30, 38]) after(TALON.down + k, on(() => { motes(dim, "jt", "vortex", c, { n: 30, dur: 0.9, r: (4 + (k - 22) / 3) * fit, h: 10 * fit, w: 220, size: 0.38, life: 1.3, taper: 0.7 }); motes(dim, "jt", "fall", c, { n: 24, dur: 1, r: 11 * fit, h: 9 * fit, v: 1.3, size: 0.32, life: 2.6 }); }));      // (and goes to gold dust)
}
