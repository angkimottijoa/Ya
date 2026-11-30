import { world, EntityDamageCause } from "@minecraft/server";
import { CFG, UNSTOPPABLE, SWEEP_SAFE } from "./config.js";
import { CLASSES } from "./moves.js";
import { classify } from "./weapons.js";
import { getState, flash } from "./state.js";
import { action } from "./living.js";
import { TRAILS } from "./generated_anims.js";
import { now, alive, flat, facing, rightOf, knock, sfx, fx, effect, shake, health, after, trailDot, starburst, streak } from "./util.js";

/** True when the engine lets scripts cancel damage before it lands; vanilla melee is then fully replaced. */
export const HAS_BEFORE = !!world.beforeEvents?.entityHurt;

// Damage dealt by this script must not be mistaken for a normal hit.
let dealing = false;
const internal = new Map();
export const isInternal = id => dealing || (internal.get(id) ?? -99) >= now() - 1;

function scriptDamage(player, target, amount) {
  if (internal.size > 256) internal.clear();
  internal.set(target.id, now());
  dealing = true;
  try { return target.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: player }); }
  catch { return false; }
  finally { dealing = false; }
}

/** Extra damage on top of a normal hit (only used on engines without cancellable damage). */
function bonusDamage(player, target, bonus) {
  const hc = health(target);
  if (!hc || bonus <= 0) return;
  const left = hc.currentValue - bonus;
  if (left > 0.01) { internal.set(target.id, now()); try { hc.setCurrentValue(left); } catch { /* not settable */ } return; }
  scriptDamage(player, target, 10000);
  after(1, () => {
    const h2 = alive(target) ? health(target) : undefined;
    if (h2 && h2.currentValue > 0) { try { target.kill(); } catch { /* already gone */ } }
  });
}

function pvpAllowed() {
  try { return world.gameRules.pvp !== false; } catch { return true; }
}
function isTamed(e) {
  try { return !!e.getComponent("minecraft:is_tamed") || !!e.getComponent("minecraft:tameable")?.isTamed; }
  catch { return false; }
}

function findTargets(player, hit) {
  const loc = player.location, dir = facing(player);
  const cos = Math.cos((hit.arc / 2) * Math.PI / 180);
  let found;
  try { found = player.dimension.getEntities({ location: loc, maxDistance: hit.range + 2 }); } catch { return []; }
  const pvp = pvpAllowed(), out = [];
  for (const e of found) {
    if (e.id === player.id || !alive(e) || !health(e)) continue;
    if (e.typeId === "minecraft:player" && !pvp) continue;
    if (SWEEP_SAFE.has(e.typeId) || isTamed(e)) continue;
    const dx = e.location.x - loc.x, dz = e.location.z - loc.z, dy = e.location.y - loc.y;
    if (dy > 3 || dy < -2.5) continue;
    const d = Math.hypot(dx, dz);
    if (d - 0.5 > hit.range) continue;
    if (hit.arc < 360 && d > 1 && (dx * dir.x + dz * dir.z) / d < cos) continue;
    out.push({ e, d });
  }
  return out.sort((a, b) => a.d - b.d).map(o => o.e);
}

function hitEffects(player, cur, hit, target) {
  const to = flat({ x: target.location.x - player.location.x, z: target.location.z - player.location.z }) ?? facing(player);
  if (!UNSTOPPABLE.has(target.typeId)) {
    if (hit.kb > 0 || hit.lift > 0) knock(target, to, hit.kb, hit.lift);
    if (hit.stun > 0) {
      effect(target, "slowness", hit.stun, 6);
      if (target.typeId !== "minecraft:player") effect(target, "weakness", hit.stun, 20);
    }
  }
  if (cur.w.fire) { try { target.setOnFire(4 * cur.w.fire, true); } catch { /* fire immune */ } }
  const l = target.location, at = { x: l.x, y: l.y + 1, z: l.z }, dim = target.dimension;
  fx(dim, "minecraft:critical_hit_emitter", at);
  const color = cur.isSkill ? SKILL_COLOR[cur.w.cls] : [1, 1, 1];
  if (cur.move.heavy || cur.isSkill) starburst(dim, at, cur.isSkill ? 2.4 : 1.6, color);
  if (cur.isSkill) {      // a cut line through the target, tilted at random across the player's view
    const r = rightOf(facing(player)), tilt = (Math.random() - 0.5) * 1.6;
    streak(dim, at, { x: r.x, y: tilt, z: r.z }, 4.5, color);
  }
}

function addGauge(st, cur, count) {
  if (cur.isSkill || count <= 0) return;
  st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + CLASSES[cur.w.cls].gain * Math.min(count, 3));
}

