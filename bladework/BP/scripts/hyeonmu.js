// The Black Tortoise (현무), the Tortoise's Shield: it holds, and what strikes it breaks. Three arts, all of them the beast itself:
//
//   serpentHunt  (modifier + attack) 사신독굴 - the serpent off its back winds about the wielder, who goes where they like; it strikes
//                out at whoever comes near, one after another, poisoning them, and comes back, while they fight on beside it; at the end it goes
//                into the ground under the last of them and comes up through it in a thicket of jade.
//   shellDome    (the key twice)     천수진 - its shell raised over the wielder and their friends, going where they go: nothing pushes
//                in, foes are thrown back by three waves of it, and at the end the plates are flung outward.
//   tortoiseFall (modifier + jump)   현무붕지 - it heaves up out of black water, stamps, and its shell comes up as a mountain, which the serpent crushes.
//
// The models: tools/spectacle3d.py (black_serpent, black_tortoise, jade_spires, shell_dome, shell_shock).
import { spawn3d, beastShock, yawOf, colossus } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, add, sub, len, nrm, cross, groundY, solidAt } from "./flow.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, starburst, streak, ring, embers, plant } from "./util.js";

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

const HEAVE = 14, STAMP = 18, REACH = 8, TOWER = HEAVE + STAMP + 18;                 // (ticks: the ground sinks; it is up and brings its feet down; the mountain begins to rise)
/**
 * The ground sinks a little, and black water comes up through it from both sides. Out of the water heaves the Tortoise, as big as a hall, rears, and stamps: spires run out ahead of it. Where the
 * last of them breaks the ground the whole of its shell comes up, a mountain of six-sided pillars, and whatever stood there with it; the Serpent, freed off its back, winds up round that mountain
 * and draws tight, and tighter - until it splits from top to bottom, and goes down again under the black water.
 */
