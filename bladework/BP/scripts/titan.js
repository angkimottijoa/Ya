// The two giants' brain (docs/bosses.md): the Thorn-Crowned King and the Coil Sovereign.
// A giant does not use the game's own melee or pathfinding. This file turns it, walks it, picks its strings, shows
// every blow three ways before it comes (the pose, a sound, a mark on the ground), and then hits exactly what the
// weapon sweeps: the blade, fists, tail and scythes are replayed from tracks made at build time out of the very
// clips the client shows (titan_data.js), so a low cut can be jumped and a downward one side-stepped.
import { world, system } from "@minecraft/server";
import { getState } from "./state.js";
import { TITANS, REACH } from "./config.js";
import { mobStrike } from "./mobs.js";
import { TITAN } from "./titan_data.js";
import { homeView, foundNear, anyFound, rescanOn, now, alive, sfx, effect, health, shake, after, starburst, streak, ring, embers, mark, knock, clash, strokeArc, STRIKE } from "./util.js";
import { action, STYLE } from "./living.js";
import { classify } from "./weapons.js";
import { CLASSES } from "./moves.js";
import { sharePct } from "./rpg.js";

export const KING = "bw:thorn_king", SERPENT = "bw:coil_sovereign";
const UP = { x: 0, y: 1, z: 0 };
const WHITE = [1, 1, 1], RED = [1, 0.08, 0.08], GREEN = [0.35, 1, 0.3], COLD = [0.55, 0.85, 1], LAVA = [1, 0.5, 0.15];
const LIGHT = 14, HEAVY = 26;                     // raw damage (a boss: diamond armour does not make it safe)

const KIND = {
  [KING]: { key: "king", name: "가시관의 폐왕", stance: 120, parry: 12, body: 1.1, top: 7, speed: 0.3, turn: 26, keep: 4.2, tint: COLD, headUp: 6.2, dodge: [0.5, 0.6, 0.7], dodgeCd: 26, slide: 4.6, guard: [0.55, 0.65, 0.75], guardCd: 20 },
  [SERPENT]: { key: "serpent", name: "나선의 사왕", stance: 145, parry: 7, body: 3.0, top: 4, speed: 0.26, turn: 20, keep: 5.6, tint: LAVA, headUp: 9, dodge: [0.42, 0.52, 0.62], dodgeCd: 30, slide: 5.2, guard: [0.45, 0.55, 0.65], guardCd: 24 },
};

// ---- small geometry -------------------------------------------------------------------------------------------------
const rad = d => d * Math.PI / 180;
const fwdOf = yaw => ({ x: -Math.sin(rad(yaw)), z: Math.cos(rad(yaw)) });
const yawTo = (dx, dz) => Math.atan2(-dx, dz) * 180 / Math.PI;
const wrap = a => ((a + 540) % 360) - 180;
/** A point given in the giant's own frame (x to its right, y up, z ahead), in the world. */
function place(b, loc, p) {
  const f = fwdOf(b.yaw);
  return { x: loc.x - f.z * p[0] + f.x * p[2], y: loc.y + p[1], z: loc.z + f.x * p[0] + f.z * p[2] };
}
function segDist(p, a, c) {
  const vx = c.x - a.x, vy = c.y - a.y, vz = c.z - a.z, wx = p.x - a.x, wy = p.y - a.y, wz = p.z - a.z;
  const L = vx * vx + vy * vy + vz * vz, k = L > 1e-6 ? Math.max(0, Math.min(1, (wx * vx + wy * vy + wz * vz) / L)) : 0;
  return Math.hypot(wx - vx * k, wy - vy * k, wz - vz * k);
}
/** How near a player's body (three points up its height) comes to a segment. */
function bodyDist(player, a, c) {
  const l = player.location; let d = 99;
  for (const h of [0.25, 0.9, 1.55]) d = Math.min(d, segDist({ x: l.x, y: l.y + h, z: l.z }, a, c));
  return d;
}
const playersNear = (mob, r) => { try { return mob.dimension.getPlayers({ location: mob.location, maxDistance: r }).filter(p => alive(p) && !creative(p)); } catch { return []; } };
const creative = p => { try { const g = String(p.getGameMode()).toLowerCase(); return g === "creative" || g === "spectator"; } catch { return false; } };
const clear = (dim, p) => { try { const k = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }); return !k || k.isAir || k.isLiquid || !k.isSolid; } catch { return false; } };
const setProp = (mob, k, v) => { try { mob.setProperty(k, v); } catch { /* an older entity file */ } };
const getProp = (mob, k, d) => { try { return mob.getProperty(k) ?? d; } catch { return d; } };

// ---- brains ---------------------------------------------------------------------------------------------------------
const brains = new Map();
function brainOf(mob) {
  let b = brains.get(mob.id);
  if (b) return b;
  const K = KIND[mob.typeId], t = now(), seen = getProp(mob, "bw:phase", 0) > 0;
  let yaw = 0; try { yaw = mob.getRotation().y; } catch { /* default */ }
  b = { K, D: TITAN[K.key], yaw, phase: Math.max(1, getProp(mob, "bw:phase", 1)), parts: getProp(mob, "bw:parts", 0), stance: K.stance, need: K.stance, breaks: 0,
        lastHurt: -999, next: t + 20, move: null, queue: [], state: "idle", until: 0, home: { ...mob.location }, idleSince: t, lone: 0,
        struck: new Set(), safe: new Map(), nearSince: -1, farSince: -1, backSince: -1, last: null, lastString: null, lastS4: t, ultAt: -9999, ultDue: false,
        phaseDue: false, parries: [], wear: {}, open: [], waves: [], dodgeAt: -999, dodgeUntil: 0, reads: new Map(), score: {}, counter: false, parryAt: -999, lockUntil: 0, lockAgain: 0, flinchAgain: 0, riposte: null, gait: 0,
        chargeAt: -999, grabAt: -999, guardAt: -999, hits: [], thrown: new Map(), nStr: 0, grabN: 0, field: null };
  brains.set(mob.id, b);
  if (!seen) { setProp(mob, "bw:phase", 1); enter(mob, b, t); }
  gauge(mob, b);
  return b;
}
const play = (mob, b, clip) => { try { mob.playAnimation(`animation.bw.${b.K.key === "king" ? "thorn_king" : "coil_sovereign"}.${clip}`, { blendOutTime: 0.15 }); } catch { /* gone */ } };
const rest = mob => { try { mob.playAnimation("animation.bw.none", { blendOutTime: 0.2 }); } catch { /* gone */ } };
function face(mob, b, loc = mob.location) {
  try { mob.teleport(loc, { rotation: { x: 0, y: b.yaw }, keepVelocity: false }); } catch { /* unloaded */ }
}
/** Over its head: the name, what is left of it, and its stance as a row of pips. The King's crown shows it too (its thorns break off). */
function gauge(mob, b) {
  const n = 8, k = Math.max(0, Math.min(n, Math.ceil(b.stance / b.need * n)));
  let hp = ""; try { const h = mob.getComponent("minecraft:health"), q = Math.max(0, Math.min(12, Math.ceil(h.currentValue / h.effectiveMax * 12))); hp = `\n§c${"▌".repeat(q)}§8${"▌".repeat(12 - q)}§r`; } catch { /* gone */ }
  try { mob.nameTag = `${b.K.name}${hp}\n${"◆".repeat(k)}${"◇".repeat(n - k)}`; } catch { /* gone */ }
  if (b.K.key === "king") setProp(mob, "bw:crown", Math.max(0, Math.min(12, Math.ceil(b.stance / b.need * 12))));
}
function busy(mob, b, state, ticks, clip) {
  b.state = state; b.until = now() + ticks; b.move = null; b.queue = [];
  if (clip) play(mob, b, clip);
}
function enter(mob, b, t) {
  busy(mob, b, "enter", 60, "enter"); effect(mob, "resistance", 62, 255);
  sfx(mob, "bw.thud", 1, 0.4); sfx(mob, "bw.draw", 1, 0.5);
  for (let i = 0; i < 5; i++) after(4 + i * 10, () => { if (alive(mob)) { ring(mob.dimension, { ...mob.location, y: mob.location.y + 0.15 }, UP, 2 + i * 1.6, 0.6, b.K.tint); for (const p of playersNear(mob, 24)) shake(p, 0.25 + i * 0.1, 0.4); } });
}

// ---- close cameras ---------------------------------------------------------------------------------------------------
const later = (n, fn) => (n <= 0 ? fn() : after(n, fn));
function eyeClear(dim, eye, look) {       // a camera inside a wall is pulled toward what it looks at
  for (let i = 0; i < 5; i++) { if (clear(dim, eye)) return eye; eye = { x: (eye.x + look.x) / 2, y: (eye.y + look.y) / 2 + 0.4, z: (eye.z + look.z) / 2 }; }
  return null;
}
function endCam(p, st) { st.cineUntil = 0; st.titanCam = 0; homeView(p, st); }
/** A close camera for a moment. frames: [tick, eye(p), look(p), easeSeconds]. Not shown when the Codex turns showpiece cameras off. */
function closeUp(players, ticks, frames) {
  for (const p of players) {
    if (!alive(p)) continue;
    const st = getState(p);
    if ((st.cine ?? 0) >= 2 || (st.cam ?? 0) === 0) continue;      // (nor for who plays in first person)
    const key = now() + Math.random(); st.titanCam = key; st.camOn = true; st.cineUntil = now() + ticks + 1;
    for (const [at, eye, look, ease] of frames) later(at, () => {
      if (!alive(p) || st.titanCam !== key) return;
      const L = look(p), E = eyeClear(p.dimension, eye(p), L);
      if (!E) return;
      try { p.camera.setCamera("minecraft:free", { location: E, facingLocation: L, easeOptions: { easeTime: ease, easeType: "OutCubic" } }); } catch { /* camera API unavailable */ }
    });
    after(ticks, () => { if (st.titanCam === key) endCam(p, st); });
  }
}
/** What it has learnt of one player: how often they guard, parry, dodge, and dodge too soon (each between 0 and 1). */
function readOf(b, p) {
  let r = b.reads.get(p.id);
  if (!r) { r = { guard: 0.2, parry: 0, dodge: 0.3, early: 0, swings: [] }; b.reads.set(p.id, r); }
  return r;
}
const mix = (old, v, k = 0.3) => old * (1 - k) + (v ? 1 : 0) * k;
/** Each swing while held loosens the grip: every one takes something off what the hold will do, and enough of them tear the player free. */
const holdCut = h => Math.min(0.55, (h?.n ?? 0) * 0.07);
function struggle(mob, b, p) {
  const h = b.hold; if (!h || h.p !== p) return;
  h.n++; h.cut = holdCut(h);
  const dim = mob.dimension, at = { x: p.location.x, y: p.location.y + 1, z: p.location.z };
  starburst(dim, at, 1.4 + h.n * 0.3, [1, 0.9, 0.5]); sfx(p, "bw.clash", 0.7, 1.2 + h.n * 0.08); shake(p, 0.3, 0.15);
  try { p.onScreenDisplay.setActionBar(`§e§l${"■".repeat(h.n)}${"□".repeat(Math.max(0, h.need - h.n))}`); } catch { /* old API */ }
  if (h.n < h.need) return;
  // free: the hand (or the tail) is struck open, the giant reels
  const tail = !!h.o?.tail; b.hold = null; b.grab = null;
  try { p.removeEffect("slowness"); } catch { /* gone */ }
  const st = getState(p); endCam(p, st); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 16);
  const f = fwdOf(b.yaw); knock(p, { x: -f.x, z: -f.z }, -1.2, 0.5);
  try { p.onScreenDisplay.setActionBar("§a§l탈출!"); } catch { /* old API */ }
  starburst(dim, at, 6, WHITE); for (let i = 0; i < 8; i++) { const g = fwdOf(i * 45); streak(dim, { x: at.x + g.x, y: at.y, z: at.z + g.z }, { x: g.x, y: 0.3, z: g.z }, 2.5, i % 2 ? WHITE : b.K.tint); }
  sfx(mob, "bw.clash", 1, 0.6); sfx(mob, "bw.thud", 1, 0.8); for (const q of playersNear(mob, 20)) shake(q, 0.8, 0.3);
  try { mob.applyDamage(14, { cause: "entityAttack", damagingEntity: p }); } catch { /* gone */ }
  b.stance -= b.need * 0.22;
  if (b.stance <= 0) { b.stance = 0; gauge(mob, b); collapse(mob, b, now()); return; }
  gauge(mob, b);
  busy(mob, b, "reel", 36, b.K.key === "king" ? "parried" : "scythe_break");
  b.open = [{ part: tail ? "tail" : "hand", until: now() + 36, at: place(b, mob.location, [0, 1.6, b.K.body + 1.4]), r: 2.4, dmg: 1.4, stance: 2 }];
}

// ---- telling a blow before it comes ---------------------------------------------------------------------------------
function tell(mob, b, color, pitch, light = false) {
  const l = mob.location, dim = mob.dimension, h = b.K.key === "king" ? 5.4 : 7.5;
  if (light) { starburst(dim, place(b, l, [0.8, h * 0.55, 1.2]), 1.4, b.K.tint); sfx(mob, "bw.swing", 0.6, 1.4 + pitch * 0.2); return; }
  starburst(dim, { x: l.x, y: l.y + h, z: l.z }, color === RED ? 5 : 3.4, color);
  starburst(dim, { x: l.x, y: l.y + 1.6, z: l.z }, color === RED ? 3 : 2, color);       // (at the players' own eye level too)
  sfx(mob, "bw.draw", 1, pitch);
  if (color === RED) { sfx(mob, "bw.clash", 1, 0.4); ring(dim, { x: l.x, y: l.y + 0.15, z: l.z }, UP, b.K.body + 2.5, 0.8, RED); }
  if (color === GREEN) sfx(mob, "bw.swing", 1, 0.4);
}
/** Marks on the ground: where the blow will land, from the first tick of its preparation. At most 24 a move. */
function dots(dim, pts, color, life) {
  for (const p of pts.slice(0, 24)) { ring(dim, p, UP, 0.7, life, color); if (color === RED) mark(dim, p, 0.9, life); }
}
const arcMarks = (mob, b, r0, r1, a0, a1, n) => {
  const out = [], l = mob.location;
  for (let i = 0; i < n; i++) { const a = a0 + (a1 - a0) * i / Math.max(1, n - 1), r = i % 2 ? r0 : r1; out.push(place(b, l, [Math.sin(rad(a)) * r, 0.15, Math.cos(rad(a)) * r])); }
  return out;
};
const lineMarks = (mob, b, z0, z1, n, x = 0) => { const out = []; for (let i = 0; i < n; i++) out.push(place(b, mob.location, [x, 0.15, z0 + (z1 - z0) * i / Math.max(1, n - 1)])); return out; };
const circle = (dim, c, r, color, life) => { ring(dim, { x: c.x, y: c.y + 0.15, z: c.z }, UP, r, life, color); ring(dim, { x: c.x, y: c.y + 0.15, z: c.z }, UP, r * 0.5, life, color); };

