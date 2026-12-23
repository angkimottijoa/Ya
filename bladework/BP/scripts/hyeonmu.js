// The Black Tortoise (현무), the Tortoise's Shield: it holds, and what strikes it breaks. Three arts, all of them the beast itself:
//
//   serpentHunt  (modifier + attack) 사신독굴 - the serpent off its back winds about the wielder, who goes where they like; it strikes
//                out at whoever comes near, one after another, poisoning them, and comes back, while they fight on beside it; at the end it goes
//                into the ground under the last of them and comes up through it in a thicket of jade.
//   shellDome    (the key twice)     천수진 - its shell raised over the wielder and their friends, going where they go: nothing pushes
//                in, foes are thrown back by three waves of it, and at the end the plates are flung outward.
//   tortoiseFall (modifier + jump)   현무붕지 - the serpent winds itself into a ring in the air, an eye opens in it, and what it looks on - where the wielder looks - goes to stone; and is broken.
//
// The models: tools/spectacle3d.py (black_serpent, black_tortoise, jade_spires, shell_dome, shell_shock).
import { spawn3d, beastShock, yawOf } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, Way, add, sub, len, nrm, cross, groundY, solidAt } from "./flow.js";
import { stun } from "./status.js";
import { UNSTOPPABLE } from "./config.js";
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

const OPENS = 48, SHUTS = OPENS + 62, BREAKS = SHUTS + 32;           // (ticks: the eye opens; it shuts: colossus3d.py stone_eye; all it has looked at is broken)
export const FALL_TICKS = BREAKS + 40;
/**
 * It strikes at nobody: it looks. A serpent as long as a street comes up out of the ground, goes once round the field, and winds itself into a ring that stands in the air; in that ring an eye opens. Where it looks
 * is where the wielder looks. The ground it rests on starts up in six-sided flags, and whoever stands in it goes to stone from the feet, and stays so. Then the eye shuts; the serpent comes down on what it has
 * made, winds them in, rears over them, and strikes through the middle: and every one of them breaks, and the ground with them.
 */
