// The Ravener's brain: a four-armed beast. It does not fence - it overwhelms. It rakes with all four claws, pounces on
// whoever backs away or dodges, tears the ground open at range, and answers being surrounded (or a turtle behind a guard)
// with a slam that shakes everything around it. Below half health it roars and everything gets faster and wider.
import { world } from "@minecraft/server";
import { getState } from "./state.js";
import { isStunned } from "./status.js";
import { CFG } from "./config.js";
import { BEAST, startMobMove, isFree, mobStrike } from "./mobs.js";
import { now, alive, flat, facing, rightOf, knock, sfx, effect, health, shake, after, starburst, streak, ring, embers } from "./util.js";

const VOID = { main: [0.78, 0.22, 1], alt: [1, 0.5, 0.9], deep: [0.22, 0, 0.36] };
const RAGE = { main: [1, 0.1, 0.45], alt: [1, 0.6, 0.15], deep: [0.4, 0, 0.1] };          // second phase
const UP = { x: 0, y: 1, z: 0 };
// claw strokes: `k` parallel marks; the planes alternate so the four rakes cross each other
const claw = (t, n, c, r, k = 3, s = 200) => ({ t, n, c, r, k, s });

const MOVES = {
  // four rakes, one from each arm
  rend:   { anim: "rv.rend", hits: [6, 10, 14, 18], total: 28, range: 4.2, mult: 0.4, high: true, lunge: { t: 3, f: 0.7 }, noStuck: true,
            vfx: [claw(5, [0.3, -1, 0], [0, 2.1, 0.6], 3.3), claw(9, [0.3, 1, 0], [0, 2.1, 0.6], 3.3), claw(13, [-0.2, -1, 0], [0, 1.3, 0.6], 2.9), claw(17, [-0.2, 1, 0], [0, 1.3, 0.6], 2.9)] },
  // the upper pair crosses in an X, the lower pair rakes up through it
  cross:  { anim: "rv.cross", hits: [9, 12], total: 20, range: 4.4, mult: 0.75, heavy: true, lunge: { t: 6, f: 0.9 },
            vfx: [claw(8, [0.7, -0.7, 0], [0, 2, 0.8], 3.6, 4), claw(8, [0.7, 0.7, 0], [0, 2, 0.8], 3.6, 4), claw(11, [1, 0, 0], [0, 1.4, 0.9], 3.2, 2)] },
  pounce: { anim: "rv.pounce", hit: 13, total: 24, range: 4.2, mult: 1.3, heavy: true, cone: 0.5, lunge: { t: 6, f: 2.5, up: 0.5 },
            vfx: [claw(12, [1, 0.15, 0], [0, 1.6, 0.8], 3.6, 4), claw(12, [1, -0.15, 0], [0, 1.6, 0.8], 3.6, 4)] },
  slam:   { anim: "rv.slam", hit: 15, total: 30, range: 5.0, arc: 360, mult: 1.4, heavy: true, rest: 10, noStuck: true },
  rift:   { anim: "rv.rift", hits: [], total: 30, rest: 8 },
  roar:   { anim: "rv.roar", hits: [], total: 32, rest: 2 },
};
// Its patterns: fixed strings, each ending in a recovery (ticks) that is the player's opening.
const S = (id, rest, ...steps) => ({ id, rest, steps });
const STRINGS = {
  close: [S("maul", 20, "rend", "cross"), S("crush", 26, "cross", "slam"), S("swat", 14, "rend")],
  mid: [S("hunt", 18, "pounce", "rend"), S("tear", 16, "rift")],
  far: [S("stalk", 18, "rift", "pounce"), S("spring", 14, "pounce")],
};
const brains = new Map();
const brainOf = m => { let b = brains.get(m.id); if (!b) { b = { next: now() + 20, phase: 1, follow: null }; brains.set(m.id, b); } return b; };
const themeOf = b => (b.phase === 2 ? RAGE : VOID);
const damageOf = mob => { try { const d = mob.getComponent("minecraft:attack")?.damage; return typeof d === "number" ? d : 9; } catch { return 9; } };
const at = (l, y = 0) => ({ x: l.x, y: l.y + y, z: l.z });
const playersNear = (mob, r) => { try { return mob.dimension.getPlayers({ location: mob.location, maxDistance: r }); } catch { return []; } };

