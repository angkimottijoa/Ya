import { world, system, MolangVariableMap } from "@minecraft/server";

/**
 * Lag: mobs of one kind near any player. The engine is asked (one query per player) only every `every` ticks; in between
 * the mobs found last time are reused (the dead dropped). Returns Map id -> { mob, player, d } (d: flat distance to the
 * nearest player at the last scan).
 */
const FOUND = new Map();
export function foundNear(key, t, every, range, filter) {
  let f = FOUND.get(key);
  if (f && t - f.t < every) { for (const [id, v] of f.map) if (!alive(v.mob)) f.map.delete(id); return f.map; }
  const map = new Map();
  for (const player of world.getAllPlayers()) {
    let near; try { near = player.dimension.getEntities({ location: player.location, maxDistance: range, ...filter }); } catch { continue; }
    for (const mob of near) {
      if (!alive(mob)) continue;
      const d = Math.hypot(player.location.x - mob.location.x, player.location.z - mob.location.z), cur = map.get(mob.id);
      if (!cur || d < cur.d) map.set(mob.id, { mob, player, d });
    }
  }
  FOUND.set(key, f = { t, map });
  return map;
}
/** The nearest living player in the mob's dimension within `range` (no engine query: the world's player list). */
export function nearestPlayer(mob, range) {
  let best = null, bd = range; let dim; try { dim = mob.dimension.id; } catch { return null; }
  for (const p of world.getAllPlayers()) {
    try { if (p.dimension.id !== dim) continue; const d = Math.hypot(p.location.x - mob.location.x, p.location.z - mob.location.z); if (d < bd) { bd = d; best = p; } } catch { /* leaving */ }
  }
  return best;
}
/** A mob of that kind just appeared: the next call scans again. */
export const rescan = key => FOUND.delete(key);
const KIND_OF = new Map();                     // entity type -> scan key
export function rescanOn(key, ...types) { for (const t of types) KIND_OF.set(t, key); }
world.afterEvents.entitySpawn?.subscribe(ev => { try { const k = KIND_OF.get(ev.entity?.typeId); if (k) FOUND.delete(k); } catch { /* gone */ } });
/** Whether any mob of that kind was near a player at the last scan (cheap: no engine query). */
export const anyFound = key => (FOUND.get(key)?.map.size ?? 0) > 0;
export const now = () => system.currentTick;
/** Set while a scripted blow is being dealt: where it was launched from (a lunging attacker may be past its target by now). */
export const STRIKE = { from: null, parryCut: 1 };        // parryCut: how much harder this blow is to parry (the spear)
export const alive = e => { try { return !!e && e.isValid; } catch { return false; } };

export function flat(v) {
  const l = Math.hypot(v.x, v.z);
  return l < 1e-4 ? null : { x: v.x / l, z: v.z / l };
}
export function facing(player) {
  return flat(player.getViewDirection()) ?? { x: 0, z: 1 };
}
/** The player's right-hand direction for a given facing. */
export const rightOf = f => ({ x: -f.z, z: f.x });
export function knock(entity, dir, force, up = 0) {
  try { entity.applyKnockback({ x: dir.x * force, z: dir.z * force }, up); }
  catch {
    try { entity.applyKnockback(dir.x, dir.z, force, up); } catch { /* immune to knockback */ }
  }
}
/** Throws a target: mobs take a direct impulse (their own hurt-knockback cannot overwrite it), players a knockback. */
export function hurl(entity, dir, force, up = 0) {
  if (entity.typeId !== "minecraft:player") {
    try {
      if (up > 0.5) entity.clearVelocity();
      entity.applyImpulse({ x: dir.x * force * 0.5, y: up, z: dir.z * force * 0.5 });
      return;
    } catch { /* fall back to knockback */ }
  }
  knock(entity, dir, force, up);
}
export function sfx(entity, id, volume = 1, pitch = 1) {
  try { entity.dimension.playSound(id, entity.location, { volume, pitch }); } catch { /* unknown sound */ }
}
export function fx(dimension, id, loc, vars) {
  try { dimension.spawnParticle(id, loc, vars); } catch { /* unloaded chunk or unknown particle */ }
}
export function effect(entity, id, ticks, amplifier = 0) {
  try { entity.addEffect(id, Math.max(1, Math.round(ticks)), { amplifier, showParticles: false }); } catch { /* immune */ }
}
export function shake(player, intensity, seconds, kind = "positional") {
  try { player.runCommand(`camerashake add @s ${intensity} ${seconds} ${kind}`); } catch { /* no permission */ }
}
export function health(entity) {
  try { return entity.getComponent("minecraft:health"); } catch { return undefined; }
}
export const after = (ticks, fn) => system.runTimeout(fn, Math.max(1, ticks));

