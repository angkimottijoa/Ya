// The Azure Dragon's three arts (v6.31), made anew from nothing; what they call up: tools/anew3d.py, and the Dragon's own flight (tools/flightmove.py).
//   해일참 (azureTide; sneak + attack)     the sea, on the point of the spear: swept across to the right, back to the left, and then let go: it runs out round the whole field and falls in on it
//   유룡   (azureFlow; sneak twice)        the flowing dragon: they go down low, and out of the point of the spear water runs, round behind them and over their head, and is a dragon. It goes with them: one charge, they at its jaw all the way, straight on and through them, and a river winds about its way, bend after bend, and closes on
//                                          them in a whirl; it goes up, over, and comes down on them from above, and lightning runs the length of it. Sneaking again meanwhile: away once more, where they look, and it greater (tools/waterdragon3d.py)
//   천해   (azureDescent; sneak + jump)     the sea in the sky: the spear is thrown up, a bolt of lightning, and where it goes in the sky is sea. The dragon swims in it: out of it and across the field, lightning before it, and up into it again;
//                                          not a sound; and it breaks through over them and comes straight down, they with it, into the midst, and all the sea after it. Then it rains, and their spear's lightning leaps from one to the next
import { world } from "@minecraft/server";
import { action } from "./living.js";
import { stormCloud, cloudFlash } from "./descent.js";
import { add, sub, groundY, solidAt } from "./flow.js";
import { UNSTOPPABLE } from "./config.js";
import { homeView, alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, elementStroke, wire, starburst, seaBurst, plant, lift } from "./util.js";
import { motes, blaze, grand } from "./motes.js";
import { colossus, spawn3d, yawOf, Flight } from "./spectacle.js";
import { FLOW } from "./flowpath.js";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2, UP = { x: 0, y: 1, z: 0 };
const play = (dim, id, at, volume, pitch) => { try { dim.playSound(id, at, { volume, pitch }); } catch { /* */ } };
const flash = (player, r, g, b, out = 0.3) => { try { player.camera.fade({ fadeColor: { red: r, green: g, blue: b }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: out } }); } catch { /* */ } };
/** How far on it is open before them (blocks, at most `most`), as wide as a body; and how high over `p`. */
const room = (dim, o, f, most) => { for (let k = 1; k <= most; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 1.5, z: o.z + f.z * k }) && solidAt(dim, { x: o.x + f.x * k, y: o.y + 3.2, z: o.z + f.z * k })) return Math.max(2, k - 1); return most; };
const roof = (dim, p, most) => { for (let y = 3; y < most; y++) if (solidAt(dim, { x: p.x, y: p.y + y, z: p.z })) return Math.max(3, y - 1); return most; };
const level = v => { const n = Math.hypot(v.x, v.z) || 1; return { x: v.x / n, y: 0, z: v.z / n }; };
const steady = (st, player, ticks) => { st.busyUntil = Math.max(st.busyUntil, now() + ticks); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + ticks + 4); effect(player, "resistance", ticks + 20, 3); };

/** A bolt out of the sky onto `g`, in the round, `z` times eleven blocks high. */
function storm(dim, g, z, near = []) {
  colossus(dim, "storm_bolt", g, z, { x: Math.cos(g.x * 7), z: Math.sin(g.x * 7) }, 11); starburst(dim, { x: g.x, y: g.y + 1, z: g.z }, 4.5 * z, [0.85, 0.95, 1]); motes(dim, "jw", "spark", { x: g.x, y: g.y + 0.6, z: g.z }, { n: 14, sp: 15, size: 0.55, life: 0.6, lo: 0.1 });
  for (let q = 0; q < 4; q++) { const a = q * TAU / 4 + rnd(0, 0.9); wire(dim, { x: g.x + Math.cos(a) * 1.4 * z, y: g.y + 0.3, z: g.z + Math.sin(a) * 1.4 * z }, { x: Math.cos(a), y: 0.1, z: Math.sin(a) }, rnd(3, 5) * z, 0.35); }
  play(dim, "ambient.weather.lightning.impact", g, 1.2, rnd(0.75, 1)); play(dim, "bw.el_zap", g, 1, 0.65); for (const [e, hit] of near) hit(e);
}

