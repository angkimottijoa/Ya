// (The staging, v6.16: the sea draws back from under the wielder's feet, and far off the skyline stands up: one wave, twenty blocks high. Its crest does not
// break: it goes on up, and is the Dragon. Wave after wave runs in along the way it takes round the field, takes along what stands there and comes down on it; the wielder's own cut opens the sea before it; and when it
// dives, three walls of water come down together on the place it goes in. What is left is foam, and it comes down slowly.)
// 청룡 강림 (Azure Descent): the art modifier + jump with the Azure Dragon's weapons. The wielder plants the spear and stands. A
// thunderhead rolls together high over the field; lightning runs through it and comes down in it; the Azure Dragon itself (the model,
// bw:azure_dragon) comes out of the cloud, winds down round the field in one unbroken line, passes low before the wielder, climbs back
// into the dark - and out of it dives, its whole length after it, into the ground; and the sea breaks out where it went in.
import { action } from "./living.js";
import { foam, add, sub, len, nrm, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl, elementStroke, wire, sprite, starburst, directed, skyStroke, seaBurst, seaLeap, fx, plant } from "./util.js";
import { motes, blaze, grand } from "./motes.js";
import { crown, colossus, Flight } from "./spectacle.js";
import { MolangVariableMap } from "@minecraft/server";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2;
const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });
const play = (dim, id, at, volume, pitch) => { try { dim.playSound(id, at, { volume, pitch }); } catch { /* */ } };

/** The thunderhead (bw:storm_puff, the old soft cloud): lumps of it round `at`, `r` blocks across the whole, gathering for `life` seconds and thinning out by itself. */
export function stormCloud(dim, at, r, life) {
  const puff = (p, k, rate, l) => { const v = new MolangVariableMap(); v.setFloat("variable.r", k); v.setFloat("variable.rate", rate); v.setFloat("variable.life", l); fx(dim, "bw:storm_puff", p, v); };
  puff(at, r * 0.62, 3.4, life); after(6, () => puff({ ...at, y: at.y + 1.9 }, r * 0.45, 3, life - 0.3));
  const a0 = rnd(0, TAU); for (let i = 0; i < 6; i++) after(2 + i * 2, () => { const a = a0 + i * TAU / 6; puff({ x: at.x + Math.cos(a) * r * 0.68, y: at.y + (i % 2 ? 1.6 : 0.4), z: at.z + Math.sin(a) * r * 0.68 }, r * 0.34, 3.6, life - 0.1 * i); });
}
/** Lightning inside it: the puffs lit from within, and a stroke running along under it. */
export function cloudFlash(dim, at, r, crawl = true) {
  const a = rnd(0, TAU), q = r * rnd(0.15, 0.6), p = { x: at.x + Math.cos(a) * q, y: at.y, z: at.z + Math.sin(a) * q }, v = new MolangVariableMap();
  v.setFloat("variable.r", r * 0.25); v.setFloat("variable.life", 0.28); fx(dim, "bw:storm_flash", p, v);
  if (crawl) { const b = rnd(0, TAU); directed(dim, "bw:sky_crawl" + Math.floor(Math.random() * 3), { ...p, y: at.y - 1.6 }, { x: Math.cos(b), y: rnd(-0.1, 0.1), z: Math.sin(b) }, r * rnd(0.7, 1.1), 0.42); }
}

