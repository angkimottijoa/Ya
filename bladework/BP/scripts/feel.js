// The feel of a blow (docs/combat_redesign.md): four tiers of impact, the soft target a chain stays on, the seeds of
// fire the Ember Dagger leaves on a foe, a foe's opened back, forced movement that never ends in a wall or over a
// drop, and the short camera of a finishing blow.
import { system } from "@minecraft/server";
import { UNSTOPPABLE } from "./config.js";
import { now, alive, flat, facing, after, effect, shake, sfx, glow, embers, knock } from "./util.js";
import { showLines } from "./overlay.js";
import { isStunned } from "./status.js";
import { DUELIST, MASTER, BEAST, isStuck } from "./mobs.js";

export const FEEL = {
  FREEZE: [0, 2, 4, 5, 10],                 // ticks the struck foe is held, by tier (the finisher: 6 and 4 more)
  SLOW: [0, 2, 2, 3, 0],                    // ticks the attacker is slowed (the finisher has its own clip instead)
  SHAKE: [null, [0.04, 0.08], [0.12, 0.15], [0.25, 0.2], [0.6, 0.35]],
  L3_GAP: 30,                               // a tier-3 blow is shown as one at most this often
  L4_GAP: 100,                              // a player's finishers are at least this far apart
  CAM_GAP: 30,                              // and their cameras at least this far
  LATE: [7, 13],                            // ticks after a move ends in which a press is "late"
  TARGET_RANGE: 3.5, RETARGET_COS: Math.cos(25 * Math.PI / 180), AIM_COS: Math.cos(80 * Math.PI / 180),
  SEEDS: 5, SEED_REST: 160, SEED_FADE: 40,
  SEED_BONUS: 0.45,                         // each seed set off adds this share of the blow
  BACK_BONUS: 1.25,                         // a blow into an opened back
  EXPOSE: { mob: 24, elite: 16, boss: 12 },
};
const BOSS = new Set([MASTER, BEAST]);
export const rank = e => BOSS.has(e.typeId) ? "boss" : e.typeId === DUELIST ? "elite" : "mob";
const isPlayer = e => e?.typeId === "minecraft:player";

// ------------------------------------------------------------------------------------------------ soft target
/** The foe this player's chain is on: the last one struck, while it stays alive and near. */
export function softTarget(player, st) {
  const e = st.target;
  if (!e || !alive(e)) return (st.target = null);
  try { if (e.dimension.id !== player.dimension.id) return (st.target = null); } catch { return (st.target = null); }
  const d = Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z);
  if (Math.abs(e.location.y - player.location.y) > 3) return (st.target = null);          // (a floor above or below is out of it)
  return d <= FEEL.TARGET_RANGE + 2.5 ? e : (st.target = null);
}
/** On a press: another foe near the middle of the view takes the target's place. `foes` are those in reach. */
export function retarget(player, st, foes) {
  const f = facing(player), o = player.location;
  let best = null, bestCos = FEEL.RETARGET_COS;
  for (const e of foes) {
    const to = flat({ x: e.location.x - o.x, z: e.location.z - o.z });
    if (!to) continue;
    const c = to.x * f.x + to.z * f.z;
    if (c >= bestCos) { bestCos = c; best = e; }
  }
  if (best) st.target = best;
  return softTarget(player, st);
}
/** The way a blow goes: at the target while it is roughly ahead, else the way the player looks. The view is never turned. */
export function aimFacing(player, st) {
  const f = facing(player), e = softTarget(player, st);
  if (!e) return f;
  const to = flat({ x: e.location.x - player.location.x, z: e.location.z - player.location.z });
  if (!to || Math.hypot(e.location.x - player.location.x, e.location.z - player.location.z) > FEEL.TARGET_RANGE) return f;
  return to.x * f.x + to.z * f.z >= FEEL.AIM_COS ? to : f;
}

