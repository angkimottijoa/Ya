// Mobs fight with motions too. When a humanoid mob is about to land its normal instant hit, that hit is cancelled and
// replaced by a move: a wind-up you can see, then a strike that only connects if you are still in reach and in front
// of it - so mob attacks can be dodged, guarded and parried like a player's. They also flinch, stagger and slump.
import { CFG } from "./config.js";
import { isStunned, setMobStunHandler } from "./status.js";
import { getState } from "./state.js";
import { action, STYLE } from "./living.js";
import { classify } from "./weapons.js";
import { now, alive, flat, facing, rightOf, knock, hurl, sfx, effect, after, starburst, clash } from "./util.js";

export const DUELIST = "bw:duelist";

/** Mobs whose models share the humanoid bones the animations use. */
export const HUMANOID = new Set([
  "minecraft:zombie", "minecraft:husk", "minecraft:drowned", "minecraft:zombie_villager_v2", "minecraft:zombie_villager",
  "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:skeleton", "minecraft:stray",
  "minecraft:bogged", "minecraft:wither_skeleton", "minecraft:vindicator", "minecraft:enderman", DUELIST,
]);
const ARMED = new Set([DUELIST, "minecraft:wither_skeleton", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:vindicator", "minecraft:zombie_pigman"]);

// hit: tick the strike lands; total: length of the move; range in blocks; mult: share of the mob's normal damage
const MOVES = {
  unarmed: [
    { anim: "mob.swipe_r", hit: 10, total: 18, range: 2.8, mult: 1.0 },
    { anim: "mob.swipe_l", hit: 10, total: 18, range: 2.8, mult: 1.0 },
    { anim: "mob.slam", hit: 14, total: 24, range: 3.0, mult: 1.4, heavy: true },
  ],
  armed: [
    { anim: "mob.cut_r", hit: 10, total: 20, range: 3.2, mult: 1.0 },
    { anim: "mob.cut_l", hit: 10, total: 20, range: 3.2, mult: 1.0 },
    { anim: "mob.chop", hit: 13, total: 24, range: 3.2, mult: 1.35, heavy: true },
  ],
};

MOVES.duelist = [...MOVES.armed, { anim: "mob.thrust", hit: 9, total: 19, range: 4.4, mult: 1.2 }];

const active = new Map();     // mob id -> { until, cancelled, move }
const duel = new Map();       // duelist id -> { parryAt, dodgeAt, dodgeUntil }
const duelOf = id => { let d = duel.get(id); if (!d) { d = { parryAt: -999, dodgeAt: -999, dodgeUntil: 0 }; duel.set(id, d); } return d; };
const playing = new Map();    // mob id -> token of the animation currently shown
let striking = false;
/** True while a mob's scripted strike is being dealt (so it is not intercepted again). */
export const isMobStrike = () => striking;

/** Plays one of the add-on's animations on a mob and hands it back to its own animations afterwards. */
export function mobAnim(mob, name, ticks) {
  const token = {};
  playing.set(mob.id, token);
  try { mob.playAnimation("animation.bw." + name, { blendOutTime: 0.15 }); } catch { return; }
  after(ticks, () => {
    if (playing.get(mob.id) !== token) return;        // something newer is playing
    playing.delete(mob.id);
    try { if (alive(mob)) mob.playAnimation("animation.bw.none", { blendOutTime: 0.15 }); } catch { /* gone */ }
  });
}

/** Read-only check, used before damage lands: should this mob's instant hit be replaced by a move? */
export function interceptMobHit(mob) {
  if (!CFG.MOB_MOVES || !HUMANOID.has(mob.typeId)) return null;
  if (isStunned(mob.id)) return "busy";               // stunned mobs cannot strike
  const cur = active.get(mob.id);
  return cur && now() < cur.until ? "busy" : "start";
}

/** Starts the mob's move against `target`; `damage` is what its normal hit would have dealt. */
export function startMobMove(mob, target, damage) {
  if (!alive(mob) || !alive(target)) return;
  const t = now(), set = MOVES[mob.typeId === DUELIST ? "duelist" : ARMED.has(mob.typeId) ? "armed" : "unarmed"];
  const move = set[Math.floor(Math.random() * set.length)];
  const cur = { until: t + move.total + 6, cancelled: false, move };
  active.set(mob.id, cur);
  if (active.size > 200) for (const [id, a] of active) if (a.until < t) active.delete(id);
  mobAnim(mob, move.anim, move.total);
  effect(mob, "slowness", move.hit + 2, 255);          // it commits to the blow
  const l = mob.location;
  starburst(mob.dimension, { x: l.x, y: l.y + 1.6, z: l.z }, move.heavy ? 1.6 : 1.0, move.heavy ? [1, 0.2, 0.1] : [1, 0.85, 0.4]);   // the tell
  sfx(mob, "bw.draw", 0.5, move.heavy ? 0.7 : 1.1);
  after(move.hit, () => {
    if (cur.cancelled || !alive(mob) || !alive(target) || isStunned(mob.id)) return;
    const dx = target.location.x - mob.location.x, dz = target.location.z - mob.location.z, d = Math.hypot(dx, dz);
    const f = facing(mob);
    const missed = d > move.range || Math.abs(target.location.y - mob.location.y) > 2.5 || (d > 0.8 && (dx * f.x + dz * f.z) / d < 0.1);
    if (missed) { if (move.heavy || mob.typeId === DUELIST) stuck(mob); return; }           // out of reach or behind it: the blow hits the ground
    sfx(mob, move.heavy ? "bw.swing_heavy" : "bw.swing", 0.9, move.heavy ? 0.8 : 1);
    striking = true;
    try { target.applyDamage(damage * move.mult, { cause: "entityAttack", damagingEntity: mob }); }
    catch { /* target gone */ }
    finally { striking = false; }
  });
}

/** The mob was hit: it flinches (or staggers), and a light wind-up is broken off. */
export function mobHit(mob, big) {
  if (!HUMANOID.has(mob.typeId) || isStunned(mob.id)) return;
  const cur = active.get(mob.id);
  if (cur && now() < cur.until && (big || !cur.move.heavy)) cur.cancelled = true;       // heavy blows are not interrupted by light hits
  if (cur && !cur.cancelled && now() < cur.until) return;                               // keep showing the wind-up
  if (big) mobAnim(mob, "onehand.stagger", 18); else mobAnim(mob, "onehand.hit", 6);
}

/** A stunned mob slumps and sways for as long as the stun lasts. */
export function mobStunned(mob, ticks) {
  if (!HUMANOID.has(mob.typeId)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  mobAnim(mob, "onehand.stun", ticks);
}

setMobStunHandler(mobStunned);

/** The blow went into the ground: the mob heaves at its weapon and wrenches it free - an opening. */
export function stuck(mob, ticks = 32) {
  if (!HUMANOID.has(mob.typeId) || !alive(mob) || isStunned(mob.id)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  active.set(mob.id, { until: now() + ticks, cancelled: true, move: { heavy: true } });
  mobAnim(mob, "mob.stuck", ticks);
  effect(mob, "slowness", ticks, 255); effect(mob, "weakness", ticks, 255);
  sfx(mob, "bw.thud", 0.9, 0.7);
}

// ---- the Duelist: it reads the player's attacks -------------------------------------------------------------------
const free = (mob, t) => !isStunned(mob.id) && !((active.get(mob.id)?.until ?? 0) > t);

/** A player starts a move near a duelist: it may slip out of the way (back or to a side). */
export function duelistsReact(player, t) {
  let near;
  try { near = player.dimension.getEntities({ location: player.location, maxDistance: 5.5, type: DUELIST }); } catch { return; }
  const f = facing(player);
  for (const e of near) {
    const d = duelOf(e.id);
    const dx = e.location.x - player.location.x, dz = e.location.z - player.location.z, gap = Math.hypot(dx, dz) || 1;
    if (!free(e, t) || t - d.dodgeAt < 50 || (dx * f.x + dz * f.z) / gap < 0.3 || Math.random() > CFG.DUELIST_DODGE) continue;
    d.dodgeAt = t; d.dodgeUntil = t + 9;
    const away = { x: dx / gap, z: dz / gap }, side = rightOf(away), roll = Math.random();
    const dir = roll < 0.5 ? away : roll < 0.75 ? side : { x: -side.x, z: -side.z };
    hurl(e, dir, 1.5, 0.18);
    mobAnim(e, roll < 0.5 ? "onehand.backstep" : roll < 0.75 ? "onehand.step_right" : "onehand.step_left", 8);
    sfx(e, "bw.swing", 0.7, 1.4);
  }
}
/** True while a duelist's dodge carries it clear of a blow. */
export const isMobDodging = mob => mob.typeId === DUELIST && (duel.get(mob.id)?.dodgeUntil ?? 0) > now();

/** A blow is about to land on a duelist: it may turn it aside, throwing the attacker off balance. Returns true if parried. */
export function duelistParry(mob, player, st) {
  if (mob.typeId !== DUELIST) return false;
  const t = now(), d = duelOf(mob.id);
  if (!free(mob, t) || t - d.parryAt < 45 || Math.random() > CFG.DUELIST_PARRY) return false;
  const f = facing(mob), dx = player.location.x - mob.location.x, dz = player.location.z - mob.location.z, gap = Math.hypot(dx, dz) || 1;
  if ((dx * f.x + dz * f.z) / gap < 0.2) return false;                    // only what it can see coming
  d.parryAt = t;
  mobAnim(mob, "onehand.parry", 9);
  const l = mob.location;
  clash(mob.dimension, { x: l.x + f.x * 0.9, y: l.y + 1.25, z: l.z + f.z * 0.9 });
  sfx(mob, "bw.clash", 1, 1.2);
  // the attacker reels: their move is broken and they cannot strike for a moment
  st.cur = null; st.hitLockUntil = Math.max(st.hitLockUntil, t + 14); st.busyUntil = Math.max(st.busyUntil, t + 10); st.combo = 0;
  const w = classify(player);
  if (w) action(player, st, STYLE[w.cls] + ".stagger", t);
  knock(player, { x: dx / gap, z: dz / gap }, 0.7, 0.1);
  return true;
}
