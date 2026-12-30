// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 (Bladework 통합 · docs/arcania_overhaul.md 1장 · 4.0 · 7.2)
//   모든 보스 공통(옛 표 기술을 쓰는 보스도): 자세 → 그로기(80틱, Bladework 처형 가능) · 강타에만 멈칫(18틱, 그 뒤 70틱 + 레벨만큼 면역)
//     · 받아치기당하면 자세 피해 · 60%/30% 페이즈 · 여럿이면 받는 피해 나눔 · 시전 바 없음(섬광 + 소리로 예고)
//   v2 정의(defineBoss2)가 있는 보스: 무작위 기술 대신 「예비 → 판정 → 회수」 기술과 거리 · 페이즈별 고정 연계, 플레이어 행동 반응, 보스별 기믹
//   Bladework 와는 태그로 이야기함:
//     보스 → BW : rpg_b2(엔진이 모는 보스) · b2_strike(지금 판정 중: 이 태그 없는 근접 접촉 피해는 BW가 지움) · bw_red(막기 · 받아치기 불가)
//                · bw_green(받아치기 불가, 막으면 절반) · scriptevent bw:groggy <틱>(처형 가능)
//     BW → 보스 : bw_parried(받아쳐짐) · 맞은 타의 세기 bw_h2 / bw_h3 / bw_h4 · 플레이어의 bw_guard(막는 중)
// ═══════════════════════════════════════════════════════════════════════
import { world, system, EntityDamageCause } from "@minecraft/server";
import {
  FX, FX4, fx, teleCircle, ground, add, rotY, toward, yawOf, rand, dist2, later, valid, sound, EAST, title, shake, combatants, bossDefOf, bossAngry,
} from "./bosses.js";
import { data } from "./player.js";
import { legacy } from "./levels.js";

const SPEC = new Map();      // 보스 key → v2 정의
const ST = new Map();        // 보스 entity id → 상태
const now = () => system.currentTick;
const hpOf = (e) => { try { return e.getComponent("minecraft:health"); } catch { return null; } };
const tag = (e, t, on) => { try { if (on) e.addTag(t); else e.removeTag(t); } catch {} };
const has = (e, t) => { try { return e.hasTag(t); } catch { return false; } };
const dirOf = (yaw) => { const r = yaw * Math.PI / 180; return { x: -Math.sin(r), y: 0, z: Math.cos(r) }; };
const angDiff = (a, b) => ((a - b + 540) % 360) - 180;

// ───────── 수치 (7.2) ─────────
export const POSTURE = { dungeon: 120, world: 180, light: 4, mid: 5, heavy: 9, burst: 16, plain: 4, parryWeak: 12, parryStrong: 22, perfect: 1.6, regenDelay: 160, regen: 6, groggy: 80, getup: 14 };
/** Only a heavy blow, a skill or a counter breaks into what a boss is about to do, and not twice in a row: hitting it over and over does not hold it.
 *  A light one makes it start, no more, and only while it stands idle. */
export const LOCK = { light: 6, heavy: 18, max: 24, immune: 70 };
/** Ticks between the glint on its weapon and the blow: press the parry (or dodge) when it shines. */
export const GLINT = 8;
const REST = [14, 10, 8];
/** 표의 「최대 HP %」 → applyDamage 에 넣을 값. RPG 방어 계산(×1.1 × (1 − DR))을 거쳐 기준 방어구에서 그 % 가 됨 */
export function rawDamage(pct, lv) {
  const c = legacy(lv), hp = 100 + c * 50 + (3 + (c - 1)) * 40, def = Math.min(320, 100 + 2 * lv), dr = Math.min(0.75, def / (def + 740 + 2 * c));
  return Math.max(1, (pct / 100) * hp / (1 - dr) / 1.1);
}
/** A blow of a boss still on the old skill table: base (30 - 170 there) -> % of max health, the same at every level. Null for monsters. */
const TABLE = [[10, 26, 7], [25, 48, 8], [37, 60, 9], [59, 70, 10], [85, 83, 11.5], [120, 112, 12.5]];      // level, what the dungeon table's blows average there, what such a blow should cost
function old(c, p, base) {
  if (!c?.boss || !c.def?.grade || String(c.def.key).startsWith("mob_") || !has(c.boss, "rpg_b2")) return null;
  const lv = c.def.lv ?? 30; let pct = base * (isWorld(c.def) ? 0.21 : 0.18);
  if (String(c.def.key).startsWith("db_")) {
    let i = 1; while (i < TABLE.length - 1 && lv > TABLE[i][0]) i++;
    const [a, r0, w0] = TABLE[i - 1], [b, r1, w1] = TABLE[i], u = Math.max(0, Math.min(1, (lv - a) / (b - a)));
    pct = base / (r0 + (r1 - r0) * u) * (w0 + (w1 - w0) * u);
  }
  pct = Math.min(40, pct * (c.st?.enraged ? 1.15 : 1));
  ST.get(c.boss.id)?.pct.set(p.id, { t: now(), pct });
  return rawDamage(pct, lv);
}
// ───────── 레벨 차이 (v6.55) ─────────
/** How far a player has outgrown a boss: 0 if they have not */
const above = (p, def) => { let l = 0; try { l = data(p).lv; } catch {} return Math.max(0, l - (def?.lv ?? 30)); };
/** Its blows, by its own level: the early ones forgive, the late ones do not. */
export const ease = (lv) => 0.84 + 0.0026 * Math.min(120, lv ?? 30);
/** Its blows on them: 1.6% less for each level they stand above it, down to two fifths. */
export const softer = (diff) => Math.max(0.4, 1 - 0.016 * diff);
/** Their blows on it: 1.5% more for each, up to twice. */
export const harder = (diff) => Math.min(2, 1 + 0.015 * diff);
const isWorld = (def) => ["divine", "calamity", "legendary"].includes(def.grade) && !String(def.key).startsWith("db_");

