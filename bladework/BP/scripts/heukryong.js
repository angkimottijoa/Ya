// The Black Dragon (흑룡), the Black Dragon's Sword: quiet, and then it is over. Three arts:
//
//   blackSever (modifier + attack) 묵참   - one rush through all that stands in the way, without a sound; a breath; and then the air itself comes apart where they passed, from top to bottom.
//   blackHunt    (the key twice)     흑룡 포식 - the dragon itself, out of the ground behind them: it flies where they look, takes foes in its jaws, and drives them into the earth.
//   blackCollapse (modifier + jump)  공간붕괴 - one stroke straight down, and space is parted from the sky to the ground: a scar in the air, and cracks running out of it. The light goes; the dragon looks
//                on over its wielder's head; slit after slit opens down the air, each through a foe, and the cracks run on; then nothing at all; then it goes over them and through the scar,
//                which is burst wide, draws in whatever stands about, and shuts; and all the space about it, cracked through, falls out.
//
// The models: tools/domain3d.py (black_tear, black_cut, black_rift, black_scales), tools/black3d.py (the dragon), tools/flightmove.py black (its way over them and in).
import { world } from "@minecraft/server";
import { spawn3d, yawOf, Flight } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, add, sub, len, nrm, groundY, solidAt, drive } from "./flow.js";
import { stun } from "./status.js";
import { UNSTOPPABLE } from "./config.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, starburst, plant } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a), VIOLET = [0.62, 0.36, 0.86], PALE = [0.9, 0.8, 1];
const face3 = p => { const f = facing(p), l = Math.hypot(f.x, f.z) || 1; return { x: f.x / l, y: 0, z: f.z / l }; };
const onGround = (dim, p, deep = 6) => ({ x: p.x, y: groundY(dim, { x: p.x, y: p.y + 1.2, z: p.z }, deep), z: p.z });
const chest = e => { const l = e.location; let y = 1; try { y = Math.max(0.5, (e.getHeadLocation().y - l.y) * 0.62); } catch { /* */ } return { x: l.x, y: l.y + y, z: l.z }; };
const boom = (dim, p, pitch, volume = 1) => { try { dim.playSound("random.explode", p, { volume, pitch }); } catch { /* */ } };
const away = (e, p) => { const o = sub(e.location, p), l = Math.hypot(o.x, o.z) || 1; return { x: o.x / l, z: o.z / l }; };
/** One cut through `p`: as broad as it can be to whoever looks from `eye`, leaning as it likes. */
const cut = (dim, p, eye, size) => { const d = sub(eye, p); spawn3d(dim, "black_cut", p, size, { yaw: yawOf({ x: d.x, z: d.z }) + rnd(-28, 28), roll: rnd(-85, 85), pitch: rnd(-16, 16) }); };
/** The air split open at `p`, facing `eye`, and what it leaves. */
function rift(player, dim, p, size, reach) {
  const d = sub(player.location, p); spawn3d(dim, "black_rift", p, size, { yaw: yawOf({ x: d.x, z: d.z }) + rnd(-24, 24), roll: rnd(-13, 13) }); spawn3d(dim, "black_scales", p, size * 1.2, { yaw: rnd(0, 360) }); grand(dim, "jb", p, reach); blaze(dim, "jb", { ...p, y: p.y + 1 }, reach * 0.55); starburst(dim, { ...p, y: p.y + 1 }, reach * 0.8, VIOLET);
}

