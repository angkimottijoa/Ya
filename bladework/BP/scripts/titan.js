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
import { now, alive, sfx, effect, health, shake, after, starburst, streak, ring, embers, mark, knock, STRIKE } from "./util.js";

export const KING = "bw:thorn_king", SERPENT = "bw:coil_sovereign";
const UP = { x: 0, y: 1, z: 0 };
const WHITE = [1, 1, 1], RED = [1, 0.08, 0.08], GREEN = [0.35, 1, 0.3], COLD = [0.55, 0.85, 1], LAVA = [1, 0.5, 0.15];
const LIGHT = 10, HEAVY = 18;                     // raw damage (about 3 and 8 through plain diamond armour)

const KIND = {
  [KING]: { key: "king", name: "가시관의 폐왕", stance: 90, parry: 15, body: 1.1, top: 7, speed: 0.11, turn: 6, keep: 4.6, tint: COLD, headUp: 6.2 },
  [SERPENT]: { key: "serpent", name: "나선의 사왕", stance: 110, parry: 8, body: 3.0, top: 4, speed: 0.085, turn: 4, keep: 6.2, tint: LAVA, headUp: 9 },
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
        phaseDue: false, parries: [], wear: {}, open: [], waves: [] };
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
/** The stance, shown where the boss bar is: the name and a row of pips. The King's crown shows it too (its thorns break off). */
function gauge(mob, b) {
  const n = 8, k = Math.max(0, Math.min(n, Math.ceil(b.stance / b.need * n)));
  try { mob.nameTag = `${b.K.name}  ${"◆".repeat(k)}${"◇".repeat(n - k)}`; } catch { /* gone */ }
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

// ---- telling a blow before it comes ---------------------------------------------------------------------------------
function tell(mob, b, color, pitch) {
  const l = mob.location, dim = mob.dimension, h = b.K.key === "king" ? 5.4 : 7.5;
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
  let hit = false;
  try { hit = mobStrike(mob, p, raw, "entityAttack", { unblockable: !!o.red }); } finally { STRIKE.from = null; }
  if (raw >= HEAVY) b.safe.set(p.id, t + 12);
  if (o.heavy !== false && raw >= HEAVY) shake(p, 0.9, 0.3);
  return hit !== false;
}
/** Replays this tick's share of a move's track (two samples a tick) against everyone near. */
function sweep(mob, b, id, e, raw, o = {}) {
  const tr = b.D.tracks[id]; if (!tr) return;
  const l = mob.location, K = 0.85, end = e + (b.lastTick ? 1.01 : 0.99);       // (the last tick takes the landing sample with it)
  for (let i = 0; i < tr.length; i++) {
    const s = tr[i], n = tr[i + 1];
    if (s[0] < e - 0.01 || s[0] >= end) continue;
    if (o.only && !o.only(s)) continue;
    const a = place(b, l, s[1]), c = place(b, l, s[2]);
    for (const p of b.near) if (bodyDist(p, a, c) <= s[3] * K + 0.35) strike(mob, b, p, raw, o);
    if (!n || n[0] - s[0] > 0.51 || n[0] >= end) continue;                      // and the place halfway to the next sample: a fast blade does not skip anyone
    const a2 = place(b, l, s[1].map((v, k) => (v + n[1][k]) / 2)), c2 = place(b, l, s[2].map((v, k) => (v + n[2][k]) / 2));
    for (const p of b.near) if (bodyDist(p, a2, c2) <= s[3] * K + 0.35) strike(mob, b, p, raw, o);
  }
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

// ---- the moves ------------------------------------------------------------------------------------------------------
// tell: the colour of its flash (white: guard or parry it. red: neither. green: guarding halves it, no parry).
// a(ctx): at the first tick of the preparation (the marks). go(ctx): the moment the blow starts. tick(ctx, e): each active tick.
const sw = (raw, o) => (x, e) => sweep(x.mob, x.b, x.id, e, raw, o);
const M = {
  // ---------------- the King
  k1: { tell: WHITE, pitch: 0.7, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3.2, 5.8, -75, 75, 12), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.75 },
  k2: { tell: WHITE, pitch: 0.95, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3.2, 5.6, 70, -60, 8), WHITE, x.w / 20), tick: sw(LIGHT), swing: 0.9 },
  kturn: { tell: WHITE, pitch: 1.05, a: x => dots(x.dim, arcMarks(x.mob, x.b, 3, 5.4, 100, 260, 10), WHITE, x.w / 20), tick: sw(LIGHT), swing: 0.9 },
  k3: { tell: WHITE, pitch: 0.55, a: x => dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.6,
        land: x => { quake(x, 5, 1.0); x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, [0.6, 1.4, 3.2]), r: 1.6, dmg: 1.3, stance: 2 }); } },
  k4: { tell: WHITE, pitch: 0.85, lunge: 8, a: x => dots(x.dim, lineMarks(x.mob, x.b, 2, 14, 12), WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.8, wall: 10 },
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
  k7: { tell: WHITE, pitch: 0.45, go: x => { for (let i = 0; i < 3; i++) after(1 + i * 20, () => { const tg = x.b.target; if (alive(x.mob) && alive(tg)) spot(x.mob, x.b, { ...tg.location }, 1.5, 20, LIGHT, COLD); });
        x.b.open.push({ part: "hand", until: now() + x.act + x.r, at: place(x.b, x.mob.location, [0.4, 1.4, 2.2]), r: 1.6, dmg: 1.3, stance: 2 }); } },
  k8: { tell: RED, pitch: 0.35, ult: true, a: x => { fog(x, 8); dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), RED, x.w / 20); },
        tick: (x, e) => {
          const H = x.b.D.K8_HITS ?? [];
          H.forEach((h, i) => { if (e === Math.max(0, h - 9)) { x.b.struck.clear(); if (i < H.length - 1) dots(x.dim, lineMarks(x.mob, x.b, 2.4, 6.6, 8), RED, 0.5); else circle(x.dim, x.mob.location, 6, RED, 0.5); retarget(x, 30); } if (e === h + 1 && i < H.length - 1) quake(x, 5, 1.1); });
          sweep(x.mob, x.b, "k8", e, HEAVY, { share: e >= (H[H.length - 1] ?? 999) - 2 ? 0.3 : 0.25 });
        } },
  // ---------------- the Sovereign
  s1x: { tell: WHITE, pitch: 1.1, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4.2, 6.4, -55, 55, 8), WHITE, x.w / 20), swing: 1.1,
         tick: (x, e) => { if (e === 12) x.b.struck.clear(); sweep(x.mob, x.b, x.id, e, LIGHT); }, done: x => lowerArms(x) },
  s1: { tell: WHITE, pitch: 1.1, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4.2, 6.4, -55, 55, 8), WHITE, x.w / 20), swing: 1.1,
        tick: (x, e) => { if (e === 12 || e === 24) x.b.struck.clear(); sweep(x.mob, x.b, x.id, e, LIGHT); }, done: x => lowerArms(x) },
  s2: { tell: WHITE, pitch: 0.5, a: x => circle(x.dim, place(x.b, x.mob.location, [0, 0, 4.4]), 2.2, WHITE, x.w / 20), tick: sw(HEAVY), swing: 0.55,
        land: x => { shock(x.mob, x.b, 6, LIGHT, LAVA); const P = x.b.D.parts?.s2_hands; x.b.open.push({ part: "hand", until: now() + x.r, at: place(x.b, x.mob.location, P ?? [0, 0.8, 4.4]), r: 2, dmg: 1.2, stance: 2 }); } },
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
        done: x => { const P = x.b.D.parts?.s5_head; x.b.open.push({ part: "head", until: now() + x.r, at: place(x.b, x.mob.location, P ?? [0, 1, 6]), r: 2.2, dmg: 2, stance: 1 }); } },
  s6: { tell: RED, pitch: 0.6, a: x => dots(x.dim, arcMarks(x.mob, x.b, 4, 5.6, -30, 30, 5), RED, x.w / 20), swing: 1,
        tick: (x, e) => {
          const tr = x.b.D.tracks.s6 ?? [];
          for (const s of tr) { if (s[0] < e - 0.01 || s[0] >= e + 0.99 || x.b.grab) continue;
            const a = place(x.b, x.mob.location, s[1]), c = place(x.b, x.mob.location, s[2]);
            for (const p of x.b.near) if (!x.b.grab && bodyDist(p, a, c) <= s[3] * 0.85 + 0.35 && strike(x.mob, x.b, p, 12, { red: true })) grab(x, p);
          }
        } },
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
          });
          if (e >= x.act - 6) { if (e === x.act - 6) x.b.struck.clear(); sweep(x.mob, x.b, "s8", e, HEAVY, { share: 0.3 }); }
          if (e === x.act - 1) shock(x.mob, x.b, 6, LIGHT, LAVA);
        } },
};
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
/** The grab: held in front of the chest for 24 ticks, then thrown. No mashing; it is over when it is over. */
function grab(x, p) {
  const { mob, b } = x; b.grab = p; play(mob, b, "s6_hold"); b.move.until = now() + 24 + 26; b.move.grabbed = true;
  effect(p, "slowness", 26, 255);
  for (let i = 0; i < 12; i++) after(i * 2, () => { if (alive(mob) && alive(p)) { try { p.teleport(place(b, mob.location, b.D.S6_HELD ?? [0, 4.2, 4.2]), { keepVelocity: false }); } catch { /* left */ } } });
  after(14, () => { if (alive(mob) && alive(p)) { b.struck.delete(p.id); b.safe.delete(p.id); strike(mob, b, p, 8, { red: true }); shake(p, 0.8, 0.3); } });
  after(24, () => { b.grab = null; if (alive(mob)) play(mob, b, "s6_throw"); if (!alive(p)) return; const f = fwdOf(b.yaw); knock(p, f, 2.4, 0.5); const st = getState(p); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 20); });
}