// ---------------------------------------------------------------- 해일참
export const TIDE = { right: 4, left: 14, go: 26, round: 38, fall: 46, free: 38 };      // (ticks: the first stroke; the second; the breaker is let go; is round behind them; is down; the wielder is free. tools/anims.py azure.tide)
export function azureTide(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id; steady(st, player, TIDE.free); sfx(player, "bw.el_wave", 1, 0.9); sfx(player, "bw.draw", 0.9, 0.8);
  const look = () => level(facing(player)), at = k => { const l = player.location, f = look(); return { x: l.x + f.x * k, y: l.y, z: l.z + f.z * k }; };
  /** One stroke: whoever stands before them, or beside, within `R`, goes with the water. `s`: 1 to their right, -1 to their left. */
  const sweep = (model, s, size, R, dmg) => {
    if (!live()) return; const f = look(), r = rightOf(f), l = { ...player.location }, fit = Math.min(1, room(dim, l, f, 9) / 8, roof(dim, l, 8) / 6), g = { ...l, y: groundY(dim, { ...l, y: l.y + 1 }, 4) };
    knock(player, f, 0.6, 0.02); spawn3d(dim, model, g, size * Math.max(0.5, fit), { yaw: yawOf(f), keep: true }); elementStroke(dim, "azure", { x: l.x, y: l.y + 1.3, z: l.z }, { x: r.x * 0.16 * s, y: 1, z: r.z * 0.16 * s }, R * 0.62, 0.42, -s * 420, 0, "great");
    sfx(player, "bw.el_wave", 1, s > 0 ? 0.75 : 0.65); sfx(player, "bw.swing_heavy", 1, 0.8); shake(player, 0.45, 0.3);
    for (const q of [0, 1, 2, 3, 4]) after(q, () => {                      // (the water reaches one side first and the other last)
      if (!live()) return; const a = Math.atan2(f.z, f.x) + s * (-1.35 + 0.62 * q), c = { x: l.x + Math.cos(a) * R * 0.62, y: l.y + 0.6, z: l.z + Math.sin(a) * R * 0.62 }; motes(dim, "jw", "burst", c, { n: 9, r: 3, size: 0.45, life: 0.7, lo: 0.2, up: -4 });
      for (const e of h.near(c, R * 0.52)) { if (!alive(e) || done.has(e.id)) continue; done.add(e.id); h.deal(e, dmg); effect(e, "slowness", 50, 1); after(1, () => { if (alive(e)) hurl(e, level({ x: r.x * s + f.x * 0.5, z: r.z * s + f.z * 0.5 }), 0.75, 0.22); }); }
    }); const done = new Set();
  };
  after(TIDE.right - 1, () => sweep("azure_sweep", 1, 4.0, 8, base * 1.1)); after(TIDE.left - 1, () => sweep("azure_sweep_l", -1, 4.9, 9.5, base * 1.4));
  // and let go: round behind them, and in
  after(TIDE.go - 1, () => {
    if (!live()) return; const f = look(), r = rightOf(f), l = { ...player.location }, far = room(dim, l, f, 17), fit = Math.max(0.4, Math.min(1, far / 16, roof(dim, add(l, f, Math.min(far, 9)), 10) / 8)), size = 5 * fit, k = size / 16, g = { ...l, y: groundY(dim, { ...l, y: l.y + 1 }, 4) }, c = { x: l.x + f.x * 29 * k, y: 0, z: l.z + f.z * 29 * k }; c.y = groundY(dim, { ...c, y: l.y + 2 }, 8);
    spawn3d(dim, "azure_surge", g, size, { yaw: yawOf(f), keep: true }); sfx(player, "bw.el_geyser", 1, 0.5); sfx(player, "bw.el_wave", 1, 0.45); shake(player, 0.6, 1);
    const seen = new Set(), way = [[-13, -3], [-24, 11], [-27, 29], [-17, 46], [1, 52], [18, 46], [26, 32], [23, 18]].map(([x, z]) => ({ x: l.x + (r.x * x + f.x * z) * k, y: c.y, z: l.z + (r.z * x + f.z * z) * k }));      // (as in tools/anew3d.py azure_surge)
    way.forEach((p, i) => after(1 + Math.round(1.6 * i), () => { if (!live()) return; motes(dim, "jw", "burst", p, { n: 12, r: 3.6, size: 0.5, life: 0.9, lo: 0.4, up: -5 }); if (i % 3 === 0) sfx(player, "bw.el_splash", 0.7, 0.5 + 0.05 * i); for (const e of h.near({ ...p, y: p.y + 1 }, 4.6 * fit)) { if (!alive(e) || seen.has(e.id)) continue; seen.add(e.id); h.deal(e, base * 0.6); } }));
    for (let q = 4; q < TIDE.fall - TIDE.go; q += 3) after(q, () => { if (live()) for (const e of h.near({ ...c, y: c.y + 1 }, 9.5 * fit)) { const d = sub(c, e.location), n = Math.hypot(d.x, d.z); if (alive(e) && n > 1.4) hurl(e, { x: d.x / n, z: d.z / n }, Math.min(0.8, 0.14 + 0.09 * n), 0.03); effect(e, "slowness", 30, 2); } });      // (it drives them together)
    after(TIDE.fall - TIDE.go, () => {
      if (!live()) return; sfx(player, "bw.el_splash", 1, 0.35); sfx(player, "bw.el_geyser", 1, 0.55); play(dim, "ambient.weather.thunder", c, 1, 0.7); shake(player, 1.1, 0.6);
      for (const e of h.near({ ...c, y: c.y + 1 }, 10 * fit)) { if (!alive(e)) continue; const d = sub(e.location, c), n = Math.hypot(d.x, d.z) || 1; h.deal(e, base * 3.2); effect(e, "slowness", 60, 2); after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.35, 0.72); }); }
      seaBurst(dim, c, 5.5 * fit); grand(dim, "jw", c, 11 * fit); blaze(dim, "jw", { ...c, y: c.y + 1 }, 4 * fit); motes(dim, "jw", "burst", c, { n: 34, r: 8, size: 0.58, life: 1.3, lo: 0.6, up: -7 }); storm(dim, c, 1.1 * fit); motes(dim, "jw", "fall", c, { n: 34, dur: 1.2, r: 9 * fit, h: 8 * fit, v: 1.8, size: 0.36, life: 2.2 });
    });
  });
}

