import { world, EntityDamageCause } from "@minecraft/server";
import { CFG, UNSTOPPABLE, SWEEP_SAFE } from "./config.js";
import { CLASSES } from "./moves.js";
import { classify } from "./weapons.js";
import { getState, flash } from "./state.js";
import { action } from "./living.js";
import { noteDamage, stunnedTargetFor, pierce, isStunned } from "./status.js";
import { now, alive, flat, facing, rightOf, knock, hurl, sfx, fx, effect, shake, health, after, slashArc, ring, embers, starburst, streak } from "./util.js";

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
    if (dy > 4 || dy < -3) continue;
    const d = Math.hypot(dx, dz);
    if (d - 0.5 > hit.range) continue;
    if (hit.arc < 360 && d > 1 && (dx * dir.x + dz * dir.z) / d < cos) continue;
    out.push({ e, d });
  }
  return out.sort((a, b) => a.d - b.d).map(o => o.e);
}

/** Where a lunge should go: the way the player faces, bent a little towards the nearest foe ahead. */
function aimDir(player) {
  const f = facing(player);
  const near = findTargets(player, { range: 6, arc: 110 })[0];
  if (!near) return f;
  const to = flat({ x: near.location.x - player.location.x, z: near.location.z - player.location.z });
  if (!to) return f;
  return flat({ x: f.x * (1 - CFG.AIM_ASSIST) + to.x * CFG.AIM_ASSIST, z: f.z * (1 - CFG.AIM_ASSIST) + to.z * CFG.AIM_ASSIST }) ?? f;
}

// Colour themes: [0] opening cuts, [1] spin / thrust / aerial, [2] finishers, plus the weapon art.
const THEMES = [
  { main: [0.2, 0.75, 1], alt: [0.5, 0.35, 1], deep: [0.05, 0.2, 0.75] },
  { main: [0.4, 0.5, 1], alt: [0.95, 0.35, 1], deep: [0.25, 0.1, 0.7] },
  { main: [1, 0.4, 0.1], alt: [1, 0.15, 0.4], deep: [0.6, 0.04, 0.08] },
];
const ART_THEME = { main: [1, 0.1, 0.22], alt: [1, 0.3, 0.75], deep: [0.5, 0, 0.1] };
const themeOf = cur => cur.isSkill ? ART_THEME : THEMES[cur.move.fx ?? 0];
const UP = { x: 0, y: 1, z: 0 };

