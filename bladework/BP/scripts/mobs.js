// Mobs fight with motions too. When a humanoid mob is about to land its normal instant hit, that hit is cancelled and
// replaced by a move: a wind-up you can see, then a strike that only connects if you are still in reach and in front
// of it - so mob attacks can be dodged, guarded and parried like a player's. They also flinch, stagger and slump.
import { world } from "@minecraft/server";
import { CFG, RIVALS, SHADE } from "./config.js";
import { isStunned, setMobStunHandler } from "./status.js";
import { getState } from "./state.js";
import { action, STYLE } from "./living.js";
import { classify } from "./weapons.js";
import { CLASSES } from "./moves.js";
import { now, alive, flat, facing, rightOf, knock, hurl, sfx, effect, after, starburst, clash, strokeArc, ring, streak, embers, STRIKE } from "./util.js";
import { RIGS, CLIP_TICKS, LINKS, THEMES, STRINGS, MOVE } from "./rpg_rigs.js";

for (const [id, as] of [["rpg:m_castle_guard", "rpg:m_cursed_armor"], ["rpg:m_castle_captain", "rpg:m_dark_knight"]]) RIGS[id] = RIGS[as];      // the garrison of a castle (tools/garrison.py)

export const DUELIST = "bw:duelist", MASTER = "bw:blademaster", BEAST = "bw:ravener";
/** Bosses whose own script chooses their moves (master.js, beast.js): their plain AI hits never land. */
const BRAINED = new Set([MASTER, BEAST, SHADE, ...RIVALS]);
/** Reaction animations for models that are not humanoid. */
const REACT = { [BEAST]: { hit: "rv.hit", stagger: "rv.stagger", stun: "rv.stun", stuck: "rv.stuck", ready: "rv.ready",
  parry: "rv.parry", backstep: "rv.hop", step_right: "rv.hop", step_left: "rv.hop" } };
for (const [id, k] of [["bw:serion", "onehand"], ["bw:mirelle", "dagger"], [SHADE, "dagger"], ["bw:garrod", "heavy"]])
  REACT[id] = Object.fromEntries(["hit", "stagger", "stun", "parry", "backstep", "step_right", "step_left"].map(n => [n, `${k}.${n}`]));
// Arcania field monsters: each rig has its own clips (tools/mob_moves.py) for every reaction
const RIG_REACT = { hit: "flinch", stagger: "stagger", stun: "stun", stuck: "stuck", ready: "ready", parry: "parry",
  backstep: "dodge_back", step_right: "dodge_right", step_left: "dodge_left" };
/** The rig of an Arcania field monster that moves in this grammar (not the bosses), or undefined. */
export const rigOf = mob => { const r = RIGS[mob.typeId]; try { return r && !mob.hasTag("rpg_b2") ? r : undefined; } catch { return undefined; } };
const react = (mob, kind, usual) => { const r = RIGS[mob.typeId]; return r ? `rm.${r[0]}.${RIG_REACT[kind]}` : REACT[mob.typeId]?.[kind] ?? usual; };
const isRpg = mob => mob.typeId.startsWith("rpg:");
// How readily each duelling boss defends itself: chance and cooldown (ticks) of parries and dodges.
const DUEL = {
  [DUELIST]: { parry: () => CFG.DUELIST_PARRY, dodge: () => CFG.DUELIST_DODGE, parryCd: 45, dodgeCd: 50 },
  [MASTER]: { parry: () => CFG.MASTER_PARRY, dodge: () => CFG.MASTER_DODGE, parryCd: 28, dodgeCd: 32 },
  [BEAST]: { parry: () => CFG.BEAST_PARRY, dodge: () => CFG.BEAST_DODGE, parryCd: 50, dodgeCd: 60 },
};
/** For a brain of its own (rivals.js): how it parries and dodges - { parry(mob, player), dodge(mob, player), parryCd, dodgeCd, wait(), dodged(mob), parried(mob, player) }. */
export const setDuel = (id, k) => { DUEL[id] = k; };
// Arcania knights and guards turn a blow aside or slip it now and then (less than a duelling boss)
const KNIGHTLY = /knight|guard|templar|soldier|guardian|seraph|armor|dragonkin/;
for (const [id, [, set]] of Object.entries(RIGS))
  if (set === "armed" && KNIGHTLY.test(id)) DUEL[id] = { parry: () => 0.14, dodge: () => 0.1, parryCd: 60, dodgeCd: 70 };