// ---- strings --------------------------------------------------------------------------------------------------------
const S = (id, when, ...steps) => ({ id, when, steps });
const STRINGS = {
  [KING]: [
    S("cut", c => c.d < 7.5, "k1"), S("return", c => c.d < 7.5, "k1", "k2"), S("fall", c => c.d < 7.5, "k3"), S("charge", c => c.d >= 7 && c.d <= 14 && c.lane(10), "k4", "k3"),
    S("three", c => c.p >= 2 && c.d < 7.5, "k1", "k2", "k3+"), S("feint", c => c.p >= 2 && c.d >= 5 && c.d <= 13 && c.lane(10), "k6b"), S("rush", c => c.p >= 2 && c.d >= 7 && c.d <= 14 && c.lane(10), "k4", "k1"),
  ],
  [SERPENT]: [
    S("rake", c => c.d < 8 && c.front, c => (c.p >= 2 ? "s1" : "s1x")), S("rake-sweep", c => c.d < 8 && c.front, c => (c.p >= 2 ? "s1" : "s1x"), "s3"), S("slam", c => c.d < 8 && c.front, "s2"),
    S("sweep", c => c.d < 7 && !c.front, "s3"), S("rain", c => c.scythes > 0, "s4"), S("bite", c => c.d >= 6 && c.d <= 16 && c.lane(14), "s5"), S("breath", c => c.d >= 5 && c.d <= 12, "s7"),
    S("seize", c => c.p >= 2 && c.d < 8 && c.front && !c.armsGone, "s1", "s6"), S("rain-bite", c => c.p >= 2 && c.scythes > 0 && c.d >= 5 && c.lane(14), "s4", "s5"), S("sweep-slam", c => c.p >= 2 && c.d < 7.5, "s3", "s2+"),
  ],
};