function act(mob, target, b, name, wait, extra = {}) {
  const move = { ...MOVES[name], theme: themeOf(b), ...extra };
  move.rest = wait;                      // mid-string: no pause. After a string: a recovery
  const cur = startMobMove(mob, target, damageOf(mob), move);
  b.next = now() + move.total + wait; b.last = name; b.cur = cur;
  return cur;
}

/** The slam: rings race outward along the ground and everything nearby shakes. In the second phase there is an aftershock. */
function slam(mob, target, b, wait, crush = false) {
  const th = themeOf(b), two = b.phase === 2;
  const cur = act(mob, target, b, "slam", wait, { unblockable: crush, ...(two ? { hits: [15, 23], range: 5.8 } : {}) });
  const pre = cur ? cur.until - now() - 30 - wait : 0;            // its preparation comes first
  const wave = (reach, big) => {
    if (!cur || cur.cancelled || !alive(mob)) return;
    const l = mob.location, dim = mob.dimension;
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(l, 0.12), UP, reach * (0.45 + 0.3 * i), 0.5, i % 2 ? th.alt : th.main));
    starburst(dim, at(l, 0.4), big ? 6 : 4, th.main);
    for (let i = 0; i < 10; i++) { const a = i * 0.628; embers(dim, { x: l.x + Math.cos(a) * reach * 0.6, y: l.y + 0.3, z: l.z + Math.sin(a) * reach * 0.6 }, i % 2 ? th.main : th.alt); }
    for (let i = 0; i < 8; i++) { const a = i * 0.785; streak(dim, { x: l.x + Math.cos(a) * reach * 0.5, y: l.y + 0.2, z: l.z + Math.sin(a) * reach * 0.5 }, { x: Math.cos(a), y: 0.12, z: Math.sin(a) }, reach * 0.8, th.alt); }
    sfx(mob, "bw.thud", 1, big ? 0.5 : 0.65); sfx(mob, "bw.clash", 0.7, 0.5);
    for (const p of playersNear(mob, reach + 5)) shake(p, big ? 1.1 : 0.8, 0.3);
  };
  after(pre + 15, () => wave(5.0 * CFG.HIT_SCALE, false));
  if (two) after(pre + 23, () => wave(5.8 * CFG.HIT_SCALE, true));
  return { cur, pre };
}

/** Gashes that run along the ground from `o` in each of `angles` (radians from `aim`), hurting what stands in a lane. */
function tears(mob, o, aim, angles, th, damage, reach = 12) {
  const dim = mob.dimension, struck = new Set();
  for (const a of angles) {
    const dir = { x: aim.x * Math.cos(a) - aim.z * Math.sin(a), z: aim.x * Math.sin(a) + aim.z * Math.cos(a) }, side = rightOf(dir);
    for (let i = 1; i <= reach; i++) after(i, () => {
      const c = { x: o.x + dir.x * (1.2 + i * 1.1), y: o.y, z: o.z + dir.z * (1.2 + i * 1.1) };
      for (const k of [-0.6, -0.2, 0.2, 0.6])
        streak(dim, { x: c.x + side.x * k, y: c.y + 0.3, z: c.z + side.z * k }, { x: dir.x, y: 0.3, z: dir.z }, 1.6, (i + (k > 0)) % 2 ? th.main : th.alt);
      embers(dim, at(c, 0.4), th.alt);
      if (i % 3 === 0) ring(dim, at(c, 0.12), UP, 1.0, 0.3, th.main);
      let near = [];
      try { near = dim.getEntities({ location: c, maxDistance: 1.1 }); } catch { return; }      // the lane is as wide as it looks
      for (const e of near) {
        if (e.id === mob.id || struck.has(e.id) || !alive(e) || Math.abs(e.location.y - c.y) > 2.2) continue;
        struck.add(e.id);
        if (alive(mob)) mobStrike(mob, e, damage);
      }
    });
  }
}

