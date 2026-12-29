// Three knights who fight as another player would (docs/rivals.md): 세리온 waits and answers, 미렐 is never where she was, 가로드 takes the blow and gives it back.
// They have a player's own chains, a player's breath (stamina: a chain, a dodge, a parry each cost some, and one who is out of it stands and pants), three skills each, and
// a pocket of potions. They keep their distance, step in and out, circle, see a blow only a moment after it begins, and remember how the one before them defends.
import { world } from "@minecraft/server";
import { CFG, RIVALS, SHADE, REACH } from "./config.js";
import { classify } from "./weapons.js";
import { CLASSES } from "./moves.js";
import { getState } from "./state.js";
import { isStunned } from "./status.js";
import { startMobMove, mobAnim, mobStrike, isFree, isStuck, stuck, slip, setDuel } from "./mobs.js";
import { qiCut } from "./qi.js";
import { qiShock } from "./qi_shock.js";
import { sign, spawn3d, yawOf } from "./spectacle.js";
import { rpgOn, sharePct } from "./rpg.js";
import "./titan.js";                                             // (first: STRIKE.onParry and REACH.parry are added to below)
import { foundNear, rescanOn, now, alive, flat, facing, rightOf, hurl, sfx, effect, health, after, starburst, streak, ring, embers, shake, knock, STRIKE } from "./util.js";

const UP = { x: 0, y: 1, z: 0 }, rnd = (a, b) => a + Math.random() * (b - a), pick = a => a[Math.floor(Math.random() * a.length)];
const sees = p => { try { const m = p.getGameMode(); return !/creative|spectator/i.test(String(m)); } catch { return true; } };
const isPlayer = e => e?.typeId === "minecraft:player";
const cosOf = deg => Math.cos(deg / 2 * Math.PI / 180);

// ---------------------------------------------------------------- their blows: a player's own, out of moves.js
/** Blow `i` of the class's chain (or "dash", "air"), as startMobMove takes it. */
function blow(cls, i, o = {}) {
  const m = typeof i === "number" ? CLASSES[cls].combo[i] : CLASSES[cls][i], h = m.hits, arc = Math.max(...h.map(x => x.arc));
  return { anim: m.anim, hits: h.map(x => x.t), mults: h.map(x => x.mult), ranges: h.map(x => x.range + (cls === "dagger" ? 0.9 : 0.3)), range: h[0].range, mult: 1, total: m.dur ?? m.total ?? 16,
    ...(arc >= 360 ? { arc: 360 } : m.thrust ? { line: 1.0 } : { cone: Math.max(0.3, cosOf(arc)) }), heavy: !!m.heavy, high: arc >= 100 && !m.heavy, lunge: m.lunge, cost: m.heavy ? 14 : 9, draw: m, step: typeof i === "number" ? i : 0, noStuck: !m.heavy, ...o };
}
const BLOWS = {
  "bw:serion": { c1: blow("sword", 0), c2: blow("sword", 1), spin: blow("sword", 2), stab: blow("sword", 3), end: blow("sword", 4), dash: blow("sword", "dash", { lunge: { t: 1, f: 2.4 } }), air: blow("sword", "air", { lunge: { t: 1, f: 1.6, up: 0.42 } }),
    breaker: { anim: "bm.break", hit: 16, total: 28, range: 4, mult: 1.6, cone: 0.6, heavy: true, unblockable: true, lunge: { t: 12, f: 0.9 }, cost: 18, qi: 14 } },
  "bw:mirelle": { c1: blow("dagger", 0), c2: blow("dagger", 1), spin: blow("dagger", 2), end: blow("dagger", 3), dash: blow("dagger", "dash", { lunge: { t: 1, f: 2.6 } }), air: blow("dagger", "air", { lunge: { t: 1, f: 1.7, up: 0.42 } }),
    breaker: { anim: "dagger.c4", hit: 12, total: 22, range: 3, mult: 1.8, cone: 0.55, heavy: true, unblockable: true, lunge: { t: 7, f: 1.1 }, cost: 16, qi: 10, pre: 10 } },
  "bw:garrod": { c1: blow("greatsword", 0), c2: blow("greatsword", 1), dash: blow("greatsword", "dash", { lunge: { t: 2, f: 2.0 } }), air: blow("greatsword", "air", { lunge: { t: 1, f: 1.4, up: 0.45 } }), end: blow("greatsword", "dash", { lunge: { t: 3, f: 1.2 } }),
    shove: { anim: "rival.shove", hit: 5, total: 14, range: 2.7, mult: 0.5, cone: 0.4, cost: 6, throws: 1.5, noStuck: true, pre: 3 },
    breaker: { anim: "frost.c3", hit: 12, total: 30, range: 4.4, mult: 1.9, cone: 0.55, heavy: true, unblockable: true, lunge: { t: 8, f: 1.0 }, cost: 20, qi: 10, pre: 8 } },
};
BLOWS[SHADE] = BLOWS["bw:mirelle"];

// Their chains. [blow, wait before it]. `w` how readily by itself; and how much more readily against one who parries, dodges, guards.
const C = (id, near, far, w, vs, rest, ...steps) => ({ id, near, far, w, vs, rest, steps });
const CHAINS = {
  "bw:serion": [
    C("two", 0, 4.2, 3, {}, 12, ["c1"], ["c2"]), C("three", 0, 4.2, 3, { dodge: 2 }, 18, ["c1"], ["c2"], ["spin"]), C("full", 0, 4, 1.5, {}, 26, ["c1"], ["c2"], ["spin"], ["stab"], ["end"]),
    C("late", 0, 4.2, 1.2, { parry: 5 }, 18, ["c1"], ["c2", 12]), C("late stab", 0, 5, 1, { parry: 4, dodge: 1 }, 20, ["c1"], ["stab", 10]), C("break", 0, 4.4, 0.4, { guard: 7 }, 20, ["breaker"]),
    C("dash", 4, 8.5, 3, {}, 14, ["dash"]), C("dash two", 4, 8.5, 2, {}, 18, ["dash"], ["c2"]), C("leap", 4, 7.5, 1.4, { guard: 1 }, 18, ["air"]), C("poke", 3, 5.4, 2, {}, 10, ["stab"])],
  "bw:mirelle": [
    C("two", 0, 3.6, 2, {}, 5, ["c1"], ["c2"]), C("three", 0, 3.6, 3, {}, 9, ["c1"], ["c2"], ["spin"]), C("all", 0, 3.4, 2, {}, 20, ["c1"], ["c2"], ["c1"], ["spin"], ["end"]),
    C("late", 0, 3.6, 1, { parry: 5 }, 12, ["c1"], ["c2"], ["c1", 11]), C("break", 0, 3.8, 0.3, { guard: 7 }, 18, ["breaker"]), C("dash", 3, 8, 4, {}, 6, ["dash"]), C("dash three", 3, 8, 3, { dodge: 1 }, 12, ["dash"], ["c1"], ["spin"]), C("leap", 3.4, 7, 1.6, {}, 9, ["air"], ["c1"])],
  "bw:garrod": [
    C("one", 0, 4.6, 2, {}, 14, ["c1"]), C("two", 0, 4.6, 3, {}, 24, ["c1"], ["c2"]), C("late", 0, 4.6, 1, { parry: 5, dodge: 3 }, 24, ["c1"], ["c2", 13]), C("shove", 0, 2.8, 2.4, { guard: 3 }, 16, ["shove"], ["c2"]),
    C("break", 0, 5, 0.6, { guard: 7 }, 26, ["breaker"]), C("dash", 4, 8, 3, {}, 20, ["dash"]), C("leap", 4, 7.5, 2, {}, 24, ["air"]), C("dash two", 4, 7.5, 1.4, {}, 26, ["dash"], ["c2"])],
};
CHAINS[SHADE] = [C("one", 0, 3.6, 2, {}, 26, ["c1"]), C("two", 0, 3.6, 2, {}, 30, ["c1"], ["c2"]), C("dash", 3, 8, 3, {}, 28, ["dash"])];

