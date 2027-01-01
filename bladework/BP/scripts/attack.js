import { world, EntityDamageCause, MolangVariableMap } from "@minecraft/server";
import { CFG, UNSTOPPABLE, SWEEP_SAFE, REACH, TITANS, RIVALS } from "./config.js";
import { efTrail } from "./eftrail.js";
import { ELEMENTS, SWING, elementHit, elementSkill, elementArc, elementLine, elementDash, crackle, tideCurrent } from "./elements.js";
import { CLASSES, SHIELD_BASH, kindOf } from "./moves.js";
import { classify } from "./weapons.js";
import { getState, flash, artReady, spendArt } from "./state.js";
import { action } from "./living.js";
import { noteDamage, stunnedTargetFor, pierce, holdStun, isStunned } from "./status.js";
import { blazing, beatOf, beatWings, diveWings, stoke, stream, wings } from "./jujak.js";
import { beastShock, spawn3d } from "./spectacle.js";
import { motes } from "./motes.js";
import { tigerClaw, ambush, apex, oneBlow } from "./tiger.js";
import { azureDescent, DESCENT_TICKS } from "./azure.js";
import { rexArt, rexFall, bloodDrink } from "./rex.js";
import { shellBash, serpentHunt, shellDome, tortoiseFall } from "./hyeonmu.js";
import { ends, finishing } from "./blows.js";
import { COLLAPSE_TICKS, blackSever, blackHunt, blackCollapse } from "./heukryong.js";
import { qiCut } from "./qi.js";
import { FEEL, softTarget, retarget, aimFacing, isLate, lateCue, pullingBack, expose, exposeTicks, isExposed, seedsOf, addSeeds, takeSeeds, safeSpot, headroom,
  canL4, shownTier, freezeTicks, impact, safeKnock, finisherCamera, dropCamera, guardFinisher, rank } from "./feel.js";
import { stun } from "./status.js";
import { mobHit, duelistsReact, duelistParry, isMobDodging } from "./mobs.js";
import { artKey, spendKey } from "./defense.js";
import { artPower } from "./balance.js";
import { armAura, execCamera } from "./cinema.js";
import { showLines } from "./overlay.js";
import { rpgOn, markHit, rpgCrit, TITAN_UNIT } from "./rpg.js";
import { now, alive, flat, facing, rightOf, knock, hurl, sfx, fx, effect, shake, health, after, strokeArc, dustLane, ring, embers, starburst, streak, STRIKE, elementStroke, withPace, rooted, settle } from "./util.js";

/** True when the engine lets scripts cancel damage before it lands; vanilla melee is then fully replaced. */
export const HAS_BEFORE = !!world.beforeEvents?.entityHurt;

// Damage dealt by this script must not be mistaken for a normal hit.
let dealing = false;
const internal = new Map();
export const isInternal = id => dealing || (internal.get(id) ?? -99) >= now() - 1;

const lifeOf = e => { try { return e.isValid ? e.getComponent("minecraft:health")?.currentValue : undefined; } catch { return undefined; } };
/**
 * The game lets a foe be hurt only once in half a second (a second blow inside it is lost, or only its excess counts), so quick
 * strings and arts of many cuts would do a fraction of what they show. What was lost is kept and dealt as one blow the moment
 * the foe can be hurt again. Never against players; given up when it still does not land (a foe that cannot be hurt now).
 */
const OWED = new Map();                 // foe id -> { player, target, sum, level, tries }
function owe(player, target, lost, amount, level, tries = 0) {
  if (lost < amount * 0.05 || lost < 1 || !alive(target) || target.typeId === "minecraft:player") return;
  const o = OWED.get(target.id);
  if (o) { o.sum += lost; o.level = Math.max(o.level, level); o.player = player; return; }
  if (OWED.size > 200) OWED.clear();
  OWED.set(target.id, { player, target, sum: lost, level, tries });
  after(10, () => {
    const q = OWED.get(target.id); OWED.delete(target.id);
    if (!q || q.tries > 1 || !alive(q.target) || !alive(q.player)) return;
    const was = lifeOf(target); internal.set(target.id, now()); dealing = true; markHit(target, 1);
    try { target.applyDamage(q.sum, { cause: EntityDamageCause.entityAttack, damagingEntity: q.player }); } catch { /* gone */ } finally { dealing = false; }
    if (was !== undefined) owe(q.player, target, q.sum - Math.max(0, was - (lifeOf(target) ?? was)), q.sum, 1, q.tries + 1);
  });
}
function scriptDamage(player, target, amount, from = null, parryCut = 1, level = 1) {
  if (internal.size > 256) internal.clear();
  internal.set(target.id, now());
  dealing = true; STRIKE.from = from; STRIKE.parryCut = parryCut;
  if (rpgOn()) {                                   // with the RPG pack: this hit is the whole damage (its listener skips tagged targets)
    markHit(target, level);
    if (TITANS.has(target.typeId) || RIVALS.has(target.typeId)) { const w = classify(player); if (w?.rpg && w.dmg > 0) amount *= TITAN_UNIT * (w.k ?? 1) / w.dmg; }   // a giant is built for Bladework-sized blows
    const c = rpgCrit();
    if (c > 1) { amount *= c; try { target.dimension.spawnParticle("minecraft:critical_hit_emitter", { ...target.location, y: target.location.y + 1 }); } catch { /* unloaded */ } }
  }
  if (rpgOn() && target.typeId === "minecraft:player") amount = Math.min(amount, (target.getComponent("minecraft:health")?.effectiveMax ?? 1e9) * 0.35);      // (no duel is over in one blow)
  try {
    const was = rpgOn() ? lifeOf(target) : undefined, hurt = target.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: player });
    if (hurt) bloodDrink(player);
    if (was !== undefined) owe(player, target, amount - Math.max(0, was - (lifeOf(target) ?? was)), amount, level);
    return hurt;
  }
  catch { return false; }
  finally { dealing = false; STRIKE.from = null; STRIKE.parryCut = 1; }
}

function pvpAllowed() {
  try { return world.gameRules.pvp !== false; } catch { return true; }
}
const TEAM = p => { try { return p.hasTag("siege_att") ? 1 : p.hasTag("siege_def") ? 2 : p.hasTag("siege_none") ? 3 : 0; } catch { return 0; } };
/** In a siege only the two sides may strike each other (the tags are fief_siege.js's); without one, the world's own rule holds. */
export const mayStrike = (a, b) => { const x = TEAM(a), y = TEAM(b); return !x && !y || x + y === 3 && x !== 3 && y !== 3; };
function isTamed(e) {
  try { return !!e.getComponent("minecraft:is_tamed") || !!e.getComponent("minecraft:tameable")?.isTamed; }
  catch { return false; }
}

/** The add-on's own helpers: names and numbers in the air, people to talk to, a storage chest. Nothing strikes them. (the training dummy and the crates are struck) */
const NOT_FOES = ["bw_effect", "rpg_fx", "rpg_npc", "npc", "rpg_vchest"];
/**
 * Foes a blow reaches. `far` (the spear) is the generous version for long weapons: full nominal reach, more height difference, and thrusts that hit along a lane as well as inside their
 * cone - so a foe at the very end of the spear is hit even when the aim is a little off.
 */
