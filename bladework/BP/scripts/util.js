import { world, system, MolangVariableMap, InputPermissionCategory } from "@minecraft/server";
import { motes } from "./motes.js";

/**
 * Lag: mobs of one kind near any player. The engine is asked (one query per player) only every `every` ticks; in between
 * the mobs found last time are reused (the dead dropped). Returns Map id -> { mob, player, d } (d: flat distance to the
 * nearest player at the last scan).
 */
const FOUND = new Map(), HERE = new Map(), TYPES = new Map();       // HERE: key -> the mobs of that kind in the loaded world; TYPES: key -> their types
let lookAt = 0;
/** Lag: who of these stand in the loaded world is known from their coming (entitySpawn, entityLoad); the game is asked again only now and then, in case one was missed. */
function here(key, t) {
  let h = HERE.get(key); if (h && t < h.next) return h.map;
  const map = h?.map ?? new Map(); HERE.set(key, h = { map, next: t + 400 + (lookAt = (lookAt + 37) % 150) });
  const dims = new Map(); for (const p of world.getAllPlayers()) try { dims.set(p.dimension.id, p.dimension); } catch { /* leaving */ }
  for (const d of dims.values()) for (const type of TYPES.get(key) ?? []) try { for (const e of d.getEntities({ type })) map.set(e.id, e); } catch { /* unloaded */ }
  return map;
}
export function foundNear(key, t, every, range) {
  let f = FOUND.get(key);
  if (f && t - f.t < every) { if (f.map.size) for (const [id, v] of f.map) if (!alive(v.mob)) f.map.delete(id); return f.map; }
  const map = new Map(), known = here(key, t);
  if (known.size) {
    const ps = []; for (const player of world.getAllPlayers()) try { ps.push([player, player.dimension.id, player.location]); } catch { /* leaving */ }
    for (const [id, mob] of known) {
      if (!alive(mob)) { known.delete(id); continue; }
      const l = mob.location, dim = mob.dimension.id; let best = null, bd = Infinity;
      for (const [player, pd, q] of ps) { if (pd !== dim || Math.hypot(q.x - l.x, q.y - l.y, q.z - l.z) > range) continue; const d = Math.hypot(q.x - l.x, q.z - l.z); if (d < bd) { bd = d; best = player; } }
      if (best) map.set(id, { mob, player: best, d: bd });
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
export function rescanOn(key, ...types) { TYPES.set(key, types); for (const t of types) KIND_OF.set(t, key); }
const came = ev => { try { const e = ev.entity, k = KIND_OF.get(e?.typeId); if (!k) return; FOUND.delete(k); const h = HERE.get(k); if (h) h.map.set(e.id, e); } catch { /* gone */ } };
world.afterEvents.entitySpawn?.subscribe(came); world.afterEvents.entityLoad?.subscribe(came);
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
/** Townsfolk, merchants, quest givers, dummies, chests: struck or not, they stay where they stand (an impulse would carry them off in spite of their own resistance). */
const ROOTED = new Map([["minecraft:player", false]]);
export function rooted(e) {
  let id; try { id = e.typeId; } catch { return false; }
  let r = ROOTED.get(id); if (r !== undefined) return r;
  r = /^minecraft:(npc|villager(_v2)?|wandering_trader|armor_stand)$/.test(id);
  if (!r) try { const f = e.getComponent("minecraft:type_family"); r = !!f && ["npc", "villager", "wandering_trader", "inanimate"].some(k => f.hasTypeFamily(k)); } catch { return false; }
  ROOTED.set(id, r); return r;
}
/** Takes back what push the game itself gave one of them with the blow. */
export function settle(e) { if (rooted(e)) for (const t of [1, 2]) after(t, () => { try { if (e.isValid) e.clearVelocity(); } catch { /* gone */ } }); }
export function knock(entity, dir, force, up = 0) {
  if (rooted(entity)) return;
  try { entity.applyKnockback({ x: dir.x * force, z: dir.z * force }, up); }
  catch {
    try { entity.applyKnockback(dir.x, dir.z, force, up); } catch { /* immune to knockback */ }
  }
}
/** Throws a target: mobs take a direct impulse (their own hurt-knockback cannot overwrite it), players a knockback. */
export function hurl(entity, dir, force, up = 0) {
  if (rooted(entity)) return;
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
/** Lag: a player's component, fetched anew twice a second (whoever finds that the one kept no longer answers says so: unkeep). */
const KEPT = new Map();
export function kept(player, name) {
  const t = system.currentTick, key = player.id + name, k = KEPT.get(key);
  if (k && t - k.t < 10 && t >= k.t) return k.c;
  let c; try { c = player.getComponent(name); } catch { return undefined; }
  if (KEPT.size > 200) KEPT.clear();
  if (c) KEPT.set(key, { t, c }); return c;
}
export const unkeep = (player, name) => KEPT.delete(player.id + name);
export const after = (ticks, fn) => system.runTimeout(fn, Math.max(1, ticks));

/**
 * How fast an entity is really going (blocks a tick, level): what the game says, or how far it has come since the last tick (a dash
 * a player is thrown into shows there first). main.js calls paceTick every tick.
 */
const PACE = new Map();
export function paceTick(e) { const l = e.location, w = PACE.get(e.id); PACE.set(e.id, { x: l.x, z: l.z, dx: w ? l.x - w.x : 0, dz: w ? l.z - w.z : 0 }); }
export const paceDrop = id => PACE.delete(id);
export function pace(e) {
  let v = { x: 0, y: 0, z: 0 }; try { const q = e.getVelocity(); v = { x: q.x, y: 0, z: q.z }; } catch { /* */ }
  const w = PACE.get(e.id); if (w && Math.hypot(w.dx, w.dz) > Math.hypot(v.x, v.z)) v = { x: w.dx, y: 0, z: w.dz };
  const s = Math.hypot(v.x, v.z); if (s < 0.12) return { x: 0, y: 0, z: 0 }; const k = Math.min(1, 1.6 / s); return { x: v.x * k, y: 0, z: v.z * k };   // (standing, creeping: nothing; a teleport is no pace)
}
/** What an edge drawn at speed must do to stay with the blade: `lead`, how far on it is put (the player's own screen is a few ticks ahead of the server), and `v`, `drag`: it runs on with them and slows as they do. */
const LEAD = 3.2, DRAG = 5;
export const carry = e => { const p = pace(e); return { lead: { x: p.x * LEAD, y: 0, z: p.z * LEAD }, v: { x: p.x * 20, y: 0, z: p.z * 20 }, drag: DRAG }; };
let riding = null;
/** Every stroke drawn within `fn` runs on with `e`. */
export function withPace(e, fn) { const was = riding; riding = carry(e); try { return fn(riding.lead); } finally { riding = was; } }

function quad(dimension, id, loc, n, size, life, rate, color, rot = 0) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", size); vars.setFloat("variable.life", life);
    vars.setFloat("variable.rot", rot); vars.setFloat("variable.rate", rate);
    const r = riding?.v, sp = r ? Math.hypot(r.x, r.z) : 0; vars.setFloat("variable.vx", sp ? r.x / sp : 0); vars.setFloat("variable.vz", sp ? r.z / sp : 0); vars.setFloat("variable.ride", sp);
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
export function elementStroke(dimension, el, centre, n, radius, life, rate, rot = 0, kind = "cut") {
  const id = "bw:el_stroke_" + el;
  if (kind === "wall") { quad(dimension, "bw:el_stroke_azure_wall", centre, n, radius, life, 0, [1, 1, 1], rot); return; }   // the flood's wave, standing upright facing out
  if (kind === "flood") { wash(dimension, centre, radius, life); return; }                                         // the flood spreading over the ground
  if (el === "azure" || el === "tide") {             // the Azure Dragon's cut (the Tide Spear's water is drawn the same way, without the lightning): water breaking like a wave (of three kinds), with the Storm Blade's lightning riding it
    const pic = (kind === "cut" ? "bw:el_stroke_azure" : "bw:el_stroke_azure_" + kind), k = kind === "great" ? 1.30 : kind === "mosaic" ? 1.16 : 1;
    {
      quad(dimension, pic, centre, n, radius * 1.10 * k, life * 1.45, rate * 0.7, [0.75, 0.88, 1], rot - 16);
      quad(dimension, pic, centre, n, radius * 1.26 * k, life * 1.25, rate, [1, 1, 1], rot);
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
const BITS = { crown: ["hook", 4, 0.8], fan: ["thread", 4, 1.5], dissolve: ["thread", 4, 1.5], breaker: ["thread", 4, 1.4], puff: ["puff", 4, 1.2], chunk: ["puff", 4, 1.4],
  scatter: ["hook", 4, 0.62], beads: ["thread", 4, 1.35], thread: ["thread", 4, 1.35], hook: ["hook", 4, 0.8] };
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
/**
 * Holds the wielder where they stand for `ticks`: a great art is called with both feet on the ground, not floating about it. They may look
 * round, not walk or jump, and are drawn down if they were in the air. Always given back: when the time is up, and when they next spawn.
 */
const planted = new Map();
const feet = (player, on) => { for (const c of ["Movement", "Jump"]) try { player.inputPermissions.setPermissionCategory(InputPermissionCategory[c], on); } catch { /* an older game */ } };
const aloft = new Set();                                 // (planted, but let up off the ground: held to their spot, not pulled down)
export function lift(player, on) { if (on) aloft.add(player.id); else aloft.delete(player.id); }
export function plant(player, ticks) {
  const till = now() + ticks; if ((planted.get(player.id) ?? 0) >= till) return; const fresh = !planted.has(player.id); planted.set(player.id, till);
  if (!fresh) return; feet(player, false);
  const hold = () => {
    if (!planted.has(player.id)) return;
    if (!alive(player) || now() >= planted.get(player.id)) { unplant(player); return; }
    let down = true; try { down = player.isOnGround; } catch { /* */ } if (!down && !aloft.has(player.id)) knock(player, { x: 0, z: 0 }, 0, -0.55);
    after(2, hold);
  };
  hold();
}
export function unplant(player) { planted.delete(player.id); aloft.delete(player.id); feet(player, true); }
/** One of the painted pictures lying in the plane with normal `n` (the stroke particles' ways: turning at `rate`, riding with whoever withPace says). */
export const lay = (dimension, id, at, n, size, life, rate = 0, rot = 0, tint = 1) => quad(dimension, id, at, n, size, life, rate, [tint, tint, tint], rot);
/** A wave running out over the ground from `c` to `R` blocks off and breaking there: foam in two lines, the hinder one slower, and spray going up where they break. */
export function wash(dimension, c, R, life = 0.9) {
  const g = { x: c.x, y: c.y, z: c.z }, size = Math.min(0.55, 0.22 + 0.055 * R);
  motes(dimension, "jw", "ring", g, { n: Math.round(8 + 3.2 * R), r0: R * 0.2, r1: R, size, life: life * 0.9, h: 0.15 + 0.05 * R }); motes(dimension, "jw", "ring", g, { n: Math.round(5 + 2 * R), r0: 0.2, r1: R * 0.62, size: size * 0.9, life: life * 1.1, h: 0.2 });
  after(Math.round(life * 9), () => motes(dimension, "jw", "smoulder", g, { n: Math.round(4 + 2 * R), dur: 0.35, r: R, h: 0.5 + 0.12 * R, size: size * 0.8, life: 0.6 }));
}
/** The sea breaking out of the ground at `g`, `R` blocks wide (tools/azureart.py): the flood running out over it, water thrown up round a ring - the greatest in the middle - and what flies off it. */
export function seaBurst(dimension, g, R) {
  const big = R >= 4, n = big ? 10 : 6, a0 = Math.random() * 6.283;
  wash(dimension, g, R * 1.2, big ? 1.1 : 0.8);
  motes(dimension, "jw", "burst", { x: g.x, y: g.y + 0.3, z: g.z }, { n: Math.round(8 + 2.4 * R), r: R * 0.9, size: 0.26 + 0.05 * R, life: 0.9, up: -3, lo: 0.25 }); motes(dimension, "jw", "smoke", g, { n: big ? 5 : 2, r: R * 0.4, h: R * 0.35, size: 0.4 + 0.09 * R, life: 1 });
  for (let i = 0; i < n; i++) { const a = a0 + i * 6.283 / n, d = { x: Math.cos(a), y: 1.1 + 0.8 * Math.random(), z: Math.sin(a) }; after(i % 3, () => waterBit(dimension, ["thread", "fan"][i % 2], { x: g.x + d.x * R * 0.35, y: g.y + 0.5, z: g.z + d.z * R * 0.35 }, d, (0.9 + Math.random() * 0.4) * (big ? 1.7 : 1), 3 + R * 0.7, 0.7)); }
}
/** The sea leaping up at `g`, `h` blocks high: threads and claws of it thrown straight up, and coming down again. */
export function seaLeap(dimension, g, h) {
  motes(dimension, "jw", "burst", { x: g.x, y: g.y + 0.2, z: g.z }, { n: Math.round(6 + 2 * h), r: h, size: 0.24 + 0.07 * h, life: 0.9, up: -h * 1.6, lo: 0.75 });
  for (let i = 0; i < 4; i++) { const a = i * 1.571 + Math.random(), d = { x: Math.cos(a) * 0.3, y: 1, z: Math.sin(a) * 0.3 }; waterBit(dimension, i % 2 ? "fan" : "thread", { x: g.x + d.x, y: g.y + 0.5, z: g.z + d.z }, d, 0.35 * h, 1.7 * h, 0.6); }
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

/**
 * Hands the view back after a showpiece camera: to the third person the player chose in the Codex, never through first person on the way.
 * (camera.clear() is the game's own view, which is first person for most: clearing first and choosing again a moment later showed as a flip.)
 */
export function homeView(player, st) {
  st.camOn = false; st.dynOn = false;
  if (!alive(player)) return;
  try {
    if (st.mode && st.cam === 2) { player.camera.setCamera("bw:orbit"); st.dynOn = true; st.dynPreset = st.dynWant = "bw:orbit"; return; }
    if (st.mode && st.cam === 1) { player.camera.setCamera("minecraft:third_person"); st.camOn = true; return; }
  } catch { /* the preset is not there: the game's own view */ }
  try { player.camera.clear(); } catch { /* camera API unavailable */ }
}
