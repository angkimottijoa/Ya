// 청룡 강림 (Azure Descent): the art modifier + jump with the Azure Dragon's weapons. The wielder plants the spear and stands. A
// thunderhead rolls together high over the field; lightning runs through it and comes down in it; the Azure Dragon itself (the model,
// bw:azure_dragon) comes out of the cloud, winds down round the field in one unbroken line, passes low before the wielder, climbs back
// into the dark - and out of it dives, its whole length after it, into the ground; and the sea breaks out where it went in.
import { action } from "./living.js";
import { Stream, Way, foam, add, sub, len, nrm, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl, elementStroke, wire, sprite, starburst, directed, skyStroke, seaBurst, fx, plant } from "./util.js";
import { motes, blaze, grand } from "./motes.js";
import { spawn3d, crown } from "./spectacle.js";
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
    motes(dim, "jw", "spark", { x: g.x, y: g.y + 0.5, z: g.z }, { n: 9, sp: 13, size: 0.6, life: 0.5, lo: 0.1 }); motes(dim, "jw", "halo", { x: g.x, y: g.y + 0.1, z: g.z }, { n: 1, size: 4.2 * size / 1.5, life: 0.5 }); motes(dim, "jw", "wall", g, { n: 7, r0: 0.6, r1: 2.8 * size / 1.5, size: 0.9, h: 1.0, life: 0.6 });
    foam(dim, "crown", { x: g.x, y: g.y + 0.5, z: g.z }, { x: 0, y: 1, z: 0 }, 2.0, 0, 0.5);
    play(dim, "ambient.weather.lightning.impact", g, 1.2, rnd(0.8, 1.05)); play(dim, "bw.el_zap", g, 1.1, rnd(0.6, 0.8));
  });
  if (big) after(6, () => skyStroke(dim, { x: g.x + rnd(-0.4, 0.4), y: g.y, z: g.z + rnd(-0.4, 0.4) }, y1, 0.9, 0.35));
  after(7, () => play(dim, "ambient.weather.thunder", g, 0.8, rnd(0.7, 0.95)));
  near?.();
}