function findTargets(player, hit, far = false, aim = null) {
  const loc = player.location, dir = aim ?? facing(player);
  const cos = Math.cos((hit.arc / 2) * Math.PI / 180);
  let found;
  try { found = player.dimension.getEntities({ location: loc, maxDistance: hit.range + 9, excludeFamilies: NOT_FOES }); } catch { return []; }
  const pvp = pvpAllowed(), out = [];
  for (const e of found) {
    if (e.id === player.id || !alive(e) || !health(e)) continue;
    if (e.typeId === "minecraft:player" && !(pvp && mayStrike(player, e))) continue;
    if (SWEEP_SAFE.has(e.typeId) || isTamed(e)) continue;
    const at = REACH.fn?.(e, loc) ?? e.location;             // (a giant is struck at its nearest edge or exposed part, not its middle)
    const dx = at.x - loc.x, dz = at.z - loc.z, dy = e.location.y - loc.y;
    if (far ? dy > 5 || dy < -4 : dy > 4 || dy < -3) continue;
    const d = Math.hypot(dx, dz);
    if (d - 0.5 > hit.range * (far ? 1 : CFG.PLAYER_HIT_SCALE)) continue;
    if (hit.arc < 360 && d > 1) {
      const ahead = dx * dir.x + dz * dir.z;
      const inLane = far && hit.arc < 90 && ahead > 0 && Math.abs(dx * dir.z - dz * dir.x) <= 1.2;
      if (ahead / d < cos && !inLane) continue;
    }
    out.push({ e, d });
  }
  return out.sort((a, b) => a.d - b.d).map(o => o.e);
}

/** Foes around any point (the same rules as a sweep): what elemental effects may touch. */
function foesNear(player, loc, radius) {
  let found;
  try { found = player.dimension.getEntities({ location: loc, maxDistance: radius, excludeFamilies: NOT_FOES }); } catch { return []; }
  const pvp = pvpAllowed();
  return found.filter(e => e.id !== player.id && alive(e) && !!health(e) && (e.typeId !== "minecraft:player" || pvp && mayStrike(player, e)) && !SWEEP_SAFE.has(e.typeId) && !isTamed(e)
    && Math.abs(e.location.y - loc.y) <= 3);
}
/** For effects started outside a move (the White Tiger's claw marks): deal damage as the player's own blow, find foes near a point. */
export const clawHelp = player => ({ deal: (e, amount) => scriptDamage(player, e, amount), near: (loc, r) => foesNear(player, loc, r) });
const elementHelp = (player, cur, t) => ({ t, deal: (e, amount) => scriptDamage(player, e, amount, cur.from), near: (loc, r) => foesNear(player, loc, r) });

/** Where a lunge should go: the way the player faces, bent a little towards the nearest foe ahead. */
function aimDir(player, far = false) {
  const f = facing(player);
  const near = findTargets(player, { range: far ? 9 : 6, arc: 110 }, far)[0];
  if (!near) return f;
  const to = flat({ x: near.location.x - player.location.x, z: near.location.z - player.location.z });
  if (!to) return f;
  return flat({ x: f.x * (1 - CFG.AIM_ASSIST) + to.x * CFG.AIM_ASSIST, z: f.z * (1 - CFG.AIM_ASSIST) + to.z * CFG.AIM_ASSIST }) ?? f;
}

// Colour themes: [0] opening cuts, [1] spin / thrust, [2] finishers, plus the weapon art.
// Colour themes per weapon: [0] opening moves, [1] spins / thrusts, [2] finishers, then the weapon art.
const PALETTES = {
  ...Object.fromEntries([["rex_trident", [0.12, 0.6, 0.95], [0.6, 0.95, 1], [0.02, 0.15, 0.5]], ["rex_ice", [0.35, 0.75, 1], [0.85, 0.98, 1], [0.05, 0.2, 0.6]], ["rex_staff", [0.65, 0.45, 1], [1, 0.9, 0.55], [0.2, 0.08, 0.5]], ["rex_hammer", [1, 0.75, 0.2], [1, 0.96, 0.7], [0.5, 0.25, 0.02]],
    ["rex_night", [0.9, 0.08, 0.18], [0.5, 0.3, 0.75], [0.2, 0.01, 0.1]], ["rex_levi", [0.5, 0.92, 0.15], [0.3, 0.9, 0.7], [0.02, 0.22, 0.2]], ["rex_balmung", [1, 0.22, 0.22], [1, 0.82, 0.35], [0.4, 0.02, 0.04]]].map(([k, main, alt, deep]) => [k, [0, 1, 2, 3].map(() => ({ main, alt, deep }))])),
  blackdragon: [0, 1, 2, 3].map(() => ({ main: [0.55, 0.32, 0.78], alt: [0.86, 0.72, 0.98], deep: [0.1, 0.04, 0.2] })),      // black, and the violet at the edge of it
  tortoise: [  // jade and deep green
    { main: [0.12, 0.75, 0.5], alt: [0.6, 1, 0.85], deep: [0.02, 0.25, 0.18] },
    { main: [0.1, 0.62, 0.45], alt: [0.5, 0.95, 0.75], deep: [0.02, 0.2, 0.16] },
    { main: [0.25, 0.9, 0.65], alt: [0.75, 1, 0.9], deep: [0.03, 0.3, 0.22] },
    { main: [0.3, 0.95, 0.7], alt: [0.8, 1, 0.92], deep: [0.03, 0.3, 0.22] },
  ],
  sword: [     // reds
    { main: [1, 0.12, 0.2], alt: [1, 0.35, 0.7], deep: [0.5, 0, 0.1] },
    { main: [1, 0.08, 0.3], alt: [1, 0.3, 0.85], deep: [0.45, 0, 0.18] },
    { main: [1, 0.2, 0.08], alt: [1, 0.5, 0.12], deep: [0.6, 0.02, 0.04] },
    { main: [1, 0.1, 0.22], alt: [1, 0.3, 0.75], deep: [0.5, 0, 0.1] },
  ],
  spear: [     // blues
    { main: [0.15, 0.55, 1], alt: [0.45, 0.9, 1], deep: [0.03, 0.12, 0.7] },
    { main: [0.2, 0.4, 1], alt: [0.5, 0.75, 1], deep: [0.06, 0.08, 0.6] },
    { main: [0.35, 0.85, 1], alt: [0.15, 0.4, 1], deep: [0.03, 0.2, 0.65] },
    { main: [0.5, 0.95, 1], alt: [0.2, 0.5, 1], deep: [0.05, 0.15, 0.7] },
  ],
  dagger: [    // violets
    { main: [0.72, 0.28, 1], alt: [1, 0.45, 0.9], deep: [0.28, 0.04, 0.5] },
    { main: [0.6, 0.2, 1], alt: [0.85, 0.5, 1], deep: [0.2, 0.03, 0.45] },
    { main: [0.9, 0.3, 0.95], alt: [0.55, 0.25, 1], deep: [0.3, 0.02, 0.4] },
    { main: [0.85, 0.4, 1], alt: [1, 0.6, 0.95], deep: [0.3, 0.05, 0.55] },
  ],
};
const themeOf = cur => { const p = ELEMENTS[cur.w.el]?.palette ?? PALETTES[cur.w.cls] ?? PALETTES.sword; return cur.isSkill ? p[3] : p[cur.move.fx ?? 0]; };
const UP = { x: 0, y: 1, z: 0 };

