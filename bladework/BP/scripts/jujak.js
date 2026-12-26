// The Vermilion Bird (주작), the Ember Dagger's two arts: 염익난무 (sneaking twice), wings of fire that are the wielder's own, and strike when they do; and 염익낙화 (sneak + jump), the Bird itself, and the sun.

import { spawn3d, emberFire } from "./spectacle.js";
import { motes, grand, blaze as blast_ } from "./motes.js";
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, effect, starburst, streak, hurl, shake, plant, lift, knock } from "./util.js";
import { stun } from "./status.js";
import { action } from "./living.js";
import { UNSTOPPABLE } from "./config.js";
import { groundY, solidAt } from "./flow.js";

const rnd = (a, b) => a + Math.random() * (b - a);

const V = (x, y, z) => ({ x, y, z });
const add = (a, b, k = 1) => V(a.x + b.x * k, a.y + b.y * k, a.z + b.z * k);
const sub = (a, b) => V(a.x - b.x, a.y - b.y, a.z - b.z);
const norm = a => { const n = Math.hypot(a.x, a.y, a.z) || 1; return V(a.x / n, a.y / n, a.z / n); };
const UP = V(0, 1, 0), ZERO = V(0, 0, 0);

// ---- the fire in pieces (tools/firemotes.py): scraps of flame, scrolls of it, plumes that burn away, cinders, darts, bursts, smoke
const PIECE = { flame: "bw:jf_scrap", flake: "bw:jf_cinder", plume: "bw:jf_plume" };
const after_ = (n, fn) => system.runTimeout(fn, n);
const fire = (dim, how, p, o) => motes(dim, "jf", how, p, o), blaze = (dim, p, s, k) => blast_(dim, "jf", p, s, k);
/** Stands one of its models up (spawn3d), and as it burns away (from `t` s: tools/burnaway.py WHEN) lets the plumes and cinders it breaks into go: over `r` blocks round, up to `h`. */
function stand(dim, name, at, size, o, t, r, h, n = 14) {
  const e = spawn3d(dim, name, at, size, o);
  for (let i = 0; i < 3; i++) system.runTimeout(() => {
    const from = add(at, V(-r, 0.2, -r)), up = 1 - i * 0.25;
    flames(dim, from, V(2 * r, 0, 0), V(0, h * up, 2 * r), n, { kind: i === 1 ? "plume" : "flake", size: 0.2 + 0.02 * r, life: 1.1, v: V(0, 1.6, 0), j: 1.6, rise: 0.6 });
  }, Math.round(t * 20) + i * 4);
  return e;
}
/** A column of fire at `p` - or, where it would stand in the wielder's eyes, only flames leaping up. */
function spire(dim, p, size, o) {
  try { for (const w of dim.getPlayers({ location: p, maxDistance: 2.5 + 3 * size })) if (w) { motes(dim, "jf", "burst", p, { n: 10, r: 5 * size, size: 0.5, life: 0.9, lo: 0.75, up: 3 }); return; } } catch { /* unloaded */ }
  spawn3d(dim, "ember_spire", p, size, o);
}

/**
 * Flames over the segment o..o+a (or the quad o, a, b): n of them, about `size` blocks across, living `life` s once
 * they go, thrown off along v with a jitter j, rising by `rise`. Each holds still till d0 + da*r1 + db*r2 (s), r1 and r2
 * its place along a and b - so the quad can crumble from one edge to the other. kind "flake": cinders; "plume": burning plumes.
 */
export function flames(dim, o, a, b, n, { size = 0.12, life = 0.25, v = ZERO, j = 0.15, rise = 2, d0 = 0, da = 0, db = 0, kind = "flame" } = {}) {
  try {
    const m = new MolangVariableMap();
    m.setFloat("variable.n", Math.max(1, Math.round(n))); m.setFloat("variable.size", size * (kind === "flame" ? 1.7 : 1.9)); m.setFloat("variable.life", life);
    m.setFloat("variable.d0", d0); m.setFloat("variable.da", da); m.setFloat("variable.db", db);
    m.setFloat("variable.ax", a.x); m.setFloat("variable.ay", a.y); m.setFloat("variable.az", a.z);
    m.setFloat("variable.bx", b.x); m.setFloat("variable.by", b.y); m.setFloat("variable.bz", b.z);
    m.setFloat("variable.vx", v.x); m.setFloat("variable.vy", v.y); m.setFloat("variable.vz", v.z);
    m.setFloat("variable.j", j); m.setFloat("variable.rise", rise);
    dim.spawnParticle(PIECE[kind] ?? PIECE.flame, o, m);
  } catch { /* unloaded, or an older pack */ }
}