function quake(player, range) {
  const l = player.location, dim = player.dimension;
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2, r = range * 0.6;
    fx(dim, "minecraft:large_explosion", { x: l.x + Math.cos(a) * r, y: l.y + 0.2, z: l.z + Math.sin(a) * r });
  }
  fx(dim, "minecraft:knockback_roar_particle", { x: l.x, y: l.y + 0.3, z: l.z });
  sfx(player, "random.explode", 0.7, 0.8);
  shake(player, 0.35, 0.25);
}

function resolve(player, st, cur, hit, index) {
  if (!alive(player) || st.cur !== cur) return;
  const cls = CLASSES[cur.w.cls];
  let targets;
  if (hit.detonate) {
    targets = [...cur.marked.values()].filter(alive);
  } else {
    targets = findTargets(player, hit);
    if (index === 0) targets = targets.filter(e => !cur.vanilla.has(e.id));
    if (hit.mark) {
      targets = targets.filter(e => !cur.marked.has(e.id));
      for (const e of targets) cur.marked.set(e.id, e);
    } else if (!cur.isSkill && hit.arc < 360) targets = targets.slice(0, cls.strikes ?? 2);   // weapons cleave a limited number of foes
  }
  for (const e of targets) {
    scriptDamage(player, e, cur.w.dmg * hit.mult);
    if (alive(e)) hitEffects(player, cur, hit, e);
  }
  if (hit.quake) quake(player, hit.range);
  if (targets.length) {
    sfx(player, "game.player.attack.strong", 0.9, cur.move.heavy ? 0.8 : 1.15);
    if (cur.move.heavy || hit.detonate) shake(player, 0.12, 0.1);
    if (hit.detonate) sfx(player, "item.trident.return", 1, 1.6);
    addGauge(st, cur, targets.length);
    st.lastCombat = now();
    if (!cur.worn && cur.w.item && (HAS_BEFORE || cur.w.item.typeId.startsWith("bw:"))) { cur.worn = true; wear(player, cur.w.item, !HAS_BEFORE); }
  }
}

const WHITE = [1, 1, 1];
const TIER_COLOR = { golden: [1, 0.9, 0.35], diamond: [0.45, 1, 0.95], netherite: [0.85, 0.4, 1], stone: [0.8, 0.8, 0.8], copper: [1, 0.65, 0.4] };
const SKILL_COLOR = { sword: [0.5, 0.85, 1], axe: [1, 0.55, 0.2], mace: [1, 0.55, 0.2], longsword: [0.7, 0.8, 1], greatsword: [1, 0.35, 0.25],
  spear: [0.5, 1, 0.7], dagger: [0.8, 0.5, 1], saber: [1, 0.35, 0.6], fist: [1, 0.9, 0.5] };

/** Draws the blade's real path (pre-computed from the animation) as a ribbon of glowing dots. */
function scheduleTrail(player, st, cur) {
  const pts = TRAILS[cur.move.anim];
  if (!pts?.length) return;
  const tier = /:(\w+?)_/.exec(cur.w.item?.typeId ?? "")?.[1];
  const color = cur.isSkill ? SKILL_COLOR[cur.w.cls] : (TIER_COLOR[tier] ?? [0.75, 0.9, 1]);
  const scale = cur.isSkill ? 1.35 : 1;
  const byTick = new Map();
  for (const p of pts) { const k = Math.floor(p[0]); if (!byTick.has(k)) byTick.set(k, []); byTick.get(k).push(p); }
  for (const [tick, list] of byTick) {
    after(tick, () => {
      if (!alive(player) || st.cur !== cur) return;
      const f = facing(player), r = rightOf(f), o = player.location, dim = player.dimension;
      const at = (x, y, z) => ({ x: o.x + r.x * x + f.x * z, y: o.y + y, z: o.z + r.z * x + f.z * z });
      for (const p of list) {
        const mix = k => at(p[4] + (p[1] - p[4]) * k, p[5] + (p[2] - p[5]) * k, p[6] + (p[3] - p[6]) * k);
        trailDot(dim, mix(1), 0.2 * scale, 0.3, WHITE);            // sharp bright outer edge
        trailDot(dim, mix(0.86), 0.5 * scale, 0.28, color);        // thick coloured body
        trailDot(dim, mix(0.55), 0.42 * scale, 0.22, color);
        trailDot(dim, mix(0.2), 0.3 * scale, 0.16, color);         // soft inner fade
      }
    });
  }
}

