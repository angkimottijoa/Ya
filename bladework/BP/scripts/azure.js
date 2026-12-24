// The Azure Dragon's three arts (v6.31), made anew from nothing; what they call up: tools/anew3d.py, and the Dragon's own flight (tools/flightmove.py).
//   해일참 (azureTide; sneak + attack)     the sea, on the point of the spear: swept across to the right, back to the left, and then let go: it runs out round the whole field and falls in on it
//   뇌창   (azureSpear; sneak twice)       lightning: the spear thrown as one bolt of it; the sea parts along its way, and whoever is in it is carried along. It stands there; and the sky comes down on it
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

// ---------------------------------------------------------------- 뇌창
export const SPEAR = { gone: 9, struck: 13, call: 32, sky: 38, back: 46, free: 48 };      // (ticks: it leaves the hand; stands in the ground; the hand is raised; the sky answers; it is back in the hand; the wielder is free. tools/anims.py azure.cast)
export function azureSpear(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, hand = () => { const l = player.location, f = level(facing(player)), r = rightOf(f); return { x: l.x + r.x * 0.5 + f.x * 0.3, y: l.y + 1.7, z: l.z + r.z * 0.5 + f.z * 0.3 }; };
  steady(st, player, SPEAR.free); plant(player, SPEAR.free - 6); sfx(player, "bw.el_zap", 1, 0.5); sfx(player, "bw.draw", 1, 0.6); play(dim, "ambient.weather.thunder", player.location, 0.8, 0.8);
  for (let k = 1; k < SPEAR.gone; k += 2) after(k, () => { if (!live()) return; const p = hand(); for (let q = 0; q < 2; q++) { const a = rnd(0, TAU), d = { x: Math.cos(a), y: rnd(-0.4, 1), z: Math.sin(a) }; wire(dim, add(p, d, 2.2), { x: -d.x, y: -d.y, z: -d.z }, rnd(1.6, 2.6), 0.2); } motes(dim, "jw", "spark", p, { n: 5, sp: 5, size: 0.4, life: 0.35 }); });      // (lightning goes into it from every side)
  after(SPEAR.gone - 1, () => {
    if (!live()) return; const f = level(facing(player)), l = { ...player.location }, g0 = { ...l, y: groundY(dim, { ...l, y: l.y + 1 }, 4) }; let way = room(dim, l, f, 19); const near = h.near(add({ ...l, y: l.y + 1 }, f, 10), 11).filter(alive).map(e => sub(e.location, l)).filter(d => Math.abs(d.x * f.z - d.z * f.x) < 5).map(d => d.x * f.x + d.z * f.z).filter(q => q > 0);
    if (near.length) way = Math.min(way, Math.max(13, Math.min(19, Math.max(...near) + 2))); const size = Math.max(1, way / 5.25), rod = add(l, f, way); rod.y = groundY(dim, { ...rod, y: l.y + 2 }, 8); const fit = Math.max(0.45, Math.min(1, roof(dim, rod, 24) / 22, way / 12));
    spawn3d(dim, "azure_cast", g0, size, { yaw: yawOf(f), keep: true }); sfx(player, "bw.swing_heavy", 1, 0.6); sfx(player, "bw.el_zap", 1, 1.2); sfx(player, "bw.el_splash", 1, 0.6); play(dim, "ambient.weather.lightning.impact", l, 1, 1.2); shake(player, 0.9, 0.35); flash(player, 0.9, 0.96, 1, 0.15); starburst(dim, hand(), 4, [0.85, 0.95, 1]); knock(player, { x: -f.x, z: -f.z }, 0.25, 0);
    const caught = new Set(), mark = () => [...caught].filter(alive), side = rightOf(f);
    for (let q = 0; q < 4; q++) after(q, () => {                          // (along its way, a quarter of it a tick)
      if (!live()) return; for (let u = way * q / 4 + 1; u <= way * (q + 1) / 4 + 0.5; u += 1.6) for (const e of h.near(add({ ...g0, y: g0.y + 1 }, f, u), 2.9)) { if (!alive(e) || caught.has(e)) continue; caught.add(e); h.deal(e, base * 1.8); effect(e, "slowness", 60, 3); starburst(dim, add(e.location, UP, 1.1), 2.4, [0.8, 0.95, 1]); }
      const p = add(g0, f, way * (q + 0.5) / 4); for (const s of [1, -1]) motes(dim, "jw", "burst", add(p, side, 3.5 * s), { n: 12, r: 4, size: 0.5, life: 0.9, lo: 0.4, up: -5 });
    });
    for (let q = 2; q < SPEAR.sky - SPEAR.gone; q += 3) after(q, () => {      // it takes them along; and holds them there
      if (!live()) return; for (const e of new Set([...mark(), ...(q > 5 ? h.near({ ...rod, y: rod.y + 1 }, 7) : [])])) { if (!alive(e)) continue; const d = sub(rod, e.location), n = Math.hypot(d.x, d.z); if (n > 1.5) hurl(e, { x: d.x / n, z: d.z / n }, Math.min(1.5, 0.12 + 0.13 * n), 0.05); }
    });
    after(SPEAR.struck - SPEAR.gone, () => { if (!live()) return; sfx(player, "bw.clash", 0.8, 0.6); grand(dim, "jw", rod, 7 * fit); starburst(dim, add(rod, UP, 1), 5, [0.85, 0.95, 1]); stormCloud(dim, { x: rod.x, y: rod.y + 20 * fit, z: rod.z }, 9 * fit, 2.4); });
    for (const q of [18, 24, 30]) after(q - SPEAR.gone, () => {               // the spear among them: it leaps from it to each, and on
      if (!live()) return; let from = add(rod, UP, 2.2); cloudFlash(dim, { x: rod.x, y: rod.y + 20 * fit, z: rod.z }, 9 * fit); sfx(player, "bw.el_zap", 0.8, rnd(0.8, 1.2));
      for (const e of h.near({ ...rod, y: rod.y + 1 }, 7.5).filter(alive).slice(0, 7)) { const to = add(e.location, UP, 1.1), d = sub(to, from), n = Math.hypot(d.x, d.y, d.z); if (n > 0.4) wire(dim, add(from, d, 0.5), { x: d.x / n, y: d.y / n, z: d.z / n }, n * 0.6, 0.3); motes(dim, "jw", "spark", to, { n: 5, sp: 7, size: 0.45, life: 0.4 }); h.deal(e, base * 0.35); caught.add(e); from = to; }
    });
    after(SPEAR.sky - SPEAR.gone, () => {
      if (!live()) return; spawn3d(dim, "azure_thunder", rod, 4.4 * fit, { yaw: rnd(0, 360), keep: true }); play(dim, "ambient.weather.lightning.impact", rod, 1.5, 0.8); play(dim, "ambient.weather.thunder", rod, 1.4, 0.6); sfx(player, "bw.el_zap", 1, 0.45); shake(player, 0.8, 0.4); flash(player, 0.9, 0.96, 1, 0.12);
      for (const [q, dmg] of [[0, 0.8], [5, 0.8], [9, 3.4]]) after(q, () => {
        if (!live()) return; const last = q === 9; for (const e of new Set([...h.near({ ...rod, y: rod.y + 1 }, last ? 9 * fit + 1 : 6), ...mark()])) { if (!alive(e)) continue; h.deal(e, base * dmg); if (last) { effect(e, "slowness", 60, 3); const d = sub(e.location, rod), n = Math.hypot(d.x, d.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.8, 0.6); }); } }
        if (!last) { starburst(dim, add(rod, UP, 1), 6, [0.85, 0.95, 1]); return; }
        flash(player, 0.92, 0.97, 1); play(dim, "ambient.weather.lightning.impact", rod, 1.6, 0.55); sfx(player, "bw.el_splash", 1, 0.4); shake(player, 1.5, 0.8); seaBurst(dim, rod, 6 * fit); grand(dim, "jw", rod, 13 * fit); after(5, () => grand(dim, "jw", rod, 17 * fit)); blaze(dim, "jw", add(rod, UP, 1.5), 6 * fit); motes(dim, "jw", "rubble", rod, { n: 22, sp: 17, size: 0.6, life: 1.4, lo: 0.8 });
        mark().filter(e => Math.hypot(e.location.x - rod.x, e.location.z - rod.z) > 6).slice(0, 5).forEach((e, i) => after(2 + 2 * i, () => { if (alive(e)) storm(dim, { ...e.location }, 0.9 * fit); }));      // (whoever it could not carry, it finds)
      });
    });
    after(SPEAR.back - SPEAR.gone, () => {                                 // and it is in their hand again
      if (!live()) return; const p = hand(), a = add(rod, UP, 1.5), d = sub(p, a), n = Math.hypot(d.x, d.y, d.z) || 1, u = { x: d.x / n, y: d.y / n, z: d.z / n }; for (let q = 0; q < 5; q++) wire(dim, add(a, u, n * (q + 0.5) / 5), u, n / 4, 0.28); starburst(dim, p, 3, [0.85, 0.95, 1]); motes(dim, "jw", "spark", p, { n: 12, sp: 9, size: 0.45, life: 0.45 }); sfx(player, "bw.clash", 0.8, 1.3); sfx(player, "bw.el_zap", 0.8, 1.4);
    });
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
/** One look of the camera: from `a` to `b`, at `la` and then `lb`. Only where the cameras are on, and nothing stands in the way. */
function look(player, st, dim, a, la, b, lb, ticks, ease) {
  if ((st.cam ?? 0) === 0 || (st.cine ?? 0) > 1 || now() < (st.cineUntil ?? 0) || solidAt(dim, a) || solidAt(dim, b)) return;
  const shot = (e, l, o) => { try { player.camera.setCamera("minecraft:free", { location: e, facingLocation: l, ...o }); return true; } catch { return false; } };
  if (!shot(a, la, { easeOptions: { easeTime: 0.15, easeType: "OutQuad" } })) return; st.camOn = true; st.camAt = now(); st.cineUntil = now() + ticks; after(3, () => { if (alive(player)) shot(b, lb, { easeOptions: { easeTime: (ticks - 3) / 20, easeType: ease } }); }); after(ticks, () => { st.cineUntil = 0; homeView(player, st); });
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
