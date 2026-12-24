// 청룡: 등용문 (The Dragon Gate; the art modifier + jump with the Azure Dragon's weapons), staged anew in v6.26. The old tale: a carp that climbs the falls at the gate of dragons is a dragon at the top.
// The wielder strikes the ground, and behind the field the sky opens: a waterfall twenty-four blocks across comes down (bw:dragon_falls, tools/gods3d.py). Its pool draws in all that stands there, two great
// waves close on them from the sides. Out of the pool the Azure Dragon climbs the falls, from one side to the other, lightning running up it; over the brink; and comes down head first in the midst of them - and
// the whole of the falls bows over after it, is a wave, and breaks on them. From the stroke to the blow it is four seconds; the wielder is free after one.
import { action } from "./living.js";
import { foam, add, sub, len, nrm, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl, elementStroke, wire, sprite, starburst, directed, skyStroke, seaBurst, seaLeap, fx, plant } from "./util.js";
import { motes, blaze, grand } from "./motes.js";
import { crown, colossus, spawn3d, yawOf, Flight } from "./spectacle.js";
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
const GATE = 5, RISE = 22, BOWS = GATE + 61, BREAKS = GATE + 78;                // (ticks: the falls come; the dragon leaves their pool; their brink begins to go over, and is down: tools/gods3d.py FALLS_BREAK)
const FAR = 12, REACH = 11;                                             // (blocks from the middle of the field to the falls; how far they draw things in)
export const DESCENT_TICKS = 128;
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = { ...facing(player), y: 0 }, r = { ...rightOf(f), y: 0 }, o = { ...player.location };
  const live = () => alive(player) && player.dimension.id === dim.id;
  // the middle of the field: where the foes are, if there are any, else thirteen blocks on; never through a wall
  let ahead = 13; for (let k = 1; k <= 13; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 1.5, z: o.z + f.z * k })) { ahead = Math.max(3, k - 1); break; }
  { const F = h.near({ x: o.x + f.x * 8, y: o.y + 1, z: o.z + f.z * 8 }, 11).filter(alive); if (F.length) { const m = F.reduce((a, e) => a + (e.location.x - o.x) * f.x + (e.location.z - o.z) * f.z, 0) / F.length; ahead = Math.min(ahead, Math.max(8, m)); } }
  const c = { x: o.x + f.x * ahead, y: 0, z: o.z + f.z * ahead }; c.y = groundY(dim, { x: c.x, y: o.y + 2, z: c.z }, 10);
  // under a roof all of it is drawn in
  let top = 28; for (let y = 4; y < 28; y++) if (solidAt(dim, { x: c.x, y: c.y + y, z: c.z })) { top = Math.max(7, y - 1); break; }
  const fit = Math.min(1, top / 28), w = { x: c.x + f.x * FAR * fit, y: c.y, z: c.z + f.z * FAR * fit }, side = (p, a, b = 0) => ({ x: p.x + r.x * a + f.x * b, y: p.y, z: p.z + r.z * a + f.z * b }), brink = side(w, 0, -3 * fit); brink.y += 24 * fit;
  plant(player, 20); action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 20); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 26); effect(player, "resistance", BREAKS + 20, 3);
  const foes = (R = REACH) => h.near({ x: c.x, y: c.y + 2, z: c.z }, R).filter(alive), ground = p => ({ ...p, y: groundY(dim, { ...p, y: c.y + 2 }, 8) });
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
  // the stroke, and the sky answers
  after(3, () => { if (!live()) return; const g = ground(o); grand(dim, "jw", g, 6); motes(dim, "jw", "spark", g, { n: 16, sp: 14, size: 0.55, life: 0.6 }); sfx(player, "bw.el_wave", 1, 0.5); sfx(player, "bw.el_zap", 0.8, 0.5); shake(player, 0.4, 0.4); play(dim, "ambient.weather.thunder", c, 1, 0.6); });
  after(GATE, () => { if (live()) { spawn3d(dim, "dragon_falls", w, 4 * fit, { yaw: yawOf({ x: -f.x, z: -f.z }), keep: true }); sfx(player, "bw.el_geyser", 1, 0.4); } });
  after(GATE + 9, () => {                                                 // it is down: everything jumps
    if (!live()) return; sfx(player, "bw.el_splash", 1, 0.35); sfx(player, "bw.el_geyser", 1, 0.55); shake(player, 1.1, 0.6);
    for (const q of [-9, -4.5, 0, 4.5, 9]) { const g = ground(side(w, q * fit, -4 * fit)); grand(dim, "jw", g, 5.5); motes(dim, "jw", "burst", g, { n: 16, r: 6, size: 0.55, life: 1.2, lo: 0.6, up: -6 }); }
    for (const e of foes(REACH + 4)) { h.deal(e, base * 0.6); effect(e, "slowness", 90, 2); after(1, () => { if (alive(e)) hurl(e, { x: 0, z: 0 }, 0, 0.35); }); }
  });
  // the pool draws them in; the two waves come over them from either side
  for (let k = GATE + 12; k < BREAKS - 8; k += 3) after(k, () => { if (!live()) return; for (const e of foes(REACH + 5)) { const d = sub(c, e.location), l = Math.hypot(d.x, d.z); if (l > 1.6) hurl(e, { x: d.x / l, z: d.z / l }, Math.min(0.75, 0.16 + 0.07 * l), 0.03); } if (k % 12 === 2) motes(dim, "jw", "ring", { ...c, y: c.y + 0.1 }, { n: 22, r0: 11 * fit, r1: 2, size: 0.45, life: 0.9, h: 0.3 }); });
  for (const s of [1, -1]) after(6 + (s < 0 ? 5 : 0), () => { if (live()) tide(side(c, 1.5 * s, 1.5), { x: -r.x * s, z: -r.z * s }, 2.1 * fit, base * 0.7, 1.2); });
  // the mist of it, and its roar, as long as it stands
  for (let k = GATE + 10; k < BOWS; k += 7) after(k, () => { if (!live()) return; const a = rnd(-10, 10) * fit, g = side(w, a, -4 * fit); motes(dim, "jw", "smoke", { ...g, y: g.y + 1 }, { n: 4, r: 4, h: 5, size: 0.8, life: 1.5 }); motes(dim, "jw", "burst", g, { n: 9, r: 4.5, size: 0.45, life: 1, lo: 0.5, up: -5 }); if (k % 2) sfx(player, "bw.el_wave", 0.6, 0.42); if (k % 14 < 7) motes(dim, "jw", "fall", { ...brink, y: brink.y - 8 * fit }, { n: 18, dur: 0.6, r: 10 * fit, h: 7 * fit, v: 5, size: 0.4, life: 1.6 }); });
  let D = null, bolt = 0, landed = false;
  const land = g => {
    const F = h.near({ x: g.x, y: g.y + 1, z: g.z }, 9).filter(alive); sfx(player, "bw.el_splash", 1, 0.45); sfx(player, "bw.el_roar", 1, 0.5); shake(player, 1.2, 0.7); storm(g, 2.2);
    for (const e of F) { const d = sub(e.location, g), l = Math.hypot(d.x, d.z); h.deal(e, base * (l < 4 ? 4 : 2.8)); effect(e, "slowness", 60, 3); }
    seaBurst(dim, g, 7 * fit); grand(dim, "jw", g, 11 * fit); blaze(dim, "jw", { ...g, y: g.y + 1.5 }, 6 * fit, 0.8); motes(dim, "jw", "rubble", g, { n: 26, sp: 18, size: 0.7, life: 1.5, lo: 0.8 });
    elementStroke(dim, "azure", { x: g.x, y: g.y + 3.2, z: g.z }, nrm({ x: -f.x, y: 0.12, z: -f.z }), 7 * fit, 0.7, 130, -45, "great");                    // (and one cut of theirs, through it all)
  };
  /** The falls come down after it. */
  const crash = () => {
    if (!live()) return; sfx(player, "bw.el_geyser", 1, 0.45); sfx(player, "bw.el_splash", 1, 0.3); play(dim, "ambient.weather.thunder", c, 1.2, 0.55); shake(player, 1.5, 0.9);
    try { player.camera.fade({ fadeColor: { red: 0.88, green: 0.95, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.3 } }); } catch { /* */ }
    for (const e of foes(REACH + 3)) { h.deal(e, base * 3); const d = sub(e.location, c), l = Math.hypot(d.x, d.z); after(1, () => { if (alive(e)) hurl(e, l > 0.4 ? { x: d.x / l, z: d.z / l } : f, 0.9, 0.75); }); }
    crown(dim, "sea_crown", c, 4 * fit, player); grand(dim, "jw", c, 15 * fit); after(5, () => grand(dim, "jw", c, 19 * fit));
    for (const q of [-8, 0, 8]) { const g = ground(side(c, q * fit, 2)); motes(dim, "jw", "burst", g, { n: 30, r: 8, size: 0.58, life: 1.5, lo: 0.6, up: -8 }); motes(dim, "jw", "rubble", g, { n: 12, sp: 16, size: 0.6, life: 1.5, lo: 0.8 }); }
    for (let i = 0; i < 4; i++) after(3 + i * 3, () => { if (live()) { const a = Math.atan2(f.z, f.x) + 0.8 + i * TAU / 4; storm(ground({ x: c.x + Math.cos(a) * 8 * fit, y: c.y, z: c.z + Math.sin(a) * 8 * fit }), 1.5, base * 0.5); } });
    for (let q = 0; q < 3; q++) after(8 + q * 10, () => motes(dim, "jw", "fall", c, { n: 40, dur: 1.4, r: 15 * fit, h: (11 - q) * fit, v: 1.3, size: 0.36, life: 3 }));                  // (what is left of it comes down slowly)
  };
  after(BOWS, () => { if (live()) { sfx(player, "bw.el_wave", 1, 0.35); shake(player, 0.6, 0.8); } }); after(BREAKS, crash);
  const fly = () => {
    if (!live()) { D?.remove(); return; }
    if (!D) { D = new Flight(dim, "azure", c, f, fit); sfx(player, "bw.el_roar", 1, 0.7); shake(player, 0.7, 0.5); const g = ground(D.at(D.up + 1)); seaLeap(dim, g, 5 * fit); grand(dim, "jw", g, 7); }
    D.step(); const k = D.tick, p = D.head, way = D.way, back = { x: -way.x, y: -way.y, z: -way.z };
    if (!landed) {
      if (k % 3 === 0) foam(dim, "thread", D.body(rnd(0.05, 0.8)), jit(back, 1.0), rnd(1.4, 2.4), rnd(1.5, 3.5), rnd(0.7, 1.0)); if (k % 4 === 2) motes(dim, "jw", "burst", D.body(rnd(0.02, 0.5)), { n: 8, r: 3, size: 0.5, life: 0.9, up: -3 });
      if (k % 5 === 0) wire(dim, D.body(rnd(0.1, 0.9)), jit(way, 1.2), rnd(1.8, 3.4), 0.28); if (k % 9 === 7) motes(dim, "jw", "spark", D.body(rnd(0, 0.6)), { n: 6, sp: 10, size: 0.6, life: 0.5 });
      if (k % 12 === 6 && k < D.hit - 12) { const F = foes(), e = F[bolt++ % Math.max(1, F.length)], g = e ? { ...e.location } : ground(side(c, rnd(-6, 6), rnd(-4, 4))); g.y = groundY(dim, { ...g, y: g.y + 1 }, 6); storm(g, 1.5, base * 0.7); }      // (and as it climbs, lightning comes down)
      if (k === D.hit - 30) { const F = foes(6), t = F.length ? { x: F.reduce((a, e) => a + e.location.x, 0) / F.length, z: F.reduce((a, e) => a + e.location.z, 0) / F.length } : c, q = { x: t.x - c.x, z: t.z - c.z }, l = Math.hypot(q.x, q.z), m = l > 0.2 ? Math.min(1, 4 / l) : 0; D.shift({ x: q.x * m, z: q.z * m }, 24); }      // (it comes down where they are)
      if (k === D.hit - 22) sfx(player, "bw.el_roar", 1, 0.5);
      if (k >= D.hit) { landed = true; land(ground({ ...p, y: c.y })); }
    } else if (k % 4 === 0) { const g = ground(D.at(D.hit)), a = rnd(0, TAU); foam(dim, "crown", { x: g.x + Math.cos(a) * 1.6, y: g.y + 0.6, z: g.z + Math.sin(a) * 1.6 }, { x: 0, y: 1, z: 0 }, rnd(2.0, 2.8), 0, 0.5); }
    if (k >= D.ticks - 2) { D.remove(); return; } after(1, fly);
  };
  after(RISE, fly);
}