// ---- hitting --------------------------------------------------------------------------------------------------------
/** One blow on one player. A move strikes a player once; after a heavy blow the same giant cannot touch them for 12 ticks. */
function strike(mob, b, p, raw, o = {}) {
  const t = now();
  if (!alive(p) || b.struck.has(p.id) || t < (b.safe.get(p.id) ?? 0)) return false;
  b.struck.add(p.id);
  const hc = health(p);
  if (o.share && hc) raw = Math.max(raw, hc.effectiveMax * o.share * 2.4);             // the ultimate takes a share of health, armour or not
  STRIKE.from = { ...mob.location };
  sharePct(mob, raw, o.share);                    // (in an Arcania world the blow costs a share of max health)
  let hit = false;
  try { hit = mobStrike(mob, p, raw, "entityAttack", { unblockable: !!o.red }); } finally { STRIKE.from = null; }
  if (raw >= HEAVY) b.safe.set(p.id, t + 12);
  if (o.heavy !== false && raw >= HEAVY) shake(p, 0.9, 0.3);
  if (hit !== false && b.move) b.move.hit = true;
  if (b.K.key === "serpent" && b.move?.spec.light && b.move.id !== "sl6" && getState(p).guarding) b.offhand = true;      // one hand stopped: three more
  return hit !== false;
}
/** Replays this tick's share of a move's track (two samples a tick) against everyone near. */
function sweep(mob, b, id, e, raw, o = {}) {
  const tr = b.D.tracks[id] ?? b.D.tracks[clipOf(b, id)]; if (!tr) return;
  const l = mob.location, K = 0.85, end = e + (b.lastTick ? 1.01 : 0.99);       // (the last tick takes the landing sample with it)
  for (let i = 0; i < tr.length; i++) {
    const s = tr[i], n = tr[i + 1];
    if (s[0] < e - 0.01 || s[0] >= end) continue;
    if (o.only && !o.only(s)) continue;
    const a = place(b, l, s[1]), c = place(b, l, s[2]);
    for (const p of b.near) if (bodyDist(p, a, c) <= s[3] * K + 0.35) strike(mob, b, p, raw, o);
    trail(mob, b, a, c, raw >= HEAVY);
    if (!n || n[0] - s[0] > 0.51 || (s[0] + n[0]) / 2 >= end) continue;           // (the halfway place belongs to this tick even when the next sample does not)                      // and the place halfway to the next sample: a fast blade does not skip anyone
    const a2 = place(b, l, s[1].map((v, k) => (v + n[1][k]) / 2)), c2 = place(b, l, s[2].map((v, k) => (v + n[2][k]) / 2));
    for (const p of b.near) if (bodyDist(p, a2, c2) <= s[3] * K + 0.35) strike(mob, b, p, raw, o);
  }
}
/** The weapon's path, drawn in light as it goes: sparks along it, a streak at its edge. */
function trail(mob, b, a, c, heavy) {
  const dim = mob.dimension, col = b.move?.spec.tell === RED ? RED : b.K.tint;
  embers(dim, c, col); embers(dim, { x: (a.x + c.x) / 2, y: (a.y + c.y) / 2, z: (a.z + c.z) / 2 }, heavy ? WHITE : col);
  const dx = c.x - a.x, dy = c.y - a.y, dz = c.z - a.z, n = Math.hypot(dx, dy, dz) || 1;
  if (heavy || Math.random() < 0.5) streak(dim, { x: (a.x + c.x) / 2, y: (a.y + c.y) / 2, z: (a.z + c.z) / 2 }, { x: dx / n, y: dy / n, z: dz / n }, n, heavy ? WHITE : col);
  if (c.y - mob.location.y < 0.8) { ring(dim, { x: c.x, y: mob.location.y + 0.15, z: c.z }, UP, 0.9, 0.3, col); }      // it scrapes the ground
}
/** A low ring racing outward along the ground: jump it, or take it on a guard. */
function shock(mob, b, reach, raw, color = WHITE) {
  const o = { ...mob.location }, dim = mob.dimension, hitOnce = new Set();
  sfx(mob, "bw.thud", 1, 0.55);
  for (const p of playersNear(mob, reach + 8)) shake(p, 0.8, 0.3);
  for (let i = 1; i <= Math.ceil(reach / 0.5); i++) after(i, () => {
    const r = i * 0.5;
    if (i % 2) ring(dim, { x: o.x, y: o.y + 0.15, z: o.z }, UP, r, 0.25, color);
    if (!alive(mob)) return;
    for (const p of playersNear(mob, reach + 2)) {
      const d = Math.hypot(p.location.x - o.x, p.location.z - o.z);
      if (hitOnce.has(p.id) || Math.abs(d - r) > 0.45 || p.location.y - o.y > 0.6) continue;
      hitOnce.add(p.id); b.struck.delete(p.id); strike(mob, b, p, raw, { heavy: false });
    }
  });
}
/** Something comes up (or down) at a marked spot a little later. */
function spot(mob, b, c, radius, delay, raw, color, o = {}) {
  const dim = mob.dimension;
  circle(dim, c, radius, color, delay / 20 + 0.1);
  after(delay, () => {
    if (!alive(mob)) return;
    for (let i = 0; i < 4; i++) streak(dim, { x: c.x + (i - 1.5) * 0.25, y: c.y + 1.6, z: c.z + ((i * 7) % 3 - 1) * 0.25 }, UP, 3.4, i % 2 ? color : b.K.tint);
    embers(dim, { x: c.x, y: c.y + 0.4, z: c.z }, color); sfx(mob, "bw.swing_heavy", 0.9, 1.2);
    for (const p of playersNear(mob, 30)) {
      if (Math.hypot(p.location.x - c.x, p.location.z - c.z) > radius || Math.abs(p.location.y - c.y) > 3) continue;
      b.struck.delete(p.id); strike(mob, b, p, raw, o);
    }
  });
}

// ---- sword waves (검기) ----------------------------------------------------------------------------------------------
// A cut thrown off the blade travels over the ground. Each kind asks for its own answer, and each looks its own way:
//   arc   a crescent lying flat at chest height, `half` degrees to each side: roll through it, or be out of its reach
//   low   the same crescent along the ground: jump it
//   line  an upright blade running straight: step aside of it
//   ring  a circle spreading out from the giant (low): jump it
// scar: a slash hung in the air where a blade passed, that bursts a moment later.
const THEMES = {
  king: { main: [0.55, 0.85, 1], deep: [0.12, 0.25, 0.7], alt: [0.9, 0.97, 1] },
  serpent: { main: [1, 0.5, 0.15], deep: [0.55, 0.08, 0.03], alt: [1, 0.85, 0.5] },
  red: { main: [1, 0.12, 0.08], deep: [0.35, 0, 0.02], alt: [1, 0.6, 0.4] },
};
const rightOfYaw = yaw => { const f = fwdOf(yaw); return { x: -f.z, y: 0, z: f.x }; };
function wave(mob, b, o) {
  const dim = mob.dimension, base = { ...mob.location }, yaw0 = wrap(b.yaw + (o.yaw ?? 0)), f = fwdOf(yaw0), right = rightOfYaw(yaw0);
  const r0 = o.from ?? b.K.body + 1, v = o.speed ?? 1.1, range = o.range ?? 16, n = Math.ceil((range - r0) / v), th = THEMES[o.theme ?? b.K.key];
  const raw = o.raw ?? LIGHT, half = o.half ?? 50, shape = o.shape ?? "arc", low = shape === "low" || shape === "ring" || !!o.low, hit = new Set();
  let dead = false;
  later(o.delay ?? 0, () => { if (alive(mob)) sfx(mob, "bw.swing_heavy", 0.9, o.pitch ?? (low ? 0.8 : 1.4)); });
  for (let i = 0; i <= n; i++) later((o.delay ?? 0) + i, () => {
    if (dead || !alive(mob)) return;
    const r = r0 + i * v, y = base.y + (low ? 0.35 : 1.25);
    // drawn
    if (shape === "line") {
      const c = { x: base.x + f.x * r, y, z: base.z + f.z * r };
      if (!clear(dim, { ...c, y: base.y + 1.2 })) { dead = true; starburst(dim, c, 2.5, th.main); return; }       // it breaks on a wall
      if (i % 2 === 0) strokeArc(dim, { ...c, y: base.y + 1.4 }, right, (o.height ?? 2.2) * 0.75, 0.3, 0, th);
      streak(dim, { ...c, y: base.y + 1.2 }, UP, o.height ?? 2.6, th.alt); embers(dim, { ...c, y: base.y + 0.2 }, th.main);
    } else {
      const span = shape === "ring" ? 360 : half * 2, k = Math.max(3, Math.round(span * r / 260));
      for (let j = 0; j < k; j += 1) {
        const a = shape === "ring" ? j * 360 / k : -half + span * j / Math.max(1, k - 1), g = fwdOf(yaw0 + a), c = { x: base.x + g.x * r, y, z: base.z + g.z * r };
        if (j % 2 === i % 2) streak(dim, c, rightOfYaw(yaw0 + a), 1.4, j % 3 ? th.main : th.alt); else embers(dim, c, th.main);
      }
      if (shape !== "ring" && i % 2 === 0) strokeArc(dim, { x: base.x + f.x * r * 0.5, y, z: base.z + f.z * r * 0.5 }, UP, r * 0.55, 0.25, 0, th);
      if (shape === "ring" && i % 2 === 0) ring(dim, { x: base.x, y: base.y + 0.2, z: base.z }, UP, r, 0.25, th.main);
    }
    // what it cuts
    for (const p of playersNear(mob, range + 4)) {
      if (hit.has(p.id)) continue;
      const dx = p.location.x - base.x, dz = p.location.z - base.z, dy = p.location.y - base.y, d = Math.hypot(dx, dz);
      if (low ? dy > 0.75 : (dy > 2.4 || dy < -1.5)) continue;                                   // over a low one; under or over a high one
      if (shape === "line") {
        const along = dx * f.x + dz * f.z, lat = dx * right.x + dz * right.z;
        if (Math.abs(along - r) > v / 2 + 0.55 || Math.abs(lat) > (o.width ?? 0.85)) continue;
      } else {
        if (Math.abs(d - r) > v / 2 + 0.55) continue;
        if (shape !== "ring" && Math.abs(wrap(yawTo(dx, dz) - yaw0)) > half + 6) continue;
      }
      hit.add(p.id); b.struck.delete(p.id); b.safe.delete(p.id);
      if (strike(mob, b, p, raw, { heavy: raw >= HEAVY, red: !!o.red })) {
        starburst(dim, { x: p.location.x, y: p.location.y + 1, z: p.location.z }, 2.2, th.main);
        strokeArc(dim, { x: p.location.x, y: p.location.y + 1, z: p.location.z }, shape === "line" ? right : UP, 1.4, 0.3, 0, th);
        if (o.knock) knock(p, d > 0.1 ? { x: dx / d, z: dz / d } : f, o.knock, low ? 0.45 : 0.15);
      }
    }
  });
}
/** A fan of upright blades: n of them, spread over `spread` degrees. */
const fan = (x, n, spread, o) => { for (let i = 0; i < n; i++) wave(x.mob, x.b, { shape: "line", ...o, yaw: (o.yaw ?? 0) + (n > 1 ? -spread / 2 + spread * i / (n - 1) : 0) }); };
/** Slashes hung in the air along a line, that burst in turn. */
function scars(x, z0, z1, n, delay, raw, o = {}) {
  const th = THEMES[o.theme ?? x.b.K.key], l = { ...x.mob.location };
  for (let i = 0; i < n; i++) {
    const c = place(x.b, l, [((i * 5) % 3 - 1) * 0.8, 1.2, z0 + (z1 - z0) * i / Math.max(1, n - 1)]), tilt = (i % 2 ? 1 : -1) * 0.7;
    const nn = { x: rightOfYaw(x.b.yaw).x + fwdOf(x.b.yaw).x * tilt, y: 0.6, z: rightOfYaw(x.b.yaw).z + fwdOf(x.b.yaw).z * tilt };
    later(i * 2, () => { strokeArc(x.dim, c, nn, 1.3, (delay + 4) / 20, 0, th); starburst(x.dim, c, 1.2, th.alt); });
    later(delay + i * 2, () => {
      if (!alive(x.mob)) return;
      strokeArc(x.dim, c, { x: -nn.x, y: 0.6, z: -nn.z }, 1.8, 0.35, 0, th); starburst(x.dim, c, 3, th.main); sfx(x.mob, "bw.clash", 0.6, 1.5 + i * 0.05);
      for (const p of playersNear(x.mob, 30)) {
        if (Math.hypot(p.location.x - c.x, p.location.z - c.z) > 1.5 || Math.abs(p.location.y + 1 - c.y) > 1.6) continue;
        x.b.struck.delete(p.id); x.b.safe.delete(p.id); strike(x.mob, x.b, p, raw, { heavy: false });
      }
    });
  }
}

// ---- the charged cut (대기검기) --------------------------------------------------------------------------------------
// Kept for an opening: a player drinking or eating, stunned, thrown down, guard broken, out of breath, or deep in a
// heavy swing of their own. A field opens under them and follows them while the giant draws back; it stops following
// LOCK ticks before the blow (the glyph flares red and a bell rings). Out of it, or rolling as it bursts, and it misses.
// Caught in it: the blade comes down through the field and a storm of cuts carries them up and throws them down.
const using = new Map();          // who is drinking, eating or drawing (from when)
world.afterEvents.itemStartUse?.subscribe(ev => { const p = ev.source; if (p?.typeId === "minecraft:player") using.set(p.id, now()); });
world.afterEvents.itemStopUse?.subscribe(ev => { using.delete(ev.source?.id); });
world.afterEvents.itemCompleteUse?.subscribe(ev => { using.delete(ev.source?.id); });
/** What opening this player shows, if any. */
function openingOf(b, p, t) {
  const st = getState(p);
  if (using.has(p.id) && t - using.get(p.id) < 80) return "heal";
  if (t < (st.stunUntil ?? 0)) return "stun";
  if (t - (b.thrown.get(p.id) ?? -999) < 30) return "down";
  if (t < (st.brokenUntil ?? 0)) return "broken";
  if (st.cur && st.busyUntil - t > 8 && (st.cur.move?.heavy || st.cur.isSkill)) return "commit";
  if ((st.stamina ?? 99) < 6) return "spent";
  return null;
}
const OPEN_SAY = { heal: "회복하는 틈", stun: "비틀거리는 틈", down: "쓰러진 틈", broken: "가드가 깨진 틈", commit: "큰 기술의 틈", spent: "숨이 찬 틈" };
function charge(x) {
  const { mob, b } = x, p = b.target, total = x.w, lock = Math.max(4, total - (b.phase >= 3 ? 13 : 16)), R = b.phase >= 3 ? 3.8 : 3.4, th = THEMES[b.K.key], dim = x.dim;
  if (!alive(p)) return;
  const F = b.field = { p, c: { ...p.location }, R, locked: false, mob };
  try { p.onScreenDisplay.setActionBar(`§c§l${b.K.name}이(가) ${OPEN_SAY[b.why] ?? "틈"}을 노린다 — 장판에서 벗어나라!`); } catch { /* old API */ }
  sfx(p, "bw.draw", 1, 0.35); sfx(mob, "bw.clash", 1, 0.3);
  for (let i = 0; i < total; i++) later(i, () => {
    if (!alive(mob) || b.field !== F) return;
    if (!F.locked && alive(p)) F.c = { ...p.location };
    if (i === lock) {
      F.locked = true; sfx(mob, "bw.clash", 1, 1.9); sfx(p, "bw.clash", 1, 1.9);
      ring(dim, { ...F.c, y: F.c.y + 0.15 }, UP, R + 0.4, (total - lock) / 20, RED); mark(dim, { ...F.c, y: F.c.y + 0.1 }, R * 0.9, (total - lock) / 20);
      starburst(dim, { ...F.c, y: F.c.y + 0.5 }, 4, RED);
    }
    const k = i / total, c = F.c, col = F.locked ? RED : th.main;
    if (i % 3 === 0) { ring(dim, { ...c, y: c.y + 0.12 }, UP, R, 0.2, col); ring(dim, { ...c, y: c.y + 0.14 }, UP, R * (1 - k * 0.85), 0.2, F.locked ? WHITE : th.alt); }
    if (i % 2 === 0) for (let j = 0; j < 6; j++) { const g = fwdOf(j * 60 + i * 9), q = { x: c.x + g.x * R * 0.92, y: c.y + 0.15, z: c.z + g.z * R * 0.92 }; embers(dim, q, col); if (F.locked && j % 2 === 0) streak(dim, { ...q, y: q.y + 0.8 }, UP, 1.6, RED); }
    if (i % 4 === 0) sfx(mob, "bw.draw", 0.5, 0.4 + k * 1.2);
    if (i % 3 === 0) { const h = place(b, mob.location, [0, b.K.headUp + 1, 0.4]); starburst(dim, h, 1.5 + k * 4, col); }        // and the gathering above the giant
  });
}
function detonate(x) {
  const { mob, b } = x, F = b.field, th = THEMES[b.K.key], dim = x.dim;
  b.field = null;
  if (!F) return;
  const c = F.c, R = F.R;
  // the blade comes down through the field: a storm of cuts all over it
  for (let i = 0; i < 12; i++) later(i % 6, () => {
    const g = fwdOf(i * 30 + 15), q = { x: c.x + g.x * R * 0.45 * ((i % 3) / 2), y: c.y + 1.1, z: c.z + g.z * R * 0.45 * ((i % 3) / 2) };
    strokeArc(dim, q, { x: g.z, y: 0.5 * (i % 2 ? 1 : -1), z: -g.x }, R * 0.7, 0.45, 0, i % 4 === 0 ? THEMES.red : th);
  });
  for (let k = 0; k < 10; k++) { const g = fwdOf(k * 36); streak(dim, { x: c.x + g.x * R * 0.7, y: c.y + 2, z: c.z + g.z * R * 0.7 }, UP, 5, k % 2 ? WHITE : th.main); }
  for (let i = 0; i < 3; i++) later(i * 2, () => ring(dim, { ...c, y: c.y + 0.2 + i * 0.4 }, UP, R * (0.6 + i * 0.35), 0.5, i % 2 ? WHITE : RED));
  starburst(dim, { ...c, y: c.y + 1.2 }, 9, th.main); starburst(dim, { ...c, y: c.y + 0.4 }, 6, RED);
  sfx(mob, "bw.thud", 1, 0.35); sfx(mob, "bw.clash", 1, 0.45); sfx(mob, "bw.swing_heavy", 1, 0.5);
  for (const p of playersNear(mob, 34)) shake(p, 1.3, 0.5);
  quake(x, 6, 1.2);
  for (const p of playersNear(mob, 34)) {
    if (Math.hypot(p.location.x - c.x, p.location.z - c.z) > R || Math.abs(p.location.y - c.y) > 3) continue;
    const hc = health(p), raw = Math.max(HEAVY * 1.6, (hc?.effectiveMax ?? 20) * 0.4 * 2.4);
    b.struck.delete(p.id); b.safe.delete(p.id);
    if (strike(mob, b, p, raw, { red: true })) ravage(mob, b, p, c);
  }
}
/** Caught by the charged cut: carried up through a storm of blades and thrown down. The camera circles them. */
function ravage(mob, b, p, c) {
  const dim = mob.dimension, st = getState(p), th = THEMES[b.K.key], t0 = now(), side = Math.random() < 0.5 ? 1 : -1;
  st.cur = null; st.guarding = false; st.stunUntil = Math.max(st.stunUntil ?? 0, t0 + 34); st.hitLockUntil = Math.max(st.hitLockUntil ?? 0, t0 + 34);
  effect(p, "slowness", 30, 255); effect(p, "darkness", 40, 0); effect(p, "levitation", 10, 6);
  try { p.onScreenDisplay.setTitle("§c§l일 섬", { subtitle: `§7${b.K.name}의 대기검기`, fadeInDuration: 0, stayDuration: 24, fadeOutDuration: 10 }); } catch { /* old API */ }
  const P = () => ({ x: p.location.x, y: p.location.y + 1, z: p.location.z });
  closeUp([p], 44, [
    [0, () => ({ x: c.x + side * 6, y: c.y + 1.5, z: c.z + 5 }), P, 0.15],
    [8, () => ({ x: c.x - side * 4.5, y: c.y + 4.5, z: c.z + 3.5 }), P, 0.5],
    [20, () => ({ x: c.x - side * 3, y: c.y + 8, z: c.z - 4 }), P, 0.4],
    [30, () => ({ x: c.x + side * 5, y: c.y + 2.5, z: c.z - 6 }), P, 0.35],
  ]);
  for (let i = 0; i < 8; i++) later(2 + i * 3, () => {          // the storm: a cut from every side as they rise
    if (!alive(p)) return;
    const q = P(), a = i * 67, g = fwdOf(a);
    strokeArc(dim, q, { x: g.x, y: (i % 2 ? 0.8 : -0.8), z: g.z }, 2.2, 0.35, 0, i % 3 === 2 ? THEMES.red : th);
    streak(dim, q, { x: g.z, y: (i % 2 ? 0.6 : -0.6), z: -g.x }, 4, i % 2 ? WHITE : th.main);
    starburst(dim, q, 2 + (i % 3), i % 2 ? WHITE : RED);
    sfx(p, "bw.hit", 1, 0.8 + i * 0.08); sfx(p, "bw.clash", 0.6, 1.4 + i * 0.05); shake(p, 0.5 + i * 0.08, 0.15);
    b.struck.delete(p.id); b.safe.delete(p.id); const keep = st.iframeUntil; st.iframeUntil = 0;
    strike(mob, b, p, 3, { red: true, heavy: false }); st.iframeUntil = keep;
  });
  later(27, () => {                                                // and down
    if (!alive(p)) return;
    try { p.removeEffect("levitation"); } catch { /* gone */ }
    knock(p, { x: 0, z: 0 }, 0, -2.2);
    const q = P(); strokeArc(dim, q, rightOfYaw(b.yaw), 3.2, 0.5, 0, THEMES.red); for (let k = 0; k < 6; k++) streak(dim, { ...q, y: q.y + 2 - k * 0.3 }, { x: 0, y: -1, z: 0 }, 5, k % 2 ? WHITE : RED);
    sfx(p, "bw.thud", 1, 0.4); sfx(p, "bw.swing_heavy", 1, 0.4);
  });
  later(31, () => {
    if (!alive(p)) return;
    const q = { ...p.location }; ring(dim, { ...q, y: q.y + 0.15 }, UP, 3, 0.5, RED); ring(dim, { ...q, y: q.y + 0.2 }, UP, 1.6, 0.4, WHITE); starburst(dim, { ...q, y: q.y + 0.4 }, 6, th.main);
    shake(p, 1.8, 0.6); b.thrown.set(p.id, -999);
    st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 24);          // getting up: nothing touches them for a moment
  });
}