/** Set by master.js: called when the Blademaster parries, so it can answer at once. */
let onMasterParry = null;
export const setMasterParryHandler = fn => { onMasterParry = fn; };

/** Mobs whose models share the humanoid bones the animations use. */
/** Has this mob the motions of this grammar (wind-ups, flinches, staggers)? */
const moving = mob => HUMANOID.has(mob.typeId) || !!rigOf(mob);
export const HUMANOID = new Set([
  "minecraft:zombie", "minecraft:husk", "minecraft:drowned", "minecraft:zombie_villager_v2", "minecraft:zombie_villager",
  "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:skeleton", "minecraft:stray",
  "minecraft:bogged", "minecraft:wither_skeleton", "minecraft:vindicator", "minecraft:enderman", DUELIST, MASTER, BEAST, SHADE, ...RIVALS,
]);
const ARMED = new Set([DUELIST, MASTER, SHADE, ...RIVALS, "minecraft:wither_skeleton", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:vindicator", "minecraft:zombie_pigman"]);

// hit: tick the strike lands; total: length of the move; range in blocks; mult: share of the mob's normal damage
const MOVES = {
  unarmed: [
    { anim: "mob.swipe_r", hit: 10, total: 18, range: 2.8, mult: 1.0, high: true },
    { anim: "mob.swipe_l", hit: 10, total: 18, range: 2.8, mult: 1.0, high: true },
    { anim: "mob.slam", hit: 14, total: 24, range: 3.0, mult: 1.4, heavy: true, cone: 0.55 },
  ],
  armed: [
    { anim: "mob.cut_r", hit: 10, total: 20, range: 3.2, mult: 1.0, high: true },
    { anim: "mob.cut_l", hit: 10, total: 20, range: 3.2, mult: 1.0, high: true },
    { anim: "mob.chop", hit: 13, total: 24, range: 3.2, mult: 1.35, heavy: true, cone: 0.6 },
  ],
};

MOVES.duelist = [...MOVES.armed, { anim: "mob.thrust", hit: 9, total: 19, range: 4.4, mult: 1.2, line: 1.0 }];

const active = new Map();     // mob id -> { until, cancelled, move }
const duel = new Map();       // duelist id -> { parryAt, dodgeAt, dodgeUntil }
const duelOf = id => { let d = duel.get(id); if (!d) { d = { parryAt: -999, dodgeAt: -999, dodgeUntil: 0 }; duel.set(id, d); } return d; };
const playing = new Map();    // mob id -> token of the animation currently shown
let striking = false, unblockable = false;
/** True while the blow being dealt is one that a held guard does not stop (a timed parry still does). */
export const isUnblockable = () => unblockable;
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

const locked = new Map();     // mob id -> { until, again }: struck mobs cannot attack for a moment, like struck players
const isLocked = (mob, t = now()) => (locked.get(mob.id)?.until ?? 0) > t;

/** Read-only check, used before damage lands: should this mob's instant hit be replaced by a move? */
export function interceptMobHit(mob) {
  if (isRpg(mob)) {                                    // Arcania field monsters: their hit becomes a string of moves
    if (!CFG.MOB_MOVES || !rigOf(mob)) return null;
    try { if (mob.getProperty("rpg:sk")) return "busy"; } catch { /* no such property */ }      // casting its own skill
  }
  if (BRAINED.has(mob.typeId)) return "busy";          // its own brain chooses its moves; plain hits never land
  if (!CFG.MOB_MOVES || !moving(mob)) return null;
  if (isStunned(mob.id) || isLocked(mob)) return "busy";    // stunned or just hit: it cannot strike
  const cur = active.get(mob.id);
  return cur && now() < cur.until ? "busy" : "start";
}

const unit3 = v => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
/** Draws a move's effect strokes (same data as the players' moves) around a mob. */
function mobFx(mob, s, theme, reach = 99) {
  const K = CFG.FX_SCALE;
  const f = facing(mob), r = rightOf(f), o = mob.location, dim = mob.dimension;
  const world = v => ({ x: r.x * v[0] + f.x * v[2], y: v[1], z: r.z * v[0] + f.z * v[2] });
  const at = p => ({ x: o.x + r.x * p[0] + f.x * p[2], y: o.y + p[1], z: o.z + r.z * p[0] + f.z * p[2] });
  if (s.n) {
    const life = s.s > 300 ? 0.5 : 0.32, c = at(s.c), n = world(unit3(s.n)), R = Math.min(s.r * K, reach + 0.2);     // never drawn past what it can hit
    // `k`: that many parallel strokes side by side - the marks of a claw
    for (let i = 0; i < (s.k ?? 1); i++) {
      const off = (i - ((s.k ?? 1) - 1) / 2) * 0.34;
      strokeArc(dim, { x: c.x + n.x * off, y: c.y + n.y * off, z: c.z + n.z * off }, n, R - Math.abs(off) * 0.5, life, s.s * 0.45 / life / (s.k ? 1.6 : 1),
        i % 2 ? { ...theme, main: theme.alt, alt: theme.main } : theme);
    }
    if (s.s > 300) ring(dim, c, { x: 0, y: 1, z: 0 }, R * 1.1, 0.45, theme.alt);
    for (let i = 0; i < 4; i++) { const a = Math.random() * 6.28; embers(dim, { x: c.x + Math.cos(a) * R * 0.9, y: c.y, z: c.z + Math.sin(a) * R * 0.9 }, i % 2 ? theme.main : theme.alt); }
    return;
  }
  const end = [s.b[0], s.b[1], Math.min(s.b[2], Math.max(s.a[2] + 1, reach))];             // a thrust's light stops where its reach does
  const d = [end[0] - s.a[0], end[1] - s.a[1], end[2] - s.a[2]], len = Math.hypot(...d), n = world(unit3(d));
  const mid = at(s.a.map((v, i) => (v + end[i]) / 2)), tip = at(end);
  streak(dim, mid, n, len * 1.5, [1, 1, 1]); streak(dim, mid, { x: n.x, y: n.y + 0.05, z: n.z }, len * 1.2, theme.main);
  ring(dim, mid, n, 1.1, 0.3, theme.alt); ring(dim, tip, n, 1.6, 0.36, theme.main);
  starburst(dim, tip, 1.8, theme.main); embers(dim, tip, theme.alt);
}

/**
 * Starts a mob's move against `target`; `damage` is what its normal hit would have dealt. Without `move` one is picked
 * for the kind of mob. A move may have several hit ticks (`hits`), a lunge, effect strokes (`vfx`, `theme`), and may be
 * `unblockable` (a held guard does not stop it; it has to be dodged, or parried with good timing).
 *
 * Every move opens with a short preparation (`pre` ticks, by default CFG.MOB_WINDUP) in which the mob visibly gathers
 * itself, and every blow's direction is fixed CFG.AIM_LOCK ticks before it lands. What it then hits is a shape in that
 * direction: a cone (`cone` = cosine of its half angle), a lane (`line` = half width, for thrusts) or everything around
 * (`arc: 360`). Stepping out of the shape in those last ticks makes the blow miss; dodging too early lets it re-aim.
 */
export function startMobMove(mob, target, damage, move = null) {
  if (!alive(mob) || !alive(target)) return null;
  if (!move && rigOf(mob)) return rpgString(mob, target, damage);
  const t = now(), set = MOVES[mob.typeId === DUELIST ? "duelist" : ARMED.has(mob.typeId) ? "armed" : "unarmed"];
  move = move ?? set[Math.floor(Math.random() * set.length)];
  const hits = move.hits ?? [move.hit];
  const boss = CFG.MOB_WINDUP > 0 && !isRpg(mob) && (!!DUEL[mob.typeId] || BRAINED.has(mob.typeId)) ? CFG.BOSS_WINDUP : 0;
  const pre = move.pre !== undefined ? (move.pre > 0 ? move.pre + Math.round(boss / 2) : 0)
    : CFG.MOB_WINDUP > 0 ? CFG.MOB_WINDUP + (move.heavy ? 2 : 0) + boss : 0;
  const first = pre + (hits[0] ?? move.total);
  const cur = { start: t, until: t + pre + move.total + (move.rest ?? 6), cancelled: false, move, landed: false };
  active.set(mob.id, cur);
  if (active.size > 200) for (const [id, a] of active) if (a.until < t) active.delete(id);
  const live = () => !cur.cancelled && alive(mob);
  if (pre > 0) {
    mobAnim(mob, move.ready ?? react(mob, "ready", ARMED.has(mob.typeId) ? "mob.ready" : "mob.ready_u"), pre + 2);
    after(pre, () => { if (live()) mobAnim(mob, move.anim, move.total); });
  } else mobAnim(mob, move.anim, move.total);
  if (!move.lunge) effect(mob, "slowness", first + 2, 255);          // it commits to the blow
  const l = mob.location;
  const tell = move.unblockable ? [1, 0.05, 0.05] : move.heavy ? [1, 0.2, 0.1] : [1, 0.85, 0.4];
  starburst(mob.dimension, { x: l.x, y: l.y + 1.6, z: l.z }, move.unblockable ? 2.6 : move.heavy ? 1.6 : 1.0, tell);   // the tell
  if (move.unblockable) { ring(mob.dimension, { x: l.x, y: l.y + 0.1, z: l.z }, { x: 0, y: 1, z: 0 }, 2.2, 0.6, [1, 0.05, 0.05]); sfx(mob, "bw.clash", 0.8, 0.5); }
  sfx(mob, "bw.draw", 0.5, move.heavy ? 0.7 : 1.1);
  const toTarget = () => (alive(target) && flat({ x: target.location.x - mob.location.x, z: target.location.z - mob.location.z })) || facing(mob);
  if (move.lunge) after(pre + move.lunge.t, () => { if (live() && alive(target)) hurl(mob, toTarget(), move.lunge.f, move.lunge.up ?? 0.05); });
  for (const s of move.vfx ?? []) after(pre + s.t, () => { if (live()) mobFx(mob, s, move.theme ?? { main: [1, 1, 1], alt: [1, 0.9, 0.6], deep: [0.5, 0.4, 0.2] }, (move.range ?? 99) * CFG.HIT_SCALE); });
  const sticks = (move.heavy || !!DUEL[mob.typeId]) && !move.noStuck;
  hits.forEach((hitTick, i) => {
    let aim = null, from = null;
    after(Math.max(1, pre + hitTick - (move.lock ?? CFG.AIM_LOCK)), () => { if (live()) { aim = toTarget(); from = { ...mob.location }; } });       // from here the blow no longer follows
    if (move.dust) after(pre + hitTick, () => { if (live()) groundDust(mob, move.dust); });
    after(pre + hitTick, () => {
      if (!live() || !alive(target) || isStunned(mob.id)) return;
      const dx = target.location.x - mob.location.x, dz = target.location.z - mob.location.z, d = Math.hypot(dx, dz);
      const f = aim ?? toTarget(), ahead = dx * f.x + dz * f.z;
      const st = target.typeId === "minecraft:player" ? getState(target) : null;
      const dodged = !!st && st.dodgeAt >= cur.start;                 // the target dodged during this very move
      // The shape of the blow. Everything is a touch smaller than it looks (HIT_SCALE), and a target that is in the
      // middle of a dodge is harder still to catch, depending on WHICH dodge: a backstep shortens the blow's reach,
      // a sidestep narrows lanes and cones, and a forward roll goes under horizontal cuts (`high`) altogether.
      const K = CFG.HIT_SCALE, level = Math.abs(target.location.y - mob.location.y) <= 2.5, round = (move.arc ?? 150) >= 360;
      // a thrust is swept: it covers its lane from where it was launched to its reach beyond where the mob is now,
      // so a rushing thrust still catches (and can be parried by) someone it has run through
      const o = move.line && from ? from : mob.location, ox = target.location.x - o.x, oz = target.location.z - o.z;
      const run = Math.max(0, (mob.location.x - o.x) * f.x + (mob.location.z - o.z) * f.z), along = ox * f.x + oz * f.z, off = Math.abs(ox * f.z - oz * f.x);
      const strong = move.mults?.[i] ?? move.mult, wide = move.ranges?.[i] ?? move.range;      // (a move of several blows may give each its own)
      const shape = (reach, lane, cone, under) => level && !under &&
        (move.line ? along > -0.3 && along <= run + reach && off <= lane : d <= reach && (round || d < 0.9 || ahead / d >= cone));
      const baseCone = 1 - (1 - (move.cone ?? 0.3)) * K;
      const plain = shape(wide * K, (move.line ?? 0) * K, baseCone, false);
      const kind = st && now() - st.dodgeAt < CFG.EVADE_TICKS ? st.dodgeKind : null;
      const reached = !kind ? plain : shape(
        wide * K * (kind === "back" ? CFG.EVADE_BACK : 1),
        (move.line ?? 0) * K * (kind === "left" || kind === "right" ? CFG.EVADE_SIDE : 1),
        kind === "left" || kind === "right" ? baseCone + (1 - baseCone) * 0.55 : baseCone,
        kind === "forward" && !!move.high);
      if (plain && !reached && st) st.grazed = true;                  // it missed only because of the dodge
      const last = i === hits.length - 1;
      sfx(mob, move.heavy ? "bw.swing_heavy" : "bw.swing", 0.9, move.heavy ? 0.8 : 1);
      if (!reached) {       // a plain miss is just a miss; only a blow that was dodged goes into the ground
        if (last && !cur.landed && dodged && sticks) stuck(mob, CFG.STUCK_TICKS);
        return;
      }
      const through = dodged && now() < st.iframeUntil;                // it passes through the dodge (a skill's own invulnerability is not a dodge)
      if (!through) cur.landed = true;
      move.before?.(damage * strong, i);
      striking = true; unblockable = !!move.unblockable; STRIKE.from = from;
      try { target.applyDamage(damage * strong, { cause: "entityAttack", damagingEntity: mob }); }
      catch { /* target gone */ }
      finally { striking = false; unblockable = false; STRIKE.from = null; }
      if (through && last && !cur.landed && sticks) stuck(mob, CFG.STUCK_TICKS);
    });
  });
  return cur;
}

/** Deals a scripted blow from a mob (a shockwave, a projectile of its own) without it being taken for a plain hit. */
export function mobStrike(mob, target, amount, cause = "entityAttack", o = null) {
  striking = true; unblockable = !!o?.unblockable;
  try { return target.applyDamage(amount, { cause, damagingEntity: mob }); } catch { return false; } finally { striking = false; unblockable = false; }
}

/** The mob was hit (by `from`): it flinches (or staggers), and a light wind-up is broken off. An Arcania monster recoils away from the side it was struck on. */
export function mobHit(mob, big, lockTicks = 0, from = null) {
  if (!moving(mob) || isStunned(mob.id)) return;
  const t = now(), k = locked.get(mob.id);
  circling.delete(mob.id);
  if (!k || t >= k.again) {
    const boss = !isRpg(mob) && (!!DUEL[mob.typeId] || BRAINED.has(mob.typeId));
    const own = DUEL[mob.typeId]?.lock, lock = own ? own[0] : Math.max(lockTicks, boss ? CFG.BOSS_HIT_LOCK : CFG.MOB_HIT_LOCK);       // some weapons (the spear) hold a foe up longer
    locked.set(mob.id, { until: t + lock, again: t + lock + (own ? own[1] : boss ? CFG.BOSS_LOCK_GAP : 0) });
    if (locked.size > 300) for (const [id, v] of locked) if (v.again < t) locked.delete(id);
  }
  const cur = active.get(mob.id);
  if (k && DUEL[mob.typeId]?.lock && !big && t >= k.until && t < k.again) return;       // (one who fights as a player does was held up a moment ago: this time the blow goes through with it)
  if (cur && now() < cur.until && (big || !cur.move.heavy)) cur.cancelled = true;       // heavy blows are not interrupted by light hits
  if (cur && !cur.cancelled && now() < cur.until) return;                               // keep showing the wind-up
  if (big) mobAnim(mob, react(mob, "stagger", "onehand.stagger"), 18); else if (rigOf(mob)) {
    let side = "";
    if (from) { const f = facing(mob), r = rightOf(f), dx = from.location.x - mob.location.x, dz = from.location.z - mob.location.z, d = Math.hypot(dx, dz) || 1, x = (dx * r.x + dz * r.z) / d; side = x > 0.35 ? "_r" : x < -0.35 ? "_l" : ["", "_l", "_r"][Math.floor(Math.random() * 3)]; }
    const clip = `${rigOf(mob)[0]}.flinch${side}`; mobAnim(mob, "rm." + clip, CLIP_TICKS[clip] ?? 10);
  } else mobAnim(mob, react(mob, "hit", "onehand.hit"), 6);
}

/** A stunned mob slumps and sways for as long as the stun lasts. */
export function mobStunned(mob, ticks) {
  if (!moving(mob)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  mobAnim(mob, react(mob, "stun", "onehand.stun"), ticks);
}

setMobStunHandler(mobStunned);

/** Is this mob heaving at a weapon stuck in the ground? */
export const isStuck = mob => { const a = active.get(mob.id); return !!a?.cancelled && a.until > now(); };

/** The blow went into the ground: the mob heaves at its weapon and wrenches it free - an opening. */
export function stuck(mob, ticks = CFG.STUCK_TICKS) {
  if (!moving(mob) || !alive(mob) || isStunned(mob.id)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  active.set(mob.id, { until: now() + ticks, cancelled: true, move: { heavy: true } });
  mobAnim(mob, react(mob, "stuck", "mob.stuck"), ticks);
  effect(mob, "slowness", ticks, 255); effect(mob, "weakness", ticks, 255);
  sfx(mob, "bw.thud", 0.9, 0.7);
}

// ---- the Duelist: it reads the player's attacks -------------------------------------------------------------------
const free = (mob, t) => !isStunned(mob.id) && !((active.get(mob.id)?.until ?? 0) > t) && !isLocked(mob, t);
// Defending is another matter: a boss that was just struck cannot attack, but it can still parry and dodge -
// only its own moves and the recovery after them leave it open.
const canDefend = (mob, t) => !isStunned(mob.id) && !((active.get(mob.id)?.until ?? 0) > t);

/** A player starts a move near a duelist: it may slip out of the way (back or to a side). */
export function duelistsReact(player, t) {
  let near;
  try {
    near = [...player.dimension.getEntities({ location: player.location, maxDistance: 5.5, families: ["bw_duelist"] }),
            ...player.dimension.getEntities({ location: player.location, maxDistance: 5.5, families: ["rpg_mob"] })].filter(e => DUEL[e.typeId]);
  } catch { return; }
  const f = facing(player);
  for (const e of near) {
    const d = duelOf(e.id);
    const dx = e.location.x - player.location.x, dz = e.location.z - player.location.z, gap = Math.hypot(dx, dz) || 1;
    const k = DUEL[e.typeId];
    if (!canDefend(e, t) || t - d.dodgeAt < k.dodgeCd || (dx * f.x + dz * f.z) / gap < 0.3 || Math.random() > k.dodge(e, player)) continue;
    const go = () => {
      if (!alive(e) || !canDefend(e, now())) return;
      d.dodgeUntil = now() + 9; k.dodged?.(e);
      const away = { x: dx / gap, z: dz / gap }, side = rightOf(away), roll = Math.random();
      const dir = roll < 0.5 ? away : roll < 0.75 ? side : { x: -side.x, z: -side.z };
      hurl(e, dir, 1.5, 0.18);
      const how = roll < 0.5 ? "backstep" : roll < 0.75 ? "step_right" : "step_left";
      mobAnim(e, react(e, how, "onehand." + how), 8);
      sfx(e, "bw.swing", 0.7, 1.4);
    };
    d.dodgeAt = t; const late = k.wait?.(e) ?? 0;                          // (one who fights as a player does sees the blow a moment after it begins)
    if (late > 0) after(late, go); else go();
  }
}
/** One who has been struck again and again breaks out of it: free of the last blow, and clear of the next for `n` ticks. */
export function slip(mob, n) { locked.set(mob.id, { until: 0, again: now() + 40 }); const c = active.get(mob.id); if (c) c.cancelled = true; const d = duelOf(mob.id); d.dodgeAt = now(); d.dodgeUntil = now() + n; }
/** True while a duelist's dodge carries it clear of a blow. */
export const isMobDodging = mob => !!DUEL[mob.typeId] && (duel.get(mob.id)?.dodgeUntil ?? 0) > now();
export const isFree = mob => free(mob, now());

/** A blow is about to land on a duelist: it may turn it aside, throwing the attacker off balance. Returns true if parried. */
export function duelistParry(mob, player, st) {
  const k = DUEL[mob.typeId];
  if (!k) return false;
  const t = now(), d = duelOf(mob.id);
  const cut = CLASSES[classify(player)?.cls]?.parryCut ?? 1;            // a spear is hard to turn aside
  if (!canDefend(mob, t) || t - d.parryAt < k.parryCd || Math.random() >= k.parry(mob, player) * cut) return false;
  const f = facing(mob), dx = player.location.x - mob.location.x, dz = player.location.z - mob.location.z, gap = Math.hypot(dx, dz) || 1;
  if ((dx * f.x + dz * f.z) / gap < 0.2) return false;                    // only what it can see coming
  d.parryAt = t;
  mobAnim(mob, react(mob, "parry", "onehand.parry"), 9);
  const l = mob.location;
  clash(mob.dimension, { x: l.x + f.x * 0.9, y: l.y + 1.25, z: l.z + f.z * 0.9 });
  sfx(mob, "bw.clash", 1, 1.2);
  // the attacker reels: their move is broken and they cannot strike for a moment
  st.cur = null; st.hitLockUntil = Math.max(st.hitLockUntil, t + 14); st.busyUntil = Math.max(st.busyUntil, t + 10); st.combo = 0;
  const w = classify(player);
  if (w) action(player, st, STYLE[w.cls] + ".stagger", t);
  knock(player, { x: dx / gap, z: dz / gap }, 0.7, 0.1);
  if (mob.typeId === MASTER) onMasterParry?.(mob, player);
  k.parried?.(mob, player);
  return true;
}

// ---- Arcania field monsters: strings of moves, and circling their prey between them -----------------------------------
/** One move of a rig as startMobMove takes it: the `_a` clip is the wind-up (held a little), the `_b` clip the blow. After `prev` it winds up out of that blow's end. */
function rigMove(rig, name, prev, bias) {
  const m = MOVE[name], ready = prev && CLIP_TICKS[`${rig}.${name}_a_${prev}`] ? `${name}_a_${prev}` : `${name}_a`;
  const a = CLIP_TICKS[`${rig}.${ready}`] ?? 6, b = CLIP_TICKS[`${rig}.${name}_b`] ?? 16;
  const hold = prev ? 0 : Math.max(0, 3 + (m.heavy ? 3 : 0) + bias);         // the first blow of a string is shown longer
  return { ...m, name, theme: THEMES[m.theme], anim: `rm.${rig}.${name}_b`, ready: `rm.${rig}.${ready}`, pre: a + hold, total: b, rest: 4 };
}

/**
 * A string of moves (STRINGS in rpg_rigs.js). A blow that is followed by another is not played out: the next wind-up takes
 * over at its LINKS tick and starts from the very pose it is in. It follows only if the prey is still there and nothing broke it.
 */
function rpgString(mob, target, damage) {
  const [rig, set] = rigOf(mob), all = STRINGS[set] ?? STRINGS.unarmed;
  let lv = 0;
  try { lv = Number(mob.getDynamicProperty("rpg:lv") ?? 0); } catch { /* none */ }
  const pool = lv >= 60 ? all : all.filter(s => s.length < 3 && !s.some(n => MOVE[n].strong));      // the three-blow strings are for the strong ones
  const string = pool[Math.floor(Math.random() * pool.length)];
  circling.delete(mob.id);
  const step = i => {
    if (!alive(mob) || !alive(target)) return null;
    const move = rigMove(rig, string[i], string[i - 1], lv >= 60 ? -1 : 0), cur = startMobMove(mob, target, damage, move);
    if (!cur || i + 1 >= string.length) return cur;
    after(Math.max(1, move.pre + Math.max(move.hit + 1, LINKS[`${rig}.${string[i]}`] ?? move.total)), () => {
      if (cur.cancelled || active.get(mob.id) !== cur || !alive(mob) || !alive(target) || isStunned(mob.id) || isLocked(mob)) return;
      const d = Math.hypot(target.location.x - mob.location.x, target.location.z - mob.location.z);
      if (d <= (MOVE[string[i + 1]].range ?? 3) + 1.2) step(i + 1);
    });
    return cur;
  };
  return step(0);
}

/** Dust thrown up where a heavy blow meets the ground, `r` blocks round. */
function groundDust(mob, r) {
  const f = facing(mob), l = mob.location, c = { x: l.x + f.x * 1.2, y: l.y + 0.1, z: l.z + f.z * 1.2 };
  ring(mob.dimension, c, { x: 0, y: 1, z: 0 }, r * 1.3, 0.35, [0.85, 0.78, 0.66]);
  for (let i = 0; i < 5; i++) { const a = i * 1.257 + Math.random(); try { mob.dimension.spawnParticle("minecraft:basic_smoke_particle", { x: c.x + Math.cos(a) * r * 0.6, y: c.y, z: c.z + Math.sin(a) * r * 0.6 }); } catch { /* unloaded */ } }
}

// What a monster is heard to say as it threatens its prey, by rig (vanilla sounds)
const TAUNTS = { biped: "mob.zombie.say", quad: "mob.wolf.growl", spider: "mob.spider.say", flyer: "mob.phantom.idle", wisp: "mob.vex.ambient", slime: "mob.slime.big", serpent: "mob.cat.hiss",
  s_skeleton: "mob.skeleton.say", s_templar: "mob.wither_skeleton.ambient", s_troll: "mob.ravager.ambient", s_golem: "mob.irongolem.repair", s_succubus: "mob.vex.ambient" };

const circling = new Map();    // mob id -> { mob, prey, until, side }
const circleAt = new Map();    // mob id -> earliest tick it may circle again
/** Between strings a monster that squares up to its prey from a few blocks off may circle it, guard up, before closing in. */
export function tickRpgMobs(t) {
  if (!CFG.MOB_MOVES || t % 3) return;
  for (const [id, c] of circling) {
    const mob = c.mob, p = c.prey;
    if (t >= c.until || !alive(mob) || !alive(p)) { circling.delete(id); continue; }
    const dx = p.location.x - mob.location.x, dz = p.location.z - mob.location.z, d = Math.hypot(dx, dz) || 1;
    const pull = (d - 3.6) * 0.12;                                          // keep about 3.6 blocks off
    hurl(mob, { x: -dz / d * c.side + dx / d * pull, z: dx / d * c.side + dz / d * pull }, 0.32, 0);
  }
  if (t % 15) return;
  for (const player of world.getAllPlayers()) {
    let near;
    try { near = player.dimension.getEntities({ location: player.location, maxDistance: 6.5, families: ["rpg_mob"] }); } catch { continue; }
    for (const mob of near) {
      const r = rigOf(mob);
      if (!r || r[0] === "slime" || circling.has(mob.id) || (circleAt.get(mob.id) ?? 0) > t || !free(mob, t)) continue;
      const dx = player.location.x - mob.location.x, dz = player.location.z - mob.location.z, d = Math.hypot(dx, dz) || 1;
      if (d < 2.6 || d > 6.2) continue;
      const f = facing(mob);
      if ((f.x * dx + f.z * dz) / d < 0.75) continue;                     // only one that is squaring up to this player
      circleAt.set(mob.id, t + 60 + Math.floor(Math.random() * 60));
      if (Math.random() > 0.4) continue;
      if (r[0] !== "slime" && Math.random() < 0.25) {                       // or stop and threaten it
        const clip = r[1] === "unarmed" && CLIP_TICKS[`${r[0]}.taunt_u`] ? "taunt_u" : "taunt", n = CLIP_TICKS[`${r[0]}.${clip}`] ?? 24;
        mobAnim(mob, `rm.${r[0]}.${clip}`, n); effect(mob, "slowness", n, 3); sfx(mob, TAUNTS[r[0]] ?? "mob.zombie.say", 1, 0.8);
        continue;
      }
      const ticks = 18 + Math.floor(Math.random() * 18), side = Math.random() < 0.5 ? 1 : -1;
      circling.set(mob.id, { mob, prey: player, until: t + ticks, side });
      mobAnim(mob, `rm.${r[0]}.circle_${side > 0 ? "l" : "r"}`, ticks);
    }
  }
  if (circleAt.size > 500) for (const [id, v] of circleAt) if (v < t) circleAt.delete(id);
}