function quad(dimension, id, loc, n, size, life, rate, color, rot = 0) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", size); vars.setFloat("variable.life", life);
    vars.setFloat("variable.rot", rot); vars.setFloat("variable.rate", rate);
    vars.setFloat("variable.nx", n.x); vars.setFloat("variable.ny", n.y); vars.setFloat("variable.nz", n.z);
    vars.setColorRGBA("variable.color", { red: color[0], green: color[1], blue: color[2], alpha: 1 });
    dimension.spawnParticle(id, loc, vars);
  } catch { /* particle unavailable */ }
}
/**
 * The painted stroke of a cut ("picture"): a solid banded arc lying in the plane of the cut (normal `n`), drawn from tail
 * to head and then wiped from the tail, with white wisps, a halo and darker after-images turning a little behind it.
 */
export function strokeArc(dimension, centre, n, radius, life, rate, theme) {
  quad(dimension, "bw:stroke_glow", centre, n, radius * 1.14, life * 1.1, rate, theme.main);
  quad(dimension, "bw:stroke_body", centre, n, radius * 0.9, life * 1.5, rate * 0.6, theme.deep, -26);
  quad(dimension, "bw:stroke_body", centre, n, radius * 1.05, life * 1.25, rate * 0.8, theme.alt, -12);
  quad(dimension, "bw:stroke_body", centre, n, radius, life, rate, theme.main);
  quad(dimension, "bw:stroke_hi", centre, n, radius, life * 0.9, rate, [1, 1, 1]);
}
/**
 * An elemental weapon's cut: instead of the tinted stroke, that element's own picture (bw:el_stroke_...) - streams of
 * water with foam, a crescent of flame, jagged lightning, a spiked blade of ice - drawn and wiped the same way, with a
 * fainter copy turning a little behind it.
 */
export function elementStroke(dimension, el, centre, n, radius, life, rate, rot = 0, kind = "cut", draw = 0) {
  const whole = draw === 1;                         // (the Codex's water-cut drawing: 0 animated, 1 the whole picture)
  const id = "bw:el_stroke_" + el;
  if (kind === "wall") { quad(dimension, "bw:el_stroke_azure_wall", centre, n, radius, life, 0, [1, 1, 1], rot); return; }   // the flood's wave, standing upright facing out
  if (kind === "flood") { quad(dimension, "bw:el_stroke_azure_flood", centre, n, radius, life, rate, [1, 1, 1], rot); return; }   // the flood spreading over the ground: one picture, lying flat
  if (el === "azure" || el === "tide") {             // the Azure Dragon's cut (the Tide Spear's water is drawn the same way, without the lightning): water breaking like a wave (of three kinds), with the Storm Blade's lightning riding it
    const pic = (kind === "cut" ? "bw:el_stroke_azure" : "bw:el_stroke_azure_" + kind) + (whole && kind !== "mosaic" ? "_full" : ""), k = kind === "great" ? 1.12 : 1;   // (drawn as animation; or, the Codex's test, the whole picture each frame)
    {
      quad(dimension, pic, centre, n, radius * 0.96 * k, life * 1.45, rate * 0.7, [0.75, 0.88, 1], rot - 16);
      quad(dimension, pic, centre, n, radius * 1.1 * k, life * 1.25, rate, [1, 1, 1], rot);
    }
    if (el === "azure") quad(dimension, "bw:el_stroke_storm", centre, n, radius * 1.0 * k, life, rate, [0.7, 0.95, 1], rot + 6);
    return;
  }
  if (el === "storm") {             // the storm's cut is two pictures: a toothed crescent of solid light, and the jagged lines riding on it
    quad(dimension, "bw:el_stroke_storm_body", centre, n, radius * 1.0, life * 1.55, rate * 0.72, [0.5, 0.55, 0.8], -18);
    quad(dimension, "bw:el_stroke_storm_body", centre, n, radius * 1.12, life * 1.2, rate, [1, 1, 1]);
    quad(dimension, id, centre, n, radius * 1.1, life * 1.1, rate, [1, 1, 1]);
    return;
  }
  const kk = el === "ember" ? 1.19 : 1;
  if (kind === "echo") { quad(dimension, id, centre, n, radius * 1.1 * kk, life, rate, [0.6, 0.32, 0.2], rot); return; }   // (a burning afterimage, dimmer and slower)             // (the Vermilion Bird's cut is drawn smaller in its picture, to leave room for its tongues of flame)
  quad(dimension, id, centre, n, radius * 0.98 * kk, life * 1.5, rate * 0.7, el === "tide" ? [0.8, 0.9, 1] : [0.55, 0.55, 0.6], rot - 18);
  quad(dimension, id, centre, n, radius * 1.1 * kk, life * 1.2, rate, [1, 1, 1], rot);
}
/** One painted stroke lying in the plane with normal `n` (any of the stroke particles), with a fainter copy turning a little behind it. */
export function ribbon(dimension, id, centre, n, radius, life, rate, rot = 0) {
  quad(dimension, id, centre, n, radius * 0.97, life * 1.4, rate * 0.7, [0.7, 0.8, 1], rot - 16);
  quad(dimension, id, centre, n, radius, life, rate, [1, 1, 1], rot);
}
/**
 * One strand of a dust trail: an emitter that travels along the arc shedding the game's dust puffs (see bw:dust).
 * `start` and `side` are world-space unit vectors spanning the cut's plane.
 */