// ---------------------------------------------------------------- who they are
// gap: how far off they like to stand between bouts; bout: ticks they let pass there; seen: ticks before they see a blow coming; parry, dodge: how readily; walk, run: blocks a tick
const KINDS = {
  "bw:serion": { name: "세리온", title: "월광 기사", qi: "moon", cls: "sword", col: [0.66, 0.78, 1], dmg: 7, gap: [4.0, 5.4], bout: [16, 42], parry: 0.52, dodge: 0.22, seen: [3, 6], walk: 0.17, run: 0.29, potions: 2, stand: "onehand", regen: 0.85,
    hail: "검을 들어라. 정정당당하게 하지.", thirsty: "잠시… 숨을 고르겠다.", spilt: "…놓쳤군.", tired: "후우… 제법이군.", last: "훌륭한… 검이었다." },
  "bw:mirelle": { name: "미렐", title: "호접 기사", qi: "butterfly", cls: "dagger", col: [0.8, 0.6, 1], dmg: 5, gap: [3.4, 5.2], bout: [10, 28], parry: 0.2, dodge: 0.5, seen: [2, 5], walk: 0.21, run: 0.34, potions: 3, stand: "dagger", regen: 1.05,
    hail: "눈 깜빡이지 마, 놓치니까.", thirsty: "잠깐, 한 모금만!", spilt: "앗, 내 물약!", tired: "하아… 끈질기네!", last: "잡혔네… 재밌었어." },
  "bw:garrod": { name: "가로드", title: "화산 기사", qi: "magma", cls: "greatsword", col: [1, 0.52, 0.16], dmg: 8.5, gap: [3.9, 5.4], bout: [18, 40], parry: 0.16, dodge: 0.08, seen: [4, 8], walk: 0.14, run: 0.25, potions: 1, stand: "heavy", regen: 0.7,
    hail: "와라! 피하지 않겠다!", thirsty: "목이 타는군!", spilt: "이런, 쏟았잖아!", tired: "허억… 허억…", last: "하하… 네가 이겼다!" },
};
KINDS[SHADE] = { ...KINDS["bw:mirelle"], shade: true, potions: 0, parry: 0, dodge: 0.12, dmg: 2.5, bout: [24, 50] };

const brains = new Map();
function brainOf(mob) {
  let b = brains.get(mob.id);
  if (!b) {
    const K = KINDS[mob.typeId];
    b = { K, id: mob.typeId, mob, next: now() + 14, wind: 100, spentAt: 0, queue: null, cur: null, mode: "", side: Math.random() < 0.5 ? 1 : -1, potions: K.potions, cds: {}, habit: { parry: 0, dodge: 0, guard: 0 }, hold: 0, told: {}, lastSeen: now(), glide: null, last: "" };
    brains.set(mob.id, b);
  }
  return b;
}
const spend = (b, n) => { b.wind = Math.max(0, b.wind - n); b.spentAt = now(); };
const share = mob => { const h = health(mob); return h ? h.currentValue / Math.max(1, h.effectiveMax) : 1; };
/** A line on the screens of those near (a skill's name and what answers it; or a word). */
function tell(mob, text, ticks = 46, r = 26) {
  for (const p of near(mob.dimension, mob.location, r)) { const st = getState(p); st.notice = text; st.noticeUntil = now() + ticks; }
}
const say = (b, k) => { if (!b.K.shade) tell(b.mob, `§7${b.K.name}§r  ${b.K[k]}`, 50); };
function near(dim, at, r) { try { return dim.getPlayers({ location: at, maxDistance: r }).filter(alive); } catch { return []; } }
const toward = (a, b) => flat({ x: b.x - a.x, z: b.z - a.z }) ?? { x: 0, z: 1 };
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
const inn = (o, f, k, y = 0) => ({ x: o.x + f.x * k, y: o.y + y, z: o.z + f.z * k });
const solid = (dim, p) => { try { const c = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y), z: Math.floor(p.z) }); return !!c && !c.isAir && !c.isLiquid; } catch { return false; } };
/** The ground at p, looked for a few blocks up and down. */
function floor(dim, p) { let y = Math.floor(p.y) + 3; for (let i = 0; i < 9; i++, y--) if (solid(dim, { x: p.x, y: y - 1, z: p.z }) && !solid(dim, { x: p.x, y, z: p.z })) return { x: p.x, y, z: p.z }; return { ...p }; }

/** One of their own blows that is no move of startMobMove's: `raw` as their normal damage is counted. */
function strike(mob, e, raw, o = null) { sharePct(mob, raw); return mobStrike(mob, e, raw, "entityAttack", o); }

// ---------------------------------------------------------------- a blow of a chain
function swing(mob, target, b, name, wait, rest, extra = {}) {
  const m = { ...BLOWS[b.id][name], ...extra }, K = b.K, first = !b.chained;
  if (m.anim === "dagger.c1" && b.K.shade) m.lunge = { t: 1, f: 0.9 };
  m.pre = wait !== undefined ? wait : m.pre !== undefined ? m.pre : first ? (m.heavy ? 9 : 6) : 0;       // (inside a chain there is no more warning than a player gives: the rhythm of it is the warning)
  m.ready = `rival.${m.heavy ? "raise" : "ready"}`; m.rest = rest; m.before = raw => sharePct(mob, raw);
  const cur = startMobMove(mob, target, K.dmg, m); if (!cur) return null;
  const pre = cur.until - cur.start - m.total - rest, w = { cls: K.cls, qi: K.qi, dmg: 0 }, ok = () => !cur.cancelled && alive(mob);
  // their qi, drawn along the blade as a player's is
  const list = m.draw?.vfx?.length ? m.draw.vfx : null, c = { w, move: m.draw ?? { anim: m.anim, hits: [{ t: m.hit, side: 0 }], heavy: true }, step: m.step ?? 4, isSkill: false };
  if (list) for (const s of list) after(pre + s.t + 1, () => { if (ok()) qiCut(mob, c, s, HELP); });
  else if (m.qi) after(pre + m.qi, () => { if (ok()) qiCut(mob, c, OVER, HELP); });
  if (m.throws) after(pre + m.hit + 1, () => { if (ok() && cur.landed && alive(target)) knock(target, toward(mob.location, target.location), m.throws, 0.25); });
  const hits = m.hits ?? [m.hit]; b.lockAt = now() + pre + hits[0] - CFG.AIM_LOCK; b.lockTo = now() + pre + hits.at(-1) + 2;
  after(pre + hits[0] - 1, () => { if (ok() && isPlayer(target) && alive(target)) learn(b, target); });
  spend(b, m.cost ?? 9); b.cur = cur; b.next = cur.until; b.last = name;
  return cur;
}
const HELP = { deal() {}, near: () => [] }, OVER = { t: 0, n: [1, 0, 0], from: [0, 0.8, -0.6], c: [0.2, 1.5, 0.7], r: 3.8, s: 150 };

