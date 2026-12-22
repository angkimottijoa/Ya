// The Black Tortoise (현무), the Tortoise's Shield: it holds, and what strikes it breaks. Three arts, all of them the beast itself:
//
//   serpentHunt  (modifier + attack) 사신독굴 - the serpent off its back winds about the wielder, who goes where they like; it strikes
//                out at whoever comes near, one after another, poisoning them, and comes back, while they fight on beside it; at the end it goes
//                into the ground under the last of them and comes up through it in a thicket of jade.
//   shellDome    (the key twice)     천수진 - its shell raised over the wielder and their friends, going where they go: nothing pushes
//                in, foes are thrown back by three waves of it, and at the end the plates are flung outward.
//   tortoiseFall (modifier + jump)   현무붕지 - it heaves up out of the ground under them, rears, and brings its forefeet down: spires run
//                ahead through the ground, throwing up whatever stands there.
//
// The models: tools/spectacle3d.py (black_serpent, black_tortoise, jade_spires, shell_dome, shell_shock).
import { spawn3d, beastShock, yawOf } from "./spectacle.js";
import { action } from "./living.js";
import { Stream, add, sub, len, nrm, cross, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, starburst, streak, ring, embers } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2;
const JADE = [0.35, 0.95, 0.7], PALE = [0.8, 1, 0.92], DEEP = [0.08, 0.4, 0.3];
const face3 = p => ({ ...facing(p), y: 0 });
const onGround = (dim, p, deep = 5) => ({ x: p.x, y: groundY(dim, { x: p.x, y: p.y + 1.2, z: p.z }, deep), z: p.z });

/** The shell-plates a bash of the shield throws up before it: standing (`flat` false) or along the ground. */
export function shellBash(player, { size = 0.32, dist = 1.9, y = 1.1, tilt = 90 } = {}) {
  const f = facing(player), o = player.location, at = { x: o.x + f.x * dist, y: o.y + y, z: o.z + f.z * dist };
  spawn3d(player.dimension, "shell_shock", at, size, { yaw: yawOf(f), pitch: tilt });
  starburst(player.dimension, at, 1.6, PALE); for (let i = 0; i < 3; i++) embers(player.dimension, at, i ? JADE : PALE);
  sfx(player, "bw.clash", 0.8, 0.6);
}

const hunts = new Map();                                             // (who has one out: calling it again only lets it stay longer)