function start(mob, b, step, last) {
  const delayed = step.endsWith("+"), id = delayed ? step.slice(0, -1) : step, spec = M[id], tm = b.D.timing[id];
  if (!spec || !tm) { b.next = now() + 10; return; }
  let [w, act, r] = tm;
  if (id === "s6" && b.queue.length === 0 && b.chain) w = Math.max(w, 20);          // a red blow inside a string: never quicker than a dodge comes back
  if (b.phase >= 3) r = Math.round(r * 0.85);
  const hold = delayed ? 6 + Math.floor(Math.random() * 5) : spec.hold ? spec.hold[0] + Math.floor(Math.random() * (spec.hold[1] - spec.hold[0] + 1)) : 0;
  b.move = { id, spec, stage: "a", t0: now(), w, act, r, hold, lock: delayed ? 3 : 5, last };
  b.struck.clear(); b.last = id;
  if (id === "s8") b.laneSeed = Math.floor(Math.random() * 8);
  play(mob, b, id + "_a");
  tell(mob, b, spec.tell, spec.pitch);
  if (spec.rattle) for (let i = 0; i < 4; i++) after(1 + i * 3, () => sfx(mob, "bw.clash", 0.5, 1.9));
  spec.a?.(ctx(mob, b));
}
const ctx = (mob, b) => ({ mob, b, dim: mob.dimension, id: b.move.id, w: b.move.w + b.move.hold, act: b.move.act, r: b.move.r });