/** What they had up against this blow, a tick before it lands: remembered, and slowly forgotten. */
function learn(b, p) {
  const st = getState(p), t = now(), h = b.habit; for (const k in h) h[k] *= 0.86;
  if (st.guarding && t - st.guardStart < 8) h.parry += 1; else if (st.guarding) h.guard += 1; else if (t - st.dodgeAt < 10) h.dodge += 1;
}

function chain(mob, target, b, d) {
  const h = b.habit, all = CHAINS[b.id].filter(c => d >= c.near && d <= c.far && (c.steps.length < 4 || b.wind > 60) && c.id !== b.lastChain);
  if (!all.length) return false;
  const w = all.map(c => c.w + Object.entries(c.vs).reduce((s, [k, v]) => s + v * Math.min(1.4, h[k]) * 0.75, 0)); let r = Math.random() * w.reduce((a, c) => a + c, 0), i = 0; while ((r -= w[i]) > 0 && i < all.length - 1) i++;
  const c = all[i]; b.lastChain = c.id; b.queue = c.steps.slice(); b.queueRest = c.rest; b.chained = false; b.mode = ""; step(mob, target, b); return true;
}
function step(mob, target, b) {
  const [name, wait] = b.queue.shift(), last = !b.queue.length;
  swing(mob, target, b, name, wait, last ? b.queueRest : 0); b.chained = !last;
  if (last) { b.queue = null; b.after = true; }
}

// ---------------------------------------------------------------- the skills
const ready = (b, k, t) => t >= (b.cds[k] ?? 0);
/** Its name on the screen, and the first times what answers it. */
function call(b, k, name, hint, cd) {
  b.cds[k] = now() + cd; b.skillAt = now(); const n = b.told[k] = (b.told[k] ?? 0) + 1; tell(b.mob, `§l〈${name}〉§r${n <= 3 ? `  §7${hint}` : ""}`, 56);
  b.queue = null; b.mode = ""; b.chained = false;
}
/** They hold a pose for `n` ticks, committed to it (a blow does not break it unless `soft`). */
function pose(mob, b, target, anim, n, rest = 0, soft = false) {
  b.cur = startMobMove(mob, target, 0, { anim, hits: [], total: n, pre: 0, rest, heavy: !soft, noStuck: true }); b.next = now() + n + rest; b.lockAt = b.next; b.lockTo = 0; return b.cur;
}
const line3 = (dim, a, f, len, col) => { for (let k = 0.8; k < len; k += 1.6) after(1 + Math.floor(k / 2.4), () => ring(dim, inn(a, f, k, 0.12), UP, 0.55, 0.55, col)); };

// ---- 세리온
/** 초승: he sinks low, the blade behind him; then he is ten blocks on, and the cut is where he went. Aside, or a parry: and he slides on, his back to you. */
function crescent(mob, target, b) {
  call(b, "crescent", "초승", "옆으로 비키거나 튕겨 내세요", 170); spend(b, 16);
  const cur = swing(mob, target, b, "dash", 15, 22, { anim: "rival.draw", hits: [4], mults: [1.7], ranges: [6], line: 1.35, lock: 7, heavy: true, noStuck: false, total: 20, draw: null, qi: 3, lunge: { t: 1, f: 5.2 }, cost: 0 });
  mobAnim(mob, "rival.low", 20); b.big = now() + 46; sfx(mob, "bw.draw", 1, 0.6);
  after(8, () => { if (cur && !cur.cancelled && alive(mob)) line3(mob.dimension, mob.location, facing(mob), 9, b.K.col); });
  after(18, () => { if (cur && !cur.cancelled && alive(mob)) { const l = mob.location, f = facing(mob); streak(mob.dimension, inn(l, f, 4.5, 1.2), { ...f, y: 0 }, 13, b.K.col); qiShock(mob.dimension, "moon", inn(l, f, 6, 0.1), f, 1.1); sfx(mob, "bw.el_swish", 1, 1.5); } });
}
/** 반월: he stands quite still with the moon about him. Touch him, and he is behind you. Let him be, and it is he who is open. */
function halfMoon(mob, target, b) {
  call(b, "half", "반월", "지금 때리면 되갚습니다. 기다리세요", 230); const n = 32, t0 = now(), cur = pose(mob, b, target, "rival.still", n), dim = mob.dimension;
  b.counter = t0 + n; sfx(mob, "bw.draw", 1, 0.45);
  for (let i = 0; i < n; i += 5) after(i + 1, () => { if (b.counter > now() && alive(mob)) { const l = mob.location; ring(dim, { ...l, y: l.y + 0.12 }, UP, 2.7, 0.4, i % 2 ? [1, 1, 1] : b.K.col); ring(dim, { ...l, y: l.y + 1.3 }, { ...facing(mob), y: 0.2 }, 1.7, 0.35, b.K.col); } });
  after(n, () => { if (b.cur !== cur || !alive(mob) || isStunned(mob.id) || !b.counter) return; b.counter = 0; open(mob, b, 30, "기다린 값! 지금 치세요"); });
}
/** They struck the moon: he is behind them, and the cut follows. */
function returned(mob, player, b) {
  b.counter = 0; const dim = mob.dimension, l = mob.location; if (b.cur) b.cur.cancelled = true;
  starburst(dim, { ...l, y: l.y + 1.3 }, 3, b.K.col); sfx(mob, "bw.clash", 1, 1.6);
  after(1, () => {
    if (!alive(mob) || !alive(player)) return; const f = facing(player), back = floor(dim, inn(player.location, f, -2.2)); let ok = false;
    try { ok = mob.tryTeleport(back, { facingLocation: player.location, checkForBlocks: true }); } catch { /* no room */ }
    if (ok) { streak(dim, { x: (l.x + back.x) / 2, y: l.y + 1.2, z: (l.z + back.z) / 2 }, { ...toward(l, back), y: 0 }, dist(l, back) * 2, b.K.col); starburst(dim, { ...back, y: back.y + 1.2 }, 2, [1, 1, 1]); }
    b.chained = false; swing(mob, player, b, "spin", 7, 14, { mults: [0.8, 1.0], cost: 6 });
  });
}
/** 만월: up, the moon behind him, and down on the place that is marked: a cut that crosses the ground both ways. Not in the ring, and not on the lines. */
function fullMoon(mob, target, b) {
  call(b, "full", "만월", "표시된 원과 십자 줄에서 벗어나세요", 520); spend(b, 24); leap(mob, target, b, { up: 6.5, rise: 12, hang: 13, fall: 4, anim: "rival.leap", land: (g, f) => {
    const dim = mob.dimension, seen = new Set(); sign(dim, "moon", { ...g, y: g.y }, { x: 0, z: 0.001 }, true); qiShock(dim, "moon", g, f, 1.7, true); starburst(dim, { ...g, y: g.y + 0.8 }, 6, b.K.col); sfx(mob, "bw.el_shatter", 1, 0.7);
    for (const p of near(dim, g, 4)) if (dist(p.location, g) < 3.3) { seen.add(p.id); strike(mob, p, b.K.dmg * 2.1); }
    for (let k = 1; k <= 7; k++) after(k, () => { if (!alive(mob)) return; for (const d of cross(f)) { const c = inn(g, d, 2 + k * 1.25); if (k % 2) qiShock(dim, "moon", { ...c, y: c.y + 0.05 }, d, 0.55); streak(dim, { ...c, y: c.y + 0.7 }, { ...d, y: 0 }, 2.6, b.K.col); for (const p of near(dim, c, 2)) if (!seen.has(p.id) && dist(p.location, c) < 1.15 && Math.abs(p.location.y - c.y) < 1.4) { seen.add(p.id); strike(mob, p, b.K.dmg * 1.3); } } });
  }, mark: (g, f) => { ring(mob.dimension, { ...g, y: g.y + 0.12 }, UP, 3.3, 0.5, b.K.col); for (const d of cross(f)) for (let k = 3; k < 11; k += 2.4) ring(mob.dimension, inn(g, d, k, 0.12), UP, 0.6, 0.45, [1, 1, 1]); }, r: 3.3 });
}
const cross = f => { const r = rightOf(f); return [f, { x: -f.x, z: -f.z }, r, { x: -r.x, z: -r.z }]; };