// ---------------------------------------------------------------- 유룡
export const RUSH = { away: 12, there: 29, bends: [18, 23, 28, 35], ask: 13, up: 38, bolt: 47, tear: 51, free: 55 };      // (ticks: they are away; through them; the bends of the river, as it goes over them; from when they may ask for another rush; it goes up; the lightning; it comes apart. tools/waterdragon3d.py flow, tools/anims.py azure.flow)
export const AGAIN = { away: 2, there: 8, up: 11, bolt: 21, tear: 26, free: 30 };
const dusk = (p, on) => { try { p.runCommand(on ? "fog @s push bw:flow_dusk bw_flow" : "fog @s remove bw_flow"); } catch { /* */ } };
world.afterEvents.playerSpawn.subscribe(ev => dusk(ev.player, false));
export function azureFlow(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, o = { ...player.location }, f = level(facing(player)); o.y = groundY(dim, { ...o, y: o.y + 1 }, 4); const caught = new Set(); let gone = false, more = false;
  const step = (q, fn) => after(q, () => { if (gone) return; if (live()) fn(); else { gone = true; dusk(player, false); lift(player, false); } });
  // one act of it: set down where it begins, `f` the way it goes. at(right, ahead, up): a place in it
  const act = (name, river, from, f, far) => {
    const r = { ...rightOf(f), y: 0 }, way = room(dim, from, f, far + 3), fit = Math.max(0.42, Math.min(1, way / (far + 3), roof(dim, add(from, f, Math.min(way, far)), 13) / 11)), at = (a, b, y = 0) => ({ x: from.x + (r.x * a + f.x * b) * fit, y: from.y + y * fit, z: from.z + (r.z * a + f.z * b) * fit }), D = FLOW[name], P = (A, k) => at(A[k * 3], A[k * 3 + 2], A[k * 3 + 1]), n = D.head.length / 3;
    const e = spawn3d(dim, name, from, 2 * fit, { yaw: yawOf(f), life: D.life, keep: true }), w = spawn3d(dim, river, from, 2 * fit, { yaw: yawOf(f), life: D.life, keep: true }), c = at(0, far); c.y = groundY(dim, { ...c, y: from.y + 2 }, 8);
    return { fit, at, D, e, w, c, f, head: k => P(D.head, Math.max(0, Math.min(n - 1, k))), body: () => Array.from({ length: D.body.length / 3 }, (_, k) => P(D.body, k)) };
  };
  const goes = (a, from, till, keys) => {      // (beside it, not in it: the eye that follows them is not to be in the water)
    for (let q = from; q < till; q++) step(q, () => {      // (they go where the act has them go: each tick by as much as is wanting)
    const u = q + 1; let k = 0; while (k < keys.length - 2 && keys[k + 1][0] < u) k++; const [t0, x0, z0] = keys[k], [t1, x1, z1] = keys[k + 1], w = Math.max(0, Math.min(1, (u - t0) / (t1 - t0))), to = a.at(x0 + (x1 - x0) * w, z0 + (z1 - z0) * w), l = player.location, d = { x: to.x - l.x, z: to.z - l.z }, m = Math.hypot(d.x, d.z); if (m > 0.05) knock(player, { x: d.x / m, z: d.z / m }, Math.min(2.8, m), -0.08);
  }); };
  const keep = (a, q0, q1) => { for (let q = q0; q < q1; q += 2) step(q, () => { for (const e of caught) if (alive(e) && !UNSTOPPABLE.has(e.typeId)) { const d = sub(a.c, e.location), m = Math.hypot(d.x, d.z); if (m > 1.3) hurl(e, { x: d.x / m, z: d.z / m }, Math.min(2.2, 0.15 + 0.24 * m), 0.04); } }); };      // (the water has them)
  const take = (p, q, dmg, seen) => { for (const e of h.near({ ...p, y: p.y + 0.3 }, q)) { if (!alive(e) || seen.has(e.id)) continue; seen.add(e.id); caught.add(e); h.deal(e, base * dmg); effect(e, "slowness", 50, 3); starburst(dim, add(e.location, UP, 1.1), 2.2, [0.8, 0.95, 1]); } };
  const spray = (p, w, k = 1) => { motes(dim, "jw", "burst", p, { n: Math.round(9 * k), r: 2.4, size: 0.42, life: 0.7, up: -4 }); if (w) wire(dim, p, w, rnd(1.4, 2.4), 0.2); };
  const rush = (a, q0, q1, dmg) => { const seen = new Set(); step(q0, () => { dusk(player, false); lift(player, true); sfx(player, "bw.swing_heavy", 1, 1.25); sfx(player, "bw.el_splash", 1, 0.75); sfx(player, "bw.el_roar", 0.9, 1.15); play(dim, "ambient.weather.lightning.impact", player.location, 0.7, 1.5); shake(player, 0.7, 0.3); seaBurst(dim, player.location, 2.6); motes(dim, "jw", "smoke", player.location, { n: 4, r: 1.6, h: 0.8, size: 0.7, life: 0.8 }); });
    for (let q = q0; q < q1 + 2; q++) step(q, () => { const k = q - q0 + (a.t0 ?? 0), p = a.head(k); take({ ...p, y: a.c.y + 0.9 }, 2.6, dmg, seen); take({ ...player.location, y: player.location.y + 0.9 }, 2.2, dmg, seen); spray(p, null, 0.8); }); };
  /** Up round them; the lightning through it from its tail to its head; and it comes apart. */
  const end = (a, T, dmg) => {
    step(T.up, () => { lift(player, false); sfx(player, "bw.el_wave", 1, 0.75); sfx(player, "bw.el_roar", 1, 0.9); const seen = new Set(); take(a.c, 5.2 * a.fit + 0.6, dmg.bite, seen); for (const e of caught) if (alive(e) && !UNSTOPPABLE.has(e.typeId)) { effect(e, "levitation", T.bolt - T.up + 2, 5); hurl(e, { x: 0, z: 0 }, 0, 0.55); } motes(dim, "jw", "burst", a.c, { n: 26, r: 4 * a.fit, size: 0.5, life: 1, up: 6 }); });
    step(T.bolt - 3, () => { sfx(player, "bw.draw", 1, 0.8); });
    step(T.bolt, () => { const B = a.body(); sfx(player, "bw.el_zap", 1, 0.7); for (let k = 0; k < B.length - 1; k++) after(Math.floor(k / 3), () => { const u = B[k], v = B[k + 1], d = sub(v, u), m = Math.hypot(d.x, d.y, d.z); if (m > 0.2) wire(dim, add(u, d, 0.5), { x: d.x / m, y: d.y / m, z: d.z / m }, m * 1.1, 0.35); starburst(dim, v, 1.8, [0.85, 0.95, 1]); }); });
    step(T.tear - 1, () => {
      const g = a.c, wet = (RAIN.get(player.id) ?? 0) >= now(); storm(dim, g, 1.9 * a.fit); flash(player, 0.9, 0.96, 1, 0.2); shake(player, 1.2, 0.6); play(dim, "ambient.weather.thunder", g, 1.3, 0.6); sfx(player, "bw.el_splash", 1, 0.45); const hit = new Set([...h.near(add(g, UP, 1), 6.5 * a.fit + 1), ...h.near(add(g, UP, 5), 5), ...[...caught].filter(alive)]);
      for (const e of hit) { if (!alive(e)) continue; h.deal(e, base * dmg.bolt); effect(e, "slowness", 60, 2); if (!UNSTOPPABLE.has(e.typeId)) { try { e.removeEffect("levitation"); } catch { /* */ } hurl(e, { x: 0, z: 0 }, 0, -0.9); } }
      for (const p of a.body()) motes(dim, "jw", "burst", p, { n: 5, r: 2.2, size: 0.5, life: 0.9, up: -5 }); seaBurst(dim, g, 5 * a.fit); grand(dim, "jw", g, 10 * a.fit); motes(dim, "jw", "fall", g, { n: 26, dur: 0.6, r: 6 * a.fit, h: 8 * a.fit, v: 5, size: 0.38, life: 1.6 });
      if (wet) for (const q of [5, 10]) after(q, () => { if (!live()) return; const p = add({ ...g, y: g.y + 2 }, { x: rnd(-1, 1), y: 0, z: rnd(-1, 1) }, 3); p.y = groundY(dim, p, 8); storm(dim, p, 1.5 * a.fit); for (const e of hit) if (alive(e)) h.deal(e, base * 0.4); });      // (in the rain after 천해, three times)
    });
    step(T.free, () => { gone = true; lift(player, false); });
  };

  // down low; and it runs out of the spear
  steady(st, player, RUSH.free); plant(player, RUSH.free - 2); dusk(player, true); sfx(player, "bw.draw", 1, 0.6); sfx(player, "bw.el_wave", 0.8, 0.9); sfx(player, "bw.el_bubble", 0.9, 0.6);
  const A = act("flow_dragon", "flow_river", o, f, 23), base_ = (q, x) => step(q, x); look(player, st, dim, A.at(-6.2, 1.2, 1.0), A.at(0, 0.2, 1.9), A.at(-5.6, 1.6, 0.9), A.at(0, 0.5, 1.9), RUSH.away, "Linear", { p: A.at(-7.8, 18.3, 1.8), l: A.at(0, 19.7, 1.4), ticks: RUSH.there - RUSH.away });      // (and it runs beside them, to the end of the charge)
  for (let q = 1; q < RUSH.away; q += 2) base_(q, () => spray(A.head(q), null, 0.5)); step(8, () => sfx(player, "bw.el_roar", 0.7, 0.7));
  A.t0 = RUSH.away; rush(A, RUSH.away, RUSH.there, 2.5); keep(A, RUSH.away + 2, RUSH.bolt); goes(A, RUSH.away, 39, [[RUSH.away, 0, 0], [RUSH.away + 2, -1.0, 3.4], [RUSH.away + 9, -1.6, 11.2], [RUSH.there, -1.5, 19.0], [33, -0.9, 18.8], [39, 0, 18.0]]);
  RUSH.bends.forEach((q, i) => step(q, () => { const s = i % 2 ? -1 : 1, p = i < 3 ? A.at(0, [9, 14.5, 20][i], 1.4) : A.c;      // (where it bends then)
    sfx(player, "bw.el_swish", 1, 0.9 + 0.12 * i); sfx(player, "bw.swing", 1, 0.9); sfx(player, "bw.el_splash", 0.8, 1.05); shake(player, 0.3, 0.15); take(p, 5.9 * A.fit + 0.6, 0.95, new Set()); for (let k = 0; k < 4; k++) spray(A.head(q + k), { x: A.f.x * 0.3 + s * 0.6 * A.f.z, y: 0.1, z: A.f.z * 0.3 - s * 0.6 * A.f.x }, 0.8); }));
  // sneaking again, let go and pressed anew: away once more
  let was = true; for (let q = RUSH.ask; q < RUSH.up - 1; q++) step(q, () => { const on = !!player.isSneaking; if (on && !was) more = true; was = on; });
  step(RUSH.up - 1, () => {
    if (!more) { end(A, { up: 1, bolt: RUSH.bolt - RUSH.up + 1, tear: RUSH.tear - RUSH.up + 1, free: RUSH.free - RUSH.up + 1 }, { bite: 1.9, bolt: 4.35 }); return; }
    for (const e of [A.e, A.w]) try { e?.setProperty("bw:burn", 0.9); after(5, () => { try { if (e?.isValid) e.remove(); } catch { /* gone */ } }); } catch { /* gone */ } for (const p of [0, 3, 6, 9]) spray(A.head(RUSH.up - p), null, 1.2);
    const l = { ...player.location }, g = level(facing(player)); l.y = groundY(dim, { ...l, y: l.y + 1 }, 4); steady(st, player, AGAIN.free); plant(player, AGAIN.free - 2); action(player, st, "azure.flow_again", now()); const B = act("flow_again", "flow_river2", l, g, 13);
    rush(B, AGAIN.away, AGAIN.there, 1.6); keep(B, AGAIN.away + 2, AGAIN.bolt); goes(B, AGAIN.away, AGAIN.there + 7, [[AGAIN.away, 0, 0], [AGAIN.away + 2, 1.3, 2.8], [AGAIN.there, 1.4, 7.6], [AGAIN.there + 3, 1.3, 9.4], [AGAIN.there + 7, 0.6, 8.8]]); end(B, AGAIN, { bite: 1.9, bolt: 2.75 });
  });
}