function state(boss, def) {
  let b = ST.get(boss.id);
  if (!b) {
    const max = isWorld(def) ? POSTURE.world : POSTURE.dungeon;
    b = { id: boss.id, key: def.key, phase: 1, mode: "idle", until: 0, next: now() + 40, posture: max, postureMax: max, breaks: 0, lastHit: -999, lockFrom: -999, immuneUntil: 0,
      invulnUntil: 0, yaw: 0, dmgBy: new Map(), hitOnce: new Set(), safe: new Map(), pct: new Map(), ultCd: 0, last: null, since: {}, vars: {}, seen: now(), q: [], cur: null };
    try { b.yaw = boss.getRotation().y; } catch {}
    ST.set(boss.id, b);
    tag(boss, "rpg_b2", true);
  }
  b.seen = now();
  return b;
}
export const b2State = (boss) => ST.get(boss.id);

// ───────── 예고: 섬광 + 소리 (1.2) ─────────
const TELL = {
  white: { fx: "white", snd: ["random.anvil_land", 2.0, 0.35] },
  red: { fx: "red", snd: ["block.bell.hit", 0.5, 1.2] },
  green: { fx: "green", snd: ["random.fizz", 0.7, 0.9] },
  purple: { fx: "purple", snd: ["mob.endermen.portal", 1.4, 0.7] },
};
function flash(boss, kind, size = 2.4) {
  const T = TELL[kind]; if (!T) return;
  const l = boss.location, d = dirOf(ST.get(boss.id)?.yaw ?? 0), at = { x: l.x + d.x * 0.8, y: l.y + 2.2, z: l.z + d.z * 0.8 };
  if (T.fx === "green" || T.fx === "purple") FX.burst(boss.dimension, { ...at, y: l.y }, T.fx, size * 1.2, 8); else FX.spark(boss.dimension, at, T.fx, size, 8);
  sound(boss.dimension, l, T.snd[0], T.snd[1], T.snd[2], 40);
}
/** The glint: small, bright, with a clear ring of its own */
function glint(boss, kind) {
  const l = boss.location, d = dirOf(ST.get(boss.id)?.yaw ?? 0);
  FX.spark(boss.dimension, { x: l.x + d.x, y: l.y + 2, z: l.z + d.z }, kind === "white" ? "gold" : kind === "red" ? "red" : "white", 1.5, 6);
  sound(boss.dimension, l, "note.bell", kind === "red" ? 0.8 : 1.7, 1, 32);
}
/** 옛 표 기술(castBar 자리): 시전 바 글자 대신 섬광 하나 */
function tellOld(c, ticks, color) { try { flash(c.boss, color === "§4" ? "red" : "white", color === "§4" ? 3.4 : 2.4); } catch {} }