function pickMove(player, st, w, t) {
  const cls = CLASSES[w.cls];
  if (player.isSneaking && cls.skill && st.gauge >= cls.cost) {
    st.gauge -= cls.cost; st.combo = 0;
    flash(st, "bw.skill." + w.cls, t, 30);
    return { move: cls.skill, isSkill: true };
  }
  let falling = false;
  try { falling = !player.isOnGround && player.isFalling && !player.isInWater && !player.isGliding && !player.isFlying; } catch { /* keep false */ }
  if (falling && cls.air) { st.combo = 0; return { move: cls.air }; }
  if (player.isSprinting && cls.dash) { st.combo = 0; return { move: cls.dash }; }
  if (t > st.comboUntil) st.combo = 0;
  const move = cls.combo[st.combo % cls.combo.length];
  st.combo = (st.combo + 1) % cls.combo.length;
  st.comboShown = st.combo === 0 ? cls.combo.length : st.combo;
  return { move };
}

/** Starts a move if the player is free to act. Returns the running move when one started this tick. */
export function startAttack(player, st, w) {
  const t = now();
  if (st.attackTick === t) return st.cur;
  if (t < st.brokenUntil) return null;
  if (t < st.busyUntil) {
    const wait = st.busyUntil - t;
    if (wait <= CFG.INPUT_BUFFER && !st.buffered) {
      st.buffered = true;
      after(wait, () => {
        st.buffered = false;
        if (!alive(player) || !st.mode) return;
        const w2 = classify(player);
        if (w2) startAttack(player, st, w2);
      });
    }
    return null;
  }
  const { move, isSkill } = pickMove(player, st, w, t);
  const cur = { move, w, start: t, isSkill: !!isSkill, vanilla: new Set(), marked: new Map(), worn: false };
  st.cur = cur; st.attackTick = t; st.lastCombat = t;
  st.busyUntil = t + move.dur;
  st.comboUntil = t + move.dur + CFG.COMBO_WINDOW;
  action(player, st, move.anim, t);
  scheduleTrail(player, st, cur);
  sfx(player, isSkill ? "item.trident.riptide_1" : "item.trident.throw", isSkill ? 0.8 : 0.5, move.heavy ? 0.7 : 1.3);
  if (move.iframes) {
    st.iframeUntil = Math.max(st.iframeUntil, t + move.iframes);
    if (!HAS_BEFORE) effect(player, "resistance", move.iframes, 4);
  }
  if (move.lunge) {
    const l = move.lunge;
    after(l.t, () => { if (alive(player) && st.cur === cur) knock(player, facing(player), l.f, l.up ?? 0); });
  } else {
    effect(player, "slowness", move.dur, 1);
  }
  move.hits.forEach((hit, i) => after(hit.t, () => resolve(player, st, cur, hit, i)));
  return cur;
}

export function onSwing(player) {
  const st = getState(player);
  if (!st.mode) return;
  const w = classify(player);
  if (w) startAttack(player, st, w);
}

/** Engines without cancellable damage: fold the normal hit into the current move. */
export function onVanillaHit(player, target, damage) {
  const st = getState(player);
  if (!st.mode) return;
  const w = classify(player);
  if (!w) return;
  startAttack(player, st, w);
  const cur = st.cur, t = now();
  if (w.item?.typeId.startsWith("bw:")) wear(player, w.item, true);
  if (!cur || t - cur.start > 1 || cur.vanilla.has(target.id)) return;
  cur.vanilla.add(target.id);
  const hit = cur.move.hits[0];
  if (hit.mark) cur.marked.set(target.id, target);
  if (hit.mult > 1 && alive(target)) bonusDamage(player, target, damage * (hit.mult - 1));
  if (alive(target)) hitEffects(player, cur, hit, target);
  addGauge(st, cur, 1);
}

/** Weapon wear. With `onlyIfUnchanged` it is applied a tick later, and only if the game did not do it itself. */
function wear(player, item, onlyIfUnchanged) {
  let before, slot, creative = false;
  try {
    before = item.getComponent("minecraft:durability")?.damage;
    slot = player.selectedSlotIndex;
    creative = String(player.getGameMode()).toLowerCase() === "creative";
  } catch { return; }
  if (before === undefined || creative) return;
  after(1, () => {
    try {
      if (!alive(player)) return;
      const box = player.getComponent("minecraft:inventory").container;
      const it = box.getItem(slot);
      const dc = it?.typeId === item.typeId ? it.getComponent("minecraft:durability") : undefined;
      if (!dc || (onlyIfUnchanged && dc.damage !== before)) return;
      const unbreaking = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
      if (Math.random() >= 1 / (unbreaking + 1)) return;
      if (dc.damage + 1 > dc.maxDurability) { box.setItem(slot, undefined); sfx(player, "random.break"); }
      else { dc.damage = dc.damage + 1; box.setItem(slot, it); }
    } catch { /* inventory changed underneath us */ }
  });
}