function hitEffects(player, cur, hit, target, tier = 0) {
  const f = facing(player), r = rightOf(f);
  const away = flat({ x: target.location.x - player.location.x, z: target.location.z - player.location.z }) ?? f;
  // a cut throws the target the way the blade travels; thrusts and slams push it straight away
  const dir = hit.side ? (flat({ x: away.x * 0.45 + r.x * hit.side, z: away.z * 0.45 + r.z * hit.side }) ?? away) : away;
  const big = cur.move.heavy || cur.isSkill;
  if (rooted(target)) settle(target);
  else if (!UNSTOPPABLE.has(target.typeId)) {
    const lift = hit.lift, force = hit.kb;
    // thrown a tick after the damage, so the game's own hurt reaction does not swallow it
    const held = tier ? freezeTicks(target, tier) : big ? 4 : 2;      // hit-stop: the target freezes for an instant (longer the harder the blow)
    if (force > 0 || lift) after(tier ? Math.max(1, held) : 1, () => { if (alive(target)) hurl(target, dir, force, lift); });   // ...and is thrown as it comes loose
    const isMob = target.typeId !== "minecraft:player";
    if (held) effect(target, "slowness", held, 255);
    if (hit.stun > 0) {
      effect(target, "slowness", hit.stun, 6);
      if (isMob) effect(target, "weakness", Math.max(10, hit.stun), 20);
    }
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

// Layered impact sounds (recorded sword hits): a blade hit, plus a body thud on the heavier blows.
function hitSound(player, cur) {
  const m = cur.move, big = m.heavy || cur.isSkill;
  sfx(player, "bw.hit", big ? 1 : 0.85, big ? 0.85 + Math.random() * 0.1 : 0.95 + Math.random() * 0.2);
  if (big || cur.exec || m.thrust) sfx(player, "bw.thud", 0.9, cur.exec ? 0.8 : 1);
}

function puff(dim, id, at, vars) {
  try { const m = new MolangVariableMap(); for (const k in vars) m.setFloat("variable." + k, vars[k]); dim.spawnParticle("bw:" + id, at, m); } catch { /* unloaded, or an older pack */ }
}
/**
 * The Ember Dagger's seeds go off on a foe: one burst for each, two ticks apart. With all five (`full`) it is the
 * finisher - the wielder holds the blow where it landed (its own clip), then the fire breaks out over the ground
 * around, hurting and lighting what stands near, and the foe is left stunned.
 */
function ignition(player, st, cur, e, spot, dim, n, full, t) {
  const at = k => { const l = e && alive(e) ? e.location : spot; return { x: l.x, y: l.y + k, z: l.z }; };
  for (let i = 0; i < n; i++) after(1 + i * 2, () => {
    const a = i * 2.4, p = at(0.6 + 0.25 * (i % 3));
    p.x += Math.cos(a) * 0.35; p.z += Math.sin(a) * 0.35;
    starburst(dim, p, full ? 2.4 : 1.8, [1, 0.75, 0.25]); embers(dim, p, [1, 0.5, 0.1]);
    puff(dim, "jjr_streak", p, { n: 4, speed: 6, life: 0.3, len: 0.45 });
    try { dim.playSound("bw.el_flame", p, { volume: 0.5, pitch: 1.2 + i * 0.12 }); } catch { /* */ }
  });
  if (!full) { puff(dim, "jjr_lick", at(0), { size: 0.7, life: 0.7 }); return; }
  st.l4At = t;
  const pvp = e?.typeId === "minecraft:player";
  action(player, st, "ember.c4_hit", t);                               // the blow held where it landed, then wrenched free
  st.busyUntil = t + 14; st.comboUntil = t + 14 + CFG.COMBO_WINDOW; st.prevEnd = t + 14;
  guardFinisher(player, st, 14, pvp);
  puff(dim, "jjr_core", at(0.9), { size: 1.6, life: 0.18 });
  if (e && alive(e)) {
    const r = rank(e);
    if (UNSTOPPABLE.has(e.typeId)) { /* nothing holds it */ }
    else if (r === "boss") noteDamage(e, 0, 40);
    else after(2, () => { if (alive(e) && !isStunned(e.id)) stun(e, pvp ? 12 : r === "elite" ? 18 : 30); });
  }
  after(4, () => {                                                     // the burst
    const c = at(0);
    puff(dim, "jjr_ball", at(0.8), { n: 26, speed: 7, k: 6, size: 0.6, life: 0.4, hold: 0.1, rise: 1.2, d0: 0, dd: 0.04, ys: 0.9, yb: 0.15, r0: 0.25 });
    motes(dim, "jf", "ring", c, { n: 22, r0: 0.4, r1: 5, size: 0.55, life: 0.55, h: 0.6 }); motes(dim, "jf", "burst", at(0.8), { n: 26, r: 3.6, size: 0.42, life: 0.8 }); motes(dim, "jf", "spark", at(0.8), { n: 14, sp: 13, size: 0.45, life: 0.7 }); spawn3d(dim, "ember_crown", c, 0.55, { yaw: 40 });
    puff(dim, "jjr_blast", { x: c.x, y: c.y + 0.15, z: c.z }, { n: 16, speed: 9, k: 5.5, size: 0.42, life: 0.28, hold: 0.04, rise: 1.2, d0: 0, dd: 0.1, ys: 0.06, yb: 0.04, r0: 0.5 });
    puff(dim, "jjr_streak", at(0.9), { n: 18, speed: 10, life: 0.6, len: 0.7 });
    motes(dim, "jf", "smoulder", c, { n: 14, dur: 1, r: 1.4, h: 1.2, size: 0.3 });
    try { dim.playSound("bw.el_fireblast", c, { volume: 1.1, pitch: 0.95 }); dim.playSound("random.explode", c, { volume: 0.6, pitch: 1.2 }); } catch { /* */ }
    if (!alive(player)) return;
    const k = [1, 0.5, 0][st.shk ?? 0]; if (k) shake(player, 0.6 * k, 0.35);
    for (const o of foesNear(player, at(0.8), 2.5)) {
      if (e && o.id === e.id) { try { o.setOnFire(5, true); } catch { /* */ } continue; }
      scriptDamage(player, o, cur.w.dmg * 0.8, spot);
      if (!alive(o)) continue;
      try { o.setOnFire(4, true); } catch { /* fire immune */ }
      const d = flat({ x: o.location.x - c.x, z: o.location.z - c.z }) ?? { x: 1, z: 0 };
      if (!UNSTOPPABLE.has(o.typeId)) after(1, () => { if (alive(o)) hurl(o, d, 0.9, 0.3); });
    }
  });
}

function resolve(player, st, cur, hit, index) {
  if (!alive(player) || st.cur !== cur) return;
  const cls = CLASSES[cur.w.cls], t = now();
  const winged = !!cur.winged, v5 = !!cls.v5 && !cur.exec && !cur.frenzy && !cur.bash && !cur.isSkill, burning = v5 && blazing(player.id);
  const aim = v5 ? aimFacing(player, st) : null;
  let targets, top = 0;
  if (cur.exec) {                                     // the chest thrust only ever hits the stunned target
    const e = cur.exec, d = alive(e) ? Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z) : 99;
    targets = d <= hit.range ? [e] : [];
  } else if (hit.detonate) {
    targets = [...cur.marked.values()].filter(alive);
  } else if (v5 && hit.only && cur.passed) {             // a pass through one foe strikes that foe
    targets = alive(cur.passed) ? [cur.passed] : [];
  } else {
    targets = findTargets(player, hit, !!cls.far || !!hit.lane, aim);
    if (hit.mark) {
      targets = targets.filter(e => !cur.marked.has(e.id));
      for (const e of targets) cur.marked.set(e.id, e);
    } else if (winged) targets = targets.slice(0, 8);                                              // (a wing strikes all that is before it)
    else if (!cur.isSkill && hit.arc < 360) targets = targets.slice(0, cls.strikes ?? 2);   // weapons cleave a limited number of foes
  }
  const boost = t < st.buffUntil ? st.buffMul : 1, counter = boost > 1 ? st.counter ?? 1 : 0;      // (right after a parry or a just dodge)
  let sweet = false, parried = false, struck = null;
  if (winged && targets.length) stoke(player);
  for (const e of targets) {
    if (!cur.exec && !cur.frenzy && (isMobDodging(e) || REACH.dodging?.(e) || REACH.parry?.(e, player, st) || duelistParry(e, player, st))) { parried = true; continue; }    // a duelist slipped or turned the blow
    let trait = winged ? cur.winged.power : 1;
    if (!cur.exec && !cur.bash) {
      const gap = Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z);
      if (cls.sweet && gap >= cls.sweet.from) { trait *= cls.sweet.mult; sweet = true; }           // spear: struck with the tip
      if (cls.back && !v5) {                                                                                  // dagger: struck from behind
        const ef = facing(e), dx = player.location.x - e.location.x, dz = player.location.z - e.location.z, d = Math.hypot(dx, dz) || 1;
        if ((dx * ef.x + dz * ef.z) / d < -0.3) { trait *= cls.back; sweet = true; }
      }
    }
    let tier = 0, lit = 0, full = false, bonus = 1, exposed = false;
    const spot = { ...e.location }, dim0 = e.dimension;
    if (v5) {
      exposed = isExposed(e, player);
      tier = Math.max(hit.tier ?? (cur.move.heavy ? 2 : 1), exposed ? 3 : 0);
      if (exposed) bonus *= FEEL.BACK_BONUS;
      if (hit.ignite && !burning) {                                                                    // the seeds on it go off
        let n = seedsOf(e);
        if (n > 0 && exposed && hit.ignite !== "air") n = addSeeds(e, 1, player);
        if (hit.ignite === "air") { if (n >= 3) lit = takeSeeds(e, Math.ceil(n / 2)); }
        else if (n >= FEEL.SEEDS && canL4(st, t)) { lit = takeSeeds(e); full = true; }
        else if (n >= FEEL.SEEDS) lit = takeSeeds(e, Math.ceil(n / 2));                                // (a finisher too soon after the last: half of them, a lesser blaze)
        else lit = takeSeeds(e);
        if (lit) { bonus += FEEL.SEED_BONUS * lit; tier = full ? 4 : 3; }
        if (full && e.typeId === "minecraft:player") bonus *= 0.8;
      }
      if (lit) st.l3At = t; else tier = shownTier(st, tier, t);            // (an ignition is always shown for what it is)
      top = Math.max(top, tier);
    }
    const dmg = (cur.isSkill ? artPower(cur.w, cur.artKind) : cur.w.dmg) * hit.mult * boost * trait * bonus, before = health(e)?.currentValue;
    scriptDamage(player, e, dmg, cur.from, cls.parryCut ?? 1, cur.exec ? 4 : Math.max(tier, cur.isSkill ? 3 : cur.move.heavy ? 2 : 1, counter + (counter ? 2 : 0)));      // (a counter weighs as a heavy blow, a perfect one as the heaviest)
    if (counter && struck === null) counterHit(player, st, e, counter, t);
    if (lit) ignition(player, st, cur, alive(e) ? e : null, spot, dim0, lit, full, t);
    if (v5) struck ??= e;
    if (!alive(e)) continue;
    if (v5 && hit.seed) addSeeds(e, hit.seed + (exposed ? 1 : 0), player, burning ? 10 : FEEL.SEEDS);
    if (v5 && !softTarget(player, st)) st.target = e;
    const now2 = health(e)?.currentValue;
    const lost = before !== undefined && now2 !== undefined ? Math.max(0, before - now2) : dmg;    // what actually got through armour
    hitEffects(player, cur, hit, e, tier);
    struck ??= e;
    if (cur.w.el && !cur.exec) elementHit(player, cur, e, dmg, elementHelp(player, cur, t));
    if (cur.exec) { pierce(e); execImpact(player, e); } else noteDamage(e, lost, hit.stagger);
    if (trait > 1 && !winged) { const l = e.location; starburst(e.dimension, { x: l.x, y: l.y + 1.3, z: l.z }, 2.6, [1, 0.85, 0.3]); }   // a golden flash marks a trait hit
    if (e.typeId !== "minecraft:player") mobHit(e, cur.move.heavy || cur.isSkill, cls.lock, player);
    else if (cls.lock && lost > 0) { const es = getState(e); es.hitLockUntil = Math.max(es.hitLockUntil, t + cls.lock); }      // a spear holds its victim up longer
  }
  if (hit.quake) quake(player, hit.range, themeOf(cur));
  // spear: when a move's last blow connects, surge forward after the foe it threw back, so the next thrust follows on
  if (cls.chase && struck && alive(struck) && !cur.exec && !cur.frenzy && index === cur.move.hits.length - 1) {
    const dx = struck.location.x - player.location.x, dz = struck.location.z - player.location.z, gap = Math.hypot(dx, dz);
    const dir = flat({ x: dx, z: dz }) ?? facing(player);
    after(2, () => { if (alive(player) && st.cur === cur) { knock(player, dir, Math.min(2.2, cls.chase + Math.max(0, gap - 2) * 0.3), 0.06); sfx(player, "bw.swing", 0.6, 1.25); } });
  }
  if (parried) targets = targets.filter(e => !isMobDodging(e) && !REACH.dodging?.(e) && st.cur === cur);
  if (v5 && hit.ignite === true && top < 4) dropCamera(player, st);                 // (the finisher's camera was raised and the blow found nothing)
  if (!targets.length || st.cur !== cur) return;
  if (v5 && top) {                                                      // the new feel: one of four tiers
    impact(player, st, top, t);
    if (sweet) sfx(player, "bw.clash", 0.6, 1.5);
    st.lastCombat = t;
    if (boost > 1) { st.buffUntil = 0; st.counter = 0; }
    if (CFG.WEAR && !cur.worn && cur.w.item) { cur.worn = true; wear(player, cur.w.item); }
    return;
  }
  hitSound(player, cur);
  if (sweet) sfx(player, "bw.clash", 0.7, 1.5);
  // the view kicks with every hit that lands - but a flurry lands six blows a second, so there it is only a tremor
  if (cur.frenzy) shake(player, 0.08, 0.08);
  else shake(player, cur.move.heavy || cur.isSkill ? 0.9 : 0.5, 0.15, "rotational");
  if (!cur.exec) effect(player, "slowness", 2, 3);                                 // hit-stop on the attacker: barely a beat (the thrust has its own, longer one)
  st.lastCombat = t;
  if (boost > 1) { st.buffUntil = 0; st.counter = 0; }
  if (CFG.WEAR && !cur.worn && cur.w.item) { cur.worn = true; wear(player, cur.w.item); }
}