// ------------------------------------------------------------------------------------------------ late press
/** Was this press "late": 7 to 13 ticks after the last move ended, with the chain still alive? (A buffered press is early.) */
export function isLate(st, t) {
  if (st.late === false || !st.prevMove || t > st.comboUntil) return false;
  const gap = t - st.prevEnd;
  return gap >= FEEL.LATE[0] && gap <= FEEL.LATE[1];
}
/** The glint and chime that say "now" when a move with a late follow-up has been over for 7 ticks. */
export function lateCue(player, st, cur, dur) {
  if (st.late === false) return;
  after(dur + FEEL.LATE[0], () => {
    if (!alive(player) || st.cur !== cur || now() < st.busyUntil) return;
    const f = facing(player), o = player.location;
    const at = { x: o.x + f.x * 0.5 - f.z * 0.35, y: o.y + 1.05, z: o.z + f.z * 0.5 + f.x * 0.35 };
    glow(player.dimension, at, 0.22, 0.12, [1, 0.95, 0.7]);
    try { player.playSound("random.orb", { volume: 0.25, pitch: 1.9 }); } catch { /* unknown sound */ }
  });
}
/** Is the stick pulled back? (The movement vector where the engine gives it, else the way they are drifting.) */
export function pullingBack(player) {
  try { const v = player.inputInfo.getMovementVector(); return v.y < -0.5 && Math.abs(v.x) < 0.6; } catch { /* older engine */ }
  try { const v = player.getVelocity(), f = facing(player); return v.x * f.x + v.z * f.z < -0.06; } catch { return false; }
}

// ------------------------------------------------------------------------------------------------ opened backs
const open = new Map();        // foe id -> { e, from, until, rot }
/** The foe's back is the wielder's for `ticks` (from `delay` ticks on). With `lock`, it cannot turn round meanwhile. */
export function expose(e, ticks, delay = 0, lock = true) {
  if (!alive(e) || isPlayer(e) || UNSTOPPABLE.has(e.typeId) || ticks <= 0) return;
  let rot = null;
  if (lock) { try { rot = e.getRotation(); } catch { /* keep null */ } }
  const from = now() + delay;
  if (!lock) { const o = open.get(e.id); if (o?.rot && from < o.until) return; }      // (a held back is not let go by a passing slow)
  open.set(e.id, { e, from, until: from + ticks, rot });
}
export const exposeTicks = e => FEEL.EXPOSE[rank(e)];
/** Has the wielder this foe's back? Its real back, an opened one, or a stunned foe. */
export function isExposed(e, player) {
  const t = now(), o = open.get(e.id);
  if (o && t >= o.from && t < o.until) return true;
  if (isStunned(e.id) || isStuck(e)) return true;
  try {
    const v = e.getViewDirection(), ef = flat(v);
    if (!ef) return false;
    const dx = player.location.x - e.location.x, dz = player.location.z - e.location.z, d = Math.hypot(dx, dz) || 1;
    return (dx * ef.x + dz * ef.z) / d < -0.5;              // within the 120 degrees behind it
  } catch { return false; }
}

// ------------------------------------------------------------------------------------------------ seeds of fire
const seeds = new Map();       // foe id -> { e, n, last, by }
export const seedsOf = e => (e && seeds.get(e.id)?.n) || 0;
export function addSeeds(e, n, by, cap = FEEL.SEEDS) {
  if (!alive(e) || n <= 0) return 0;
  const s = seeds.get(e.id) ?? { e, n: 0, last: 0, by: null };
  const was = s.n;
  s.n = Math.min(cap, s.n + n); s.last = now(); s.by = by?.id ?? s.by;
  seeds.set(e.id, s);
  if (s.n > was) {
    const l = e.location;
    for (let i = was; i < s.n; i++) embers(e.dimension, { x: l.x, y: l.y + 1.2, z: l.z }, [1, 0.6, 0.15]);
    if (s.n >= FEEL.SEEDS && was < FEEL.SEEDS) sfx(e, "bw.el_flame", 0.7, 0.55);       // full: a low roar
  }
  return s.n;
}
/** Takes `n` seeds off the foe (all of them when n is not given). Returns how many were taken. */
export function takeSeeds(e, n = 99) {
  const s = seeds.get(e.id);
  if (!s) return 0;
  const took = Math.min(s.n, n);
  s.n -= took; s.last = now();
  if (s.n <= 0) seeds.delete(e.id);
  return took;
}