/** Up over them, a moment there, and down on a place that is marked and no longer follows once they fall. */
function leap(mob, target, b, o) {
  const dim = mob.dimension, a = { ...mob.location }, n = o.rise + o.hang + o.fall; let h = o.up; for (let y = 2; y < o.up + 2; y++) if (solid(dim, { x: a.x, y: a.y + y, z: a.z })) { h = Math.max(0.5, y - 3); break; }
  const cur = pose(mob, b, target, o.anim, n + 4, 26), f0 = facing(mob); let g = floor(dim, target.location), f = f0; b.fly = now() + n + 2; sfx(mob, "bw.swing_heavy", 1, 0.6); embers(dim, { ...a, y: a.y + 0.5 }, b.K.col);
  const lock = o.rise + o.hang - 10, top = { x: a.x, y: a.y + h, z: a.z };
  for (let i = 1; i <= n; i++) after(i, () => {
    if (!alive(mob) || cur?.cancelled && i < o.rise) return;
    if (i <= lock && alive(target)) { const q = target.location, d = dist(a, q), k = Math.min(1, 14 / Math.max(1, d)); g = floor(dim, { x: a.x + (q.x - a.x) * k, y: q.y, z: a.z + (q.z - a.z) * k }); f = toward(a, g); }
    if (i % 4 === 0 && i < n - 2) o.mark(g, f);
    let p; if (i <= o.rise) { const u = 1 - (1 - i / o.rise) ** 2; p = { x: a.x + (g.x - a.x) * 0.45 * u, y: a.y + h * u, z: a.z + (g.z - a.z) * 0.45 * u }; Object.assign(top, p); }
    else if (i <= o.rise + o.hang) p = { x: top.x + (g.x - top.x) * 0.25 * (i - o.rise) / o.hang, y: top.y, z: top.z + (g.z - top.z) * 0.25 * (i - o.rise) / o.hang };
    else { const u = (i - o.rise - o.hang) / o.fall, s = { x: top.x + (g.x - top.x) * 0.25, z: top.z + (g.z - top.z) * 0.25 }; p = { x: s.x + (g.x - s.x) * u, y: top.y + (g.y - top.y) * u, z: s.z + (g.z - s.z) * u }; }
    try { mob.teleport(p, { rotation: { x: 0, y: yawOf(f) }, keepVelocity: false }); } catch { /* unloaded */ }
    if (i === n) { shakeNear(mob, 1.1); o.land(g, f); b.big = 0; }
  });
}
const shakeNear = (mob, k, s = 0.35) => { for (const p of near(mob.dimension, mob.location, 18)) shake(p, k, s); };

// ---- 미렐
/** 나비걸음: she comes apart into wings, and there is a breath of nothing before the blade is at your back. Turn round. */
function flutter(mob, target, b) {
  call(b, "flutter", "나비걸음", "바로 뒤를 돌아 막거나 구르세요", 120); spend(b, 12); const dim = mob.dimension, l = { ...mob.location };
  pose(mob, b, target, "dagger.backstep", 6); sign(dim, "butterfly", { ...l }, facing(mob), false); wings(dim, l, 8); sfx(mob, "bw.el_swish", 1, 1.7);
  after(6, () => {
    if (!alive(mob) || !alive(target) || isStunned(mob.id)) return; const f = facing(target), to = floor(dim, inn(target.location, f, -2.6)); let ok = false;
    try { ok = mob.tryTeleport(to, { facingLocation: target.location, checkForBlocks: true }); } catch { /* */ }
    wings(dim, ok ? to : l, 7); sfx(mob, "bw.draw", 1, 1.4); b.chained = false; swing(mob, target, b, "dash", 8, 16, { mults: [1.35], cost: 0 }); b.big = now() + 24;
  });
}
function wings(dim, l, n) { for (let i = 0; i < n; i++) { const a = i * 6.283 / n, p = { x: l.x + Math.cos(a) * 0.7, y: l.y + 0.5 + (i % 3) * 0.6, z: l.z + Math.sin(a) * 0.7 }; embers(dim, p, i % 2 ? [1, 0.8, 0.35] : [0.72, 0.5, 1]); } qiShock(dim, "butterfly", { ...l, y: l.y + 0.1 }, { x: 0, z: 1 }, 0.8); }
/** 분신: three of her. Butterflies rise from only one; strike that one, and the others are gone and she reels. */
function shades(mob, target, b) {
  call(b, "shades", "분신", "나비가 날아오르는 쪽이 진짜입니다", 460); spend(b, 18); const dim = mob.dimension, c = { ...target.location }, a0 = Math.random() * 6.28; pose(mob, b, target, "rival.spread", 12, 8); wings(dim, mob.location, 10); sfx(mob, "bw.el_chill", 1, 1.4);
  after(10, () => {
    if (!alive(mob) || !alive(target)) return; b.shades = [];
    for (let i = 0; i < 3; i++) {
      const p = floor(dim, { x: c.x + Math.cos(a0 + i * 2.094) * 5, y: c.y, z: c.z + Math.sin(a0 + i * 2.094) * 5 }); wings(dim, p, 5);
      if (i === 0) { try { mob.tryTeleport(p, { facingLocation: c, checkForBlocks: true }); } catch { /* */ } continue; }
      try { const e = dim.spawnEntity(SHADE, p); b.shades.push(e); const q = brainOf(e); q.owner = mob; q.next = now() + 14 + 16 * i; q.dies = now() + 220; } catch { /* no room */ }
    }
    b.shadesTo = now() + 220;
  });
}
function gone(e) { try { if (alive(e)) { wings(e.dimension, e.location, 6); e.remove(); } } catch { /* gone */ } }
function unveil(b, reel) { const s = b.shades ?? []; b.shades = null; for (const e of s) gone(e); if (reel && s.length && alive(b.mob)) open(b.mob, b, 34, "찾았다! 지금 몰아치세요"); }
/** 난무: a dozen small blades, and one that is not. Turn that last one, and she is wide open. */
function flurry(mob, target, b) {
  call(b, "flurry", "난무", "마지막 큰 찌르기를 튕겨 내세요", 210); spend(b, 26); const s = CLASSES.dagger.skill; b.chained = false;
  const cur = swing(mob, target, b, "c1", 9, 24, { anim: "dagger.skill", hits: [2, 4, 6, 8, 10, 12, 18], mults: [0.3, 0.3, 0.3, 0.3, 0.3, 0.3, 2.0], ranges: [2.9, 2.9, 2.9, 2.9, 2.9, 2.9, 4.2], range: 3, cone: 0.5, total: 24, heavy: true, noStuck: true, lunge: { t: 1, f: dist(mob.location, target.location) > 3 ? 1.5 : 0.7 }, draw: null, qi: 0, cost: 0 });
  if (!cur) return; const pre = 9 + 2; b.lockTo = now() + pre + 16; b.big = now() + pre + 26; b.bigFrom = now() + pre + 15;
  for (const [i, v] of s.vfx.entries()) after(pre + v.t, () => { if (!cur.cancelled && alive(mob)) qiCut(mob, { w: { cls: "dagger", qi: i % 2 ? "butterfly_wing" : "butterfly", dmg: 0 }, move: { anim: "dagger.f1", hits: s.hits, vfx: s.vfx }, step: 0 }, v, HELP); });
  after(pre + 13, () => { if (!cur.cancelled && alive(mob)) { const l = mob.location; starburst(mob.dimension, { ...l, y: l.y + 1.4 }, 2.6, [1, 0.8, 0.35]); sfx(mob, "bw.draw", 1, 1.6); if (alive(target) && dist(l, target.location) > 2) hurl(mob, facing(mob), 1.1, 0); } });
}