/** The counter lands: a hard bell and a bright cut across the foe. */
function counterHit(player, st, e, n, t) {
  flash(st, "bw.msg.counter", t, 20); sfx(player, "bw.clash", 0.9, n > 1 ? 0.6 : 0.8); shake(player, n > 1 ? 0.8 : 0.5, 0.15);
  try { const l = e.location; starburst(e.dimension, { x: l.x, y: l.y + 1.3, z: l.z }, n > 1 ? 3.4 : 2.6, [1, 0.8, 0.35]); } catch { /* gone */ }
}

const unit = v => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** Which picture of the water cut to draw: as chosen in the Codex - all in turn, or always one style. */
function strokeKind(st, cur, s, big) {
  const pick = st.stroke ?? 0;
  if (pick === 2) return "mosaic";
  if (pick === 3) return "streak";
  if (s.s > 300) return "twin";
  if (big > 1) return "great";
  return pick === 1 ? "cut" : ["cut", "mosaic", "streak"][(cur.step ?? 0) % 3];
}

const dimAir = (dim, x, y, z) => { const b = dim.getBlock({ x: Math.floor(x), y: Math.floor(y), z: Math.floor(z) }); return !b || b.isAir || b.isLiquid; };

/** A cut, drawn as the player chose in the Codex: the painted stroke ("picture"), a dust trail ("particles"), or both. */
function drawArc(player, st, cur, s, theme, o) {
  const mode = st.fx ?? 2;
  const f = facing(player), r = rightOf(f), dim = player.dimension;
  const world = v => ({ x: r.x * v[0] + f.x * v[2], y: v[1], z: r.z * v[0] + f.z * v[2] });
  const centre = { x: o.x + r.x * s.c[0] + f.x * s.c[2], y: o.y + s.c[1], z: o.z + r.z * s.c[0] + f.z * s.c[2] };
  const axis = unit(s.n), big = cur.isSkill || cur.move.heavy ? 1.2 : 1;
  if (cur.w.el) {                                 // an elemental blade leaves more than a coloured stroke
    const f0 = unit(s.from), k0 = dot(f0, axis), start = unit([f0[0] - axis[0] * k0, f0[1] - axis[1] * k0, f0[2] - axis[2] * k0]);
    elementArc(dim, cur.w.el, centre, world(start), world(cross(axis, start)), s.r * big, s.s, big > 1, o.y, cur.step ?? 0);
    if (cur.w.el === "storm" || cur.w.el === "azure") crackle(dim, centre, s.r * big, big > 1 ? 14 : cur.w.el === "azure" ? 4 : 9, cur.w.el === "storm" ? player : null);          // and it keeps crackling there
  }
  if (mode !== 1 || cur.w.el) {                              // (an elemental blade's cut is its picture, whatever the setting)
    const life = (s.s > 300 ? 6 : 3) / 20 + 0.2;
    if (cur.w.el) elementStroke(dim, cur.w.el, centre, world(axis), s.r * 1.04 * big, life, s.s * 0.45 / life, 0, strokeKind(st, cur, s, big));
    if (cur.w.el === "ember" && (cur.step ?? 0) > 0) after(1, () => elementStroke(dim, "ember", centre, world(axis), s.r * (1.0 + 0.05 * Math.min(cur.step, 3)) * big, life * 1.6, s.s * 0.3 / life, -38, "echo"));   // (a run of cuts: a burning afterimage trails each one after the first)
    if (!cur.w.el) strokeArc(dim, centre, world(axis), s.r * 1.04 * big, life, s.s * 0.45 / life, theme);
  }
  if (mode === 1 || (mode === 2 && !cur.w.el)) {          // (an elemental blade's picture carries its own particles: no dust smoking over it)
    // dust shed along the blade's real path: start direction, and a quarter turn on about the cut's axis
    const f0 = unit(s.from), k0 = dot(f0, axis);
    const start = unit([f0[0] - axis[0] * k0, f0[1] - axis[1] * k0, f0[2] - axis[2] * k0]), side = cross(axis, start);
    const S = world(start), T = world(side), time = (s.s > 300 ? 6 : 3) / 20, both = mode === 2;
    const lane = o => dustLane(dim, centre, S, T, s.r, s.s, time, { width: 1.25, rate: both ? 70 : 150, ...o });
    const pale = theme.main.map(c => Math.min(1, c * 0.7 + 0.35)), dark = theme.deep.map(c => c * 0.8);
    lane({ lane: 0.0, color: pale, size: 0.15 });
    lane({ lane: 0.25, color: theme.main, size: 0.2 });
    lane({ lane: 0.5, color: theme.alt, size: 0.2, gate: 0.05 });
    lane({ lane: 0.75, color: theme.deep, size: 0.18, gate: 0.12 });
    lane({ lane: 1.0, color: dark, size: 0.14, gate: 0.2, drift: 0.9 });
  }
  for (let i = 0; i < 6; i++) {
    const a = Math.random() * Math.PI * 2;
    embers(dim, { x: centre.x + Math.cos(a) * s.r * 0.9, y: centre.y + (Math.random() - 0.5) * 0.6, z: centre.z + Math.sin(a) * s.r * 0.9 }, i % 2 ? theme.main : theme.alt);
  }
  if (s.s > 300) ring(dim, centre, world(axis), s.r * 1.3, 0.4, theme.alt);
}

