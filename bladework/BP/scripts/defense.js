import { EntityDamageCause as C } from "@minecraft/server";
import { CFG, UNSTOPPABLE, PARRY_TICKS } from "./config.js";
import { CLASSES, kindOf } from "./moves.js";
import { flash, refundArt } from "./state.js";
import { action, STYLE } from "./living.js";
import { HAS_BEFORE, startDescent, fallBar } from "./attack.js";
import { HUMANOID, stuck, isUnblockable } from "./mobs.js";
import { expose } from "./feel.js";
import { rpgOn, rpgTell, isRpgBoss } from "./rpg.js";
import { now, alive, flat, facing, rightOf, knock, sfx, effect, shake, health, kept, unkeep, clash, ring, STRIKE } from "./util.js";

const BLOCKABLE = new Set([C.entityAttack, C.projectile, C.entityExplosion, C.blockExplosion]);
// What a dodge's invulnerable frames let pass: blows and blasts. Falls, fire, lava and the void still hurt mid-dodge.
const EVADABLE = new Set([C.entityAttack, C.projectile, C.entityExplosion, C.blockExplosion, C.magic, C.sonicBoom, C.ramAttack, C.thorns, C.contact]);
// Fallback path only: damage types the guard's resistance wrongly softens; the difference is given back.
const RESTORE = new Set([C.entityAttack, C.projectile, C.entityExplosion, C.blockExplosion, C.fall, C.fire,
  C.fireTick, C.lava, C.contact, C.anvil, C.fallingBlock, C.lightning, C.magma, C.freezing, C.flyIntoWall,
  C.stalactite, C.stalagmite, C.thorns, C.suffocation, C.drowning]);

/**
 * Where the player wants to go, read from the stick / keys first (that is intent) and from actual movement second.
 * Returns the world direction and which of the four dodge motions fits it best, or null when standing still.
 */
function steer(player) {
  const look = facing(player), right = rightOf(look);
  let fwd = 0, side = 0;
  try { const m = player.inputInfo.getMovementVector(); fwd = m.y; side = -m.x; } catch { /* no input info */ }   // the API's +x is "left"
  if (Math.hypot(fwd, side) < 0.2) {
    fwd = 0; side = 0;
    try {
      const v = player.getVelocity();
      if (Math.hypot(v.x, v.z) > 0.05) { fwd = v.x * look.x + v.z * look.z; side = v.x * right.x + v.z * right.z; }
    } catch { /* keep zero */ }
  }
  const n = Math.hypot(fwd, side);
  if (n < 0.02) return null;
  fwd /= n; side /= n;
  return {
    dir: { x: look.x * fwd + right.x * side, z: look.z * fwd + right.z * side },
    kind: Math.abs(fwd) >= Math.abs(side) ? (fwd > 0 ? "forward" : "back") : side > 0 ? "right" : "left",
  };
}

export function dodge(player, st, w, t) {
  if (!w || t < st.stunUntil) return;
  if (t < st.dodgeUntil) {                                   // pressed a moment early: remember it instead of dropping it
    if (st.dodgeUntil - t <= CFG.DODGE_BUFFER) st.dodgeQueued = t;
    return;
  }
  st.dodgeQueued = undefined;
  st.cur = null; st.combo = 0; st.guarding = false; st.lastCombat = t;   // dodging cancels whatever move was running
  st.dodgeAt = t; st.justDone = false; st.evadeDone = false; st.grazed = false;
  st.busyUntil = t + CFG.DODGE_LOCK; st.dodgeUntil = t + (CLASSES[w.cls].dodgeCd ?? CFG.DODGE_COOLDOWN);      // daggers dodge again sooner
  st.iframeUntil = t + CFG.DODGE_IFRAMES;
  if (!HAS_BEFORE) effect(player, "resistance", CFG.DODGE_IFRAMES, 4);
  const look = facing(player), style = STYLE[w.cls];
  const s = steer(player) ?? { dir: { x: -look.x, z: -look.z }, kind: "back" };       // standing still: hop back
  let grounded = true;
  try { grounded = player.isOnGround; } catch { /* assume so */ }
  // the dodge goes exactly where the stick points (diagonals included); in the air it is flattened and shortened so that
  // the double-tap's own little hop does not make it longer
  const force = (s.kind === "forward" ? CFG.DODGE_FORCE : s.kind === "back" ? CFG.BACKSTEP_FORCE : CFG.SIDESTEP_FORCE) * (grounded ? 1 : CFG.AIR_DODGE);
  st.dodgeKind = s.kind;                 // which dodge it is decides what it slips (see startMobMove in mobs.js)
  knock(player, s.dir, force, grounded ? 0.1 : 0.02);
  action(player, st, s.kind === "forward" ? style + ".roll" : s.kind === "back" ? style + ".backstep" : `${style}.step_${s.kind}`, t);
  sfx(player, "bw.swing", 0.6, 1.4);
}

