import { EntityDamageCause as C } from "@minecraft/server";
import { CFG, UNSTOPPABLE } from "./config.js";
import { CLASSES } from "./moves.js";
import { spend, flash } from "./state.js";
import { action, STYLE } from "./living.js";
import { HAS_BEFORE } from "./attack.js";
import { alive, flat, facing, rightOf, knock, sfx, effect, shake, health, clash } from "./util.js";

const BLOCKABLE = new Set([C.entityAttack, C.projectile, C.entityExplosion, C.blockExplosion]);
// Fallback path only: damage types the guard's resistance wrongly softens; the difference is given back.
const RESTORE = new Set([C.entityAttack, C.projectile, C.entityExplosion, C.blockExplosion, C.fall, C.fire,
  C.fireTick, C.lava, C.contact, C.anvil, C.fallingBlock, C.lightning, C.magma, C.freezing, C.flyIntoWall,
  C.stalactite, C.stalagmite, C.thorns, C.suffocation, C.drowning]);

/** Direction the player is steering, relative to where they look: forward | back | left | right | null. */
function steer(player) {
  const look = facing(player), right = rightOf(look);
  let fwd = 0, side = 0;
  try {
    const v = player.getVelocity();
    if (Math.hypot(v.x, v.z) > 0.03) { fwd = v.x * look.x + v.z * look.z; side = v.x * right.x + v.z * right.z; }
  } catch { /* keep zero */ }
  if (!fwd && !side) {
    try { const m = player.inputInfo.getMovementVector(); fwd = m.y; side = m.x; } catch { /* no input info */ }
  }
  if (Math.abs(fwd) < 0.02 && Math.abs(side) < 0.02) return null;
  if (Math.abs(fwd) >= Math.abs(side)) return fwd > 0 ? "forward" : "back";
  return side > 0 ? "right" : "left";
}

export function dodge(player, st, w, t) {
  if (!w || t < st.brokenUntil || t < st.dodgeUntil) return;
  if (st.stamina < CFG.DODGE_COST) { flash(st, "bw.msg.nostamina", t, 16); return; }
  spend(st, CFG.DODGE_COST, t);
  st.cur = null; st.combo = 0; st.guarding = false; st.lastCombat = t;
  st.busyUntil = t + CFG.DODGE_LOCK; st.dodgeUntil = t + CFG.DODGE_LOCK;
  st.iframeUntil = t + CFG.DODGE_IFRAMES;
  if (!HAS_BEFORE) effect(player, "resistance", CFG.DODGE_IFRAMES, 4);
  const look = facing(player), right = rightOf(look), style = STYLE[w.cls];
  const dir = steer(player);
  if (dir === "forward") { knock(player, look, CFG.DODGE_FORCE, 0.1); action(player, st, style + ".roll", t); }
  else if (dir === "left" || dir === "right") {
    const s = dir === "right" ? 1 : -1;
    knock(player, { x: right.x * s, z: right.z * s }, CFG.SIDESTEP_FORCE, 0.12);
    action(player, st, `${style}.step_${dir}`, t);
  } else { knock(player, { x: -look.x, z: -look.z }, CFG.BACKSTEP_FORCE, 0.12); action(player, st, style + ".backstep", t); }
  sfx(player, "armor.equip_leather", 1, 1.2);
}

/** A press of the jump button (from the button event, or from polling on engines without it). */
export function onJumpPress(player, st, w, t) {
  if (st.dodge !== 1) return;
  if (t - st.lastJump <= CFG.DOUBLE_TAP) { st.lastJump = -999; dodge(player, st, w, t); }
  else st.lastJump = t;
}

/** Per-tick upkeep: tap detection that needs polling, guard state, stamina regeneration. */
export function tickDefense(player, st, w, t, pollJump) {
  const sneaking = player.isSneaking;
  if (sneaking && !st.sneaking && st.dodge === 2) {
    if (t - st.lastTap <= CFG.DOUBLE_TAP) { st.lastTap = -999; dodge(player, st, w, t); }
    else st.lastTap = t;
  }
  st.sneaking = sneaking;
  if (pollJump) {
    let jumping = false;
    try { jumping = player.isJumping; } catch { /* keep false */ }
    if (jumping && !st.jumping) onJumpPress(player, st, w, t);
    st.jumping = jumping;
  }
  const guarding = sneaking && !!w && CLASSES[w.cls].guard && t >= st.brokenUntil && t >= st.iframeUntil && st.stamina > 0;
  if (guarding && !st.guarding) st.guardStart = t;
  st.guarding = guarding;
  if (guarding) { if (!HAS_BEFORE) effect(player, "resistance", 3, CFG.GUARD_RESIST); }
  else if (st.stamina < CFG.STAMINA_MAX && t - st.lastUse > CFG.STAMINA_REGEN_DELAY && t >= st.brokenUntil) {
    st.stamina = Math.min(CFG.STAMINA_MAX, st.stamina + CFG.STAMINA_REGEN * (t < st.busyUntil ? 0.5 : 1));
  }
  const hc = health(player);
  if (hc) st.lastHp = hc.currentValue;
}

function frontal(player, src) {
  const origin = src.damagingProjectile ?? src.damagingEntity;
  let to = null;
  if (alive(origin)) to = flat({ x: origin.location.x - player.location.x, z: origin.location.z - player.location.z });
  const look = facing(player);
  return { to, look, front: !to || to.x * look.x + to.z * look.z > 0.15 };
}
function contactPoint(player, look) {
  const l = player.location;
  return { x: l.x + look.x * 0.9, y: l.y + 1.25, z: l.z + look.z * 0.9 };
}