export function dustLane(dimension, centre, start, side, radius, sweep, time, o) {
  try {
    const vars = new MolangVariableMap();
    const set = (k, v) => vars.setFloat("variable." + k, v);
    set("sx", start.x); set("sy", start.y); set("sz", start.z);
    set("tx", side.x); set("ty", side.y); set("tz", side.z);
    set("radius", radius); set("sweep", sweep); set("time", time);
    set("lane", o.lane ?? 0); set("width", o.width ?? 1); set("wave", o.wave ?? 0.05); set("gate", o.gate ?? 0);
    set("rate", o.rate ?? 140); set("size", o.size ?? 0.18); set("life", o.life ?? 0.45); set("drift", o.drift ?? 0.4);
    vars.setColorRGBA("variable.color", { red: o.color[0], green: o.color[1], blue: o.color[2], alpha: 1 });
    dimension.spawnParticle("bw:dust", centre, vars);
  } catch { /* particle unavailable */ }
}
/** An expanding ring of light facing along `n` (shockwaves, thrust rings). */
export function ring(dimension, centre, n, radius, life, color) {
  quad(dimension, "bw:slash_ring", centre, n, radius, life, 0, color);
}
export function embers(dimension, loc, color) {
  try {
    const vars = new MolangVariableMap();
    vars.setColorRGBA("variable.color", { red: color[0], green: color[1], blue: color[2], alpha: 1 });
    dimension.spawnParticle("bw:ember", loc, vars);
  } catch { /* particle unavailable */ }
}
function colored(size, color) {
  const vars = new MolangVariableMap();
  vars.setFloat("variable.size", size);
  vars.setColorRGBA("variable.color", { red: color[0], green: color[1], blue: color[2], alpha: 1 });
  return vars;
}
/** A soft ball of light. */
export function glow(dimension, loc, size, life, color) {
  try {
    const vars = colored(size, color);
    vars.setFloat("variable.life", life);
    dimension.spawnParticle("bw:trail", loc, vars);
  } catch { /* particle unavailable */ }
}
/** The sigil shown over a stunned target's chest. */
export function mark(dimension, loc, size, life) {
  try {
    const vars = colored(size, [1, 0.12, 0.12]);
    vars.setFloat("variable.life", life);
    dimension.spawnParticle("bw:mark", loc, vars);
  } catch { /* particle unavailable */ }
}
/** One of the elemental sprites (bw:el_...): `size` in blocks, `life` in seconds where the particle uses it. */
export function sprite(dimension, id, loc, size = 1, life = 0.6) {
  if (id === "bw:el_drop" || id === "bw:el_bubble") return;                        // (no drops or bubbles are drawn any more, whatever still asks for them)
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", size); vars.setFloat("variable.life", life);
    dimension.spawnParticle(id, loc, vars);
  } catch { /* particle unavailable */ }
}
/** What each kind of the azure water's debris is drawn as (tools/azureart.py BITS). No drops, beads, bubbles or fine spray fly off it. */
const BITS = { crown: ["crown", 3, 1], fan: ["fan", 3, 1.25], dissolve: ["fan", 3, 1.35], breaker: ["fan", 3, 1.1], puff: ["puff", 4, 1.2], chunk: ["puff", 4, 1.4] };
/** A piece of the azure water torn off at `p`, thrown along `d` (blocks a second, for `life` seconds). */
export function waterBit(dimension, kind, p, d, size, speed, life) {
  const b = BITS[kind]; if (!b) return; const l = Math.hypot(d.x, d.y, d.z) || 1;
  try {
    const v = new MolangVariableMap();
    v.setFloat("variable.dx", d.x / l); v.setFloat("variable.dy", d.y / l); v.setFloat("variable.dz", d.z / l);
    v.setFloat("variable.speed", speed); v.setFloat("variable.size", size * b[2]); v.setFloat("variable.life", life);
    dimension.spawnParticle(`bw:azure_${b[0]}${Math.floor(Math.random() * b[1])}`, p, v);
  } catch { /* unloaded, or an older pack */ }
}
/** Lightning from `y1` down to the ground at `p` (tools/azureart.py bolt); `wide` its breadth. */
export function skyStroke(dimension, p, y1, wide = 1, life = 0.5) {
  const h = Math.max(4, y1 - p.y);
  try { const v = new MolangVariableMap(); v.setFloat("variable.size", h); v.setFloat("variable.wide", wide); v.setFloat("variable.life", life); dimension.spawnParticle("bw:sky_bolt" + Math.floor(Math.random() * 3), { x: p.x, y: p.y + h / 2, z: p.z }, v); } catch { /* particle unavailable */ }
}
/** Any of the sprites that lie along a direction (bw:el_surge, bw:el_lance, ...): `length` blocks long through `loc`, pointing along `dir`. */
export function directed(dimension, id, loc, dir, length, life = 0.4) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", length); vars.setFloat("variable.life", life);
    vars.setFloat("variable.dx", dir.x); vars.setFloat("variable.dy", dir.y); vars.setFloat("variable.dz", dir.z);
    dimension.spawnParticle(id, loc, vars);
  } catch { /* particle unavailable */ }
}
/** A tongue of fire (bw:el_lick) `length` blocks long through `loc`, streaming along `dir` (its head leads), for `life` seconds. */
export function lick(dimension, loc, dir, length, life = 0.35) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", length); vars.setFloat("variable.life", life);
    vars.setFloat("variable.dx", dir.x); vars.setFloat("variable.dy", dir.y); vars.setFloat("variable.dz", dir.z);
    dimension.spawnParticle("bw:el_lick", loc, vars);
  } catch { /* particle unavailable */ }
}
/** Crawling lightning (bw:el_wire): a wire of light `length` blocks long through `loc` along `dir`, crackling for `life` seconds. */
export function wire(dimension, loc, dir, length, life = 0.3) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", length); vars.setFloat("variable.life", life);
    vars.setFloat("variable.dx", dir.x); vars.setFloat("variable.dy", dir.y); vars.setFloat("variable.dz", dir.z);
    dimension.spawnParticle("bw:el_wire", loc, vars);
  } catch { /* particle unavailable */ }
}
/** Spiky burst of light. */
export function starburst(dimension, loc, size, color = [1, 1, 1]) {
  try { dimension.spawnParticle("bw:star", loc, colored(size, color)); } catch { /* particle unavailable */ }
}
/** A long thin line of light through `loc` along `dir`. */
export function streak(dimension, loc, dir, length, color = [1, 1, 1]) {
  try {
    const vars = colored(length, color);
    vars.setFloat("variable.dx", dir.x); vars.setFloat("variable.dy", dir.y); vars.setFloat("variable.dz", dir.z);
    dimension.spawnParticle("bw:streak", loc, vars);
  } catch { /* particle unavailable */ }
}
const rnd = (a, b) => a + Math.random() * (b - a);
/** Crossing light streaks, a star flash and sparks where two weapons meet. */
export function clash(dimension, loc, color = [1, 0.9, 0.7]) {
  starburst(dimension, loc, 2.2);
  starburst(dimension, loc, 1.3, color);
  const a = rnd(0.3, 1.2);
  for (const s of [1, -1]) streak(dimension, loc, { x: Math.cos(a) * s * rnd(0.6, 1), y: Math.sin(a), z: rnd(-0.5, 0.5) }, rnd(2.4, 3.6), color);
  fx(dimension, "bw:flash", loc);
  fx(dimension, "bw:spark", loc);
  fx(dimension, "bw:spark", loc);
}