/** The chest thrust lands: an impact frame. Both freeze for a beat, the screen blinks dark, light bursts from the wound. */
function execImpact(player, target) {
  const l = target.location, at = { x: l.x, y: l.y + 1.1, z: l.z }, dim = target.dimension, f = facing(player), r = rightOf(f);
  effect(player, "slowness", 6, 255);          // the attacker freezes for a beat (the target is already held by its stun)
  for (const who of [player, target]) {
    if (who.typeId === "minecraft:player") {
      try { who.camera.fade({ fadeColor: { red: 0.08, green: 0, blue: 0 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.3 } }); } catch { /* camera API unavailable */ }
    }
  }
  starburst(dim, at, 4.5, [1, 1, 1]); starburst(dim, at, 3.2, [1, 0.1, 0.15]);
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2 + Math.random() * 0.4;
    streak(dim, at, { x: r.x * Math.cos(a), y: Math.sin(a), z: r.z * Math.cos(a) }, 4 + Math.random() * 3, i % 2 ? [1, 1, 1] : [1, 0.15, 0.2]);   // light bursting out
  }
  streak(dim, at, { x: f.x, y: 0, z: f.z }, 9, [1, 0.2, 0.25]);                         // and straight through the back
  ring(dim, at, { x: f.x, y: 0, z: f.z }, 2.4, 0.35, [1, 0.15, 0.2]);
  for (let i = 0; i < 4; i++) embers(dim, at, i % 2 ? [1, 0.1, 0.1] : [1, 0.7, 0.6]);
  sfx(player, "bw.clash", 1, 0.75); sfx(player, "bw.thud", 1, 0.7);
  shake(player, 1.2, 0.3, "rotational");
}

/** A thrust, drawn to suit the weapon: the spear's is a lance of light boring through the air; a dagger's is a needle. */
function thrustFx(player, st, cur, s, theme, at, dir) {
  const dim = player.dimension;
  const d = [s.b[0] - s.a[0], s.b[1] - s.a[1], s.b[2] - s.a[2]], len = Math.hypot(...d);
  const n = dir(d), from = at(s.a), tip = at(s.b), mid = at(s.a.map((v, i) => (v + s.b[i]) / 2));
  const along = k => ({ x: from.x + n.x * len * k, y: from.y + n.y * len * k, z: from.z + n.z * len * k });
  const off = (p, k) => ({ x: p.x + n.x * k, y: p.y + n.y * k, z: p.z + n.z * k });
  if (cur.w.el && elementLine(dim, cur.w.el, from, n, len, cur.move.heavy || cur.isSkill)) return;       // water, ice and fire draw the whole thrust themselves
  if (kindOf(cur.w.cls) === "spear") {
    const side = { x: -n.z, y: 0, z: n.x }, up = { x: 0, y: 1, z: 0 }, big = cur.move.heavy || cur.isSkill ? 1.3 : 1;
    const shift = (p, a, b) => ({ x: p.x + side.x * a, y: p.y + b, z: p.z + side.z * a });
    streak(dim, off(mid, len * 0.2), n, len * 3.0, [1, 1, 1]);                       // white-hot core, far past the point
    streak(dim, shift(mid, 0.16, 0.05), n, len * 2.4, theme.main);                   // twin lines hugging it
    streak(dim, shift(mid, -0.16, -0.05), n, len * 2.4, theme.alt);
    for (let k = 0; k <= 5; k++) {                                                   // a tunnel of rings racing ahead of the point
      after(k === 0 ? 0 : Math.ceil(k / 2), () => {
        const p = along(0.15 + k * 0.22);
        ring(dim, p, n, (0.7 + k * 0.34) * big, 0.3, k % 2 ? theme.alt : theme.main);
        const a = k * 1.3;                                                           // motes spiralling round the shaft
        embers(dim, shift(p, Math.cos(a) * 0.5, Math.sin(a) * 0.5), k % 2 ? theme.main : [1, 1, 1]);
      });
    }
    starburst(dim, tip, 3.4 * big, [1, 1, 1]); starburst(dim, tip, 2.4 * big, theme.main);
    streak(dim, tip, side, 3.2 * big, theme.alt); streak(dim, tip, up, 3.2 * big, theme.alt);   // a cross flaring at the point
    after(2, () => { streak(dim, off(mid, len * 0.5), n, len * 2.0, theme.deep); ring(dim, off(tip, 1.2), n, 3.0 * big, 0.45, theme.deep); });   // after-image
    if (st.fx !== 0) dustLine(dim, from, off(tip, 1), theme);
    return;
  }
  if (kindOf(cur.w.cls) === "dagger") {                                                      // a needle: short, sharp, gone
    streak(dim, mid, n, len * 1.8, [1, 1, 1]);
    streak(dim, off(mid, 0.2), { x: n.x, y: n.y + 0.04, z: n.z }, len * 1.4, theme.main);
    starburst(dim, tip, 1.6, theme.main);
    ring(dim, tip, n, 0.9, 0.2, theme.alt);
    embers(dim, tip, theme.alt);
    return;
  }
  streak(dim, mid, n, len * 2.2, [1, 1, 1]);
  streak(dim, off(mid, 0.4), { x: n.x, y: n.y + 0.05, z: n.z }, len * 1.8, theme.main);
  streak(dim, off(mid, -0.2), { x: n.x, y: n.y - 0.05, z: n.z }, len * 1.6, theme.alt);
  ring(dim, off(mid, -len * 0.25), n, 1.3, 0.3, theme.main);
  ring(dim, mid, n, 1.9, 0.38, theme.alt);
  ring(dim, tip, n, 2.6, 0.46, theme.main);
  starburst(dim, tip, 2.6, theme.main);
  embers(dim, mid, theme.main); embers(dim, tip, theme.alt);
}
/** Dust puffs strung along a straight line (the particle look of a thrust). */
function dustLine(dim, from, to, theme) {
  for (let i = 0; i <= 10; i++) {
    const k = i / 10, p = { x: from.x + (to.x - from.x) * k, y: from.y + (to.y - from.y) * k, z: from.z + (to.z - from.z) * k };
    embers(dim, p, i % 2 ? theme.main : theme.alt);
  }
}