const HUNT = 96;
export function serpentHunt(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, run = { until: HUNT };
  if (hunts.has(player.id)) { hunts.get(player.id).until += HUNT; return; } hunts.set(player.id, run);
  const mid = () => { const l = player.location; return { x: l.x, y: l.y + 1.0, z: l.z }; };
  const f0 = face3(player), g0 = onGround(dim, player.location); let k = 0, ang = Math.atan2(f0.z, f0.x) + Math.PI, prey = null, since = 0, speed = 0.6, c = mid(), gape = 0;
  const from = { x: g0.x + Math.cos(ang) * 1.6, y: g0.y - 0.6, z: g0.z + Math.sin(ang) * 1.6 };
  const D = new Stream(dim, "bw:black_serpent", from, { size: 0.36, joints: 36, joint: 0.5, dragon: true }), hits = new Map(), order = new Map();
  spawn3d(dim, "shell_shock", g0, 0.5, { yaw: rnd(0, 360) });
  effect(player, "resistance", HUNT + 20, 1); effect(player, "speed", HUNT, 0); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 10);
  sfx(player, "bw.el_roar", 0.8, 1.3); sfx(player, "bw.el_shatter", 0.8, 0.6); shake(player, 0.35, 0.25);
  const bite = (e, dmg) => { h.deal(e, dmg); effect(e, "poison", 80, 1); effect(e, "slowness", 40, 1); hits.set(e.id, k); order.set(e.id, (order.get(e.id) ?? 0) + 1); const l = e.location, at = { x: l.x, y: l.y + 1, z: l.z }; starburst(dim, at, 2.0, PALE); starburst(dim, at, 1.3, JADE); streak(dim, at, D.way, 3.2, JADE); for (let i = 0; i < 4; i++) embers(dim, at, i % 2 ? JADE : DEEP); sfx(e, "bw.hit", 1, 0.8); };
  const finish = () => {
    hunts.delete(player.id);
    // down into the ground, and up again under the last of them
    let left = 9; const into = D.way;
    const dive = () => { if (!live()) { D.remove(); return; } D.emerge = 99; D.go(add(D.head, nrm({ x: into.x * 0.5, y: -1, z: into.z * 0.5 }), 0.9)); if (--left > 0) after(1, dive); else D.remove(); };
    const foes = h.near(mid(), 11).filter(alive).sort((a, b) => (order.get(b.id) ?? 0) - (order.get(a.id) ?? 0)), f = face3(player), at = foes[0] ? { ...foes[0].location } : add(player.location, f, 4.5);
    sfx(player, "bw.el_shatter", 0.7, 0.5); dive();
    after(9, () => {
      if (!live()) return; const g = onGround(dim, foes[0] && alive(foes[0]) ? foes[0].location : at);
      spawn3d(dim, "jade_spires", g, 1.35, { yaw: yawOf(f) }); beastShock(dim, "tortoise", g, 4.2); shake(player, 0.9, 0.45); sfx(player, "bw.el_shatter", 1, 0.55); sfx(player, "bw.el_roar", 1, 0.8);
      const U = new Stream(dim, "bw:black_serpent", { ...g, y: g.y - 1.5 }, { size: 0.5, joints: 36, joint: 0.5, dragon: true }); U.gape = 1; let q = 0; const a0 = rnd(0, TAU);
      const rise = () => { q++; if (!live() || q > 40) { U.remove(); return; }                                // (it winds up round the spires, looks about, and sinks back)
        const a = a0 + q * 0.42, R = q < 22 ? 1.5 - 0.03 * q : 0.85, y = q < 22 ? -1 + q * 0.27 : 4.9 - (q - 22) * 0.42; U.gape = q < 24 ? 0.9 : 0.3; U.go({ x: g.x + Math.cos(a) * R, y: g.y + y, z: g.z + Math.sin(a) * R }); after(1, rise); };
      rise();
      for (const e of h.near(g, 4.6)) { h.deal(e, base * 2.4); effect(e, "poison", 120, 2); const o = sub(e.location, g), l = Math.hypot(o.x, o.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: o.x / l * 0.4, z: o.z / l * 0.4 }, 0.5, 0.95); }); }
    });
  };
  const step = () => {
    if (!live()) { D.remove(); hunts.delete(player.id); return; }
    k++; const m = mid(); c = add(c, sub(m, c), 0.6);
    if (k >= run.until) { finish(); return; }
    if (!prey && k > 14) { prey = h.near(m, 7.5).filter(e => alive(e) && (hits.get(e.id) ?? -99) < k - 22).sort((a, b) => (order.get(a.id) ?? 0) - (order.get(b.id) ?? 0) || len(sub(a.location, D.head)) - len(sub(b.location, D.head)))[0] ?? null; since = 0; if (prey) sfx(player, "bw.el_swish", 0.9, 0.7); }
    if (prey && (!alive(prey) || ++since > 16 || len(sub(prey.location, m)) > 10)) prey = null;
    if (prey) {                                                       // out at them, jaws wide, right through, and round again
      const l = prey.location, to = { x: l.x, y: l.y + 1, z: l.z }, d = sub(to, D.head); gape = Math.min(1, gape + 0.25); speed = Math.min(1.15, speed + 0.12);
      const way = nrm(add(D.way, sub(nrm(d), D.way), since > 8 ? 0.6 : 0.4)); D.gape = gape; D.go(add(D.head, way, speed));
      if (len(d) < 1.5) { bite(prey, base * 0.8); const e = prey; after(1, () => { if (alive(e)) hurl(e, { x: way.x, z: way.z }, 0.5, 0.35); }); prey = null; }
    } else {                                                          // about the wielder, low to high and back, close enough to be a wall
      gape = Math.max(0, gape - 0.15); ang += 0.27; const R = 1.95 + 0.25 * Math.sin(k * 0.13), want = { x: c.x + Math.cos(ang) * R, y: c.y + 0.25 + 0.75 * Math.sin(k * 0.16), z: c.z + Math.sin(ang) * R }, d = sub(want, D.head), l = len(d);
      speed = Math.max(0.5, Math.min(1.1, l)); D.gape = gape; D.go(add(D.head, nrm(add(D.way, sub(nrm(d), D.way), 0.75)), Math.min(l, speed)));
      for (const e of h.near(m, 2.7)) if ((hits.get(e.id) ?? -99) < k - 14) { bite(e, base * 0.45); const o = sub(e.location, m), q = Math.hypot(o.x, o.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: o.x / q, z: o.z / q }, 0.7, 0.25); }); }
    }
    if (k % 3 === 0) embers(dim, D.body(rnd(0, 0.7)), k % 2 ? JADE : DEEP); if (k % 11 === 5) sfx(player, "bw.el_swish", 0.4, 0.6);
    after(1, step);
  };
  after(1, step);
}

