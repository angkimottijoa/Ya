// Stun ("기절"): anything that takes a lot of damage from a quick series of hits is stunned for a moment.
// A stunned target can be pierced once with a chest thrust, which lengthens the stun and opens it up to a combo.
import { UNSTOPPABLE, TITANS } from "./config.js";
import { getState } from "./state.js";
import { action } from "./living.js";
import { setStunVeil } from "./overlay.js";
import { isRpgBoss } from "./rpg.js";
import { now, alive, health, effect, sfx, facing, starburst, glow, mark, ring } from "./util.js";

export const STUN = {
  // Every blow fills the target's stagger meter; at 100 it is stunned. A blow adds a flat amount plus more for the
  // share of health it took, so a rapid beating stuns anyone, and heavy damage does it sooner. The meter drains
  // again once the blows stop.
  PER_HIT: 16,
  PER_SHARE: 150,      // extra points for a blow that takes all of the target's health (40% of it = 60 points)
  MAX_ADD: 90,         // one blow alone never stuns
  DECAY_DELAY: 24,     // ticks without being hit before the meter starts to drain
  DECAY: 1.0,          // points per tick after that
  MOB_MIN_HEALTH: 30,  // mobs with less health than this are never stunned (they simply die)
  BOSS_ADD: 18,        // boss-class mobs: a fixed amount per blow (a full chain with every hit landing does it)
  TICKS: 80,           // stun length (4 s)
  PIERCE_BONUS: 20,    // extra stun when the chest thrust lands (1 s)
  IMMUNITY: 100,       // no new stun for this long after one ends
  HIT_LOCK: 22,        // a player who was just hit cannot attack for this long (1.1 s)
};

const recent = new Map();     // id -> { v: stagger meter, last: tick of the last blow }
const stunned = new Map();    // id -> {entity, until, pierced}
const immune = new Map();     // id -> tick

const isPlayer = e => e.typeId === "minecraft:player";
// set by mobs.js (which imports this module), so stunned mobs can be given their slump
let onMobStun = null;
export const setMobStunHandler = fn => { onMobStun = fn; };
export const isStunned = id => (stunned.get(id)?.until ?? -1) > now();

function hold(entity, ticks) {
  if (isPlayer(entity)) effect(entity, "slowness", ticks, 5);      // heavily bound, but not rooted to the spot
  else { effect(entity, "slowness", ticks, 255); effect(entity, "weakness", ticks, 255); }
}

/** Whether this can be stunned at all: a body with life in it. Not the add-on's own helpers (names and numbers in the air, a person to talk to, a chest), not what is dying already, not a giant or an Arcania boss (those only when their own stance breaks: `broken`). */
const HELPERS = ["bw_effect", "rpg_fx", "rpg_npc", "npc", "rpg_vchest", "rpg_crate", "rpg_ore"];
export function stunnable(e, broken = false) {
  if (!alive(e) || TITANS.has(e.typeId) || (!broken && isRpgBoss(e))) return false;
  if (isPlayer(e)) return true;
  const hp = health(e); if (!hp || hp.currentValue <= 0) return false;
  try { return !HELPERS.some(f => e.matches({ families: [f] })); } catch { return true; }
}
const breathing = e => { if (!alive(e)) return false; const hp = health(e); return !!hp && hp.currentValue > 0; };

export function stun(entity, ticks = STUN.TICKS, broken = false) {
  if (!stunnable(entity, broken)) return;
  const t = now();
  stunned.set(entity.id, { entity, until: t + ticks, pierced: false });
  recent.delete(entity.id);
  hold(entity, ticks);
  sfx(entity, "bw.thud", 1, 0.6); sfx(entity, "bw.clash", 0.7, 0.6);
  if (!isPlayer(entity)) { onMobStun?.(entity, ticks); return; }
  const st = getState(entity);
  st.stunUntil = t + ticks; st.cur = null; st.guarding = false;
  setStunVeil(st, true);                 // see-through red over the whole screen, with the notice
  action(entity, st, "onehand.stun", t);
}

