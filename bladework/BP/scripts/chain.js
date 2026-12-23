// 청룡 연참 (Azure Pursuit): the Azure Dragon weapons' art for sneaking twice. The wielder goes from foe to foe, one after another and very
// fast: pushed along (never moved from place to place) on a running wave, the water of 쉬우 (flow.js) wound tight about the way they go;
// each foe is cut as they go through it, and the sea stands where the cut was. When the last is cut they stop, still; and then,
// one after another in the same order, lightning comes down on every place they cut and the water breaks out of it.
import { action } from "./living.js";
import { skyBolt } from "./descent.js";
import { motes, blaze, grand } from "./motes.js";
import { spawn3d, crown } from "./spectacle.js";
import { Ribbon, foam, add, sub, len, nrm, groundY, solidAt } from "./flow.js";
import { alive, facing, after, now, sfx, shake, effect, hurl, knock, elementStroke, wire, directed, starburst, seaBurst } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a), UP = { x: 0, y: 1, z: 0 };
const REACH = 13, MOST = 8, RUSH = 9, SPEED = 1.75;                       // (how far it looks for the next; how many cuts; ticks one rush may take; blocks a tick)
const POSE = ["tide.c1", "tide.c2", "tide.c3"];
const TILT = [0.5, -0.6, 1.15, -0.15, 0.85, -1.0, 0.25, -0.4];             // (how each cut lies: never twice alike)
const running = new Set();
export const pursuing = player => running.has(player.id);