// ---- the moves ------------------------------------------------------------------------------------------------------
// tell: the colour of its flash (white: guard or parry it. red: neither. green: guarding halves it, no parry).
// a(ctx): at the first tick of the preparation (the marks). go(ctx): the moment the blow starts. tick(ctx, e): each active tick.
const sw = (raw, o) => (x, e) => sweep(x.mob, x.b, x.id, e, raw, o);
const M = {
  // ---------------- the King: the plain cuts (fast; a hit breaks their preparation)
  kl1: { light: true, pitch: 1.1, lunge: 1.2, tick: sw(12), swing: 1.25 },
  kl2: { light: true, pitch: 1.2, lunge: 1.0, tick: sw(12), swing: 1.35 },
  kl3: { light: true, pitch: 1.0, lunge: 2.2, tick: sw(13), swing: 1.15 },
  kl4: { light: true, pitch: 0.9, lunge: 1.0, tick: sw(16), swing: 1.0, land: x => { quake(x, 3, 0.5); if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "low", half: 40, range: 12, raw: 12 }); } },
  kl5: { light: true, spin: true, noTurn: true, pitch: 0.95, lunge: 0.6, tick: sw(14), swing: 1.05,                                     // the half-spin: for whoever is at his flank
         land: x => { if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "ring", range: 7, raw: 10, speed: 0.9, from: 2 }); } },
  kl6: { light: true, pitch: 0.85, lunge: 0.8, tick: sw(14), swing: 0.95,                                                                    // the wide flat sweep: for one circling him
         land: x => { if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "arc", half: 75, range: 11, raw: 10, speed: 1.2 }); } },
  kl7: { light: true, pitch: 1.15, lunge: 0.8, tick: sw(13), swing: 1.2 },                                                                    // the rising cut: for one in the air
  // ---------------- the Sovereign's plain rakes
  sl1: { light: true, pitch: 1.2, lunge: 1.0, tick: sw(11), swing: 1.4 },
  sl2: { light: true, pitch: 1.3, lunge: 1.0, tick: sw(11), swing: 1.45 },
  sl3: { light: true, pitch: 1.0, lunge: 2.4, tick: sw(13), swing: 1.2 },
  sl5: { light: true, noTurn: true, pitch: 1.6, rattle: true, tick: (x, e) => sweep(x.mob, x.b, "sl5", e, 12, { only: s => !x.b.tailCut || Math.hypot(s[2][0], s[2][2]) <= 4.6 }), swing: 1.6 },   // the tail, out of nowhere
  sl6: { light: true, pitch: 1.5, lunge: 0.6, tick: sw(12), swing: 1.5 },                                                                    // the other hand, while the first is held
  sl7: { light: true, pitch: 1.0, lunge: 0.6, swing: 1.1, tick: (x, e) => { if (e > 0 && (x.b.D.SL7_HITS ?? []).includes(e)) x.b.struck.clear(); sweep(x.mob, x.b, x.id, e, 12); } },
  sl4: { light: true, pitch: 0.9, lunge: 1.0, tick: sw(16), swing: 1.0, land: x => { quake(x, 3, 0.5); if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "low", half: 45, range: 12, raw: 12 }); } },
  // ---------------- the King
  k1: { tell: WHITE, pitch: 0.7, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3.2, 5.8, -75, 75, 12), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.75,
        land: x => wave(x.mob, x.b, { shape: "arc", half: 60, range: 15, raw: LIGHT + 2, speed: 1.2 }) },                    // a crescent off the edge: roll through it
  k2: { tell: WHITE, pitch: 0.95, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3.2, 5.6, 70, -60, 8), WHITE, x.w / 20), tick: sw(LIGHT), swing: 0.9,
        land: x => { if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "low", half: 55, range: 13, raw: LIGHT, speed: 1.0 }); } },
  kturn: { tell: WHITE, pitch: 1.05, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3, 5.4, 100, 260, 10), WHITE, x.w / 20), tick: sw(LIGHT), swing: 0.9 },
  k3: { tell: WHITE, pitch: 0.55, a: x => dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.6,
        land: x => { quake(x, 5, 1.0); x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, [0.6, 1.4, 3.2]), r: 1.6, dmg: 1.3, stance: 2 });
          fan(x, x.b.phase >= 3 ? 5 : x.b.phase >= 2 ? 3 : 1, x.b.phase >= 3 ? 48 : 28, { range: 20, raw: 18, speed: 1.4 });       // the ground-splitting line: step aside
          if (x.b.phase >= 2) scars(x, 3, 9, 4, 14, 10); } },
  k4: { tell: WHITE, pitch: 0.85, lunge: 8, a: x => dots(x.dim, lineMarks(x.mob, x.b, 2, 14, 12), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.8, wall: 10,
        done: x => { if (x.b.phase >= 2) scars(x, -6, 1, 4, 10, 10); } },                                   // the charge leaves its cuts hanging behind it
  k6b: { tell: WHITE, pitch: 0.7, lunge: 8, hold: [6, 8], a: x => { dots(x.dim, arcMarks(x.mob, x.b, 3.2, 5.8, -75, 75, 8), WHITE, 0.6); after(12, () => { if (alive(x.mob)) dots(x.dim, lineMarks(x.mob, x.b, 2, 14, 12), WHITE, 0.7); }); },
         tick: sw(HEAVY), swing: 0.8, wall: 10 },
  k5: { tell: WHITE, pitch: 1.2, a: x => circle(x.dim, x.mob.location, 3.5, WHITE, x.w / 20), tick: sw(LIGHT), land: x => shock(x.mob, x.b, 3.5, LIGHT, COLD), swing: 0.7 },
  k6: { tell: WHITE, pitch: 1.3, a: x => dots(x.dim, lineMarks(x.mob, x.b, 1.5, 3.5, 3), WHITE, x.w / 20), swing: 1,
        tick: (x, e) => {                             // the shoulder: it does not wound, it empties the guard arm
          const tr = x.b.D.tracks.k6 ?? [];
          for (const s of tr) { if (s[0] < e - 0.01 || s[0] >= e + 0.99) continue;
            const a = place(x.b, x.mob.location, s[1]), c = place(x.b, x.mob.location, s[2]);
            for (const p of x.b.near) if (!x.b.struck.has(p.id) && bodyDist(p, a, c) <= s[3] + 0.6) {
              x.b.struck.add(p.id); const st = getState(p); st.stamina = Math.max(0, st.stamina * 0.3); st.guarding = false;
              const f = fwdOf(x.b.yaw); knock(p, f, 1.6, 0.3); shake(p, 0.7, 0.3); sfx(p, "bw.thud", 1, 0.8);
            } }
        } },
  k7: { tell: WHITE, pitch: 0.45, go: x => { for (const [i, k] of (x.b.D.K7_PULSES ?? [0, 20, 40]).entries()) after(1 + k, () => { const tg = x.b.target; if (alive(x.mob) && alive(tg)) { spot(x.mob, x.b, { ...tg.location }, 1.5, 20, LIGHT, COLD); wave(x.mob, x.b, { shape: i === 1 ? "line" : "arc", half: 35, range: 18, raw: LIGHT, speed: 1.3 }); } });
        x.b.open.push({ part: "hand", until: now() + x.act + x.r, at: place(x.b, x.mob.location, [0.4, 1.4, 2.2]), r: 1.6, dmg: 1.3, stance: 2 }); } },
  kg: { tell: RED, pitch: 0.8, grab: true, a: x => { dots(x.dim, lineMarks(x.mob, x.b, 2.6, 5, 4), RED, x.w / 20); glow(x, [x.b.D.LHAND_A ?? [-1.1, 3.2, 1.6]]); }, swing: 1.2,
        tick: snatch(x => kingHold(x), 12, x => x.b.D.KG_CATCH ?? 3) },
  k8: { tell: RED, pitch: 0.35, ult: true, a: x => { fog(x, 8); dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), RED, x.w / 20); },
        tick: (x, e) => {
          const H = x.b.D.K8_HITS ?? [];
          H.forEach((h, i) => { if (e === Math.max(0, h - 9)) { x.b.struck.clear(); if (i < H.length - 1) dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), RED, 0.5); else circle(x.dim, x.mob.location, 6, RED, 0.5); retarget(x, 30); }
            if (e === h + 1 && i < H.length - 1) { quake(x, 5, 1.1); fissure(x, 14, i % 2 ? WHITE : COLD); }
            if (e === h + 1 && i === H.length - 1) burst(x, 7, COLD); });
          sweep(x.mob, x.b, "k8", e, HEAVY, { share: e >= (H[H.length - 1] ?? 999) - 2 ? 0.3 : 0.25 });
        } },
  // ---------------- moving (the clip leaps or glides; the server carries the body along its travel curve)
  kleap: { move: true, single: "kleap", len: 22, travel: "KLEAP_TRAVEL", push: 6, stop: 6, landAt: 18 },
  kskid: { move: true, single: "kskid", len: 12, travel: "KSKID_TRAVEL", push: 1, stop: 3.6, sparks: "KSKID_TIP" },
  kleapc: { tell: WHITE, pitch: 0.6, travel: "KLEAPC_TRAVEL", push: 6, stop: 3.4, tick: sw(HEAVY), swing: 0.7,
            land: x => { quake(x, 6, 1.2); fissure(x, 8, x.b.K.tint); if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "ring", range: 8, raw: LIGHT, speed: 1.0, from: 2 }); } },
  kc: { tell: RED, pitch: 0.3, alt: "k3", charged: true, a: x => charge(x), tick: sw(HEAVY), swing: 0.4,
        land: x => { detonate(x); fan(x, 3, 30, { range: 22, raw: 16, speed: 1.6, theme: "red" });
          const P = [0.1, 0.5, 5.4]; /* where the blade bites the ground */ x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, P), r: 2.2, dmg: 1.6, stance: 2.4 }); } },
  // ---------------- the Sovereign
  sspring: { tell: WHITE, pitch: 1.3, rattle: true, travel: "SSPRING_TRAVEL", push: 8, stop: 3.6, tick: sw(HEAVY - 4), swing: 1.0,
             land: x => { quake(x, 4, 0.9); if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "arc", half: 50, range: 11, raw: LIGHT, speed: 1.2 }); } },
  srear: { move: true, single: "srear", len: 14, rattle: true, a: x => { sfx(x.mob, "bw.draw", 1, 0.4); for (let i = 0; i < 4; i++) later(2 + i * 3, () => { if (alive(x.mob)) { const l = x.mob.location; starburst(x.dim, { x: l.x, y: l.y + x.b.K.headUp + 2, z: l.z }, 3 + i, LAVA); } }); } },
  sc: { tell: RED, pitch: 0.3, alt: "s2", charged: true, a: x => charge(x), tick: sw(HEAVY), swing: 0.4,
        land: x => { detonate(x); fan(x, 2, 40, { range: 20, raw: 16, speed: 1.5, theme: "red" }); wave(x.mob, x.b, { shape: "ring", range: 9, raw: LIGHT, speed: 0.9 });
          const P = x.b.D.SC_LAND?.[0] ?? x.b.D.parts?.s2_hands ?? [0, 0.6, 5]; x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, P), r: 2.4, dmg: 1.5, stance: 2.2 }); } },
  sx: { tell: RED, pitch: 0.7, grab: true, rattle: true, a: x => { dots(x.dim, lineMarks(x.mob, x.b, 3, 6.2, 4), RED, x.w / 20); glow(x, x.b.D.SX_TELL ?? [[-1.4, 2.2, 2.5], [1.4, 2.2, 2.5]]); }, swing: 1.4,
        tick: snatch(x => ({ clip: "sx_hold", total: x.b.D.SX_HOLD ?? 46, throwAt: x.b.D.SX_THROW ?? 28, path: x.b.D.sx_path, held: [0, 4.5, 4], squeeze: [2], sq: 14, thrown: 10, force: 2.8, up: 0.2, lean: 10,
          at: { [x.b.D.SX_BITE ?? 16]: (p, c, k) => { x.b.struck.delete(p.id); x.b.safe.delete(p.id); strike(x.mob, x.b, p, 18 * k, { red: true }); starburst(x.dim, c, 4, RED); strokeArc(x.dim, c, UP, 1.6, 0.4, 0, THEMES.red); sfx(p, "bw.thud", 1, 1.4); shake(p, 1.3, 0.35); } } }), 10, x => x.b.D.SX_CATCH ?? 3) },
  s1x: { tell: WHITE, pitch: 1.1, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4.2, 6.4, -55, 55, 8), WHITE, x.w / 20), swing: 1.1,
         tick: (x, e) => { if (e > 0 && (x.b.D.S1_HITS ?? [0, 12]).includes(e)) x.b.struck.clear(); sweep(x.mob, x.b, x.id, e, LIGHT); }, done: x => lowerArms(x) },
  s1: { tell: WHITE, pitch: 1.1, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4.2, 6.4, -55, 55, 8), WHITE, x.w / 20), swing: 1.1,
        tick: (x, e) => { const H = x.b.D.S1_HITS ?? [0, 12, 24]; if (e > 0 && H.includes(e)) x.b.struck.clear();
          const i = H.indexOf(e - 2); if (i >= 0) wave(x.mob, x.b, { shape: "arc", half: 30, yaw: i % 2 ? 18 : -18, range: 12, raw: 10, speed: 1.3, from: x.b.K.body + 3 });     // each rake throws a crescent off
          sweep(x.mob, x.b, x.id, e, LIGHT); }, done: x => lowerArms(x) },
  s2: { tell: WHITE, pitch: 0.5, a: x => circle(x.dim, place(x.b, x.mob.location, [0, 0, 4.4]), 2.2, WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.55,
        land: x => { shock(x.mob, x.b, 6, LIGHT, LAVA); if (x.b.phase >= 2) fan(x, 2, 36, { range: 16, raw: 14, speed: 1.3 }); const P = x.b.D.parts?.s2_hands; x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, P ?? [0, 0.8, 4.4]), r: 2, dmg: 1.2, stance: 2 }); } },
  s3: { tell: WHITE, pitch: 1.5, rattle: true, a: x => { for (const r of [x.b.tailCut ? 4.0 : 4.0, x.b.tailCut ? 4.5 : 5.0]) ring(x.dim, { ...x.mob.location, y: x.mob.location.y + 0.15 }, UP, r, x.w / 20, WHITE); },
        tick: (x, e) => sweep(x.mob, x.b, "s3", e, LIGHT, { only: s => !x.b.tailCut || Math.hypot(s[2][0], s[2][2]) <= 4.6 }), swing: 1.3,
        done: x => { if (!x.b.tailCut) { const P = x.b.D.parts?.s3_tailTip ?? x.b.D.parts?.tailTip; x.b.open.push({ part: "tail", until: now() + 18, at: place(x.b, x.mob.location, P ?? [3, 0.6, 3]), r: 1.6, dmg: 1, stance: 1, wear: 90 }); } } },
  s4: { tell: WHITE, pitch: 0.8, a: x => {
          const tg = x.b.target, l = tg.location, v = (() => { try { const q = tg.getVelocity(); const n = Math.hypot(q.x, q.z); return n > 0.02 ? { x: q.x / n, z: q.z / n } : fwdOf(x.b.yaw); } catch { return fwdOf(x.b.yaw); } })();
          const all = [{ x: l.x, z: l.z }, { x: l.x + v.x * 2.5, z: l.z + v.z * 2.5 }, { x: l.x - v.z * 2.5, z: l.z + v.x * 2.5 }, { x: l.x + v.z * 2.5, z: l.z - v.x * 2.5 }];
          x.b.s4 = all.map((p, i) => (x.b.parts & (1 << i) ? null : { x: p.x, y: l.y, z: p.z }));       // a broken scythe does not fall
          for (const c of x.b.s4) if (c) circle(x.dim, c, 1.3, WHITE, x.w / 20 + 0.3);
        },
        tick: (x, e) => { const H = x.b.D.S4_HITS ?? [0, 10, 20, 30]; H.forEach((h, i) => { if (e === Math.max(0, h - 1) && x.b.s4[i]) spot(x.mob, x.b, x.b.s4[i], 1.3, 1, HEAVY, [0.5, 0.4, 0.7]); });
          const S = x.b.D.parts?.s4_scythes ?? x.b.D.S4_SPOTS ?? [];                                   // each blade, once planted, can be broken until it is wrenched free
          H.forEach((h, i) => { if (e === h + 2 && !(x.b.parts & (1 << i)) && S[i]) x.b.open.push({ part: "scythe", i, until: x.b.move.tb + 53, at: place(x.b, x.mob.location, S[i]), r: 1.8, dmg: 1.5, stance: 1, wear: 45 }); }); },
        land: x => { x.b.lastS4 = now(); } },
  s5: { tell: WHITE, pitch: 1.4, lunge: 12, wall: 14, a: x => dots(x.dim, lineMarks(x.mob, x.b, 3, 18, 14), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.7,
        land: x => { if (x.b.phase >= 2) wave(x.mob, x.b, { shape: "arc", half: 70, range: 10, raw: LIGHT, speed: 1.0, from: 2 }); },
        done: x => { const P = x.b.D.parts?.s5_head; x.b.open.push({ part: "head", until: now() + x.r, at: place(x.b, x.mob.location, P ?? [0, 1, 6]), r: 2.2, dmg: 2, stance: 1 }); } },
  s6: { tell: RED, pitch: 0.6, grab: true, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4, 5.6, -30, 30, 5), RED, x.w / 20), swing: 1,
        tick: snatch(x => ({ clip: "s6_hold", throwClip: "s6_throw", total: 50, throwAt: 24, held: x.b.D.S6_HELD ?? [0, 4.2, 4.2], squeeze: [14], sq: 8, thrown: 0, force: 2.4, up: 0.5, lean: 6 })) },
  s9: { tell: WHITE, pitch: 1.7, rattle: true, a: x => dots(x.dim, lineMarks(x.mob, x.b, 3.5, x.b.tailCut ? 7 : 10, 8), WHITE, x.w / 20), swing: 1.5,
        tick: (x, e) => sweep(x.mob, x.b, "s9", e, LIGHT + 3, { only: s => !x.b.tailCut || Math.hypot(s[2][0], s[2][2]) <= 7 }),
        land: x => { const P = x.b.D.S9_LAND ?? [0, 0.2, 8.5], c = place(x.b, x.mob.location, [P[0], 0.15, x.b.tailCut ? Math.min(P[2], 6.5) : P[2]]);
          ring(x.dim, c, UP, 2, 0.4, LAVA); embers(x.dim, c, LAVA); sfx(x.mob, "bw.clash", 1, 1.6); for (const p of playersNear(x.mob, 14)) shake(p, 0.6, 0.25);
          if (!x.b.tailCut) x.b.open.push({ part: "tail", until: now() + x.r, at: c, r: 1.6, dmg: 1, stance: 1, wear: 90 }); } },
  s10: { tell: RED, pitch: 1.0, grab: true, rattle: true, a: x => dots(x.dim, lineMarks(x.mob, x.b, 3.5, 9.5, 8), RED, x.w / 20), swing: 1.3,
         tick: snatch(x => ({ clip: "s10_hold", total: x.b.D.S10_HOLD ?? 80, throwAt: x.b.D.S10_THROW ?? 55, path: x.b.D.s10_path, held: [0, 5.5, 3.5], squeeze: x.b.D.S10_SQUEEZE ?? [26, 34, 42], sq: 5, thrown: 10, force: 3, up: 0.25, lean: 22, tail: true }), 8, 4) },
  s7: { tell: GREEN, pitch: 0.5, a: x => dots(x.dim, arcMarks(x.mob, x.b, 5, 11, -30, 30, 12), GREEN, x.w / 20),
        tick: (x, e) => {
          const a = -30 + 60 * e / Math.max(1, x.act - 1), f = fwdOf(x.b.yaw + a), l = x.mob.location;
          for (let i = 2; i <= 6; i++) embers(x.dim, { x: l.x + f.x * i * 2, y: l.y + 0.5 + (6 - i) * 0.6, z: l.z + f.z * i * 2 }, GREEN);
          if (e % 3 === 0) sfx(x.mob, "bw.swing", 0.5, 0.3);
          for (const p of x.b.near) {
            const dx = p.location.x - l.x, dz = p.location.z - l.z, d = Math.hypot(dx, dz);
            if (d > 12 || d < 1 || Math.abs(wrap(yawTo(dx, dz) - x.b.yaw - a)) > 11 || x.b.struck.has(p.id)) continue;
            const g = getState(p).guarding;
            if (strike(x.mob, x.b, p, g ? LIGHT / 2 : LIGHT, { heavy: false })) effect(p, "poison", 80, 0);
          }
        } },
  s8: { tell: RED, pitch: 0.3, ult: true, a: x => { fog(x, 10); lanes(x, 0, x.w / 20); },
        tick: (x, e) => {
          const H = x.b.D.S8_HITS ?? [0, 24, 48], n = x.b.scytheCount();
          H.forEach((h, i) => {
            if (e === h + 4 && i + 1 < H.length) lanes(x, i + 1, 1.0);
            if (e !== h) return;
            x.b.struck.clear(); sfx(x.mob, "bw.swing_heavy", 1, 0.5);
            const l = x.mob.location, safe = laneSafe(x.b, i);
            for (let k = 0; k < 8; k++) { if (safe.has(k)) continue; const f = fwdOf(x.b.yaw + k * 45); for (let r = 4; r <= 14; r += 2.5) streak(x.dim, { x: l.x + f.x * r, y: l.y + 2, z: l.z + f.z * r }, UP, 4, n ? [0.5, 0.4, 0.7] : LAVA); }
            for (const p of x.b.near) {
              const dx = p.location.x - l.x, dz = p.location.z - l.z, d = Math.hypot(dx, dz);
              if (d < x.b.K.body + 0.5 || d > 15) continue;
              const k = ((Math.round(wrap(yawTo(dx, dz) - x.b.yaw) / 45) % 8) + 8) % 8;
              if (!safe.has(k)) strike(x.mob, x.b, p, n ? HEAVY : LIGHT, n ? { share: 0.25 } : { heavy: false });         // every scythe broken: only a thrashing
            }
            ring(x.dim, { ...l, y: l.y + 0.2 }, UP, 6 + i * 4, 0.5, LAVA); for (const p of playersNear(x.mob, 26)) shake(p, 0.7 + i * 0.2, 0.3);
          });
          if (e >= x.act - 6) { if (e === x.act - 6) x.b.struck.clear(); sweep(x.mob, x.b, "s8", e, HEAVY, { share: 0.3 }); }
          if (e === x.act - 1) { shock(x.mob, x.b, 6, LIGHT, LAVA); burst(x, 9, LAVA); }
        } },
};
/** A grabbing move's active ticks: whoever the hand (or the tail) closes on is seized. */
function snatch(how, raw = 12, from0 = 0) {          // (from: the active tick the hold clip starts at; a catch before it waits for it)
  return (x, e) => {
    const m = x.b.move, from = typeof from0 === "function" ? from0(x) : from0;
    if (m.caught && e >= from && !x.b.grab) { const p = m.caught; m.caught = null; if (alive(p)) seize(x, p, how(x)); return; }
    const tr = x.b.D.tracks[x.id] ?? [];
    for (const s of tr) {
      if (s[0] < e - 0.01 || s[0] >= e + 0.99 || x.b.grab || m.caught) continue;
      const a = place(x.b, x.mob.location, s[1]), c = place(x.b, x.mob.location, s[2]);
      for (const p of x.b.near) if (!x.b.grab && !m.caught && bodyDist(p, a, c) <= s[3] + 0.6 && strike(x.mob, x.b, p, raw, { red: true })) {      // (a hand or a loop closing: it takes a little more room than a blade)
        if (e >= from) seize(x, p, how(x)); else { m.caught = p; effect(p, "slowness", from - e + 2, 255); }
      }
    }
  };
}
/** The grab's own tell: the empty hand (or the drawn-back scythe tips) burning red, and a low bell, all through the wind-up. */
function glow(x, pts) {
  const { mob, b } = x;
  sfx(mob, "bw.clash", 1, 0.3); sfx(mob, "bw.draw", 1, 0.25);
  for (let i = 0; i < x.w; i += 2) later(i, () => { if (!alive(mob) || b.move?.stage !== "a") return;
    for (const q of pts) { const c = place(b, mob.location, q); starburst(x.dim, c, 1.4 + (i % 4 ? 0 : 1), RED); embers(x.dim, c, RED); }
    if (i % 6 === 0) sfx(mob, "bw.clash", 0.5, 0.35); });
}
/** What the King does with whoever he catches: in turn, the throw, the impaling (from the second phase) and the smash. */
function kingHold(x) {
  const D = x.b.D, k = x.b.grabN++, opts = ["throw"];
  if (D.kimp_path && D.timing.kg && x.b.phase >= 2) opts.push("impale");
  if (D.kslam_path) opts.push("slam");
  const how = opts[k % opts.length];
  if (how === "impale") return { clip: "kimp_hold", total: D.KIMP_HOLD ?? 48, throwAt: D.KIMP_THROW ?? 30, path: D.kimp_path, held: [0, 4, 3], squeeze: [], sq: 0, thrown: 12, force: 3.2, up: 0.35, lean: 12,
    at: { [D.KIMP_STAB ?? 12]: (p, c, m) => { x.b.struck.delete(p.id); x.b.safe.delete(p.id); strike(x.mob, x.b, p, 24 * m, { red: true }); for (let i = 0; i < 6; i++) streak(x.dim, c, fwdOf(x.b.yaw + (i - 2.5) * 25), 2.6, i % 2 ? WHITE : RED);
      starburst(x.dim, c, 5, RED); strokeArc(x.dim, c, rightOfYaw(x.b.yaw), 1.8, 0.5, 0, THEMES.red); sfx(p, "bw.thud", 1, 0.6); sfx(p, "bw.clash", 1, 0.5); shake(p, 1.5, 0.4); } } };
  if (how === "slam") return { clip: "kslam_hold", total: D.KSLAM_HOLD ?? 44, throwAt: (D.KSLAM_STOMP ?? 24) + 2, path: D.kslam_path, held: [0, 4, 2], squeeze: [], sq: 0, thrown: 0, force: 0.4, up: 0.1, lean: 8,
    at: { [D.KSLAM_IMPACT ?? 19]: (p, c, m) => { x.b.struck.delete(p.id); x.b.safe.delete(p.id); strike(x.mob, x.b, p, 22 * m, { red: true }); quake(x, 6, 1.4); ring(x.dim, { ...c, y: x.mob.location.y + 0.2 }, UP, 3.5, 0.5, x.b.K.tint);
            for (let i = 0; i < 8; i++) { const g = fwdOf(i * 45); streak(x.dim, { x: c.x + g.x * 1.5, y: c.y + 0.6, z: c.z + g.z * 1.5 }, UP, 2.4, i % 2 ? WHITE : x.b.K.tint); } shake(p, 1.6, 0.5); },
          [D.KSLAM_STOMP ?? 24]: (p, c, m) => { x.b.struck.delete(p.id); x.b.safe.delete(p.id); strike(x.mob, x.b, p, 12 * m, { red: true }); starburst(x.dim, c, 4, RED); sfx(p, "bw.thud", 1, 0.9); shake(p, 1.1, 0.3); } } };
  return { clip: "kg_hold", total: D.KG_HOLD ?? 56, throwAt: D.KG_THROW ?? 31, path: D.kg_path, held: [0, 5.6, 2], squeeze: [16], sq: 8, thrown: 12, force: 3.4, up: 0.1, lean: 10 };
}
/** The ground splits along the line of a blow. */
function fissure(x, len, color) {
  const f = fwdOf(x.b.yaw), l = x.mob.location;
  for (let i = 0; i < len; i += 2) after(1 + (i >> 1), () => { const c = { x: l.x + f.x * (4 + i), y: l.y + 0.2, z: l.z + f.z * (4 + i) }; streak(x.dim, { ...c, y: c.y + 1.4 }, UP, 3 + (i % 4) * 0.5, color); embers(x.dim, c, color); if (i % 4 === 0) ring(x.dim, c, UP, 1.2, 0.35, color); });
}
/** The last blow of an ultimate: light thrown up all round. */
function burst(x, r, color) {
  const l = x.mob.location;
  for (let k = 0; k < 12; k++) { const f = fwdOf(k * 30); for (const q of [0.45, 0.8, 1.1]) after(1 + Math.round(q * 4), () => streak(x.dim, { x: l.x + f.x * r * q, y: l.y + 1.8, z: l.z + f.z * r * q }, UP, 4.5, k % 2 ? WHITE : color)); }
  for (let i = 0; i < 4; i++) after(1 + i * 2, () => ring(x.dim, { x: l.x, y: l.y + 0.2 + i * 0.3, z: l.z }, UP, r * (0.4 + i * 0.3), 0.5, i % 2 ? WHITE : color));
  starburst(x.dim, { x: l.x, y: l.y + 2, z: l.z }, 10, color);
  for (const p of playersNear(x.mob, 30)) shake(p, 1.5, 0.6);
}
const laneSafe = (b, wave) => new Set([(b.laneSeed + wave * 3) % 8, (b.laneSeed + wave * 3 + 1) % 8]);
function lanes(x, wave, life) {            // the fan on the ground: the two bare spokes are where to stand
  const l = x.mob.location, safe = laneSafe(x.b, wave);
  for (let k = 0; k < 8; k++) { if (safe.has(k)) continue; const f = fwdOf(x.b.yaw + k * 45); for (const r of [5, 8.5, 12]) ring(x.dim, { x: l.x + f.x * r, y: l.y + 0.15, z: l.z + f.z * r }, UP, 1.3, life, RED); }
}
function quake(x, r, s) { for (const p of playersNear(x.mob, r + 8)) shake(p, s, 0.3); sfx(x.mob, "bw.thud", 1, 0.5); const c = place(x.b, x.mob.location, [0, 0.15, 4.5]); ring(x.dim, c, UP, 1.6, 0.4, x.b.K.tint); embers(x.dim, c, x.b.K.tint); }
function fog(x, seconds) { for (const p of playersNear(x.mob, 32)) effect(p, "darkness", seconds * 20, 0); }
function retarget(x, max) {           // between the blows of the ultimate it turns once more toward its prey
  const tg = x.b.target; if (!alive(tg)) return;
  const want = yawTo(tg.location.x - x.mob.location.x, tg.location.z - x.mob.location.z), d = wrap(want - x.b.yaw);
  x.b.yaw = wrap(x.b.yaw + Math.max(-max, Math.min(max, d))); face(x.mob, x.b);
}
function lowerArms(x) {
  if (x.b.parts & 16) return;
  const P = x.b.D.parts?.[x.id + "_lowerArms"] ?? x.b.D.parts?.lowerArms;
  x.b.open.push({ part: "arms", until: now() + x.r, at: place(x.b, x.mob.location, P ?? [0, 3, 3.4]), r: 2.4, dmg: 1, stance: 1, wear: 80 });
}
/**
 * Seized: carried where the hand (or the tail's loop) goes in the clip, crushed, and thrown. There is nothing to mash;
 * it ends when it ends, or sooner if someone breaks the giant's stance. The one who is held sees it from close by.
 */