const STRUCK = 23;                                                    // (ticks: the breath between the rush and what comes of it)
export function blackSever(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, f = face3(player), from = { ...player.location }, passed = new Map(), y = 1.1; let k = 0, last = from;
  st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 16); sfx(player, "bw.el_swish", 0.7, 0.5); motes(dim, "jb", "smoke", from, { n: 4, r: 0.8, h: 1.6, size: 0.6, life: 0.9 });
  const step = () => {
    if (!live()) return; k++;
    if (k <= 9) {
      if (k % 2) drive(player, f, 1.25); const p = { ...player.location }, w = len(sub(p, last));
      for (const e of h.near({ ...p, y: p.y + 1 }, 2.7)) if (alive(e) && !passed.has(e.id)) { passed.set(e.id, e); h.deal(e, base * 0.7); effect(e, "slowness", 30, 4); cut(dim, chest(e), add(from, f, -3), 0.55); motes(dim, "jb", "smoulder", e.location, { n: 14, dur: 0.8, r: 0.9, h: 2, size: 0.26, life: 0.7 }); }
      if (w > 0.8) { spawn3d(dim, "black_cut", { x: (p.x + last.x) / 2, y: (p.y + last.y) / 2 + y, z: (p.z + last.z) / 2 }, 0.62, { yaw: yawOf(f) + 90, pitch: 0, roll: rnd(-7, 7) }); motes(dim, "jb", "burst", { ...p, y: p.y + 1 }, { n: 6, r: 1.4, size: 0.3, life: 0.6, up: 0.6 }); last = p; }
    }
    if (k === 11) { st.busyUntil = Math.max(st.busyUntil, now() + 10); plant(player, 8); }
    if (k === STRUCK) {                                              // (all of it at once)
      const l = player.location, far = [...passed.values()].filter(alive).slice(0, 7), at = far.map(e => onGround(dim, e.location)), hits = at.length; for (const u of [0.95, 0.65, 0.35, 0.08]) { const q = onGround(dim, add(add(from, sub(l, from), u), { x: -f.z, y: 0, z: f.x }, rnd(-1.8, 1.8))); if (at.length < 5 && at.every(o => len(sub(o, q)) > 2.2)) at.push(q); }      // (on every foe that was passed, and along the way between them)
      sfx(player, "bw.el_shatter", 1, 0.45); sfx(player, "bw.clash", 1, 0.3); boom(dim, at[0], 0.5); shake(player, 1.0, 0.45);
      at.forEach((p, i) => after(1 + i, () => { if (live()) rift(player, dim, p, i < hits ? 1.0 : 0.8, i < hits ? 5 : 3.5); }));
      const done = new Set(); for (const p of at) for (const e of h.near({ ...p, y: p.y + 1 }, 3)) if (alive(e) && !done.has(e.id)) { done.add(e.id); h.deal(e, base * (passed.has(e.id) ? 2.6 : 1.4)); const o = away(e, p); after(1, () => { if (alive(e)) hurl(e, o, 0.35, 0.6); }); }
      return;
    }
    after(1, step);
  };
  after(1, step);
}