// ───────── 피해 ─────────
/** 한 사람을 침. 막기 · 받아치기 · 회피(Bladework)에 걸리면 false */
function strike(c, b, p, pct, o = {}) {
  if (!valid(p) || !valid(c.boss)) return false;
  const t = now();
  if ((b.safe.get(p.id) ?? 0) > t) return false;                                   // 강공격에 맞은 뒤 12틱
  const tell = o.tell ?? b.cur?.m.tell ?? "white";
  let amount = rawDamage(pct * (c.spec?.tutorial ? 0.7 : 1), c.def.lv ?? 30);
  if (tell === "green" && has(p, "bw_guard")) amount *= 0.5;
  const hp = hpOf(p), before = hp?.currentValue ?? 0;
  b.pct.set(p.id, { t, pct: pct * (c.spec?.tutorial ? 0.7 : 1) * (tell === "green" && has(p, "bw_guard") ? 0.5 : 1) });   // combat.js 가 cap() 으로 물어봄: 최대 HP 의 몇 %
  tag(c.boss, "b2_strike", true); if (tell === "red") tag(c.boss, "bw_red", true); if (tell === "green") tag(c.boss, "bw_green", true);
  let ok = false;
  try { ok = p.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: c.boss }) !== false; } catch {}
  tag(c.boss, "b2_strike", false); tag(c.boss, "bw_red", false); tag(c.boss, "bw_green", false);
  if (ok && hp) try { ok = hp.currentValue < before || !valid(p); } catch {}
  if (!ok) return false;
  if (o.strong ?? b.cur?.m.strong) b.safe.set(p.id, t + 12);
  if (o.kb) { const from = o.from ?? c.boss.location, dx = p.location.x - from.x, dz = p.location.z - from.z, l = Math.hypot(dx, dz) || 1; try { p.applyKnockback(dx / l, dz / l, o.kb, o.up ?? 0.35); } catch {} }
  for (const [id, d, amp] of o.effects ?? []) try { p.addEffect(id, d, { amplifier: amp ?? 0 }); } catch {}
  return true;
}
/** 모양 안의 사람: ["cone", r, 각] · ["circle", r] · ["ring", 안, 밖, 높이] · ["line", 길이, 폭] · ["arc", 밖, 각, 안, 높이]. 고리는 점프로 넘음 */
function inShape(p, s, at, dir) {
  const l = p.location, dx = l.x - at.x, dz = l.z - at.z, d = Math.hypot(dx, dz), dy = l.y - at.y;
  if (s[0] === "circle") return d <= s[1] && Math.abs(dy) < 4;
  if (s[0] === "cone") return Math.abs(dy) < 4 && d <= s[1] && (d < 0.8 || (dx * dir.x + dz * dir.z) / d >= Math.cos((s[2] / 2) * Math.PI / 180));
  if (s[0] === "arc") return dy < (s[4] ?? 0.9) && dy > -3 && d >= s[3] && d <= s[1] && (dx * dir.x + dz * dir.z) / d >= Math.cos((s[2] / 2) * Math.PI / 180);      // 채찍: 안쪽은 비어 있다
  if (s[0] === "ring") return d >= s[1] && d <= s[2] && dy < (s[3] ?? 0.6) && dy > -3;
  if (s[0] === "line") { const along = dx * dir.x + dz * dir.z, side = Math.abs(dx * dir.z - dz * dir.x); return Math.abs(dy) < 4 && along >= -0.5 && along <= s[1] && side <= s[2] / 2 + 0.3; }
  return false;
}
function hitShape(c, b, h, at, dir) {
  let n = 0;
  for (const p of combatants(c.dim, at, 48)) {
    const key = `${b.cur?.n}:${h.i}:${p.id}`;
    if (b.hitOnce.has(key) || !inShape(p, h.shape, at, dir)) continue;
    b.hitOnce.add(key);
    if (strike(c, b, p, h.dmg, { tell: h.tell, strong: h.strong, kb: h.kb, up: h.up, effects: h.effects, from: at })) { n++; hint(c, p, b.cur?.id); try { h.onHit?.(c, b, p); } catch {} }
  }
  return n;
}
/** 교본 보스: 그 기술에 처음 맞았을 때 한 번만 한 줄 안내 */
function hint(c, p, moveId) {
  const text = c.spec?.hints?.[moveId]; if (!text || p.typeId !== "minecraft:player") return;
  const t = `b2h_${c.def.key}_${moveId}`; if (has(p, t)) return; tag(p, t, true);
  try { p.onScreenDisplay.setActionBar(`§e${text}`); } catch {}
}

// ───────── 몸 ─────────
function setAnim(boss, s) { try { boss.setProperty("rpg:attack_state", s); } catch {} }
function lockBody(boss, on) { try { boss.triggerEvent(on ? "rpg:lock_for_attack" : "rpg:unlock_after_attack"); } catch {} }
function face(boss, b, target, maxTurn = 10) {
  if (!target) return;
  const want = yawOf(toward(boss.location, target.location)), d = angDiff(want, b.yaw);
  b.yaw += Math.max(-maxTurn, Math.min(maxTurn, d));
  try { boss.setRotation({ x: 0, y: b.yaw }); } catch {}
}
/** 서버가 몸을 옮김: 틱당 2.1블록까지, 벽 앞에서 멈춤 */
function glide(c, b, to, ticks, arc = 0, onLand, live) {      // live: 이것이 거짓이 되면 그 자리에 선다
  const boss = c.boss, from = { ...boss.location };
  let end = { ...to };
  try { const d = { x: to.x - from.x, y: 0, z: to.z - from.z }, l = Math.hypot(d.x, d.z); if (l > 0.5) { const hit = c.dim.getBlockFromRay({ x: from.x, y: from.y + 1, z: from.z }, { x: d.x / l, y: 0, z: d.z / l }, { maxDistance: l, includePassableBlocks: false }); if (hit?.block) { const k = Math.max(0, Math.hypot(hit.block.location.x + 0.5 - from.x, hit.block.location.z + 0.5 - from.z) - 1.5) / l; end = { x: from.x + d.x * k, y: to.y, z: from.z + d.z * k }; } } } catch {}
  const L = Math.hypot(end.x - from.x, end.z - from.z); ticks = Math.max(ticks, Math.ceil(L / 2.1));
  for (let i = 1; i <= ticks; i++) later(i, () => {
    if (!valid(boss) || b.mode === "groggy" || (live && !live(i, ticks))) return;
    const k = i / ticks, y = from.y + (end.y - from.y) * k + Math.sin(k * Math.PI) * arc;
    try { boss.teleport({ x: from.x + (end.x - from.x) * k, y, z: from.z + (end.z - from.z) * k }, { rotation: { x: 0, y: b.yaw } }); } catch {}
    if (i === ticks) onLand?.(end);
  });
  return { end, ticks };
}