// ---- 가로드
/** 용암 파도: the sword goes into the ground, and the ground opens in a line. Beside the line, and then at him: it takes him a while to get it out. */
function lavaWave(mob, target, b) {
  const wide = share(mob) < 0.5; call(b, "wave", "용암 파도", wide ? "갈라지는 줄기 사이로 파고드세요" : "옆으로 피하고 바로 파고드세요", 190); spend(b, 18); b.chained = false; const dim = mob.dimension;
  const cur = swing(mob, target, b, "c2", 12, 30, { anim: "rival.quake", hits: [10], mults: [1.4], ranges: [3.6], cone: 0.5, total: 30, heavy: true, noStuck: true, draw: null, qi: 8, cost: 0 }); if (!cur) return; b.big = now() + 60;
  after(14 + 10, () => {
    if (cur.cancelled || !alive(mob)) return; const f = facing(mob), o = { ...mob.location }, seen = new Set(); shakeNear(mob, 0.9); sfx(mob, "bw.thud", 1, 0.5); sfx(mob, "bw.el_fireblast", 0.9, 0.7);
    for (const deg of wide ? [-28, 0, 28] : [0]) { const c = Math.cos(deg * Math.PI / 180), s = Math.sin(deg * Math.PI / 180), d = { x: f.x * c - f.z * s, z: f.x * s + f.z * c };
      for (let k = 0; k < 9; k++) { const g = floor(dim, inn(o, d, 2.4 + k * 1.35)); after(1 + k * 2, () => ring(dim, { ...g, y: g.y + 0.12 }, UP, 1.25, 0.35, b.K.col)); after(5 + k * 2, () => erupt(mob, b, g, d, seen, 1.35, 1.25, k % 2 === 0)); } }
  });
}
function erupt(mob, b, g, d, seen, r, mult, big = true) {
  if (!alive(mob)) return; const dim = mob.dimension; if (big) spawn3d(dim, "crust_burst", g, 0.62, { yaw: rnd(0, 360) }); qiShock(dim, "magma", { ...g, y: g.y + 0.05 }, d, big ? 0.7 : 0.45); embers(dim, { ...g, y: g.y + 0.8 }, b.K.col); try { dim.playSound("bw.el_flame", g, { volume: 0.7, pitch: 0.7 }); } catch { /* */ }
  for (const p of near(dim, g, r + 1)) if (!seen.has(p.id) && dist(p.location, g) < r && Math.abs(p.location.y - g.y) < 2.2) { seen.add(p.id); strike(mob, p, b.K.dmg * mult); }
}
/** 철벽 돌진: shoulder down, and nothing stops him - but a wall, or you no longer being there. */
function charge(mob, target, b) {
  call(b, "charge", "철벽 돌진", "끌어들인 뒤 옆으로! 벽에 부딪히면 크게 휘청입니다", 240); spend(b, 16); const dim = mob.dimension, cur = pose(mob, b, target, "rival.brace", 14); if (!edge(mob, toward(target.location, mob.location), 2.4)) hurl(mob, toward(target.location, mob.location), 1.6, 0.08); sfx(mob, "mob.ravager.roar", 1, 1.2); ring(dim, { ...mob.location, y: mob.location.y + 0.12 }, UP, 2.6, 0.6, b.K.col);
  effect(mob, "resistance", 50, 1); b.lockAt = now() + 14;
  after(14, () => {
    if (!alive(mob) || cur?.cancelled || !alive(target)) return; const run = pose(mob, b, target, "rival.charge", 32); let f = toward(mob.location, target.location), done = false, was = { ...mob.location }, stopped = 0; b.lockAt = now(); b.lockTo = now() + 32;
    for (let i = 1; i <= 32; i++) after(i, () => {
      if (done || !alive(mob) || run?.cancelled) return; const l = mob.location, w = toward(l, target.location), far = dist(l, target.location);
      if (far > 3 && f.x * w.x + f.z * w.z > 0) f = flat({ x: f.x * 0.9 + w.x * 0.1, z: f.z * 0.9 + w.z * 0.1 });      // (he turns, but not much)
      if (edge(mob, f, 1.8)) { done = true; if (run) run.cancelled = true; try { mob.clearVelocity(); } catch { /* */ } open(mob, b, 40, "벼랑 끝에서 휘청인다!"); return; }
      face(mob, f); drive(mob, f, 0.62); if (i % 3 === 0) { qiShock(dim, "magma", { ...l, y: l.y + 0.05 }, f, 0.35); sfx(mob, "bw.thud", 0.5, 1.1); }
      for (const p of near(dim, l, 2.2)) if (!done && dist(p.location, inn(l, f, 0.7)) < 1.5) { done = true; const hurt = strike(mob, p, b.K.dmg * 1.6); if (run) run.cancelled = true; if (hurt) { knock(p, f, 2.2, 0.5); shake(p, 1, 0.3); b.next = now() + 14; } mobAnim(mob, "rival.shove", 14); return; }
      if (i > 6 && dist(l, was) < 0.34) { if (++stopped > 2) { done = true; if (run) run.cancelled = true; shakeNear(mob, 1.4); sfx(mob, "bw.thud", 1, 0.4); starburst(dim, { ...l, y: l.y + 1.2 }, 4, b.K.col); open(mob, b, 56, "벽에 박았다! 지금!"); } } else stopped = 0; was = { ...l };
      if (i === 32) { done = true; open(mob, b, 24, null); }
    });
  });
}
/** 대지 붕괴: up, and down with all of it: the ground where he comes down, and then the ground round that. Out of the first, and into it when it has burst. */
function collapse(mob, target, b) {
  call(b, "collapse", "대지 붕괴", "안쪽이 먼저, 바깥이 나중에 터집니다", 480); spend(b, 24);
  leap(mob, target, b, { up: 5, rise: 11, hang: 10, fall: 4, anim: "rival.fall", mark: g => { ring(mob.dimension, { ...g, y: g.y + 0.12 }, UP, 3.6, 0.45, b.K.col); ring(mob.dimension, { ...g, y: g.y + 0.12 }, UP, 7.6, 0.45, [0.6, 0.2, 0.1]); }, land: (g, f) => {
    const dim = mob.dimension; spawn3d(dim, "crust_burst", g, 1.6, { yaw: rnd(0, 360) }); qiShock(dim, "magma", g, f, 1.9, true); sfx(mob, "random.explode", 1, 0.6); sfx(mob, "bw.thud", 1, 0.4);
    for (const p of near(dim, g, 5)) if (dist(p.location, g) < 3.6 && Math.abs(p.location.y - g.y) < 2.4) { if (strike(mob, p, b.K.dmg * 1.9)) knock(p, toward(g, p.location), 1.2, 0.45); }
    for (let i = 0; i < 3; i++) after(2 + i * 4, () => ring(dim, { ...g, y: g.y + 0.12 }, UP, 5.8 + (i % 2) * 1.6, 0.3, b.K.col));
    after(16, () => { if (!alive(mob)) return; shakeNear(mob, 0.8); sfx(mob, "bw.el_fireblast", 1, 0.8); for (let i = 0; i < 10; i++) { const a = i * 0.628, q = floor(dim, { x: g.x + Math.cos(a) * 5.8, y: g.y, z: g.z + Math.sin(a) * 5.8 }); if (i % 2) qiShock(dim, "magma", { ...q, y: q.y + 0.05 }, { x: Math.cos(a), z: Math.sin(a) }, 0.6); else spawn3d(dim, "crust_burst", q, 0.6, { yaw: rnd(0, 360) }); }
      for (const p of near(dim, g, 9)) { const d = dist(p.location, g); if (d >= 3.6 && d < 7.6 && p.location.y - g.y < 1.1) strike(mob, p, b.K.dmg * 1.2); } });
  } });
}