function parried(player, st, w, src, to, look, t) {
  st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + CFG.GAUGE_PARRY);
  st.stamina = Math.min(CFG.STAMINA_MAX, st.stamina + 2);
  st.guardStart = t - CFG.PARRY_WINDOW + 3;       // a short grace so a flurry can be deflected in rhythm
  flash(st, "bw.msg.parry", t);
  sfx(player, "random.anvil_land", 0.5, 1.7);
  action(player, st, STYLE[w.cls] + ".parry", t);
  shake(player, 0.1, 0.1);
  clash(player.dimension, contactPoint(player, look));
  const foe = src.damagingEntity;
  if (src.cause === C.entityAttack && alive(foe) && !UNSTOPPABLE.has(foe.typeId)) {
    effect(foe, "slowness", 30, 6);
    if (foe.typeId !== "minecraft:player") effect(foe, "weakness", 30, 20);
    knock(foe, to ?? look, 0.9, 0.2);
  }
}
function guardBroken(player, st, w, t) {
  st.brokenUntil = t + CFG.GUARD_BREAK_TICKS; st.guarding = false; st.cur = null;
  if (!HAS_BEFORE) { try { player.removeEffect("resistance"); } catch { /* none */ } }
  effect(player, "slowness", CFG.GUARD_BREAK_TICKS, 3);
  flash(st, "bw.msg.break", t, 40);
  sfx(player, "random.break", 1, 0.7);
  action(player, st, STYLE[w.cls] + ".stagger", t);
  shake(player, 0.3, 0.2);
}
function blocked(player, st, w, look, t) {
  sfx(player, "item.shield.block", 0.9, 1);
  action(player, st, STYLE[w.cls] + ".guard_hit", t);
  clash(player.dimension, contactPoint(player, look));
}

/**
 * Decides, before damage lands, whether the player avoids it. Returns "evade" | "parry" | "block" | "break" | null.
 * Runs inside a read-only event, so it only reads state; the caller applies the effects afterwards.
 */
export function judge(player, st, w, src, damage, t) {
  if (!st.mode) return null;
  if (t < st.iframeUntil) return "evade";
  if (!st.guarding || !w) return null;
  if (!BLOCKABLE.has(src.cause) || !frontal(player, src).front) return null;
  if (t - st.guardStart <= CFG.PARRY_WINDOW) return "parry";
  return st.stamina - (Math.min(damage, 20) * CFG.BLOCK_COST + CFG.GUARD_COST_FLAT) > 0 ? "block" : "break";
}
export function applyVerdict(player, st, w, verdict, src, damage, t) {
  if (!alive(player) || !w) return;
  const { to, look } = frontal(player, src);
  st.lastCombat = t;
  if (verdict === "parry") parried(player, st, w, src, to, look, t);
  else if (verdict === "block") { spend(st, Math.min(damage, 20) * CFG.BLOCK_COST + CFG.GUARD_COST_FLAT, t); blocked(player, st, w, look, t); }
  else if (verdict === "break") { st.stamina = 0; st.lastUse = t; guardBroken(player, st, w, t); }
}

/** Flinch or stagger when a hit actually lands. */
export function hitReaction(player, st, w, damage, t) {
  st.lastCombat = t;
  if (!st.mode || !w || t < st.brokenUntil) return;
  if (damage >= 7) { st.cur = null; st.busyUntil = Math.max(st.busyUntil, t + 12); action(player, st, STYLE[w.cls] + ".stagger", t); }
  else if (!st.cur || t >= st.busyUntil) action(player, st, STYLE[w.cls] + ".hit", t);
}

/** Engines without cancellable damage: guard through the Resistance effect and correct health afterwards. */
export function onPlayerHurtLegacy(player, st, w, ev, t) {
  const hc = health(player);
  if (!hc) return;
  const cur = hc.currentValue;
  const loss = st.lastHp === undefined ? ev.damage : Math.max(0, st.lastHp - cur);
  st.lastHp = cur; st.lastCombat = t;
  if (!st.mode || cur <= 0) return;
  if (!st.guarding || !w) { hitReaction(player, st, w, ev.damage, t); return; }
  const src = ev.damageSource;
  const { to, look, front } = frontal(player, src);
  if (BLOCKABLE.has(src.cause) && front) {
    if (t - st.guardStart <= CFG.PARRY_WINDOW) {
      try { hc.setCurrentValue(Math.min(hc.effectiveMax, cur + loss)); st.lastHp = hc.currentValue; } catch { /* keep */ }
      parried(player, st, w, src, to, look, t);
      return;
    }
    const raw = loss > 0 ? loss / CFG.GUARD_FACTOR : ev.damage;
    spend(st, raw * CFG.GUARD_COST + CFG.GUARD_COST_FLAT, t);
    if (st.stamina <= 0) guardBroken(player, st, w, t); else blocked(player, st, w, look, t);
    return;
  }
  if (!RESTORE.has(src.cause) || loss <= 0) return;
  const left = cur - loss * (1 / CFG.GUARD_FACTOR - 1);
  try {
    if (left > 0.01) { hc.setCurrentValue(left); st.lastHp = left; }
    else { player.removeEffect("resistance"); player.kill(); }
  } catch { /* leave as is */ }
}
