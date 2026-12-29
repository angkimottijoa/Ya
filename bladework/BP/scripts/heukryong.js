// The Black Dragon (흑룡), the Black Dragon's Sword: quiet, and then it is over. Three arts:
//
//   blackSever (modifier + attack) 묵참   - one rush through all that stands in the way, without a sound; a breath; and then the air itself comes apart where they passed, from top to bottom.
//   blackHunt    (the key twice)     흑룡 포식 - the dragon itself, out of the ground behind them: it flies where they look, takes foes in its jaws, and drives them into the earth.
//   blackCollapse (modifier + jump)  공간붕괴 - a sword of qi raised from their hands to the sky (tools/leap3d.py black_heaven); one stroke of it straight down, and space is parted from the sky to the ground: a scar in the air, cracks running out of it. Everything about it is drawn in, and the
//                wielder last. Within is the Black Dragon's own space (realm.js: they are truly there): nothing is aimed and nothing misses, slit after slit down through every foe, faster and
//                faster, while the dragon looks on; then nothing at all; then it goes over them and through the way out, and there is light. They are back where they stood, whoever it took
//                is cast out at the foot of the scar; and the dragon comes out of it after them, over the wielder's head and about, down on them and in again. It shuts; and all the space about it, cracked through, falls out.
//
// The models: tools/domain3d.py (black_tear, black_way, black_realm, black_mend, black_cut, black_rift, black_scales), tools/black3d.py (the dragon), tools/flightmove.py black (its way over them and in).
import { world } from "@minecraft/server";
import { flash } from "./state.js";
import { spawn3d, yawOf, Flight } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, add, sub, len, nrm, groundY, solidAt, drive } from "./flow.js";
import { stun } from "./status.js";
import { UNSTOPPABLE, TITANS } from "./config.js";
import { realm, living } from "./realm.js";
import { homeView, alive, facing, rightOf, after, now, sfx, shake, effect, hurl, starburst, plant, knock, rooted } from "./util.js";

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
  after(ticks, () => { st.cineUntil = 0; homeView(player, st); });
}