const DOME = 104;
export function shellDome(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, R = 3.6; let k = 0;
  const g = () => ({ ...player.location }); let at = g(); const ent = spawn3d(dim, "shell_dome", at, R / 3.5, { yaw: rnd(0, 360) });
  st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 20); sfx(player, "bw.el_chill", 1, 0.6); sfx(player, "bw.clash", 1, 0.5); shake(player, 0.4, 0.3);
  const wave = i => { const q = onGround(dim, player.location); beastShock(dim, "tortoise", q, 5 + i * 0.6); sfx(player, "bw.el_shatter", 0.9, 0.6 + i * 0.1); shake(player, 0.5, 0.3);
    for (const e of h.near({ ...q, y: q.y + 1 }, 6 + i * 0.6)) { h.deal(e, base * 0.8); effect(e, "slowness", 60, 1); const o = sub(e.location, q), l = Math.hypot(o.x, o.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: o.x / l, z: o.z / l }, 1.2, 0.4); }); } };
  for (const [i, t] of [8, 22, 36].entries()) after(t, () => { if (live()) wave(i); });
  const step = () => {
    if (!live()) { try { if (ent?.isValid) ent.remove(); } catch { /* gone */ } return; }
    k++; const p = player.location; at = add(at, sub(p, at), 0.7);                                             // (it goes with them)
    if (k < DOME - 4) try { if (ent?.isValid) ent.teleport(at); } catch { /* gone */ }
    if (k % 5 === 1 && k < DOME) for (const q of [player, ...friends(player, R + 0.4)]) { effect(q, "resistance", 12, 3); if (k % 20 === 1) effect(q, "regeneration", 40, 1); }
    if (k % 3 === 0) for (const e of h.near({ x: p.x, y: p.y + 1, z: p.z }, R + 0.5)) { const o = sub(e.location, p), l = Math.hypot(o.x, o.z) || 1; try { hurl(e, { x: o.x / l, z: o.z / l }, 0.55, 0.12); } catch { /* */ } if (k % 12 === 0) h.deal(e, base * 0.25); }      // (nothing stays inside it)
    if (k % 6 === 0) { const a = rnd(0, TAU), v = rnd(0.2, 1.2); embers(dim, { x: p.x + Math.cos(a) * Math.cos(v) * R, y: p.y + Math.sin(v) * R, z: p.z + Math.sin(a) * Math.cos(v) * R }, k % 4 ? JADE : PALE); }
    if (k === DOME) {                                                                                           // flung open: a fence of spires round where they stand
      const q = onGround(dim, p); sfx(player, "bw.el_shatter", 1, 0.8); sfx(player, "bw.el_roar", 0.9, 0.7); shake(player, 0.9, 0.5); beastShock(dim, "tortoise", q, 6);
      for (let i = 0; i < 5; i++) { const a = i * TAU / 5 + rnd(-0.2, 0.2), w = { x: Math.cos(a), z: Math.sin(a) }; after(1 + i, () => spawn3d(dim, "jade_spires", onGround(dim, { x: q.x + w.x * 4.6, y: q.y, z: q.z + w.z * 4.6 }), 0.72, { yaw: yawOf(w) })); }
      for (const e of h.near({ ...q, y: q.y + 1 }, 7)) { h.deal(e, base * 1.8); const o = sub(e.location, q), l = Math.hypot(o.x, o.z) || 1; after(1, () => { if (alive(e)) hurl(e, { x: o.x / l, z: o.z / l }, 1.3, 0.75); }); }
      return;
    }
    after(1, step);
  };
  after(1, step);
}
/** The other players within `r` of this one. */
function friends(player, r) { try { return player.dimension.getPlayers({ location: player.location, maxDistance: r }).filter(q => q.id !== player.id); } catch { return []; } }