/** Draws the move's authored strokes (see `vfx` in moves.js): big layered arcs for cuts, lines and rings for thrusts. */
function scheduleTrail(player, st, cur) {
  const strokes = cur.move.vfx;
  if (!strokes?.length) return;
  const theme = themeOf(cur);
  for (const s of strokes) {
    after(Math.max(0, Math.min(s.t, (cur.dur ?? 99) - 1)), () => {
      if (!alive(player) || st.cur !== cur) return;
      if (cur.w.qi) { qiCut(player, cur, s, elementHelp(player, cur, cur.start)); return; }      // (a qi sword: its own picture instead of the stroke)
      withPace(player, lead => {                                    // (at a run or in a dash the stroke is put where they will be when it is seen, and runs on with them)
      const f = facing(player), r = rightOf(f), l = player.location, o = { x: l.x + lead.x, y: l.y, z: l.z + lead.z };
      const at = p => ({ x: o.x + r.x * p[0] + f.x * p[2], y: o.y + p[1], z: o.z + r.z * p[0] + f.z * p[2] });
      const dir = p => { const l = Math.hypot(...p) || 1; return { x: (r.x * p[0] + f.x * p[2]) / l, y: p[1] / l, z: (r.z * p[0] + f.z * p[2]) / l }; };
      if (s.n) { drawArc(player, st, cur, s, theme, o); return; }
      thrustFx(player, st, cur, s, theme, at, dir);
      });
    });
  }
}

function pickMove(player, st, w, t) {
  const cls = CLASSES[w.cls];
  const victim = cls.exec && !blazing(player.id) ? stunnedTargetFor(player) : null;    // (not in the Vermilion Bird: just a flurry)
  // (the Ember Dagger in the middle of a chain: the chain is finished first - a stunned foe's back is open, so its seeds
  // come fast and the leap sets them off - and the thrust is for the press that would begin a new one)
  const igniting = !!cls.v5 && !blazing(player.id) && t <= st.comboUntil && st.combo > 0;
  if (victim && !igniting) { st.combo = 0; return { move: cls.exec, exec: victim }; }
  const open = cls.flurry && !igniting ? stunnedTargetFor(player, true) : null;        // already pierced: rain blows on it
  if (open) { st.combo = 0; st.flurry = ((st.flurry ?? -1) + 1) % cls.flurry.length; return { move: cls.flurry[st.flurry], frenzy: open }; }
  const modifier = artKey(player, st, t);
  spendKey(st);
  if (modifier && w.shield && t >= (st.bashAt ?? 0) && !artReady(st, t)) {     // shield in the off hand: bash
    st.bashAt = t + SHIELD_BASH.cool; st.combo = 0;
    flash(st, "bw.skill.shield", t, 24);
    return { move: SHIELD_BASH, bash: true };
  }
  if (st.forceArt) {                                                     // sneaking twice with the Azure Dragon Spear: its art
    spendArt(st, cls, t); st.combo = 0;
    flash(st, "bw.skill." + (cls.artKey ?? w.el ?? w.cls), t, 40);
    return { move: cls.art, isSkill: true, artKind: "art" };
  }
  if (modifier && cls.skill && artReady(st, t)) {
    spendArt(st, cls, t); st.combo = 0;
    flash(st, "bw.skill." + (cls.rex ? w.cls : w.el ?? w.cls), t, 30);
    return { move: cls.skill, isSkill: true, artKind: "skill" };
  }
  const wing = cls.wings && beatOf(player.id);           // (염익난무: every attack is a blow of the wings)
  if (wing) { st.combo = 0; return { move: cls.wings[wing.k], winged: wing }; }
  const v5 = !!cls.v5 && !blazing(player.id);
  if (v5 && cls.counter && st.dodgeAt > (st.counterAt ?? -999) && t - st.dodgeAt <= CFG.DODGE_LOCK + 6) {     // straight out of a dodge: the counter
    st.counterAt = t; st.combo = 0;
    return { move: cls.counter };
  }
  let falling = false;
  try { falling = !player.isOnGround && player.isFalling && !player.isInWater && !player.isGliding && !player.isFlying; } catch { /* keep false */ }
  if (falling && cls.air) { st.combo = 0; return { move: cls.air }; }
  const burning = blazing(player.id);                     // (the Vermilion Bird: its blows are cuts, never thrusts)
  if (player.isSprinting && cls.dash && !(burning && cls.dash.thrust)) { st.combo = 0; return { move: cls.dash }; }
  if (v5) {
    const prev = t <= st.comboUntil && st.dodgeAt < (st.prevStart ?? 0) ? st.prevMove : null;
    if (cls.back2 && pullingBack(player)) return { move: cls.back2 };                               // stick pulled back: the retreating throw
    if (prev?.late && cls[prev.late] && isLate(st, t)) return { move: cls[prev.late] };             // pressed late: the move it turns into
    if (prev?.after === "graze" && t - st.prevEnd >= FEEL.LATE[0]) st.combo = 0;                    // after the graze: at once, the finisher; late, the chain anew
  }
  if (t > st.comboUntil) st.combo = 0;
  const chain = burning && cls.combo.some(m => !m.thrust) ? cls.combo.filter(m => !m.thrust) : cls.combo;
  const step = st.combo % chain.length;
  st.combo = (step + 1) % chain.length;
  st.comboShown = step + 1;
  return { move: chain[step], step };
}

// One recorded whoosh per kind of move, pitched so a chain has a rhythm you can hear.
function swingSound(player, cur) {
  const m = cur.move;
  if (cur.w.el && !cur.exec) sfx(player, SWING[cur.w.el], cur.frenzy ? 0.3 : 0.5, (cur.w.el === "ember" ? 1.5 : 1.05) + Math.random() * 0.25);     // water, flame, static or frost under the steel
  if (cur.isSkill) { sfx(player, "bw.draw", 0.9, 1); sfx(player, "bw.swing_heavy", 1, 0.9); return; }
  if (cur.exec) { sfx(player, "bw.draw", 0.9, 0.85); return; }                 // steel drawn back before the thrust
  const heavy = m.heavy || (m.vfx?.[0]?.s ?? 0) > 300;
  const pitch = cur.frenzy ? 1.15 + Math.random() * 0.25 : m.thrust ? 1.25 : [1.0, 1.08, 0.95, 1.25, 0.85, 0.8][(cur.step ?? 0) % 6];
  sfx(player, heavy ? "bw.swing_heavy" : "bw.swing", heavy ? 1 : 0.8, pitch);
}