// ------------------------------------------------------------------------------------------------ every tick
export function tickFeel(t) {
  if (t % 400 === 0 && bossHeld.size > 32) bossHeld.clear();
  for (const [id, o] of open) {
    if (t >= o.until || !alive(o.e)) { open.delete(id); continue; }
    if (!o.rot) continue;                                     // (held from the moment it was opened; the window itself counts from `from`)
    try { o.e.setRotation(o.rot); }                           // it cannot turn (its place and speed are left alone)
    catch { try { o.e.teleport(o.e.location, { rotation: o.rot, keepVelocity: true }); } catch { o.rot = null; } }
  }
  for (const [id, s] of seeds) {
    if (!alive(s.e)) { seeds.delete(id); continue; }
    if (t - s.last >= FEEL.SEED_REST && (t - s.last - FEEL.SEED_REST) % FEEL.SEED_FADE === 0) { if (--s.n <= 0) { seeds.delete(id); continue; } }
    if (t % 2) continue;
    const l = s.e.location, full = s.n >= FEEL.SEEDS, dim = s.e.dimension;
    const pulse = full ? 1 + 0.35 * Math.sin(t * 0.9) : 1;
    for (let i = 0; i < Math.min(s.n, 10); i++) {             // one mote per seed, wheeling round it
      const a = t * 0.22 + i * (Math.PI * 2 / Math.max(s.n, 1)), r = 0.62;
      const p = { x: l.x + Math.cos(a) * r, y: l.y + 1.0 + 0.25 * Math.sin(a * 2 + i), z: l.z + Math.sin(a) * r };
      glow(dim, p, 0.13 * pulse, 0.14, full ? [1, 0.85, 0.35] : [1, 0.5, 0.12]);
      if (full) glow(dim, p, 0.06 * pulse, 0.14, [1, 1, 0.9]);
    }
  }
}

// ------------------------------------------------------------------------------------------------ forced movement
const SOLID_BAD = /lava|fire|magma|cactus|sweet_berry|powder_snow|wither_rose/;
const solid = b => b.isSolid ?? !b.isAir;
function standable(dim, p) {
  try {
    // (sampled half a block up: the ground may be a slab, a path or soul sand, a little lower than a full block)
    const feet = dim.getBlock({ x: p.x, y: p.y + 0.5, z: p.z }), head = dim.getBlock({ x: p.x, y: p.y + 1.5, z: p.z });
    if (!feet || !head) return false;
    const clear = b => b.isAir || (!solid(b) && !b.isLiquid && !SOLID_BAD.test(b.typeId));
    if (!(clear(feet) || feet.typeId === "minecraft:water") || !clear(head)) return false;      // (ankle-deep water is fine)
    for (let d = 1; d <= 2; d++) {                                           // ground within a block and a half below
      const b = dim.getBlock({ x: p.x, y: p.y - d + 0.5, z: p.z });
      if (!b) return false;
      if (b.isLiquid || SOLID_BAD.test(b.typeId)) return false;
      if (!b.isAir) return true;
    }
    return false;
  } catch { return false; }
}
/** Where a forced move from `from` towards `to` may end: short of walls, never over a drop or in fire. Null: stay. */
export function safeSpot(dim, from, to, least = 0.25) {
  const dx = to.x - from.x, dz = to.z - from.z, len = Math.hypot(dx, dz);
  if (len < 0.05) return null;
  let reach = len;
  try {
    const hit = dim.getBlockFromRay({ x: from.x, y: from.y + 0.6, z: from.z }, { x: dx / len, y: 0, z: dz / len }, { maxDistance: len + 0.3, includeLiquidBlocks: false, includePassableBlocks: false });
    if (hit) reach = Math.max(0, Math.hypot(hit.block.location.x + 0.5 - from.x, hit.block.location.z + 0.5 - from.z) - 0.9);
  } catch { /* no ray: trust the block checks */ }
  for (let k = 0; k < 4 && reach > least; k++, reach *= 0.5) {
    const p = { x: from.x + dx / len * reach, y: from.y, z: from.z + dz / len * reach };
    if (standable(dim, p)) return p;
  }
  return null;
}
/** A push that is not given when it would carry the wielder over a drop, into fire or into a wall. */
export function safeKnock(player, dir, force, up = 0) {
  const reach = Math.abs(force) * 1.3;
  if (reach >= 0.4) {
    const s = Math.sign(force), o = player.location;
    let ok = true;
    try {
      let y = o.y;
      if (!player.isOnGround) {                                              // in the air: judged from the ground under them
        y = null;
        for (let d = 0; d <= 6 && y === null; d++) { const b = player.dimension.getBlock({ x: o.x, y: o.y - d - 0.5, z: o.z }); if (b && !b.isAir) y = Math.floor(o.y - d - 0.5) + 1; }
      }
      if (y !== null) ok = !!safeSpot(player.dimension, { x: o.x, y, z: o.z }, { x: o.x + dir.x * reach * s, y, z: o.z + dir.z * reach * s });
    } catch { /* keep true */ }
    if (!ok) { if (up) knock(player, dir, 0, up); return false; }
  }
  knock(player, dir, force, up);
  return true;
}
/** Is there room to leap here (two and a half blocks of air overhead)? */
export function headroom(player) {
  try {
    const l = player.location, dim = player.dimension;
    for (let y = 2; y <= 3; y++) { const b = dim.getBlock({ x: l.x, y: l.y + y, z: l.z }); if (b && !b.isAir) return false; }
    return true;
  } catch { return true; }
}

