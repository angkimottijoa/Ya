// The Blademaster's brain. The game's own AI walks it to its target; this decides WHAT it does, by reading the fight:
// how far the player is, whether they are guarding, committed to a move, or backing away - and how hurt it is itself.
import { world } from "@minecraft/server";
import { getState } from "./state.js";
import { isStunned } from "./status.js";
import { CFG } from "./config.js";
import { MASTER, startMobMove, isFree, mobAnim, setMasterParryHandler } from "./mobs.js";
import { now, alive, flat, facing, rightOf, hurl, sfx, effect, health, after, starburst, streak, ring, embers } from "./util.js";

const GOLD = { main: [1, 0.8, 0.25], alt: [1, 1, 0.85], deep: [0.6, 0.35, 0.05] };
const BLOOD = { main: [1, 0.12, 0.18], alt: [1, 0.55, 0.2], deep: [0.4, 0, 0.05] };      // second phase
const R2L = [0.12, -1, 0], L2R = [0.12, 1, 0], OVER = [1, 0, 0];
const arc = (t, n, c, r, s = 200) => ({ t, n, c, r, s });
const line = (t, a, b) => ({ t, a, b });

const MOVES = {
  cutR:    { anim: "bm.cut_r", hit: 7, total: 14, range: 3.6, mult: 0.9, high: true, lunge: { t: 4, f: 0.6 }, vfx: [arc(5, R2L, [0, 1.25, 0.4], 2.9)] },
  cutL:    { anim: "bm.cut_l", hit: 6, total: 14, range: 3.6, mult: 0.9, high: true, lunge: { t: 3, f: 0.6 }, vfx: [arc(4, L2R, [0, 1.3, 0.4], 2.9)] },
  rush:    { anim: "bm.rush", hit: 9, total: 18, range: 4.6, mult: 1.2, line: 1.1, lunge: { t: 5, f: 2.6 }, vfx: [line(7, [0.25, 1.25, 0.6], [0.25, 1.25, 6])] },
  counter: { anim: "bm.counter", hit: 3, total: 10, range: 4.2, mult: 1.3, line: 1.1, pre: 3, lunge: { t: 1, f: 1.2 }, noStuck: true, vfx: [line(2, [0.25, 1.25, 0.6], [0.25, 1.25, 4.6])] },
  spin:    { anim: "bm.spin", hits: [8, 12], total: 23, range: 3.9, arc: 360, mult: 0.8, heavy: true, high: true, lunge: { t: 6, f: 0.9 },
             vfx: [arc(6, [0, -1, 0], [0, 1.2, 0], 3.4, 430), arc(10, [0.1, -1, 0], [0, 1.45, 0], 3.8, 430)] },
  leap:    { anim: "bm.leap", hit: 11, total: 23, range: 3.6, mult: 1.5, heavy: true, cone: 0.6, lunge: { t: 5, f: 1.7, up: 0.5 }, vfx: [arc(9, OVER, [0.2, 1.4, 0.7], 3.3, 150)] },
  // the guard-breaker: slow, announced in red, and no guard stops it - it has to be dodged
  breaker: { anim: "bm.break", hit: 16, total: 28, range: 3.8, mult: 1.3, heavy: true, unblockable: true, cone: 0.6, lunge: { t: 12, f: 0.8 }, rest: 10,
             vfx: [arc(14, OVER, [0.2, 1.5, 0.8], 3.8, 150)] },
};
const brains = new Map();
const brainOf = m => { let b = brains.get(m.id); if (!b) { b = { next: now() + 20, chain: 0, phase: 1, strafe: 0 }; brains.set(m.id, b); } return b; };

function act(mob, target, b, name, wait, extra = null) {
  const move = { ...MOVES[name], theme: b.phase === 2 ? BLOOD : GOLD, ...extra };
  if (wait === 0) move.rest = 0;                 // chained: the next cut follows without a pause
  let damage = 8;
  try { damage = mob.getComponent("minecraft:attack")?.damage ?? 8; } catch { /* default */ }
  const cur = startMobMove(mob, target, typeof damage === "number" ? damage : 8, move);
  b.next = now() + move.total + wait; b.last = name;
  return cur;
}