/**
 * A blow from an afterimage at `from` on `e`: the damage (the game swallows a second blow inside a foe's moment of
 * hurt - the wielder's own blow lands at the same instant - so then it is taken off its health straight), and the
 * blow felt: a hit-stop, a shove away, a burst of fire and the crack of it.
 */
function strike(help, e, from, amount) {
  if (!alive(e)) return;
  let ok = false;
  try { ok = !!help?.deal(e, amount); } catch { /* */ }
  if (!ok) {
    try {
      const h = e.getComponent("minecraft:health");
      if (h) { if (h.currentValue - amount <= 0) e.kill(); else h.setCurrentValue(h.currentValue - amount); }
    } catch { /* */ }
  }
  if (!alive(e)) return;
  const l = e.location, at = V(l.x, l.y + 1, l.z), d = norm(V(l.x - from.x || 0.01, 0, l.z - from.z)), dim = e.dimension;
  if (!UNSTOPPABLE.has(e.typeId)) {
    effect(e, "slowness", 3, 255);
    system.runTimeout(() => { if (alive(e)) hurl(e, d, 0.25, 0.08); }, 1);
  }
  try { e.dimension.spawnParticle("minecraft:critical_hit_emitter", at); } catch { /* */ }
  starburst(dim, at, 2.2, [1, 0.85, 0.5]); starburst(dim, at, 1.5, [1, 0.35, 0.05]);
  streak(dim, at, V(-d.z, rnd(-0.8, 0.8), d.x), 4.5, [1, 0.45, 0.1]); blaze(dim, at, 1.6, 0.4);
  flames(dim, add(at, V(-0.3, -0.3, -0.3)), V(0.6, 0, 0), V(0, 0.6, 0.6), 3, { size: 0.14, life: 0.35, v: add(d, UP, 0.8), j: 1.4, rise: 1 });
  sfx(e, "bw.hit", 1, 0.9 + Math.random() * 0.3); sfx(e, "bw.el_flame", 0.7, 1.4);
}

/**
 * The stream of fire a blink leaves along the way it went, from `a` to `b` (the Azure Dragon's twisted stream, burning:
 * tools/jujak.py): links of a flat band laid end to end, each turned a little further about its length so the band
 * twists round as it runs, rolling out from where they stood to where they arrive; each unfurls, then narrows away.
 */