function hitEffects(player, cur, hit, target, launch) {
  const f = facing(player), r = rightOf(f);
  const away = flat({ x: target.location.x - player.location.x, z: target.location.z - player.location.z }) ?? f;
  // a cut throws the target the way the blade travels; thrusts and slams push it straight away
  const dir = hit.side ? (flat({ x: away.x * 0.45 + r.x * hit.side, z: away.z * 0.45 + r.z * hit.side }) ?? away) : away;
  const big = cur.move.heavy || cur.isSkill;
  if (!UNSTOPPABLE.has(target.typeId)) {
    const lift = launch ? 1.0 : hit.lift, force = launch ? 0.15 : hit.kb;
    // thrown a tick after the damage, so the game's own hurt reaction does not swallow it
    if (force > 0 || lift) after(1, () => { if (alive(target)) hurl(target, dir, force, lift); });
    const isMob = target.typeId !== "minecraft:player";
    effect(target, "slowness", big ? 4 : 2, 255);                  // hit-stop: the target freezes for an instant
    if (hit.stun > 0) {
      effect(target, "slowness", hit.stun, 6);
      if (isMob) effect(target, "weakness", Math.max(10, hit.stun), 20);
    }
    if (launch || (cur.aerial && !cur.move.dive)) {          // carried up and held in the air for the follow-up
      effect(target, "levitation", launch ? 11 : 6, launch ? 4 : 2);
      effect(target, "slow_falling", launch ? 50 : 30, 0);
    } else if (cur.aerial) { try { target.removeEffect("slow_falling"); target.removeEffect("levitation"); } catch { /* none */ } }   // the dive slams it down
  }
  if (cur.w.fire) { try { target.setOnFire(4 * cur.w.fire, true); } catch { /* fire immune */ } }
  const l = target.location, at = { x: l.x, y: l.y + 1, z: l.z }, dim = target.dimension;
  const theme = themeOf(cur);
  fx(dim, "minecraft:critical_hit_emitter", at);
  starburst(dim, at, big ? 3 : 1.9, [1, 1, 1]);
  starburst(dim, at, big ? 2.2 : 1.4, theme.main);
  streak(dim, at, { x: r.x, y: (Math.random() - 0.5) * 1.6, z: r.z }, big ? 6 : 4, theme.main);       // cut line through the target
  if (big) streak(dim, at, { x: r.x, y: (Math.random() - 0.5) * 1.6, z: r.z }, 5, theme.alt);
  embers(dim, at, theme.alt);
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

// Layered impact sounds: a base thud plus a second voice that depends on the kind of blow.
function hitSound(player, cur, launch) {
  const m = cur.move, pitch = 0.95 + Math.random() * 0.2;
  sfx(player, "game.player.attack.strong", 0.9, m.heavy ? 0.75 : pitch);
  if (cur.exec || m.thrust) sfx(player, "item.trident.hit", 0.9, 0.8);
  else if (m.heavy || cur.isSkill) sfx(player, "mob.irongolem.hit", 0.7, 0.6);
  else sfx(player, "item.trident.hit", 0.5, 1.3 + Math.random() * 0.2);
  if (launch) sfx(player, "mob.enderdragon.flap", 0.6, 1.5);
}

function resolve(player, st, cur, hit, index) {
  if (!alive(player) || st.cur !== cur) return;
  const cls = CLASSES[cur.w.cls], t = now();
  let targets;
  if (cur.exec) {                                     // the chest thrust only ever hits the stunned target
    const e = cur.exec, d = alive(e) ? Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z) : 99;
    targets = d <= hit.range ? [e] : [];
  } else if (hit.detonate) {
    targets = [...cur.marked.values()].filter(alive);
  } else {
    targets = findTargets(player, hit);
    if (hit.mark) {
      targets = targets.filter(e => !cur.marked.has(e.id));
      for (const e of targets) cur.marked.set(e.id, e);
    } else if (!cur.isSkill && hit.arc < 360) targets = targets.slice(0, cls.strikes ?? 2);   // weapons cleave a limited number of foes
  }
  // five steps in a row that all connected: the finisher launches, and the fight continues in the air
  if (targets.length && cur.step !== undefined && !cur.counted) {
    cur.counted = true;
    st.chainHits = cur.step === 0 ? 1 : (st.chainHits ?? 0) + 1;
  }
  const launch = targets.length > 0 && cur.step === cls.combo.length - 1 && st.chainHits === cls.combo.length && !!cls.aerial;
  const boost = t < st.buffUntil ? CFG.JUST_DODGE_BOOST : 1;
  for (const e of targets) {
    const dmg = cur.w.dmg * hit.mult * boost;
    scriptDamage(player, e, dmg);
    if (!alive(e)) continue;
    hitEffects(player, cur, hit, e, launch);
    if (cur.exec) pierce(e); else noteDamage(e, dmg);
  }
  if (hit.quake) quake(player, hit.range, themeOf(cur));
  if (!targets.length) return;
  hitSound(player, cur, launch);
  shake(player, cur.move.heavy || cur.isSkill ? 0.9 : 0.5, 0.15, "rotational");   // the view kicks with every hit that lands
  effect(player, "slowness", 2, 3);                                                // hit-stop on the attacker: barely a beat
  if (!cur.isSkill) st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + cls.gain * Math.min(targets.length, 3));
  st.lastCombat = t;
  if (boost > 1) st.buffUntil = 0;
  if (!cur.worn && cur.w.item) { cur.worn = true; wear(player, cur.w.item); }
  if (launch) {
    st.chainHits = 0; st.combo = 0;
    st.air = { until: t + 55, step: 0, start: t };
    flash(st, "bw.msg.air", t, 30);
    effect(player, "slow_falling", 30, 0);
    after(1, () => { if (alive(player)) knock(player, facing(player), 0.25, 0.92); });   // follow the targets up
  }
}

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
        starburst(dim, c, s.r * 0.9, theme.main);                         // flash at the heart of the stroke
        // motes thrown off along the arc: two directions in the cut's plane, built from the normal
        const u = Math.abs(n.y) > 0.9 ? { x: 1, y: 0, z: 0 } : { x: -n.z, y: 0, z: n.x };
        const ul = Math.hypot(u.x, u.y, u.z) || 1, ux = u.x / ul, uy = u.y / ul, uz = u.z / ul;
        const v = { x: n.y * uz - n.z * uy, y: n.z * ux - n.x * uz, z: n.x * uy - n.y * ux };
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
  if (st.air && t < st.air.until && cls.aerial && st.air.step < cls.aerial.length) {      // an opened air combo comes first
    const move = cls.aerial[st.air.step++];
    if (st.air.step >= cls.aerial.length) st.air = null;       // the dive ends the air combo
    return { move, aerial: true };
  }
  st.air = null;
  const victim = cls.exec ? stunnedTargetFor(player) : null;
  if (victim) { st.combo = 0; return { move: cls.exec, exec: victim }; }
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
  const step = st.combo % cls.combo.length;
  st.combo = (step + 1) % cls.combo.length;
  st.comboShown = step + 1;
  return { move: cls.combo[step], step };
}

