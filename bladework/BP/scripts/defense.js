import { EntityDamageCause as C } from "@minecraft/server";
import { CFG, UNSTOPPABLE } from "./config.js";
import { CLASSES } from "./moves.js";
import { flash } from "./state.js";
import { action, STYLE } from "./living.js";
import { HAS_BEFORE } from "./attack.js";
import { HUMANOID, stuck } from "./mobs.js";
import { alive, flat, facing, rightOf, knock, sfx, effect, shake, health, clash, ring } from "./util.js";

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
  if (!w || t < st.stunUntil || t < st.dodgeUntil) return;
  st.cur = null; st.combo = 0; st.guarding = false; st.lastCombat = t;   // dodging cancels whatever move was running
  st.dodgeAt = t; st.justDone = false;
  st.busyUntil = t + CFG.DODGE_LOCK; st.dodgeUntil = t + (CLASSES[w.cls].dodgeCd ?? CFG.DODGE_COOLDOWN);      // daggers dodge again sooner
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
  sfx(player, "bw.swing", 0.6, 1.4);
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
  const guarding = sneaking && !!w && CLASSES[w.cls].guard && t >= st.iframeUntil && t >= st.stunUntil;
  if (guarding && !st.guarding) st.guardStart = t;
  st.guarding = guarding;
  if (guarding && !HAS_BEFORE) effect(player, "resistance", 3, CFG.GUARD_RESIST);
  const hc = health(player);
  if (hc) st.lastHp = hc.currentValue;
}

function frontal(player, src, wide = false) {
  const origin = src.damagingProjectile ?? src.damagingEntity;
  let to = null;
  if (alive(origin)) to = flat({ x: origin.location.x - player.location.x, z: origin.location.z - player.location.z });
  const look = facing(player);
  return { to, look, front: !to || to.x * look.x + to.z * look.z > (wide ? -0.3 : 0.15) };      // a shield covers the flanks too
}
function contactPoint(player, look) {
  const l = player.location;
  return { x: l.x + look.x * 0.9, y: l.y + 1.25, z: l.z + look.z * 0.9 };
}

function parried(player, st, w, src, to, look, t) {
  st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + CFG.GAUGE_PARRY);
  st.guardStart = t - CFG.PARRY_WINDOW + 3;       // a short grace so a flurry can be deflected in rhythm
  flash(st, "bw.msg.parry", t);
  if (CLASSES[w.cls].riposte) st.buffUntil = t + 30;       // long blade: the blow after a parry hits harder
  sfx(player, "bw.clash", 1, 1.15 + Math.random() * 0.1);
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
function blocked(player, st, w, look, t) {
  sfx(player, "bw.clash", 0.6, 0.85);
  action(player, st, STYLE[w.cls] + ".guard_hit", t);
  clash(player.dimension, contactPoint(player, look));
}

/** A hit was evaded right after the dodge began: nearby foes slow down and the next move hits harder. */
export function justDodge(player, st, t) {
  if (!alive(player) || st.justDone) return;
  st.justDone = true; st.buffUntil = t + 60;
  st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + 15);
  flash(st, "bw.msg.just", t, 30);
  sfx(player, "random.orb", 0.8, 0.6); sfx(player, "beacon.activate", 0.5, 1.8);
  shake(player, 0.15, 0.2);
  const l = player.location;
  ring(player.dimension, { x: l.x, y: l.y + 0.2, z: l.z }, { x: 0, y: 1, z: 0 }, 5, 0.6, [1, 0.85, 0.3]);
  try {
    for (const e of player.dimension.getEntities({ location: l, maxDistance: 7 })) {
      if (e.id === player.id || !health(e)) continue;
      effect(e, "slowness", CFG.JUST_DODGE_SLOW, e.typeId === "minecraft:player" ? 2 : 4);
      if (HUMANOID.has(e.typeId)) stuck(e);          // its blow went into the ground: it has to wrench the weapon free
    }
  } catch { /* unloaded */ }
}

/**
 * Decides, before damage lands, whether the player avoids it. Returns "evade" | "parry" | "block" | "break" | null.
 * Runs inside a read-only event, so it only reads state; the caller applies the effects afterwards.
 */
export function judge(player, st, w, src, damage, t) {
  if (!st.mode) return null;
  if (t < st.iframeUntil) return st.just && !st.justDone && t - st.dodgeAt <= CFG.JUST_DODGE_WINDOW && BLOCKABLE.has(src.cause) ? "just" : "evade";
  if (!st.guarding || !w) return null;
  if (!BLOCKABLE.has(src.cause) || !frontal(player, src, w.shield).front) return null;
  if (t - st.guardStart <= CFG.PARRY_WINDOW + (w.shield ? 3 : 0)) return "parry";       // and makes the parry easier to time
  return "block";
}
export function applyVerdict(player, st, w, verdict, src, damage, t) {
  if (!alive(player) || (!w && verdict !== "just")) return;
  const { to, look } = frontal(player, src);
  st.lastCombat = t;
  if (verdict === "just") justDodge(player, st, t);
  else if (verdict === "parry") parried(player, st, w, src, to, look, t);
  else if (verdict === "block") blocked(player, st, w, look, t);
}

/** Flinch or stagger when a hit actually lands. */
export function hitReaction(player, st, w, damage, t) {
  st.lastCombat = t;
  if (t < st.stunUntil) return;
  st.cur = null;
  if (!st.mode || !w) return;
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
    blocked(player, st, w, look, t);
    return;
  }
  if (!RESTORE.has(src.cause) || loss <= 0) return;
  const left = cur - loss * (1 / CFG.GUARD_FACTOR - 1);
  try {
    if (left > 0.01) { hc.setCurrentValue(left); st.lastHp = left; }
    else { player.removeEffect("resistance"); player.kill(); }
  } catch { /* leave as is */ }
}