function seize(x, p, o) {
  const { mob, b } = x, t0 = now(), st = getState(p), H = b.K.headUp;
  b.hold = { p, n: 0, cut: 0, need: (b.K.key === "king" ? 8 : 10) + 2 * (b.phase - 1), o };
  try { p.onScreenDisplay.setActionBar("§c§l잡혔다!§r  공격을 연타해 벗어나라"); } catch { /* old API */ }
  const at = i => { const q = o.path?.[Math.min(i, (o.path?.length ?? 1) - 1)] ?? o.held; return place(b, mob.location, [q[0], Math.max(0.1, q[1] - 0.9), q[2]]); };
  const head = () => place(b, mob.location, [0, H, 0.6]);
  b.grab = p; b.move.until = t0 + o.total; b.move.grabbed = true; b.move.hit = true; play(mob, b, o.clip);
  st.cur = null; st.guarding = false;
  effect(p, "slowness", o.throwAt + 2, 255);
  sfx(p, "bw.thud", 1, 0.7); shake(p, 1.0, 0.3);
  if (o.tail && !b.tailCut) b.open.push({ part: "tail", until: t0 + o.throwAt, at: place(b, mob.location, [2.5, 1, 3]), r: 2.4, dmg: 1, stance: 1.5, wear: 90 });
  const side = Math.random() < 0.5 ? 1 : -1;
  closeUp([p], o.throwAt + 16, [
    [0, () => place(b, mob.location, [side * 6.5, 2.2, b.K.body + 7]), () => at(Math.min(o.lean, o.throwAt)), 0.35],
    [o.lean, () => place(b, mob.location, [side * 2.6, H * 0.8, b.K.body + 5]), () => { const a = at(o.lean), h = head(); return { x: (a.x + h.x) / 2, y: (a.y + h.y) / 2 + 0.6, z: (a.z + h.z) / 2 }; }, Math.max(0.4, (o.throwAt - o.lean) / 30)],
    [o.throwAt - 1, () => place(b, mob.location, [side * 3, H + 2.5, -b.K.body - 3]), q => ({ x: q.location.x, y: q.location.y + 1, z: q.location.z }), 0.2],
    [o.throwAt + 6, () => place(b, mob.location, [side * 3, H + 3.5, -b.K.body - 4]), q => ({ x: q.location.x, y: q.location.y + 1, z: q.location.z }), 0.4],
  ]);
  let freed = false;
  const free = () => { if (freed) return; freed = true; if (b.hold?.p === p) b.hold = null; if (b.grab === p) b.grab = null; try { p.removeEffect("slowness"); } catch { /* gone */ } };
  for (let i = 0; i <= o.throwAt; i++) later(i, () => {
    if (freed) return;
    if (b.grab !== p || !alive(mob) || !alive(p) || b.state === "down") { free(); if (alive(p)) endCam(p, st); return; }
    if (i < o.throwAt) {
      try { p.teleport(at(i), { keepVelocity: false, facingLocation: head() }); } catch { /* left */ }
      b.safe.set(p.id, now() + 4);
      const k = 1 - (b.hold?.cut ?? 0);
      if (o.squeeze.includes(i)) {
        b.struck.delete(p.id); b.safe.delete(p.id); strike(mob, b, p, o.sq * k, { red: true, heavy: false });
        shake(p, 0.9, 0.25); sfx(p, "bw.hit", 1, 0.6); starburst(mob.dimension, at(i), 2.4, RED);
      }
      o.at?.[i]?.(p, at(i), k);                           // the finish's own beats (the impaling, the smash, the bite)
      return;
    }
    const cut = 1 - (b.hold?.cut ?? 0);
    free();                                               // thrown
    b.thrown.set(p.id, now());
    if (o.throwClip) play(mob, b, o.throwClip);
    const f = fwdOf(b.yaw); knock(p, f, o.force, o.up); sfx(mob, "bw.swing_heavy", 1, 0.7);
    st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 22);
    if (o.thrown) after(7, () => {                        // and where they come down
      if (!alive(p) || !alive(mob)) return;
      b.struck.delete(p.id); b.safe.delete(p.id); const keep = st.iframeUntil; st.iframeUntil = 0;
      strike(mob, b, p, o.thrown * cut, { red: true }); st.iframeUntil = keep;
      const c = { ...p.location }; ring(mob.dimension, { ...c, y: c.y + 0.15 }, UP, 2.2, 0.4, b.K.tint); embers(mob.dimension, c, b.K.tint); sfx(p, "bw.thud", 1, 0.6); shake(p, 1.2, 0.4);
    });
  });
}

