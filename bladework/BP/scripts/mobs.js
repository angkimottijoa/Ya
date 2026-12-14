// Mobs fight with motions too. When a humanoid mob is about to land its normal instant hit, that hit is cancelled and
// replaced by a move: a wind-up you can see, then a strike that only connects if you are still in reach and in front
// of it - so mob attacks can be dodged, guarded and parried like a player's. They also flinch, stagger and slump.
import { CFG } from "./config.js";
import { isStunned, setMobStunHandler } from "./status.js";
import { getState } from "./state.js";
import { action, STYLE } from "./living.js";
import { classify } from "./weapons.js";
import { CLASSES } from "./moves.js";
import { now, alive, flat, facing, rightOf, knock, hurl, sfx, effect, after, starburst, clash, strokeArc, ring, streak, embers, STRIKE } from "./util.js";

export const DUELIST = "bw:duelist", MASTER = "bw:blademaster", BEAST = "bw:ravener";
/** Bosses whose own script chooses their moves (master.js, beast.js): their plain AI hits never land. */
const BRAINED = new Set([MASTER, BEAST]);
/** Reaction animations for models that are not humanoid. */
const REACT = { [BEAST]: { hit: "rv.hit", stagger: "rv.stagger", stun: "rv.stun", stuck: "rv.stuck", ready: "rv.ready",
  parry: "rv.parry", backstep: "rv.hop", step_right: "rv.hop", step_left: "rv.hop" } };
const react = (mob, kind, usual) => REACT[mob.typeId]?.[kind] ?? usual;
// How readily each duelling boss defends itself: chance and cooldown (ticks) of parries and dodges.
const DUEL = {
  [DUELIST]: { parry: () => CFG.DUELIST_PARRY, dodge: () => CFG.DUELIST_DODGE, parryCd: 45, dodgeCd: 50 },
  [MASTER]: { parry: () => CFG.MASTER_PARRY, dodge: () => CFG.MASTER_DODGE, parryCd: 28, dodgeCd: 32 },
  [BEAST]: { parry: () => CFG.BEAST_PARRY, dodge: () => CFG.BEAST_DODGE, parryCd: 50, dodgeCd: 60 },
};
/** Set by master.js: called when the Blademaster parries, so it can answer at once. */
let onMasterParry = null;
export const setMasterParryHandler = fn => { onMasterParry = fn; };