export function tortoiseFall(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => alive(player) && player.dimension.id === dim.id;
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + HEAVE + STAMP + 6); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + HEAVE + STAMP + 6);
  effect(player, "resistance", 100, 3); plant(player, HEAVE + STAMP + 12);
  let room = 30; for (let k = 2; k <= 30; k++) if (solidAt(dim, { x: g.x + f.x * k, y: g.y + 2.5, z: g.z + f.z * k })) { room = Math.max(5, k - 1); break; }      // (indoors all of it is drawn in)
  const fit = Math.max(0.4, Math.min(1, room / 30)), at = (a, b = 0) => { const p = add(add(g, f, a * fit), r, b * fit); p.y = onGround(dim, p, 7).y; return p; }, seat = at(9.5), peak = at(25), JB = "jw";
  const jade = (p, n, s) => { for (let i = 0; i < n; i++) embers(dim, { x: p.x + rnd(-s, s), y: p.y + rnd(0, s), z: p.z + rnd(-s, s) }, i % 3 ? JADE : i % 2 ? PALE : DEEP); };
  // the omen: it sinks, and the black water comes
  sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.el_wave", 0.9, 0.35); shake(player, 0.5, 1.6);
  for (let k = 0; k < 3; k++) after(1 + k * 5, () => { if (!live()) return; motes(dim, JB, "ring", at(9), { n: 24, r0: 16 * fit, r1: 2, size: 0.45, life: 1.1, h: 0.3 }); jade(at(6 + 4 * k), 5, 3); });
  for (const q of [1, -1]) after(q > 0 ? 3 : 6, () => { if (live()) colossus(dim, "black_wave", at(15, 16 * q), 2.3 * fit, { x: -r.x * q + f.x * 0.25, z: -r.z * q + f.z * 0.25 }, 7.4); });
  after(HEAVE, () => {                                       // it rises
    if (!live()) return; spawn3d(dim, "black_tortoise", seat, 2.7 * fit, { yaw: yawOf(f) }); sfx(player, "bw.el_roar", 1, 0.4); sfx(player, "bw.el_geyser", 1, 0.45); shake(player, 0.9, 0.7); grand(dim, JB, seat, 9 * fit); motes(dim, JB, "burst", seat, { n: 34, r: 9 * fit, size: 0.55, life: 1.3, lo: 0.6, up: -8 });
    for (const e of h.near(seat, 6 * fit)) { h.deal(e, base * 0.7); hurl(e, f, 0.6, 0.6); }
  });
  after(HEAVE + STAMP, () => {                                // it stamps
    if (!live()) return; const toe = at(15.5);
    beastShock(dim, "tortoise", toe, 11 * fit); after(3, () => beastShock(dim, "tortoise", toe, 16 * fit)); grand(dim, JB, toe, 13 * fit); motes(dim, "jt", "rubble", toe, { n: 26, sp: 16, size: 0.55, life: 1.5, lo: 0.7 }); starburst(dim, add(toe, { x: 0, y: 1, z: 0 }), 9, PALE); shake(player, 1.3, 0.7); sfx(player, "bw.clash", 1, 0.3); sfx(player, "bw.el_shatter", 1, 0.4);
    try { dim.playSound("random.explode", toe, { volume: 0.9, pitch: 0.5 }); } catch { /* */ }
    for (const e of h.near(toe, 8 * fit)) { h.deal(e, base * 1.6); const q = e; after(1, () => { if (alive(q)) hurl(q, f, 0.6, 0.8); }); }
    // the ground runs up on from its feet in spires, by twos, each pair a little greater than the last
    const struck = new Set();
    for (let i = 0; i < REACH; i++) after(2 + i * 2, () => {
      if (!live()) return; const p = at(16 + 1.1 * i, (i % 2 ? 1 : -1) * (2.2 + 0.7 * i)); if (solidAt(dim, { ...p, y: p.y + 2.6 }) || Math.abs(p.y - g.y) > 6) return;
      spawn3d(dim, "jade_spires", p, (0.8 + 0.12 * i) * fit, { yaw: yawOf(f) + rnd(-24, 24) }); motes(dim, "jt", "rubble", p, { n: 8, sp: 9, size: 0.4, life: 1.1, lo: 0.6 }); jade(p, 3, 1.4); sfx(player, "bw.el_shatter", 0.7, 0.75 - 0.04 * i);
      for (const e of h.near({ ...p, y: p.y + 1 }, 3 * fit)) { if (struck.has(e.id)) continue; struck.add(e.id); h.deal(e, base * 1.1); effect(e, "slowness", 60, 2); const q = e; after(1, () => { if (alive(q)) hurl(q, f, 0.35, 0.8); }); }
    });
  });
  const held = () => h.near({ ...peak, y: peak.y + 2 }, 13 * fit).filter(alive);
  after(TOWER, () => {                                       // the mountain; and the serpent round it
    if (!live()) return; const Z = 2.5 * fit, SZ = 3.7 * fit, foot = 6.4 * Z; colossus(dim, "jade_mount", peak, Z, f, 11); sfx(player, "bw.el_roar", 1, 0.3); sfx(player, "bw.el_shatter", 1, 0.35); shake(player, 1, 1.3);
    for (let k = 0; k < 4; k++) after(1 + k * 5, () => { grand(dim, "jt", peak, (8 + 3 * k) * fit); motes(dim, JB, "burst", peak, { n: 26, r: 11 * fit, size: 0.5, life: 1.2, lo: 0.6, up: -7 }); jade(peak, 5, 6); });
    for (const q of [1, -1]) after(q > 0 ? 8 : 12, () => { if (live()) colossus(dim, "black_wave", at(30, 19 * q), 2.4 * fit, { x: -f.x - r.x * q * 0.35, z: -f.z - r.z * q * 0.35 }, 7.4); });      // (the black sea stands up behind it)
    for (const e of held()) { h.deal(e, base * 1.8); effect(e, "slowness", 90, 3); const q = e; after(1, () => { if (alive(q)) hurl(q, { x: 0, z: 0 }, 0, 1.15); }); }
    const a0 = Math.atan2(-f.z, -f.x) - 1.2, way = u => { const a = a0 + u * 8.5, tight = u < 0.55 ? 1 : 1 - 0.10 * Math.min(1, (u - 0.55) / 0.2), y = -3 + 9.4 * Z * u; return { x: peak.x + Math.cos(a) * foot * (1.10 - 0.80 * u) * tight, y: peak.y + y, z: peak.z + Math.sin(a) * foot * (1.10 - 0.80 * u) * tight }; };
    const D = new Stream(dim, "bw:black_serpent", way(0), { size: SZ, joints: 36, joint: 0.5, dragon: true }); D.gape = 0.4; let k = 0; const CLIMB = 46, HOLD = 62;
    const step = () => {
      if (!live()) { D.remove(); return; } k++;
      if (k <= CLIMB) D.go(way(0.02 + 0.98 * k / CLIMB)); else if (k <= HOLD) { D.gape = 1; const a = a0 + 8.5 + (k - CLIMB) * 0.075, t = way(1), R = Math.hypot(t.x - peak.x, t.z - peak.z); D.go({ x: peak.x + Math.cos(a) * R, y: t.y + 0.12 * (k - CLIMB), z: peak.z + Math.sin(a) * R }); } else { const w = nrm({ x: D.way.x, y: -1.1, z: D.way.z }); D.go(add(D.head, w, 1.3)); if (k > HOLD + 24) { D.remove(); return; } }
      if (k % 12 === 0 && k <= HOLD) { sfx(player, "bw.el_shatter", 0.8, 0.6); shake(player, 0.4, 0.25); motes(dim, "jt", "rubble", { ...peak, y: peak.y + 3 }, { n: 12, sp: 12, size: 0.45, life: 1.4, lo: 0.2 }); for (const e of held()) { h.deal(e, base * 0.35); effect(e, "poison", 80, 1); } }      // (it draws tight)
      if (k % 4 === 0) embers(dim, D.body(rnd(0, 0.8)), k % 8 ? JADE : DEEP);
      after(1, step);
    };
    after(6, step); after(24, () => { if (live()) sfx(player, "bw.el_roar", 0.9, 1.2); });
    after(64, () => {                                        // it splits
      if (!live()) return; sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.clash", 1, 0.3); try { dim.playSound("random.explode", peak, { volume: 1, pitch: 0.45 }); } catch { /* */ } shake(player, 1.4, 0.9);
      for (let y = 0; y < 4; y++) after(1 + y, () => blaze(dim, "jt", { ...peak, y: peak.y + (14 - 4 * y) * fit }, 5 * fit)); starburst(dim, { ...peak, y: peak.y + 8 * fit }, 14 * fit, PALE); beastShock(dim, "tortoise", peak, 15 * fit); grand(dim, "jt", peak, 17 * fit); jade(peak, 12, 8);
      for (const e of held()) { h.deal(e, base * 1.8); const d = sub(e.location, peak), l = Math.hypot(d.x, d.z) || 1, q = e; after(1, () => { if (alive(q)) hurl(q, { x: d.x / l, z: d.z / l }, 0.9, 0.7); }); }
      for (const q of [1, -1]) after(4 + q, () => { if (live()) colossus(dim, "black_wave", at(21, 17 * q), 1.8 * fit, { x: -r.x * q, z: -r.z * q }, 7.4); });      // (and the water closes over it)
      for (let y = 0; y < 4; y++) after(16 + y * 8, () => { grand(dim, JB, peak, (15 - 2 * y) * fit); motes(dim, JB, "ring", peak, { n: 24, r0: (15 - 2 * y) * fit, r1: 1, size: 0.45, life: 1.2, h: 0.4 }); jade(peak, 5, 5); });
    });
  });
}