function runMove(mob, b, t) {
  const m = b.move, x = ctx(mob, b);
  if (m.stage === "a") {
    const e = t - m.t0, total = m.w + m.hold;
    if (e < total - m.lock && alive(b.target)) turn(mob, b, b.target, b.K.turn);
    if (e >= total) { m.stage = "b"; m.tb = t; m.until = t + m.act + m.r; m.from = { ...mob.location }; play(mob, b, m.id + "_b"); m.spec.go?.(x); if (m.spec.swing) sfx(mob, "bw.swing_heavy", 1, m.spec.swing); }
    else return;
  }
  const e = t - m.tb;
  if (e < m.act) {
    if (m.spec.lunge) {                                   // carried forward, a step at a time, stopping at a wall
      const f = fwdOf(b.yaw), step = m.spec.lunge / m.act, l = mob.location, n = { x: l.x + f.x * step, y: l.y, z: l.z + f.z * step };
      if (clear(mob.dimension, { x: n.x + f.x * b.K.body, y: n.y + 0.5, z: n.z + f.z * b.K.body }) && clear(mob.dimension, { x: n.x, y: n.y + 1.5, z: n.z })) face(mob, b, n);
    }
    b.lastTick = e === m.act - 1;
    m.spec.tick?.(x, e);
    if (e === m.act - 1) m.spec.land?.(x);
  }
  if (e === m.act) m.spec.done?.(x);
  if (t >= m.until) {
    b.move = null;
    if (b.queue.length && !b.phaseDue && !b.ultDue) { b.chain = true; start(mob, b, b.queue.shift(), b.queue.length === 0); }
    else { b.queue = []; b.chain = false; rest(mob); b.next = t + 12 + Math.floor(Math.random() * 10); }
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
  const f = fwdOf(b.yaw), l = mob.location, dim = mob.dimension, s = b.K.speed * (dist > 12 ? 1.5 : 1);
  let n = { x: l.x + f.x * s, y: l.y, z: l.z + f.z * s };
  const lead = { x: n.x + f.x * b.K.body, y: n.y, z: n.z + f.z * b.K.body };
  if (!clear(dim, { ...lead, y: lead.y + 0.1 })) { if (clear(dim, { ...lead, y: lead.y + 1.1 }) && clear(dim, { ...lead, y: lead.y + 3 })) n.y += 1; else return; }
  else if (clear(dim, { x: n.x, y: n.y - 0.5, z: n.z }) && !clear(dim, { x: n.x, y: n.y - 1.5, z: n.z })) n.y -= 1;
  face(mob, b, n);
}

function choose(mob, b, target, t) {
  const l = mob.location, dx = target.location.x - l.x, dz = target.location.z - l.z, d = Math.hypot(dx, dz), f = fwdOf(b.yaw);
  const st = getState(target), cosA = d > 0.1 ? (dx * f.x + dz * f.z) / d : 1, king = mob.typeId === KING;
  const lane = len => { for (let i = 2; i <= len + 2; i += 1.5) if (!clear(mob.dimension, { x: l.x + f.x * i, y: l.y + 1.2, z: l.z + f.z * i })) return false; return true; };
  const c = { d, p: b.phase, front: cosA > 0.2, lane, scythes: b.scytheCount(), armsGone: !!(b.parts & 16) };
  // reads of what the player is doing come first
  b.nearSince = d < b.K.body + 1.4 ? (b.nearSince < 0 ? t : b.nearSince) : -1;
  b.farSince = d > 9 ? (b.farSince < 0 ? t : b.farSince) : -1;
  b.backSince = cosA < -0.3 && d < 8 ? (b.backSince < 0 ? t : b.backSince) : -1;
  const guardFor = st.guarding ? t - Math.max(st.guardStart, b.idleSince) : 0;
  let steps = null;
  if (b.ultDue && d < 16) { b.ultDue = false; b.ultAt = t; steps = [king ? "k8" : "s8"]; }
  else if (b.phase >= 3 && t - b.ultAt > (king ? 1200 : 1400) && d < 14) { b.ultAt = t; steps = [king ? "k8" : "s8"]; }
  else if (king) {
    if (b.nearSince > 0 && t - b.nearSince > 50) { steps = b.last === "k5" ? null : ["k5"]; if (!steps) { backstep(mob, b); return; } }
    else if (guardFor > 30 && d < 5) steps = ["k6"];
    else if (b.backSince > 0 && t - b.backSince > 60) steps = ["kturn"];
    else if (b.farSince > 0 && t - b.farSince > 100 && d <= 12 && t - (b.rangedAt ?? -999) > 200 && t - b.ultAt > 200) { steps = ["k7"]; b.rangedAt = t; }
  } else {
    if (c.scythes > 0 && t - b.lastS4 > 400 && d > 4 && d < 14) steps = ["s4"];
    else if (b.backSince > 0 && t - b.backSince > 40) steps = ["s3"];
  }
  if (!steps) {
    const list = STRINGS[mob.typeId].filter(s => s.when(c) && s.id !== b.lastString && !(b.last && s.steps[0] === b.last && b.lastTwice));
    if (!list.length) { if (alive(target)) { turn(mob, b, target, b.K.turn); walk(mob, b, target, d); } return; }
    const pick = list[Math.floor(Math.random() * list.length)];
    b.lastString = pick.id; steps = pick.steps.map(s => (typeof s === "function" ? s(c) : s));
  }
  b.lastTwice = b.last === steps[0];
  b.queue = steps.slice(1); b.chain = false; b.idleSince = t;
  start(mob, b, steps[0], steps.length === 1);
}
function backstep(mob, b) {            // the King gives ground when someone will not leave his feet
  const f = fwdOf(b.yaw), l = mob.location; b.next = now() + 16; b.last = "back";
  for (let i = 1; i <= 8; i++) after(i, () => { if (!alive(mob) || b.move) return; const n = { x: mob.location.x - f.x * 0.3, y: l.y, z: mob.location.z - f.z * 0.3 }; if (clear(mob.dimension, { x: n.x - f.x * 1.2, y: n.y + 0.5, z: n.z - f.z * 1.2 })) face(mob, b, n); });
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
  }
  if (bonus > 0) { inner = true; try { mob.applyDamage(bonus); } catch { /* gone */ } finally { inner = false; } }
  else if (bonus < 0) { try { hc.setCurrentValue(Math.min(hc.effectiveMax, hc.currentValue - bonus)); } catch { /* gone */ } }
  if (!alive(mob)) return;
  // the fight holds at half and at a quarter until its turn has been played
  const max = hc.effectiveMax, cur = hc.currentValue;
  if ((b.phase === 1 || b.phaseDue) && cur <= max * 0.5) { try { hc.setCurrentValue(max * 0.5); } catch { /* */ } b.phaseDue = true; }
  else if ((b.phase === 2 || b.ultDue) && cur <= max * 0.25) { try { hc.setCurrentValue(max * 0.25); } catch { /* */ } b.phase = 3; setProp(mob, "bw:phase", 3); b.ultDue = true; }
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
  after(king ? 34 : 40, () => {
    if (!alive(mob)) return;
    const l = mob.location, dim = mob.dimension;
    for (let i = 0; i < 4; i++) after(1 + i * 3, () => ring(dim, { x: l.x, y: l.y + 0.2 + i * 0.4, z: l.z }, UP, 3 + i * 2.5, 0.6, i % 2 ? WHITE : b.K.tint));
    starburst(dim, { x: l.x, y: l.y + (king ? 4.6 : 6.5), z: l.z }, 9, king ? WHITE : LAVA); sfx(mob, "bw.clash", 1, 0.4);
    if (!king && b.scytheCount() <= 1 && (b.parts & 15)) { for (let i = 0; i < 4; i++) if (b.parts & (1 << i)) { b.parts &= ~(1 << i); b.wear["scythe" + i] = 15; break; } setProp(mob, "bw:parts", b.parts); }   // three or more broken: one grows back, frail
    for (const p of playersNear(mob, 9)) { const dx = p.location.x - l.x, dz = p.location.z - l.z, d = Math.hypot(dx, dz) || 1; knock(p, { x: dx / d, z: dz / d }, 1.8, 0.4); shake(p, 1.2, 0.6); }
  });
}