const HUNTS = 62, RISE = 15;                                         // (ticks: how long it may fly; coming up behind them)
export function blackHunt(player, st, cur, h, base) {
  const dim = player.dimension, live = () => alive(player) && player.dimension.id === dim.id, f0 = face3(player), r0 = { ...rightOf(f0), y: 0 }, g0 = onGround(dim, add(add(player.location, f0, -2.6), r0, 1.6));
  const D = new Stream(dim, "bw:black_dragon", { ...g0, y: g0.y - 1.4 }, { size: 0.5, joints: 40, joint: 0.5625, dragon: true }), held = new Map(), hitAt = new Map(); let k = 0, speed = 0.62, bend = { x: 0, y: 0, z: 0 }, dead = false, left = 24;
  sfx(player, "bw.el_roar", 1, 0.5); sfx(player, "bw.el_shatter", 0.8, 0.4); shake(player, 0.6, 0.5); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 18); effect(player, "resistance", HUNTS, 1);
  spawn3d(dim, "black_scales", g0, 1.1, { yaw: rnd(0, 360) }); grand(dim, "jb", g0, 5);
  const bite = e => { hitAt.set(e.id, k); h.deal(e, base * 0.55); const p = chest(e); cut(dim, p, player.location, 0.5); blaze(dim, "jb", p, 1.8); sfx(e, "bw.hit", 1, 0.6); };
  const land = () => {
    dead = true; const g = onGround(dim, D.head, 8); sfx(player, "bw.el_roar", 0.8, 0.7); boom(dim, g, 0.45); sfx(player, "bw.clash", 1, 0.3); shake(player, 1.2, 0.5);
    rift(player, dim, g, 1.2, 7); after(4, () => { grand(dim, "jb", g, 10); motes(dim, "jb", "fall", g, { n: 30, dur: 1.4, r: 6, h: 7, size: 0.3 }); }); for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.6; after(2 + i, () => spawn3d(dim, "black_scales", onGround(dim, { x: g.x + 3 * Math.cos(a), y: g.y, z: g.z + 3 * Math.sin(a) }), 1.0, { yaw: rnd(0, 360) })); }
    for (const e of new Set([...h.near({ ...g, y: g.y + 1 }, 5.5), ...held.values()])) if (alive(e)) { h.deal(e, base * (held.has(e.id) ? 3.2 : 2.2)); effect(e, "slowness", 60, 2); const o = away(e, g); after(1, () => { if (alive(e)) hurl(e, o, 0.6, 0.7); }); }
    held.clear();
  };
  const fly = () => {
    if (!live()) { D.remove(); return; } k++;
    if (k <= RISE) {                                                  // (up out of the ground behind them, over their shoulder)
      const u = k / RISE, m = player.location, q = add(add({ x: m.x, y: m.y, z: m.z }, f0, -2.6 + 3.4 * u * u), r0, 1.6 * (1 - 0.4 * u)); q.y = g0.y - 1.4 + 5.0 * Math.sin(u * 1.75); D.gape = 0.3; D.go(q); speed = Math.max(0.55, D.step);
      if (k % 3 === 1) motes(dim, "jb", "rubble", g0, { n: 8, sp: 8, size: 0.34, life: 1 });
    } else if (!dead) {
      let to = f0, eye = player.location; try { to = player.getViewDirection(); eye = player.getHeadLocation(); } catch { /* */ }
      const aim = add(eye, to, 6 + 1.0 * (k - RISE)); for (const e of h.near(D.head, 7)) { if (held.has(e.id)) continue; const o = sub(e.location, D.head); if (o.x * D.way.x + o.y * D.way.y + o.z * D.way.z > 0) { aim.x = (aim.x + e.location.x) / 2; aim.y = (aim.y + e.location.y + 1) / 2; aim.z = (aim.z + e.location.z) / 2; break; } }
      if (k > HUNTS - 16) aim.y -= (k - HUNTS + 16) * 1.6;              // (and at the last down, whatever they look at)
      speed = Math.min(1.35, speed + 0.045); const want = sub(nrm(sub(aim, D.head)), D.way); bend = add({ x: bend.x * 0.6, y: bend.y * 0.6, z: bend.z * 0.6 }, want, 0.06); const way = nrm(add(D.way, bend)), p = add(D.head, way, speed);
      D.size = 0.5 + 0.45 * Math.min(1, (k - RISE) / 22); D.gape = held.size ? 0.25 : 0.55 + 0.3 * Math.sin(k * 0.35);
      const into = k > RISE + 6 && solidAt(dim, p); D.go(p); if (k % 2) motes(dim, "jb", "smoke", D.body(0.12), { n: 1, r: 0.6, h: 0.8, size: 0.6, life: 0.9 }); if (k % 4 === 0) motes(dim, "jb", "burst", D.body(rnd(0.1, 0.8)), { n: 5, r: 1.6, size: 0.28, life: 0.7, up: 0.4 }); if (k % 12 === 6) sfx(player, "bw.el_swish", 0.6, 0.5);
      for (const e of h.near(D.head, 3.0)) if (alive(e) && (hitAt.get(e.id) ?? -99) < k - 9) { bite(e); if (!UNSTOPPABLE.has(e.typeId) && held.size < 5) held.set(e.id, e); }
      for (const e of held.values()) if (alive(e)) { const d = sub(add(D.head, way, 1.6), e.location), l = Math.hypot(d.x, d.z) || 1; try { hurl(e, { x: d.x / l, z: d.z / l }, Math.min(1.9, 0.3 + l * 0.55), Math.max(-0.4, Math.min(0.8, (d.y - 0.8) * 0.4 + 0.08))); } catch { /* */ } }      // (in its jaws: they go where it goes)
      if (into || k >= HUNTS) land();
    } else {                                                          // (into the ground, nose first, its body after it)
      D.gape = 0.2; D.go(add(D.head, nrm(add(D.way, { x: 0, y: -0.42, z: 0 })), 1.2)); if (--left <= 0) { D.remove(); return; }
    }
    after(1, fly);
  };
  after(1, fly);
}

