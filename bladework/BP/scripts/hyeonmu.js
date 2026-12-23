// The Black Tortoise (현무), the Tortoise's Shield: it holds, and what strikes it breaks. Three arts, all of them the beast itself:
//
//   serpentHunt  (modifier + attack) 사신독굴 - the serpent off its back winds about the wielder, who goes where they like; it strikes
//                out at whoever comes near, one after another, poisoning them, and comes back, while they fight on beside it; at the end it goes
//                into the ground under the last of them and comes up through it in a thicket of jade.
//   shellDome    (the key twice)     천수진 - its shell raised over the wielder and their friends, going where they go: nothing pushes
//                in, foes are thrown back by three waves of it, and at the end the plates are flung outward.
//   tortoiseFall (modifier + jump)   현무붕지 - it the serpent closes a ring on them, a shell closes over them and gets up, and the serpent and then all its weight come down.
//
// The models: tools/spectacle3d.py (black_serpent, black_tortoise, jade_spires, shell_dome, shell_shock).
import { spawn3d, beastShock, yawOf, colossus } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, Way, add, sub, len, nrm, cross, groundY, solidAt } from "./flow.js";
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

const LID = 24, DOWN = LID + 93;                                      // (ticks: the plates begin to rise; the Tortoise comes down with all its weight: colossus3d.py shell_tortoise, 4.68 s)
export const FALL_TICKS = DOWN + 50;
/**
 * It has nothing of the sea in it: the serpent, the shell, and weight. The ground breaks into the six-sided plates of a shell; something long goes round the foes with its back out of the earth, till it has
 * closed a ring on them. Great plates come up inside the ring, go over, and lock together above their heads - and the shell puts out a head and four legs and gets up: they are under the belly of the Black
 * Tortoise. The Serpent leaves the ground and winds itself about the shell, as the two have always been drawn; from the top of it it looks down, and strikes in under the shell, right through them and into
 * the ground. Then the Tortoise rears, and lets itself fall on that place. The plates of the ground leap up ring after ring from under it; its own come loose, and go back with it into the earth.
 */