// ---- strings --------------------------------------------------------------------------------------------------------
const S = (id, when, ...steps) => ({ id, when, steps });
const L = (id, when, ...steps) => ({ id, when, steps, plain: true });        // the plain cuts: most of what it does up close
const near = c => c.d < 6.8 && c.front, mid = c => c.d >= 5 && c.d < 10 && c.front && c.lane(6);
const STRINGS = {
  [KING]: [
    L("pair", near, "kl1", "kl2"), L("trio", near, "kl1", "kl2", "kl3"), L("chop", near, "kl2", "kl1", "kl4"), L("late", near, "kl1", "kl2+", "kl3"),
    L("cut-fall", c => near(c) && c.p >= 2, "kl1", "kl2", "k3"), L("cut-seize", c => near(c) && c.p >= 2, "kl1", "kl2", "kg"), L("four", c => near(c) && c.p >= 2, "kl1", "kl2", "kl3", "kl4"),
    L("step-in", mid, "kl3", "kl1", "kl2"), L("lunge", mid, "kl3", "kl4"),
    L("flank-spin", c => c.d < 6.5 && !c.front, "kl5", "kl2"), L("sweep-chop", near, "kl6", "kl4"), L("cut-sweep", near, "kl1", "kl6", "kl2"), L("chop-sweep", near, "kl2", "kl4", "kl6"),
    L("whirl", c => near(c) && c.p >= 2, "kl1", "kl6", "kl2", "kl4"), L("sweep-lunge", c => near(c) && c.p >= 2, "kl6", "kl3", "kl4"),
    S("cut", c => c.d < 7.5, "k1"), S("return", c => c.d < 7.5, "k1", "k2"), S("fall", c => c.d < 7.5, "k3"), S("charge", c => c.d >= 7 && c.d <= 14 && c.lane(10), "k4", "k3"),
    S("grab", c => c.d < 6.2 && c.front, "kg"), S("cut-grab", c => c.p >= 2 && c.d < 7 && c.front, "k2", "kg"),
    S("three", c => c.p >= 2 && c.d < 7.5, "k1", "k2", "k3+"), S("feint", c => c.p >= 2 && c.d >= 5 && c.d <= 13 && c.lane(10), "k6b"), S("rush", c => c.p >= 2 && c.d >= 7 && c.d <= 14 && c.lane(10), "k4", "k1"),
    // at range, the blade reaches: crescents, the splitting line
    S("crescents", c => c.d >= 6.5 && c.d <= 14 && c.front, "k1", "k2"), S("split", c => c.d >= 6.5 && c.d <= 16 && c.front, "k3"),
    S("split-run", c => c.p >= 2 && c.d >= 8 && c.d <= 16 && c.lane(10), "k3", "k4"), S("crescent-split", c => c.p >= 2 && c.d >= 6.5 && c.d <= 14 && c.front, "k1", "k3+6"),
  ],
  [SERPENT]: [
    L("rakes", near, "sl1", "sl2"), L("flurry", near, "sl1", "sl2", "sl3"), L("cross", near, "sl2", "sl1", "sl4"), L("late", near, "sl1", "sl2+", "sl3"),
    L("rake-slam", c => near(c) && c.p >= 2, "sl1", "sl2", "s2"), L("rake-snare", c => near(c) && c.p >= 2 && !c.tailCut, "sl1", "sl2", "s10"), L("frenzy", c => near(c) && c.p >= 2, "sl1", "sl2", "sl1", "sl3", "sl4"),
    L("strike-in", mid, "sl3", "sl1", "sl2"), L("lunge", mid, "sl3", "sl4"),
    L("rake-flick", c => near(c) && !c.tailCut, "sl1", "sl5", "sl2"), L("flick-rake", c => near(c) && !c.tailCut, "sl2", "sl5", "sl3"), L("twist", near, "sl7", "sl4"),
    L("rake-twist", near, "sl1", "sl7"), L("coil-frenzy", c => near(c) && c.p >= 2 && !c.tailCut, "sl1", "sl5", "sl7", "sl6", "sl4"),
    S("rake", c => c.d < 8 && c.front, c => (c.p >= 2 ? "s1" : "s1x")), S("rake-sweep", c => c.d < 8 && c.front, c => (c.p >= 2 ? "s1" : "s1x"), "s3"), S("slam", c => c.d < 8 && c.front, "s2"),
    S("sweep", c => c.d < 7 && !c.front, "s3"), S("rain", c => c.scythes > 0, "s4"), S("bite", c => c.d >= 6 && c.d <= 16 && c.lane(14), "s5"), S("breath", c => c.d >= 5 && c.d <= 12, "s7"),
    S("whip", c => c.d >= 4.5 && c.d <= 11 && c.front, "s9"), S("snare", c => !c.tailCut && c.d >= 4.5 && c.d <= 10.5 && c.front && c.lane(9), "s10"),
    S("whip-bite", c => c.p >= 2 && c.d >= 4.5 && c.d <= 11 && c.front && c.lane(14), "s9", "s5"), S("rake-snare", c => c.p >= 2 && !c.tailCut && c.d < 8 && c.front, "s1x", "s10"),
    S("seize", c => c.p >= 2 && c.d < 8 && c.front && !c.armsGone, "s1", "s6"), S("rain-bite", c => c.p >= 2 && c.scythes > 0 && c.d >= 5 && c.lane(14), "s4", "s5"), S("sweep-slam", c => c.p >= 2 && c.d < 7.5, "s3", "s2+"),
    S("rake-waves", c => c.d >= 6.5 && c.d <= 13 && c.front, c => (c.p >= 2 ? "s1" : "s1x")), S("cross", c => c.p >= 2 && c.d >= 5 && c.d < 10 && c.front, "s2"),
    S("rear-slam", c => c.d < 8 && c.front, "srear", "s2"), S("rear-rain", c => c.scythes > 0 && c.d > 4 && c.d < 14, "srear", "s4"), S("rear-snare", c => c.p >= 2 && !c.tailCut && c.d >= 4.5 && c.d <= 10.5 && c.front && c.lane(9), "srear", "s10"),
    S("impale", c => c.d >= 3.5 && c.d <= 6.5 && c.front && !c.armsGone, "sx"), L("rake-impale", c => near(c) && c.p >= 2 && !c.armsGone, "sl1", "sl2", "sx"),
  ],
};

/** Its own timing, or the clip it borrows until its own exists (a charged cut drawn from the plain one, held longer). */
/** Whether the round-6 movement clips are in this build (the King's module lists no clip names: his leap marks them). */
const hasClip = (b, name) => !!(b.D.clips?.includes?.(name) || (b.K.key === "king" && b.D.KLEAP_TRAVEL && /^k(leap|skid|circle|stalk)/.test(name)));
const timingOf = (b, id) => { const sp = M[id]; if (sp?.single) return hasClip(b, sp.single) && (!sp.travel || b.D[sp.travel]) ? [1, sp.len - 1, 0] : null;
  if (sp?.travel && !b.D[sp.travel]) return null; return b.D.timing[id] ?? (sp?.alt ? b.D.timing[sp.alt] : null); };
const clipOf = (b, id) => (b.D.timing[id] ? id : M[id]?.alt ?? id);
function start(mob, b, step, last, fast = 0) {
  // "id+" holds the blow 8 ticks longer than its usual timing, "id+N" N ticks: a fixed delay, learnt like any other
  const mm = /^(\w+?)(\+(\d*))?$/.exec(step), id = mm ? mm[1] : step, delayed = !!mm?.[2], spec = M[id], tm = timingOf(b, id);
  if (!spec || !tm) { b.next = now() + 10; return; }
  let [w, act, r] = tm;
  if (!b.D.timing[id] && spec.charged) w = 24;                                    // (borrowed clip: the long draw is held on its pose)
  if (spec.light && !fast) w += 2;                                                 // the plain cuts: quick, but a beat to see them coming
  if (fast) w = Math.min(w, fast);
  if (b.phase >= 2) { w = spec.light ? Math.max(2, w - (b.phase >= 3 ? 2 : 1)) : Math.round(w * (b.phase >= 3 ? 0.75 : 0.88)); }     // angrier, quicker                                                  // a riposte or a counter: straight in
  if (id === "s6" && b.queue.length === 0 && b.chain) w = Math.max(w, 14);          // a red blow inside a string: never quicker than a dodge comes back
  if (b.phase >= 3) r = Math.round(r * 0.85);
  if (spec.charged) w = Math.max(w, 20);                                         // the field must have time to be left
  if (spec.travel || spec.single) { [w, act, r] = tm; }                          // (a leap is the clip's own length: no quickening)
  const hold = delayed ? (mm[3] ? Number(mm[3]) : 8) : spec.hold ? spec.hold[1] : 0;           // never a random wait: the same delay every time
  const clip = clipOf(b, id);
  b.move = { id, clip, spec, stage: "a", t0: now(), w, act, r, hold, lock: spec.light ? 2 : delayed ? 3 : 5, last };
  b.struck.clear(); b.last = id;
  if (spec.grab) b.grabAt = now();
  if (spec.charged) b.chargeAt = now();
  if (id === "s8") b.laneSeed = Math.floor(Math.random() * 8);
  play(mob, b, spec.single ?? clip + "_a");
  if (spec.travel && alive(b.target)) {                                          // how far to carry it: to just short of its prey, never through them
    const T = b.D[spec.travel], full = T[T.length - 1] || 1, tg = b.target, d = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z);
    b.move.scale = Math.max(0, Math.min(1.15, (d - b.K.body - (spec.stop ?? 3.5)) / full));
    b.yaw = yawTo(tg.location.x - mob.location.x, tg.location.z - mob.location.z); face(mob, b);
  }
  tell(mob, b, spec.tell, spec.pitch, !!spec.light);
  if (spec.rattle) for (let i = 0; i < 4; i++) after(1 + i * 3, () => sfx(mob, "bw.clash", 0.5, 1.9));
  spec.a?.(ctx(mob, b));
}
const ctx = (mob, b) => ({ mob, b, dim: mob.dimension, id: b.move.id, w: b.move.w + b.move.hold, act: b.move.act, r: b.move.r });

function runMove(mob, b, t) {
  const m = b.move, x = ctx(mob, b);
  if (m.stage === "a") {
    const e = t - m.t0, total = m.w + m.hold;
    if (m.spec.travel) carry(mob, b, m, e);
    if (e < total - m.lock && alive(b.target) && !m.spec.noTurn && !(m.spec.travel && e >= (m.spec.push ?? 0))) turn(mob, b, b.target, m.spec.light ? 32 : b.K.turn);      // a plain cut snaps round onto its prey
    if (m.dash && alive(b.target) && Math.hypot(b.target.location.x - mob.location.x, b.target.location.z - mob.location.z) > b.K.body + 2.4) {                     // the dash: across the ground in six ticks, light streaming behind
      const f = fwdOf(b.yaw), l = mob.location, n = { x: l.x + f.x * m.dash, y: l.y, z: l.z + f.z * m.dash }, dim = mob.dimension;
      if (clear(dim, { x: n.x + f.x * b.K.body, y: n.y + 0.6, z: n.z + f.z * b.K.body }) && clear(dim, { x: n.x, y: n.y + 1.5, z: n.z })) face(mob, b, n); else m.dash = 0;
      streak(dim, { x: l.x - f.x * 1.5, y: l.y + b.K.headUp * 0.5, z: l.z - f.z * 1.5 }, { x: f.x, y: 0, z: f.z }, 4, b.K.tint);
      embers(dim, { x: l.x, y: l.y + 0.2, z: l.z }, b.K.tint); if (e % 2 === 0) ring(dim, { x: l.x, y: l.y + 0.15, z: l.z }, UP, b.K.body + 0.6, 0.25, WHITE);
      if (e === 0) { sfx(mob, "bw.swing_heavy", 1, 1.4); sfx(mob, "bw.thud", 0.8, 1.2); }
    }
    if (e >= total) { m.stage = "b"; m.tb = t; m.until = t + m.act + m.r; m.from = { ...mob.location }; if (!m.spec.single) play(mob, b, m.clip + "_b"); m.spec.go?.(x); if (m.spec.swing) sfx(mob, "bw.swing_heavy", 1, m.spec.swing); }
    else return;
  }
  const e = t - m.tb;
  if (m.spec.travel && e < m.act) carry(mob, b, m, m.w + m.hold + e);
  if (e < m.act) {
    const tg = b.target, gap = alive(tg) ? Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z) : 99;
    if (m.spec.lunge && (!m.spec.light || gap > b.K.body + 2.4)) {        // carried forward, a step at a time, stopping at a wall (a plain cut stops at its prey)
      const f = fwdOf(b.yaw), step = m.spec.lunge / m.act, l = mob.location, n = { x: l.x + f.x * step, y: l.y, z: l.z + f.z * step };
      if (clear(mob.dimension, { x: n.x + f.x * b.K.body, y: n.y + 0.5, z: n.z + f.z * b.K.body }) && clear(mob.dimension, { x: n.x, y: n.y + 1.5, z: n.z })) face(mob, b, n);
    }
    b.lastTick = e === m.act - 1;
    m.spec.tick?.(x, e);
    if (e === m.act - 1) m.spec.land?.(x);
  }
  if (e === m.act) {
    m.spec.done?.(x);
    { const tg = b.target, dd = alive(tg) ? Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z) : 99;
      if (b.queue.length && M[b.queue[0].replace(/\+\d*$/, "")]?.light && (dd > b.K.body + 5.5 || t < b.lockUntil)) b.queue = []; }       // nobody left in reach: no swinging at the air
    if ((m.wheel || m.id === "kturn" || m.id === "s3") && alive(b.target) && !b.phaseDue && !b.ultDue) {     // it came round: it stays round, and presses on
      const tg = b.target, dd = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z);
      b.yaw = yawTo(tg.location.x - mob.location.x, tg.location.z - mob.location.z); face(mob, b);
      const P = b.K.key === "king" ? "kl" : "sl";
      if (dd < 7.5 && b.D.timing[P + "1"] && !b.queue.length) b.queue = Math.random() < 0.5 ? [P + "1", P + "2"] : [P + "2", P + "1", P + "3"];
      m.until = Math.min(m.until, t + 2);
    }
    if (m.spec.light && b.offhand && b.D.timing.sl6 && !b.phaseDue && !b.ultDue) { b.offhand = false; if (b.queue[0] !== "sl6") b.queue.unshift("sl6"); m.until = Math.min(m.until, t + 1); }   // held on a guard: the other hand comes at once
    else if (m.spec.light && b.queue.length && !b.phaseDue && !b.ultDue) {                                   // the next cut grows out of this one - fitted to what the player does now
      const alt = plainFor(mob, b, b.target, t, true); if (alt && alt[0] !== b.queue[0] && M[b.queue[0]]?.light && b.D.timing[alt[0]]) b.queue[0] = alt[0];
      m.until = Math.min(m.until, t + (b.phase >= 2 ? 5 : 6));
    }
  }
  if (e === m.act + 2 && !m.hit && m.spec.grab && !m.grabbed) {          // a grab that closes on nothing leaves it standing open, long
    m.until += 14; const c = place(b, mob.location, [0, 1.6, b.K.body + 1.6]);
    b.open.push({ part: "hand", until: m.until, at: c, r: 2.4, dmg: 1.5, stance: 2.2 }); starburst(mob.dimension, c, 3, [1, 1, 0.6]);
  }
  if (e === m.act + 2 && !m.hit && alive(b.target) && !m.spec.move) {      // a miss: how did they get out of it?
    const r = readOf(b, b.target), st = getState(b.target), dodged = t - (st.dodgeAt ?? -999) < m.act + 14;
    r.dodge = mix(r.dodge, dodged); if (dodged) r.early = mix(r.early, (st.dodgeAt ?? 0) < m.tb - 3);
    if (dodged && (st.dodgeAt ?? 0) >= m.tb - 3 && !m.spec.ult) {          // slipped at the last instant: an opening, for a moment
      const p = b.target, c = place(b, mob.location, [0, 1.6, b.K.body + 1.2]);
      b.open.push({ part: "hand", until: t + 30, at: c, r: 2.4, dmg: 1.5, stance: 2.2 });
      starburst(mob.dimension, c, 4, [1, 1, 0.6]); ring(mob.dimension, { ...c, y: mob.location.y + 0.2 }, UP, 2.4, 1.2, [1, 1, 0.6]);
      sfx(p, "bw.clash", 0.8, 1.8); try { p.onScreenDisplay.setActionBar("§e§l완벽한 회피 — 틈이 생겼다!"); } catch { /* old API */ }
      b.next = Math.max(b.next, t + 14);
    }
  }
  if (t >= m.until) {
    b.move = null;
    if (m.hit && !b.queue.length && !m.grabbed && !b.phaseDue && !b.ultDue && b.phase >= 2 && !m.spec.light && !m.spec.charged && !m.follow && alive(b.target)) {      // it felt a heavy blow land: one more, always (once)
      const tg = b.target, d = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z), king = b.K.key === "king";
      const f = king ? (d < 6 ? (m.id === "k2" ? "k3" : "k2") : d < 14 ? "k4" : null) : (d < 7 ? "s2" : d < 11 ? "s9" : d < 16 ? "s5" : null);
      if (f && f !== m.id) { b.queue = [f]; b.follow = true; }
    }
    if (b.queue.length && alive(b.target) && openingOf(b, b.target, t) && t - b.chargeAt > (b.phase >= 2 ? 300 : 400)) { b.queue = []; b.next = t; }    // an opening: the string is dropped for the charged cut
    if (b.queue.length && t < b.lockUntil) b.queue = [];
    if (b.queue.length && !b.phaseDue && !b.ultDue) { b.chain = true; const fol = b.follow; b.follow = false; start(mob, b, b.queue.shift(), b.queue.length === 0); if (fol && b.move) b.move.follow = true; }
    else { b.queue = []; b.chain = false; rest(mob); b.next = t + (m.spec.charged || m.spec.grab ? 14 : b.phase >= 2 ? 4 : 7); }
  }
}