/** Vanishes in a streak of light and reappears behind its target. Returns false when there is no room there. */
function blink(mob, target, color) {
  const f = facing(target), from = mob.location, to = { x: target.location.x - f.x * 1.8, y: target.location.y, z: target.location.z - f.z * 1.8 };
  const d = { x: to.x - from.x, y: 0, z: to.z - from.z }, len = Math.hypot(d.x, d.z) || 1, dim = mob.dimension;
  starburst(dim, { x: from.x, y: from.y + 1, z: from.z }, 2.4, color.main);
  streak(dim, { x: (from.x + to.x) / 2, y: from.y + 1, z: (from.z + to.z) / 2 }, { x: d.x / len, y: 0, z: d.z / len }, len * 2.2, color.alt);
  let moved = false;
  try { moved = mob.tryTeleport(to, { facingLocation: target.location, checkForBlocks: true }); } catch { /* no room */ }
  if (!moved) return false;
  sfx(mob, "bw.swing_heavy", 1, 1.5);
  starburst(dim, { x: to.x, y: to.y + 1, z: to.z }, 2.4, color.main); ring(dim, { x: to.x, y: to.y + 0.1, z: to.z }, { x: 0, y: 1, z: 0 }, 1.8, 0.4, color.alt);
  return true;
}
/** Second phase only: the blink, already cutting as it arrives. */
function phantomStep(mob, target, b) {
  if (!blink(mob, target, BLOOD)) return false;
  act(mob, target, b, Math.random() < 0.5 ? "cutR" : "cutL", 6);
  return true;
}

/**
 * The ultimate, "Severing Light". It plants its feet and raises the blade while light gathers on it (a second and a
 * half in which a heavy blow or an art breaks it off); then it blinks behind its target three times, cutting each
 * time, and ends with the guard-breaker.
 */
function ultimate(mob, target, b, t) {
  b.ultAt = t; b.chain = 0;
  const th = b.phase === 2 ? BLOOD : GOLD, dim = mob.dimension;
  b.ult = startMobMove(mob, target, 0, { anim: "bm.charge", hits: [], total: 30, pre: 0, rest: 0, heavy: true });
  b.script = ["cutR", "cutL", "spin", "breaker"]; b.next = t + 30;
  sfx(mob, "bw.draw", 1, 0.5);
  for (let i = 0; i < 6; i++) after(i * 5, () => {
    if (!b.ult || b.ult.cancelled || !alive(mob)) return;
    const l = mob.location;
    ring(dim, { x: l.x, y: l.y + 0.12, z: l.z }, { x: 0, y: 1, z: 0 }, 5.5 - i * 0.8, 0.3, i % 2 ? th.alt : th.main);     // light closing in
    starburst(dim, { x: l.x, y: l.y + 2.7, z: l.z }, 1.2 + i * 0.5, th.main);                                             // and gathering on the blade
    embers(dim, { x: l.x, y: l.y + 1 + i * 0.3, z: l.z }, th.alt);
    if (i === 5) sfx(mob, "bw.clash", 1, 1.6);
  });
}
/** Carries out the next step of the ultimate. */
function ultStep(mob, target, b, dist) {
  const name = b.script.shift(), th = b.phase === 2 ? BLOOD : GOLD;
  if (name !== "breaker" || dist > 3.4) { if (blink(mob, target, th)) sfx(mob, "bw.swing_heavy", 1, 1.5); }
  act(mob, target, b, name, b.script.length ? 0 : 20, { pre: name === "breaker" ? 6 : 2 });
}