// ───────── 기술 실행 ─────────
function startMove(c, b, id, extra = 0) {
  const m = c.spec.moves[id]; if (!m) { b.q = []; return; }
  const t = now(), teach = c.spec.tutorial ? 4 : 0;
  const wu = Math.max(2, (m.wu ?? 12) + extra + (m.chain ? 0 : teach));
  b.cur = { id, m, n: (b.n = (b.n ?? 0) + 1), t0: t, wuEnd: t + wu, done: new Set(), ctx: {} };
  b.mode = "wu"; b.hitOnce.clear();
  lockBody(c.boss, true);
  if (c.target) b.fixed = c.target;                                          // 예비 중엔 표적이 바뀌지 않음
  if (m.tell && m.tell !== "none") {      // what kind of blow it is, at once; when it falls, by the glint: always GLINT ticks before
    const late = wu > GLINT + 3 && m.tell === "white", first = wu + Math.min(...(m.hits?.length ? m.hits.map((h) => h.t ?? 0) : [0]));
    if (!late || m.strong) flash(c.boss, m.tell, m.strong ? 3.2 : 2.4);
    if (first > GLINT + 3 && m.tell !== "green") later(first - GLINT, () => { if (valid(c.boss) && b.cur?.m === m && (b.mode === "wu" || b.mode === "act")) glint(c.boss, m.tell); });
  }
  if (m.title) title(c.dim, c.boss.location, `${c.def.color}§l${m.name}`, m.tip ? `§7${m.tip}` : "", 48, 30);
  const lead = Math.min(wu, m.lead ?? 8);                                     // 몸 클립은 판정 lead 틱 전에 튼다 (지금 클립은 예비가 짧음)
  later(Math.max(1, wu - lead), () => { if (valid(c.boss) && b.cur?.m === m && b.mode !== "groggy") setAnim(c.boss, m.anim ?? "strike"); });
  try { m.onWu?.(c, b, b.cur); } catch (e) { console.warn(`[boss2] ${c.def.key}.${id} wu: ${e}`); }
}
function endMove(c, b, parried = false) {
  const m = b.cur?.m; b.cur = null; b.fixed = null;
  setAnim(c.boss, "idle"); lockBody(c.boss, false);
  const t = now();
  const lv = c.def.lv ?? 30, keen = Math.min(1, lv / 100);
  if (b.q.length && !parried) { b.mode = "idle"; b.next = t + 1 + (b.phase > 1 && (c.spec?.moves[b.q[0].m]?.tell ?? "none") !== "none" && Math.random() < 0.25 + 0.2 * keen ? 3 + Math.floor(Math.random() * 6) : 0); return; }      // (from the second phase its beat breaks: the glint, not the count, tells)
  b.q = [];
  const rest = ((c.spec?.rest ?? REST)[b.phase - 1] ?? 10) * (1 - 0.3 * keen);
  // now and then it does not stop where it used to: one more string, never two, and never after a heavy blow (that is the opening it owes)
  const on = !parried && !b.pressed && !m?.strong && !c.spec?.tutorial && !b.pending && t - (b.restAt ?? t) < 80 && Math.random() < [0, 0.18, 0.3][b.phase - 1] + 0.15 * keen;
  b.pressed = on; if (!on) b.restAt = t; b.mode = "idle"; b.next = t + (on ? 2 : Math.round(rest) + (c.spec?.tutorial ? 4 : 0) + (parried ? 16 : 0));
  try { m?.onEnd?.(c, b); } catch {}
}
function tickMove(c, b) {
  const cur = b.cur, m = cur.m, t = now(), boss = c.boss, target = b.fixed && valid(b.fixed) ? b.fixed : c.target;
  if (b.mode === "wu") {
    const lockAt = m.feint ? 3 : 5;
    if (t < cur.wuEnd - lockAt && !m.noTurn) face(boss, b, target, 10 * (c.spec.turn ?? 1));
    if (t < cur.wuEnd) return;
    // 헛공격 금지: 근접인데 표적이 몸 반경 + 5.5 밖이면 버리고 쫓아감
    if (m.melee && target && dist2(target.location, boss.location) > (c.spec.radius ?? 1.2) + 5.5) { b.q = []; endMove(c, b); return; }
    b.mode = "act"; cur.act0 = t; cur.dir = dirOf(b.yaw); cur.at = { ...boss.location };
    if (cur.id === "U") { b.ultSeen = true; b.ultCd = t + 600; }
    try { m.onAct?.(c, b, cur); } catch (e) { console.warn(`[boss2] ${c.def.key}.${cur.id} act: ${e}`); }
  }
  if (b.mode === "act") {
    const k = t - cur.act0; let last = 0;
    (m.hits ?? []).forEach((h, i) => {
      const at0 = h.t ?? 0, len = h.len ?? 1; last = Math.max(last, at0 + len);
      if (k < at0 || k >= at0 + len) return;
      h.i = i;
      const at = h.at === "ctx" ? cur.ctx.at ?? cur.at : h.follow ? boss.location : cur.at, d0 = h.aim ? dirOf(b.yaw) : cur.dir, dir = h.turn ? dirOf(yawOf(d0) + h.turn) : d0;      // turn: 정면에서 그만큼 오른쪽으로 튼 판정
      let shape = h.shape;
      if (h.grow) { const g = k - at0; shape = [h.shape[0], h.shape[1] + h.grow * g, h.shape[2] + h.grow * g, h.shape[3]]; }
      if (!cur.done.has(i)) { cur.done.add(i); try { h.fx?.(c, at, dir, b); } catch {} }
      hitShape(c, b, { ...h, shape }, at, dir);
    });
    if (k >= Math.max(last, m.act ?? 0)) { b.mode = "rec"; b.until = t + (b.q.length ? m.link ?? Math.max(4, (m.rec ?? 12) >> 1) : Math.max(m.strong ? 18 : 10, m.rec ?? 12)); try { m.onRec?.(c, b, cur); } catch {} }
    return;
  }
  if (b.mode === "rec" && t >= b.until) endMove(c, b);
}

