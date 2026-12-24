// The Azure Dragon's three arts (v6.31), made anew from nothing; what they call up: tools/anew3d.py, and the Dragon's own flight (tools/flightmove.py).
//   해일참 (azureTide; sneak + attack)     the sea, on the point of the spear: swept across to the right, back to the left, and then let go: it runs out round the whole field and falls in on it
//   뇌창   (azureSpear; sneak twice)       lightning: the spear thrown as one bolt of it; the sea parts along its way, and whoever is in it is carried along. It stands there; and the sky comes down on it
//   강룡   (azureDescent; sneak + jump)     the dragon: called down out of the cloud, it comes across the field, round behind them, and as it climbs over them they go up with it, and down with it, into the midst
import { action } from "./living.js";
import { stormCloud, cloudFlash } from "./descent.js";
import { add, sub, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, elementStroke, wire, starburst, seaBurst, plant, lift } from "./util.js";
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

// ---------------------------------------------------------------- 강룡
const D0 = 3, RISE = 50, DIVE = 66;                                      // (ticks: it is called; they go up, as it climbs over them; and down with it. It is into the ground at D0 + its own `hit`, tools/flightmove.py)
export const DESCENT_TICKS = 140;
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = level(facing(player)), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, live = () => alive(player) && player.dimension.id === dim.id;
  let ahead = room(dim, o, f, 9); { const F = h.near(add({ ...o, y: o.y + 1 }, f, 8), 11).filter(alive); if (F.length) { const m = F.reduce((a, e) => a + (e.location.x - o.x) * f.x + (e.location.z - o.z) * f.z, 0) / F.length; ahead = Math.min(ahead + 3, Math.max(7, Math.min(12, m))); } }
  const c = add(o, f, ahead); c.y = groundY(dim, { ...c, y: o.y + 2 }, 10); const fit = Math.max(0.35, Math.min(1, Math.min(roof(dim, c, 30), roof(dim, o, 30)) / 29)), R = 11, foes = (q = R) => h.near({ ...c, y: c.y + 2 }, q).filter(alive), ground = p => ({ ...p, y: groundY(dim, { ...p, y: c.y + 2 }, 8) }), at = (a, b, y = 0) => ({ x: c.x + r.x * a + f.x * b, y: c.y + y, z: c.z + r.z * a + f.z * b });
  const D = { v: null }; let hit = 74;
  plant(player, D0 + 84); action(player, st, "azure.descent", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + D0 + 80); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + D0 + 90); effect(player, "resistance", 110, 3);
  // the spear to the sky, and it closes over
  after(3, () => { if (!live()) return; const g = ground(o); grand(dim, "jw", g, 6); motes(dim, "jw", "spark", g, { n: 14, sp: 13, size: 0.5, life: 0.6 }); sfx(player, "bw.el_zap", 0.9, 0.45); sfx(player, "bw.el_wave", 0.9, 0.5); play(dim, "ambient.weather.thunder", c, 1.3, 0.55); shake(player, 0.4, 0.5); });
  const cloud = at(-13 * fit, 15 * fit, 29 * fit); stormCloud(dim, cloud, 11 * fit, 3.6); for (const q of [6, 12, 18, 27, 36]) after(q, () => { if (live()) { cloudFlash(dim, cloud, 11 * fit); if (q % 12 === 0) play(dim, "ambient.weather.thunder", cloud, 0.9, rnd(0.6, 0.8)); } });
  const storms = []; for (const q of [14, 24, 33, 42, 53]) after(q, () => {      // (lightning goes before it)
    if (!live()) return; const F = foes(), e = F[storms.length % Math.max(1, F.length)], g = ground(e ? e.location : at(rnd(-6, 6), rnd(-5, 5))); storms.push(g); storm(dim, g, 1.35 * fit); shake(player, 0.4, 0.25); for (const v of h.near({ ...g, y: g.y + 1 }, 3)) if (alive(v)) { h.deal(v, base * 0.7); effect(v, "slowness", 60, 3); }
  });
  const swept = new Set();
  const fly = () => {
    if (!live()) { D.v?.remove(); lift(player, false); return; }
    if (!D.v) { D.v = new Flight(dim, "azure", c, f, fit); hit = D.v.D.hit; sfx(player, "bw.el_roar", 1, 0.75); }
    const F = D.v; F.step(); const k = F.tick, p = F.head, w = F.way;
    if (k < hit) {
      if (k % 4 === 2) motes(dim, "jw", "burst", F.body(rnd(0.05, 0.6)), { n: 7, r: 2.6, size: 0.45, life: 0.9, up: -3 }); if (k % 6 === 0) wire(dim, F.body(rnd(0.1, 0.8)), { x: w.x, y: w.y, z: w.z }, rnd(2, 3.4), 0.28);
      if (k > 24 && k < 48) for (const e of h.near(p, 7.5)) { if (!alive(e) || swept.has(e.id)) continue; swept.add(e.id); h.deal(e, base * 0.8); after(1, () => { if (alive(e)) { const d = sub(c, e.location), n = Math.hypot(d.x, d.z) || 1; hurl(e, { x: d.x / n, z: d.z / n }, Math.min(0.9, 0.12 * n), 0.35); } }); }      // (the wind of it, as it comes over)
      if (k === 26) { sfx(player, "bw.el_wave", 1, 0.5); sfx(player, "bw.swing_heavy", 1, 0.4); shake(player, 0.6, 0.6); }
      if (k > 30 && k < hit - 2 && k % 3 === 0) for (const e of foes(R + 3)) { const d = sub(c, e.location), n = Math.hypot(d.x, d.z); if (n > 1.6) hurl(e, { x: d.x / n, z: d.z / n }, Math.min(0.75, 0.15 + 0.07 * n), 0.03); }
    } else if (k === hit) land();
    if (k >= F.ticks - 2) { F.remove(); return; } after(1, fly);
  };
  after(D0, fly);
  // it climbs over them, and they are with it
  after(RISE, () => { if (!live()) return; lift(player, true); effect(player, "slow_falling", DIVE - RISE, 0); knock(player, f, 0, fit < 0.4 ? 0.5 : 1.15); sfx(player, "bw.el_splash", 1, 0.7); sfx(player, "bw.el_roar", 1, 0.9); grand(dim, "jw", ground(o), 7); seaBurst(dim, ground(o), 3); shake(player, 0.5, 0.3); });
  after(DIVE, () => { if (!alive(player)) { lift(player, false); return; } try { player.removeEffect("slow_falling"); } catch { /* */ } lift(player, false); if (!live()) return; const l = player.location, d = Math.max(0, (c.x - l.x) * f.x + (c.z - l.z) * f.z - 1.5); knock(player, f, Math.min(2.4, d * 0.2), -1.3); sfx(player, "bw.swing_heavy", 1, 0.5); sfx(player, "bw.el_zap", 1, 0.8); });
  for (let q = DIVE + 1; q < D0 + 74; q += 2) after(q, () => { if (live()) { const l = player.location; wire(dim, add(l, UP, 1), { x: 0, y: -1, z: 0 }, 3, 0.25); motes(dim, "jw", "spark", l, { n: 6, sp: 8, size: 0.45, life: 0.5 }); } });
  const land = () => {
    if (!live()) return; const g = ground(c); spawn3d(dim, "azure_upwell", g, 5 * fit, { yaw: yawOf(f), keep: true }); storm(dim, g, 2 * fit);
    sfx(player, "bw.el_splash", 1, 0.35); sfx(player, "bw.el_geyser", 1, 0.5); sfx(player, "bw.el_roar", 1, 0.55); play(dim, "ambient.weather.lightning.impact", g, 1.6, 0.6); play(dim, "ambient.weather.thunder", g, 1.4, 0.55); shake(player, 1.6, 0.9); flash(player, 0.88, 0.95, 1);
    for (const e of foes(R + 1)) { const d = sub(e.location, g), n = Math.hypot(d.x, d.z) || 1; h.deal(e, base * (n < 5 ? 5.2 : 3.8)); effect(e, "slowness", 60, 3); after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.55, 0.85); }); }
    seaBurst(dim, g, 7 * fit); grand(dim, "jw", g, 15 * fit); after(5, () => grand(dim, "jw", g, 19 * fit)); blaze(dim, "jw", { ...g, y: g.y + 1.5 }, 7 * fit); motes(dim, "jw", "rubble", g, { n: 26, sp: 18, size: 0.65, life: 1.5, lo: 0.8 }); elementStroke(dim, "azure", { x: g.x, y: g.y + 3.2, z: g.z }, { x: -f.x, y: 0.12, z: -f.z }, 7 * fit, 0.7, 130, -45, "great");
    // the waves of it go out over them, one, two; and lightning stands about the place
    for (const [q, dmg, z] of [[7, 0.9, 7], [16, 1.3, 12]]) after(q, () => { if (!live()) return; sfx(player, "bw.el_wave", 1, 0.45); shake(player, 0.5, 0.4); for (const e of h.near({ ...g, y: g.y + 1 }, z * Math.max(0.6, fit) + 1)) { if (!alive(e)) continue; h.deal(e, base * dmg); const d = sub(e.location, g), n = Math.hypot(d.x, d.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: d.x / n, z: d.z / n }, 0.7, 0.2); }); } });
    for (let i = 0; i < 4; i++) after(4 + i * 4, () => { if (live()) { const a = Math.atan2(f.z, f.x) + 0.8 + i * TAU / 4; storm(dim, ground({ x: g.x + Math.cos(a) * 8 * fit, y: g.y, z: g.z + Math.sin(a) * 8 * fit }), 1.4 * fit); } });
    for (let q = 0; q < 3; q++) after(10 + q * 10, () => motes(dim, "jw", "fall", g, { n: 34, dur: 1.3, r: 14 * fit, h: (10 - q) * fit, v: 1.4, size: 0.36, life: 2.8 }));
  };
}