const LINE = 23, GIVES = LINE + 15, DARK = 68, IN = 74, FIRST = 112, STILL = 172, OUT = 186, HOME = 198, SHUTS = 250, OVER = 294;      // (ticks: the sword, raised to the sky, comes down, and there is a line in the air; it cracks, three times over, and gives (tools/domain3d.py SNAPS); it goes dark; they are within; the cuts begin, and stop; the dragon goes through; they are back, and it comes out after them, takes what is there, and goes in again; and it shuts)
const GATE = [-15.6, 16.2];                                            // (the crack in the wall of its space that it comes out of: to the right, and on; as flightmove.py GATE)
// Its way when it is back in the world, from the foot of the scar (to the right, up, toward the wielder; blocks): out through the scar, over what lies there, up over the wielder, about, and down on them, and in again: and once through it is gone into the deep, not to be seen from behind either
const LOOSE = [[0, 7, -0.6], [0, 6.9, 0.6], [0, 6.7, 3], [-0.8, 7, 8], [-3.2, 9, 12.8], [-7.6, 11.9, 14.9], [-11.8, 13.9, 13.4], [-14, 14, 9.6], [-12.4, 12.2, 5.8], [-8.8, 8.9, 4.4], [-5.2, 5.6, 3.6], [-2.3, 3.1, 1.7], [-0.5, 1.8, -1.2], [0, 1.1, -5], [0, -1.5, -9.5], [0, -8, -13.5], [0, -17, -16], [0, -27, -17.5], [0, -38, -18]];
/** The point `s` blocks along LOOSE (drawn as one even curve), and how long the whole of it is. */
const loose = (() => {
  const c = (i, t) => [0, 1, 2].map(k => { const q = j => LOOSE[Math.max(0, Math.min(LOOSE.length - 1, j))][k], a = q(i - 1), b = q(i), d = q(i + 1), e = q(i + 2); return 0.5 * (2 * b + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t + (3 * b - a - 3 * d + e) * t * t * t); });
  const P = []; for (let i = 0; i < LOOSE.length - 1; i++) for (let k = 0; k < 20; k++) P.push(c(i, k / 20)); const S = [0]; for (let i = 1; i < P.length; i++) S.push(S[i - 1] + Math.hypot(...[0, 1, 2].map(k => P[i][k] - P[i - 1][k])));
  return s => { let i = 1; while (i < S.length - 1 && S[i] < s) i++; const w = Math.max(0, Math.min(1, (s - S[i - 1]) / (S[i] - S[i - 1] || 1))); return P[i].map((v, k) => P[i - 1][k] * (1 - w) + v * w); };
})();
/** How fast (blocks a tick) it goes, `s` along that: it throws itself out, spends it climbing, hangs a moment over them, its head already on them; and falls. */
const PACE = [[0, 2.5], [14, 2.35], [23, 1.5], [28, 0.95], [35, 0.95], [42, 2.2], [50, 3.2], [58, 3.2], [70, 3.0], [200, 3.0]];
const loosePace = s => { let i = 1; while (i < PACE.length - 1 && PACE[i][0] < s) i++; const [a, p] = PACE[i - 1], [b, q] = PACE[i], u = Math.max(0, Math.min(1, (s - a) / (b - a))); return p + (q - p) * u * u * (3 - 2 * u); };
const REIGN = 340;                                                     // (ticks: once they are within, before the dragon ends it, the place is the wielder's: tools/domain3d.py REIGN)
export const COLLAPSE_TICKS = OVER + REIGN;
const hush = (p, on) => { try { p.runCommand(on ? "fog @s push bw:black_hush bw_hush" : "fog @s remove bw_hush"); } catch { /* */ } };      // (the light goes out of the day while it lasts)
world.afterEvents.playerSpawn.subscribe(ev => hush(ev.player, false));
const TOO_GREAT = e => TITANS.has(e.typeId) || e.typeId === "minecraft:ender_dragon" || e.typeId === "minecraft:player" || rooted(e);      // (they are not to be moved; the cuts find them where they are)
const veil = (p, c, a, b, d) => { try { p.camera.fade({ fadeColor: c, fadeTime: { fadeInTime: a, holdTime: b, fadeOutTime: d } }); } catch { /* */ } }, BLACK = { red: 0.02, green: 0, blue: 0.05 }, LIGHT = { red: 0.93, green: 0.88, blue: 1 };
export function blackCollapse(player, st, h, base) {
  const dim = player.dimension, f = face3(player), r = { ...rightOf(f), y: 0 }, o = { ...player.location }, g = onGround(dim, o), live = () => living(player) && player.dimension.id === dim.id;
  action(player, st, "black.heaven", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + HOME + 6); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + REIGN + HOME + 30); effect(player, "resistance", REIGN + SHUTS + 10, 3); plant(player, 40);
  // (indoors the scar is drawn in: as far as the wall before them, and the roof, will let it; within, there is room)
  let room = 16; for (let k = 3; k <= room; k++) if (solidAt(dim, { x: g.x + f.x * k, y: g.y + 2.5, z: g.z + f.z * k })) { room = k; break; }
  let roof = 16; for (let y = 4; y <= 16; y++) if (solidAt(dim, { x: g.x, y: g.y + y, z: g.z })) { roof = y; break; }
  const fit = Math.max(0.4, Math.min(1, room / 16, roof / 16)), R = 18, rent = onGround(dim, add(g, f, 15.5 * fit), 7), heart = { ...rent, y: rent.y + 1.6 };
  const about = () => h.near({ ...g, y: g.y + 2 }, R + 1).filter(alive), eye = () => { try { return player.getHeadLocation(); } catch { return player.location; } };
  // (straight down through the air, every one of them, as the great one is)
  const slit = (p, size) => { const d = sub(eye(), p); spawn3d(dim, "black_cut", p, size, { yaw: yawOf({ x: d.x, z: d.z }) + rnd(-20, 20), roll: 90 + rnd(-9, 9) }); };
  let tear = null, gate = null, L = null, run = 0, pace = 0, D = null, W = null, mid = null, way = null, inner = null, k = 0, n = 0, turn = 0, taken = [], stays = []; const drop = e => { try { if (e?.isValid) e.remove(); } catch { /* gone */ } };
  let reign = 0, crackAt = null, blows = 0, prey = null, fly = null, sat = 0; let struck = false; const STRIKES = 52, loosed = s => { const [a, y, b] = loose(s); return { x: rent.x + (r.x * a - f.x * b) * fit, y: rent.y + y * fit, z: rent.z + (r.z * a - f.z * b) * fit }; };
  const foes = () => [...taken, ...stays].filter(alive), here = () => (mid ? foes() : about());
  const beats = []; for (let t = FIRST, gap = 12; t < STILL; t += Math.max(2, Math.round(gap)), gap *= 0.80) beats.push(t);      // (each sooner after the last)
  const end = () => { st.domain = null; W?.home(player, null); D?.remove(); L?.remove(); drop(gate); drop(inner); drop(way); drop(tear); hush(player, false); };
  /** One of their blows, in there: it finds everything there is, however far; it carries them to whatever is out of reach; it mends them; and to every fourth the dragon answers. */
  const blow = cur => {
    if (!live() || cur.isSkill && cur.move.black) return; const F = foes(), l = player.location, late = Math.min(1, reign / REIGN), heavy = cur.move.heavy || cur.isSkill; blows++;
    const near = [...F].sort((a, b) => Math.hypot(a.location.x - l.x, a.location.z - l.z) - Math.hypot(b.location.x - l.x, b.location.z - l.z)); const e0 = near[0];
    if (e0 && !cur.isSkill) { const d = sub(e0.location, l), q = Math.hypot(d.x, d.z); if (q > 3.4) try { knock(player, { x: d.x / q, z: d.z / q }, Math.min(3.2, 0.36 * (q - 2)), 0.06); motes(dim, "jb", "smoke", { ...l, y: l.y + 0.9 }, { n: 3, r: 0.6, h: 1.4, size: 0.6, life: 0.6 }); } catch { /* */ } }
    after(3, () => {
      if (!live() || !reign) return; for (const e of F) if (alive(e)) h.deal(e, base * (heavy ? 0.2 : 0.11) * (1 + 0.6 * late));
      const seen = near.filter(e => alive(e) && !stays.includes(e)).slice(0, heavy ? 5 : 3); for (const e of seen) { const p = chest(e); cut(dim, { x: p.x, y: p.y + 0.3, z: p.z }, eye(), (heavy ? 1.25 : 0.8) + 0.4 * late); motes(dim, "jb", "spark", p, { n: 6, sp: 10, size: 0.32, life: 0.5 }); }
      if (heavy && seen[0]) { const g1 = { ...seen[0].location, y: mid.y }; rift(player, dim, g1, 0.75 + 0.3 * late, 4.5); sfx(player, "bw.el_shatter", 0.7, 0.55); shake(player, 0.45, 0.2); }
      sfx(player, "bw.clash", 0.4, 0.35 + 0.2 * late);
      try { const c = player.getComponent("minecraft:health"); c.setCurrentValue(Math.min(c.effectiveMax, c.currentValue + c.effectiveMax * 0.04)); } catch { /* */ }
    });
    if (blows % 4 === 0 && e0 && !prey) { prey = e0; sfx(player, "bw.el_roar", 0.7, 0.7); }
  };
  /** A tick of it. The dragon goes round over the field by itself: it has a way it is going and can only bend it so fast, so whatever it does is one curve. True when it is over. */
  const rule = () => {
    const F = foes(), left = REIGN - reign; reign++;
    if (reign === 2) { st.domain = { blow }; st.artAt = 0; st.busyUntil = now() + 10; effect(player, "speed", REIGN, 1); effect(player, "jump_boost", REIGN, 1); effect(player, "haste", REIGN, 2); flash(st, "bw.skill.blackdragon_domain", now(), 60); for (const e of F) { effect(e, "slowness", REIGN, 2); if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, 26); } catch { /* gone */ } } }
    if (W && reign % 5 === 0) W.keep(); if (W && reign % 10 === 0) W.gather(player.location);      // (what falls in there comes to the one it belongs to)
    if (reign % 60 === 0) motes(dim, "jb", "fall", mid, { n: 26, dur: 3, r: 15, h: 12, v: 0.8, size: 0.26, life: 4 });
    if (F.length || stays.length) sat = 0; else if (++sat > 24 && left > 44) reign = REIGN - 44;                          // (none left: it does not wait)
    if (reign === 12) { const q = add(crackAt, nrm({ x: mid.x - crackAt.x, y: 0, z: mid.z - crackAt.z }), 0.5); L = new Stream(dim, "bw:black_dragon", { ...q, y: mid.y + 5 }, { size: 0.95, joints: 40, joint: 0.5625, dragon: true }); L.banks = 16; L.gape = 0.9; fly = { v: nrm({ x: mid.x - q.x, y: 0.5, z: mid.z - q.z }), s: 1.5, p: { ...q, y: mid.y + 5 } }; sfx(player, "bw.el_roar", 1, 0.42); shake(player, 0.9, 0.5); }
    if (L && fly) {
      const p = fly.p; let to, fast = 1.0, bend = 0.085;
      if (left < 36) { to = { ...crackAt, y: mid.y + 5 }; const i_ = nrm({ x: crackAt.x - mid.x, y: 0, z: crackAt.z - mid.z }); if (Math.hypot(p.x - to.x, p.z - to.z) < 6) to = add(to, i_, 14); fast = 1.7; bend = 0.16; }      // (back into the crack it came out of)
      else if (prey && alive(prey)) {
        to = chest(prey); fast = 1.9; bend = 0.15; const d = Math.hypot(p.x - to.x, p.y - to.y, p.z - to.z);
        if (d < 2.6) { const g1 = { ...prey.location, y: mid.y }; prey = null; sfx(player, "bw.el_roar", 0.8, 0.8); boom(dim, g1, 0.55, 0.8); shake(player, 0.9, 0.35); grand(dim, "jb", g1, 6); motes(dim, "jb", "rubble", g1, { n: 10, sp: 9, size: 0.38, life: 1.1 }); for (const e of F) if (alive(e) && Math.hypot(e.location.x - g1.x, e.location.z - g1.z) < 4.5) { h.deal(e, base * 0.75); if (!TOO_GREAT(e)) hurl(e, fly.v, 0.5, 0.45); } }
        else if (d > 5) L.gape = 0.35; else L.gape = 0.95;
      } else { prey = null; const a = Math.atan2(p.z - mid.z, p.x - mid.x) + 0.55; to = { x: mid.x + 14.5 * Math.cos(a), y: mid.y + 10.5 + 2.2 * Math.sin(reign * 0.045), z: mid.z + 14.5 * Math.sin(a) }; L.gape += (0.15 - L.gape) * 0.08; }
      const want = nrm(sub(to, p)), dot = Math.max(-1, Math.min(1, want.x * fly.v.x + want.y * fly.v.y + want.z * fly.v.z)), ang = Math.acos(dot), u = ang < 1e-3 ? 1 : Math.min(1, bend / ang); fly.v = nrm({ x: fly.v.x + (want.x - fly.v.x) * u, y: fly.v.y + (want.y - fly.v.y) * u, z: fly.v.z + (want.z - fly.v.z) * u }); if (dot < -0.98) fly.v = nrm({ x: fly.v.x - fly.v.z * 0.1, y: fly.v.y + 0.05, z: fly.v.z + fly.v.x * 0.1 });
      if (p.y < mid.y + 1.4 && fly.v.y < 0.12) fly.v = nrm({ ...fly.v, y: 0.16 }); fly.s += (fast - fly.s) * 0.12; fly.p = add(p, fly.v, fly.s); L.go(fly.p); if (reign % 3 === 0) motes(dim, "jb", "smoke", L.body(0.1), { n: 1, r: 0.8, h: 0.8, size: 0.7, life: 0.9 });
    }
    if (left === 60 || left === 40 || left === 24) { sfx(player, "bw.el_shatter", 0.8, 0.5); shake(player, 0.5, 0.4); motes(dim, "jb", "rubble", mid, { n: 10, sp: 7, size: 0.34, life: 1.1 }); }
    if (left === 6) veil(player, BLACK, 0.25, 0.1, 0.4);
    return left <= 0;
  };
  /** And then it ends it: they stand where they came in, those who are left before them, and nothing moves. */
  const finish = () => {
    st.domain = null; st.artAt = now() + 130; prey = null; L?.remove(); L = null; st.cur = null; st.busyUntil = now() + HOME - IN + 6; plant(player, OUT - IN); action(player, st, "azure.loose", now());
    if (W) { try { player.teleport(mid, { keepVelocity: false, facingLocation: add({ ...mid, y: mid.y + 1.6 }, f, 10) }); } catch { /* */ } taken.filter(alive).forEach((e, i) => { const a = Math.atan2(f.z, f.x) + (i % 2 ? 1 : -1) * (0.18 + 0.33 * Math.floor(i / 2 % 4)), q = 9.6 + 2.2 * (i % 3) - 0.4 * Math.floor(i / 8); try { e.teleport({ x: mid.x + q * Math.cos(a), y: mid.y, z: mid.z + q * Math.sin(a) }, { keepVelocity: false }); } catch { /* gone */ } }); }
    for (const e of taken) if (alive(e)) { if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, OUT - IN + 4); } catch { /* gone */ } else effect(e, "slowness", OUT - IN, 3); }
    D = new Flight(dim, "black", mid, f, 1); sfx(player, "bw.clash", 1, 0.2);
  };
  const step = () => {
    if (!live()) { end(); return; }
    if (reign > 0) {                                                  // the place is theirs
      if (rule()) { reign = 0; finish(); } after(1, step); return;
    }
    k++;
    if (k === 1) {                                                    // a sword of qi, from their hands to the sky (tools/leap3d.py: at size 5 thirty-two blocks; it is down at 1.1 s)
      spawn3d(dim, "black_heaven", { x: g.x, y: g.y, z: g.z }, 5 * fit, { yaw: yawOf(f), keep: true }); sfx(player, "bw.clash", 0.9, 0.3); sfx(player, "bw.el_swish", 1, 0.35); motes(dim, "jb", "fall", g, { n: 24, dur: 1, r: 7 * fit, h: 9 * fit, v: -1.2, size: 0.24, life: 1.2 });
    }
    if (k === 7 || k === 12) { shake(player, 0.25 + 0.03 * k, 0.4); sfx(player, "bw.el_swish", 0.9, 0.3 + 0.01 * k); motes(dim, "jb", "rubble", g, { n: 7, r: 3, sp: 5, size: 0.26, life: 0.9 }); }
    if (k === 16) { sfx(player, "bw.swing_heavy", 1, 0.35); sfx(player, "bw.el_roar", 0.7, 0.35); }
    if (k === LINE - 1) tear = spawn3d(dim, "black_tear", rent, 4 * fit, { yaw: yawOf({ x: -f.x, z: -f.z }), life: 32, keep: true });      // (it is there as the blade goes by: a hair of light, from the top down)
    if (k === LINE) {                                                 // one stroke, straight down: and there it is, from the sky to the ground
      sfx(player, "bw.swing_heavy", 1, 0.5); sfx(player, "bw.clash", 1, 0.22); shake(player, 1.1, 0.35);
      grand(dim, "jb", rent, 8 * fit); for (const q of [4, 8, 12]) motes(dim, "jb", "rubble", onGround(dim, add(g, f, q * fit), 7), { n: 7, sp: 8, size: 0.36, life: 1 });
      for (const e of about()) { h.deal(e, base * 0.8); effect(e, "weakness", REIGN + SHUTS, 2); }
      for (const e of h.near({ ...g, y: g.y + 2 }, 32 * fit)) { const d = sub(e.location, g), a = d.x * f.x + d.z * f.z; if (a > 0 && Math.abs(d.x * r.x + d.z * r.z) < 3.2 && alive(e)) h.deal(e, base * 0.8); }      // (and whoever stands under the blade, once more)
      for (let i = 0; i < 5; i++) after(i, () => { const q = onGround(dim, add(g, f, (5 + 5.5 * i) * fit), 7); grand(dim, "jb", q, (4 + i) * fit); motes(dim, "jb", "smoke", q, { n: 3, r: 2.4, h: 2, size: 0.9, life: 1.3 }); });
    }
    if (k === LINE + 3 || k === LINE + 7 || k === LINE + 10) {        // and it cracks: across the sky and along the ground, further each time
      const n_ = k === LINE + 3 ? 0 : k === LINE + 7 ? 1 : 2, up_ = { ...rent, y: rent.y + (4 + 3 * n_) * fit }; sfx(player, "bw.el_shatter", 0.75 + 0.12 * n_, 0.85 - 0.13 * n_); try { dim.playSound("random.glass", up_, { volume: 1, pitch: 0.55 - 0.08 * n_ }); } catch { /* */ } shake(player, 0.35 + 0.2 * n_, 0.12);
      motes(dim, "jb", "spark", up_, { n: 9 + 4 * n_, sp: 8 + 3 * n_, size: 0.34, life: 0.6 }); motes(dim, "jb", "rubble", onGround(dim, add(g, f, (5 + 4 * n_) * fit), 7), { n: 6, sp: 6, size: 0.3, life: 0.8 }); for (const e of about()) if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, 8); } catch { /* gone */ }
    }
    if (k === GIVES) {                                                // a breath; and it gives
      sfx(player, "bw.el_shatter", 1, 0.32); sfx(player, "bw.clash", 1, 0.2); boom(dim, heart, 0.35); shake(player, 1.5, 0.5); hush(player, true); veil(player, BLACK, 0, 0.05, 0.3); const q = { ...rent, y: rent.y + 6 * fit };
      grand(dim, "jb", rent, 13 * fit); spawn3d(dim, "black_scales", q, 1.7 * fit, { yaw: rnd(0, 360) }); motes(dim, "jb", "rubble", rent, { n: 16, sp: 11, size: 0.42, life: 1.2 }); for (const e of about()) h.deal(e, base * 0.5);
    }
    if (k > GIVES && k < IN) {                                     // everything is drawn into it; and they after it
      const pull = Math.min(1, (k - GIVES) / 16); if (k % 2 === 0) for (const e of about()) { if (TOO_GREAT(e)) continue; const d = sub(heart, e.location), l = Math.hypot(d.x, d.z) || 1; try { hurl(e, { x: d.x / l, z: d.z / l }, l < 1.4 ? 0.02 : Math.min(1.7, (0.35 + l * 0.09) * pull), l < 5 ? Math.max(-0.1, Math.min(0.36, (d.y + 1) * 0.16)) : 0.09); } catch { /* gone */ } }
      if (k >= GIVES + 14 && k % 2 === 0) { const d = sub(heart, player.location), l = Math.hypot(d.x, d.z) || 1, u = (k - GIVES - 14) / 16; if (l > 2.2 && !solidAt(dim, add({ ...player.location, y: player.location.y + 1 }, f, 1.2))) try { knock(player, { x: d.x / l, z: d.z / l }, 0.5 + 1.5 * u, 0.10 + 0.12 * u); } catch { /* */ } }
      if (k % 4 === 0) { const a = rnd(0, 6.28), q = rnd(4, 11) * fit, p = onGround(dim, { x: rent.x + q * Math.cos(a), y: rent.y, z: rent.z + q * Math.sin(a) }, 7); motes(dim, "jb", "rubble", p, { n: 6, sp: 6, size: 0.32, life: 0.9 }); }
      if (k % 6 === 0) { shake(player, 0.25 + 0.5 * pull, 0.35); sfx(player, "bw.el_swish", 0.9, 0.3 + 0.15 * pull); }
    }
    if (k === DARK) { veil(player, BLACK, 0.25, 0.35, 0.7); sfx(player, "bw.clash", 1, 0.2); }
    if (k === IN) {                                                   // within: the Black Dragon's own space
      const F = about(); W = realm(dim, o); mid = W ? { ...W.mid } : { ...g }; const spot = i => { const a = Math.atan2(f.z, f.x) + (i % 2 ? 1 : -1) * (0.18 + 0.33 * Math.floor(i / 2 % 4)), q = 9.6 + 2.2 * (i % 3) - 0.4 * Math.floor(i / 8); return { x: mid.x + q * Math.cos(a), y: mid.y, z: mid.z + q * Math.sin(a) }; };
      const foot = i => { const a = i * 2.4, q = 1.2 + 0.4 * (i % 5), p = onGround(dim, { x: rent.x - f.x * 2.5 * fit + q * Math.cos(a), y: rent.y + 0.5, z: rent.z - f.z * 2.5 * fit + q * Math.sin(a) }, 5); return solidAt(dim, { ...p, y: p.y + 0.5 }) || solidAt(dim, { ...p, y: p.y + 1.5 }) || !solidAt(dim, { ...p, y: p.y - 0.5 }) ? null : p; };
      let i = 0; for (const e of F) { if (W && !TOO_GREAT(e) && taken.length < 24 && W.take(e, spot(i), foot(i) ?? { ...e.location })) { taken.push(e); i++; } else if (W) stays.push(e); else taken.push(e); }
      if (W) W.take(player, mid, o, { facingLocation: add({ ...mid, y: mid.y + 1.6 }, f, 10) }); else if (Math.hypot(player.location.x - o.x, player.location.z - o.z) > 2) try { player.teleport(o, { keepVelocity: false }); } catch { /* */ }
      inner = spawn3d(dim, "black_realm", mid, 9, { yaw: yawOf(f), life: 26, keep: true }); way = spawn3d(dim, "black_way", add(mid, f, 15.5), 4, { yaw: yawOf({ x: -f.x, z: -f.z }), life: 26, keep: true }); plant(player, 12); effect(player, "night_vision", REIGN + OUT - IN + 230, 0);
      const w = add(add({ ...mid }, r, GATE[0]), f, GATE[1]), i_ = nrm({ x: mid.x - w.x, y: 0, z: mid.z - w.z }); gate = spawn3d(dim, "black_tear", w, 2.7, { yaw: yawOf(i_), life: 24, keep: true });      // (its wall cracks from top to bottom, and it is there that the dragon comes from)
      after(10, () => { if (!mid || !live()) return; const q = add(w, i_, 2); grand(dim, "jb", { ...q, y: q.y + 5 }, 7); motes(dim, "jb", "rubble", q, { n: 14, sp: 9, size: 0.42, life: 1.2 }); spawn3d(dim, "black_scales", { ...q, y: q.y + 5 }, 1.5, { yaw: rnd(0, 360) }); sfx(player, "bw.el_shatter", 1, 0.35); shake(player, 0.9, 0.5); });
      motes(dim, "jb", "fall", mid, { n: 40, dur: 6, r: 14, h: 12, v: 0.8, size: 0.26, life: 4 }); crackAt = w; reign = 1; after(1, step); return;
    }
    if (W && k > IN && k < OUT + 8 && k % 5 === 0) W.keep();
    if (k === IN + 10) sfx(player, "bw.el_roar", 0.9, 0.3);
    if (beats[n] === k) {                                             // nothing is aimed, and nothing misses
      const F = here(), late = n / beats.length; n++; if (F.length) { sfx(player, "bw.swing", 0.55, 0.55 + 0.5 * late); if (n % 3 === 0) sfx(player, "bw.hit", 0.8, 0.6); }
      for (const e of F) h.deal(e, base * 0.32); const seen = F.filter(e => !stays.includes(e)), shown = Math.min(seen.length, late < 0.5 ? 6 : 4); for (let i = 0; i < shown; i++) { const e = seen[(turn++) % seen.length]; if (!alive(e)) continue; const p = chest(e); slit({ x: p.x + rnd(-0.4, 0.4), y: p.y + rnd(0.2, 0.9), z: p.z + rnd(-0.4, 0.4) }, rnd(0.6, 0.85) + 0.3 * late); motes(dim, "jb", "spark", p, { n: 5, sp: 9, size: 0.3, life: 0.5 }); if (n % 3 === 0) motes(dim, "jb", "burst", p, { n: 8, r: 2, size: 0.32, life: 0.7 }); }
      if (!seen.length || late > 0.5) { const a = Math.atan2(f.z, f.x) + rnd(-1.0, 1.0), q = rnd(10, 15); slit({ x: mid.x + q * Math.cos(a), y: mid.y + rnd(3, 6), z: mid.z + q * Math.sin(a) }, rnd(1.0, 1.9)); }      // (and through the empty air, before them: never across their own eyes)
      if (n % 3 === 1) sfx(player, "bw.el_shatter", 0.45, 0.5 + 0.4 * late); if (late > 0.5) shake(player, 0.15 + 0.2 * late, 0.12);
    }
    if (D && D.tick < D.ticks - 1 && k > IN) { D.step(); if (k > STILL + 2 && k < OUT && k % 2) motes(dim, "jb", "smoke", D.body(0.1), { n: 2, r: 0.8, h: 0.8, size: 0.6, life: 0.8 }); }
    if (k === IN + 50) reveal(player, st, dim, mid, f, r, 1, 24);
    if (k === STILL + 4) sfx(player, "bw.el_roar", 1, 0.45);
    if (k === OUT) {                                                  // it goes through; and that space does not hold either
      sfx(player, "bw.el_shatter", 1, 0.3); sfx(player, "bw.clash", 1, 0.25); sfx(player, "bw.el_roar", 1, 0.3); shake(player, 1.4, 0.7); const q = add(mid, f, 15); grand(dim, "jb", { ...q, y: q.y + 5 }, 11); spawn3d(dim, "black_scales", { ...q, y: q.y + 6 }, 1.8, { yaw: rnd(0, 360) });
      for (const e of here()) h.deal(e, base * 1.2);
    }
    if (k === HOME - 7) veil(player, LIGHT, 0.25, 0.2, 0.45);
    if (k === HOME) {                                                 // back; and the scar still open
      W?.home(player, heart); D?.remove(); D = null; drop(gate); drop(inner); drop(way); try { player.removeEffect("night_vision"); } catch { /* */ } sfx(player, "bw.swing", 1, 0.35);
      for (const e of foes()) if (!UNSTOPPABLE.has(e.typeId)) try { stun(e, SHUTS - HOME - 14); } catch { /* gone */ }
    }
    if (k === HOME + 3) {                                             // and out of it, the dragon
      const b = { x: -f.x, y: 0, z: -f.z }, q = add(rent, b, 1); L = new Stream(dim, "bw:black_dragon", loosed(0), { size: 1.05 * fit, joints: 40, joint: 0.5625, dragon: true }); L.gape = 0.9; L.banks = 14; sfx(player, "bw.el_roar", 1, 0.45); sfx(player, "bw.el_shatter", 1, 0.35); boom(dim, heart, 0.45); shake(player, 1.5, 0.6);
      grand(dim, "jb", { ...q, y: q.y + 6 * fit }, 9 * fit); motes(dim, "jb", "rubble", q, { n: 16, sp: 10, size: 0.42, life: 1.2 }); spawn3d(dim, "black_scales", { ...q, y: q.y + 6 * fit }, 1.9 * fit, { yaw: rnd(0, 360) });
    }
    if (L && k > HOME + 3) {                                          // over them, about over the wielder's head, and down; and in where it came from
      const t = k - HOME - 3; pace += (loosePace(run) - pace) * (t < 4 ? 0.5 : 0.3); run += pace; L.gape = run > 28 && run < 56 ? 0.95 : Math.max(0.25, 0.9 - t * 0.05); L.go(loosed(run));
      if (k % 2) motes(dim, "jb", "smoke", L.body(0.1), { n: 1, r: 0.8, h: 0.8, size: 0.7, life: 0.9 }); if (k % 4 === 0) motes(dim, "jb", "burst", L.body(rnd(0.1, 0.7)), { n: 5, r: 1.8, size: 0.3, life: 0.7, up: 0.4 });
      if (!struck && run > STRIKES) { struck = true; const g2 = onGround(dim, add(rent, f, -2.4 * fit), 5); sfx(player, "bw.el_roar", 0.9, 0.6); boom(dim, g2, 0.4); sfx(player, "bw.clash", 1, 0.25); shake(player, 1.5, 0.6); rift(player, dim, g2, 1.3 * fit, 8 * fit); motes(dim, "jb", "fall", g2, { n: 30, dur: 1.4, r: 6, h: 7, size: 0.3 }); for (const e of new Set([...foes(), ...h.near({ ...g2, y: g2.y + 1 }, 5)])) if (alive(e)) h.deal(e, base * 2.2); }
    }
    if (k === SHUTS) {                                                // it is through; and it shuts after it
      L?.remove(); L = null; drop(tear); tear = spawn3d(dim, "black_mend", rent, 4 * fit, { yaw: yawOf({ x: -f.x, z: -f.z }), life: 2.4, keep: true }); hush(player, false); sfx(player, "bw.swing", 1, 0.35);
    }
    if (k === SHUTS + 8) {                                            // shut
      const F = foes(); boom(dim, heart, 0.3); sfx(player, "bw.clash", 1, 0.2); sfx(player, "bw.el_shatter", 1, 0.3); shake(player, 1.6, 0.9); grand(dim, "jb", rent, 13 * fit); after(4, () => grand(dim, "jb", rent, 9 * fit)); spawn3d(dim, "black_scales", { ...rent, y: rent.y + 3 * fit }, 2.2 * fit, { yaw: rnd(0, 360) });
      F.forEach((e, i) => { h.deal(e, base * 2.8); if (i < 6) { const q = chest(e); slit(q, 1.6); starburst(dim, q, 3, PALE); blaze(dim, "jb", q, 3); } const w = away(e, rent); after(1, () => { if (alive(e)) hurl(e, w, 0.8, 0.6); }); });
    }
    if (k > SHUTS + 12 && k < OVER - 8 && k % 5 === 0) { const a = rnd(0, 6.28), q = rnd(1, 9) * fit, p = onGround(dim, { x: rent.x + q * Math.cos(a), y: rent.y, z: rent.z + q * Math.sin(a) }, 7); motes(dim, "jb", "rubble", p, { n: 7, sp: 6, size: 0.34, life: 1 }); motes(dim, "jb", "smoke", p, { n: 2, r: 1.6, h: 2, size: 0.75, life: 1.4 }); if (k % 10 === 0) sfx(player, "bw.el_shatter", 0.5, rnd(0.4, 0.65)); }
    if (k === SHUTS + 12) motes(dim, "jb", "fall", rent, { n: 50, dur: 1.6, r: 11 * fit, h: 10 * fit, v: 2.4, size: 0.32, life: 2.6 });
    if (k < OVER + 4) after(1, step); else end();
  };
  after(1, () => { if (live()) step(); });
}