// ───────── 연계 고르기 ─────────
function pickCombo(c, b) {
  const sp = c.spec, t = now(), target = c.target, d = target ? dist2(target.location, c.boss.location) : 99;
  // 플레이어 행동 반응 (각 절 6번)
  const R = sp.reactions ?? {}, s = b.since;
  const behind = target ? angDiff(yawOf(toward(c.boss.location, target.location)), b.yaw) : 0;
  const mark = (k, on) => { if (on) s[k] ??= t; else delete s[k]; return on ? t - s[k] : 0; };
  const guardT = mark("guard", !!target && has(target, "bw_guard")), behindT = mark("behind", Math.abs(behind) > 120 && d < 5), farT = mark("far", d > 9), fleeT = mark("flee", d > 16);
  for (const [k, v, need] of [["guard", guardT, 30], ["behind", behindT, 40], ["flee", fleeT, 1], ["far", farT, 100]]) {
    const r = R[k]; if (!r || v < (r.after ?? need) || (b.rcd?.[k] ?? 0) > t) continue;
    (b.rcd ??= {})[k] = t + (r.cd ?? 100); delete s[k];
    return typeof r.seq === "function" ? r.seq(c, b) : r.seq;
  }
  const list = (sp.combos[b.phase] ?? sp.combos[1]).filter((x) => d >= (x.min ?? 0) && d <= (x.max ?? 99) && (!x.when || x.when(c, b)));
  if (!list.length) return null;
  let pool = list.filter((x) => x !== b.lastCombo); if (!pool.length) pool = list;
  let r = Math.random() * pool.reduce((a, x) => a + (x.w ?? 1), 0), pick = pool[pool.length - 1];
  for (const x of pool) { r -= x.w ?? 1; if (r <= 0) { pick = x; break; } }
  b.lastCombo = pick;
  return typeof pick.seq === "function" ? pick.seq(c, b) : pick.seq;
}