const FALL = { BEFORE: 7, AFTER: 5, KEEP: 24 };      // ticks: sneaking let go this long before the jump, or begun this long after it, still counts; a call that cannot start yet is kept this long
const DOWN = p => { try { if (p.isSneaking) return true; } catch { /* */ } return BUTTON(p); };
const BUTTON = p => { try { return String(p.inputInfo?.getButtonState("Sneak")).toLowerCase() === "pressed"; } catch { return false; } };
/** The sneak + jump art is called: it starts now, or as soon as the wielder is free (tickDefense tries again). True when the press was its. */
function callFall(player, st, w, t) {
  if (!CLASSES[w?.cls]?.descent) return false;
  const why = fallBar(st, w, t);
  if (why === "wait") { st.fallAsked = undefined; if (t - (st.fallTold ?? -99) > 20) { st.fallTold = t; flash(st, "bw.hud.fall_wait", t, 24); } return false; }
  if (!why && startDescent(player, st, w, t)) { spendKey(st); st.fallAsked = undefined; st.sneakSeen = -999; st.lastJump = -999; return true; }
  st.fallAsked ??= t; return true;
}
/** A press of the jump button. It is heard of twice, from the button event and from polling: whichever comes first is taken. */
export function onJumpPress(player, st, w, t) {
  if (t - (st.jumpAt ?? -999) <= 3) return;
  st.jumpAt = t;
  if (w && (artKey(player, st, t) || DOWN(player) || t - (st.sneakSeen ?? -999) <= FALL.BEFORE) && callFall(player, st, w, t)) return;      // (sneak + jump: 등용문)
  if (st.dodge !== 1) return;
  if (t - st.lastJump <= CFG.DOUBLE_TAP) { st.lastJump = -999; dodge(player, st, w, t); }
  else st.lastJump = t;
}

/**
 * The parry button (with Arcania: hotbar slot 8, a button of its own on the screen): it raises the guard for a moment, a parry at
 * its start, and does nothing else. Sneaking is for the arts alone: sneak + attack, sneaking twice, sneak + jump.
 * Without Arcania there is no such button, and sneaking raises the guard as well.
 */
export function onParryKey(player, st, t) {
  if (t - st.keyAt <= 2) return;                                        // (the same press, reported twice)
  st.keyAt = t; st.keyEdge = true; st.keyUntil = t + CFG.KEY_GUARD;
}
/** Is the art modifier held (press + attack)? */
export const artKey = player => player.isSneaking;
/** An attack uses the press up: the guard comes down with the swing. */
export function spendKey(st) { st.keyUntil = 0; }

/** Per-tick upkeep: tap detection that needs polling, guard state, stamina regeneration. */
export function tickDefense(player, st, w, t, pollJump) {
  const pressed = st.keyEdge;
  st.keyEdge = false;
  const sneaking = player.isSneaking, art = !!(w && CLASSES[w.cls]?.art);      // (the Azure Dragon Spear, the Vermilion Bird and the White Tiger's Axe have sneak-twice arts)
  if (sneaking && !st.sneaking && (st.dodge === 2 || art)) {
    if (t - st.lastTap <= (art ? CFG.ART_TAP : CFG.DOUBLE_TAP)) {
      st.lastTap = -999;
      if (art) st.artAsked = t;                                        // sneaking twice is its art, not a dodge
      else dodge(player, st, w, t);
    }
    else st.lastTap = t;
  }
  const was = st.sneaking; st.sneaking = sneaking;
  if (sneaking || BUTTON(player)) st.sneakSeen = t;
  if (sneaking && !was && w && t - (st.jumpAt ?? -999) <= FALL.AFTER && t >= (st.descentUntil ?? 0)) callFall(player, st, w, t);      // (jump first, sneaking a moment after: the same call)
  else if (st.fallAsked !== undefined) { if (!w || t - st.fallAsked > FALL.KEEP) st.fallAsked = undefined; else callFall(player, st, w, t); }
  if (st.grazed) { st.grazed = false; evaded(player, st, t); }       // a blow only missed because of the dodge: that counts
  if (st.dodgeQueued !== undefined && t >= st.dodgeUntil) {          // the queued dodge goes off the moment it can
    const q = st.dodgeQueued; st.dodgeQueued = undefined;
    if (t - q <= CFG.DODGE_BUFFER + 1) dodge(player, st, w, t);
  }
  if (pollJump) {
    let jumping = false;
    try { jumping = player.isJumping; } catch { /* keep false */ }
    if (jumping && !st.jumping) onJumpPress(player, st, w, t);
    st.jumping = jumping;
  }
  const guarding = (t < st.keyUntil || sneaking && !rpgOn()) && !!w && CLASSES[w.cls].guard && t >= st.iframeUntil && t >= st.stunUntil;
  if (guarding && !st.guarding) st.guardHeld = t;
  if (guarding && (!st.guarding || pressed)) {               // (a new press while the guard is up is a new parry)
    st.guardSpam = t - (st.guardRaised ?? -999) < CFG.PARRY_SPAM;      // mashing the guard does not parry everything
    st.guardStart = t; st.guardRaised = t;
  }
  if (guarding !== st.guarding && rpgOn()) { try { if (guarding) player.addTag("bw_guard"); else player.removeTag("bw_guard"); } catch { /* not ready */ } }   // (Arcania bosses answer a held guard)
  st.guarding = guarding;
  if (guarding && !HAS_BEFORE) effect(player, "resistance", 3, CFG.GUARD_RESIST);
  const hc = kept(player, "minecraft:health");
  if (hc) try { st.lastHp = hc.currentValue; } catch { unkeep(player, "minecraft:health"); }
}

