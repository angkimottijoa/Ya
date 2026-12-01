import { system, MolangVariableMap } from "@minecraft/server";

export const now = () => system.currentTick;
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
 * A blade stroke: thick arc of light in the plane of the cut (normal `n`), with a razor rim, a halo and a
 * slower after-image in a second colour, all turning about the centre with the blade.
 */
export function slashArc(dimension, centre, n, radius, life, rate, theme) {
  quad(dimension, "bw:slash_glow", centre, n, radius * 1.15, life * 1.25, rate * 0.9, theme.main);
  quad(dimension, "bw:slash_body", centre, n, radius * 0.9, life * 1.7, rate * 0.55, theme.deep, -28);   // dark after-image trails behind
  quad(dimension, "bw:slash_body", centre, n, radius * 1.06, life * 1.3, rate * 0.8, theme.alt, -12);   // second colour, a step behind
  quad(dimension, "bw:slash_body", centre, n, radius, life, rate, theme.main);
  quad(dimension, "bw:slash_hi", centre, n, radius, life * 0.9, rate, [1, 1, 1]);                       // white-hot wisps
  quad(dimension, "bw:slash_rim", centre, n, radius * 1.12, life * 0.75, rate * 1.15, [1, 1, 1]);       // thin outer line, running ahead
  quad(dimension, "bw:slash_rim", centre, n, radius * 1.25, life * 1.1, rate * 0.7, theme.alt, -40);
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