/** Sneaking twice with a weapon that has a sneak-twice art (the Azure Dragon Spear): starts it, if it is not too soon. */
export function startArt(player, st, w) {
  const cls = CLASSES[w.cls];
  if (cls?.wings && blazing(player.id)) { diveWings(player); return null; }      // (sneaking twice again: the wings go back, and through them)
  if (!cls?.art || !artReady(st, now())) return null;
  st.forceArt = true;
  try { return startAttack(player, st, w); } finally { st.forceArt = false; }
}

/** What keeps the sneak + jump art from starting now: "wait" (used a moment ago), "busy", or nothing. An ordinary blow does not: it is cut short. */
export function fallBar(st, w, t) {
  if (t < (st.descentUntil ?? 0) || !artReady(st, t)) return "wait";
  const plain = st.cur && !st.cur.isSkill && !st.cur.exec && st.cur.start + st.cur.dur >= st.busyUntil;
  return t < st.stunUntil || (t < st.busyUntil && !plain) ? "busy" : null;
}

/** The art modifier + jump: 천해 with an Azure Dragon weapon (azure.js), 석화의 눈 with the Tortoise's Shield (hyeonmu.js). True when it began. */
export function startDescent(player, st, w, t) {
  const cls = CLASSES[w.cls]; if (!cls?.descent || fallBar(st, w, t)) return false;
  spendArt(st, cls, t); st.combo = 0; st.lastCombat = t; st.descentUntil = t + 150; st.cur = null;
  if (cls.rex) { flash(st, `bw.skill.${w.cls}_fall`, t, 40); rexFall(player, st, w.cls, elementHelp(player, { from: { ...player.location } }, t), artPower(w, "fall")); return true; }
  if (cls.descent === "blackdragon") { flash(st, "bw.skill.blackdragon_fall", t, 40); st.descentUntil = t + 26 + COLLAPSE_TICKS; blackCollapse(player, st, elementHelp(player, { from: { ...player.location } }, t), artPower(w, "fall")); return true; }
  if (cls.descent === "tiger" || cls.descent === "ember") {
    flash(st, `bw.skill.${cls.descent}_fall`, t, 40); (cls.descent === "tiger" ? oneBlow : wings)(player, st, elementHelp(player, { from: { ...player.location } }, t), artPower(w, "fall")); return true;
  }
  const tortoise = cls.descent === "tortoise"; flash(st, tortoise ? "bw.skill.tortoise_fall" : "bw.skill.azure_descent", t, 40); if (!tortoise) st.descentUntil = t + DESCENT_TICKS;
  (tortoise ? tortoiseFall : azureDescent)(player, st, elementHelp(player, { from: { ...player.location } }, t), artPower(w, "fall")); return true;
}

/** Starts a move if the player is free to act. Returns the running move when one started this tick. */
export function startAttack(player, st, w) {
  const t = now();
  if (st.attackTick === t) return st.cur;
  if (t < st.stunUntil) return null;                                // stunned: no attacking
  // just hit: no attacking either - except to keep hammering a pierced, stunned target, which nothing interrupts
  if (t < st.hitLockUntil && !(CLASSES[w.cls].flurry && stunnedTargetFor(player, true))) return null;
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
  const v5 = !!CLASSES[w.cls].v5;
  if (v5) retarget(player, st, findTargets(player, { range: FEEL.TARGET_RANGE, arc: 60 }));     // a foe in the middle of the view takes the chain
  const picked = pickMove(player, st, w, t), move = picked.move;
  // a target opened up by the chest thrust can be hammered: no recovery between blows while its stun lasts
  const frenzy = !!picked.frenzy;
  if (frenzy) st.flurryUntil = t + 12;
  const cur = { ...picked, w, start: t, isSkill: !!picked.isSkill, marked: new Map(), worn: false, frenzy, from: { ...player.location } };
  st.cur = cur; st.attackTick = t; st.lastCombat = t; st.domain?.blow(cur);      // (in the Black Dragon's own space every blow reaches everything: heukryong.js)
  // the wings of fire (jujak.js): the hotter, the quicker
  const dur = frenzy ? CFG.FRENZY_TICKS : cur.winged ? Math.round(move.dur / cur.winged.rate) : (st.domain && !cur.isSkill) ? Math.max(4, Math.ceil(move.dur * 0.6)) : move.dur;
  const quick = !frenzy && dur < move.dur;
  cur.dur = dur;
  st.busyUntil = t + dur;
  st.comboUntil = t + dur + CFG.COMBO_WINDOW;
  st.prevMove = move; st.prevStart = t; st.prevEnd = t + dur;
  const plain = v5 && !cur.exec && !frenzy && !cur.bash && !cur.isSkill;
  if (plain && move.late && !blazing(player.id)) lateCue(player, st, cur, dur);
  if (plain) v5Motion(player, st, cur, move, t);
  action(player, st, move.anim, t);
  scheduleTrail(player, st, cur);
  efTrail(player, st, cur);                                       // (the Epic Fight-style trail trial, when chosen in the Codex)
  if (!cur.exec && !cur.frenzy) { duelistsReact(player, t); REACH.react?.(player, t); }       // (a giant may step out of it too)
  swingSound(player, cur);
  if (w.qi && !move.vfx?.length) move.hits.forEach(hit => after(Math.max(1, hit.t - 1), () => {     // (a qi sword's move with no stroke of its own: a cut from the blow)
    if (alive(player) && st.cur === cur) qiCut(player, cur, hit, elementHelp(player, cur, t));
  }));
  if ((w.el === "azure" || w.el === "ember") && !cur.exec && !cur.isSkill && !ends(CLASSES[w.cls], w.cls, move) && (move.heavy || /\.air$/.test(move.anim)) && move.hits.length) after(move.hits.at(-1).t, () => {   // (a divine beast's heavy blow breaks over the ground)
    if (!alive(player) || st.cur !== cur) return;
    const o = player.location, f = facing(player); let y = o.y; try { for (let k = 0; k < 4 && dimAir(player.dimension, o.x + f.x * 2, y - 0.1, o.z + f.z * 2); k++) y--; } catch { /* unloaded */ }
    beastShock(player.dimension, w.el, { x: o.x + f.x * 2, y: Math.floor(y + 0.01) , z: o.z + f.z * 2 }, 3, player.id, player);
  });
  if (ends(CLASSES[w.cls], w.cls, move) && move.hits.length && !cur.isSkill && !cur.exec && !frenzy && !blazing(player.id)) after(Math.max(1, move.hits.at(-1).t - (quick ? 2 : 0)), () => { if (alive(player) && st.cur === cur) finishing(player, w.cls); });      // (what the last blow of a chain throws up: blows.js)
  if (move.claws) move.claws.forEach((c, i) => after(c.t, () => {          // (the White Tiger's Axe: 3D claw marks, not sword-qi)
    if (alive(player) && st.cur === cur) tigerClaw(player, null, c.dist ?? 2.6, { ang: c.ang, size: c.size, y: c.y, quiet: i > 0 && move.claws[i - 1].t === c.t });
  }));
  if (move.shells) for (const c of move.shells) after(c.t, () => { if (alive(player) && st.cur === cur) shellBash(player, c); });      // (the Tortoise's Shield: plates of its shell thrown up by the blow)
  if (cur.isSkill && move.rex) after(move.rexAt ?? 4, () => { if (alive(player)) rexArt(player, st, cur, elementHelp(player, cur, t), artPower(w, cur.artKind)); });      // (Rex's Masterworks, rex.js)
  else if (cur.isSkill && move.hunt) after(6, () => { if (alive(player)) serpentHunt(player, st, cur, elementHelp(player, cur, t), artPower(w, cur.artKind)); });
  else if (cur.isSkill && move.black) after(move.black === "hunt" ? 6 : 2, () => { if (alive(player)) (move.black === "hunt" ? blackHunt : blackSever)(player, st, cur, elementHelp(player, cur, t), artPower(w, cur.artKind)); });
  else if (cur.isSkill && move.dome) after(12, () => { if (alive(player)) shellDome(player, st, cur, elementHelp(player, cur, t), artPower(w, cur.artKind)); });
  else if (cur.isSkill && move.ambush) ambush(player, elementHelp(player, cur, t), artPower(w, cur.artKind));
  else if (cur.isSkill && move.apex) apex(player, elementHelp(player, cur, t), artPower(w, cur.artKind));
  else if (cur.isSkill && w.el) elementSkill(player, st, cur, elementHelp(player, cur, t));
  else if (cur.winged) beatWings(player, cur.winged.rate);
  else if (w.el === "tide" && !cur.exec) tideCurrent(player, t);          // every cut of the Tide Spear leaves a current behind
  if (cur.exec) {                                        // the showpiece: shoulder camera, power gathering on the sword arm
    const hitAt = move.hits[0].t;
    holdStun(cur.exec, hitAt + 4);                       // the victim stays stunned at least until the blade arrives
    if ((st.cine ?? 0) < 2 && t - (st.camAt ?? -999) >= 41) execCamera(player, st, cur.exec, hitAt, move.dur - 3);   // (not on the heels of a finisher's camera)
    else after(hitAt, () => showLines(st, now(), 7));
    armAura(player, hitAt - 1);
  }
  if (move.iframes) st.iframeUntil = Math.max(st.iframeUntil, t + move.iframes);
  if (frenzy) {                                    // stay glued to the victim, and let every blow be felt
    const e = picked.frenzy;
    const to = alive(e) ? flat({ x: e.location.x - player.location.x, z: e.location.z - player.location.z }) : null;
    const gap = alive(e) ? Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z) : 0;
    if (to && gap > 2.2) knock(player, to, Math.min(0.6, gap * 0.2), 0);      // only close the distance if it has really opened up
    st.frenzyUntil = t + CFG.FRENZY_TICKS + 4;
    showLines(st, t, CFG.FRENZY_TICKS + 3);              // white focus lines flickering over the screen: ta-da-da-da
  } else if (move.lunge) {
    const l = move.lunge;
    if (move.lunge2) after(quick ? Math.max(1, Math.min(move.lunge2.t, dur - 1)) : move.lunge2.t, () => { if (alive(player) && st.cur === cur) { if (v5) safeKnock(player, aimFacing(player, st), move.lunge2.f, 0); else knock(player, aimDir(player, !!CLASSES[w.cls].far), move.lunge2.f, 0); } });
    after(l.t, () => {
      if (!alive(player) || st.cur !== cur) return;
      let dir = v5 ? aimFacing(player, st) : aimDir(player, !!CLASSES[w.cls].far);
      if (l.side) { const r = rightOf(dir); dir = flat({ x: dir.x + r.x * l.side, z: dir.z + r.z * l.side }) ?? dir; }
      if (v5 && !cur.exec) { if (safeKnock(player, dir, l.f, l.room && !headroom(player) ? 0 : l.up ?? 0) && w.el && l.f >= 0.6) elementDash(player, w.el, dir, l.f); return; }
      if (cur.exec && alive(cur.exec)) dir = flat({ x: cur.exec.location.x - player.location.x, z: cur.exec.location.z - player.location.z }) ?? dir;
      knock(player, dir, l.f, l.up ?? 0);
      if (w.el && !cur.exec && l.f >= 0.6) elementDash(player, w.el, dir, l.f);          // the element marks the ground it crosses
    });
  }
  // (a shortened move - ablaze - still lands every blow: they are drawn in to fit)
  move.hits.forEach((hit, i) => after(frenzy ? Math.min(hit.t, 1 + i) : cur.winged ? Math.max(2, Math.round(hit.t / cur.winged.rate)) : quick ? Math.max(1, Math.min(hit.t, dur - (move.hits.length - i))) : hit.t, () => resolve(player, st, cur, hit, i)));
  return cur;
}