// ───────── 자세 · 그로기 · 멈칫 · 페이즈 ─────────
function posture(c, b, amount) {
  const t = now();
  if (b.mode === "groggy" || b.mode === "phase" || t < b.invulnUntil) return;
  if (b.cur?.m.heal && b.mode === "wu") amount *= 2;                             // 끊을 수 있는 회복: 예비 중 자세 피해 ×2
  b.posture -= amount; b.lastHit = t;
  if (b.posture <= 0) groggy(c, b);
}
function groggy(c, b) {
  const boss = c.boss, t = now();
  b.posture = 0; b.mode = "groggy"; b.until = t + POSTURE.groggy; b.q = []; b.pending ||= 0;
  if (c.st) c.st.castId = (c.st.castId ?? 0) + 1;
  const cur = b.cur; b.cur = null; b.fixed = null;
  try { cur?.m.onBreak?.(c, b); c.spec?.onGroggy?.(c, b); } catch {}
  try { boss.setProperty("rpg:attack_state", c.spec?.downAnim ?? "idle"); } catch {}      // (무너진 자세 클립이 있는 보스)
  lockBody(boss, true);
  sound(c.dim, boss.location, "random.anvil_land", 0.6, 1.4); shake(c.dim, boss.location, 0.5, 0.5);
  title(c.dim, boss.location, "", "§e§l자세 붕괴! §r§f지금 몰아치세요", 48, 30);
  if (!c.spec?.ownFx) FX4.dust(c.dim, boss.location, "brown", 7);
  for (let k = 0; k < POSTURE.groggy; k += 20) later(k, () => valid(boss) && b.mode === "groggy" && FX.orb(c.dim, { ...boss.location, y: boss.location.y + (c.spec?.height ?? 3.2) }, "pearl", 1.2, 20));
  try { boss.runCommand(`scriptevent bw:groggy ${POSTURE.groggy}`); } catch {}       // Bladework: 처형 가능
}
function flinch(c, b, heavy, fromBehind) {
  const t = now();
  if (!heavy && (b.cur || b.q.length)) return;                                     // 가벼운 타는 하려던 것을 끊지 못한다
  if (t < b.immuneUntil || b.mode === "groggy" || b.mode === "phase" || b.mode === "act") return;
  if (b.mode === "wu" && (b.cur?.m.strong || b.cur?.m.armor)) return;
  if (!SPEC.has(c.def.key)) { try { if ((c.boss.getProperty("rpg:attack_state") ?? "idle") !== "idle") return; } catch {} }   // 옛 표 보스: 기술 중엔 끊기지 않음              // 강공격 · 필살 예비는 끊기지 않음
  if (b.mode === "flinch" && fromBehind) return;                                 // 뒤에서 맞은 타는 잠금을 늘리지 않음
  if (b.mode !== "flinch") b.lockFrom = t;
  if (b.cur) { b.cur = null; b.fixed = null; b.q = []; try { c.boss.setProperty("rpg:attack_state", "idle"); } catch {} }
  const cap = b.lockFrom + LOCK.max;                                               // 이어 맞아도 24틱까지, 그 뒤 한동안 멈칫 없음
  b.until = Math.min(cap, Math.max(b.mode === "flinch" ? b.until : 0, t + (heavy ? LOCK.heavy : LOCK.light)));
  b.immuneUntil = Math.max(b.immuneUntil, heavy ? b.until + LOCK.immune + Math.min(60, (c.def.lv ?? 30) >> 1) : b.until + 30);
  b.mode = "flinch";
  lockBody(c.boss, true);
}
function phaseTurn(c, b, to) {
  const boss = c.boss, t = now();
  const len = c.spec.phaseLen?.[to] ?? 40;                                        // 자기 변신 장면이 있는 보스는 그 길이만큼
  b.phase = to; b.mode = "phase"; b.until = t + len; b.invulnUntil = t + len; b.q = []; b.cur = null; b.pending = 0;
  lockBody(boss, true);
  try { boss.setProperty("rpg:phase", Math.min((c.spec.forms ?? 2) - 1, to - 1)); } catch {}
  try { boss.setProperty("rpg:attack_state", c.spec.phaseAnim?.[to] ?? "enrage"); } catch {}
  const line = to === 2 ? c.def.lines?.enrage : c.def.lines?.ult;
  title(c.dim, boss.location, to === 2 ? "§c§l— 2 페이즈 —" : "§4§l— 3 페이즈 —", line ? `${c.def.color}${c.def.name} §f「${line}」` : `${c.def.color}${c.def.name}`, 64, 40);
  if (!c.spec.ownFx) FX.wave(c.dim, boss.location, 10, "red", 14); shake(c.dim, boss.location, 0.7, 0.8, 48); sound(c.dim, boss.location, "mob.enderdragon.growl", 0.7, 1.6, 64);
  try { c.spec.onPhase?.(c, b, to); } catch (e) { console.warn(`[boss2] ${c.def.key} phase: ${e}`); }
  if (to === 3 && c.spec.moves.U) b.q = [{ m: "U" }];
}

