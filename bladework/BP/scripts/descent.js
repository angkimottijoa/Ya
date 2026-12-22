// 청룡 강림 (Azure Descent): the art modifier + jump with the Azure Dragon's weapons. A thunderhead gathers overhead and opens an
// eye; the Azure Dragon itself (the model, bw:azure_dragon) comes down out of it, wheels round over the field while
// lightning strikes what stands there, climbs, and dives into the ground - and the sea breaks out of it.
import { beastShock, spawn3d } from "./spectacle.js";
import { action } from "./living.js";
import { Stream, foam, add, sub, nrm, len, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl, elementStroke, wire, sprite, starburst, knock } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2;
const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });

/** A bolt out of the sky onto `g`: the model (a leader feeling its way down, the strokes, forks, a burst on the ground), sparks crawling out, the crack and the roll of it. */
export function skyBolt(dim, g, size = 1.5, near = null) {
  spawn3d(dim, "sky_bolt", g, size, { yaw: rnd(0, 360), life: 0.7 });
  after(2, () => {
    starburst(dim, { x: g.x, y: g.y + 0.6, z: g.z }, 4.5 * size / 1.5, [0.8, 0.93, 1]); sprite(dim, "bw:el_static", { x: g.x, y: g.y + 0.5, z: g.z }, 2.2);
    for (let i = 0; i < 5; i++) { const a = i * TAU / 5 + rnd(0, 1); wire(dim, { x: g.x + Math.cos(a) * 1.6, y: g.y + 0.15, z: g.z + Math.sin(a) * 1.6 }, { x: Math.cos(a), y: 0.05, z: Math.sin(a) }, rnd(2.2, 3.6), 0.3); }
    try { dim.playSound("ambient.weather.lightning.impact", g, { volume: 1.2, pitch: rnd(0.9, 1.15) }); dim.playSound("bw.el_zap", g, { volume: 1.2, pitch: rnd(0.7, 0.9) }); } catch { /* */ }
  });
  after(6, () => { try { dim.playSound("ambient.weather.thunder", g, { volume: 0.7, pitch: rnd(0.85, 1.1) }); } catch { /* */ } });
  after(5, () => { for (let i = 0; i < 4; i++) wire(dim, { x: g.x + rnd(-2, 2), y: g.y + rnd(0.1, 1.4), z: g.z + rnd(-2, 2) }, jit({ x: 0, y: 0, z: 0 }, 2), rnd(1.0, 2.0), 0.25); });
  near?.();
}