function frontal(player, src, wide = false) {
  const origin = src.damagingProjectile ?? src.damagingEntity;
  let to = null;
  // a scripted blow counts from where it was launched: an attacker that lunged past you still struck you from the front
  const at = (!src.damagingProjectile && STRIKE.from) || (alive(origin) ? origin.location : null);
  if (at) to = flat({ x: at.x - player.location.x, z: at.z - player.location.z });
  const look = facing(player);
  return { to, look, front: !to || to.x * look.x + to.z * look.z > (wide ? -0.3 : 0.1) };      // the front; a shield covers the flanks too
}
function contactPoint(player, look) {
  const l = player.location;
  return { x: l.x + look.x * 0.9, y: l.y + 1.25, z: l.z + look.z * 0.9 };
}

/** How long after the guard went up a blow is still parried: the weapon and the one who struck decide it, never luck. */
function parryWindow(st, w) {
  const n = (PARRY_TICKS[kindOf(w.cls)] ?? CFG.PARRY_WINDOW) + (w.shield ? 3 : 0);          // (a shield makes the parry easier to time)
  return st.guardSpam ? 2 : Math.max(2, Math.round(n * (STRIKE.parryCut < 1 ? 0.35 + 0.5 * STRIKE.parryCut : 1)));      // (great blades and spears are harder to turn)
}
function parried(player, st, w, src, to, look, t) {
  const perfect = t - st.guardStart <= CFG.PERFECT + 1;            // (+1: the verdict is carried out a tick after it fell)
  st.guardStart = t - parryWindow(st, w) + 3;       // a short grace so a flurry can be deflected in rhythm
  st.guardSpam = false; st.guardRaised = -999;      // (a parry that worked was no mashing: the next press is a full one)
  st.guardHeld = st.guardStart;
  flash(st, perfect ? "bw.msg.perfect" : "bw.msg.parry", t);
  st.buffUntil = t + CFG.COUNTER; st.buffMul = (perfect ? CFG.PERFECT_BOOST : CFG.COUNTER_BOOST) + (CLASSES[w.cls].riposte ? 0.25 : 0); st.counter = perfect ? 2 : 1;      // the blow after it is the counter (the long blade's is heavier still)
  refundArt(st, t, perfect ? CFG.REFUND.perfect : CFG.REFUND.parry); st.busyUntil = Math.min(st.busyUntil, t + 1);      // (and it may be struck at once)
  sfx(player, "bw.clash", 1, perfect ? 1.45 : 1.15 + Math.random() * 0.1);
  if (perfect) { sfx(player, "bw.clash", 0.8, 0.7); const l = player.location; ring(player.dimension, { x: l.x + look.x * 0.9, y: l.y + 1.25, z: l.z + look.z * 0.9 }, look, 1.6, 0.25, [1, 0.88, 0.5]); shake(player, 0.3, 0.12); }
  action(player, st, STYLE[w.cls] + ".parry", t);
  shake(player, 0.1, 0.1);
  clash(player.dimension, contactPoint(player, look));
  const foe = src.damagingEntity;
  if (alive(foe)) STRIKE.onParry?.(foe, player, w);
  if (alive(foe) && foe.typeId.startsWith("rpg:")) { try { foe.addTag("bw_parried"); if (perfect) foe.addTag("bw_perfect"); } catch { /* gone */ } if (isRpgBoss(foe)) return; }   // (its engine takes the stance damage and the recoil)            // (a giant is not turned aside: it loses stance instead)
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
export function justDodge(player, st, t, foe = null) {
  if (!alive(player) || st.justDone) return;
  st.justDone = true; st.buffUntil = t + 60; st.buffMul = CFG.JUST_DODGE_BOOST; st.counter = 1; refundArt(st, t, CFG.REFUND.just);
  st.evadeDone = true; st.dodgeUntil = Math.min(st.dodgeUntil, t + CFG.DODGE_REFUND);
  flash(st, "bw.msg.just", t, 30);
  sfx(player, "random.orb", 0.8, 0.6); sfx(player, "beacon.activate", 0.5, 1.8);
  shake(player, 0.15, 0.2);
  const l = player.location;
  ring(player.dimension, { x: l.x, y: l.y + 0.2, z: l.z }, { x: 0, y: 1, z: 0 }, 5, 0.6, [1, 0.85, 0.3]);
  try {
    for (const e of player.dimension.getEntities({ location: l, maxDistance: 7 })) {
      if (e.id === player.id || !health(e)) continue;
      effect(e, "slowness", CFG.JUST_DODGE_SLOW, e.typeId === "minecraft:player" ? 2 : 4);
      expose(e, CFG.JUST_DODGE_SLOW, 0, false);                 // slowed: its back is open to the Ember Dagger meanwhile
    }
  } catch { /* unloaded */ }
  if (alive(foe) && HUMANOID.has(foe.typeId)) stuck(foe, CFG.STUCK_JUST);      // the attacker's blow went into the ground: it has to wrench the weapon free
}

/** A blow passed through the dodge: a soft cue, and the next dodge comes back sooner (once per dodge). */
function evaded(player, st, t) {
  if (st.evadeDone) return;
  st.evadeDone = true;
  st.dodgeUntil = Math.min(st.dodgeUntil, t + CFG.DODGE_REFUND);
  sfx(player, "bw.swing", 0.5, 1.9);
  const l = player.location;
  ring(player.dimension, { x: l.x, y: l.y + 1, z: l.z }, { x: 0, y: 1, z: 0 }, 1.4, 0.25, [0.8, 0.95, 1]);
}

/**
 * Decides, before damage lands, whether the player avoids it. Returns "evade" | "parry" | "block" | "break" | null.
 * Runs inside a read-only event, so it only reads state; the caller applies the effects afterwards.
 */
export function judge(player, st, w, src, damage, t) {
  if (!st.mode) return null;
  if (t < st.iframeUntil && EVADABLE.has(src.cause))
    return st.just && !st.justDone && t - st.dodgeAt <= CFG.JUST_DODGE_WINDOW && BLOCKABLE.has(src.cause) ? "just" : "evade";
  if (!st.guarding || !w) return null;
  const tell = rpgTell(src.damagingEntity);
  if (tell === "red") return null;                  // an Arcania boss's red blow: no guard, no parry - only the dodge
  if (!BLOCKABLE.has(src.cause) || !frontal(player, src, w.shield).front) return null;
  if (t - st.guardStart <= parryWindow(st, w) && tell !== "green") return "parry";
  if (tell === "green") return null;                // breath: cannot be turned aside; the guard only halves it (the engine does)
  return isUnblockable() ? null : "block";        // a guard-breaker goes through a held guard - only the timed parry turns it
}
export function applyVerdict(player, st, w, verdict, src, damage, t) {
  if (!alive(player) || (!w && verdict !== "just")) return;
  const { to, look } = frontal(player, src);
  st.lastCombat = t;
  if (verdict === "just") justDodge(player, st, t, src.damagingEntity);
  else if (verdict === "evade") evaded(player, st, t);
  else if (verdict === "parry") parried(player, st, w, src, to, look, t);
  else if (verdict === "block") blocked(player, st, w, look, t);
}

/** Flinch or stagger when a hit actually lands. */
export function hitReaction(player, st, w, damage, t) {
  st.lastCombat = t;
  if (t < st.stunUntil) return;
  if (t < (st.armorUntil ?? 0)) return;                     // a finisher's own clip: blows are shrugged off
  st.cur = null;
  if (!st.mode || !w) return;
  if (t < (st.flurryUntil ?? 0)) return;                    // mid-flurry: the blows keep coming, no stagger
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