/** Adds a blow (and the health it took) to the target's stagger meter. Returns true when this blow stunned it. */
export function noteDamage(target, amount, extra = 0) {
  const t = now(), id = target.id;
  if (isStunned(id) || t < (immune.get(id) ?? -1) || !stunnable(target)) return false;
  const boss = UNSTOPPABLE.has(target.typeId), max = health(target)?.effectiveMax ?? 20;
  if (!isPlayer(target) && !boss && max < STUN.MOB_MIN_HEALTH) return false;
  const m = recent.get(id) ?? { v: 0, last: t };
  m.v = Math.max(0, m.v - Math.max(0, t - m.last - STUN.DECAY_DELAY) * STUN.DECAY);      // drained while left alone
  m.v += (boss ? STUN.BOSS_ADD : Math.min(STUN.MAX_ADD, STUN.PER_HIT + STUN.PER_SHARE * amount / max)) + extra * (boss ? 0.4 : 1);   // extra: moves made to stagger (shield bash)
  m.last = t; recent.set(id, m);
  if (m.v < 100) return false;
  stun(target);
  return true;
}

/** A stunned target in front of the player: one not pierced yet, or (pierced = true) one already opened up by the thrust. */
export function stunnedTargetFor(player, pierced = false) {
  const t = now(), o = player.location, f = facing(player);
  let best = null, bestD = 5.5;
  for (const s of stunned.values()) {
    const e = s.entity;
    if (s.until <= t || s.pierced !== pierced || !breathing(e) || e.id === player.id) continue;
    const dx = e.location.x - o.x, dz = e.location.z - o.z, d = Math.hypot(dx, dz);
    if (d > bestD || Math.abs(e.location.y - o.y) > 2.5) continue;
    if (d > 0.8 && (dx * f.x + dz * f.z) / d < 0.5) continue;
    best = e; bestD = d;
  }
  return best;
}

/** Keeps a stunned target stunned for at least `ticks` more (used while a thrust is on its way). */
export function holdStun(target, ticks) {
  const s = stunned.get(target.id), t = now();
  if (!s || s.until >= t + ticks) return;
  s.until = t + ticks;
  hold(target, ticks);
  if (isPlayer(target)) getState(target).stunUntil = s.until;
  else onMobStun?.(target, ticks);
}

/** The chest thrust landed: the stun lasts longer, once. */
export function pierce(target) {
  const s = stunned.get(target.id), t = now();
  if (!s || s.pierced) return;
  s.pierced = true; s.until = Math.max(s.until, t) + STUN.PIERCE_BONUS;
  hold(target, s.until - t);
  if (!isPlayer(target)) onMobStun?.(target, s.until - t);
  if (isPlayer(target)) getState(target).stunUntil = s.until;
}

/** A stunned target is marked for the thrust: a red light blazing in its chest, a sigil over it, a red aura around it. */
function heartLight(entity, t) {
  const l = entity.location, f = facing(entity), dim = entity.dimension;
  let y = l.y + 1.1;
  try { y = l.y + (entity.getHeadLocation().y - l.y) * 0.72; } catch { /* keep the default height */ }
  const beat = t % 12 < 6 ? 1 : 0.72;                            // pulses like a heartbeat
  for (const k of [0.34, -0.34]) {                                // seen from the front and from behind
    const at = { x: l.x + f.x * k, y, z: l.z + f.z * k };
    glow(dim, at, 1.1 * beat, 0.3, [1, 0.02, 0.02]);              // wide red blaze
    glow(dim, at, 0.6 * beat, 0.3, [1, 0.1, 0.05]);
    glow(dim, at, 0.24 * beat, 0.3, [1, 0.75, 0.6]);              // hot core
  }
  if (t % 6 === 0) mark(dim, { x: l.x, y, z: l.z }, 0.62 * (t % 12 === 0 ? 1.12 : 1), 0.34);        // the sigil: strike here
  if (t % 12 === 0) {
    ring(dim, { x: l.x, y: l.y + 0.1, z: l.z }, { x: 0, y: 1, z: 0 }, 1.5, 0.55, [1, 0.05, 0.08]);   // aura rippling out at its feet
    starburst(dim, { x: l.x + f.x * 0.34, y, z: l.z + f.z * 0.34 }, 1.3, [1, 0.1, 0.1]);
  }
}

export function tickStatus() {
  const t = now();
  for (const [id, s] of stunned) {
    if (breathing(s.entity) && s.until > t) {                       // (what has died of it is not marked any longer: the light hung in the empty air)
      if (t % 3 === 0) heartLight(s.entity, t);
      continue;
    }
    stunned.delete(id); immune.set(id, t + STUN.IMMUNITY);
    if (alive(s.entity) && isPlayer(s.entity)) setStunVeil(getState(s.entity), false);
  }
  if (t % 200 === 0) {
    for (const [id, until] of immune) if (until < t) immune.delete(id);
    for (const [id, m] of recent) if (t - m.last > 200) recent.delete(id);
  }
}