const GATHER = 26, SPIRAL = 5.7, CLIMB = 2.5, SIZE = 1.35, UP = 21;       // (ticks the cloud gathers before the dragon shows; how far round it winds, radians; its size; the cloud's height)
export const DESCENT_TICKS = 205;
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = { ...facing(player), y: 0 }, r = { ...rightOf(f), y: 0 }, o = { ...player.location };
  const live = () => alive(player) && player.dimension.id === dim.id;
  let ahead = 13; for (let k = 1; k <= 13; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 1.5, z: o.z + f.z * k })) { ahead = Math.max(3, k - 1); break; }
  const c = { x: o.x + f.x * ahead, y: 0, z: o.z + f.z * ahead }; c.y = groundY(dim, { x: c.x, y: o.y + 2, z: c.z }, 10);
  // under a roof the cloud hangs under it, and all of it is drawn in
  let top = UP; for (let y = 4; y < UP + 3; y++) if (solidAt(dim, { x: c.x, y: c.y + y, z: c.z })) { top = Math.max(6, y - 2.5); break; }
  const fit = Math.min(1, top / UP), ring = Math.min(9.5 * (0.45 + 0.55 * fit), Math.max(4, ahead - 2.5)), sky = { x: c.x, y: c.y + top, z: c.z }, wide = 20 * fit, size = SIZE * (0.5 + 0.5 * fit), low = 4.2 * (0.55 + 0.45 * fit);
  plant(player, GATHER + 14); action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + GATHER + 14); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + GATHER);
  effect(player, "resistance", 80, 3);
  // the spear strikes the ground: water runs out from it, and the sky answers
  const foot = { x: o.x, y: groundY(dim, { x: o.x, y: o.y + 0.5, z: o.z }, 6), z: o.z };
  after(5, () => { if (!live()) return; elementStroke(dim, "azure", { ...foot, y: foot.y + 0.1 }, { x: 0, y: 1, z: 0 }, 4.6, 1.1, 0, 0, "flood"); crown(dim, "sea_crown", { x: foot.x + f.x * 7, y: groundY(dim, { x: foot.x + f.x * 7, y: foot.y + 2, z: foot.z + f.z * 7 }, 6), z: foot.z + f.z * 7 }, 1.9, player); grand(dim, "jw", foot, 6.5, { f, pillar: 0, rays: 0 }); motes(dim, "jw", "vortex", foot, { n: 40, dur: 1.4, r: 4.2, h: 7, w: 300, size: 0.42, life: 1.1, taper: 0.3 }); motes(dim, "jw", "spark", foot, { n: 14, sp: 12, size: 0.6, life: 0.6 }); after(6, () => motes(dim, "jw", "wall", foot, { n: 11, a0: Math.atan2(f.z, f.x) * 180 / Math.PI, arc: 200, r0: 3, r1: 11, size: 1.6, h: 1.9, life: 1.1 })); sfx(player, "bw.el_wave", 0.9, 0.55); sfx(player, "bw.el_zap", 0.8, 0.55); shake(player, 0.35, 0.5); });
  stormCloud(dim, sky, wide, 8.4); play(dim, "ambient.weather.thunder", c, 1, 0.6);
  for (let k = 10; k < DESCENT_TICKS - 24; k += 9) after(k + Math.floor(rnd(0, 4)), () => { if (live()) cloudFlash(dim, sky, wide, k % 2 === 0); });
  const foes = () => h.near({ x: c.x, y: c.y + 1, z: c.z }, ring + 4).filter(alive);
  // the lightning: on whoever stands there, one after another; on open ground if no one does
  let bolt = 0, D = null, end = null;
  for (let k = GATHER - 4; k < DESCENT_TICKS - 56; k += 11) after(k, () => {
    if (!live() || end) return;
    const e = foes(), pick = e.length ? e[bolt % e.length] : null; bolt++;
    const a = rnd(0, TAU), q = rnd(2, ring), g = pick ? { ...pick.location } : { x: c.x + Math.cos(a) * q, y: c.y, z: c.z + Math.sin(a) * q }; g.y = groundY(dim, { x: g.x, y: g.y + 1, z: g.z }, 6);
    skyBolt(dim, g, Math.max(0.5, (sky.y - 1 - g.y) / 10));
    after(2, () => { for (const t of h.near({ x: g.x, y: g.y + 1, z: g.z }, 2.4)) { h.deal(t, base * 0.8); effect(t, "slowness", 30, 2); } });
    if (Math.hypot(g.x - player.location.x, g.z - player.location.z) < 16) shake(player, 0.35, 0.25);
  });
  // the dragon's way: out of the dark, winding down round the field, low past the wielder, up and round into the dark again; and then down
  // Everything here is measured by its own body (BULK: how thick it is). A beast this long bends no tighter than five times its thickness, keeps
  // twice that between one turn of itself and the next, and its belly well off the ground: so the field it winds round is as wide as it needs.
  const BULK = 1.6 * size, bendR = 4.6 * BULK, round = Math.max(ring, 5.6 * BULK), away = Math.max(0, round + 1.1 * BULK - ahead + 1), hub = { x: c.x + f.x * away, z: c.z + f.z * away }, by = Math.max(low, 2.1 * BULK + 0.4);
  const sm = x => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); }, on = (a, q, y) => ({ x: hub.x + Math.cos(a) * q, y: c.y + y, z: hub.z + Math.sin(a) * q });
  const near0 = Math.atan2(-f.z, -f.x), a0 = near0 - SPIRAL * 0.72, pts = [];                 // (so that it is lowest as it goes by before them)
  pts.push(on(a0 - 1.5, round * 1.12, top + 4), on(a0 - 0.75, round * 1.06, top + 1.8));
  const n = 13; for (let i = 0; i <= n; i++) { const u = i / n; pts.push(on(a0 + SPIRAL * u, round, top - 1 + (by - top + 1) * sm(u * 1.28) + (u > 0.8 ? 6 * (u - 0.8) * fit : 0))); }
  const m = 6; for (let i = 1; i <= m; i++) { const u = i / m; pts.push(on(a0 + SPIRAL + CLIMB * u, round, by + 1.2 * fit + (top + 3 - by) * sm(u * 1.02))); }
  const climbed = pts.length, way = new Way([...pts, on(a0 + SPIRAL + CLIMB * 1.16, round * 0.96, top + 4), on(a0 + SPIRAL + CLIMB * 1.3, round * 0.86, top + 4.5)]);
  let head = way.at(0), course = nrm(sub(way.at(1), way.at(0))), turn = 0, k = 0, s = 0, v = 0.7, aimed = null, S1 = 1e9; const lengthTo = i => new Way(pts.slice(0, i)).length;      // (S1: where the dive begins)
  const dive = () => {                                                                     // (chosen while it is still climbing: the line is only carried on, never broken)
    const t = foes()[0], g = t ? { ...t.location } : { ...c }; g.y = groundY(dim, { x: g.x, y: g.y + 1, z: g.z }, 6);
    const last = pts.at(-1), d = nrm({ x: g.x - last.x, y: 0, z: g.z - last.z }), H = sky.y - g.y;
    const at = (b, y) => ({ x: g.x - d.x * b, y, z: g.z - d.z * b }), R = Math.min(bendR, H * 0.7), span = Math.hypot(g.x - last.x, g.z - last.z), T = sky.y + 3;
    const over = []; for (let b = span - 6; b > R + 3; b -= 6) over.push(at(b, T + 0.8)); for (let i = 0; i <= 3; i++) { const w = i / 3 * 1.35; over.push(at(R * (1 - Math.sin(w)) + 0.4, T - R * (1 - Math.cos(w)))); }        // (over the top inside the cloud, on a bend as wide as its body asks; then down)
    S1 = way.length - 1; way.set([...pts, ...over, at(0, g.y + (T - R - g.y) * 0.4), { ...g }, at(-1, g.y - 10), at(-1.5, g.y - 22), at(-1.5, g.y - 34), at(-1.5, g.y - 48), at(-1.5, g.y - 62)]);
    aimed = g; sfx(player, "bw.el_roar", 1, 0.55); for (let i = 0; i < 3; i++) after(i * 3, () => cloudFlash(dim, sky, wide));
  };
  const lowAt = lengthTo(2 + Math.round(n * 0.6)), chooseAt = lengthTo(climbed - 3);
  const fly = () => {
    if (!live()) { D?.remove(); return; }
    if (!D) { D = new Stream(dim, "bw:azure_dragon", way.at(0), { size, joints: 40, joint: 0.5625, dragon: true }); D.gape = 0.5; motes(dim, "jw", "rays", way.at(4), { n: 1, size: 14 * fit, life: 1 }); motes(dim, "jw", "fall", { x: hub.x, y: c.y, z: hub.z }, { n: 110, dur: 6, r: round, h: top * 0.8, v: 2.4, size: 0.42, life: 3.6 }); sfx(player, "bw.el_roar", 1, 0.7); shake(player, 0.6, 0.7); cloudFlash(dim, sky, wide); }
    k++;
    const want = s < lowAt * 0.5 ? 0.98 : s < S1 ? 1.2 : 2.1; v += (want - v) * (s > S1 ? 0.13 : 0.06); s += v * (0.7 + 0.3 * fit);
    // (it swims: a long swell from side to side all down its way, dying out in the dive)
    const p0 = way.at(s + 3), ah = way.at(s + 4.2), d = nrm(sub(ah, p0)), side = nrm({ x: -d.z, y: 0, z: d.x }), A = 0.8 * fit * sm(s / 12) * (1 - sm((s - S1) / 9)), sw = A * Math.sin(s * TAU / 27);
    const aim = { x: p0.x + side.x * sw, y: p0.y + 0.45 * A * Math.sin(s * TAU / 23 + 1), z: p0.z + side.z * sw };
    // (it is not on that line, it goes after it: its head may only turn so much at a time, however the line bends, so nothing in its way is ever sudden)
    const to = nrm(sub(aim, head)), dot = Math.max(-1, Math.min(1, to.x * course.x + to.y * course.y + to.z * course.z)), ang = Math.acos(dot);
    turn += (Math.min(v / bendR, ang * 0.4) - turn) * 0.35; if (ang > 0.002) { const w = Math.min(1, turn / ang), a1 = Math.sin((1 - w) * ang) / Math.sin(ang), a2 = Math.sin(w * ang) / Math.sin(ang); if (Number.isFinite(a1 + a2)) course = nrm({ x: course.x * a1 + to.x * a2, y: course.y * a1 + to.y * a2, z: course.z * a1 + to.z * a2 }); }
    if (len(sub(aim, head)) > 5) s -= v * 0.35; else if (len(sub(aim, head)) < 1.6) s += v * 0.3;
    const p = head = add(head, course, v * (0.7 + 0.3 * fit));
    if (!aimed && s > chooseAt) dive();
    if (aimed && D.gape < 0.95 && s > S1) D.gape += 0.08; else if (!aimed) D.gape = 0.3 + 0.2 * Math.sin(k * 0.11);
    D.go(p); const back = { x: -D.way.x, y: -D.way.y, z: -D.way.z };
    if (aimed && !end && p.y <= aimed.y + 0.6 && s > S1) { end = { x: p.x, y: groundY(dim, { ...p, y: p.y + 1.5 }, 6), z: p.z }; land(end); }
    if (!end) {
      if (k % 3 === 0) foam(dim, "thread", D.body(rnd(0.05, 0.9)), jit(back, 1.0), rnd(1.4, 2.4), rnd(1.5, 3.5), rnd(0.7, 1.0)); if (k % 4 === 1) foam(dim, "fan", p, jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.7), rnd(1.4, 2.2), rnd(2, 4), 0.5);
      if (k % 5 === 0) wire(dim, D.body(rnd(0.1, 0.9)), jit(D.way, 1.2), rnd(1.8, 3.4), 0.28); if (k % 5 === 2) foam(dim, "hook", D.body(rnd(0, 0.5)), jit({ x: 0, y: 0.6, z: 0 }, 1), 1.1, 1.5, 0.8);
      if (k % 12 === 4 && s < S1) elementStroke(dim, "azure", add(p, back, 1.8), D.way, rnd(2.6, 3.3), 0.5, 260, rnd(0, 360), "streak");
      if (k % 4 === 2) motes(dim, "jw", "burst", D.body(rnd(0.02, 0.6)), { n: 7, r: 2.8, size: 0.5, life: 0.9, up: -2 }); if (k % 10 === 7) motes(dim, "jw", "spark", D.body(rnd(0, 0.8)), { n: 6, sp: 10, size: 0.7, life: 0.5 });      // (its passing tears the sea to pieces)
      if (k % 16 === 6) sfx(player, "bw.el_wave", 0.8, 0.7);
      if (k % 4 === 0) for (const e of h.near(p, 3.6)) { h.deal(e, base * 0.6); effect(e, "slowness", 30, 1); }
      // the ground under its low way answers: the sea heaves up after it
      const under = groundY(dim, p, 9), high = p.y - under; if (high < 7.5 && k % 5 === 0 && s < S1) { const g = { x: p.x, y: under, z: p.z }, q = 3.2 + rnd(0, 1.2); sprite(dim, "bw:el_geyser", { ...g, y: g.y + q * 0.49 }, q, 0.85); if (k % 10 === 0) directed(dim, "bw:el_surge", { x: g.x, y: g.y + 1.2, z: g.z }, nrm({ x: D.way.x, y: 0, z: D.way.z }), 6, 0.9); if (k % 10 === 0) { motes(dim, "jw", "wall", g, { n: 6, r0: 1, r1: 4.2, size: 1.3, h: 1.7, life: 0.9 }); motes(dim, "jw", "halo", { ...g, y: g.y + 0.1 }, { n: 1, size: 5, life: 0.7 }); } }
    } else if (k % 4 === 0) {                                                               // (its length pouring down after it: the water thrown up round the place)
      const a = rnd(0, TAU); foam(dim, "crown", { x: end.x + Math.cos(a) * 1.6, y: end.y + 0.6, z: end.z + Math.sin(a) * 1.6 }, { x: 0, y: 1, z: 0 }, rnd(2.0, 2.8), 0, 0.5); foam(dim, "thread", { x: end.x, y: end.y + 1, z: end.z }, { x: Math.cos(a), y: 1.4, z: Math.sin(a) }, 1.8, 6, 0.9);
    }
    if (end && D.body(1).y < end.y - 1) { D.remove(); last(end); return; }                       // (all of it has gone under)
    if (k > 260) { D.remove(); return; }
    after(1, fly);
  };
  after(GATHER, fly);
  const land = g => {
    sfx(player, "bw.el_splash", 1, 0.45); sfx(player, "bw.el_geyser", 1, 0.6); shake(player, 1, 0.8);
    skyStroke(dim, g, sky.y, 2.2, 0.6); after(4, () => skyStroke(dim, g, sky.y, 1.7, 0.5)); play(dim, "ambient.weather.lightning.impact", g, 1.5, 0.7); play(dim, "ambient.weather.thunder", g, 1.2, 0.6);
    seaBurst(dim, g, 8.5 * fit);
    crown(dim, "sea_crown", g, 4 * fit, player); for (let i = 0; i < 3; i++) after(6 + i * 4, () => { const a = Math.atan2(f.z, f.x) + (i - 1) * 1.5, q = 10 * fit; spawn3d(dim, "sea_spout", { x: g.x + Math.cos(a) * q, y: g.y, z: g.z + Math.sin(a) * q }, (1.3 + 0.35 * (i % 2)) * fit, { yaw: rnd(0, 360) }); });      // (the sea goes up in a crown; beyond it, one after another, three spouts)
    grand(dim, "jw", g, 13 * fit, { f, pillar: 0 }); blaze(dim, "jw", { x: g.x, y: g.y + 1.5, z: g.z }, 8 * fit); motes(dim, "jw", "rubble", g, { n: 30, sp: 20, size: 0.8, life: 1.6, lo: 0.8 }); motes(dim, "jw", "vortex", g, { n: 60, dur: 2, r: 7 * fit, h: 14 * fit, w: 260, size: 0.7, life: 1.4, taper: 0.4 });
    for (let i = 0; i < 6; i++) after(2 + i * 2, () => { const a = i * TAU / 6, q = 8.5 * fit; motes(dim, "jw", "pillar", { x: g.x + Math.cos(a) * q, y: g.y, z: g.z + Math.sin(a) * q }, { n: 1, size: 2.4 * fit, h: (6 + 2 * (i % 2)) * fit, life: 1 }); });      // (six columns of the sea go up round it, one after another)
    for (const [t, q] of [[6, 16], [13, 20]]) after(t, () => grand(dim, "jw", g, q * fit, { f, pillar: 0, rays: 0, wall: 18 }));
    try { player.camera.fade({ fadeColor: { red: 0.88, green: 0.95, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.25 } }); } catch { /* */ }
    // the sea stands up all round it, and runs out
    const a0 = rnd(0, TAU); for (let i = 0; i < 6; i++) { const a = a0 + i * TAU / 6, d = { x: Math.cos(a), y: 0, z: Math.sin(a) }, q = 5.4 * fit; after(3 + i % 2 * 2, () => { const y = groundY(dim, { x: g.x + d.x * q, y: g.y + 2, z: g.z + d.z * q }, 6); elementStroke(dim, "azure", { x: g.x + d.x * q, y: y + 2.7 * fit, z: g.z + d.z * q }, d, 3.0 * fit, 1.15, 0, 0, "wall"); }); after(9, () => directed(dim, "bw:el_surge", { x: g.x + d.x * 7, y: g.y + 1.3, z: g.z + d.z * 7 }, d, 7 * fit, 1.0)); }
    for (let i = 0; i < 5; i++) after(5 + i * 3, () => { const a = a0 + i * TAU / 5 + 0.3, q = { x: g.x + Math.cos(a) * 6 * fit, y: g.y, z: g.z + Math.sin(a) * 6 * fit }; q.y = groundY(dim, { x: q.x, y: g.y + 2, z: q.z }, 6); skyBolt(dim, q, Math.max(0.5, (sky.y - 1 - q.y) / 10)); });
    for (const e of h.near({ x: g.x, y: g.y + 1, z: g.z }, 8)) {
      const d = sub(e.location, g), l = Math.hypot(d.x, d.z); h.deal(e, base * (l < 3.5 ? 4 : 2.6)); effect(e, "slowness", 80, 2);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: d.x / l, z: d.z / l } : { x: f.x, z: f.z }, 1.3, 0.8); });
    }
  };
  const last = g => { if (!live()) return; elementStroke(dim, "azure", { ...g, y: g.y + 0.1 }, { x: 0, y: 1, z: 0 }, 9 * fit, 1.8, 0, rnd(0, 360), "flood"); crown(dim, "sea_crown", g, 4.6 * fit, player); grand(dim, "jw", g, 12 * fit, { f, pillar: 1.15 }); motes(dim, "jw", "spark", { ...g, y: g.y + 2 }, { n: 26, sp: 20, size: 0.9, life: 0.9, lo: 0.2 }); motes(dim, "jw", "fall", g, { n: 70, dur: 2.4, r: 11 * fit, h: 12 * fit, v: 2, size: 0.42, life: 3 }); sfx(player, "bw.el_wave", 1, 0.45); shake(player, 0.4, 0.9); cloudFlash(dim, sky, wide, false); after(8, () => play(dim, "ambient.weather.thunder", g, 0.9, 0.5)); };
}