// ---- the tick -------------------------------------------------------------------------------------------------------
function think(mob, t) {
  const b = brainOf(mob), hc = health(mob);
  b.scytheCount = () => (mob.typeId === SERPENT ? 4 - [0, 1, 2, 3].filter(i => b.parts & (1 << i)).length : 0);
  b.near = playersNear(mob, 26);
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
    b.state = "idle"; b.next = t + 10; b.open = []; rest(mob);
  }
  if (b.move) { runMove(mob, b, t); return; }
  if (b.phaseDue) { phaseTurn(mob, b, t); return; }
  const tg = b.target, d = Math.hypot(tg.location.x - mob.location.x, tg.location.z - mob.location.z);
  if (t < b.next) { turn(mob, b, tg, b.K.turn); walk(mob, b, tg, d); return; }
  if (Math.abs(tg.location.y - mob.location.y) > 6) { turn(mob, b, tg, b.K.turn); return; }
  choose(mob, b, tg, t);
}

/** Runs every tick from main.js. */
export function tickTitans(t) {
  const seen = new Set();
  for (const player of world.getAllPlayers()) {
    let near;
    try { near = player.dimension.getEntities({ location: player.location, maxDistance: 64, families: ["bw_titan"] }); } catch { continue; }
    for (const mob of near) {
      if (seen.has(mob.id) || !alive(mob)) continue;
      seen.add(mob.id);
      try { think(mob, t); } catch (err) { console.warn(`[Bladework] titan: ${err} ${err?.stack ?? ""}`); }
    }
  }
  if (t % 400 === 0) for (const id of brains.keys()) if (!seen.has(id)) brains.delete(id);
}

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
