// Stun ("기절"): anything that takes a lot of damage from a quick series of hits is stunned for a moment.
// A stunned target can be pierced once with a chest thrust, which lengthens the stun and opens it up to a combo.
import { UNSTOPPABLE } from "./config.js";
import { getState } from "./state.js";
import { action } from "./living.js";
import { now, alive, health, effect, sfx, facing, starburst, glow } from "./util.js";

export const STUN = {
  WINDOW: 80,          // damage taken within this many ticks counts as one "series of hits" (a full chain fits)
  PLAYER_DAMAGE: 12,   // series damage that stuns a player
  MOB_SHARE: 0.6,      // ...or this share of a mob's max health (at most 40); mobs under MOB_MIN_HEALTH are never stunned
  MOB_MIN_HEALTH: 30,
  BOSS_DAMAGE: 50,     // series damage that stuns a boss-class mob
  TICKS: 60,           // stun length (3 s)
  PIERCE_BONUS: 20,    // extra stun when the chest thrust lands (1 s)
  IMMUNITY: 100,       // no new stun for this long after one ends
  HIT_LOCK: 10,        // a player who was just hit cannot attack for this long (0.5 s)
};

const recent = new Map();     // id -> [{t, dmg}]
const stunned = new Map();    // id -> {entity, until, pierced}
const immune = new Map();     // id -> tick

const isPlayer = e => e.typeId === "minecraft:player";
export const isStunned = id => (stunned.get(id)?.until ?? -1) > now();

function redScreen(player, seconds) {
  try {      // flashes red and clears as the stun runs out
    player.camera.fade({ fadeColor: { red: 0.75, green: 0, blue: 0 }, fadeTime: { fadeInTime: 0.12, holdTime: 0, fadeOutTime: seconds } });
  } catch { /* camera API unavailable */ }
}
function hold(entity, ticks) {
  if (isPlayer(entity)) effect(entity, "slowness", ticks, 4);
  else { effect(entity, "slowness", ticks, 255); effect(entity, "weakness", ticks, 255); }
}

export function stun(entity, ticks = STUN.TICKS) {
  const t = now();
  stunned.set(entity.id, { entity, until: t + ticks, pierced: false });
  recent.delete(entity.id);
  hold(entity, ticks);
  sfx(entity, "random.anvil_land", 0.5, 0.6);
  if (!isPlayer(entity)) return;
  const st = getState(entity);
  st.stunUntil = t + ticks; st.cur = null; st.guarding = false;
  redScreen(entity, ticks / 20);
  try {
    entity.onScreenDisplay.setTitle({ translate: "bw.msg.stun" }, { fadeInDuration: 0, stayDuration: ticks - 8, fadeOutDuration: 8, subtitle: { translate: "bw.msg.stun.sub" } });
  } catch { /* title unavailable */ }
  action(entity, st, "onehand.stun", t);
}

/** Counts a hit towards a stun. Returns true when this hit caused one. */
export function noteDamage(target, amount) {
  const t = now(), id = target.id;
  if (!alive(target) || isStunned(id) || t < (immune.get(id) ?? -1)) return false;
  const list = (recent.get(id) ?? []).filter(h => t - h.t <= STUN.WINDOW);
  list.push({ t, dmg: amount }); recent.set(id, list);
  const total = list.reduce((sum, h) => sum + h.dmg, 0);
  const max = health(target)?.effectiveMax ?? 20;
  if (!isPlayer(target) && max < STUN.MOB_MIN_HEALTH) return false;      // small mobs simply die; they are not worth a stun
  // bosses (warden, wither, ...) can be stunned too, but it takes more
  const need = isPlayer(target) ? STUN.PLAYER_DAMAGE : UNSTOPPABLE.has(target.typeId) ? STUN.BOSS_DAMAGE : Math.min(40, max * STUN.MOB_SHARE);
  if (total < need) return false;
  stun(target);
  return true;
}

/** A stunned target in front of the player: one not pierced yet, or (pierced = true) one already opened up by the thrust. */
export function stunnedTargetFor(player, pierced = false) {
  const t = now(), o = player.location, f = facing(player);
  let best = null, bestD = 5.5;
  for (const s of stunned.values()) {
    const e = s.entity;
    if (s.until <= t || s.pierced !== pierced || !alive(e) || e.id === player.id) continue;
    const dx = e.location.x - o.x, dz = e.location.z - o.z, d = Math.hypot(dx, dz);
    if (d > bestD || Math.abs(e.location.y - o.y) > 2.5) continue;
    if (d > 0.8 && (dx * f.x + dz * f.z) / d < 0.5) continue;
    best = e; bestD = d;
  }
  return best;
}

/** The chest thrust landed: the stun lasts longer, once. */
export function pierce(target) {
  const s = stunned.get(target.id), t = now();
  if (!s || s.pierced) return;
  s.pierced = true; s.until = Math.max(s.until, t) + STUN.PIERCE_BONUS;
  hold(target, s.until - t);
  if (isPlayer(target)) { getState(target).stunUntil = s.until; redScreen(target, (s.until - t) / 20); }
}

/** A red light burning in the chest of a stunned target: where the thrust goes. */
function heartLight(entity, t) {
  const l = entity.location, f = facing(entity), dim = entity.dimension;
  let y = l.y + 1.1;
  try { y = l.y + (entity.getHeadLocation().y - l.y) * 0.72; } catch { /* keep the default height */ }
  const beat = t % 12 < 6 ? 1 : 0.7;                              // pulses like a heartbeat
  for (const k of [0.32, -0.32]) {                                // seen from the front and from behind
    const at = { x: l.x + f.x * k, y, z: l.z + f.z * k };
    glow(dim, at, 0.55 * beat, 0.3, [1, 0.05, 0.05]);
    glow(dim, at, 0.22 * beat, 0.3, [1, 0.6, 0.5]);
  }
  if (t % 12 === 0) starburst(dim, { x: l.x + f.x * 0.32, y, z: l.z + f.z * 0.32 }, 0.9, [1, 0.1, 0.1]);
}

export function tickStatus() {
  const t = now();
  for (const [id, s] of stunned) {
    if (alive(s.entity) && s.until > t) {
      if (t % 3 === 0) heartLight(s.entity, t);
      continue;
    }
    stunned.delete(id); immune.set(id, t + STUN.IMMUNITY);
  }
  if (t % 200 === 0) {
    for (const [id, until] of immune) if (until < t) immune.delete(id);
    for (const [id, list] of recent) if (!list.some(h => t - h.t <= STUN.WINDOW)) recent.delete(id);
  }
}