export function stream(dim, a, b) {
  const dx = b.x - a.x, dz = b.z - a.z, len = Math.hypot(dx, dz);
  if (len < 0.5) return 0;
  const u = V(dx / len, 0, dz / len), n = Math.max(2, Math.ceil(len / 0.55)), step = len / n, yaw = Math.atan2(-dx, dz) * 180 / Math.PI;
  const at = s => V(a.x + u.x * s, a.y + (b.y - a.y) * s / len + 0.75 + 0.2 * Math.sin(s * 1.3), a.z + u.z * s);
  let made = 0;
  for (let i = 0; i < n; i++) {
    const s0 = i * step, s1 = s0 + step, p0 = at(s0), p1 = at(s1), mid = V((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, (p0.z + p1.z) / 2);
    const dy = p1.y - p0.y, phi = s0 / 4.5 * 360;                                   // (a twist every four and a half blocks)
    made++;
    system.runTimeout(() => {
      let seg = null;
      try {
        seg = dim.spawnEntity("bw:jujak_river", mid); seg.teleport(mid, { rotation: { x: 0, y: yaw } });
        seg.setProperty("bw:len", Math.min(8, Math.hypot(step, dy) * 1.12)); seg.setProperty("bw:pitch", Math.max(-80, Math.min(80, -Math.atan2(dy, step) * 180 / Math.PI)));
        seg.setProperty("bw:phase", phi % 360 - 90); seg.setProperty("bw:v", (s0 / 20) % 1); seg.setProperty("bw:wid", 0.35);
      } catch { seg = null; }
      if (!seg) return;
      for (let q = 2; q <= 22; q += 2) system.runTimeout(() => {                     // unfurling; and at the end it breaks up into flakes
        try { if (!alive(seg)) return; if (q === 22) { motes(dim, "jf", "burst", seg.location, { n: 5, r: 1.1, size: 0.3, life: 0.8, up: 2 }); seg.remove(); return; } seg.setProperty("bw:wid", Math.min(1, 0.35 + q * 0.16)); } catch { /* gone */ }
      }, q);
      if (i % 2 === 0) flames(dim, add(mid, V(-0.2, -0.2, -0.2)), V(0.4, 0, 0), V(0, 0.4, 0.4), 2, { size: 0.1, life: 0.4, v: V(0, 1.2, 0), j: 0.6, rise: 1.5 });
    }, Math.floor(i / 3));                                                            // (rolling out over a tick or two)
  }
  return made;
}

// ---------------------------------------------------------------- 염익난무 (the Dance of Burning Wings, v6.43): sneaking twice
/**
 * The wielder grows wings of fire (bw:fire_wings, tools/firewing3d.py), eleven blocks each, and for eight seconds every attack is a blow of them (moves.js CLASSES.ember.wings): the left, the right, both down from over the head, both shut on
 * what is ahead. No scene is made of it: they are free from the first moment to the last. Every blow that lands makes the wings hotter - red, gold, white - and with that quicker, greater, and harder; left idle they cool. At the end, or
 * when they sneak twice again, the wings go back as a falcon's, and they go through everything ahead of them; and there the wings are thrown open, and burn away.
 */
const DANCE = { last: 170, gold: 4, white: 10, cool: 40, dive: { go: 7, end: 17, gone: 36 } };      // (ticks; how many blows make them gold, and white)
const active = new Map();                               // (player id -> run)
/** Do the wings burn on this player? */
export const blazing = id => active.has(id);
const hot = r => r.heat >= DANCE.white ? 2 : r.heat >= DANCE.gold ? 1 : 0;
/** The next beat of the wings, and what it is worth now: { k (0..3), rate, power }; null when they have no wings, or are in the dive already. */
export function beatOf(id) { const r = active.get(id); return r && !r.dive ? { k: r.n % 4, rate: [1, 1.25, 1.55][hot(r)], power: [1, 1.15, 1.3][hot(r)] } : null; }
/** A beat is begun (`rate`: how quick): the model strikes with them. */
export function beatWings(player, rate = 1) {
  const r = active.get(player.id); if (!r || r.dive) return; const k = r.n++ % 4; r.idle = 0; ask(r, "beat", k + 1);
  sfx(player, "bw.swing_heavy", 1, [0.8, 0.86, 0.6, 0.68][k] + 0.08 * hot(r)); sfx(player, "bw.el_flame", 0.8, 0.8 + 0.12 * hot(r));
  after_(Math.max(1, Math.round(4 / rate)), () => {
    if (!alive(player) || active.get(player.id) !== r) return; const dim = player.dimension, y = player.getRotation().y * Math.PI / 180, f = V(-Math.sin(y), 0, Math.cos(y)), side = V(-f.z, 0, f.x), l = player.location, z = r.fit * (1 + 0.15 * hot(r)), n = 4 + 2 * hot(r);
    if (k < 2) { const s = k ? -1 : 1; for (const [q, u] of [[1.6, 4], [-1.6, 6]]) fire(dim, "burst", add(add(add(l, f, u * z), side, q * s * z), UP, 1.6), { n, r: 3.6 * z, size: 0.45, life: 0.6, lo: -0.3, up: 1.4 }); }
    else if (k === 2) { const c = add(l, f, 5.5 * z); c.y = groundY(dim, V(c.x, l.y + 2, c.z), 5); fire(dim, "ring", c, { n: 9, r0: 1, r1: 6 * z, size: 0.55, life: 0.55, h: 0.6 }); fire(dim, "burst", c, { n: n + 4, r: 5 * z, size: 0.55, life: 0.9, lo: 0.4, up: 3 }); shake(player, 0.7, 0.2); try { dim.playSound("bw.el_fireblast", c, { volume: 0.9, pitch: 0.7 }); } catch { /* */ } }
    else { const c = add(add(l, f, 6 * z), UP, 1.6); fire(dim, "burst", c, { n: n + 6, r: 6 * z, size: 0.55, life: 0.8, lo: -0.2, up: 2 }); starburst(dim, c, 4 + 2 * hot(r), [1, 0.8, 0.35]); shake(player, 0.9, 0.25); sfx(player, "bw.el_fireblast", 1, 0.85 + 0.1 * hot(r)); }
  });
}
/** A blow of the wings has landed: hotter. */
export function stoke(player) {
  const r = active.get(player.id); if (!r || r.dive) return; const was = hot(r); r.heat++; r.idle = 0; if (hot(r) === was) return;
  ask(r, "heat", hot(r)); sfx(player, "bw.el_fireblast", 1, 1 + 0.2 * hot(r)); sfx(player, "bw.el_roar", 0.6, 1.3 + 0.15 * hot(r)); const c = add(player.location, UP, 1.4); starburst(player.dimension, c, 5 + 2 * hot(r), hot(r) > 1 ? [1, 0.95, 0.75] : [1, 0.75, 0.3]); fire(player.dimension, "burst", c, { n: 20, r: 6, size: 0.5, life: 0.8, lo: 0, up: 3 }); shake(player, 0.5, 0.25);
}
const ask = (r, what, v) => { try { r.e?.setProperty("bw:" + what, v); } catch { /* gone */ } };
/** The wings go back, and the wielder through whatever is ahead: struck once each as they pass; at the end the wings are thrown open, and burn away. */
export function diveWings(player) {
  const r = active.get(player.id); if (!r || r.dive || r.age < 14) return false; const D = DANCE.dive, st = r.st, t0 = system.currentTick, y = player.getRotation().y * Math.PI / 180, f = V(-Math.sin(y), 0, Math.cos(y)), dim = player.dimension, on = fn => () => { if (alive(player) && player.dimension.id === dim.id) fn(); }, hit = new Set(), k = 1 + 0.12 * Math.min(12, r.heat);
  r.dive = true; r.left = D.gone; r.dir = player.getRotation().y; ask(r, "beat", 5); r.play?.("ember.stoop"); if (st) { st.cur = null; st.busyUntil = Math.max(st.busyUntil, t0 + D.end + 5); st.iframeUntil = Math.max(st.iframeUntil ?? 0, t0 + D.end + 8); }
  sfx(player, "bw.el_roar", 1, 1.35); sfx(player, "bw.el_burning", 1, 0.8);
  for (const q of [D.go, D.go + 3, D.go + 6]) after_(q, on(() => { knock(player, f, 2.3, 0.08); if (q === D.go) { sfx(player, "bw.swing_heavy", 1, 0.5); sfx(player, "bw.el_fireblast", 1, 0.7); shake(player, 0.7, 0.4); } }));
  for (let q = D.go; q <= D.end; q++) after_(q, on(() => {
    const l = player.location, c = add(l, UP, 1); flames(dim, add(c, V(-0.8, -0.8, -0.8)), V(1.6, 0, 0), V(0, 1.6, 1.6), 5, { size: 0.24, life: 0.6, v: V(-f.x * 3, 0.6, -f.z * 3), j: 1.2, rise: 1 }); if (q % 3 === 0) fire(dim, "burst", c, { n: 8, r: 4, size: 0.5, life: 0.7, lo: 0, up: 1.5 });
    for (const e of r.help.near(add(c, f, 1.5), 4.6).filter(alive).slice(0, 10)) if (!hit.has(e.id)) { hit.add(e.id); strike(r.help, e, l, Math.max(1, r.base * 2 * k)); }
  }));
  after_(D.end + 1, on(() => {
    const l = { ...player.location }, c = add(l, UP, 1.6), z = r.fit; ask(r, "beat", 6); shake(player, 1.4, 0.6); sfx(player, "bw.el_fireblast", 1, 0.45); sfx(player, "bw.el_roar", 0.8, 1.1); try { dim.playSound("random.explode", l, { volume: 0.9, pitch: 0.8 }); } catch { /* */ }
    for (const e of r.help.near(add(l, UP, 1), 8.5).filter(alive)) { strike(r.help, e, l, Math.max(1, r.base * 3 * k)); if (alive(e)) { try { e.setOnFire(4, true); } catch { /* */ } const q = sub(e.location, l), n = Math.hypot(q.x, q.z) || 1; if (!UNSTOPPABLE.has(e.typeId)) after_(1, () => { if (alive(e)) hurl(e, V(q.x / n, 0, q.z / n), 0.7, 0.5); }); } }
    starburst(dim, c, 12 * z, [1, 0.8, 0.35]); blaze(dim, c, 7 * z); grand(dim, "jf", l, 13 * z); fire(dim, "ring", l, { n: 24, r0: 1, r1: 12 * z, size: 0.7, life: 0.8, h: 1.2 }); fire(dim, "burst", c, { n: 34, r: 12 * z, size: 0.56, life: 1.2, lo: -0.1, up: 3 }); fire(dim, "fall", l, { n: 40, dur: 1.4, r: 10, h: 9, v: 2, size: 0.36, life: 2.4 });
  }));
  return true;
}
/**
 * The art begins. `help` is { deal(entity, amount), near(location, radius) } (attack.js); `play` (name) plays the wielder's body animation; `st`: their state. Returns how long it lasts (ticks).
 */
export function vermilion(player, help, base = 6, play = null, st = null) {
  const id = player.id, dim = player.dimension, held = () => { try { return player.getComponent("minecraft:equippable")?.getEquipment("Mainhand")?.typeId; } catch { return undefined; } };
  if (active.has(id)) return 0;
  let roof = 14; for (let y = 3; y <= 14; y++) if (solidAt(dim, add(player.location, UP, y))) { roof = y; break; }
  const r = { left: DANCE.last, age: 0, n: 0, heat: 0, idle: 0, beat: 0, help, base, play, st, e: null, fit: Math.max(0.5, Math.min(1, roof / 11)), lead: V(0, 0, 0), size: 0, item: held() }; active.set(id, r);
  const at = () => { const l = player.location; let v = ZERO; try { v = player.getVelocity(); } catch { /* */ } r.lead = V(r.lead.x + (v.x * 2.5 - r.lead.x) * 0.5, 0, r.lead.z + (v.z * 2.5 - r.lead.z) * 0.5); const n = Math.hypot(r.lead.x, r.lead.z), q = n > 1.6 ? 1.6 / n : 1; return V(l.x + r.lead.x * q, l.y, l.z + r.lead.z * q); };      // (others see it a moment late: it is put a little ahead of them)
  r.e = spawn3d(dim, "fire_wings", player.location, r.fit, { yaw: player.getRotation().y, keep: true, life: 15 }); effect(player, "speed", DANCE.last, 0);
  sfx(player, "bw.el_fireblast", 1, 0.75); sfx(player, "bw.el_roar", 0.9, 1.4); sfx(player, "bw.el_swish", 1, 0.6); shake(player, 0.8, 0.4);
  after_(4, () => { if (!alive(player)) return; const l = player.location, c = add(l, UP, 1.6); starburst(dim, c, 7, [1, 0.6, 0.2]); fire(dim, "burst", c, { n: 30, r: 9 * r.fit, size: 0.5, life: 0.9, lo: -0.1, up: 2 }); fire(dim, "ring", l, { n: 18, r0: 0.6, r1: 7, size: 0.55, life: 0.6, h: 0.6 }); for (const e of help.near(add(l, UP, 1), 6).filter(alive)) strike(help, e, l, Math.max(1, base * 0.6)); });
  const end = () => { active.delete(id); try { if (r.e?.isValid) r.e.remove(); } catch { /* gone */ } };
  const step = () => { try { if (beat() === false) { end(); return; } } catch (err) { end(); console.warn(`[bladework] vermilion: ${err}`); return; } system.runTimeout(step, 1); };      // (an error never leaves it burning for good)
  const beat = () => {
    r.age++; if (!alive(player) || player.dimension.id !== dim.id) return false;
    if (--r.left <= 0) { if (r.dive) return false; if (st && system.currentTick < st.stunUntil) r.left = 1; else if (!diveWings(player)) return false; }
    if (r.dive) { const g = DANCE.dive.gone - r.left - DANCE.dive.end - 5; if (g > 0) try { r.e?.setProperty("bw:burn", Math.min(1, 0.02 + g / (DANCE.dive.gone - DANCE.dive.end - 6))); } catch { /* gone */ } }
    else { if (r.age % 10 === 0 && held() !== r.item) return false; if (++r.idle > DANCE.cool && r.heat > 0 && r.idle % 6 === 0) { const w = hot(r); r.heat--; if (hot(r) !== w) ask(r, "heat", hot(r)); } }
    const want = r.fit * (1 + 0.15 * hot(r)), p = at(), y = r.dive ? r.dir : player.getRotation().y;
    try { if (r.e?.isValid) { r.e.teleport(p, { rotation: { x: 0, y } }); r.e.setProperty("bw:yaw", ((y % 360) + 360) % 360); if (Math.abs(want - r.size) > 0.01) { r.size += (want - r.size) * (r.size ? 0.3 : 1); r.e.setProperty("bw:size", r.size); } } } catch { /* unloaded */ }
    if (r.age % 6 === 0) flames(dim, add(player.location, V(-0.25, 0.1, -0.25)), V(0.5, 0, 0), V(0, 0.2, 0.5), 2, { size: 0.1, life: 0.4, v: V(0, 1, 0), j: 0.3 });
    if (r.age % 12 === 0 && !r.dive) fire(dim, "fall", player.location, { n: 5 + 3 * hot(r), dur: 0.6, r: 6, h: 5, size: 0.26 });
  };
  system.runTimeout(step, 1); return DANCE.last;
}

/**
 * 염익낙화 (Wings of Flame; the art modifier + jump, v6.29): the wielder springs into the air, and behind the foes the Vermilion Bird comes up out of the earth, looking at them, its wings wider than the field
 * (bw:ember_wings, tools/leap3d.py: one unbroken animation, this only keeps time with it). It beats its wings: a gale of fire, and its feathers come down like blades. It beats them again: the ground takes fire
 * under every foe, and throws them up. Then it rears, and shuts its wings on the field, and between them the wielder comes down head first; and all of it goes up. The sun that has come
 * down out of the sky behind the Bird meanwhile (bw:ember_dawn) bursts with it, and its fire is flung out, wheeling, into a galaxy over the field (bw:ember_galaxy).
 */
const WING = { up: 4, beat1: 21, beat2: 33, stoop: 43, land: 48 };          // (ticks: the Bird is called; and the rest as tools/leap3d.py has them, after that)
export function wings(player, st, help, base) {
  const dim = player.dimension, o = { ...player.location }, yaw = player.getRotation().y, r = yaw * Math.PI / 180, f = V(-Math.sin(r), 0, Math.cos(r)), side = V(-f.z, 0, f.x), t0 = system.currentTick, on = fn => () => { if (alive(player) && player.dimension.id === dim.id) fn(); };
  let room = 24; for (let k = 3; k <= 24; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 3.5, z: o.z + f.z * k })) { room = Math.max(6, k - 1); break; }
  let roof = 22; for (let y = 3; y <= 22; y++) if (solidAt(dim, { x: o.x, y: o.y + y, z: o.z }) || solidAt(dim, { x: o.x + f.x * Math.min(8, room / 2), y: o.y + y, z: o.z + f.z * Math.min(8, room / 2) })) { roof = y; break; }
  const fit = Math.max(0.35, Math.min(1, room / 24, roof / 19)); let far = 0, n = 0;
  for (const e of help.near(add(add(o, f, 8), UP, 1), 10)) { if (!alive(e)) continue; const q = sub(e.location, o), a = q.x * f.x + q.z * f.z; if (a > 0) { far += a; n++; } } far = Math.max(6, Math.min(11, n ? far / n : 9)) * Math.max(0.6, fit);
  const c = add(o, f, far); c.y = groundY(dim, { ...c, y: o.y + 1 }, 6); const R = 10 * Math.max(0.8, fit), foes = (q = R) => help.near(add(c, UP, 1.5), q).filter(alive), behind = add(c, f, 11 * fit), ground = p => V(p.x, groundY(dim, V(p.x, c.y + 2, p.z), 6), p.z);
  plant(player, WING.land + 8); lift(player, true); action(player, st, "ember.wings", t0); st.busyUntil = Math.max(st.busyUntil, t0 + WING.land + 6); st.iframeUntil = Math.max(st.iframeUntil ?? 0, t0 + WING.land + 10);
  effect(player, "resistance", 66, 3); effect(player, "slow_falling", WING.stoop, 0); knock(player, f, 0, roof < 9 ? 0.5 : 1.1);
  sfx(player, "bw.el_fireblast", 1, 0.8); sfx(player, "bw.el_swish", 1, 0.6); shake(player, 0.5, 0.3); grand(dim, "jf", o, 7); fire(dim, "vortex", o, { n: 34, dur: 1, r: 2.4, h: 8, w: 380, size: 0.45, life: 1, taper: 0.3 }); stand(dim, "ember_crown", o, 1.3, { yaw }, 1.1, 2.5, 4, 6);
  // it comes up
  after_(WING.up - 2, on(() => { fire(dim, "smoulder", behind, { n: 34, dur: 0.8, r: 9 * fit, size: 0.5, h: 3 }); shake(player, 0.6, 0.6); sfx(player, "bw.el_burning", 1, 0.5); }));
  after_(WING.up, on(() => {
    spawn3d(dim, "ember_wings", behind, 1.6 * fit, { yaw: yaw + 180, keep: true }); spawn3d(dim, "ember_dawn", behind, 5 * fit, { yaw: yaw + 180, keep: true });      // (and out of the sky, behind it, the sun)
    sfx(player, "bw.el_roar", 1, 1.25); sfx(player, "bw.el_fireblast", 1, 0.45); grand(dim, "jf", behind, 16 * fit); fire(dim, "burst", add(behind, UP, 3), { n: 34, r: 14 * fit, size: 0.6, life: 1.1, lo: 0.4, up: 3 });
    for (let k = 0; k < 6; k++) after_(1 + k, () => { const q = (k % 2 ? 1 : -1) * (4 + 3 * (k >> 1)) * fit; spawn3d(dim, "ember_spire", ground(add(behind, side, q)), (2.6 - 0.25 * k) * fit, { yaw: k * 50, keep: true }); });      // (columns of fire to either side of it)
    for (const e of foes(12)) if (!UNSTOPPABLE.has(e.typeId)) effect(e, "slowness", 60, 3);
  }));
  /** A gale off its wings, over the field and on past the wielder: `z` how great. */
  const gale = z => { shake(player, 0.9 * z, 0.5); sfx(player, "bw.el_fireblast", 1, 0.6); sfx(player, "bw.swing_heavy", 1, 0.34); for (let k = 0; k < 5; k++) after_(k * 2, on(() => { for (const q of [-7, 0, 7]) { const p = ground(add(add(behind, f, -(2 + 3.6 * k) * fit), side, q * fit)); fire(dim, "burst", p, { n: 9, r: 4.6 * z, size: 0.6, life: 0.8, lo: 0.4, up: 2 }); if (k % 2 === 0) fire(dim, "ring", p, { n: 9, r0: 0.6, r1: 4.5 * z, size: 0.55, life: 0.6, h: 1 }); } })); };
  // the first beat: its feathers
  after_(WING.beat1, on(() => {
    gale(1); const F = foes().slice(0, 8), M = Math.max(12, F.length + 5); for (const e of F) { strike(help, e, behind, Math.max(1, base)); const q = sub(c, e.location), l = Math.hypot(q.x, q.z); if (l > 2) after_(1, () => { if (alive(e)) hurl(e, V(q.x / l, 0, q.z / l), Math.min(0.9, 0.12 * l), 0.08); }); }
    for (let k = 0; k < M; k++) after_(1 + (k >> 1), on(() => {
      const e = F[k], a = k * 2.4 + 0.4, q = (2.5 + (k % 5) * 1.7) * Math.max(0.6, fit), at = e && alive(e) ? { ...e.location } : V(c.x + Math.cos(a) * q, c.y, c.z + Math.sin(a) * q); at.y = groundY(dim, V(at.x, at.y + 1, at.z), 6);
      spawn3d(dim, "ember_quill", at, 1 + 0.16 * (k % 3), { yaw: k * 77, keep: true }); if (k % 3 === 0) sfx(player, "bw.el_swish", 0.9, 0.9 + 0.04 * k); after_(3, on(() => { if (k % 2) fire(dim, "burst", at, { n: 7, r: 3, size: 0.5, life: 0.7, lo: 0.6, up: 3 }); if (e && alive(e)) { strike(help, e, at, Math.max(1, base * 0.6)); if (alive(e) && !UNSTOPPABLE.has(e.typeId)) try { stun(e, 8); } catch { /* gone */ } } }));
    }));
  }));
  // the second: the ground takes fire under them, and throws them up
  after_(WING.beat2, on(() => {
    gale(1.25); stand(dim, emberFire("vortex", player), c, 2.1 * fit, { yaw }, 1.2, 5, 9, 10); fire(dim, "vortex", c, { n: 60, dur: 1, r: 7 * fit, h: 14 * fit, w: 340, size: 0.7, life: 1.2, taper: 0.5 });
    foes().slice(0, 10).forEach((e, k) => { strike(help, e, c, Math.max(1, base * 1.5)); if (!alive(e)) return; try { e.setOnFire(6, true); } catch { /* */ } if (k < 6) spire(dim, { ...e.location }, 1.2, { yaw: k * 60 }); if (!UNSTOPPABLE.has(e.typeId)) after_(1, () => { if (alive(e)) { hurl(e, V(0, 0, 0), 0, 0.95); effect(e, "slow_falling", 10, 0); } }); });
  }));
  // its wings shut, and the wielder comes down between them
  after_(WING.stoop - 6, on(() => { sfx(player, "bw.el_roar", 1, 1.0); fire(dim, "ring", c, { n: 30, r0: 13 * fit, r1: 1.5, size: 0.7, life: 0.55, h: 1.6 }); starburst(dim, add(player.location, UP, 1), 5, [1, 0.8, 0.35]); }));
  after_(WING.stoop, () => { if (!alive(player)) { lift(player, false); return; } try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); const l = player.location, d = Math.max(0, (c.x - l.x) * f.x + (c.z - l.z) * f.z - 1.5); knock(player, f, Math.min(2.4, d * 0.27), -1.5); sfx(player, "bw.swing_heavy", 1, 0.6); });
  for (let k = 1; k < WING.land - WING.stoop; k++) after_(WING.stoop + k, on(() => { const l = player.location; flames(dim, add(l, V(-0.5, 0, -0.5)), V(1, 0, 0), V(0, 1.6, 1), 10, { size: 0.3, life: 0.7, v: V(-f.x * 3, 1.5, -f.z * 3), j: 1.4, rise: 1 }); fire(dim, "spark", l, { n: 6, sp: 9, size: 0.5, life: 0.6 }); }));
  after_(WING.land, on(() => {
    const mid = add(c, UP, 2.5 * fit); sfx(player, "bw.el_fireblast", 1, 0.42); sfx(player, "bw.el_shatter", 0.9, 0.45); try { dim.playSound("random.explode", c, { volume: 1, pitch: 0.6 }); } catch { /* */ } shake(player, 1.6, 0.9);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.8, blue: 0.45 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.3 } }); } catch { /* */ }
    for (const e of foes(R + 1)) { const q = sub(e.location, c), l = Math.hypot(q.x, q.z) || 1; strike(help, e, c, Math.max(1, base * (l < 5 ? 4.6 : 3.2))); if (!alive(e)) continue; try { e.setOnFire(6, true); } catch { /* */ } if (!UNSTOPPABLE.has(e.typeId)) after_(1, () => { if (alive(e)) hurl(e, V(q.x / l, 0, q.z / l), 0.8, 0.7); }); }
    starburst(dim, mid, 16 * fit, [1, 0.8, 0.35]); blaze(dim, mid, 10 * fit); grand(dim, "jf", c, 16 * fit); after_(5, () => grand(dim, "jf", c, 22 * fit)); spawn3d(dim, "ember_galaxy", behind, 5 * fit, { yaw: yaw + 180, keep: true }); stand(dim, "ember_bloom", c, 0.62 * fit, { yaw, keep: true }, 1.45, 6, 9, 16); after_(4, on(() => stand(dim, "ember_crown", c, 3.6 * fit, { yaw: yaw + 20 }, 1.1, 6, 8, 8)));
    for (let k = 0; k < 8; k++) after_(1 + (k >> 1), () => { const a = r + k * 0.785 + 0.39; spire(dim, ground(V(c.x + Math.cos(a) * 9.5 * fit, c.y, c.z + Math.sin(a) * 9.5 * fit)), (k % 2 ? 1.7 : 2.3) * fit, { yaw: k * 40 }); });
    fire(dim, "ring", c, { n: 28, r0: 1, r1: 14 * fit, size: 0.85, life: 0.85, h: 1.4 }); for (const q of [0, 5]) after_(1 + q, () => fire(dim, "burst", mid, { n: 34, r: (13 + q) * fit, size: 0.6, life: 1.3, lo: -0.3, up: 2 }));
    fire(dim, "fall", c, { n: 80, dur: 2.6, r: 14 * fit, h: 14 * fit, v: 2, size: 0.46, life: 3.2 });      // (its plumes come down like petals)
  }));
  for (const k of [18, 36, 54, 72]) after_(WING.land + k, on(() => fire(dim, "fall", c, { n: 40, dur: 0.9, r: 13 * fit, h: 15 * fit, v: 2.2, size: 0.36, life: 2.8 })));      // (under the galaxy, embers go on falling)
  for (const k of [12, 24, 36, 48, 60, 72]) after_(WING.land + k, on(() => { fire(dim, "smoulder", c, { n: 26, dur: 0.6, r: 8 * fit, size: 0.36, h: 2.4 }); for (const e of foes(8)) strike(help, e, c, Math.max(1, base * 0.2)); }));      // (and the ground burns on)
}