/** The rift: the claws tear the ground and the tear runs ahead as four glowing gashes, hurting what stands in its way. */
function rift(mob, target, b, wait) {
  const th = themeOf(b), cur = act(mob, target, b, "rift", wait), damage = damageOf(mob) * 0.9;
  const pre = cur ? cur.until - now() - 30 - wait : 0;
  after(pre + 12, () => {
    if (!cur || cur.cancelled || !alive(mob) || isStunned(mob.id)) return;
    const aim = (alive(target) && flat({ x: target.location.x - mob.location.x, z: target.location.z - mob.location.z })) || facing(mob);
    sfx(mob, "bw.swing_heavy", 1, 0.6); sfx(mob, "bw.thud", 0.8, 0.9);
    tears(mob, at(mob.location), aim, b.phase === 2 ? [-0.38, 0, 0.38] : [0], th, damage);      // enraged: three tears, fanned out
  });
}

/**
 * The ultimate, "Cataclysm". It sinks into a crouch with all four claws gathered at its chest while the air is drawn
 * in around it (almost two seconds in which a heavy blow or an art breaks it off); then it slams, and the ground
 * tears open in eight directions at once.
 */
function ultimate(mob, target, b, t) {
  b.ultAt = t; b.queue = null;
  const th = themeOf(b), dim = mob.dimension;
  b.ult = startMobMove(mob, target, 0, { anim: "rv.charge", hits: [], total: 36, pre: 0, rest: 0, heavy: true });
  b.script = true; b.next = t + 36;
  sfx(mob, "bw.thud", 1, 0.4);
  for (let i = 0; i < 7; i++) after(i * 5, () => {
    if (!b.ult || b.ult.cancelled || !alive(mob)) return;
    const l = mob.location;
    ring(dim, at(l, 0.12), UP, 7 - i * 0.9, 0.3, i % 2 ? th.alt : th.main);                       // the air drawn in
    starburst(dim, at(l, 1.9), 1.5 + i * 0.6, th.main);                                           // and gathered at its chest
    for (let k = 0; k < 4; k++) { const a = i * 0.7 + k * 1.57, r = 5 - i * 0.6; embers(dim, { x: l.x + Math.cos(a) * r, y: l.y + 0.4 + i * 0.2, z: l.z + Math.sin(a) * r }, th.alt); }
    for (const p of playersNear(mob, 12)) shake(p, 0.15 + i * 0.08, 0.3);
  });
}
function cataclysm(mob, target, b) {
  b.script = false;
  const th = themeOf(b), { cur, pre } = slam(mob, target, b, 24);
  after(pre + 15, () => {
    if (!cur || cur.cancelled || !alive(mob)) return;
    const f = facing(mob);
    tears(mob, at(mob.location), f, [0, 0.785, 1.571, 2.356, 3.142, 3.927, 4.712, 5.498], th, damageOf(mob) * 0.9, 10);
  });
}

/** Half health: it roars. Whoever stands near is thrown back, and from here on it is faster and its moves are wider. */
function enrage(mob, target, b) {
  b.phase = 2;
  act(mob, target, b, "roar", 0);
  effect(mob, "speed", 20 * 600, 0); effect(mob, "resistance", 34, 1);
  after(10, () => {
    if (!alive(mob)) return;
    const l = mob.location, dim = mob.dimension;
    sfx(mob, "bw.clash", 1, 0.45); sfx(mob, "bw.thud", 1, 0.45);
    for (let i = 0; i < 4; i++) after(1 + i * 4, () => { if (alive(mob)) { ring(dim, at(mob.location, 1.6), UP, 2.5 + i * 2, 0.6, i % 2 ? RAGE.alt : RAGE.main); starburst(dim, at(mob.location, 2.4), 5, RAGE.main); } });
    for (let i = 0; i < 8; i++) embers(dim, { x: l.x, y: l.y + 0.5 + i * 0.3, z: l.z }, RAGE.alt);
    for (const p of playersNear(mob, 7)) {
      const away = flat({ x: p.location.x - l.x, z: p.location.z - l.z }) ?? facing(mob);
      knock(p, away, 1.7, 0.42); shake(p, 1.2, 0.6);
    }
  });
}

