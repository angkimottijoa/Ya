// Mobs fight with motions too. When a humanoid mob is about to land its normal instant hit, that hit is cancelled and
// replaced by a move: a wind-up you can see, then a strike that only connects if you are still in reach and in front
// of it - so mob attacks can be dodged, guarded and parried like a player's. They also flinch, stagger and slump.
import { CFG } from "./config.js";
import { isStunned, setMobStunHandler } from "./status.js";
import { now, alive, facing, sfx, effect, after, starburst } from "./util.js";

/** Mobs whose models share the humanoid bones the animations use. */
export const HUMANOID = new Set([
  "minecraft:zombie", "minecraft:husk", "minecraft:drowned", "minecraft:zombie_villager_v2", "minecraft:zombie_villager",
  "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:skeleton", "minecraft:stray",
  "minecraft:bogged", "minecraft:wither_skeleton", "minecraft:vindicator", "minecraft:enderman",
]);
const ARMED = new Set(["minecraft:wither_skeleton", "minecraft:piglin", "minecraft:piglin_brute", "minecraft:vindicator", "minecraft:zombie_pigman"]);

// hit: tick the strike lands; total: length of the move; range in blocks; mult: share of the mob's normal damage
const MOVES = {
  unarmed: [
    { anim: "mob.swipe_r", hit: 10, total: 18, range: 2.8, mult: 1.0 },
    { anim: "mob.swipe_l", hit: 10, total: 18, range: 2.8, mult: 1.0 },
    { anim: "mob.slam", hit: 14, total: 24, range: 3.0, mult: 1.4, heavy: true },
  ],
  armed: [
    { anim: "mob.cut_r", hit: 10, total: 20, range: 3.2, mult: 1.0 },
    { anim: "mob.cut_l", hit: 10, total: 20, range: 3.2, mult: 1.0 },
    { anim: "mob.chop", hit: 13, total: 24, range: 3.2, mult: 1.35, heavy: true },
  ],
};

const active = new Map();     // mob id -> { until, cancelled, move }
const playing = new Map();    // mob id -> token of the animation currently shown
let striking = false;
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

/** Read-only check, used before damage lands: should this mob's instant hit be replaced by a move? */
export function interceptMobHit(mob) {
  if (!CFG.MOB_MOVES || !HUMANOID.has(mob.typeId)) return null;
  if (isStunned(mob.id)) return "busy";               // stunned mobs cannot strike
  const cur = active.get(mob.id);
  return cur && now() < cur.until ? "busy" : "start";
}

/** Starts the mob's move against `target`; `damage` is what its normal hit would have dealt. */
export function startMobMove(mob, target, damage) {
  if (!alive(mob) || !alive(target)) return;
  const t = now(), set = MOVES[ARMED.has(mob.typeId) ? "armed" : "unarmed"];
  const move = set[Math.floor(Math.random() * set.length)];
  const cur = { until: t + move.total + 6, cancelled: false, move };
  active.set(mob.id, cur);
  if (active.size > 200) for (const [id, a] of active) if (a.until < t) active.delete(id);
  mobAnim(mob, move.anim, move.total);
  effect(mob, "slowness", move.hit + 2, 255);          // it commits to the blow
  const l = mob.location;
  starburst(mob.dimension, { x: l.x, y: l.y + 1.6, z: l.z }, move.heavy ? 1.6 : 1.0, move.heavy ? [1, 0.2, 0.1] : [1, 0.85, 0.4]);   // the tell
  sfx(mob, "bw.draw", 0.5, move.heavy ? 0.7 : 1.1);
  after(move.hit, () => {
    if (cur.cancelled || !alive(mob) || !alive(target) || isStunned(mob.id)) return;
    const dx = target.location.x - mob.location.x, dz = target.location.z - mob.location.z, d = Math.hypot(dx, dz);
    if (d > move.range || Math.abs(target.location.y - mob.location.y) > 2.5) return;      // stepped out of reach: a miss
    const f = facing(mob);
    if (d > 0.8 && (dx * f.x + dz * f.z) / d < 0.1) return;                                  // got behind it: a miss
    sfx(mob, move.heavy ? "bw.swing_heavy" : "bw.swing", 0.9, move.heavy ? 0.8 : 1);
    striking = true;
    try { target.applyDamage(damage * move.mult, { cause: "entityAttack", damagingEntity: mob }); }
    catch { /* target gone */ }
    finally { striking = false; }
  });
}

/** The mob was hit: it flinches (or staggers), and a light wind-up is broken off. */
export function mobHit(mob, big) {
  if (!HUMANOID.has(mob.typeId) || isStunned(mob.id)) return;
  const cur = active.get(mob.id);
  if (cur && now() < cur.until && (big || !cur.move.heavy)) cur.cancelled = true;       // heavy blows are not interrupted by light hits
  if (cur && !cur.cancelled && now() < cur.until) return;                               // keep showing the wind-up
  if (big) mobAnim(mob, "onehand.stagger", 18); else mobAnim(mob, "onehand.hit", 6);
}

/** A stunned mob slumps and sways for as long as the stun lasts. */
export function mobStunned(mob, ticks) {
  if (!HUMANOID.has(mob.typeId)) return;
  const cur = active.get(mob.id);
  if (cur) cur.cancelled = true;
  mobAnim(mob, "onehand.stun", ticks);
}

setMobStunHandler(mobStunned);