function turn(mob, b, target, rate) {
  const want = yawTo(target.location.x - mob.location.x, target.location.z - mob.location.z), d = wrap(want - b.yaw);
  if (Math.abs(d) < 0.5) return false;
  b.yaw = wrap(b.yaw + Math.max(-rate, Math.min(rate, d))); face(mob, b); return true;
}
/** Its own slow advance: no pathfinding, a step at a time over level ground (one block up or down). */
function walk(mob, b, target, dist) {
  if (dist <= b.K.keep) return;
  b.walkedAt = now();
  const f = fwdOf(b.yaw), l = mob.location, dim = mob.dimension, s = b.K.speed * (dist > 12 ? 1.6 : dist > 8 ? 1.25 : 1);
  if (now() % 6 === 0) { const q = { x: l.x - f.x * b.K.body, y: l.y + 0.1, z: l.z - f.z * b.K.body }; embers(dim, q, b.K.tint); if (dist > 12) ring(dim, q, UP, b.K.body + 0.5, 0.3, b.K.tint); }
  let n = { x: l.x + f.x * s, y: l.y, z: l.z + f.z * s };
  const lead = { x: n.x + f.x * b.K.body, y: n.y, z: n.z + f.z * b.K.body };
  if (!clear(dim, { ...lead, y: lead.y + 0.1 })) { if (clear(dim, { ...lead, y: lead.y + 1.1 }) && clear(dim, { ...lead, y: lead.y + 3 })) n.y += 1; else return; }
  else if (clear(dim, { x: n.x, y: n.y - 0.5, z: n.z }) && !clear(dim, { x: n.x, y: n.y - 1.5, z: n.z })) n.y -= 1;
  face(mob, b, n);
}

/** One tick along a move's travel curve: the body goes where the clip's feet say, scaled to stop short of its prey. */
function carry(mob, b, m, i) {
  const T = b.D[m.spec.travel]; if (!T || i + 1 >= T.length) return;
  const step = (T[i + 1] - T[i]) * (m.scale ?? 1), dim = mob.dimension, l = mob.location, f = fwdOf(b.yaw);
  if (i === (m.spec.push ?? -1)) {                                              // the push-off: the ground breaks under the back foot
    sfx(mob, "bw.thud", 1, 0.7); sfx(mob, "bw.swing_heavy", 0.8, 0.6); ring(dim, { x: l.x, y: l.y + 0.15, z: l.z }, UP, b.K.body + 1.4, 0.4, WHITE);
    for (let k = 0; k < 6; k++) embers(dim, { x: l.x - f.x * (k * 0.4), y: l.y + 0.2, z: l.z - f.z * (k * 0.4) }, b.K.tint);
    for (const p of playersNear(mob, 16)) shake(p, 0.4, 0.2);
  }
  if (m.spec.landAt === i) { sfx(mob, "bw.thud", 1, 0.5); ring(dim, { x: l.x, y: l.y + 0.15, z: l.z }, UP, b.K.body + 2.2, 0.5, b.K.tint); for (const p of playersNear(mob, 20)) shake(p, 0.8, 0.3); }
  if (m.spec.sparks) { const P = b.D[m.spec.sparks]?.[i - 3]; if (P) { const c = place(b, l, P); embers(dim, c, LAVA); starburst(dim, c, 0.9, [1, 0.8, 0.4]); if (i % 2) sfx(mob, "bw.clash", 0.4, 1.8); } }
  if (step > 0.01) {
    if (i % 2 === 0) streak(dim, { x: l.x - f.x * 1.2, y: l.y + b.K.headUp * 0.45, z: l.z - f.z * 1.2 }, { x: f.x, y: 0, z: f.z }, 3, b.K.tint);
    const n = { x: l.x + f.x * step, y: l.y, z: l.z + f.z * step };
    if (clear(dim, { x: n.x + f.x * b.K.body, y: n.y + 0.6, z: n.z + f.z * b.K.body }) && clear(dim, { x: n.x, y: n.y + 1.5, z: n.z })) face(mob, b, n); else m.scale = 0;
  }
}
/**
 * Before it strikes: it circles its prey with the blade levelled, or stalks in low and slow - then attacks the moment it
 * ends. (circle keeps its distance; stalk stops once it is close enough.) A blow that lands ends it.
 */
function prowl(mob, b, target, t, kind, n) {
  const king = b.K.key === "king", s = (b.strafe = b.strafe ? -b.strafe : 1), dim = mob.dimension;
  const clip = kind === "circle" ? (king ? "kcircle_" : "scircle_") + (s > 0 ? "r" : "l") : king ? "kstalk" : "sweave";
  const want = Math.max(b.K.keep + 1, Math.min(8, Math.hypot(target.location.x - mob.location.x, target.location.z - mob.location.z)));
  play(mob, b, clip); b.state = "prowl"; b.until = t + n; b.next = t + n; b.prowlAt = t;
  if (kind === "stalk") sfx(mob, "bw.draw", 0.8, 0.5);
  for (let i = 1; i <= n; i++) after(i, () => {
    if (!alive(mob) || b.state !== "prowl" || !alive(target)) return;
    const q = mob.location, dx = target.location.x - q.x, dz = target.location.z - q.z, d = Math.hypot(dx, dz) || 1;
    let mv;
    if (kind === "circle") { const sp = king ? 0.17 : 0.15, k = (d - want) * 0.08; mv = { x: -dz / d * s * sp + dx / d * k, z: dx / d * s * sp + dz / d * k }; }
    else { if (d < b.K.keep + 1.5) { b.until = now(); return; } const sp = king ? 0.14 : 0.12; mv = { x: dx / d * sp, z: dz / d * sp }; }
    const nn = { x: q.x + mv.x, y: q.y, z: q.z + mv.z }, dir = Math.hypot(mv.x, mv.z) || 1;
    if (!clear(dim, { x: nn.x + mv.x / dir * b.K.body, y: nn.y + 0.6, z: nn.z + mv.z / dir * b.K.body })) { b.until = now(); return; }
    b.yaw = yawTo(target.location.x - nn.x, target.location.z - nn.z); face(mob, b, nn);
    if (i % 8 === 0) embers(dim, { x: q.x, y: q.y + 0.2, z: q.z }, b.K.tint);
  });
}
/** How the player moves, seen from the giant: across its front, away from it, in the air (each tick, smoothed). */
function motion(mob, b, p) {
  const r = readOf(b, p), l = p.location;
  if (r.px !== undefined) { r.vx = r.vx * 0.6 + (l.x - r.px) * 0.4; r.vz = r.vz * 0.6 + (l.z - r.pz) * 0.4; }
  r.px = l.x; r.pz = l.z; r.vx ??= 0; r.vz ??= 0;
  const dx = l.x - mob.location.x, dz = l.z - mob.location.z, d = Math.hypot(dx, dz) || 1;
  r.away = (r.vx * dx + r.vz * dz) / d; r.across = Math.abs(r.vx * -dz + r.vz * dx) / d;
  r.air = p.isOnGround === false;                                     // (a jump, a fall: not merely standing higher)
}
/**
 * The plain cut that answers what the player is doing: at its flank, the half-spin (or the tail); circling it, the wide
 * sweep; in the air, the rising cut; backing off, the thrust; behind a guard, the overhead blow (or a rake, then the other
 * hand). Null when nothing stands out. (mid: chosen in the middle of a string, so only the first cut counts.)
 */
function plainFor(mob, b, p, t, mid = false) {
  if (!alive(p)) return null;
  const king = b.K.key === "king", r = readOf(b, p), st = getState(p), f = fwdOf(b.yaw);
  const dx = p.location.x - mob.location.x, dz = p.location.z - mob.location.z, d = Math.hypot(dx, dz) || 1, cosA = (dx * f.x + dz * f.z) / d;
  if (d > 7.5) return null;
  const T = id => b.D.timing[id];
  if (cosA < 0.35 && d < 6.5) return king ? (T("kl5") ? ["kl5", "kl2"] : null) : (T("sl5") && !b.tailCut ? ["sl5", "sl1"] : T("sl7") ? ["sl7", "sl2"] : null);
  if (r.air) return king ? (T("kl7") ? ["kl7", "kl4"] : null) : ["sl3", T("sl5") && !b.tailCut ? "sl5" : "sl2"];
  if ((r.across ?? 0) > 0.11) return king ? (T("kl6") ? ["kl6", "kl1"] : null) : (T("sl7") ? ["sl7", "sl2"] : null);
  if ((r.away ?? 0) > 0.12 && d > 4) return king ? ["kl3", T("kl6") ? "kl6" : "kl1"] : ["sl3", T("sl5") && !b.tailCut ? "sl5" : "sl1"];
  if (st.guarding && !mid) return king ? ["kl2", "kl4"] : ["sl1", "sl2"];                 // (the Sovereign: a rake into the guard, and then the other hand)
  return null;
}
function choose(mob, b, target, t) {
  const l = mob.location, dx = target.location.x - l.x, dz = target.location.z - l.z, d = Math.hypot(dx, dz), f = fwdOf(b.yaw);
  const st = getState(target), cosA = d > 0.1 ? (dx * f.x + dz * f.z) / d : 1, king = mob.typeId === KING;
  const lane = len => { for (let i = 2; i <= len + 2; i += 1.5) if (!clear(mob.dimension, { x: l.x + f.x * i, y: l.y + 1.2, z: l.z + f.z * i })) return false; return true; };
  const c = { d, p: b.phase, front: cosA > 0.2, lane, scythes: b.scytheCount(), armsGone: !!(b.parts & 16), tailCut: !!b.tailCut };
  const r = readOf(b, target); r.guard = mix(r.guard, st.guarding, 0.15);
  const hp = health(target), low = hp ? hp.currentValue / hp.effectiveMax < 0.35 : false;
  // reads of what the player is doing come first
  b.nearSince = d < b.K.body + 1.4 ? (b.nearSince < 0 ? t : b.nearSince) : -1;
  b.farSince = d > 9 ? (b.farSince < 0 ? t : b.farSince) : -1;
  b.backSince = cosA < -0.3 && d < 8 ? (b.backSince < 0 ? t : b.backSince) : -1;
  const guardFor = st.guarding ? t - Math.max(st.guardHeld, b.idleSince) : 0;
  let steps = null;
  if (b.ultDue && d < 16) { b.ultDue = false; b.ultAt = t; roar(mob, b, king ? "k8" : "s8"); return; }
  else if (b.phase >= 3 && t - b.ultAt > (king ? 1000 : 1200) && d < 14) { b.ultAt = t; roar(mob, b, king ? "k8" : "s8"); return; }
  const why = openingOf(b, target, t), CK = king ? "kc" : "sc", grabOk = t - b.grabAt > (b.phase >= 2 ? 240 : 320);
  if (why && d >= 2.5 && d <= 16 && t - b.chargeAt > (b.phase >= 2 ? 300 : 400) && timingOf(b, CK) && Math.abs(target.location.y - l.y) < 4) {       // an opening: the charged cut
    b.why = why; b.queue = []; b.idleSince = t; b.yaw = yawTo(dx, dz); face(mob, b); start(mob, b, CK, true); return;
  }
  if (why === "heal" && d < 6.5 && c.front && grabOk) {                                     // drinking at its feet: it takes hold
    const g = king ? "kg" : (b.D.timing.sx ? "sx" : "s6"); if (b.D.timing[g]) { b.queue = []; b.idleSince = t; start(mob, b, g, true); return; }
  }
  if (st.cur && st.busyUntil - t > 5 && d < 8 && c.front && (st.cur.move?.heavy || st.cur.isSkill) && b.D.timing[king ? "kl3" : "sl3"]) {
    b.queue = []; b.idleSince = t; start(mob, b, king ? "kl3" : "sl3", true, 3); return;          // they committed: the thrust, now
  }
  const pressed = r.swings.filter(q => t - q < 60).length;
  if (pressed >= 3 && d < 8 && c.front && t - b.guardAt > (b.phase >= 2 ? 160 : 220)) { guardUp(mob, b, t); return; }       // pressed: it levels its blade and waits
  if (d < 6 && c.front && b.nStr % 5 === 4 && t - b.dodgeAt > 30 && b.last !== "step") { b.nStr++; b.last = "step"; step(mob, b, target, t); return; }      // every fifth time, it circles instead
  else if (b.counter) {                                    // straight out of a dodge, at whoever swung
    b.counter = false;
    const P = king ? ["kl3", "kl1", "kl2"] : ["sl3", "sl1", "sl2"];
    steps = b.D.timing[P[0]] ? (d < 7.5 ? P : [king ? "k4" : "s5"]) : king ? [d < 6 ? (Math.random() < 0.5 ? "k2" : "kg") : "k4"] : [d < 7 ? "s1x" : d < 11 ? "s9" : "s5"];
    if (steps.length > 1) { b.queue = steps.slice(1); b.idleSince = t; start(mob, b, steps[0], false, 3); return; }
    if (!c.front) steps = [king ? "kturn" : "s3"];
  }
  else if (d > 16 && d < 30 && king && c.front && c.lane(14) && t - (b.leapAt ?? -999) > 80 && timingOf(b, "kleap") && Math.abs(target.location.y - l.y) < 3) {      // far off: he leaps in
    b.leapAt = t; b.idleSince = t; b.queue = []; start(mob, b, "kleap", true); return;
  }
  else if (d >= 8 && d <= 16 && c.front && c.lane(10) && t - (b.dashAt ?? -99) > 50 && Math.abs(target.location.y - l.y) < 3 && (king ? timingOf(b, "kleapc") || timingOf(b, "kskid") : timingOf(b, "sspring"))) {      // the gap closed with a leap, a glide or a spring
    b.dashAt = t; b.idleSince = t; const k = (b.nApp = (b.nApp ?? 0) + 1) % 3;
    if (king && k === 1 && timingOf(b, "kskid")) { b.queue = b.nStr % 2 ? ["kl1", "kl2"] : ["kl6", "kl4"]; start(mob, b, "kskid", false); return; }
    if (king && timingOf(b, "kleapc") && k !== 1) { b.queue = b.phase >= 2 ? ["kl1"] : []; start(mob, b, "kleapc", !b.queue.length); return; }
    if (!king && k !== 2) { b.queue = b.phase >= 2 ? ["sl1", "sl5"] : []; start(mob, b, "sspring", !b.queue.length); return; }
    b.dashAt = -99;                                               // (this time: the old dash below)
  }
  else if (d > 4.5 && d < 9 && c.front && b.nStr % 4 === 1 && t - (b.prowlAt ?? -999) > 100 && hasClip(b, king ? "kcircle_r" : "scircle_r")) { b.nStr++; prowl(mob, b, target, t, "circle", 14 + 4 * ((b.nStr >> 2) % 3)); return; }      // it circles, measuring
  else if (d >= 9 && d < 14 && c.front && b.nStr % 3 === 0 && t - (b.prowlAt ?? -999) > 100 && hasClip(b, king ? "kstalk" : "sweave")) { b.nStr++; prowl(mob, b, target, t, "stalk", 28); return; }         // it stalks in
  else if (d > 7 && d < 20 && c.front && t - (b.dashAt ?? -99) > 36 && Math.abs(target.location.y - l.y) < 3 && b.D.timing[king ? "kl3" : "sl3"]) {      // too far: it is on them in a heartbeat
    b.dashAt = t; b.idleSince = t; const P = king ? "kl" : "sl";
    b.queue = b.nStr++ % 3 === 2 ? [P + "2", P + "4"] : [P + "1", P + "2"]; start(mob, b, P + "3", false, 6);
    b.move.dash = Math.max(0, d - b.K.body - 2.6) / 6; return;
  }
  else if (low && d > 7 && d < 15 && c.lane(10)) steps = [king ? "k4" : "s5"];        // it smells weakness: it closes in at once
  else if (r.guard > 0.5 && st.guarding && d < 6.5 && c.front && grabOk && !["kg", "k6", "s6", "s10", "sx"].includes(b.last)) {      // a wall of a guard: take hold of it
    const g = king ? (b.grabN % 2 ? "k6" : "kg") : (!c.tailCut && d > 4.5 ? "s10" : b.D.timing.sx && b.grabN % 2 ? "sx" : "s6"); if (g === "k6") b.grabN++;
    if (b.D.timing[g]) steps = [g];
  }
  else if (king) {
    if (b.nearSince > 0 && t - b.nearSince > 50) { steps = b.last === "k5" ? null : ["k5"]; if (!steps) { backstep(mob, b); return; } }
    else if (guardFor > 30 && d < 6 && c.front && b.last !== "k6" && b.last !== "kg") steps = [b.D.timing.kg && grabOk ? "kg" : "k6"];
    else if (b.backSince > 0 && t - b.backSince > 6) steps = ["kturn"];
    else if (b.farSince > 0 && t - b.farSince > 100 && d <= 12 && t - (b.rangedAt ?? -999) > 200 && t - b.ultAt > 200) { steps = ["k7"]; b.rangedAt = t; }
  } else {
    if (c.scythes > 0 && t - b.lastS4 > 400 && d > 4 && d < 14) steps = ["s4"];
    else if (b.backSince > 0 && t - b.backSince > 6) steps = ["s3"];
  }
  if (!steps && d < 7.5 && c.front !== undefined) {                 // up close, what it sees decides the cut (one time in three it keeps to its strings)
    const re = plainFor(mob, b, target, t);
    if (re && b.nStr % 3 !== 2 && re.every(x => b.D.timing[x])) { b.nStr++; steps = b.phase >= 2 ? [...re, king ? "kl1" : "sl1"] : re; }
  }
  if (!steps) {
    const known = q => q.steps.every(x => typeof x !== "string" || timingOf(b, x.replace(/\+\d*$/, "")));
    const grabby = q => q.steps.some(x => typeof x === "string" && M[x.replace(/\+\d*$/, "")]?.grab);
    const list = STRINGS[mob.typeId].filter(s => known(s) && s.when(c) && s.id !== b.lastString && !(b.last && s.steps[0] === b.last && b.lastTwice) && (grabOk || !grabby(s)));
    if (!list.length) { if (alive(target)) { turn(mob, b, target, b.K.turn); walk(mob, b, target, d); } return; }
    // it weighs what it knows: against a guard, what a guard does not stop; against a dodger, the late and the wide
    const firm = new Set(["kg", "k6", "s6", "s10", "s7", "k6b"]), wide = new Set(["k6b", "s3", "s4", "k5", "s1"]);
    const wt = q => { const ids = q.steps.filter(x => typeof x === "string").map(x => x.replace(/\+\d*$/, "")); let w = 1;
      if (ids.some(i => firm.has(i))) w *= 1 + 2.5 * r.guard;
      if (ids.some(i => wide.has(i)) || q.steps.some(x => typeof x === "string" && x.includes("+"))) w *= 1 + 2 * r.dodge;
      w *= 1 + 0.4 * (q.steps.length - 1) * (b.phase - 1);
      if (q.plain) w *= 1.6;
      return w * (b.score[q.id] ?? 1); };
    let sum = 0; for (const q of list) sum += wt(q);
    let roll = Math.random() * sum, pick = list[list.length - 1];
    for (const q of list) { roll -= wt(q); if (roll <= 0) { pick = q; break; } }
    b.lastString = pick.id; b.nStr++; steps = pick.steps.map(s => (typeof s === "function" ? s(c) : s));
  }
  b.lastTwice = b.last === steps[0];
  b.queue = steps.slice(1); b.chain = false; b.idleSince = t;
  start(mob, b, steps[0], steps.length === 1);
}
function backstep(mob, b) {            // the King gives ground when someone will not leave his feet
  const f = fwdOf(b.yaw), l = mob.location; b.next = now() + 16; b.last = "back";
  for (let i = 1; i <= 8; i++) after(i, () => { if (!alive(mob) || b.move) return; const n = { x: mob.location.x - f.x * 0.3, y: l.y, z: mob.location.z - f.z * 0.3 }; if (clear(mob.dimension, { x: n.x - f.x * 1.2, y: n.y + 0.5, z: n.z - f.z * 1.2 })) face(mob, b, n); });
}