// ───────── 틱 ─────────
let sky = null; export const setSky = (fn) => { sky = fn; };
/** bosses.js 엔진 고리(2틱)에서 화난 보스마다 부름. v2 보스면 true (옛 기술 고르기를 건너뜀). 옛 보스는 그로기 · 멈칫 동안만 true */
function tick(c) {
  const b = state(c.boss, c.def), t = now();
  b.target = c.target; b.def = c.def; b.live = t; b.old = c;
  if (SPEC.has(c.def.key)) {
    if (b.phase > 1 && b.mode === "idle" && !b.pending) { const h = hpOf(c.boss); if (h && h.currentValue >= h.effectiveMax * 0.98) { b.phase = 1; b.ultSeen = false; b.posture = b.postureMax; b.vars = {}; try { c.boss.setProperty("rpg:phase", 0); } catch {} } }      // 진정하고 다 나은 보스는 처음 모습부터
    return true;
  }
  // 옛 표 보스(하늘의 넷): 공통 규칙 + 내려앉기(boss2_sky.js)
  common(c, b);
  if (sky?.(c, b)) return true;
  if (b.mode === "groggy" || b.mode === "flinch") {
    if (t >= b.until) { if (b.mode === "groggy") recover(c, b); b.mode = "idle"; lockBody(c.boss, false); c.st.next = Math.max(c.st.next, t + 10); }
    else { c.st.next = Math.max(c.st.next, b.until + 6); return true; }
  }
  return false;
}
function recover(c, b) { b.breaks = Math.min(3, b.breaks + 1); b.postureMax = (isWorld(c.def) ? POSTURE.world : POSTURE.dungeon) * (1 + 0.15 * b.breaks); b.posture = b.postureMax; }
function common(c, b) {
  const t = now(), boss = c.boss;
  if (has(boss, "bw_parried")) {                                                   // Bladework 가 받아쳤다
    tag(boss, "bw_parried", false);
    const strong = !!b.cur?.m.strong;
    let own = false; try { own = c.spec?.onParry?.(c, b) === true; } catch {}        // true: 그 보스가 알아서 다 했다
    const perfect = has(boss, "bw_perfect"); tag(boss, "bw_perfect", false);
    if (!own) posture(c, b, (strong ? POSTURE.parryStrong : POSTURE.parryWeak) * (perfect ? POSTURE.perfect : 1));
    if (own) {} else if (b.mode !== "groggy" && b.cur && !strong && b.cur.m.tell === "white") { FX.spark(c.dim, { ...boss.location, y: boss.location.y + 2 }, "gold", 2, 8); endMove(c, b, true); }
    else if (b.mode !== "groggy" && !SPEC.has(c.def.key)) c.st.next = Math.max(c.st.next, t + 16);
  }
  if (b.posture < b.postureMax && t - b.lastHit > POSTURE.regenDelay && t % 10 === 0) b.posture = Math.min(b.postureMax, b.posture + POSTURE.regen / 2);
  for (const [id, v] of b.dmgBy) if (t - v.t > 200) b.dmgBy.delete(id);
  // 자세 게이지: 이름표 끝에 6칸 (가득이면 숨김, 그로기면 「무너짐」)
  if (t % 4 === 0) {
    const seg = b.mode === "groggy" ? -1 : Math.ceil(6 * Math.max(0, b.posture) / b.postureMax);
    if (seg !== b.seg) {
      try {
        b.name0 ??= String(boss.nameTag ?? "").split(" §8‖")[0];
        boss.nameTag = b.name0 + (seg < 0 ? " §8‖ §e§l무너짐" : seg >= 6 ? "" : ` §8‖ §e${"▰".repeat(seg)}§8${"▱".repeat(6 - seg)}`);
        b.seg = seg;
      } catch {}
    }
  }
}
function brain(boss, b) {
  const def = b.def, spec = SPEC.get(def.key), t = now();
  // 표적: 최근 10초 피해량 (예비 중엔 그대로)
  let target = b.target;
  { let best = 0; for (const [id, v] of b.dmgBy) if (v.d > best) { try { const e = world.getEntity(id); if (valid(e) && dist2(e.location, boss.location) < 40) { best = v.d; target = e; } } catch {} } }
  const c = { boss, def, spec, target, dim: boss.dimension, b };
  common(c, b);
  try { spec.tick?.(c, b); } catch (e) { console.warn(`[boss2] ${def.key} tick: ${e}`); }
  if (b.mode === "groggy") { if (t >= b.until) { recover(c, b); b.mode = "idle"; b.next = t + POSTURE.getup; setAnim(boss, "idle"); lockBody(boss, false); } return; }
  if (b.mode === "flinch") { if (t >= b.until) { b.mode = "idle"; b.next = t + 4; lockBody(boss, false); } return; }
  if (b.mode === "phase") { if (t >= b.until) { b.mode = "idle"; b.next = t + 6; setAnim(boss, "idle"); lockBody(boss, false); } return; }
  if (b.cur) { tickMove(c, b); return; }
  // 쉬는 중: 페이즈 경계에서 멈췄으면 전환
  if (b.pending) { phaseTurn(c, b, b.pending); return; }
  if (!target) return;
  face(boss, b, target, 14 * (spec.turn ?? 1));
  if (t < b.next) return;
  if (!b.q.length) {
    if (b.phase === 3 && spec.moves.U && t >= b.ultCd) b.q = [{ m: "U" }];
    else { const seq = pickCombo(c, b); if (!seq) { lockBody(boss, false); return; } b.q = seq.map((x) => (typeof x === "string" ? { m: x } : { ...x })); }
  }
  const step = b.q.shift();
  if (step.m === "U") { b.ultCd = t + (spec.moves.U.wu ?? 40) + 8;          // (쿨은 판정이 시작돼야 돈다: 예비 중 무너지면 다시 씀)
    tag(boss, "b2_ult", true); later((spec.moves.U.wu ?? 40) + (spec.moves.U.act ?? 80) + 20, () => tag(boss, "b2_ult", false)); }
  startMove(c, b, step.m, step.d ?? 0);
}
system.runInterval(() => {
  const t = now();
  for (const [id, b] of ST) {
    if (t - b.seen > 600) { ST.delete(id); continue; }
    if (t - (b.live ?? -99) > 4 || !SPEC.has(b.key)) continue;
    let boss; try { boss = world.getEntity(id); } catch {}
    if (!valid(boss)) { ST.delete(id); continue; }
    try { brain(boss, b); } catch (e) { console.warn(`[boss2] ${b.key}: ${e}`); }
  }
}, 1);