function think(mob, target, t) {
  const b = brainOf(mob), hc = health(mob);
  if (hc && b.phase === 1 && hc.currentValue <= hc.effectiveMax * 0.5) {      // half health: it stops holding back
    b.phase = 2; b.next = t + 16;
    const l = mob.location, dim = mob.dimension;
    ring(dim, { x: l.x, y: l.y + 0.1, z: l.z }, { x: 0, y: 1, z: 0 }, 5, 0.8, BLOOD.main); starburst(dim, { x: l.x, y: l.y + 1.2, z: l.z }, 5, BLOOD.main);
    for (let i = 0; i < 6; i++) embers(dim, { x: l.x, y: l.y + 1 + i * 0.2, z: l.z }, BLOOD.alt);
    sfx(mob, "bw.clash", 1, 0.5); sfx(mob, "bw.thud", 1, 0.5);
    effect(mob, "speed", 20 * 600, 0);
    mobAnim(mob, "onehand.parry", 10);
    return;
  }
  if (b.phase === 2 && t % 8 === 0) { const l = mob.location; embers(mob.dimension, { x: l.x, y: l.y + 1.2, z: l.z }, BLOOD.main); }   // it smoulders
  if (b.script?.length && (isStunned(mob.id) || b.ult?.cancelled)) b.script = null;        // broken off: the ultimate is lost
  if (isStunned(mob.id) || !isFree(mob) || t < b.next) return;
  const dx = target.location.x - mob.location.x, dz = target.location.z - mob.location.z, dist = Math.hypot(dx, dz);
  if (dist > 14 || Math.abs(target.location.y - mob.location.y) > 3) return;
  if (b.script?.length) { ultStep(mob, target, b, dist); return; }
  if (CFG.BOSS_ULT && hc && hc.currentValue <= hc.effectiveMax * 0.7 && t - (b.ultAt ?? -9999) > CFG.ULT_COOLDOWN && dist < 12) { ultimate(mob, target, b, t); return; }
  const st = target.typeId === "minecraft:player" ? getState(target) : null;
  const quick = b.phase === 2 ? 0.6 : 1;                         // shorter pauses once it is angry
  const pause = n => Math.round(n * quick);
  const guarding = !!st?.guarding, guardFor = guarding ? t - st.guardStart : 0;
  const committed = !!st && st.busyUntil - t > 5 && !!st.cur;   // the player is locked into a move of their own
  const roll = Math.random();

  // 1. a guard held too long is answered with the breaker
  if (guarding && guardFor > 16 && dist < 4.2) { b.chain = 0; act(mob, target, b, "breaker", pause(14)); return; }
  // 2. a player stuck in a long move is punished at once
  if (committed && dist < 4.4 && (st.cur.move.heavy || st.cur.isSkill) && roll < 0.8) { b.chain = 0; act(mob, target, b, "counter", pause(10)); return; }
  // 3. keep chaining while the chain is alive
  if (b.chain > 0 && dist < 4) {
    b.chain--;
    act(mob, target, b, b.chain === 0 && roll < 0.5 ? "spin" : b.last === "cutR" ? "cutL" : "cutR", b.chain > 0 ? 0 : pause(16));
    return;
  }
  // 4. otherwise choose by distance
  if (dist > 6.5) {                                             // far: close the gap, differently each time
    if (b.phase === 2 && roll < 0.45 && phantomStep(mob, target, b)) return;
    act(mob, target, b, roll < 0.6 ? "rush" : "leap", pause(12)); return;
  }
  if (dist > 3.8) { act(mob, target, b, roll < 0.45 ? "leap" : roll < 0.8 ? "rush" : "spin", pause(12)); return; }
  if (b.phase === 2 && guarding && roll < 0.5 && phantomStep(mob, target, b)) return;      // slip round a guard
  if (roll < 0.62) { b.chain = b.phase === 2 ? 2 : 1; act(mob, target, b, roll < 0.31 ? "cutR" : "cutL", 0); return; }
  if (roll < 0.82) { act(mob, target, b, "spin", pause(16)); return; }
  // close and nothing to exploit: circle the player instead of standing still
  const away = flat({ x: -dx, z: -dz }) ?? facing(mob), side = rightOf(away), s = (b.strafe = b.strafe ? -b.strafe : 1);
  hurl(mob, { x: side.x * s * 0.8 + away.x * 0.4, z: side.z * s * 0.8 + away.z * 0.4 }, 0.9, 0.08);
  mobAnim(mob, s > 0 ? "onehand.step_right" : "onehand.step_left", 8);
  b.next = t + pause(10);
}

// a parried player is answered immediately
setMasterParryHandler((mob, player) => {
  const b = brainOf(mob);
  b.chain = 0;
  if (alive(mob) && alive(player)) { b.next = now(); act(mob, player, b, "counter", 12); }
});

/** Runs every tick from main.js. */
export function tickMasters(t) {
  if (t % 2) return;
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    let near;
    try { near = player.dimension.getEntities({ location: player.location, maxDistance: 20, type: MASTER }); } catch { continue; }
    for (const mob of near) {
      if (seen.has(mob.id) || !alive(mob)) continue;
      seen.add(mob.id);
      try { think(mob, player, t); } catch (err) { console.warn(`[Bladework] blademaster: ${err}`); }
    }
  }
  if (t % 400 === 0) for (const id of brains.keys()) if (!seen.has(id)) brains.delete(id);
}