export function azurePursuit(player, st, h, base) {
  if (running.has(player.id)) return; running.add(player.id);
  const dim = player.dimension, live = () => { try { return alive(player) && player.dimension.id === dim.id; } catch { return false; } };
  const body = e => { const l = e.location; return { x: l.x, y: l.y + 1.0, z: l.z }; }, W = new Ribbon(dim, 0.55), cut = [], count = new Map(); let empty = false;
  W.breaks = a => { if (Math.random() < 0.5) foam(dim, "fan", a.at, add(a.out, UP, 0.5), rnd(0.9, 1.4), rnd(0.8, 2), 0.45); };
  const hold = n => { st.busyUntil = Math.max(st.busyUntil, now() + n); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + n); };
  const clear = (a, b) => { const d = sub(b, a), n = Math.ceil(len(d)); for (let i = 1; i < n; i++) if (solidAt(dim, add(a, d, i / n))) return false; return true; };
  // the next: whoever has been cut least, then whoever is nearest - and can be reached in a straight line
  const next = () => {
    if (cut.length >= MOST) return null; const me = body(player); let best = null, score = 1e9;
    for (const e of h.near(me, REACH)) { if (!alive(e)) continue; const c = count.get(e.id) ?? 0, d = len(sub(body(e), me)); if (c > 1 || Math.abs(e.location.y - player.location.y) > 4) continue; const s = d + c * 100; if (s < score && clear(me, body(e))) { score = s; best = e; } }
    if (best && (count.get(best.id) ?? 0) && cut.length >= 5) return null;                    // (with a few foes each is cut again, up to five cuts in all)
    return best;
  };
  const done = () => { running.delete(player.id); W.end(); };
  sfx(player, "bw.el_wave", 1, 1.1); sfx(player, "bw.draw", 0.9, 0.8); effect(player, "resistance", 140, 2); hold(14);
  const rush = i => {
    if (!live()) { done(); return; }
    const foe = next(); if (i === 0) empty = !foe; if (!foe && (!empty || i >= 3)) { finish(); return; }
    const from = body(player), f0 = facing(player), zig = i % 2 ? 0.45 : -0.45, free = { x: f0.x * Math.cos(zig) - f0.z * Math.sin(zig), y: 0, z: f0.z * Math.cos(zig) + f0.x * Math.sin(zig) };
    // with no one there: three cuts ahead, from side to side
    const goal = () => foe && alive(foe) ? body(foe) : ahead; let ahead = foe ? body(foe) : add(from, free, 5.5), way = nrm({ x: ahead.x - from.x, y: 0, z: ahead.z - from.z }); if (!foe) for (let q = 5.5; q > 1 && !clear(from, ahead); q -= 1) ahead = add(from, free, q - 1);
    hold(RUSH + 8); action(player, st, POSE[i % POSE.length], now()); sfx(player, "bw.el_swish", 1, 1.0 + 0.06 * i); sfx(player, "bw.el_wave", 0.7, 1.15 + 0.05 * i);
    // they look the way they go, when that is well off to the side
    if (foe) try { const y = Math.atan2(-way.x, way.z) * 180 / Math.PI, r = player.getRotation(); let t = y - r.y; while (t > 180) t -= 360; while (t < -180) t += 360; if (Math.abs(t) > 40) player.teleport(player.location, { rotation: { x: 8, y }, keepVelocity: true }); } catch { /* */ }
    // off they go: the wave they leave from, thrown back; the cut they wear, turning about the way they go
    elementStroke(dim, "azure", add(from, way, 0.8), way, 2.2, 0.32, 380, rnd(0, 360), "streak"); { const g0 = { ...from, y: groundY(dim, from, 4) + 0.1 }; motes(dim, "jw", "halo", g0, { n: 1, size: 3.4, life: 0.5 }); motes(dim, "jw", "wall", g0, { n: 7, r0: 0.6, r1: 3, size: 0.9, h: 1, life: 0.6 }); } foam(dim, "crown", { ...from, y: groundY(dim, from, 4) + 0.5 }, UP, 1.7, 0, 0.45);
    for (const s of [1, -1]) foam(dim, "thread", from, { x: -way.x - way.z * 0.5 * s, y: 0.35, z: -way.z + way.x * 0.5 * s }, 1.6, 4, 0.6);
    let k = 0, turn = rnd(0, 6.28), near = 1e9; W.pts = []; const side = { x: -way.z, y: 0, z: way.x };
    const go = () => {
      if (!live()) { done(); return; }
      k++; const me = body(player), g = goal(), d = { x: g.x - me.x, y: 0, z: g.z - me.z }, l = Math.hypot(d.x, d.z), past = l > near + 0.3; near = Math.min(near, l); if (l > 0.6 && !past) way = nrm(d);
      if (l < 1.7 || past || k >= RUSH) { strike(i, foe, g, way, l); return; }
      const p = player.location, step = solidAt(dim, { x: p.x + way.x, y: p.y + 0.3, z: p.z + way.z }), wall = solidAt(dim, { x: p.x + way.x, y: p.y + 1.4, z: p.z + way.z });
      if (wall && k > 1) { strike(i, foe, g, way, l); return; }
      knock(player, way, Math.min(SPEED, 0.5 + l * 0.42), step ? 0.42 : g.y - me.y > 1 ? 0.3 : 0.03);
      // the water wound about them: two points a tick, so the coil is round even at this speed; and the wave they ride
      for (const q of [0.5, 1]) { turn += 0.62; const o = add({ x: side.x * Math.cos(turn), y: 0, z: side.z * Math.cos(turn) }, UP, Math.sin(turn)); W.go(add(add(me, way, SPEED * q + 0.6), o, 1.25), o); }
      const floor = groundY(dim, me, 5); if (me.y - floor < 3) { if (k % 3 === 1) directed(dim, "bw:el_surge", { x: me.x + way.x, y: floor + 1.1, z: me.z + way.z }, way, 5.4, 0.6); foam(dim, "crown", { x: me.x - way.x * 0.8, y: floor + 0.45, z: me.z - way.z * 0.8 }, UP, rnd(1.1, 1.6), 0, 0.45); }
      foam(dim, k % 2 ? "hook" : "fan", me, { x: -way.x + rnd(-0.5, 0.5), y: rnd(0.2, 0.7), z: -way.z + rnd(-0.5, 0.5) }, rnd(0.8, 1.2), rnd(1.5, 3), 0.6);
      for (const e of h.near(me, 1.8)) if (e !== foe && !brushed.has(e.id)) { brushed.add(e.id); h.deal(e, base * 0.5); }      // (whoever stands in the way is wetted by the edge of it)
      after(1, go);
    };
    const brushed = new Set(); go();
  };
  const strike = (i, foe, g, way, l) => {
    // the cut itself: a great wave laid through the foe, its plane turned about the way they go; the next begins before it has fallen
    const s = { x: -way.z, y: 0, z: way.x }, a = TILT[i % TILT.length], n = nrm(add({ x: 0, y: Math.cos(a), z: 0 }, s, Math.sin(a))), hit = foe && alive(foe) && l < 4.2, c = hit ? body(foe) : add(body(player), way, 1.2);
    // (the picture's own right hand is up x normal, which is the way they go, or straight against it: then it is turned round)
    elementStroke(dim, "azure", c, n, 3.3, 0.42, 210, (Math.sin(a) < 0 ? 180 : 0) - 45, i % 3 === 2 ? "great" : "cut");
    after(2, () => elementStroke(dim, "azure", c, nrm(add(n, s, i % 2 ? 0.5 : -0.5)), 2.7, 0.34, i % 2 ? 260 : -260, rnd(0, 360), "twin"));
    wire(dim, add(c, way, -2.2), way, 5.6, 0.26); starburst(dim, c, 1.7, [0.75, 0.92, 1]); motes(dim, "jw", "rays", c, { n: 1, size: 3.4, life: 0.4 }); blaze(dim, "jw", c, 2.2, 0.8); motes(dim, "jw", "fall", { ...c, y: c.y - 1 }, { n: 7, dur: 0.4, r: 2, h: 3, size: 0.26, life: 1.4 });
    for (const q of [0, 1, 2]) foam(dim, ["thread", "hook", "fan"][q], c, add(add(way, UP, rnd(0.1, 0.7)), s, rnd(-0.8, 0.8)), rnd(1.1, 1.6), rnd(4, 7), rnd(0.5, 0.75));
    if (hit) {
      count.set(foe.id, (count.get(foe.id) ?? 0) + 1); h.deal(foe, base * 1.35); effect(foe, "slowness", 60, 4); sfx(player, "bw.clash", 0.7, 1.15 + 0.05 * i); shake(player, 0.25, 0.12);
    } else sfx(player, "bw.swing_heavy", 0.8, 1.2);
    cut.push({ at: { ...c }, foe: hit ? foe : null });
    // on through it: a little past, and the next
    if (!solidAt(dim, add(c, way, 1.6))) knock(player, way, 0.7, 0.05);
    after(3, () => rush(i + 1));
  };
  const finish = () => {
    if (!live()) { done(); return; }
    knock(player, { x: 0, z: 0 }, 0, -0.1); action(player, st, "azure.loose", now()); hold(16); sfx(player, "bw.draw", 1, 0.7); W.end();
    const o = body(player); elementStroke(dim, "azure", { ...o, y: groundY(dim, o, 4) + 0.1 }, UP, 3.4, 0.9, 0, 0, "flood"); motes(dim, "jw", "vortex", { ...o, y: groundY(dim, o, 4) }, { n: 36, dur: 0.8, r: 3, h: 6, w: 420, size: 0.4, life: 0.8 });
    after(9, () => { if (live()) { sfx(player, "bw.el_roar", 0.8, 1.1); shake(player, 0.4, 0.3); } });
    // one place for each foe (where it is now), or each cut in the open air
    const seen = new Set(), spots = cut.filter(q => !q.foe || (!seen.has(q.foe.id) && seen.add(q.foe.id)));
    spots.forEach((q, j) => after(10 + j * 3, () => {
      const at = q.foe && alive(q.foe) ? body(q.foe) : q.at, y = groundY(dim, at, 6), g = { x: at.x, y, z: at.z }; let roof = 15; for (let u = 3; u < 15; u++) if (solidAt(dim, { ...g, y: y + u })) { roof = u; break; }
      skyBolt(dim, g, Math.max(0.35, roof / 10)); seaBurst(dim, g, 2.6); if (j % 2 && j < 5) spawn3d(dim, "sea_spout", g, 0.75, { yaw: rnd(0, 360) }); else if (j < 5) crown(dim, "sea_crown", g, 1.3, player); grand(dim, "jw", g, 5.5, { pillar: 0.95 }); motes(dim, "jw", "rubble", g, { n: 9, sp: 12, size: 0.45, life: 1.1 }); if (live()) shake(player, 0.35, 0.2);
      for (const e of h.near({ ...g, y: y + 1 }, 2.4)) { h.deal(e, base * 1.6); after(1, () => { if (alive(e)) hurl(e, UP, 0, 0.55); }); }
    }));
    after(12, done);
  };
  after(4, () => rush(0));
}