/** 보스가 맞았을 때 (bosses.js entityHurt 가 부름): 자세 · 멈칫 · 페이즈 경계 · 여럿 나눔 */
function hurt(c, source, damage) {
  const boss = c.boss, b = state(boss, c.def), t = now(), by = source?.damagingEntity, hc = hpOf(boss);
  if (!hc || source?.cause === EntityDamageCause.none) return;
  const max = hc.effectiveMax;
  const giveBack = (x) => { try { if (hc.currentValue > 0) hc.setCurrentValue(Math.min(max, hc.currentValue + x)); } catch {} };
  if (t < b.invulnUntil) { giveBack(damage); return; }
  if (by?.typeId === "minecraft:player") {
    const more = damage * (harder(above(by, c.def)) - 1);      // (never the last blow itself: that is always one of theirs)
    if (more > 0 && hc.currentValue > 1) { try { hc.setCurrentValue(Math.max(1, hc.currentValue - more)); damage += more; } catch {} }
    const v = b.dmgBy.get(by.id) ?? { d: 0, t }; v.d = (t - v.t > 200 ? 0 : v.d) + damage; v.t = t; b.dmgBy.set(by.id, v);
    const n = Math.min(4, Math.max(1, b.dmgBy.size)); b.party = Math.max(b.party ?? 1, n);          // 오르기만 한다
    if (b.party > 1) giveBack(damage * (1 - 1 / (1 + 0.6 * (b.party - 1))));
    const lvl = has(boss, "bw_h4") ? 4 : has(boss, "bw_h3") ? 3 : has(boss, "bw_h2") ? 2 : has(boss, "bw_hit") ? 1 : 0;
    const spec = SPEC.get(c.def.key);
    let mul = 1; try { mul = spec?.onHurt?.({ ...c, spec, b }, b, by, damage, lvl) ?? 1; } catch (e) { console.warn(`[boss2] ${c.def.key} hurt: ${e}`); }
    if (b.land && t >= b.land.down) mul *= 1.5;                                    // 땅에 내려앉은 동안
    posture(c, b, [POSTURE.plain, POSTURE.light, POSTURE.mid, POSTURE.heavy, POSTURE.burst][lvl] * mul);
    const behind = Math.abs(angDiff(yawOf(toward(boss.location, by.location)), b.yaw)) > 120;
    if (b.mode !== "groggy") flinch(c, b, lvl >= 3, behind);
  }
  // 페이즈 경계에서 체력이 멈춘다 → 하던 기술이 끝나면 전환
  const cur = hc.currentValue, edge = b.phase === 1 ? 0.6 : b.phase === 2 ? 0.3 : 0;
  if (SPEC.has(c.def.key) && edge && cur > 0 && cur <= max * edge) { try { hc.setCurrentValue(max * edge); } catch {} b.pending = b.phase + 1; }
}

/** 보스가 플레이어에게 주는 최종 피해 상한 (combat.js 가 부름): 한 타 45% · 궁극기 한 번에 80% */
function cap(boss, p, want, maxHp) {
  let share = null; try { share = boss.getTags().find((x) => x.startsWith("b2_pct_")); } catch {}
  if (share) return Math.min(maxHp * 0.45, maxHp * (parseInt(share.slice(7)) || 1) / 100);     // Bladework 의 거인: 최대 HP 의 그 % 그대로
  if (!has(boss, "rpg_b2")) return want;
  const b = ST.get(boss.id), t = now();
  const ex = b?.pct.get(p.id);
  if (ex && t - ex.t <= 1) {                                                       // v2 기술: 표의 「최대 HP %」 그대로. 방어구는 기준(100 + 2·Lv)보다 좋으면 덜, 나쁘면 더 (±30%)
    b.pct.delete(p.id);
    let gear = 1; try { const d = globalThis.__rpgDef?.of(p)?.total ?? 0, ref = Math.min(320, 100 + 2 * (b.def?.lv ?? 30)); gear = 1.3 - 0.3 * Math.min(2, d / ref); } catch {}
    want = maxHp * ex.pct / 100 * gear * ease(b.def?.lv) * softer(above(p, b.def));
  }
  let out = Math.min(want, maxHp * 0.45);
  if (b && has(boss, "b2_ult")) { const k = `u:${p.id}`, v = b.vars[k] && t - b.vars[k].t < 400 ? b.vars[k] : { d: 0, t }; out = Math.max(0, Math.min(out, maxHp * 0.8 - v.d)); v.d += out; b.vars[k] = v; }
  return out;
}

export function defineBoss2(key, spec) { SPEC.set(key, spec); }
export const b2Specs = () => SPEC;
export { hint, state as b2Init, strike, hitShape, inShape, flash, glide, face, posture, groggy, dirOf, angDiff, setAnim, lockBody, hpOf, tag, has, startMove, endMove };
// ───────── 물약: 눈앞에서 마시면 덤벼든다 (Lv20부터) ─────────
world.afterEvents.itemCompleteUse?.subscribe(({ itemStack, source }) => {
  try {
    if (source?.typeId !== "minecraft:player" || !globalThis.__rpgPotions?.POTIONS?.[itemStack?.typeId]) return;
    const t = now();
    for (const [, b] of ST) {
      if (t - (b.live ?? -99) > 4 || !SPEC.has(b.key) || (b.def?.lv ?? 0) < 20 || b.vars.hp || b.mode !== "idle" || b.cur || b.pending || t < (b.sipAt ?? 0)) continue;      // (b.vars.hp: 스스로 살피는 보스)
      if (b.target?.id !== source.id || b.target.dimension.id !== source.dimension.id) continue;
      b.sipAt = t + 240; b.next = Math.min(b.next, t + 2);
    }
  } catch {}
});
globalThis.__boss2 = { tick, hurt, cap, old, tell: tellOld, has: (key) => SPEC.has(key), state: (boss) => ST.get(boss.id) };
world.afterEvents.entityDie?.subscribe(({ deadEntity }) => { try { const b = ST.get(deadEntity.id); if (b) { const spec = SPEC.get(b.key); spec?.onDeath?.({ boss: deadEntity, def: b.def, spec, dim: deadEntity.dimension, b }, b); ST.delete(deadEntity.id); } } catch {} });