// which, and when. [name, how long since the last skill at the least, may it be done from here (d, health), the skill]
const SKILLS = {
  "bw:serion": [["full", (d, h) => h < 0.65 && d < 12, fullMoon], ["half", (d, h, b) => d < 4.6, halfMoon], ["crescent", d => d > 3.4 && d < 9.5, crescent]],
  "bw:mirelle": [["shades", (d, h) => h < 0.75 && d < 10, shades], ["flurry", d => d < 4.4, flurry], ["flutter", d => d > 2.2 && d < 12, flutter]],
  "bw:garrod": [["collapse", (d, h) => h < 0.65 && d < 11, collapse], ["charge", d => d > 3.4 && d < 12, charge], ["wave", d => d > 2.4 && d < 11, lavaWave]],
  [SHADE]: [],
};
function skill(mob, target, b, d, t) {
  if (b.wind < 34 || t - (b.skillAt ?? -999) < 90 || b.shades) return false; const h = share(mob);
  for (const [k, may, go] of SKILLS[b.id].slice().sort(() => Math.random() - 0.5)) if (ready(b, k, t) && may(d, h, b) && Math.random() < 0.55) { go(mob, target, b); return true; }
  return false;
}

// ---------------------------------------------------------------- an opening
/** They stand open for `n` ticks: out of breath, or thrown off. */
function open(mob, b, n, why, clip = "rival.tired") {
  if (!alive(mob)) return; b.queue = null; b.counter = 0; b.mode = ""; if (b.cur) b.cur.cancelled = true; stuck(mob, n); mobAnim(mob, clip, n); b.openTo = now() + n; b.next = now() + n; b.wind = Math.max(b.wind, 46);
  const l = mob.location; ring(mob.dimension, { ...l, y: l.y + 0.1 }, UP, 1.8, 0.5, [1, 0.9, 0.5]); if (why) tell(mob, `§e${why}`, 40);
}

// ---------------------------------------------------------------- what they drink
function drink(mob, target, b) {
  b.potions--; const n = 30, cur = pose(mob, b, target, "rival.drink", n, 4, true), h0 = health(mob)?.currentValue ?? 0; b.drinking = cur; say(b, "thirsty"); for (const i of [4, 10, 16, 22]) after(i, () => { if (b.drinking === cur && alive(mob)) { sfx(mob, "random.drink", 1, 1); const l = mob.location; embers(mob.dimension, { ...l, y: l.y + 2 }, [1, 0.3, 0.45]); } });
  after(n, () => {
    if (b.drinking !== cur || !alive(mob)) return; b.drinking = null; const h = health(mob); if (!h || cur?.cancelled) return;
    try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.16)); } catch { /* */ } sfx(mob, "random.levelup", 0.6, 1.6); const l = mob.location; for (let i = 0; i < 5; i++) embers(mob.dimension, { ...l, y: l.y + 0.5 + i * 0.4 }, [1, 0.4, 0.55]);
  });
}

// ---------------------------------------------------------------- their feet
/** Set going along `f` at `v` blocks a tick (on the ground: what friction takes in a tick is given back). */
function drive(mob, f, v) {
  let on = true; try { on = mob.isOnGround !== false; } catch { /* */ } if (!on) v *= 0.25;
  try { mob.applyImpulse({ x: f.x * v * 0.454, y: 0, z: f.z * v * 0.454 }); } catch { /* gone */ }
}
function face(mob, f) { try { mob.setRotation({ x: 0, y: yawOf(f) }); } catch { /* */ } }
/** A place they would not step on: nothing under it for four blocks, or something that burns. */
function bad(dim, p) { let drop = 0; for (let y = 0; y < 4; y++) { let c; try { c = dim.getBlock({ x: Math.floor(p.x), y: Math.floor(p.y) - y, z: Math.floor(p.z) }); } catch { return false; } if (!c) return false; if (/lava|fire|magma|cactus/.test(c.typeId ?? "")) return true; if (!c.isAir) break; drop++; } return drop >= 4; }

/** Whether that way, up to `far` blocks on, lies a place they would not step on. */
function edge(mob, f, far) { for (let k = 0.8; k <= far; k += 0.8) if (bad(mob.dimension, inn(mob.location, f, k, -0.2))) return true; return false; }