/** From before the wielder, low: them, and what has raised its head behind them. Only where the cameras are on, and nothing stands in the way. */
function reveal(player, st, dim, mid, f, r, fit, ticks) {
  if ((st.cam ?? 0) === 0 || (st.cine ?? 0) > 1 || now() < (st.cineUntil ?? 0)) return;
  const at = (a, b, y) => ({ x: mid.x + (f.x * a + r.x * b) * fit, y: mid.y + y * fit, z: mid.z + (f.z * a + r.z * b) * fit }), look = at(-2, 0.3, 5.6), eye = at(8.2, 2.2, 0.9), then = at(6.6, 1.6, 0.8); if (solidAt(dim, eye) || solidAt(dim, then)) return;
  const shot = (e, o) => { try { player.camera.setCamera("minecraft:free", { location: e, facingLocation: look, ...o }); return true; } catch { return false; } };
  if (!shot(eye, {})) return; st.camOn = true; st.camAt = now(); st.cineUntil = now() + ticks; after(1, () => { if (alive(player)) shot(then, { easeOptions: { easeTime: ticks / 20, easeType: "Linear" } }); });
  after(ticks, () => { try { if (alive(player)) player.camera.clear(); } catch { /* */ } st.camOn = false; st.dynOn = false; st.cineUntil = 0; });
}