/** Struck from behind: it wheels round at once with a blow that covers its back (or, now and then, springs clear). */
function wheel(mob, b, who, t) {
  b.target = who; b.queue = [];
  const l = mob.location, dx = who.location.x - l.x, dz = who.location.z - l.z, d = Math.hypot(dx, dz) || 1, king = b.K.key === "king";
  const back = king ? "kturn" : "s3";
  if (d < (king ? 6 : 6.5) && b.D.timing[back]) { b.idleSince = t; start(mob, b, back, true, 4); b.move.wheel = true; sfx(mob, "bw.swing_heavy", 1, 1.3); return true; }
  b.yaw = yawTo(dx, dz); face(mob, b);                // farther off: it simply faces them, and the next choice is made at once
  starburst(mob.dimension, { x: l.x, y: l.y + b.K.headUp * 0.6, z: l.z }, 2.4, b.K.tint); sfx(mob, "bw.swing", 1, 0.9);
  b.next = Math.min(b.next, t + 1); b.lockUntil = 0;
  return false;
}
/** A sidestep round its prey, without the dodge's evasion: it shifts its angle. */
function step(mob, b, target, t) {
  const l = mob.location, dx = target.location.x - l.x, dz = target.location.z - l.z, d = Math.hypot(dx, dz) || 1, s = (b.strafe = b.strafe ? -b.strafe : 1);
  const side = { x: -dz / d * s, z: dx / d * s }, dim = mob.dimension;
  play(mob, b, s > 0 ? "dodge_left" : "dodge_right"); sfx(mob, "bw.thud", 0.6, 1.2);
  b.state = "step"; b.until = t + 10; b.next = t + 10;
  for (let i = 1; i <= 7; i++) after(i, () => { if (!alive(mob) || b.state !== "step") return; const q = mob.location, n = { x: q.x + side.x * 0.32, y: q.y, z: q.z + side.z * 0.32 };
    if (clear(dim, { x: n.x + side.x * b.K.body, y: n.y + 0.6, z: n.z + side.z * b.K.body })) { if (alive(target)) b.yaw = yawTo(target.location.x - n.x, target.location.z - n.z); face(mob, b, n); } });
}
/** May it turn a blow aside now? Between its own blows, or while it prepares a plain cut. */
function canGuard(b, t) {
  if (b.state !== "idle" && b.state !== "step") return false;
  const m = b.move;
  if (!m) return true;
  if (m.stage === "a") return !!m.spec.light && t - m.t0 < m.w - 1;
  return t >= m.tb + m.act + 2 && !m.grabbed && !m.spec.ult;                  // in its recovery
}
/** A player's blow is about to land: it may turn it aside, as the Blademaster does, and answer at once. */
REACH.parry = (mob, player, st) => {
  if (!TITANS.has(mob.typeId)) return false;
  const b = brains.get(mob.id), t = now();
  if (!b || !alive(player) || b.state !== "guard") return false;                   // only out of its guard stance: never a dice roll
  const f = fwdOf(b.yaw), dx = player.location.x - mob.location.x, dz = player.location.z - mob.location.z, gap = Math.hypot(dx, dz) || 1;
  if ((dx * f.x + dz * f.z) / gap < 0.1) return false;                               // the guard faces one way: go round it
  b.parryAt = t; b.move = null; b.queue = [];
  b.state = "parry"; b.until = t + 6; b.riposte = player;
  b.yaw = yawTo(dx, dz); face(mob, b);
  play(mob, b, "parry");
  const P = b.D.PARRY_AT ?? [0, 1.6, 2.4], c = place(b, mob.location, P);
  clash(mob.dimension, c); starburst(mob.dimension, c, 3.2, WHITE); ring(mob.dimension, c, { x: f.x, y: 0, z: f.z }, 1.6, 0.3, b.K.tint);
  for (let i = 0; i < 5; i++) streak(mob.dimension, c, { x: f.x + (i - 2) * 0.4, y: 0.4 + i * 0.15, z: f.z - (i - 2) * 0.4 }, 1.8, i % 2 ? WHITE : b.K.tint);
  sfx(mob, "bw.clash", 1, 1.0); sfx(player, "bw.clash", 1, 0.8); shake(player, 0.5, 0.2);
  st.cur = null; st.hitLockUntil = Math.max(st.hitLockUntil, t + 16); st.busyUntil = Math.max(st.busyUntil, t + 12); st.combo = 0;
  const w = classify(player); if (w) action(player, st, STYLE[w.cls] + ".stagger", t);
  knock(player, { x: dx / gap, z: dz / gap }, 0.8, 0.1);
  try { player.onScreenDisplay.setActionBar("§7튕겨냈다"); } catch { /* old API */ }
  return true;
};
/**
 * The guard stance: blade (or crossed scythes) levelled at the player, a glint every few ticks. Strike into it and it turns
 * the blow aside and answers at once. Wait it out and it lowers its guard with a slow thrust, held, that can be punished.
 */
function guardUp(mob, b, t) {
  const n = b.phase >= 2 ? 26 : 32, own = !!(b.D.clips?.includes?.(b.K.key === "king" ? "kguard_a" : "sguard_a") || (b.K.key === "king" && b.D.KC_TIP));       // (the King's guard came with his charged cut)
  busy(mob, b, "guard", n, own ? (b.K.key === "king" ? "kguard_a" : "sguard_a") : "parry");
  b.guardAt = t; sfx(mob, "bw.draw", 1, 1.6); sfx(mob, "bw.clash", 0.6, 1.8);
  const P = b.D.PARRY_AT ?? [0, 1.6, 2.4];
  for (let i = 0; i < n; i += 5) later(i, () => { if (!alive(mob) || b.state !== "guard") return; const c = place(b, mob.location, P); starburst(mob.dimension, c, 2.4, WHITE); streak(mob.dimension, c, rightOfYaw(b.yaw), 2, b.K.tint); });
  try { const tg = b.target; if (alive(tg)) tg.onScreenDisplay.setActionBar("§7검을 겨눈다 — 치지 마라"); } catch { /* old API */ }
}
/** Pressed hard: after the third blow it takes in a moment, it springs back out of reach - and comes straight back in. */
function hopBack(mob, b, player, t) {
  if (t - b.dodgeAt < 90 || !canGuard(b, t) || b.grab) return false;
  b.hits = b.hits.filter(q => t - q < 40);
  if (b.hits.length < 3) return false;
  b.hits = []; b.move = null; b.queue = [];
  const dx = mob.location.x - player.location.x, dz = mob.location.z - player.location.z, g = Math.hypot(dx, dz) || 1;
  dodge(mob, b, { x: dx / g, z: dz / g }, t); b.counter = true;
  return true;
}
/** Struck: for a moment it cannot begin a blow, and a plain cut it was preparing is broken off. */
function struck(mob, b, t, big, back = false) {
  // every blow that lands keeps it from starting one of its own for 15 ticks (a big one 21) - but a giant cannot be
  // pinned: after 50 ticks held like this it shrugs off the next 30
  if (t >= b.lockAgain && !(back && t < b.lockUntil)) {                 // (blows at its back start the pause but do not stretch it: it must come round)
    if (t > b.lockUntil) b.lockRun = t;
    b.lockUntil = Math.max(b.lockUntil, t + (big ? 21 : 15));
    if (b.lockUntil - b.lockRun > 50) { b.lockUntil = b.lockRun + 50; b.lockAgain = b.lockUntil + 30; }
  }
  if (b.state === "prowl") { b.until = t; }                                   // struck while circling: it stops circling
  const m = b.move;
  if (b.state !== "idle" || t < b.flinchAgain || t >= b.lockAgain - 30 && t < b.lockAgain) return;
  if (m && !(m.stage === "a" && m.spec.light) && !(m.stage === "b" && t >= m.tb + m.act && !m.grabbed && (big || m.spec.light))) return;     // a heavy blow is not stopped (super armour); a plain cut is
  b.move = null; b.queue = []; b.flinchAgain = t + (big ? 40 : 20);
  busy(mob, b, "flinch", big ? 16 : 10, big ? "stagger" : "flinch");
  sfx(mob, "bw.hit", 0.8, 0.7);
}

/** Before an ultimate: it plants itself and roars, and everyone near sees it from close by. */
function roar(mob, b, ult) {
  const king = b.K.key === "king", n = 30, dim = mob.dimension, H = b.K.headUp, col = king ? COLD : LAVA;
  busy(mob, b, "roar", n, ult + "_roar"); b.pending = ult; effect(mob, "resistance", n + 2, 255);
  sfx(mob, "bw.thud", 1, 0.3); sfx(mob, "bw.draw", 1, 0.3);
  for (let i = 0; i < 6; i++) after(2 + i * 4, () => { if (!alive(mob)) return; const l = mob.location;
    ring(dim, { x: l.x, y: l.y + 0.2, z: l.z }, UP, 2 + i * 2.2, 0.5, i % 2 ? WHITE : col);
    starburst(dim, { x: l.x, y: l.y + H, z: l.z }, 3 + i, i % 2 ? RED : col);
    for (let k = 0; k < 8; k++) { const f = fwdOf(k * 45 + i * 20); streak(dim, { x: l.x + f.x * (3 + i), y: l.y + 1 + i * 0.5, z: l.z + f.z * (3 + i) }, UP, 2 + i * 0.6, k % 2 ? col : WHITE); }
    if (i >= 2) { sfx(mob, "bw.clash", 1, 0.3 + i * 0.05); for (const p of playersNear(mob, 30)) shake(p, 0.4 + i * 0.15, 0.3); }
  });
  after(14, () => { if (!alive(mob)) return; const l = mob.location; starburst(dim, { x: l.x, y: l.y + H + 1, z: l.z }, 12, RED);
    for (const p of playersNear(mob, 12)) { const dx = p.location.x - l.x, dz = p.location.z - l.z, d = Math.hypot(dx, dz) || 1; knock(p, { x: dx / d, z: dz / d }, 1.2, 0.25); } });
  const front = (z, y, s) => () => place(b, mob.location, [s, y, b.K.body + z]), headAt = dy => () => place(b, mob.location, [0, H + dy, 0.5]);
  closeUp(playersNear(mob, 32), n, [
    [0, front(10, 1.2, 3), headAt(-1), 0.3],
    [6, front(5.5, H * 0.45, 1.5), headAt(0), 0.9],
    [22, front(3.2, H * 0.75, 0.6), headAt(0.3), 0.35],
  ]);
}
/** A player has just begun a swing. A giant that is free may step out of it, and answer. */
REACH.react = (player, t) => {
  if (!anyFound("titan")) return;                                // (no giant about: no query)
  let near; try { near = player.dimension.getEntities({ location: player.location, maxDistance: 10, families: ["bw_titan"] }); } catch { return; }
  const vd = (() => { try { return player.getViewDirection(); } catch { return { x: 0, y: 0, z: 1 }; } })();
  for (const mob of near) {
    const b = brains.get(mob.id);
    if (b?.grab === player) { struggle(mob, b, player); continue; }
    if (!b || b.grab || !canGuard(b, t)) continue;
    const r = readOf(b, player); r.swings.push(t); if (r.swings.length > 6) r.swings.shift();
    void vd;                                                    // (it no longer guesses at a swing: it answers what lands - hopBack, the guard)
  }
};
REACH.dodging = e => TITANS.has(e.typeId) && (brains.get(e.id)?.dodgeUntil ?? 0) > now();
function dodge(mob, b, away, t) {
  const dim = mob.dimension, right = { x: -away.z, z: away.x }, l = mob.location;
  const opts = [["dodge_back", away], ["dodge_right", right], ["dodge_left", { x: -right.x, z: -right.z }]];
  const room = v => { for (let k = 1; k <= b.K.slide + b.K.body; k += 1) if (!clear(dim, { x: l.x + v.x * k, y: l.y + 0.6, z: l.z + v.z * k }) || !clear(dim, { x: l.x + v.x * k, y: l.y + 2, z: l.z + v.z * k })) return false; return true; };
  const free = opts.filter(([, v]) => room(v)); if (!free.length) return;
  // (left and right are as the giant sees them: it faces the player)
  const [clip, v] = free[0];                                             // straight back, if there is room; else to its right, else its left
  const fw = fwdOf(b.yaw), rr = { x: -fw.z, z: fw.x }, sideOf = v.x * rr.x + v.z * rr.z, name = clip === "dodge_back" ? clip : sideOf > 0 ? "dodge_right" : "dodge_left";
  b.dodgeAt = t; b.dodgeUntil = t + 10; b.state = "dodge"; b.until = t + 12; b.counter = true;
  play(mob, b, name); sfx(mob, "bw.swing_heavy", 0.8, 1.3); sfx(mob, "bw.thud", 0.7, 1.1);
  ring(dim, { x: l.x, y: l.y + 0.15, z: l.z }, UP, b.K.body + 1, 0.4, b.K.tint);
  for (let i = 1; i <= 8; i++) after(i, () => {
    if (!alive(mob)) return;
    const k = b.K.slide * (i <= 4 ? 0.17 : 0.08), q = mob.location, n = { x: q.x + v.x * k, y: q.y, z: q.z + v.z * k };
    if (clear(dim, { x: n.x + v.x * b.K.body, y: n.y + 0.6, z: n.z + v.z * b.K.body })) face(mob, b, n);
    embers(dim, { x: q.x, y: q.y + 0.3, z: q.z }, b.K.tint); if (i % 2) starburst(dim, { x: q.x, y: q.y + b.K.headUp * 0.5, z: q.z }, 1.6, b.K.tint);
  });
  after(12, () => { if (alive(mob) && b.state === "dodge") { b.state = "idle"; b.next = now() + (b.counter ? 0 : 4); } });
}