function walk(mob, target, b, t) {
  const l = mob.location, q = target.location, f = toward(l, q), d = dist(l, q), K = b.K, r = rightOf(f), busy = !isFree(mob) || t < b.next;
  if (t < (b.fly ?? 0)) return; if (!(t >= (b.lockAt ?? 0) && t < (b.lockTo ?? 0)) && !isStunned(mob.id) && !isStuck(mob)) face(mob, b.mode === "away" && d > 4 ? { x: -f.x, z: -f.z } : f);
  if (busy || t < (b.shovedTo ?? 0)) return;
  let w, v;
  if (b.mode === "away") { w = { x: -f.x + r.x * b.side * 0.35, z: -f.z + r.z * b.side * 0.35 }; v = K.run * 0.95; }
  else if (b.mode === "in") { w = f; v = K.run; }
  else { const [a, z] = K.gap, pull = d > z ? Math.min(1, d - z) : d < a ? -Math.min(1.8, a - d) : 0; w = { x: r.x * b.side * 0.8 + f.x * pull, z: r.z * b.side * 0.8 + f.z * pull }; v = d > z + 1.5 ? K.run : d < a - 0.9 ? K.run * 0.75 : K.walk; }
  w = flat(w) ?? f;
  if (t % 3 === 0 && bad(mob.dimension, { x: l.x + w.x * 1.3, y: l.y - 0.2, z: l.z + w.z * 1.3 })) { b.side = -b.side; b.balk = t + 6; }
  if (t < (b.balk ?? 0)) return;
  drive(mob, w, v);
  if (t % 4 === 0) { if (b.was && dist(b.was, l) < v * 1.1) { if ((b.stop = (b.stop ?? 0) + 1) >= 2) { try { mob.applyImpulse({ x: w.x * 0.05, y: 0.42, z: w.z * 0.05 }); } catch { /* */ } b.stop = 0; if (Math.random() < 0.5) b.side = -b.side; } } else b.stop = 0; b.was = { ...l }; }
}

// ---------------------------------------------------------------- their heads
function think(mob, target, b, t) {
  const l = mob.location, d = dist(l, target.location), st = isPlayer(target) ? getState(target) : null, K = b.K;
  if (b.wind < 100 && t - b.spentAt > 12) b.wind = Math.min(100, b.wind + K.regen * 2);
  if (b.shades && (t > b.shadesTo || !b.shades.some(alive))) unveil(b, false);
  if (b.shades && t % 12 === 0) for (let i = 0; i < 2; i++) embers(mob.dimension, { x: l.x + rnd(-0.4, 0.4), y: l.y + 1.8 + i * 0.5, z: l.z + rnd(-0.4, 0.4) }, [1, 0.82, 0.3]);      // (the real one)
  if (K.shade && (!alive(b.owner) || t > (b.dies ?? 0))) { gone(mob); return; }
  if (isStunned(mob.id)) { b.queue = null; b.counter = 0; return; }
  if (!b.hailed) { b.hailed = true; if (!K.shade) { say(b, "hail"); pose(mob, b, target, "rival.salute", 30); sfx(mob, "bw.draw", 1, 0.8); return; } }
  if (!isFree(mob) || t < b.next) return;
  if (b.queue?.length) {                                                    // in the middle of a chain
    if (b.cur?.cancelled || d > 6.5 || b.wind < 6) { b.queue = null; b.chained = false; b.next = t + 6; return; }
    step(mob, target, b); return;
  }
  b.chained = false;
  if (b.wind < 13 && !K.shade) { say(b, "tired"); open(mob, b, 38, null); b.wind = 58; return; }        // out of breath: here is the time to strike
  // hurt, and something left to drink: away first, then the bottle
  const h = share(mob);
  if (b.potions > 0 && h < 0.45 && t > (b.thirstAt ?? 0) && !b.shades) {
    if (b.mode !== "away") { b.mode = "away"; b.awayTo = t + 60; hop(mob, b, { x: -toward(l, target.location).x, z: -toward(l, target.location).z }, "backstep"); return; }
    if (d > 7.5 || t > b.awayTo) { b.mode = ""; b.thirstAt = t + 260; if (d > 4) drink(mob, target, b); }
    return;
  }
  if (b.mode === "away") b.mode = "";
  // after a bout: out of reach again, and round them for a little
  if (b.after) { b.after = false; b.hold = t + Math.round(rnd(...K.bout) * (h < 0.4 ? 0.65 : 1)); if (Math.random() < 0.5) b.side = -b.side; if (d < 3.2 && Math.random() < (K.cls === "greatsword" ? 0.25 : 0.6) && b.wind > 25) { hop(mob, b, { x: -toward(l, target.location).x, z: -toward(l, target.location).z }, "backstep"); return; } }
  // they have just missed, or stand in a long blow of their own: now
  const committed = st && ((st.busyUntil - t > 5 && st.cur && !st.cur.isSkill) || t < (st.stunUntil ?? 0));
  if (committed && d > 2.4 && d < 7 && b.wind > 24 && Math.random() < 0.5) { b.mode = ""; b.queue = null; swing(mob, target, b, "dash", 3, 14); b.after = true; return; }
  if (t < b.hold) return;
  if (skill(mob, target, b, d, t)) return;
  if (st?.guarding && t - st.guardHeld > 22 && d < 4.2 && Math.random() < 0.6) { swing(mob, target, b, "breaker", undefined, 22); b.after = true; return; }
  if (b.wind > 24 && chain(mob, target, b, d)) return;
  b.mode = "in"; if (b.wind <= 24) { b.mode = ""; b.hold = t + 16; }
}
/** A quick step (a dodge's own): away, or to a side. */
function hop(mob, b, dir, how, n = 8) { if (!edge(mob, dir, 2.4)) hurl(mob, dir, 1.7, 0.16); mobAnim(mob, `${b.K.stand}.${how}`, n); spend(b, 10); b.next = now() + n; sfx(mob, "bw.swing", 0.6, 1.4); }