// ------------------------------------------------------------------------------------------------ impact tiers
const shakeAmt = st => [1, 0.5, 0][st.shk ?? 0];
/** May this player land a finisher now? (At most one every hundred ticks.) */
export const canL4 = (st, t) => t - (st.l4At ?? -999) >= FEEL.L4_GAP;
/** The tier a blow is shown at: a tier-3 blow too soon after the last one is shown as tier 2. */
export function shownTier(st, tier, t) {
  if (tier !== 3) return tier;
  if (t - (st.l3At ?? -999) < FEEL.L3_GAP) return 2;
  st.l3At = t; return 3;
}
/** How long the foe is held by a blow of this tier (a boss only once in twenty ticks, the unstoppable never). */
export function freezeTicks(e, tier) {
  if (UNSTOPPABLE.has(e.typeId)) return 0;
  if (rank(e) === "boss") {
    const t = now(), last = bossHeld.get(e.id) ?? -999;
    if (t - last < 20) return 0;
    bossHeld.set(e.id, t);
  }
  return FEEL.FREEZE[tier];
}
const bossHeld = new Map();

/** What the attacker feels and hears when a blow of this tier lands (once per blow, however many it struck). */
export function impact(player, st, tier, t) {
  const k = shakeAmt(st), s = FEEL.SHAKE[tier];
  if (k > 0) shake(player, +(s[0] * k).toFixed(3), s[1], tier >= 3 ? "rotational" : "positional");
  if (FEEL.SLOW[tier]) effect(player, "slowness", FEEL.SLOW[tier], 3);
  if (tier === 1) sfx(player, "bw.hit", 0.8, 1.15 + Math.random() * 0.12);
  else { sfx(player, "bw.hit", 1, 0.82 + Math.random() * 0.08); sfx(player, "bw.thud", 0.85, 1); }
  if (tier >= 3) sfx(player, "bw.clash", tier === 4 ? 1 : 0.7, tier === 4 ? 0.7 : 1.35);
  if (tier === 3) {
    showLines(st, t, 4);
    if (st.dynOn && (st.cine ?? 0) === 0) {                       // the orbit camera leans in for a moment (the view stays theirs)
      try { player.camera.setCamera("bw:orbit_near", { easeOptions: { easeTime: 0.1, easeType: "OutCubic" } }); st.dynPreset = "bw:orbit_near"; st.nearUntil = t + 4; } catch { /* keep */ }
    }
  }
  if (tier === 4) {
    showLines(st, t, 7);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.93, blue: 0.75 }, fadeTime: { fadeInTime: 0, holdTime: 0.05, fadeOutTime: 0.12 } }); } catch { /* camera API unavailable */ }
  }
}