function think(mob, target, t) {
  const b = brainOf(mob), hc = health(mob);
  if (b.phase === 2 && t % 6 === 0) { const l = mob.location; embers(mob.dimension, { x: l.x, y: l.y + 2, z: l.z }, RAGE.main); }
  if (isStunned(mob.id)) { b.script = false; return; }
  if (hc && b.phase === 1 && hc.currentValue <= hc.effectiveMax * 0.5 && isFree(mob)) { enrage(mob, target, b); return; }
  if (b.script && b.ult?.cancelled) b.script = false;              // broken off: the ultimate is lost
  if (!isFree(mob) || t < b.next) return;
  if (b.script) { cataclysm(mob, target, b); return; }
  const dx = target.location.x - mob.location.x, dz = target.location.z - mob.location.z, dist = Math.hypot(dx, dz);
  if (dist > 16 || Math.abs(target.location.y - mob.location.y) > 4) return;
  if (CFG.BOSS_ULT && b.phase === 2 && hc && t - (b.ultAt ?? -9999) > CFG.ULT_COOLDOWN && dist < 12) { ultimate(mob, target, b, t); return; }
  const st = getState(target), f = facing(mob);
  const pause = n => Math.round(n * (b.phase === 2 ? 0.55 : 1));
  const behind = dist > 0.5 && (dx * f.x + dz * f.z) / dist < -0.2;
  const crowd = playersNear(mob, 5.4).length;
  const guardFor = st.guarding ? t - st.guardStart : 0;
  const fled = t - (st.dodgeAt ?? -999) < 14;                       // the prey just dodged away
  const roll = Math.random();

  // a string in progress is carried through - unless it was beaten out of it, or the prey got away from the close steps
  if (b.queue?.length) {
    if (b.cur?.cancelled || (dist > 7.5 && b.queue[0] !== "rift" && b.queue[0] !== "pounce")) { b.queue = null; b.next = t + 10; return; }
    nextStep(mob, target, b); return;
  }
  // reads: surrounded, flanked, or facing a guard that will not drop - clear everything around it
  if (dist < 5.2 && (crowd >= 2 || behind)) { slam(mob, target, b, pause(22)); return; }
  if (guardFor > 16 && dist < 5.2) { slam(mob, target, b, pause(22), true); return; }       // this one a held guard does not stop
  // prey that dodges or backs off gets pounced on
  if (fled && dist > 2.5 && dist < 9) { b.queue = b.phase === 2 ? ["pounce", "cross"] : ["pounce"]; b.queueRest = pause(16); nextStep(mob, target, b); return; }
  if (dist > 4.2 && dist <= 8 && roll > 0.85) { b.next = t + 8; return; }                   // now and then it simply stalks closer
  const list = STRINGS[dist > 8 ? "far" : dist > 4.2 ? "mid" : "close"];
  let i = Math.min(list.length - 1, Math.floor(roll * list.length));
  if (list.length > 1 && list[i].id === b.lastString) i = (i + 1) % list.length;
  b.lastString = list[i].id; b.queue = list[i].steps.slice(); b.queueRest = pause(list[i].rest);
  if (b.phase === 2 && list[i].id !== "crush" && roll < 0.5) b.queue.push("slam");            // enraged: a slam on the end
  nextStep(mob, target, b);
}
function nextStep(mob, target, b) {
  const name = b.queue.shift(), wait = b.queue.length ? 0 : b.queueRest;
  if (name === "slam") slam(mob, target, b, wait); else if (name === "rift") rift(mob, target, b, wait); else act(mob, target, b, name, wait);
}

/** Runs every tick from main.js. Each beast fights the nearest player. */
export function tickBeasts(t) {
  if (t % 2) return;
  const best = new Map();
  for (const player of world.getAllPlayers()) {
    let near;
    try { near = player.dimension.getEntities({ location: player.location, maxDistance: 22, type: BEAST }); } catch { continue; }
    for (const mob of near) {
      if (!alive(mob)) continue;
      const d = Math.hypot(player.location.x - mob.location.x, player.location.z - mob.location.z), cur = best.get(mob.id);
      if (!cur || d < cur.d) best.set(mob.id, { mob, player, d });
    }
  }
  for (const { mob, player } of best.values()) { try { think(mob, player, t); } catch (err) { console.warn(`[Bladework] ravener: ${err}`); } }
  if (t % 400 === 0) for (const id of brains.keys()) if (!best.has(id)) brains.delete(id);
}