// ---------------------------------------------------------------- what is done to them
for (const id of [...RIVALS, SHADE]) setDuel(id, {
  lock: id === SHADE ? [12, 0] : id === "bw:garrod" ? [7, 44] : [11, 30],                             // (how long a blow holds them up, and how long after that no other does)
  parryCd: id === "bw:serion" ? 24 : 44, dodgeCd: id === "bw:mirelle" ? 26 : 46,
  parry(mob, player) {
    const b = brainOf(mob), t = now(); if (b.K.shade || t < (b.openTo ?? 0) || b.wind < 14 || b.drinking) return 0; const st = getState(player);
    if (t - (st.cur?.start ?? -99) < b.K.seen[0] && Math.random() < 0.5) return 0;                       // (too quick for the eye)
    return b.K.parry * (b.wind < 35 ? 0.6 : 1) * (st.cur?.isSkill ? 0.4 : 1);
  },
  dodge(mob, player) { const b = brainOf(mob), t = now(); if (t < (b.openTo ?? 0) || b.wind < 18 || b.drinking || b.counter > t || t < (b.fly ?? 0)) return 0; return b.K.dodge * (b.wind < 40 ? 0.55 : 1); },
  wait: mob => Math.max(1, Math.round(rnd(...brainOf(mob).K.seen)) - 1),
  dodged(mob) { const b = brainOf(mob); spend(b, 13); b.next = now() + 9; b.queue = null; if (Math.random() < 0.45) b.hold = 0; },
  parried(mob, player) { const b = brainOf(mob); spend(b, 8); b.queue = null; if (!b.K.shade && Math.random() < 0.7) after(3, () => { if (alive(mob) && alive(player) && !isStunned(mob.id)) { b.chained = false; swing(mob, player, b, b.id === "bw:garrod" ? "shove" : b.id === "bw:mirelle" ? "c2" : "stab", 2, 12); b.after = true; } }); },
});
const turned = REACH.parry;
REACH.parry = (e, player, st) => {
  if (turned?.(e, player, st)) return true; const b = brains.get(e.id); if (!b || !(b.counter > now()) || isStunned(e.id)) return false;
  returned(e, player, b); return true;
};
const wasParry = STRIKE.onParry;
/** Their blow turned aside by a player: the chain is broken; one of the great blows, or a third in a short while, and they are thrown wide open. */
STRIKE.onParry = (foe, player, w) => {
  wasParry?.(foe, player, w); const b = foe && brains.get(foe.id); if (!b || !alive(foe)) return; const t = now();
  b.turned = (b.turned ?? []).filter(q => t - q < 150); b.turned.push(t); const big = t < (b.big ?? 0) && t >= (b.bigFrom ?? 0); b.bigFrom = 0;
  if (b.K.shade) { gone(foe); return; }
  if (t < (b.big ?? 0) && !big) return;                                     // (the small blades of a flurry: they go on)
  if (big || b.turned.length >= 3) { b.turned = []; b.big = 0; open(foe, b, big ? 46 : 36, big ? "큰 기술을 튕겨 냈다!" : "자세가 무너졌다!", `${b.K.stand}.stagger`); after(18, () => { if (alive(foe) && now() < b.openTo) mobAnim(foe, "rival.tired", Math.max(1, b.openTo - now())); }); return; }
  b.queue = null; b.chained = false; if (b.cur) b.cur.cancelled = true; mobAnim(foe, `${b.K.stand}.stagger`, 14); b.next = t + 15; spend(b, 6);
};
let inner = false;
world.beforeEvents?.entityHurt?.subscribe(ev => {
  const mob = ev.hurtEntity, b = mob && brains.get(mob.id); if (!b || inner) return; const by = ev.damageSource?.damagingEntity;
  if (b.counter > now() && !isStunned(mob.id)) { ev.cancel = true; if (!isPlayer(by) || classify(by)) return; const c = b.counter; after(1, () => { if (b.counter === c && alive(mob) && alive(by)) returned(mob, by, b); }); return; }      // (one with a weapon of ours is answered when the blow really lands: below)
  if (now() < (b.fly ?? 0)) ev.cancel = true;
});
world.afterEvents.entityHurt.subscribe(ev => {
  const mob = ev.hurtEntity, b = mob && brains.get(mob.id); if (!b || inner || !alive(mob) || !(ev.damage > 0)) return; const t = now(), h = health(mob), by = ev.damageSource?.damagingEntity;
  b.lastSeen = t; b.shovedTo = t + 5; const open_ = t < (b.openTo ?? 0) || isStuck(mob) || isStunned(mob.id);
  // three blows in two seconds and nothing holding them there: they will not stand for a fourth
  b.taken = (b.taken ?? []).filter(q => t - q < 44); b.taken.push(t);
  if (!open_ && !b.K.shade && isPlayer(by) && b.taken.length >= (b.id === "bw:garrod" ? 4 : 3) && b.wind > 16 && t > (b.slipAt ?? 0) && t >= (b.fly ?? 0) && !b.drinking) {
    b.taken = []; b.slipAt = t + 60; after(2, () => {
      if (!alive(mob) || !alive(by) || isStunned(mob.id)) return; slip(mob, 9); b.queue = null; b.chained = false;
      if (b.id === "bw:garrod") { b.next = 0; swing(mob, by, b, "shove", 0, 6); return; }              // (he does not step back: he shoves)
      const f = toward(by.location, mob.location), r = rightOf(f), s = Math.random() < 0.5 ? 1 : -1, side = Math.random() < 0.45; hop(mob, b, side ? { x: r.x * s, z: r.z * s } : f, side ? (s > 0 ? "step_left" : "step_right") : "backstep"); b.hold = 0;
    });
  }
  if (b.K.shade) { after(1, () => gone(mob)); return; }
  if (h && rpgOn() && ev.damage > h.effectiveMax * 0.14 && h.currentValue > 0) { try { h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + ev.damage - h.effectiveMax * 0.14)); } catch { /* */ } }      // (no duel is over in one blow, theirs or yours)
  if (b.shades && isPlayer(by)) after(1, () => unveil(b, true));
  if (b.drinking) { if (b.drinking) b.drinking.cancelled = true; b.drinking = null; say(b, "spilt"); sfx(mob, "random.glass", 1, 1.1); const l = mob.location; starburst(mob.dimension, { ...l, y: l.y + 1.6 }, 1.6, [1, 0.4, 0.5]); mobAnim(mob, `${b.K.stand}.stagger`, 18); b.next = t + 20; }
  if (b.mode === "away" && isPlayer(by)) b.awayTo = Math.max(b.awayTo ?? 0, t + 20);
});
world.afterEvents.entityDie?.subscribe(ev => {
  const e = ev.deadEntity, b = e && brains.get(e.id); if (!b) return; brains.delete(e.id); for (const s of b.shades ?? []) gone(s); if (b.K.shade) return;
  try { for (const p of near(e.dimension, e.location, 26)) { const st = getState(p); st.notice = `§7${b.K.name}§r  ${b.K.last}`; st.noticeUntil = now() + 80; } } catch { /* */ }
});

// ---------------------------------------------------------------- every tick
/** Whether their feet are their own ("duel"), or the game walks them to one who is far off, or above ("chase"). */
function feet(mob, b, how) { if (b.feet === how) return; b.feet = how; try { mob.triggerEvent("bw:" + how); } catch { /* an older pack */ } }
function preyOf(mob, r) { let best = null, bd = r; for (const p of near(mob.dimension, mob.location, r)) { if (!sees(p)) continue; const d = dist(p.location, mob.location); if (d < bd) { bd = d; best = p; } } return best; }

rescanOn("rivals", ...RIVALS, SHADE);
/** Runs every tick from main.js. */
export function tickRivals(t) {
  const seen = foundNear("rivals", t, 20, 36, { families: ["bw_rival"] }); if (!seen.size) return;
  for (const { mob } of seen.values()) {
    if (!alive(mob) || !KINDS[mob.typeId]) continue;
    try {
      const b = brainOf(mob); if (t % 5 === 0 || !alive(b.prey)) b.prey = preyOf(mob, 26); const p = b.prey;
      if (t - b.lastSeen > 240 && !b.K.shade) {                                  // (left alone for a while: whole again, and the next meeting begins with a bow)
        b.lastSeen = t; const h = health(mob); if (h && h.currentValue < h.effectiveMax) { try { h.resetToMaxValue(); } catch { /* */ } } b.potions = b.K.potions; b.hailed = false; b.habit = { parry: 0, dodge: 0, guard: 0 };
      }
      if (!p) { feet(mob, b, "chase"); b.queue = null; continue; }
      b.lastSeen = t; const d = dist(p.location, mob.location), dy = Math.abs(p.location.y - mob.location.y);
      if ((d > 13 || dy > 2.6) && isFree(mob) && t >= (b.fly ?? 0)) { feet(mob, b, "chase"); b.queue = null; continue; } if (d < 11 && dy < 2.2 || !b.feet) feet(mob, b, "duel");
      if (b.feet === "duel") walk(mob, p, b, t); if (t % 2 === 0 && b.feet === "duel") think(mob, p, b, t);
    } catch (err) { console.warn(`[Bladework] rival: ${err} ${err?.stack ?? ""}`); }
  }
  if (t % 400 === 0) for (const [id, b] of brains) if (!alive(b.mob)) brains.delete(id);
}
/** For the sims (tools/sim/p19_rivals.mjs). */
export const rivalBrain = mob => brains.get(mob.id), rivalSkills = SKILLS;