export function tortoiseFall(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => alive(player) && player.dimension.id === dim.id;
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 24); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 30);
  effect(player, "resistance", BREAKS, 2); plant(player, 20);
  let room = 30; for (let k = 2; k <= 30; k++) if (solidAt(dim, { x: g.x + f.x * k, y: g.y + 2.5, z: g.z + f.z * k })) { room = Math.max(6, k - 1); break; }      // (indoors all of it is drawn in)
  let roof = 24; for (let y = 4; y <= 24; y++) if (solidAt(dim, { x: g.x + f.x * room * 0.8, y: g.y + y, z: g.z + f.z * room * 0.8 })) { roof = y; break; }
  const fit = Math.max(0.35, Math.min(1, room / 30, roof / 23)), at = (a, b = 0) => { const p = add(add(g, f, a * fit), r, b * fit); p.y = onGround(dim, p, 7).y; return p; }, mid = at(12), SZ = 5.2 * fit, Q = 9.6 * fit;
  const jade = (p, n, s) => { for (let i = 0; i < n; i++) embers(dim, { x: p.x + rnd(-s, s), y: p.y + rnd(0, s), z: p.z + rnd(-s, s) }, i % 3 ? JADE : i % 2 ? PALE : DEEP); }, stones = (p, n, sp) => motes(dim, "jt", "rubble", p, { n, sp, size: 0.45, life: 1.3, lo: 0.6 });
  // its way: up out of the ground at the far left, round the field, and into a ring standing in the air, turn on turn, for as long as the eye is open
  const E = { ...at(27), y: g.y + 13.2 * fit }, R = 9 * fit, a0 = Math.atan2(f.z, f.x) + 0.9, pts = []; for (let i = 0; i < 2; i++) { const a = a0 - 0.5 + 0.3 * i; pts.push({ x: mid.x + Math.cos(a) * R, y: g.y - 6 + 4 * i, z: mid.z + Math.sin(a) * R }); }
  for (let i = 0; i <= 10; i++) { const a = a0 + 5.4 * i / 10; pts.push({ x: mid.x + Math.cos(a) * R, y: g.y + (0.6 + 1.6 * Math.sin(i / 10 * Math.PI)) * fit, z: mid.z + Math.sin(a) * R }); }
  const hoop = (a, q) => ({ x: E.x + r.x * Math.sin(a) * Q + f.x * q, y: E.y - Math.cos(a) * Q, z: E.z + r.z * Math.sin(a) * Q + f.z * q }); { const l = pts.at(-1), side = (l.x - E.x) * r.x + (l.z - E.z) * r.z < 0 ? 1 : -1; for (let i = 0; i <= 44; i++) { const a = side * (-0.5 + i * 0.42); pts.push(hoop(a, (2.6 - 0.15 * Math.min(i, 20)) * fit)); } }
  const way = new Way(pts), ringAt = new Way(pts.slice(0, 13)).length + 1, closed = ringAt + TAU * Q * 1.15; let road = way;
  sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.el_roar", 0.8, 0.5); shake(player, 0.6, 1.4); for (let k = 0; k < 5; k++) after(1 + k * 4, () => { if (live()) jade(at(5 + 3 * k, rnd(-4, 4)), 5, 3); });
  const D = new Stream(dim, "bw:black_serpent", way.at(0), { size: SZ, joints: 36, joint: 0.5, dragon: true }), stoned = new Map(), meter = new Map(); let k = 0, s = 0, eye = null, look = { ...mid }, heart = mid;
  const near = (p, q) => h.near({ ...p, y: p.y + 1 }, q).filter(alive), tall = e => { try { return Math.max(0.6, Math.min(3, (e.getHeadLocation().y - e.location.y + 0.35) / 2)); } catch { return 1; } };
  const petrify = e => {
    const z = tall(e), p = { ...e.location }; h.deal(e, base * 0.9); if (!alive(e)) { spawn3d(dim, "crust_burst", p, z, { yaw: rnd(0, 360) }); return; }
    const left = Math.max(20, BREAKS + 6 - k); if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, left); } catch { /* gone */ } else effect(e, "slowness", left, 4);
    stoned.set(e.id, { e, z, at: p, crust: stoned.size < 8 ? spawn3d(dim, "stone_crust", p, z, { yaw: rnd(0, 360) }) : null }); stones(p, 10, 7); starburst(dim, { ...p, y: p.y + 1 }, 2.4, PALE); sfx(e, "bw.el_shatter", 1, 0.5); sfx(e, "bw.clash", 0.7, 0.35);
  };
  const gaze = () => {                                       // it looks where they look: and what it rests on is stone
    let v = f; try { v = player.getViewDirection(); } catch { /* */ } const l = player.location, hz = Math.hypot(v.x, v.z) || 1, far = Math.max(4, Math.min(20 * fit, v.y < -0.07 ? 1.6 / -v.y * hz : 12)); let to = onGround(dim, { x: l.x + v.x / hz * far, y: l.y, z: l.z + v.z / hz * far }, 7);
    const off = e => { const q = sub(e.location, l), n = Math.hypot(q.x, q.z) || 1; return Math.acos(Math.max(-1, Math.min(1, (q.x * v.x + q.z * v.z) / n / hz))) + n * 0.02; };
    const pick = near(add({ ...l, y: g.y }, f, 11), 15).filter(e => !stoned.has(e.id) && off(e) < 1).sort((a, b) => off(a) - off(b))[0]; if (pick) to = { ...pick.location };      // (whoever stands nearest the way they look)
    const st_ = sub(to, look), n = len(st_), go = Math.min(1, 1.5 / Math.max(0.01, n)); look = add(look, st_, go); const e0 = add(E, f, -6.4 * fit), d = sub({ ...look, y: look.y + 1 }, E), q = Math.hypot(d.x, d.z);
    if (eye) try { eye.setProperty("bw:yaw", ((yawOf(d) % 360) + 360) % 360); eye.setProperty("bw:pitch", Math.max(-90, Math.min(90, Math.atan2(-d.y, q) * 57.3))); } catch { /* gone */ }
    const w = nrm(d), tint = [1, 0.82, 0.3]; for (let i = 0; i < 4; i++) { const u = rnd(0.05, 0.8); streak(dim, add(add(e0, w, len(d) * u), r, rnd(-1.8, 1.8) * u), w, rnd(2.5, 4.5), i % 3 ? tint : JADE); }
    if (k % 6 === 0) { const p = onGround(dim, { ...look, y: look.y + 1 }, 7); spawn3d(dim, "stone_patch", { ...p, y: p.y - 0.1 }, 1.35, { yaw: 60 * Math.floor(rnd(0, 6)) }); stones(p, 6, 6); motes(dim, "jt", "smoke", p, { n: 2, r: 2.4, h: 1, size: 0.6, life: 1.2 }); sfx(player, "bw.el_shatter", 0.45, 0.7); }
    for (const e of near(look, 4.4)) if (!stoned.has(e.id)) { const m = (meter.get(e.id) ?? 0) + 1; meter.set(e.id, m); if (m === 1 || m % 4 === 0) { effect(e, "slowness", 30, Math.min(5, 1 + (m >> 2))); jade(e.location, 2, 0.6); motes(dim, "jt", "rubble", e.location, { n: 3, sp: 3, size: 0.25, life: 0.7, lo: 0.4 }); } if (m >= 11) petrify(e); }
  };
  const shatter = () => {
    const c = onGround(dim, { ...heart, y: heart.y + 1 }, 7); sfx(player, "bw.clash", 1, 0.25); sfx(player, "bw.el_shatter", 1, 0.3); try { dim.playSound("random.explode", c, { volume: 1, pitch: 0.45 }); } catch { /* */ } shake(player, 1.5, 0.9);
    spawn3d(dim, "hex_field", c, 2.7 * fit, { yaw: yawOf(f) }); starburst(dim, { ...c, y: c.y + 1.5 }, 12 * fit, PALE); starburst(dim, { ...c, y: c.y + 1.5 }, 7 * fit, JADE); grand(dim, "jt", c, 11 * fit); after(4, () => grand(dim, "jt", c, 18 * fit)); jade(c, 16, 6);
    try { player.camera.fade({ fadeColor: { red: 0.02, green: 0.07, blue: 0.05 }, fadeTime: { fadeInTime: 0, holdTime: 0.05, fadeOutTime: 0.3 } }); } catch { /* */ }
    const done = new Set(); let i = 0; for (const q of stoned.values()) after(Math.min(6, i++), () => {      // (one after another, all but at once)
      try { q.crust?.remove(); } catch { /* gone */ } const p = alive(q.e) ? { ...q.e.location } : q.at; spawn3d(dim, "crust_burst", p, q.z, { yaw: rnd(0, 360) }); stones(p, 14, 13); starburst(dim, { ...p, y: p.y + 1 }, 3.4, PALE); sfx(player, "bw.el_shatter", 1, rnd(0.55, 0.9));
      if (alive(q.e)) { h.deal(q.e, base * 4.6); effect(q.e, "poison", 120, 1); const w = sub(q.e.location, c), l = Math.hypot(w.x, w.z) || 1; after(1, () => { if (alive(q.e)) hurl(q.e, { x: w.x / l, z: w.z / l }, 0.7, 0.7); }); } });
    for (const e of near(c, 8 * fit)) if (!stoned.has(e.id) && !done.has(e.id)) { done.add(e.id); h.deal(e, base * 1.6); effect(e, "slowness", 60, 2); }
    for (let q = 0; q < 4; q++) after(12 + q * 8, () => { motes(dim, "jt", "fall", c, { n: 26, dur: 1.2, r: 9 * fit, h: 9, v: 1.6, size: 0.3, life: 3 }); jade(add(c, r, rnd(-6, 6)), 6, 5); motes(dim, "jt", "smoke", add(c, f, rnd(-5, 5)), { n: 5, r: 5, h: 3, size: 0.8, life: 2.2 }); if (q < 2) shake(player, 0.3, 0.4); });      // (stone dust, green sparks in it, the ground closing)
  };
  const step = () => {
    if (!live()) { D.remove(); for (const q of stoned.values()) try { q.crust?.remove(); } catch { /* */ } try { eye?.remove(); } catch { /* */ } return; } k++;
    for (const [id, q] of stoned) if (k < BREAKS) { if (alive(q.e)) { q.at = { ...q.e.location }; try { q.crust?.teleport(q.at); } catch { /* */ } } else { try { q.crust?.remove(); } catch { /* */ } spawn3d(dim, "crust_burst", q.at, q.z, { yaw: rnd(0, 360) }); stoned.delete(id); } }
    if (k === OPENS - 6) { eye = spawn3d(dim, "stone_eye", E, 2.05 * fit, { yaw: yawOf({ x: -f.x, z: -f.z }) }); }
    if (k === OPENS) { sfx(player, "bw.el_roar", 1, 0.3); sfx(player, "bw.el_zap", 0.8, 0.4); shake(player, 0.9, 0.8); { const b = onGround(dim, { ...E, y: g.y + 1 }, 7); spawn3d(dim, "hex_field", b, 1.7 * fit, { yaw: yawOf(f) }); stones(b, 26, 15); grand(dim, "jt", b, 12 * fit); } starburst(dim, add(E, f, -7 * fit), 18 * fit, [1, 0.85, 0.35]); motes(dim, "jt", "ring", mid, { n: 40, r0: 3, r1: 15 * fit, size: 0.5, life: 1, h: 0.8 }); }
    if (k > OPENS && k < SHUTS - 4) gaze();
    if (k === SHUTS) {                                       // down onto what it has made: about them, in, up over them, and through
      const L = [...stoned.values()].map(q => q.at); heart = L.length ? onGround(dim, { x: L.reduce((q, p) => q + p.x, 0) / L.length, y: L[0].y + 1, z: L.reduce((q, p) => q + p.z, 0) / L.length }, 7) : onGround(dim, { ...look, y: look.y + 1 }, 7);
      const H = D.head, a1 = Math.atan2(H.z - heart.z, H.x - heart.x), W = [H, add(H, D.way ?? f, 3)], c = heart; W.push({ x: (H.x + c.x) / 2 + Math.cos(a1 + 0.6) * 5, y: (H.y + c.y) / 2 + 2, z: (H.z + c.z) / 2 + Math.sin(a1 + 0.6) * 5 });
      for (let i = 0; i <= 14; i++) { const u = i / 14, a = a1 + 1.2 + 11.5 * u, q = (9.0 - 3.6 * u) * Math.max(0.6, fit); W.push({ x: c.x + Math.cos(a) * q, y: c.y + 1 + 4.6 * u * u, z: c.z + Math.sin(a) * q }); }
      W.push({ x: c.x + Math.cos(a1 + 13.2) * 3.6, y: c.y + 12 * fit, z: c.z + Math.sin(a1 + 13.2) * 3.6 }, { x: c.x, y: c.y + 15 * fit, z: c.z }, { x: c.x - Math.cos(a1 + 13.2) * 2.6, y: c.y + 11 * fit, z: c.z - Math.sin(a1 + 13.2) * 2.6 }, { ...c, y: c.y + 0.4 }); D.hit = new Way(W).length; for (let i = 1; i <= 9; i++) W.push({ x: c.x, y: c.y - 11 * i, z: c.z });
      road = new Way(W); s = 0; sfx(player, "bw.el_roar", 1, 0.8); shake(player, 0.7, 0.5);
    }
    if (k > SHUTS && k < BREAKS && k % 5 === 0) for (const e of near(heart, 8)) { const d = sub(heart, e.location), l = Math.hypot(d.x, d.z); stones(e.location, 3, 4); if (l > 2) after(1, () => { if (alive(e)) hurl(e, { x: d.x / l, z: d.z / l }, 0.5, 0.05); }); }      // (stone grinds on stone: they are wound in)
    const to = k <= SHUTS - 1 ? (k <= 26 ? ringAt * (k / 26) ** 0.95 : k <= OPENS ? ringAt + (closed - ringAt) * ((k - 26) / (OPENS - 26)) : s + 0.42) : k <= BREAKS ? D.hit * (q => q * (1.25 - 0.25 * q))((k - SHUTS) / (BREAKS - SHUTS)) : s + 5.2;
    s = Math.min(road.length, Math.max(s + 0.02, to)); D.gape = k > BREAKS - 9 && k <= BREAKS + 3 ? Math.min(1, D.gape + 0.16) : 0.15 + 0.12 * Math.sin(k * 0.2); D.go(road.at(s)); const p = D.head;
    if (k <= 26 && k % 3 === 0) { const q = { ...p, y: g.y + 0.1 }; stones(q, 6, 7); motes(dim, "jt", "smoke", q, { n: 2, r: 1.2, h: 1.6, size: 0.7, life: 1.1 }); if (k % 6 === 0) sfx(player, "bw.el_shatter", 0.5, 0.55); }      // (the earth thrown off its back)
    if (k === BREAKS) shatter(); if (k > BREAKS && k % 3 === 0 && s < road.length - 6) { stones(heart, 7, 10); jade(heart, 2, 2); }
    if ((k > BREAKS && s >= road.length - 1) || k > BREAKS + 40) { D.remove(); return; } after(1, step);
  };
  after(3, step);
}