/** A bolt out of the sky onto `g` (painted: tools/azureart.py bolt): a thin leader, the stroke, the same way struck again; what it does to the ground; the crack and the roll of it. `size` 1.5: some 15 blocks tall. */
export function skyBolt(dim, g, size = 1.5, near = null) {
  const y1 = g.y + 10 * size, big = size >= 1.4;
  skyStroke(dim, g, y1, 0.55, 0.2);
  after(2, () => {
    skyStroke(dim, g, y1, 1.15, 0.45); starburst(dim, { x: g.x, y: g.y + 0.6, z: g.z }, 4.2 * size / 1.5, [0.8, 0.92, 1]); sprite(dim, "bw:el_static", { x: g.x, y: g.y + 0.5, z: g.z }, 2.4);
    for (let i = 0; i < 5; i++) { const a = i * TAU / 5 + rnd(0, 1); wire(dim, { x: g.x + Math.cos(a) * 1.6, y: g.y + 0.15, z: g.z + Math.sin(a) * 1.6 }, { x: Math.cos(a), y: 0.05, z: Math.sin(a) }, rnd(2.2, 3.8), 0.32); }
    motes(dim, "jw", "spark", { x: g.x, y: g.y + 0.5, z: g.z }, { n: 9, sp: 13, size: 0.6, life: 0.5, lo: 0.1 });
    foam(dim, "crown", { x: g.x, y: g.y + 0.5, z: g.z }, { x: 0, y: 1, z: 0 }, 2.0, 0, 0.5);
    play(dim, "ambient.weather.lightning.impact", g, 1.2, rnd(0.8, 1.05)); play(dim, "bw.el_zap", g, 1.1, rnd(0.6, 0.8));
  });
  if (big) after(6, () => skyStroke(dim, { x: g.x + rnd(-0.4, 0.4), y: g.y, z: g.z + rnd(-0.4, 0.4) }, y1, 0.9, 0.35));
  after(7, () => play(dim, "ambient.weather.thunder", g, 0.8, rnd(0.7, 0.95)));
  near?.();
}