const STAMP = 18, REACH = 7;
export function tortoiseFall(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => alive(player) && player.dimension.id === dim.id;
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + STAMP + 4); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + STAMP + 6);
  effect(player, "resistance", 50, 3); effect(player, "slow_falling", 30, 0); knock(player, { x: -f.x, z: -f.z }, 0.35, 0.75);
  sfx(player, "bw.el_shatter", 1, 0.4); shake(player, 0.6, 0.6);
  const seat = add(g, f, 1.6); seat.y = onGround(dim, seat).y;
  after(2, () => { if (!live()) return; spawn3d(dim, "black_tortoise", seat, 1.5, { yaw: yawOf(f) }); sfx(player, "bw.el_roar", 1, 0.5); for (const e of h.near(seat, 4)) { h.deal(e, base * 0.7); hurl(e, f, 0.5, 0.6); } });
  after(STAMP + 2, () => {
    if (!live()) return;
    const toe = add(seat, f, 3.6); toe.y = onGround(dim, toe).y; beastShock(dim, "tortoise", toe, 6.5); shake(player, 1.2, 0.6); sfx(player, "bw.clash", 1, 0.35); sfx(player, "bw.el_shatter", 1, 0.45);
    try { dim.playSound("random.explode", toe, { volume: 0.8, pitch: 0.6 }); } catch { /* */ }
    for (const e of h.near(toe, 5)) { h.deal(e, base * 1.6); const q = e; after(1, () => { if (alive(q)) hurl(q, f, 0.5, 0.8); }); }
    // the ground runs up ahead of it in spires, each a little greater than the last, stopped only by a wall or a drop
    const struck = new Set(); let y = toe.y;
    for (let i = 0; i < REACH; i++) after(2 + i * 2, () => {
      if (!live() || y === null) return; const side = (i % 2 ? 1 : -1) * rnd(0.3, 1.1) * (i < REACH - 1 ? 1 : 0), p = add(add(toe, f, 2.2 + i * 2.1), r, side); p.y = groundY(dim, { x: p.x, y: y + 2.2, z: p.z }, 7);
      if (solidAt(dim, { x: p.x, y: y + 2.6, z: p.z }) || Math.abs(p.y - y) > 3) { y = null; return; } y = p.y; const last = i === REACH - 1;
      spawn3d(dim, "jade_spires", p, last ? 1.7 : 0.6 + 0.1 * i, { yaw: yawOf(f) + rnd(-14, 14) }); ring(dim, { ...p, y: p.y + 0.1 }, last ? 18 : 9, last ? 3.6 : 1.8, 0.45, JADE); if (last) beastShock(dim, "tortoise", p, 5); sfx(player, "bw.el_shatter", last ? 1 : 0.6, last ? 0.5 : 0.7 + 0.05 * i);
      for (const e of h.near({ ...p, y: p.y + 1 }, last ? 4.2 : 2.6)) { if (struck.has(e.id) && !last) continue; struck.add(e.id); h.deal(e, base * (last ? 1.8 : 1.1)); effect(e, "slowness", 50, 2); const q = e; after(1, () => { if (alive(q)) hurl(q, f, 0.25, last ? 1.15 : 0.95); }); }
    });
  });
}