const LINE = 5, OUT = 8, FIRST = 48, STILL = 103, TEAR = 120, SHUTS = 160, OVER = 196;      // (ticks: the sword comes down, and the air is parted; the dragon comes; the cuts begin, and stop; it goes through; it shuts: domain3d.py TORN, SHUT; flightmove.py black)
export const COLLAPSE_TICKS = OVER;
const hush = (p, on) => { try { p.runCommand(on ? "fog @s push bw:black_hush bw_hush" : "fog @s remove bw_hush"); } catch { /* */ } };      // (the light goes out of the day while it lasts)
world.afterEvents.playerSpawn.subscribe(ev => hush(ev.player, false));
export function blackCollapse(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => alive(player) && player.dimension.id === dim.id;
  action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 26); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 34); effect(player, "resistance", SHUTS, 2); plant(player, 24);
  // (indoors all of it is drawn in: as far as the walls, and the roof, will let it)
  let room = 16; for (const [w, s] of [[f, 1], [f, -1], [r, 1], [r, -1]]) for (let k = 3; k <= room; k++) if (solidAt(dim, { x: g.x + w.x * k * s, y: g.y + 2.5, z: g.z + w.z * k * s })) { room = k; break; }
  let roof = 16; for (let y = 4; y <= 16; y++) if (solidAt(dim, { x: g.x, y: g.y + y, z: g.z })) { roof = y; break; }
  const fit = Math.max(0.45, Math.min(1, room / 16, roof / 16)), R = 18 * fit, mid = { ...g }, eye = () => { try { return player.getHeadLocation(); } catch { return player.location; } };
  const rent = onGround(dim, add(mid, f, 15.5 * fit), 7), heart = { ...rent, y: rent.y + 1.5 }, inside = () => h.near({ ...mid, y: mid.y + 2 }, R + 1).filter(alive).filter(e => Math.hypot(e.location.x - mid.x, e.location.z - mid.z) < R || Math.hypot(e.location.x - rent.x, e.location.z - rent.z) < 9 * fit);
  const watch = dim.getPlayers({ location: mid, maxDistance: 40 }); const lift = () => { for (const p of watch.splice(0)) try { if (p.isValid) hush(p, false); } catch { /* gone */ } };
  let tear = null, D = null, k = 0, n = 0, turn = 0;
  const beats = []; for (let t = FIRST, gap = 13; t < STILL; t += Math.max(2, Math.round(gap)), gap *= 0.80) beats.push(t);      // (each sooner after the last)
  // (straight down through the air, every one of them, as the great one will be)
  const slit = (p, size) => { const d = sub(eye(), p); spawn3d(dim, "black_cut", p, size, { yaw: yawOf({ x: d.x, z: d.z }) + rnd(-20, 20), roll: 90 + rnd(-9, 9) }); };
  const step = () => {
    if (!live()) { D?.remove(); lift(); try { if (tear?.isValid) tear.remove(); } catch { /* gone */ } return; } k++;
    if (k === OUT) { D = new Flight(dim, "black", mid, f, fit); sfx(player, "bw.el_roar", 0.9, 0.35); const q = onGround(dim, add(D.at(3), f, 0)); motes(dim, "jb", "rubble", q, { n: 14, sp: 9, size: 0.4, life: 1 }); motes(dim, "jb", "smoke", q, { n: 6, r: 2, h: 3, size: 0.8, life: 1.4 }); }
    if (k === LINE) {                                                 // one stroke, straight down: and there it is, from the sky to the ground
      tear = spawn3d(dim, "black_tear", rent, 4 * fit, { yaw: yawOf({ x: -f.x, z: -f.z }), life: 9.5, keep: true }); slit({ ...add(mid, f, 4.5 * fit), y: mid.y + 2.6 * fit }, 1.5 * fit); after(1, () => { if (live()) slit({ ...add(mid, f, 9.5 * fit), y: mid.y + 5 * fit }, 2.3 * fit); });
      sfx(player, "bw.swing_heavy", 1, 0.5); sfx(player, "bw.clash", 1, 0.22); sfx(player, "bw.el_shatter", 1, 0.45); shake(player, 1.1, 0.35); for (const p of watch) hush(p, true);
      grand(dim, "jb", rent, 8 * fit); for (const q of [4, 8, 12]) motes(dim, "jb", "rubble", onGround(dim, add(mid, f, q * fit), 7), { n: 7, sp: 8, size: 0.36, life: 1 });
      for (const e of inside()) { h.deal(e, base * 0.8); if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, TEAR - k); } catch { /* gone */ } else effect(e, "slowness", SHUTS - k, 3); effect(e, "weakness", SHUTS - k, 2); }
    }
    if (k === 7) try { player.camera.fade({ fadeColor: { red: 0.02, green: 0, blue: 0.05 }, fadeTime: { fadeInTime: 0, holdTime: 0.06, fadeOutTime: 0.35 } }); } catch { /* */ }
    if (beats[n] === k) {                                             // nothing is aimed, and nothing misses
      const F = inside(), late = n / beats.length; n++; if (F.length) { sfx(player, "bw.swing", 0.55, 0.55 + 0.5 * late); if (n % 3 === 0) sfx(player, "bw.hit", 0.8, 0.6); }
      for (const e of F) h.deal(e, base * 0.32); const shown = Math.min(F.length, late < 0.5 ? 6 : 4); for (let i = 0; i < shown; i++) { const e = F[(turn++) % F.length]; if (!alive(e)) continue; const p = chest(e); slit({ x: p.x + rnd(-0.4, 0.4), y: p.y + rnd(0.2, 0.9), z: p.z + rnd(-0.4, 0.4) }, rnd(0.6, 0.85) + 0.3 * late); motes(dim, "jb", "spark", p, { n: 5, sp: 9, size: 0.3, life: 0.5 }); if (n % 3 === 0) motes(dim, "jb", "burst", p, { n: 8, r: 2, size: 0.32, life: 0.7 }); }
      if (!F.length || late > 0.5) { const a = Math.atan2(f.z, f.x) + rnd(-1.0, 1.0), q = rnd(6.5, 14) * fit; slit({ x: mid.x + q * Math.cos(a), y: mid.y + rnd(3, 6) * fit, z: mid.z + q * Math.sin(a) }, rnd(1.0, 1.9) * fit); }      // (and through the empty air, before them: never across their own eyes)
      if (n % 3 === 1) sfx(player, "bw.el_shatter", 0.45, 0.5 + 0.4 * late); if (late > 0.5) shake(player, 0.15 + 0.2 * late, 0.12);
    }
    if (D && D.tick < D.ticks - 1) {
      D.step(); if (k > STILL + 4 && k < TEAR && k % 2) motes(dim, "jb", "smoke", D.body(0.1), { n: 2, r: 0.8, h: 0.8, size: 0.6, life: 0.8 });
      if (k >= SHUTS + 1 || D.tick >= D.ticks - 1) D.remove();        // (all of it is within by then; and it shuts on nothing)
    }
    if (k === 58) reveal(player, st, dim, mid, f, r, fit, 24);
    if (k === STILL + 4) sfx(player, "bw.el_roar", 1, 0.45);
    if (k === TEAR) {                                                 // it goes through; and the air does not hold
      sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.clash", 1, 0.25); sfx(player, "bw.el_roar", 1, 0.3); shake(player, 1.4, 0.7); boom(dim, heart, 0.35); grand(dim, "jb", { ...rent, y: rent.y + 5 * fit }, 11 * fit); spawn3d(dim, "black_scales", { ...rent, y: rent.y + 6 * fit }, 1.8 * fit, { yaw: rnd(0, 360) });
      for (const e of inside()) h.deal(e, base * 1.2);
    }
    if (k > TEAR && k < SHUTS) {                                      // whatever stands about is drawn to it
      const pull = Math.min(1, (k - TEAR) / 14); if (k % 2 === 0) for (const e of inside()) { const d = sub(heart, e.location), l = Math.hypot(d.x, d.z) || 1; try { hurl(e, { x: d.x / l, z: d.z / l }, l < 1.4 ? 0.02 : Math.min(1.2, (0.22 + l * 0.07) * pull), l < 4 ? Math.max(-0.1, Math.min(0.32, (d.y - 0.2) * 0.2)) : 0.06); } catch { /* gone */ } }
      if (k % 10 === 0) for (const e of inside()) if (Math.hypot(e.location.x - rent.x, e.location.z - rent.z) < 7 * fit) { h.deal(e, base * 0.35); motes(dim, "jb", "spark", chest(e), { n: 5, sp: 8, size: 0.3, life: 0.5 }); }
      if (k % 5 === 0) { const a = rnd(0, 6.28), q = rnd(4, 11) * fit, p = onGround(dim, { x: rent.x + q * Math.cos(a), y: rent.y, z: rent.z + q * Math.sin(a) }, 7); motes(dim, "jb", "rubble", p, { n: 6, sp: 6, size: 0.32, life: 0.9 }); }
      if (k % 8 === 0) { shake(player, 0.25 + 0.3 * pull, 0.45); sfx(player, "bw.el_swish", 0.8, 0.35); }
    }
    if (k === SHUTS) sfx(player, "bw.swing", 1, 0.35);
    if (k === SHUTS + 3) {                                            // shut
      try { player.camera.fade({ fadeColor: { red: 0.93, green: 0.86, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0.03, fadeOutTime: 0.2 } }); } catch { /* */ } lift();
      const F = inside(); boom(dim, heart, 0.3); sfx(player, "bw.clash", 1, 0.2); sfx(player, "bw.el_shatter", 1, 0.3); shake(player, 1.6, 0.9); grand(dim, "jb", rent, R * 0.8); after(4, () => grand(dim, "jb", rent, R * 0.6)); spawn3d(dim, "black_scales", { ...rent, y: rent.y + 3 * fit }, 2.2 * fit, { yaw: rnd(0, 360) });
      F.forEach((e, i) => { h.deal(e, base * 4.4); if (i < 6) { const q = chest(e); slit(q, 1.6); starburst(dim, q, 3, PALE); blaze(dim, "jb", q, 3); } const w = away(e, rent); after(1, () => { if (alive(e)) hurl(e, w, 0.8, 0.75); }); });
    }
    if (k > SHUTS + 6 && k < OVER && k % 5 === 0) { const a = rnd(0, 6.28), q = rnd(1, 9) * fit, p = onGround(dim, { x: rent.x + q * Math.cos(a), y: rent.y, z: rent.z + q * Math.sin(a) }, 7); motes(dim, "jb", "rubble", p, { n: 7, sp: 6, size: 0.34, life: 1 }); motes(dim, "jb", "smoke", p, { n: 2, r: 1.6, h: 2, size: 0.75, life: 1.4 }); if (k % 10 === 0) { sfx(player, "bw.el_shatter", 0.5, rnd(0.4, 0.65)); shake(player, 0.2, 0.2); } }
    if (k === SHUTS + 8) motes(dim, "jb", "fall", rent, { n: 50, dur: 1.6, r: R * 0.6, h: 10 * fit, v: 2.4, size: 0.32, life: 2.6 });
    if (k < OVER + 4) after(1, step); else D?.remove();
  };
  after(1, step);
}