export function tortoiseFall(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => alive(player) && player.dimension.id === dim.id;
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 34); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 34);
  effect(player, "resistance", DOWN, 3); plant(player, 30);
  let room = 20; for (let k = 2; k <= 20; k++) if (solidAt(dim, { x: g.x + f.x * k, y: g.y + 2.5, z: g.z + f.z * k })) { room = Math.max(5, k - 1); break; }      // (indoors all of it is drawn in)
  const fit = Math.max(0.4, Math.min(1, room / 20)), at = (a, b = 0) => { const p = add(add(g, f, a * fit), r, b * fit); p.y = onGround(dim, p, 7).y; return p; }, mid = at(12.5), Z = 3.7 * fit, SZ = 2.9 * fit, R = 9.2 * fit, U = Z / 16;
  // it stands across the way, its head to one side and a little toward the one who called it: shell, serpent and all are seen from the flank. (d: to its head; e: to its near flank)
  const d = (() => { const x = r.x * 0.92 - f.x * 0.39, z = r.z * 0.92 - f.z * 0.39, l = Math.hypot(x, z); return { x: x / l, y: 0, z: z / l }; })(), e_ = (() => { return { x: d.z, y: 0, z: -d.x }; })();
  const near = e_.x * f.x + e_.z * f.z < 0 ? e_ : { x: -e_.x, y: 0, z: -e_.z }, of = (a, b, y) => ({ x: mid.x + d.x * a * U + near.x * b * U, y: mid.y + y * U, z: mid.z + d.z * a * U + near.z * b * U });
  const jade = (p, n, s) => { for (let i = 0; i < n; i++) embers(dim, { x: p.x + rnd(-s, s), y: p.y + rnd(0, s), z: p.z + rnd(-s, s) }, i % 3 ? JADE : i % 2 ? PALE : DEEP); }, stones = (p, n, sp) => motes(dim, "jt", "rubble", p, { n, sp, size: 0.45, life: 1.3, lo: 0.6 });
  const held = q => h.near({ ...mid, y: mid.y + 1 }, q * fit).filter(alive), hit = (e, x, venom = 0) => { h.deal(e, base * x); effect(e, "slowness", 60, 3); if (venom) effect(e, "poison", venom, 1); };
  // the way of the serpent, all of it one line: round them, half in the ground; up onto the shell and about it; over the crown; down the near flank, in under the belly, and into the earth
  const a0 = Math.atan2(-f.z, -f.x) + 1.1, ringed = a => ({ x: mid.x + Math.cos(a) * R, z: mid.z + Math.sin(a) * R }), pts = [{ ...ringed(a0 - 0.5), y: g.y - 6 }, { ...ringed(a0 - 0.2), y: g.y - 2 }], TURNS = 7.6, W0 = a0 + TURNS;
  for (let i = 0; i <= 14; i++) pts.push({ ...ringed(a0 + TURNS * i / 14), y: g.y + 0.55 * fit + 0.35 * Math.sin(i * 1.9) });
  const circled = new Way(pts).length, w0 = Math.atan2(Math.sin(W0) * near.z + Math.cos(W0) * near.x, Math.sin(W0) * d.z + Math.cos(W0) * d.x), turn = Math.sign((d.x * near.z - d.z * near.x)) || 1;      // (angles about the shell are measured from its head to its near flank)
  for (let i = 1; i <= 20; i++) { const u = i / 20, a = w0 + turn * (0.5 + 11.6 * u), ph = 0.05 + 1.02 * u ** 1.25, c = Math.cos(ph); pts.push(of(Math.cos(a) * (30 * c + 8), Math.sin(a) * (25 * c + 8), Math.max(5 + 22 * Math.min(1, u * 4), 22 + 25 * Math.sin(ph)))); }
  pts.push(of(14, 2, 60), of(17, 15, 66)); const poised = new Way(pts).length; pts.push(of(11, 34, 58), of(5, 40, 34), of(2, 26, 12), of(0, 6, 3)); const bitten = new Way(pts).length; for (let i = 1; i <= 6; i++) pts.push({ x: mid.x - near.x * 0.5 * i, y: g.y - 9 * i, z: mid.z - near.z * 0.5 * i });
  const way = new Way(pts), T1 = 36, T2 = 76, T3 = 84, T4 = 90;         // (ticks: the ring is closed; it is over the crown; it strikes; it bites)
  // the omen: no wind, no water: the ground itself
  sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.clash", 0.6, 0.3); shake(player, 0.5, 1.6); after(2, () => { if (live()) spawn3d(dim, "hex_field", { ...mid, y: mid.y - 0.7 * fit }, 1.2 * fit, { yaw: yawOf(f) }); });
  for (let k = 0; k < 5; k++) after(1 + k * 4, () => { if (live()) jade(at(5 + 3 * k, rnd(-4, 4)), 5, 3); });
  const D = new Stream(dim, "bw:black_serpent", way.at(0), { size: SZ, joints: 36, joint: 0.5, dragon: true }); let k = 0, s = 0;
  const step = () => {
    if (!live()) { D.remove(); return; } k++;
    const u = (k - T1) / (T2 - T1), to = k <= T1 ? circled * (k / T1) ** 0.95 : k <= T2 ? circled + (poised - circled) * u * (1.35 - 0.35 * u) : k <= T3 ? poised + 0.14 * (k - T2) : k <= T4 ? poised + 1.1 + (bitten - poised - 1.1) * ((k - T3) / (T4 - T3)) ** 1.4 : s + 4.2;      // (it hangs a moment at the top, looking down)
    s = Math.max(s + 0.05, to); D.gape = k > T2 - 5 && k <= T4 + 3 ? Math.min(1, D.gape + 0.14) : 0.15 + 0.12 * Math.sin(k * 0.2); D.go(way.at(s)); const p = D.head;
    if (k <= T1 && k % 3 === 0) { const q = { ...p, y: g.y + 0.1 }; stones(q, 6, 7); motes(dim, "jt", "smoke", q, { n: 2, r: 1.2, h: 1.6, size: 0.7, life: 1.1 }); jade(q, 1, 0.6); if (k % 6 === 0) sfx(player, "bw.el_shatter", 0.5, 0.55); }      // (the earth thrown off its back)
    if (k < T3 && k % 12 === 0) for (const e of held(8.5)) { hit(e, 0.3, 60); const q = sub(mid, e.location), l = Math.hypot(q.x, q.z); if (l > 2.5) after(1, () => { if (alive(e)) hurl(e, { x: q.x / l, z: q.z / l }, 0.45, 0.1); }); }      // (they are driven in to the middle of the ring, and kept there)
    if (k > T1 && k < T2 && k % 6 === 0) { stones(p, 5, 5); jade(p, 1, 0.8); sfx(player, "bw.el_swish", 0.6, 0.5); } if (k === T2) { sfx(player, "bw.el_roar", 1, 1.25); shake(player, 0.6, 0.5); starburst(dim, p, 5 * fit, PALE); }
    if (k === T4) { const q = { ...mid, y: mid.y + 1 }; starburst(dim, q, 9 * fit, PALE); starburst(dim, q, 5 * fit, JADE); grand(dim, "jt", mid, 10 * fit); jade(mid, 16, 3); shake(player, 1, 0.5); sfx(player, "bw.clash", 1, 0.5); sfx(player, "bw.el_shatter", 1, 0.6); for (const e of held(6)) hit(e, 1.8, 140); }
    if (k > T4 && k % 3 === 0 && s < way.length - 6) { stones(mid, 7, 10); jade(mid, 2, 2); }      // (all its length going down after it)
    if (s >= way.length - 1 || k > 150) { D.remove(); return; } after(1, step);
  };
  after(4, step);
  after(LID, () => {                                         // the shell
    if (!live()) return; colossus(dim, "shell_tortoise", mid, Z, d, 4.2); sfx(player, "bw.el_shatter", 1, 0.35); shake(player, 0.9, 1);
    for (let q = 0; q < 8; q++) { const a = q * TAU / 8, p = { x: mid.x + Math.cos(a) * 7 * fit, y: mid.y, z: mid.z + Math.sin(a) * 7 * fit }; after(q % 4, () => { stones(p, 9, 13); motes(dim, "jt", "smoke", p, { n: 3, r: 2, h: 3, size: 0.8, life: 1.6 }); }); }
    for (let q = 0; q < 7; q++) after(8 + 2 * q, () => { if (live()) { sfx(player, "bw.clash", 0.55, 0.42 + 0.03 * q); shake(player, 0.25 + 0.05 * q, 0.12); jade(of(rnd(-20, 20), rnd(-14, 14), 30 + 2 * q), 2, 1); } });      // (each course of it going home)
    after(22, () => { if (live()) { const c = of(0, 0, 38); sfx(player, "bw.clash", 1, 0.3); starburst(dim, c, 9 * fit, JADE); motes(dim, "jt", "ring", mid, { n: 40, r0: 6 * fit, r1: 17 * fit, size: 0.6, life: 0.9, h: 1.4 }); shake(player, 0.9, 0.4); for (const e of held(7)) hit(e, 0.6); } });
    after(32, () => { if (live()) { sfx(player, "bw.el_roar", 1, 0.4); shake(player, 0.9, 1.1); motes(dim, "jt", "smoke", mid, { n: 14, r: 9 * fit, h: 3, size: 0.9, life: 2 }); stones(mid, 20, 12); } });      // (it gets up)
    after(78, () => { if (live()) sfx(player, "bw.el_roar", 1, 0.32); });
  });
  after(DOWN, () => {                                        // all its weight
    if (!live()) return; sfx(player, "bw.clash", 1, 0.25); sfx(player, "bw.el_shatter", 1, 0.3); try { dim.playSound("random.explode", mid, { volume: 1, pitch: 0.4 }); } catch { /* */ } shake(player, 1.6, 1.0);
    spawn3d(dim, "hex_field", mid, 2.3 * fit, { yaw: yawOf(f) }); starburst(dim, { ...mid, y: mid.y + 1.5 }, 14 * fit, PALE);
    for (let q = 0; q < 8; q++) { const a = q * TAU / 8 + 0.3, p = { x: mid.x + Math.cos(a) * 7.5 * fit, y: mid.y, z: mid.z + Math.sin(a) * 7.5 * fit }; after(q % 3, () => { q % 2 || blaze(dim, "jt", { ...p, y: p.y + 1.2 }, 5 * fit, 0.7); stones(p, 11, 17); }); } after(3, () => grand(dim, "jt", mid, 15 * fit)); after(8, () => grand(dim, "jt", mid, 21 * fit)); jade(mid, 14, 8);
    try { player.camera.fade({ fadeColor: { red: 0.02, green: 0.07, blue: 0.05 }, fadeTime: { fadeInTime: 0, holdTime: 0.05, fadeOutTime: 0.3 } }); } catch { /* */ }
    for (const e of held(8.5)) { hit(e, 3.4, 100); const q = sub(e.location, mid), l = Math.hypot(q.x, q.z) || 1; after(2, () => { if (alive(e)) hurl(e, { x: q.x / l, z: q.z / l }, 0.5, 1.0); }); }
    after(12, () => { for (const e of held(13)) hit(e, 0.9); });
    for (let q = 0; q < 4; q++) after(12 + q * 8, () => { motes(dim, "jt", "fall", mid, { n: 26, dur: 1.2, r: 10 * fit, h: 9, v: 1.6, size: 0.3, life: 3 }); jade(at(6 + 4 * q), 6, 5); motes(dim, "jt", "smoke", at(8 + 3 * q), { n: 6, r: 6, h: 3, size: 0.8, life: 2.2 }); if (q < 3) shake(player, 0.3, 0.4); });      // (stone dust, and green sparks in it, and the ground closing)
  });
}