// ------------------------------------------------------------------------------------------------ cameras
const thirdPerson = st => (st.cam ?? 0) !== 0;
function clearSight(dim, eye, look) {
  try {
    const d = { x: eye.x - look.x, y: eye.y - look.y, z: eye.z - look.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
    return !dim.getBlockFromRay(look, { x: d.x / len, y: d.y / len, z: d.z / len }, { maxDistance: len, includeLiquidBlocks: false, includePassableBlocks: false });
  } catch { return true; }
}
function frame(P, D, R, back, side, up) { return { x: P.x - D.x * back + R.x * side, y: P.y + up, z: P.z - D.z * back + R.z * side }; }
function setShot(player, eye, look, ease, type) {
  try { player.camera.setCamera("minecraft:free", { location: eye, facingLocation: look, easeOptions: { easeTime: ease, easeType: type } }); return true; }
  catch { return false; }
}
function endShot(player, st) {
  try { if (alive(player)) player.camera.clear(); } catch { /* camera API unavailable */ }
  st.camOn = false; st.dynOn = false; st.cineUntil = 0;
}
/**
 * The finisher's camera, over at most eleven ticks: high behind the leap, down with it, hard in as it lands, thrown
 * back by the burst, and handed back. `shots` are [tick, back, side, up, lookUp, easeSeconds, easeType], measured from
 * the foe (back along the line from attacker to foe, side to its right). Not run in first person, with the cameras
 * switched off, within thirty ticks of the last one, or when a block stands between the first eye and the foe.
 */
export function finisherCamera(player, st, target, shots, endTick, mode = 1, blow = null) {
  const t = now();
  if (!thirdPerson(st) || (st.cine ?? 0) > mode || t - (st.camAt ?? -999) < FEEL.CAM_GAP || t < (st.cineUntil ?? 0)) return false;
  if (!alive(target)) return false;
  const P0 = { ...target.location };
  const D = flat({ x: P0.x - player.location.x, z: P0.z - player.location.z }) ?? facing(player), R = { x: -D.z, z: D.x };
  const dim = player.dimension, first = shots[0];
  for (const s of shots) if (!clearSight(dim, frame(P0, D, R, s[1], s[2], s[3]), { x: P0.x, y: P0.y + s[4], z: P0.z })) return false;
  if (mode > 0) st.camAt = t + first[0];                   // (only a finisher's camera holds the next one off)
  st.cineUntil = t + endTick; st.camRun = t;
  let P = P0;
  // (until the blow lands it must still be the move in hand: a dodge or a flinch ends the camera with it)
  const mine = t, live = () => alive(player) && st.camRun === mine && (!blow || now() >= t + blow.until || st.cur === blow.cur);
  for (const [tick, back, side, up, lookUp, ease, type] of shots) {
    after(tick, () => {
      if (st.camRun !== mine) return;
      if (!live()) { endShot(player, st); st.camRun = -1; return; }
      if (alive(target)) P = { ...target.location };          // (a foe killed by the blow: the camera sees the burst out from where it stood)
      if (Math.hypot(P.x - player.location.x, P.z - player.location.z) > 6 || now() < st.stunUntil) { endShot(player, st); st.camRun = -1; return; }
      if (setShot(player, frame(P, D, R, back, side, up), { x: P.x, y: P.y + lookUp, z: P.z }, ease, type)) st.camOn = true;
    });
  }
  after(endTick, () => { if (st.camRun === mine) { endShot(player, st); st.camRun = -1; } });
  return true;
}
/** Ends a running finisher camera now (the blow missed, the foe died). */
export function dropCamera(player, st) {
  if (st.camRun === undefined || st.camRun < 0) return;
  st.camRun = -1; endShot(player, st);
}
/** While a finisher's own clip plays the wielder shrugs blows off: most of the damage, and no flinch. */
export function guardFinisher(player, st, ticks, pvp = false) {
  effect(player, "resistance", ticks, pvp ? 1 : 3);
  st.armorUntil = now() + ticks;
}
export { system };