/** Nothing solid between the wielder's chest and the foe's (no passing through a wall or a floor). */
function clearWay(dim, a, b) {
  try {
    const d = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z }, len = Math.hypot(d.x, d.y, d.z);
    if (len < 0.3) return true;
    return !dim.getBlockFromRay({ x: a.x, y: a.y + 1, z: a.z }, { x: d.x / len, y: d.y / len, z: d.z / len }, { maxDistance: len, includeLiquidBlocks: false, includePassableBlocks: false });
  } catch { return true; }
}

const FINISHER_SHOTS = [          // [tick, back, side, up, lookUp, easeSeconds, easeType] - docs/combat_redesign.md 2.1
  [6, 2.6, 1.3, 1.6, 1.0, 0.1, "OutCubic"], [8, 2.0, 1.1, 1.4, 1.0, 0.1, "Linear"], [10, 1.2, 1.0, 1.3, 0.9, 0.1, "InCubic"], [14, 3.4, 0.6, 1.9, 1.0, 0.15, "OutBack"],      // (low and close: the finisher stays on the ground)
];
/** What the new moves do with the body besides lunging: circle the foe, pass through it, raise the finisher's camera. */
function v5Motion(player, st, cur, move, t) {
  const burning = blazing(player.id);
  if (move.circle) {
    for (let k = move.circle.from; k <= move.circle.to; k += 2) after(k, () => {
      if (!alive(player) || st.cur !== cur) return;
      const e = softTarget(player, st); if (!e) return;
      const to = flat({ x: e.location.x - player.location.x, z: e.location.z - player.location.z }); if (!to) return;
      const d = flat({ x: to.z + to.x * 0.25, z: -to.x + to.z * 0.25 }) ?? to;                 // round it to the left, leaning in a little
      safeKnock(player, d, move.circle.f, 0);
    });
  }
  if (move.pass) {
    const p = move.pass;
    after(Math.max(1, Math.min(p.t, (cur.dur ?? 99) - 1)), () => {
      if (!alive(player) || st.cur !== cur) return;
      const e = softTarget(player, st) ?? findTargets(player, { range: p.reach ?? 3.4, arc: 110 })[0];
      const f = facing(player);
      if (!e) { knock(player, f, 1.3, 0); return; }                                            // no one there: a plain dash
      const from = { ...player.location }, c = e.location;
      // up to it in one step, and the view is left alone (it used to be set down behind the foe and turned about: on a screen that is the whole world swinging round)
      const D = flat({ x: c.x - from.x, z: c.z - from.z }) ?? f, gap = Math.hypot(c.x - from.x, c.z - from.z) - 1.3;
      if (gap > 0.3) safeKnock(player, D, Math.min(1.4, 0.25 + gap * 0.4), 0);
      cur.passed = e; st.target = e;
      stream(player.dimension, from, { x: from.x + D.x * Math.max(0.5, gap), y: from.y, z: from.z + D.z * Math.max(0.5, gap) });      // a line of fire where they went
      sfx(player, "bw.el_swish", 0.8, 1.4);
      expose(e, p.open === true ? exposeTicks(e) : p.open, Math.max(0, (cur.dur ?? move.dur) - p.t));       // (it is held from this tick, so it cannot turn after them)       // its back is theirs once the move is over
    });
  }
  if (!burning && move.hits.some(h => h.ignite === true)) {                                    // five seeds on the target: the finisher's camera rises with the leap
    const e = softTarget(player, st);
    if (e && canL4(st, t) && seedsOf(e) + (isExposed(e, player) ? 1 : 0) >= FEEL.SEEDS) {
      st.armorUntil = t + 11;                                                                   // (the leap of a finisher is not knocked out of the air by a chip of damage)
      // (no showpiece camera: the view stays the player's own through the finisher - v5.3)
    }
  }
}

export function onSwing(player) {
  const st = getState(player);
  if (!st.mode) return;
  const w = classify(player);
  if (w && CLASSES[w.cls].combo.length) startAttack(player, st, w);       // (the bow has no melee moves)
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