// ---------------------------------------------------------------- 천해
export const SEA = { up: 8, dragon: 22, rise: 73, dive: 89, bite: 97, hit: 100, down: 128, rain: 130, dry: 232, free: 106 };      // (ticks: the spear goes into the sky, and it is sea; the dragon comes out of it; they are lifted, and it is still; they go down with it; its jaws; it is into the ground (22 + its `hit`, tools/flightmove.py), and the sea begins to fall (skysea3d.py HIT); the sea is upon them; it rains, until; they are free)
export const DESCENT_TICKS = 170;
const RAIN = new Map(), SKY = 29;                                        // (who it rains on, and until when; how high the face of the sea is)
const deep = (p, on) => { try { p.runCommand(on ? "fog @s push bw:sky_sea bw_sea" : "fog @s remove bw_sea"); } catch { /* */ } };      // (the light under it is the light under water)
world.afterEvents.playerSpawn.subscribe(ev => deep(ev.player, false));
/** While it rains after 천해, the lightning of their blows leaps on: to as many as four more, nine blocks about. */
export function rainArc(player, cur, target, dmg, h) {
  if ((RAIN.get(player.id) ?? 0) < now() || cur.rained || cur.isSkill) return; cur.rained = true; after(1, () => { cur.rained = false; });
  const dim = target.dimension; let from = add(target.location, UP, 1.1), n = 0;
  for (const e of h.near(target.location, 9)) { if (e.id === target.id || !alive(e)) continue; const to = add(e.location, UP, 1.1), d = sub(to, from), l = Math.hypot(d.x, d.y, d.z) || 1, u = { x: d.x / l, y: d.y / l, z: d.z / l }; for (let q = 0; q < 2; q++) wire(dim, add(from, u, l * (q + 0.5) / 2), u, l / 1.9, 0.3); starburst(dim, to, 1.8, [0.85, 0.95, 1]); h.deal(e, dmg * 0.35); effect(e, "slowness", 30, 1); from = to; if (++n >= 4) break; }
  if (n) play(dim, "bw.el_zap", from, 0.7, rnd(1.1, 1.35));
}
/** One look of the camera: from `a` to `b`, at `la` and then `lb`; and on from there, at an even pace, to `on` { p, l, ticks }, if it can. Only where the cameras are on, and nothing stands in the way. */
function look(player, st, dim, a, la, b, lb, ticks, ease, on) {
  if ((st.cam ?? 0) === 0 || (st.cine ?? 0) > 1 || now() < (st.cineUntil ?? 0) || solidAt(dim, a) || solidAt(dim, b)) return;
  const shot = (e, l, o) => { try { player.camera.setCamera("minecraft:free", { location: e, facingLocation: l, ...o }); return true; } catch { return false; } };
  if (!shot(a, la, { easeOptions: { easeTime: 0.15, easeType: "OutQuad" } })) return; st.camOn = true; st.camAt = now(); if (on && [0.25, 0.5, 0.75, 1].some(k => solidAt(dim, add(b, sub(on.p, b), k)))) on = null; const all = ticks + (on?.ticks ?? 0); st.cineUntil = now() + all; after(3, () => { if (alive(player)) shot(b, lb, { easeOptions: { easeTime: (ticks - 3) / 20, easeType: ease } }); }); if (on) after(ticks, () => { if (alive(player)) shot(on.p, on.l, { easeOptions: { easeTime: on.ticks / 20, easeType: "Linear" } }); }); after(all, () => { st.cineUntil = 0; homeView(player, st); });
}
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = level(facing(player)), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, live = () => alive(player) && player.dimension.id === dim.id;
  let ahead = room(dim, o, f, 9); { const F = h.near(add({ ...o, y: o.y + 1 }, f, 8), 11).filter(alive); if (F.length) { const m = F.reduce((a, e) => a + (e.location.x - o.x) * f.x + (e.location.z - o.z) * f.z, 0) / F.length; ahead = Math.min(ahead + 3, Math.max(7, Math.min(12, m))); } }
  const c = add(o, f, ahead); c.y = groundY(dim, { ...c, y: o.y + 2 }, 10); const tall = Math.min(roof(dim, c, 36), roof(dim, o, 36)), fit = Math.max(0.3, Math.min(1, tall / 34)), R = 11, foes = (q = R) => h.near({ ...c, y: c.y + 2 }, q).filter(alive), ground = p => ({ ...p, y: groundY(dim, { ...p, y: c.y + 2 }, 8) }), at = (a, b, y = 0) => ({ x: c.x + r.x * a + f.x * b, y: c.y + y, z: c.z + r.z * a + f.z * b }), big = tall >= 8;      // (under a roof it is a lower sea, and a smaller dragon; where there is no room for either, no sea)
  let D = null, sea = null, over = false; const end = () => { if (over) return; over = true; deep(player, false); lift(player, false); };
  const drop = () => { try { if (sea?.isValid) sea.remove(); } catch { /* gone */ } D?.remove(); end(); };
  const step = (q, fn) => after(q, () => { if (live()) fn(); else drop(); });
  plant(player, SEA.free); action(player, st, "azure.descent", h.t); steady(st, player, SEA.free - 2); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + SEA.free + 6);
  // the spear goes up, a bolt of lightning; where it goes in, the sky is sea
  step(3, () => { motes(dim, "jw", "spark", add(o, UP, 1.5), { n: 14, sp: 10, size: 0.5, life: 0.5 }); sfx(player, "bw.el_zap", 0.9, 0.5); });
  step(SEA.up, () => {
    const g = ground(o); colossus(dim, "storm_bolt", g, 2.7 * fit, f, 11); for (let q = 0; q < 6; q++) wire(dim, add(o, UP, (3 + q * 4.4) * fit), { x: rnd(-0.1, 0.1), y: 1, z: rnd(-0.1, 0.1) }, 4.6 * fit, 0.35); starburst(dim, add(o, UP, 2.4), 5, [0.85, 0.95, 1]); grand(dim, "jw", g, 6); sfx(player, "bw.swing_heavy", 1, 1.3); play(dim, "ambient.weather.lightning.impact", o, 1.4, 0.8); shake(player, 0.7, 0.4);
    flash(player, 0.86, 0.94, 1, 0.5); deep(player, true); if (big) sea = spawn3d(dim, "sky_sea", c, 6 * fit, { yaw: yawOf(f), keep: true }); sfx(player, "bw.el_wave", 1, 0.42); sfx(player, "conduit.ambient", 1, 0.5); play(dim, "ambient.weather.thunder", c, 1.3, 0.55);
    for (const e of foes(R + 6)) effect(e, "slowness", SEA.rise, 2);
    look(player, st, dim, at(1.6, -ahead - 5.5, 1.1), at(-3 * fit, 14 * fit, 13 * fit), at(1.9, -ahead - 6.4, 1.0), at(-7 * fit, 22 * fit, 17 * fit), 26, "Linear");
  });
  for (const q of [30, 44, 58]) step(q, () => { sfx(player, "bw.el_wave", 0.6, 0.36); sfx(player, "conduit.ambient", 0.9, 0.5); });
  // the dragon swims: out of the sea, across the field, into the sea; and wherever it goes through the face of it, it breaks
  const breaks = (p, k) => { motes(dim, "jw", "burst", p, { n: Math.round(26 * k), r: 5 * fit * k, size: 0.58, life: 1.1, up: -5 }); motes(dim, "jw", "smoke", p, { n: 4, r: 3 * fit, h: 1, size: 0.8, life: 1.1 }); motes(dim, "jw", "fall", { ...p, y: p.y - 8 * fit }, { n: Math.round(20 * k), dur: 0.5, r: 4 * fit, h: 7 * fit, v: 5, size: 0.4, life: 1.3 }); };
  step(SEA.dragon, () => {
    D = new Flight(dim, "azure", c, f, fit); sfx(player, "bw.el_roar", 1, 0.62); let was = null; const lid = c.y + SKY * fit;
    const fly = () => {
      if (!live()) { drop(); return; }
      D.step(); const k = D.tick, p = D.head, w = D.way;
      if (k < D.hit) {
        if (big && was !== null && (was > lid) !== (p.y > lid)) { breaks({ ...p, y: lid }, 1.6); if (k < SEA.rise - SEA.dragon || k > SEA.dive - SEA.dragon - 6) sfx(player, "bw.el_splash", 1, 0.5); }
        else if (big && k % 4 === 1 && !(k > SEA.rise - SEA.dragon && k < SEA.dive - SEA.dragon)) for (let u = 0, y = p.y; u < 1; u += 0.12) { const b = D.body(u + 0.12); if ((y > lid) !== (b.y > lid)) breaks({ ...b, y: lid }, 0.7); y = b.y; }
        was = p.y; if (p.y < lid && k % 4 === 2) motes(dim, "jw", "burst", D.body(rnd(0.05, 0.5)), { n: 7, r: 2.6, size: 0.45, life: 0.9, up: -3 }); if (p.y < lid && k % 5 === 0) wire(dim, D.body(rnd(0.05, 0.6)), { ...w }, rnd(2, 3.6), 0.28);
        if (k === 26) { sfx(player, "bw.swing_heavy", 1, 0.4); shake(player, 0.5, 0.6); }
      }
      if (k >= D.ticks - 2) { D.remove(); return; } after(1, fly);
    };
    fly();
  });
  let n_ = 0; for (const q of [34, 42, 49, 56, 63]) step(q, () => {        // (lightning out of the sea, from where it is passing, on to one after another of them)
    const F = foes(), e = F[n_ % Math.max(1, F.length)], g = ground(e ? e.location : at(rnd(-6, 6), rnd(-5, 5))); n_++; storm(dim, g, 1.7 * fit); shake(player, 0.4, 0.25); for (const v of h.near({ ...g, y: g.y + 1 }, 3)) if (alive(v)) { h.deal(v, base * 0.6); effect(v, "slowness", 60, 3); }
  });
  // not a sound. What is on the ground comes off it, and they too, and all of it draws together under where the dragon will be
  step(SEA.rise - 4, () => { try { for (const id of ["conduit.ambient", "bw.el_wave", "bw.el_roar", "ambient.weather.thunder", "ambient.weather.lightning.impact"]) player.runCommand(`stopsound @s ${id}`); } catch { /* */ } });
  step(SEA.rise, () => {
    lift(player, true); effect(player, "slow_falling", SEA.dive - SEA.rise, 0); knock(player, f, 0, fit < 0.4 ? 0.5 : 1.15); const F = foes(R + 1), boss = F.find(e => UNSTOPPABLE.has(e.typeId)); if (boss && D) { const d = sub(boss.location, c), n = Math.hypot(d.x, d.z), k = Math.min(1, 6 / (n || 1)); D.shift({ x: d.x * k, z: d.z * k }, 14); }      // (one that cannot be lifted: the dragon comes down on it where it stands)
    for (const e of F) if (!UNSTOPPABLE.has(e.typeId)) { const d = sub(c, e.location), n = Math.hypot(d.x, d.z) || 1; effect(e, "levitation", 14, 3); hurl(e, { x: d.x / n, z: d.z / n }, Math.min(1.3, 0.22 * n), 0.4); }
    for (let q = 0; q < 3; q++) after(q * 4, () => motes(dim, "jw", "burst", { ...c, y: c.y + 0.4 }, { n: 22, r: 8, size: 0.34, life: 1.1, up: 5, lo: 0 }));
  });
  // and it breaks through
  step(SEA.dive, () => {
    try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); const l = player.location, d = Math.max(0, (c.x - l.x) * f.x + (c.z - l.z) * f.z - 2.4); knock(player, f, Math.min(2.4, d * 0.2), -1.3); sfx(player, "bw.el_splash", 1, 0.4); sfx(player, "bw.el_roar", 1, 0.8); sfx(player, "bw.swing_heavy", 1, 0.5); shake(player, 0.7, 0.5);
    look(player, st, dim, at(15 * fit + 2, -7 * fit - 2, 4.5), at(0, 0, 17 * fit), at(13 * fit + 2, -7.5 * fit - 2, 3.6), at(0, 0, 3), 18, "InQuad");
    for (let q = 1; q < SEA.hit - SEA.dive; q += 2) after(q, () => { if (live()) { const l_ = player.location; wire(dim, add(l_, UP, 1), { x: 0, y: -1, z: 0 }, 3, 0.25); motes(dim, "jw", "spark", l_, { n: 6, sp: 8, size: 0.45, life: 0.5 }); } });
  });
  step(SEA.bite, () => { for (const e of foes(R + 1)) { h.deal(e, base * 2.2); if (!UNSTOPPABLE.has(e.typeId)) { try { e.removeEffect("levitation"); } catch { /* */ } hurl(e, { x: 0, z: 0 }, 0, -1.1); } } sfx(player, "bw.clash", 0.9, 0.5); });
  step(SEA.hit, () => {
    lift(player, false); const g = ground({ ...c, x: c.x + (D?.off.x ?? 0), z: c.z + (D?.off.z ?? 0) }); spawn3d(dim, "azure_upwell", g, 5 * fit, { yaw: yawOf(f), keep: true }); storm(dim, g, 2.7 * fit);
    sfx(player, "bw.el_splash", 1, 0.35); sfx(player, "bw.el_geyser", 1, 0.5); play(dim, "ambient.weather.lightning.impact", g, 1.6, 0.6); play(dim, "ambient.weather.thunder", g, 1.4, 0.55); shake(player, 1.6, 0.9); flash(player, 0.88, 0.95, 1);
    for (const e of foes(R + 1)) { const d = sub(e.location, g), n = Math.hypot(d.x, d.z) || 1; h.deal(e, base * (n < 5 ? 4.4 : 3.2)); effect(e, "slowness", 60, 3); after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.5, 0.75); }); }
    seaBurst(dim, g, 7 * fit); grand(dim, "jw", g, 15 * fit); after(5, () => grand(dim, "jw", g, 19 * fit)); blaze(dim, "jw", { ...g, y: g.y + 1.5 }, 7 * fit); motes(dim, "jw", "rubble", g, { n: 26, sp: 18, size: 0.65, life: 1.5, lo: 0.8 });
    after(12, () => { if (live()) { storm(dim, g, 2 * fit); play(dim, "ambient.weather.thunder", g, 1.2, 0.7); } });      // (all its length is gone into the ground; and the sky after it)
    for (let i = 0; i < 4; i++) after(4 + i * 4, () => { if (live()) { const a = Math.atan2(f.z, f.x) + 0.8 + i * TAU / 4; storm(dim, ground({ x: g.x + Math.cos(a) * 8 * fit, y: g.y, z: g.z + Math.sin(a) * 8 * fit }), 1.4 * fit); } });
  });
  // all the sea comes down after it
  step(SEA.hit + 8, () => { sfx(player, "bw.el_wave", 1, 0.4); shake(player, 0.6, 1); });
  step(SEA.down - 3, () => { try { player.camera.fade({ fadeColor: { red: 0.74, green: 0.87, blue: 0.94 }, fadeTime: { fadeInTime: 0.12, holdTime: 0.12, fadeOutTime: 0.55 } }); } catch { /* */ } });
  step(SEA.down, () => {
    end(); sfx(player, "bw.el_geyser", 1, 0.4); sfx(player, "bw.el_splash", 1, 0.3); play(dim, "ambient.weather.thunder", c, 1.4, 0.5); shake(player, 1.4, 0.8); grand(dim, "jw", ground(c), 20 * fit); after(4, () => grand(dim, "jw", ground(o), 14 * fit));
    for (let i = 0; i < 5; i++) after(i * 2, () => { const a = i * TAU / 5 + 0.4; seaBurst(dim, ground({ x: c.x + Math.cos(a) * 9 * fit, y: c.y, z: c.z + Math.sin(a) * 9 * fit }), 5 * fit); });
    for (const e of foes(R + 5)) { h.deal(e, base * 1.6); effect(e, "slowness", 100, 1); const d = sub(e.location, c), n = Math.hypot(d.x, d.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.6, 0.2); }); }
  });
  // and it rains
  step(SEA.rain, () => { RAIN.set(player.id, now() + SEA.dry - SEA.rain); });
  for (let q = SEA.rain; q < SEA.dry; q += 10) after(q, () => { if (!live()) return; const l = player.location; motes(dim, "jw", "fall", { ...l, y: l.y + 1 }, { n: 30, dur: 0.6, r: 13, h: 9 * Math.max(0.5, fit), v: 11, size: 0.2, life: 1 }); if (q % 30 === 10) play(dim, "ambient.weather.thunder", c, 0.5, rnd(0.6, 0.8)); });
}