// One whoosh per kind of move, so a chain has a rhythm you can hear.
function swingSound(player, cur) {
  const m = cur.move;
  if (cur.isSkill) { sfx(player, "item.trident.riptide_1", 0.8, 0.9); return; }
  const pitch = cur.exec ? 0.8 : m.heavy ? 0.7 : m.thrust ? 1.6 : [1.3, 1.15, 0.95, 1.6, 0.7][cur.step ?? 0];
  sfx(player, "item.trident.throw", 0.55, pitch);
  if (m.heavy || (m.vfx?.[0]?.s ?? 0) > 300) sfx(player, "mob.enderdragon.flap", 0.35, 1.7);
}

/** Starts a move if the player is free to act. Returns the running move when one started this tick. */
export function startAttack(player, st, w) {
  const t = now();
  if (st.attackTick === t) return st.cur;
  if (t < st.stunUntil || t < st.hitLockUntil) return null;       // stunned or just hit: no attacking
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
  const picked = pickMove(player, st, w, t), move = picked.move;
  // a target opened up by the chest thrust can be hammered: no recovery between blows while its stun lasts
  const frenzy = !picked.exec && !picked.isSkill && !!stunnedTargetFor(player, true);
  const cur = { ...picked, w, start: t, isSkill: !!picked.isSkill, marked: new Map(), worn: false, frenzy };
  st.cur = cur; st.attackTick = t; st.lastCombat = t;
  st.busyUntil = t + (frenzy ? CFG.FRENZY_TICKS : move.dur);
  st.comboUntil = t + move.dur + CFG.COMBO_WINDOW;
  action(player, st, move.anim, t);
  scheduleTrail(player, st, cur);
  swingSound(player, cur);
  if (move.iframes) st.iframeUntil = Math.max(st.iframeUntil, t + move.iframes);
  if (cur.aerial) {
    if (move.dive) knock(player, facing(player), 0.35, -1.3);                      // crash back down
    else { effect(player, "slow_falling", 14, 0); knock(player, aimDir(player), 0.12, 0.34); }   // stay up with the targets
  } else if (move.lunge && !frenzy) {
    const l = move.lunge;
    after(l.t, () => {
      if (!alive(player) || st.cur !== cur) return;
      let dir = aimDir(player);
      if (cur.exec && alive(cur.exec)) dir = flat({ x: cur.exec.location.x - player.location.x, z: cur.exec.location.z - player.location.z }) ?? dir;
      knock(player, dir, l.f, l.up ?? 0);
    });
  }
  move.hits.forEach((hit, i) => after(frenzy ? Math.min(hit.t, 1 + i) : hit.t, () => resolve(player, st, cur, hit, i)));
  return cur;
}

export function onSwing(player) {
  const st = getState(player);
  if (!st.mode) return;
  const w = classify(player);
  if (w) startAttack(player, st, w);
}

/** Per-tick upkeep of attack state. */
export function tickAttack(player, st, t) {
  if (st.air && (t >= st.air.until || (player.isOnGround && t - st.air.start > 8))) st.air = null;
}

/** Weapon wear for scripted hits (the game's own melee, and with it durability loss, is cancelled). */
function wear(player, item) {
  let slot, creative = false;
  try {
    if (!item.getComponent("minecraft:durability")) return;
    slot = player.selectedSlotIndex;
    creative = String(player.getGameMode()).toLowerCase() === "creative";
  } catch { return; }
  if (creative) return;
  after(1, () => {
    try {
      if (!alive(player)) return;
      const box = player.getComponent("minecraft:inventory").container;
      const it = box.getItem(slot);
      const dc = it?.typeId === item.typeId ? it.getComponent("minecraft:durability") : undefined;
      if (!dc) return;
      const unbreaking = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
      if (Math.random() >= 1 / (unbreaking + 1)) return;
      if (dc.damage + 1 > dc.maxDurability) { box.setItem(slot, undefined); sfx(player, "random.break"); }
      else { dc.damage = dc.damage + 1; box.setItem(slot, it); }
    } catch { /* inventory changed underneath us */ }
  });
}
export { isStunned };