const CAST = 12, OUT = 16, WHEEL = 62, CLIMB = 14, DIVE = 11, R = 7.5, UP = 17;        // (ticks: the cloud gathers; it wheels; climbs; dives. Blocks: its ring; the cloud's height)
export const DESCENT_TICKS = CAST + OUT + WHEEL + CLIMB + DIVE + 16;
export function azureDescent(player, st, h, base) {
  const dim = player.dimension, f = facing(player), r = rightOf(f), o = { ...player.location };
  const live = () => alive(player) && player.dimension.id === dim.id;
  let ahead = 8; for (let k = 1; k <= 8; k++) if (solidAt(dim, { x: o.x + f.x * k, y: o.y + 1.5, z: o.z + f.z * k })) { ahead = Math.max(2, k - 1); break; }
  const c = { x: o.x + f.x * ahead, y: 0, z: o.z + f.z * ahead }; c.y = groundY(dim, { x: c.x, y: o.y + 2, z: c.z }, 8);
  // under a roof the cloud hangs under it, and all of it is drawn in
  let top = UP; for (let y = 4; y < UP + 3; y++) if (solidAt(dim, { x: c.x, y: c.y + y, z: c.z })) { top = Math.max(5, y - 2.5); break; }
  const fit = Math.min(1, top / UP), ring = R * (0.45 + 0.55 * fit), sky = { x: c.x, y: c.y + top, z: c.z };
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 18); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 14);
  effect(player, "resistance", 60, 2); knock(player, f, 0, 0.35); effect(player, "slow_falling", 20, 0);
  sfx(player, "bw.el_zap", 1, 0.7); sfx(player, "bw.el_wave", 0.8, 0.6);
  spawn3d(dim, "storm_cloud", sky, 2.3 * fit, { yaw: rnd(0, 360), life: 7.6 });
  try { dim.playSound("ambient.weather.thunder", c, { volume: 1, pitch: 0.7 }); } catch { /* */ }
  elementStroke(dim, "azure", { x: o.x, y: o.y + 0.3, z: o.z }, { x: 0, y: 1, z: 0 }, 3.2, 0.5, 340, 0, "great");
  const foes = () => h.near({ x: c.x, y: c.y + 1, z: c.z }, ring + 4).filter(alive);
  // rain out of it while it hangs
  for (let k = CAST; k < DESCENT_TICKS - 14; k += 2) after(k, () => { for (let i = 0; i < 2; i++) { const a = rnd(0, TAU), q = rnd(0, ring + 2); foam(dim, "drop", { x: c.x + Math.cos(a) * q, y: sky.y - 2, z: c.z + Math.sin(a) * q }, { x: 0.05, y: -1, z: 0 }, rnd(0.18, 0.3), rnd(9, 13), 1.1); } });
  // the lightning: on whoever stands there, one after another; on open ground if no one does
  let bolt = 0;
  for (let k = CAST + 6; k < CAST + OUT + WHEEL; k += 7) after(k, () => {
    if (!live()) return;
    const e = foes(), pick = e.length ? e[bolt % e.length] : null; bolt++;
    const a = rnd(0, TAU), q = rnd(2, ring), g = pick ? { ...pick.location } : { x: c.x + Math.cos(a) * q, y: c.y, z: c.z + Math.sin(a) * q }; g.y = groundY(dim, { x: g.x, y: g.y + 1, z: g.z }, 6);
    skyBolt(dim, g, Math.min(1.5, (sky.y - g.y) / 14.5));
    after(2, () => { for (const t of h.near({ x: g.x, y: g.y + 1, z: g.z }, 2.2)) { h.deal(t, base * 0.7); effect(t, "slowness", 30, 2); } });
    if (Math.hypot(g.x - player.location.x, g.z - player.location.z) < 14) shake(player, 0.3, 0.2);
  });
  // the dragon: out of the eye, wheeling down round the field, up again, over, and down
  let D = null, k = 0, end = null, from = null, over = null, a0 = Math.atan2(-f.z, -f.x);
  const sm = x => x * x * (3 - 2 * x);
  const fly = () => {
    if (!live()) { D?.remove(); return; }
    if (!D) { D = new Stream(dim, "bw:azure_dragon", { x: sky.x, y: sky.y + 0.5, z: sky.z }, { size: 0.95 * (0.5 + 0.5 * fit), joints: 40, joint: 0.5625, dragon: true }); D.gape = 0.9; sfx(player, "bw.el_roar", 1, 0.75); shake(player, 0.6, 0.5); }
    k++;
    let p;
    if (k <= OUT + WHEEL) {                                              // (a spiral widening from the eye down to its ring, then round and round)
      const u = sm(Math.min(1, k / (OUT + 10))), a = a0 + 0.155 * k + 0.0006 * k * k, low = 3.6 * (0.5 + 0.5 * fit);
      const y = sky.y + (c.y + low - sky.y) * sm(Math.min(1, k / (OUT + 22))) + 1.0 * fit * Math.sin(k * 0.16);
      p = { x: c.x + Math.cos(a) * ring * u, y, z: c.z + Math.sin(a) * ring * u };
      if (k === OUT + WHEEL) from = null;
    } else if (k <= OUT + WHEEL + CLIMB) {                               // (it lifts out of the ring, on the way it was going, up to the eye again)
      from ??= { p: { ...D.head }, way: { ...D.way } };
      const u = (k - OUT - WHEEL) / CLIMB, apex = { x: c.x, y: sky.y - 2.5, z: c.z }, m = add(from.p, from.way, 7 * fit); m.y += 3 * fit;
      p = { x: (1 - u) ** 2 * from.p.x + 2 * u * (1 - u) * m.x + u * u * apex.x, y: (1 - u) ** 2 * from.p.y + 2 * u * (1 - u) * m.y + u * u * apex.y, z: (1 - u) ** 2 * from.p.z + 2 * u * (1 - u) * m.z + u * u * apex.z };
      over = null; D.gape = 0.2;
    } else {                                                             // (and over, straight down on the nearest of them)
      if (!over) { const t = foes()[0]; over = { p: { ...D.head }, way: { ...D.way }, to: t ? { ...t.location } : { ...c } }; over.to.y = groundY(dim, { x: over.to.x, y: over.to.y + 1, z: over.to.z }, 6); sfx(player, "bw.el_roar", 1, 0.6); }
      const u = (k - OUT - WHEEL - CLIMB) / DIVE; D.gape = 1;
      if (u <= 1) { const m = add(over.p, over.way, 5 * fit); m.y = Math.min(sky.y - 1, m.y + 1.5); const e = u ** 1.25; p = { x: (1 - e) ** 2 * over.p.x + 2 * e * (1 - e) * m.x + e * e * over.to.x, y: (1 - e) ** 2 * over.p.y + 2 * e * (1 - e) * m.y + e * e * (over.to.y + 0.3), z: (1 - e) ** 2 * over.p.z + 2 * e * (1 - e) * m.z + e * e * over.to.z }; }
      else { end ??= land(over.to); p = add(D.head, { x: D.way.x * 0.4, y: -1, z: D.way.z * 0.4 }, 1.7); }
    }
    D.go(p);
    const back = { x: -D.way.x, y: -D.way.y, z: -D.way.z };
    if (!end) {
      foam(dim, "scatter", p, jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(1.4, 2.3), rnd(2, 5), rnd(0.45, 0.65)); if (k % 2) foam(dim, "drop", p, jit(back, 1), rnd(0.3, 0.5), rnd(4, 8), 0.8);
      if (k % 2 === 0) { const q = D.body(rnd(0.1, 0.9)); wire(dim, q, jit(D.way, 1.4), rnd(1.6, 3.2), 0.28); if (k % 4 === 0) foam(dim, "mist", q, jit({ x: 0, y: -0.3, z: 0 }, 1), rnd(1.4, 2.2), 0.8, 0.7); }
      if (k % 9 === 4) elementStroke(dim, "azure", add(p, back, 1.5), D.way, rnd(2.4, 3.2), 0.4, 340, rnd(0, 360), k % 2 ? "great" : "streak");
      if (k % 14 === 6) sfx(player, "bw.el_wave", 0.7, 0.8);
      if (k > OUT && k < OUT + WHEEL && k % 4 === 0) for (const e of h.near(p, 3.4)) { h.deal(e, base * 0.5); effect(e, "slowness", 30, 1); }
      // the ground under its ring answers: breakers running round after it
      if (k > OUT + 8 && k < OUT + WHEEL && k % 5 === 0) { const g = { x: p.x, y: c.y + 0.1, z: p.z }; foam(dim, "crown", g, { x: 0, y: 1, z: 0 }, rnd(1.2, 1.9), 0, 0.45); foam(dim, "lace", g, D.way, rnd(1.6, 2.4), 0, 1.1); foam(dim, "fan", g, add(D.way, { x: 0, y: 0.8, z: 0 }), rnd(1.3, 1.9), 3, 0.45); }
    }
    if (k > OUT + WHEEL + CLIMB + DIVE + 13) { D.remove(); return; }
    after(1, fly);
  };
  after(CAST, fly);
  const land = g => {
    sfx(player, "bw.el_splash", 1, 0.5); sfx(player, "bw.el_geyser", 1, 0.7); shake(player, 1, 0.6);
    beastShock(dim, "azure", g, 8);
    try { player.camera.fade({ fadeColor: { red: 0.85, green: 0.95, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0.04, fadeOutTime: 0.22 } }); } catch { /* */ }
    for (let i = 0; i < 5; i++) after(1 + i * 2, () => { const a = i * TAU / 5 + 0.3, q = { x: g.x + Math.cos(a) * 5 * fit, y: g.y, z: g.z + Math.sin(a) * 5 * fit }; q.y = groundY(dim, { x: q.x, y: g.y + 2, z: q.z }, 6); skyBolt(dim, q, 1.25 * fit); });
    for (let i = 0; i < 26; i++) { const a = rnd(0, TAU), d = { x: Math.cos(a), y: rnd(0.4, 2), z: Math.sin(a) }; foam(dim, ["scatter", "drop", "puff", "drop"][i % 4], add({ x: g.x, y: g.y + 0.5, z: g.z }, d, 0.8), d, i % 2 ? rnd(0.3, 0.5) : rnd(1.6, 2.6), rnd(4, 11), rnd(0.6, 1)); }
    for (const e of h.near({ x: g.x, y: g.y + 1, z: g.z }, 8)) {
      const d = sub(e.location, g), l = Math.hypot(d.x, d.z); h.deal(e, base * (l < 3.5 ? 4 : 2.6)); effect(e, "slowness", 80, 2);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: d.x / l, z: d.z / l } : { x: f.x, z: f.z }, 1.3, 0.8); });
    }
    return true;
  };
}