// ---- being hit: stance, parts, phases -------------------------------------------------------------------------------
function collapse(mob, b, t) {
  const P = b.D.parts?.collapse_head ?? (b.K.key === "king" ? [0, 1.8, 2.6] : [0, 1.5, 6]);
  busy(mob, b, "down", 80, "collapse_a"); b.breaks++; b.grab = null;
  b.open = [{ part: "head", until: t + 80, at: place(b, mob.location, P), r: 2.6, dmg: 2.5, stance: 0 }];
  sfx(mob, "bw.thud", 1, 0.35); sfx(mob, "bw.clash", 1, 0.5);
  for (const p of playersNear(mob, 24)) shake(p, 1.2, 0.5);
  starburst(mob.dimension, place(b, mob.location, P), 5, b.K.tint);
  after(60, () => { if (alive(mob) && b.state === "down") play(mob, b, "collapse_b"); });
}
function breakPart(mob, b, o, t) {
  const dim = mob.dimension;
  starburst(dim, o.at, 5, b.K.tint); for (let i = 0; i < 6; i++) embers(dim, { x: o.at.x, y: o.at.y + i * 0.3, z: o.at.z }, b.K.tint);
  sfx(mob, "bw.clash", 1, 0.6); sfx(mob, "bw.thud", 1, 0.9);
  for (const p of playersNear(mob, 24)) shake(p, 0.9, 0.35);
  if (o.part === "scythe") { b.parts |= 1 << o.i; b.stance -= 30; }
  if (o.part === "arms") b.parts |= 16;
  if (o.part === "tail") { b.parts |= 32; b.tailCut = true; }
  setProp(mob, "bw:parts", b.parts);
  b.open = b.open.filter(q => q !== o);
  if (b.stance > 0 && b.state === "idle" && b.move && !b.move.spec.ult) { b.move = null; b.queue = []; play(mob, b, "scythe_break"); b.next = t + 20; }
}
let inner = false;
world.afterEvents.entityHurt.subscribe(ev => {
  const mob = ev.hurtEntity;
  if (inner || !mob || !TITANS.has(mob.typeId) || !alive(mob)) return;
  const b = brainOf(mob), t = now(), by = ev.damageSource?.damagingEntity, hc = health(mob), dmg = ev.damage ?? 0;
  if (!hc || dmg <= 0) return;
  b.lastHurt = t;
  const player = by?.typeId === "minecraft:player" ? by : null;
  let stanceMult = 0.7, bonus = 0;                              // legs and coil: armour and scales
  if (player) {
    // which part was it? Of the exposed ones in reach, the first in this order: planted scythe, lower arms, tail tip, hand, head
    const order = ["scythe", "arms", "tail", "hand", "head"], pl = player.location;
    const o = b.open.filter(q => q.until > t && Math.hypot(pl.x - q.at.x, pl.z - q.at.z) <= q.r + 3.4 && Math.abs(pl.y - q.at.y) < 5)
      .sort((p, q) => order.indexOf(p.part) - order.indexOf(q.part))[0];
    if (o) {
      stanceMult = o.stance; bonus = dmg * (o.dmg - 1);
      starburst(mob.dimension, o.at, 2.2, [1, 1, 0.7]); sfx(player, "bw.hit", 0.9, 0.7);
      if (o.wear) { const k = o.part + (o.i ?? ""); b.wear[k] = (b.wear[k] ?? 0) + dmg * o.dmg; if (b.wear[k] >= o.wear) breakPart(mob, b, o, t); }
    } else if (mob.typeId === SERPENT) bonus = -dmg * 0.2;
    if (b.move?.spec.ult && b.move.stage === "a") stanceMult *= 1.5;
    if (b.state !== "down") b.stance -= dmg * 0.62 * stanceMult;
    { const f = fwdOf(b.yaw), dx = player.location.x - mob.location.x, dz = player.location.z - mob.location.z, g = Math.hypot(dx, dz) || 1;
      if ((dx * f.x + dz * f.z) / g < 0.3 && g > 1.2) { b.behind = player; b.behindAt = t; } }       // (one standing inside the coil is not "behind")                // struck from the side or behind: it wheels round (think)
    const w = classify(player), big = dmg >= 13 || (w && (w.cls === "greatsword" || w.cls === "axe" || w.cls === "mace"));
    struck(mob, b, t, !!big, b.behind === player && b.behindAt === t);
    b.hits.push(t); if (b.behind !== player || t !== b.behindAt) hopBack(mob, b, player, t);       // (struck from behind it wheels instead)
  }
  if (bonus > 0) { inner = true; try { mob.applyDamage(bonus); } catch { /* gone */ } finally { inner = false; } }
  else if (bonus < 0) { try { hc.setCurrentValue(Math.min(hc.effectiveMax, hc.currentValue - bonus)); } catch { /* gone */ } }
  if (!alive(mob)) return;
  // the fight holds at half and at a quarter until its turn has been played
  const max = hc.effectiveMax, cur = hc.currentValue;
  if ((b.phase === 1 || b.phaseDue) && cur <= max * 0.6) { try { hc.setCurrentValue(max * 0.6); } catch { /* */ } b.phaseDue = true; }
  else if ((b.phase === 2 || b.ultDue) && cur <= max * 0.3) { try { hc.setCurrentValue(max * 0.3); } catch { /* */ } b.phase = 3; setProp(mob, "bw:phase", 3); b.ultDue = true; }
  if (b.stance <= 0 && b.state !== "down" && b.state !== "enter" && b.state !== "phase") { b.stance = 0; gauge(mob, b); collapse(mob, b, t); return; }
  gauge(mob, b);
});
/** A parry does not stop a giant's blade. It costs it stance - and the King, parried three times in ten seconds, loses his guard. */
STRIKE.onParry = (foe, player, w) => {
  if (!foe || !TITANS.has(foe.typeId) || !alive(foe)) return;
  const b = brainOf(foe), t = now(), big = w && (w.cls === "greatsword" || w.cls === "axe" || w.cls === "mace");
  if (b.state === "down") return;
  b.stance -= b.K.parry * (big ? 1.47 : 1); b.lastHurt = t;
  starburst(foe.dimension, place(b, foe.location, [0, 2, 2.5]), 3, b.K.tint);
  if (foe.typeId === KING) {
    b.parries = b.parries.filter(q => t - q < 200); b.parries.push(t);
    if (b.parries.length >= 3 && b.stance > 0 && !b.move?.spec.ult) { b.parries = []; busy(foe, b, "reel", 40, "parried"); b.open = [{ part: "hand", until: t + 40, at: place(b, foe.location, [0, 1.6, 1.6]), r: 2.4, dmg: 1.3, stance: 2 }]; sfx(foe, "bw.clash", 1, 0.5); }
  }
  if (b.stance <= 0) { b.stance = 0; collapse(foe, b, t); }
  gauge(foe, b);
};
/** Where a player's blow should aim: the nearest of the body's edge and whatever part lies exposed. */
REACH.fn = (e, loc) => {
  if (!TITANS.has(e.typeId)) return null;
  const b = brains.get(e.id), l = e.location, K = KIND[e.typeId], t = now();
  const dx = loc.x - l.x, dz = loc.z - l.z, d = Math.hypot(dx, dz) || 1, k = Math.min(1, K.body / d);
  let best = { x: l.x + dx * k, z: l.z + dz * k }, bd = Math.max(0, d - K.body);
  for (const o of b?.open ?? []) { if (o.until <= t) continue; const q = Math.max(0, Math.hypot(loc.x - o.at.x, loc.z - o.at.z) - o.r); if (q < bd) { bd = q; best = { x: o.at.x, z: o.at.z }; } }
  return best;
};

function phaseTurn(mob, b, t) {
  b.phaseDue = false; b.phase = 2; setProp(mob, "bw:phase", 2);
  const king = mob.typeId === KING, n = king ? 50 : 60;
  busy(mob, b, "phase", n, "phase"); effect(mob, "resistance", n + 2, 255);
  sfx(mob, "bw.thud", 1, 0.3);
  const H = b.K.headUp, side = Math.random() < 0.5 ? 1 : -1;
  closeUp(playersNear(mob, 32), n - 6, [
    [0, () => place(b, mob.location, [side * 9, 1.5, b.K.body + 8]), () => place(b, mob.location, [0, H * 0.7, 0]), 0.4],
    [8, () => place(b, mob.location, [side * 4, H * 0.6, b.K.body + 4.5]), () => place(b, mob.location, [0, H, 0.4]), (king ? 26 : 32) / 20],
    [king ? 34 : 40, () => place(b, mob.location, [side * 7, H * 0.4, b.K.body + 9]), () => place(b, mob.location, [0, H * 0.8, 0]), 0.25],
  ]);
  for (let i = 0; i < 10; i++) after(2 + i * 3, () => { if (!alive(mob)) return; const l = mob.location, f = fwdOf(i * 36); embers(mob.dimension, { x: l.x + f.x * (b.K.body + 1), y: l.y + 0.4 + i * 0.5, z: l.z + f.z * (b.K.body + 1) }, b.K.tint); });
  after(king ? 34 : 40, () => {
    if (!alive(mob)) return;
    const l = mob.location, dim = mob.dimension;
    for (let i = 0; i < 4; i++) after(1 + i * 3, () => ring(dim, { x: l.x, y: l.y + 0.2 + i * 0.4, z: l.z }, UP, 3 + i * 2.5, 0.6, i % 2 ? WHITE : b.K.tint));
    starburst(dim, { x: l.x, y: l.y + (king ? 4.6 : 6.5), z: l.z }, 9, king ? WHITE : LAVA); sfx(mob, "bw.clash", 1, 0.4);
    if (!king && b.scytheCount() <= 1 && (b.parts & 15)) { for (let i = 0; i < 4; i++) if (b.parts & (1 << i)) { b.parts &= ~(1 << i); b.wear["scythe" + i] = 15; break; } setProp(mob, "bw:parts", b.parts); }   // three or more broken: one grows back, frail
    for (const p of playersNear(mob, 9)) { const dx = p.location.x - l.x, dz = p.location.z - l.z, d = Math.hypot(dx, dz) || 1; knock(p, { x: dx / d, z: dz / d }, 1.8, 0.4); shake(p, 1.2, 0.6); }
  });
}

const tg0 = b => (alive(b.target) ? b.target.location : { x: 0, z: 0 });
// ---- the tick -------------------------------------------------------------------------------------------------------
function think(mob, t) {
  const b = brainOf(mob), hc = health(mob);
  b.scytheCount = () => (mob.typeId === SERPENT ? 4 - [0, 1, 2, 3].filter(i => b.parts & (1 << i)).length : 0);
  b.near = playersNear(mob, 26);
  if (alive(b.target)) motion(mob, b, b.target);
  // who it fights: the nearest (a change of mind never comes in the middle of a preparation)
  if (!b.move || !alive(b.target)) {
    let best = null, bd = 1e9;
    for (const p of playersNear(mob, 48)) { const d = Math.hypot(p.location.x - mob.location.x, p.location.z - mob.location.z); if (d < bd) { bd = d; best = p; } }
    b.target = best;
  }
  // nobody left: after ten seconds it goes home and is whole again
  if (!b.target) {
    b.lone++;
    if (b.lone === 200 && hc) { try { hc.resetToMaxValue(); } catch { /* */ } b.phase = 1; b.parts = 0; b.wear = {}; b.tailCut = false; b.stance = b.need = b.K.stance; b.breaks = 0; b.open = []; b.move = null; b.queue = []; b.state = "idle"; b.ultDue = b.phaseDue = false;
      setProp(mob, "bw:phase", 1); setProp(mob, "bw:parts", 0); gauge(mob, b); rest(mob); face(mob, b, b.home); }
    return;
  }
  b.lone = 0;
  // the body cannot be walked through
  for (const p of b.near) {
    const dx = p.location.x - mob.location.x, dz = p.location.z - mob.location.z, d = Math.hypot(dx, dz);
    if (d < b.K.body && p.location.y - mob.location.y < b.K.top && p !== b.grab) knock(p, d > 0.05 ? { x: dx / d, z: dz / d } : fwdOf(b.yaw), 0.35, 0);
  }
  b.open = b.open.filter(o => o.until > t);
  if (t % 4 === 0) for (const o of b.open) starburst(mob.dimension, o.at, 1.6, [1, 0.95, 0.6]);              // an exposed part glows for as long as it is exposed
  // stance comes back when it has been left alone for eight seconds
  if (b.state !== "down" && b.stance < b.need && t - b.lastHurt > 160 && t % 10 === 0) { b.stance = Math.min(b.need, b.stance + 3); gauge(mob, b); }
  if (b.phase >= 2 && t % 8 === 0) embers(mob.dimension, { x: mob.location.x, y: mob.location.y + (mob.typeId === KING ? 4.6 : 6), z: mob.location.z }, mob.typeId === KING ? WHITE : LAVA);
  if (b.state !== "idle") {
    if (t < b.until) return;
    if (b.state === "down") { b.need = b.K.stance * (1 + 0.15 * Math.min(3, b.breaks)); b.stance = b.need; gauge(mob, b); }
    const was = b.state; b.state = "idle"; b.next = t + 6; b.open = [];
    if (was === "roar" && b.pending) { const u = b.pending; b.pending = null; b.queue = []; start(mob, b, u, true); return; }
    if (was === "parry" && alive(b.riposte) && b.D.timing[b.K.key === "king" ? "kl3" : "sl3"]) {            // the riposte
      b.riposte = null; b.queue = b.phase >= 2 ? [b.K.key === "king" ? "kl1" : "sl1"] : []; start(mob, b, b.K.key === "king" ? "kl3" : "sl3", !b.queue.length, 2); return;
    }
    if (was === "prowl") { b.next = t; b.prowlEnd = t; return; }               // done measuring: the blow comes now
    if (was === "guard" && alive(b.target)) {                        // waited out: it lowers its guard with a slow thrust, held
      const tg = b.target, dd = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z), king = b.K.key === "king";
      b.queue = []; start(mob, b, dd < 8 ? (king ? "kl3+10" : "sl3+10") : (king ? "k1" : "s1x"), true); return;
    }
    b.pending = null; b.riposte = null; if (was !== "dodge" && was !== "step") rest(mob);
  }
  const g = t - (b.walkedAt ?? -99) < 3 ? (Math.hypot(tg0(b).x - mob.location.x, tg0(b).z - mob.location.z) > 12 ? 1.3 : 1) : 0;     // the legs: the game does not see a scripted walk
  if (g !== b.gait) { b.gait = g; setProp(mob, "bw:gait", g); }
  if (b.move && b.behind && t - b.behindAt < 30 && b.move.spec.light && (b.move.stage === "a" || t >= b.move.tb + b.move.act)) { b.move = null; b.queue = []; }   // a plain cut gives way: it wheels instead
  if (b.move) { runMove(mob, b, t); return; }
  if (b.phaseDue) { phaseTurn(mob, b, t); return; }
  const tg = b.target, d = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z);
  if (b.behind && alive(b.behind) && t - b.behindAt < 60 && t >= b.lockUntil) { const who = b.behind; b.behind = null; if (wheel(mob, b, who, t)) return; }
  if (t < b.next || t < b.lockUntil) { turn(mob, b, tg, b.K.turn); walk(mob, b, tg, d); return; }
  if (Math.abs(tg.location.y - mob.location.y) > 6) { turn(mob, b, tg, b.K.turn); return; }
  choose(mob, b, tg, t);
}

rescanOn("titan", ...TITANS);
/** Runs every tick from main.js. */
export function tickTitans(t) {
  const seen = foundNear("titan", t, 20, 64, { families: ["bw_titan"] });      // (looked for once a second; the ones found think every tick)
  for (const { mob } of seen.values()) {
    try { think(mob, t); } catch (err) { console.warn(`[Bladework] titan: ${err} ${err?.stack ?? ""}`); }
  }
  if (t % 400 === 0) for (const id of brains.keys()) if (!seen.has(id)) brains.delete(id);
}

// A player who died or left while a giant's camera was on gets their own camera back when they return.
world.afterEvents.playerSpawn.subscribe(ev => { const p = ev.player, st = getState(p); if (st.titanCam || st.cineUntil) { st.titanCam = 0; try { p.camera.clear(); } catch { /* unavailable */ } st.camOn = false; st.cineUntil = 0; } });

// What it leaves behind (its loot table is empty: the script drops it where it fell).
world.afterEvents.entityDie.subscribe(ev => {
  const mob = ev.deadEntity;
  if (!mob || !TITANS.has(mob.typeId)) return;
  const b = brains.get(mob.id); brains.delete(mob.id);
  let l, dim; try { l = mob.location; dim = mob.dimension; } catch { return; }
  for (const p of (() => { try { return dim.getPlayers({ location: l, maxDistance: 40 }); } catch { return []; } })()) shake(p, 1.4, 0.8);
  const give = (id, n) => { try { dim.runCommand(`loot spawn ${l.x.toFixed(1)} ${(l.y + 1).toFixed(1)} ${l.z.toFixed(1)} loot "entities/bw_titan_${id}"`); } catch { /* no command */ } void n; };
  give(mob.typeId === KING ? "king" : "serpent", 1);
  try { dim.runCommand(`xp 400 @a[x=${Math.floor(l.x)},y=${Math.floor(l.y)},z=${Math.floor(l.z)},r=48]`); } catch { /* */ }
  void b; void system;
});

/** For the offline checks (tools/sim): the wave and the brains, nothing a game needs. */
export const TITAN_TEST = { wave, brains, openingOf };