// How far (blocks, at size 1) the front of the great wave has come at second t (tools/colossus3d.py WAY), and where it goes over.
const RUN = t => { const e = (a, b) => { const p = Math.max(0, Math.min(1, (t - a) / (b - a))); return p * p * (3 - 2 * p); }; return (26 * e(0, 1.1) + 110 * e(0.55, 2.75) + 44 * e(2.2, 3.7) + 40) / 16; };
const OVER_AT = RUN(2.45);
const GATHER = 26, SPIRAL = 3.9, UP = 21;       // (ticks the cloud gathers before the dragon shows; how far round it winds going down, radians; the cloud's height)
export const DESCENT_TICKS = 230;
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = { ...facing(player), y: 0 }, r = { ...rightOf(f), y: 0 }, o = { ...player.location };
  const live = () => alive(player) && player.dimension.id === dim.id;
  let ahead = 13; for (let k = 1; k <= 13; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 1.5, z: o.z + f.z * k })) { ahead = Math.max(3, k - 1); break; }
  const c = { x: o.x + f.x * ahead, y: 0, z: o.z + f.z * ahead }; c.y = groundY(dim, { x: c.x, y: o.y + 2, z: c.z }, 10);
  // under a roof the cloud hangs under it, and all of it is drawn in
  let top = UP; for (let y = 4; y < UP + 3; y++) if (solidAt(dim, { x: c.x, y: c.y + y, z: c.z })) { top = Math.max(6, y - 2.5); break; }
  const fit = Math.min(1, top / UP), ring = Math.min(9.5 * (0.45 + 0.55 * fit), Math.max(4, ahead - 2.5)), sky = { x: c.x, y: c.y + top, z: c.z }, wide = 20 * fit;
  plant(player, GATHER + 14); action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + GATHER + 14); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + GATHER);
  effect(player, "resistance", 80, 3);
  // the spear strikes the ground: water runs out from it, and the sky answers
  const foot = { x: o.x, y: groundY(dim, { x: o.x, y: o.y + 0.5, z: o.z }, 6), z: o.z };
  after(5, () => { if (!live()) return; elementStroke(dim, "azure", { ...foot, y: foot.y + 0.1 }, { x: 0, y: 1, z: 0 }, 4.6, 1.1, 0, 0, "flood"); grand(dim, "jw", foot, 6.5); motes(dim, "jw", "burst", foot, { n: 34, r: 9, size: 0.5, life: 1.3, lo: 0.7, up: -9 }); motes(dim, "jw", "spark", foot, { n: 14, sp: 12, size: 0.6, life: 0.6 }); sfx(player, "bw.el_wave", 0.9, 0.55); sfx(player, "bw.el_zap", 0.8, 0.55); shake(player, 0.35, 0.5); });
  for (let q = 0; q < 4; q++) after(6 + q * 5, () => { if (live()) { motes(dim, "jw", "ring", { x: hub.x, y: c.y + 0.1, z: hub.z }, { n: 26, r0: 17 - 2 * q, r1: 3, size: 0.5, life: 1.1, h: 0.3 }); if (q % 2) sfx(player, "bw.el_wave", 0.8, 0.4); } });
  after(12, () => { if (!live()) return; const a = rise0, R = round * 1.32; tide({ x: hub.x + Math.cos(a) * R, z: hub.z + Math.sin(a) * R }, { x: -Math.cos(a), z: -Math.sin(a) }, 3.0 * fit, base * 0.6, 5.2); for (const [t, q, y] of [[13, 0, 15], [21, 0.35, 13], [27, -0.3, 11]]) after(t, () => { if (live()) storm({ x: hub.x + Math.cos(a + q) * R * 0.94, y: c.y + y * fit, z: hub.z + Math.sin(a + q) * R * 0.94 }, 2.3); }); shake(player, 0.6, 1.4); sfx(player, "bw.el_geyser", 1, 0.45); });      // (and the skyline stands up)
  stormCloud(dim, sky, wide, 9.4); play(dim, "ambient.weather.thunder", c, 1, 0.6);
  for (let k = 10; k < DESCENT_TICKS - 24; k += 9) after(k + Math.floor(rnd(0, 4)), () => { if (live()) cloudFlash(dim, sky, wide, k % 2 === 0); });
  const foes = () => h.near({ x: c.x, y: c.y + 1, z: c.z }, ring + 4).filter(alive);
  // the lightning: on whoever stands there, one after another; on open ground if no one does
  let bolt = 0, cut = 0, D = null, end = null;
  for (let k = GATHER - 4; k < DESCENT_TICKS - 56; k += 11) after(k, () => {
    if (!live() || end) return;
    const e = foes(), pick = e.length ? e[bolt % e.length] : null; bolt++;
    const a = rnd(0, TAU), q = rnd(2, ring), g = pick ? { ...pick.location } : { x: c.x + Math.cos(a) * q, y: c.y, z: c.z + Math.sin(a) * q }; g.y = groundY(dim, { x: g.x, y: g.y + 1, z: g.z }, 6);
    skyBolt(dim, g, Math.max(0.5, (sky.y - 1 - g.y) / 10));
    after(2, () => { for (const t of h.near({ x: g.x, y: g.y + 1, z: g.z }, 2.4)) { h.deal(t, base * 0.8); effect(t, "slowness", 30, 2); } });
    if (Math.hypot(g.x - player.location.x, g.z - player.location.z) < 16) shake(player, 0.35, 0.25);
  });
  // The Dragon's flight is one unbroken animation, worked out joint by joint (tools/flightmove.py azure): up through the great wave and out of its crest, winding down round the field, lowest as it
  // goes by before the wielder, up and round into the dark again; and then down. Here is only where that is, and what happens round it.
  const round = 12.1 * fit, away = Math.max(0, round + 4.4 * fit - ahead), hub = { x: c.x + f.x * away, y: c.y, z: c.z + f.z * away };      // (it passes the wielder by, however wide it swims)
  const rise0 = Math.atan2(-f.z, -f.x) - SPIRAL * 0.72 - 0.45;                               // (where the great wave stands, seen from the middle of the field)
  // lightning in the round, `z` times eleven blocks high, onto `g`: it is what wakes the sea, and it rides every wave of it
  const storm = (g, z, dmg = 0) => {
    colossus(dim, "storm_bolt", g, z * fit, { x: Math.cos(g.x * 7), z: Math.sin(g.x * 7) }, 11); starburst(dim, { x: g.x, y: g.y + 1, z: g.z }, 5 * z, [0.85, 0.95, 1]); motes(dim, "jw", "spark", { x: g.x, y: g.y + 0.6, z: g.z }, { n: 18, sp: 16, size: 0.6, life: 0.7, lo: 0.1 });
    for (let q = 0; q < 6; q++) { const a = q * TAU / 6 + rnd(0, 0.8); wire(dim, { x: g.x + Math.cos(a) * 1.5 * z, y: g.y + 0.3, z: g.z + Math.sin(a) * 1.5 * z }, { x: Math.cos(a), y: 0.1, z: Math.sin(a) }, rnd(3, 5) * z, 0.4); }
    play(dim, "ambient.weather.lightning.impact", g, 1.3, rnd(0.7, 0.95)); play(dim, "bw.el_zap", g, 1.1, 0.6); after(5, () => play(dim, "ambient.weather.thunder", g, 1, rnd(0.6, 0.85))); shake(player, 0.5, 0.3);
    if (dmg) for (const e of h.near({ x: g.x, y: g.y + 1, z: g.z }, 2.6 * z)) h.deal(e, dmg);
  };
  // a wall of water that comes down on `p`, going along `d`: it stands up far behind that, runs, taking along whoever it reaches, and goes over there with all its height. Its way passes the wielder by, and
  // the eye behind them (it is moved aside until it does).
  const tide = (p, d, z, dmg, on = 3.6) => {                                             // (`on`: how far beyond p, at size 1)
    const l = player.location, n = Math.hypot(d.x, d.z) || 1; d = { x: d.x / n, z: d.z / n }; p = { x: p.x + d.x * on * z, z: p.z + d.z * on * z }; const reach = OVER_AT * z, s = { x: -d.z, z: d.x };
    let side = (l.x - p.x) * s.x + (l.z - p.z) * s.z; const along = (l.x - p.x) * d.x + (l.z - p.z) * d.z, clear = 5 * z + 3; let mv = 0;
    if (along > -reach - 3 && along < 6 * z + 4 && Math.abs(side) < clear) mv = (side > 0 ? -1 : 1) * (clear - Math.abs(side));
    const at = { x: p.x + s.x * mv, z: p.z + s.z * mv }, from = { x: at.x - d.x * reach, z: at.z - d.z * reach }; at.y = groundY(dim, { x: at.x, y: c.y + 2, z: at.z }, 8); from.y = at.y;
    if (!colossus(dim, "great_wave", from, z, d, 7.4)) return; sfx(player, "bw.el_wave", 0.9, 0.42);
    const front = t => { const q = RUN(t) * z; return { x: from.x + d.x * q, y: at.y, z: from.z + d.z * q }; }, struck = new Set();
    for (let t = 8; t < 48; t += 4) after(t, () => {                                     // (as it runs: spray off its crest, and what stands in its way goes with it)
      if (!live()) return; const g = front(t / 20);
      motes(dim, "jw", t % 8 ? "burst" : "fall", t % 8 ? g : { ...g, y: g.y + 0.5 }, t % 8 ? { n: 14, r: 3.4 * z, size: 0.5, life: 0.9, lo: 0.3, up: -5 } : { n: 16, dur: 0.5, r: 3.6 * z, h: 5.5 * z, v: 2.6, size: 0.4, life: 1.6 });
      if (t % 12 === 8) { sfx(player, "bw.el_wave", 0.7, 0.5 + t / 160); shake(player, 0.2 + t / 160, 0.3); }
      for (const e of h.near({ ...g, y: g.y + 1 }, 5.2 * z)) {
        const w = sub(e.location, g), u = w.x * d.x + w.z * d.z; if (u < -2.2 * z || u > 1.6 || Math.abs(w.x * s.x + w.z * s.z) > 4.8 * z) continue;
        if (!struck.has(e.id)) { struck.add(e.id); if (dmg) h.deal(e, dmg * 0.3); effect(e, "slowness", 40, 2); }
        after(1, () => { if (alive(e)) hurl(e, d, 1.15, 0.12); });
      }
    });
    if (dmg) after(36, () => { if (live()) { const g = front(1.8); storm({ x: g.x, y: g.y + 5.6 * z, z: g.z }, 0.95 * z); } });      // (and lightning on its crest)
    after(49, () => {                                                                     // (it goes over)
      if (!live()) return; for (const q of [-0.7, 0, 0.7]) grand(dim, "jw", { x: at.x + s.x * q * 4 * z, y: at.y, z: at.z + s.z * q * 4 * z }, (q ? 2.8 : 4) * z); blaze(dim, "jw", { ...at, y: at.y + 1 }, 2.4 * z, 0.7);
      motes(dim, "jw", "burst", at, { n: 34, r: 4.5 * z, size: 0.6, life: 1.5, lo: 0.8, up: -9 }); shake(player, 0.9, 0.6); sfx(player, "bw.el_splash", 1, 0.4); sfx(player, "bw.el_geyser", 0.9, 0.5);
      for (const e of h.near({ ...at, y: at.y + 1 }, 3.4 * z)) { if (dmg) h.deal(e, dmg); effect(e, "slowness", 40, 2); after(1, () => { if (alive(e)) hurl(e, d, 0.55, 0.45); }); }
    });
    for (const t of [54, 60, 66]) after(t, () => { if (!live()) return; const g = front(t / 20); motes(dim, "jw", "burst", g, { n: 18, r: 4.4 * z, size: 0.5, life: 1.1, lo: 0.2, up: -3 }); if (t === 60) directed(dim, "bw:el_surge", { ...g, y: g.y + 1.2 }, { x: d.x, y: 0, z: d.z }, 3 * z, 0.9); });      // (and runs out)
  };
  let k = 0, aimed = null;
  const dive = () => {                                                                     // (chosen while it is still climbing: all of it drifts over, too gently to be seen, to come down where they are)
    const p = D.at(D.hit), t = foes()[0], w = t ? sub(t.location, p) : { x: 0, z: 0 }, l = Math.hypot(w.x, w.z), q = l > 0.1 ? Math.min(1, 6 * fit / l) : 0; D.shift({ x: w.x * q, z: w.z * q }, D.hit - 16 - D.tick);
    const g = { x: p.x + w.x * q, y: c.y, z: p.z + w.z * q }; g.y = groundY(dim, { x: g.x, y: g.y + 1, z: g.z }, 6); aimed = g; sfx(player, "bw.el_roar", 1, 0.55);
    for (const [q, z] of [[0, 2.7], [1.75, 2.3], [-1.75, 2.3]]) after(1 + Math.abs(q) * 3, () => { if (!live()) return; const a = Math.atan2(f.z, f.x) + q, w = { x: Math.cos(a), z: Math.sin(a) }, R = (q ? 14 : 12.5) * fit; tide({ x: g.x + w.x * R + (q ? f.x * 5.5 : 0), z: g.z + w.z * R + (q ? f.z * 5.5 : 0) }, { x: -w.x, z: -w.z }, z * fit, base * 1.2); });      // (the sea stands up on three sides)
  };
  const LOW = 62;                                                    // (the tick it is lowest: it goes by before them)
  const fly = () => {
    if (!live()) { D?.remove(); return; }
    if (!D) { D = new Flight(dim, "azure", hub, f, fit); motes(dim, "jw", "burst", D.at(10), { n: 22, r: (14 * fit), size: 0.55, life: 1, lo: -0.9, up: 0 }); motes(dim, "jw", "fall", { x: hub.x, y: c.y, z: hub.z }, { n: 110, dur: 6, r: round, h: top * 0.8, v: 2.4, size: 0.42, life: 3.6 }); sfx(player, "bw.el_roar", 1, 0.7); shake(player, 0.6, 0.7); cloudFlash(dim, sky, wide); }
    k++; D.step(); const falling = k > D.hit - 22, p = D.head, way = D.way, back = { x: -way.x, y: -way.y, z: -way.z };
    if (!aimed && k > D.hit - 58) dive();
    if (aimed && !end && k >= D.hit) { end = { x: p.x, y: groundY(dim, { ...p, y: p.y + 1.5 }, 6), z: p.z }; land(end); }
    if (!end) {
      if (k % 3 === 0) foam(dim, "thread", D.body(rnd(0.05, 0.9)), jit(back, 1.0), rnd(1.4, 2.4), rnd(1.5, 3.5), rnd(0.7, 1.0)); if (k % 4 === 1) foam(dim, "fan", p, jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.7), rnd(1.4, 2.2), rnd(2, 4), 0.5);
      if (k % 5 === 0) wire(dim, D.body(rnd(0.1, 0.9)), jit(way, 1.2), rnd(1.8, 3.4), 0.28); if (k % 5 === 2) foam(dim, "hook", D.body(rnd(0, 0.5)), jit({ x: 0, y: 0.6, z: 0 }, 1), 1.1, 1.5, 0.8);
      if (k % 12 === 4 && !falling) motes(dim, "jw", "burst", add(p, back, 1.8), { n: 12, r: 3.4, size: 0.5, life: 1, lo: -0.6, up: -5 });
      if (k % 4 === 2) motes(dim, "jw", "burst", D.body(rnd(0.02, 0.6)), { n: 7, r: 2.8, size: 0.5, life: 0.9, up: -2 }); if (k % 10 === 7) motes(dim, "jw", "spark", D.body(rnd(0, 0.8)), { n: 6, sp: 10, size: 0.7, life: 0.5 });      // (its passing tears the sea to pieces)
      if (k % 16 === 6) sfx(player, "bw.el_wave", 0.8, 0.7);
      if (k > 24 && !aimed && k % 26 === 9) { const a = Math.atan2(p.z - hub.z, p.x - hub.x), R = round * 1.35; tide({ x: hub.x + Math.cos(a) * R, z: hub.z + Math.sin(a) * R }, nrm({ x: way.x - Math.cos(a) * 0.9, y: 0, z: way.z - Math.sin(a) * 0.9 }), (1.7 + 0.25 * (k % 3)) * fit, base * 0.8); }      // (wave upon wave, rearing after it)
      if (!cut && k > LOW) { cut = 1; const m = { x: c.x, y: c.y + 2.6, z: c.z }; elementStroke(dim, "azure", m, { x: -f.x, y: 0.12, z: -f.z }, 6.2 * fit, 0.7, 150, -45, "great"); after(3, () => elementStroke(dim, "azure", m, nrm({ x: -f.x + r.x * 0.5, y: 0.1, z: -f.z + r.z * 0.5 }), 5 * fit, 0.55, -210, 60, "twin")); motes(dim, "jw", "spark", m, { n: 26, sp: 20, size: 0.6, life: 0.8 }); sfx(player, "bw.el_swish", 1, 0.5); shake(player, 0.6, 0.3); for (const e of h.near(m, 5)) h.deal(e, base); }      // (their own cut goes through the sea before them, as the Dragon goes by)
      if (k % 4 === 0) for (const e of h.near(p, 3.6)) { h.deal(e, base * 0.6); effect(e, "slowness", 30, 1); }
      // the ground under its low way answers: the sea heaves up after it
      const under = groundY(dim, p, 9), high = p.y - under; if (high < 7.5 && k % 5 === 0 && !falling) { const g = { x: p.x, y: under, z: p.z }, q = 3.2 + rnd(0, 1.2); seaLeap(dim, g, q); if (k % 10 === 0) directed(dim, "bw:el_surge", { x: g.x, y: g.y + 1.2, z: g.z }, nrm({ x: way.x, y: 0, z: way.z }), 6, 0.9);  }
    } else if (k % 4 === 0) {                                                               // (its length pouring down after it: the water thrown up round the place)
      const a = rnd(0, TAU); foam(dim, "crown", { x: end.x + Math.cos(a) * 1.6, y: end.y + 0.6, z: end.z + Math.sin(a) * 1.6 }, { x: 0, y: 1, z: 0 }, rnd(2.0, 2.8), 0, 0.5); foam(dim, "thread", { x: end.x, y: end.y + 1, z: end.z }, { x: Math.cos(a), y: 1.4, z: Math.sin(a) }, 1.8, 6, 0.9);
    }
    if (end && (k >= D.ticks - 2 || D.body(1).y < end.y - 1)) { D.remove(); last(end); return; }                       // (all of it has gone under)
    after(1, fly);
  };
  after(GATHER, fly);
  const land = g => {
    sfx(player, "bw.el_splash", 1, 0.45); sfx(player, "bw.el_geyser", 1, 0.6); shake(player, 1, 0.8);
    skyStroke(dim, g, sky.y, 2.2, 0.6); after(4, () => skyStroke(dim, g, sky.y, 1.7, 0.5)); play(dim, "ambient.weather.lightning.impact", g, 1.5, 0.7); play(dim, "ambient.weather.thunder", g, 1.2, 0.6);
    seaBurst(dim, g, 8.5 * fit); storm(g, 2.4); for (let i = 0; i < 4; i++) after(4 + i * 4, () => { const a = Math.atan2(f.z, f.x) + 0.8 + i * TAU / 4, q = { x: g.x + Math.cos(a) * 9 * fit, y: g.y, z: g.z + Math.sin(a) * 9 * fit }; q.y = groundY(dim, { ...q, y: g.y + 2 }, 6); storm(q, 1.6, base * 0.6); });      // (struck by the greatest of them, and a cage of lightning round it)
    for (const [q, kind, rot] of [[0, "great", -45], [4, "cut", 45], [8, "great", 135]]) after(1 + q, () => elementStroke(dim, "azure", { x: g.x, y: g.y + 3.4, z: g.z }, nrm({ x: -f.x + r.x * (q - 4) * 0.12, y: 0.15, z: -f.z + r.z * (q - 4) * 0.12 }), (6.4 + q * 0.3) * fit, 0.8, q % 8 ? -130 : 130, rot, kind));      // (and the walls of water are cut open)
    crown(dim, "sea_crown", g, 4 * fit, player); for (let i = 0; i < 3; i++) after(6 + i * 4, () => { const a = Math.atan2(f.z, f.x) + (i - 1) * 1.5, q = 10 * fit; crown(dim, "sea_crown", { x: g.x + Math.cos(a) * q, y: g.y, z: g.z + Math.sin(a) * q }, (1.5 + 0.35 * (i % 2)) * fit, player); });      // (the sea goes up in a crown; beyond it, one after another, three lesser ones)
    grand(dim, "jw", g, 13 * fit); blaze(dim, "jw", { x: g.x, y: g.y + 1.5, z: g.z }, 8 * fit); motes(dim, "jw", "rubble", g, { n: 30, sp: 20, size: 0.8, life: 1.6, lo: 0.8 }); motes(dim, "jw", "burst", g, { n: 34, r: 9, size: 0.5, life: 1.3, lo: 0.7, up: -9 });
    for (const [t, q] of [[6, 16], [13, 20]]) after(t, () => grand(dim, "jw", g, q * fit));
    try { player.camera.fade({ fadeColor: { red: 0.88, green: 0.95, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.25 } }); } catch { /* */ }
    // the sea stands up all round it, and runs out
    const a0 = rnd(0, TAU); for (let i = 0; i < 6; i++) { const a = a0 + i * TAU / 6, d = { x: Math.cos(a), y: 0, z: Math.sin(a) }, q = 5.4 * fit; after(3 + i % 2 * 2, () => { const y = groundY(dim, { x: g.x + d.x * q, y: g.y + 2, z: g.z + d.z * q }, 6); seaLeap(dim, { x: g.x + d.x * q, y, z: g.z + d.z * q }, 5 * fit); }); after(9, () => directed(dim, "bw:el_surge", { x: g.x + d.x * 7, y: g.y + 1.3, z: g.z + d.z * 7 }, d, 7 * fit, 1.0)); }
    for (let i = 0; i < 5; i++) after(5 + i * 3, () => { const a = a0 + i * TAU / 5 + 0.3, q = { x: g.x + Math.cos(a) * 6 * fit, y: g.y, z: g.z + Math.sin(a) * 6 * fit }; q.y = groundY(dim, { x: q.x, y: g.y + 2, z: q.z }, 6); skyBolt(dim, q, Math.max(0.5, (sky.y - 1 - q.y) / 10)); });
    for (const e of h.near({ x: g.x, y: g.y + 1, z: g.z }, 8)) {
      const d = sub(e.location, g), l = Math.hypot(d.x, d.z); h.deal(e, base * (l < 3.5 ? 4 : 2.6)); effect(e, "slowness", 80, 2);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: d.x / l, z: d.z / l } : { x: f.x, z: f.z }, 1.3, 0.8); });
    }
  };
  const last = g => { if (!live()) return; for (let q = 0; q < 5; q++) after(6 + q * 9, () => motes(dim, "jw", "fall", g, { n: 46, dur: 1.6, r: 17 * fit, h: (13 - q) * fit, v: 1.1, size: 0.36, life: 3.6 })); elementStroke(dim, "azure", { ...g, y: g.y + 0.1 }, { x: 0, y: 1, z: 0 }, 9 * fit, 1.8, 0, rnd(0, 360), "flood"); crown(dim, "sea_crown", g, 4.6 * fit, player); grand(dim, "jw", g, 12 * fit); motes(dim, "jw", "spark", { ...g, y: g.y + 2 }, { n: 26, sp: 20, size: 0.9, life: 0.9, lo: 0.2 }); motes(dim, "jw", "fall", g, { n: 70, dur: 2.4, r: 11 * fit, h: 12 * fit, v: 2, size: 0.42, life: 3 }); sfx(player, "bw.el_wave", 1, 0.45); shake(player, 0.4, 0.9); cloudFlash(dim, sky, wide, false); after(8, () => play(dim, "ambient.weather.thunder", g, 0.9, 0.5)); };
}