/** Mobs whose models share the humanoid bones the animations use. */
export const HUMANOID = new Set([
  "minecraft:zombie", "minecraft:husk", "minecraft:drowned", "minecraft:zombie_villager_v2", "minecraft:zombie_villager",
  "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:skeleton", "minecraft:stray",
  "minecraft:bogged", "minecraft:wither_skeleton", "minecraft:vindicator", "minecraft:enderman", DUELIST, MASTER, BEAST,
]);
const ARMED = new Set([DUELIST, MASTER, "minecraft:wither_skeleton", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:vindicator", "minecraft:zombie_pigman"]);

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
  if (mob.typeId.startsWith("rpg:")) return null;       // Arcania mobs keep their own AI until they move to this grammar (overhaul phases 2-4)
  if (BRAINED.has(mob.typeId)) return "busy";          // its own brain chooses its moves; plain hits never land
  if (!CFG.MOB_MOVES || !HUMANOID.has(mob.typeId)) return null;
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
  const t = now(), set = MOVES[mob.typeId === DUELIST ? "duelist" : ARMED.has(mob.typeId) ? "armed" : "unarmed"];
  move = move ?? set[Math.floor(Math.random() * set.length)];
  const hits = move.hits ?? [move.hit];
  const boss = CFG.MOB_WINDUP > 0 && (!!DUEL[mob.typeId] || BRAINED.has(mob.typeId)) ? CFG.BOSS_WINDUP : 0;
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
    after(pre + hitTick - CFG.AIM_LOCK, () => { if (live()) { aim = toTarget(); from = { ...mob.location }; } });       // from here the blow no longer follows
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
      const shape = (reach, lane, cone, under) => level && !under &&
        (move.line ? along > -0.3 && along <= run + reach && off <= lane : d <= reach && (round || d < 0.9 || ahead / d >= cone));
      const baseCone = 1 - (1 - (move.cone ?? 0.3)) * K;
      const plain = shape(move.range * K, (move.line ?? 0) * K, baseCone, false);
      const kind = st && now() - st.dodgeAt < CFG.EVADE_TICKS ? st.dodgeKind : null;
      const reached = !kind ? plain : shape(
        move.range * K * (kind === "back" ? CFG.EVADE_BACK : 1),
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
      striking = true; unblockable = !!move.unblockable; STRIKE.from = from;
      try { target.applyDamage(damage * move.mult, { cause: "entityAttack", damagingEntity: mob }); }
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

/** The mob was hit: it flinches (or staggers), and a light wind-up is broken off. */
export function mobHit(mob, big, lockTicks = 0) {
  if (!HUMANOID.has(mob.typeId) || isStunned(mob.id)) return;
  const t = now(), k = locked.get(mob.id);
  if (!k || t >= k.again) {
    const boss = !!DUEL[mob.typeId] || BRAINED.has(mob.typeId);
    const lock = Math.max(lockTicks, boss ? CFG.BOSS_HIT_LOCK : CFG.MOB_HIT_LOCK);       // some weapons (the spear) hold a foe up longer
    locked.set(mob.id, { until: t + lock, again: t + lock + (boss ? CFG.BOSS_LOCK_GAP : 0) });
    if (locked.size > 300) for (const [id, v] of locked) if (v.again < t) locked.delete(id);
  }
  const cur = active.get(mob.id);
  if (cur && now() < cur.until && (big || !cur.move.heavy)) cur.cancelled = true;       // heavy blows are not interrupted by light hits
  if (cur && !cur.cancelled && now() < cur.until) return;                               // keep showing the wind-up
  if (big) mobAnim(mob, react(mob, "stagger", "onehand.stagger"), 18); else mobAnim(mob, react(mob, "hit", "onehand.hit"), 6);
}

/** A stunned mob slumps and sways for as long as the stun lasts. */
export function mobStunned(mob, ticks) {
  if (!HUMANOID.has(mob.typeId)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  mobAnim(mob, react(mob, "stun", "onehand.stun"), ticks);
}

setMobStunHandler(mobStunned);

/** Is this mob heaving at a weapon stuck in the ground? */
export const isStuck = mob => { const a = active.get(mob.id); return !!a?.cancelled && a.until > now(); };

/** The blow went into the ground: the mob heaves at its weapon and wrenches it free - an opening. */
export function stuck(mob, ticks = CFG.STUCK_TICKS) {
  if (!HUMANOID.has(mob.typeId) || !alive(mob) || isStunned(mob.id)) return;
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
  try { near = player.dimension.getEntities({ location: player.location, maxDistance: 5.5, families: ["bw_duelist"] }).filter(e => DUEL[e.typeId]); } catch { return; }
  const f = facing(player);
  for (const e of near) {
    const d = duelOf(e.id);
    const dx = e.location.x - player.location.x, dz = e.location.z - player.location.z, gap = Math.hypot(dx, dz) || 1;
    const k = DUEL[e.typeId];
    if (!canDefend(e, t) || t - d.dodgeAt < k.dodgeCd || (dx * f.x + dz * f.z) / gap < 0.3 || Math.random() > k.dodge()) continue;
    d.dodgeAt = t; d.dodgeUntil = t + 9;
    const away = { x: dx / gap, z: dz / gap }, side = rightOf(away), roll = Math.random();
    const dir = roll < 0.5 ? away : roll < 0.75 ? side : { x: -side.x, z: -side.z };
    hurl(e, dir, 1.5, 0.18);
    const how = roll < 0.5 ? "backstep" : roll < 0.75 ? "step_right" : "step_left";
    mobAnim(e, react(e, how, "onehand." + how), 8);
    sfx(e, "bw.swing", 0.7, 1.4);
  }
}
/** True while a duelist's dodge carries it clear of a blow. */
export const isMobDodging = mob => !!DUEL[mob.typeId] && (duel.get(mob.id)?.dodgeUntil ?? 0) > now();
export const isFree = mob => free(mob, now());

/** A blow is about to land on a duelist: it may turn it aside, throwing the attacker off balance. Returns true if parried. */
export function duelistParry(mob, player, st) {
  const k = DUEL[mob.typeId];
  if (!k) return false;
  const t = now(), d = duelOf(mob.id);
  const cut = CLASSES[classify(player)?.cls]?.parryCut ?? 1;            // a spear is hard to turn aside
  if (!canDefend(mob, t) || t - d.parryAt < k.parryCd || Math.random() >= k.parry() * cut) return false;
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
  return true;
}
