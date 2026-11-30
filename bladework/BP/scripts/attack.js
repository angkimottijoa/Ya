import { world, EntityDamageCause } from "@minecraft/server";
import { CFG, UNSTOPPABLE, SWEEP_SAFE } from "./config.js";
import { CLASSES } from "./moves.js";
import { classify } from "./weapons.js";
import { getState, flash } from "./state.js";
import { action } from "./living.js";
import { now, alive, flat, facing, rightOf, knock, sfx, fx, effect, shake, health, after, slashArc, ring, embers, starburst, streak } from "./util.js";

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
  const theme = themeOf(cur), big = cur.move.heavy || cur.isSkill;
  starburst(dim, at, big ? 3 : 1.9, [1, 1, 1]);
  starburst(dim, at, big ? 2.2 : 1.4, theme.main);
  const r = rightOf(facing(player));
  streak(dim, at, { x: r.x, y: (Math.random() - 0.5) * 1.6, z: r.z }, big ? 6 : 4, theme.main);       // cut line through the target
  if (big) streak(dim, at, { x: r.x, y: (Math.random() - 0.5) * 1.6, z: r.z }, 5, theme.alt);
  embers(dim, at, theme.alt);
}

function addGauge(st, cur, count) {
  if (cur.isSkill || count <= 0) return;
  st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + CLASSES[cur.w.cls].gain * Math.min(count, 3));
}

function quake(player, range, theme) {
  const l = player.location, f = facing(player), dim = player.dimension;
  const at = { x: l.x + f.x * 1.6, y: l.y + 0.15, z: l.z + f.z * 1.6 };       // where the blade lands
  ring(dim, at, UP, range * 1.1, 0.45, theme.main);
  ring(dim, at, UP, range * 1.7, 0.6, theme.alt);
  starburst(dim, { x: at.x, y: at.y + 0.6, z: at.z }, 4, [1, 1, 1]);
  for (let i = 0; i < 8; i++) {
    const a = (i / 8) * Math.PI * 2, r = range * 0.5;
    const p = { x: at.x + Math.cos(a) * r, y: at.y + 0.2, z: at.z + Math.sin(a) * r };
    embers(dim, p, i % 2 ? theme.main : theme.alt);
    streak(dim, p, { x: Math.cos(a) * 0.35, y: 1, z: Math.sin(a) * 0.35 }, 2.6, theme.main);   // spikes of light shooting up
  }
  fx(dim, "minecraft:large_explosion", at);
  sfx(player, "random.explode", 0.7, 0.8);
  shake(player, 0.5, 0.3);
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
  if (hit.quake) quake(player, hit.range, themeOf(cur));
  if (targets.length) {
    sfx(player, "game.player.attack.strong", 0.9, cur.move.heavy ? 0.8 : 1.15);
    shake(player, cur.move.heavy || cur.isSkill ? 0.9 : 0.5, 0.15, "rotational");   // the view kicks with every hit that lands
    if (hit.detonate) sfx(player, "item.trident.return", 1, 1.6);
    addGauge(st, cur, targets.length);
    st.lastCombat = now();
    if (!cur.worn && cur.w.item && (HAS_BEFORE || cur.w.item.typeId.startsWith("bw:"))) { cur.worn = true; wear(player, cur.w.item, !HAS_BEFORE); }
  }
}

// Colour themes: [0] opening cuts, [1] spin / thrust, [2] finisher, plus the weapon art.
const THEMES = [
  { main: [0.2, 0.75, 1], alt: [0.5, 0.35, 1], deep: [0.05, 0.2, 0.75] },
  { main: [0.4, 0.5, 1], alt: [0.95, 0.35, 1], deep: [0.25, 0.1, 0.7] },
  { main: [1, 0.4, 0.1], alt: [1, 0.15, 0.4], deep: [0.6, 0.04, 0.08] },
];
const ART_THEME = { main: [1, 0.1, 0.22], alt: [1, 0.3, 0.75], deep: [0.5, 0, 0.1] };
const themeOf = cur => cur.isSkill ? ART_THEME : THEMES[cur.move.fx ?? 0];
const UP = { x: 0, y: 1, z: 0 };

/** Draws the move's authored strokes (see `vfx` in moves.js): big layered arcs for cuts, lines and rings for thrusts. */
function scheduleTrail(player, st, cur) {
  const strokes = cur.move.vfx;
  if (!strokes?.length) return;
  const theme = themeOf(cur);
  for (const s of strokes) {
    after(s.t, () => {
      if (!alive(player) || st.cur !== cur) return;
      const f = facing(player), r = rightOf(f), o = player.location, dim = player.dimension;
      const at = p => ({ x: o.x + r.x * p[0] + f.x * p[2], y: o.y + p[1], z: o.z + r.z * p[0] + f.z * p[2] });
      const dir = p => { const l = Math.hypot(...p) || 1; return { x: (r.x * p[0] + f.x * p[2]) / l, y: p[1] / l, z: (r.z * p[0] + f.z * p[2]) / l }; };
      if (s.n) {
        const life = s.s > 300 ? 0.42 : 0.3, n = dir(s.n), c = at(s.c);
        slashArc(dim, c, n, s.r, life, s.s / life, theme);
        if (s.s > 300) ring(dim, c, n, s.r * 1.3, 0.4, theme.alt);       // full turns throw out a ring as well
        // motes thrown off along the arc: two directions in the cut's plane, built from the normal
        const u = Math.abs(n.y) > 0.9 ? { x: 1, y: 0, z: 0 } : { x: -n.z, y: 0, z: n.x };
        const ul = Math.hypot(u.x, u.y, u.z) || 1, ux = u.x / ul, uy = u.y / ul, uz = u.z / ul;
        const v = { x: n.y * uz - n.z * uy, y: n.z * ux - n.x * uz, z: n.x * uy - n.y * ux };
        starburst(dim, c, s.r * 0.9, theme.main);                         // flash at the heart of the stroke
        for (let i = 0; i < 10; i++) {
          const a = Math.random() * Math.PI * 2, R = s.r * (0.75 + Math.random() * 0.35);
          embers(dim, { x: c.x + (ux * Math.cos(a) + v.x * Math.sin(a)) * R, y: c.y + (uy * Math.cos(a) + v.y * Math.sin(a)) * R,
            z: c.z + (uz * Math.cos(a) + v.z * Math.sin(a)) * R }, i % 2 ? theme.main : theme.alt);
        }
      } else {                                                           // thrust: piercing lines and rings along the lunge
        const d = [s.b[0] - s.a[0], s.b[1] - s.a[1], s.b[2] - s.a[2]];
        const n = dir(d), tip = at(s.b), mid = at(s.a.map((v, i) => (v + s.b[i]) / 2)), len = Math.hypot(...d);
        const off = (p, k) => ({ x: p.x + n.x * k, y: p.y + n.y * k, z: p.z + n.z * k });
        streak(dim, mid, n, len * 2.2, [1, 1, 1]);
        streak(dim, off(mid, 0.4), { x: n.x, y: n.y + 0.05, z: n.z }, len * 1.8, theme.main);
        streak(dim, off(mid, -0.2), { x: n.x, y: n.y - 0.05, z: n.z }, len * 1.6, theme.alt);
        ring(dim, off(mid, -len * 0.25), n, 1.3, 0.3, theme.main);
        ring(dim, mid, n, 1.9, 0.38, theme.alt);
        ring(dim, tip, n, 2.6, 0.46, theme.main);
        starburst(dim, tip, 2.6, theme.main);
        embers(dim, mid, theme.main); embers(dim, tip, theme.alt);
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
