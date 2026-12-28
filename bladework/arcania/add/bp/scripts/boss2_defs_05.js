// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 새 디자인 보스 (docs/arcania/boss_redesign.md)
//   바닥 원 대신 몸동작이 예고다: 기술마다 자기 클립이 있고(tools/boss_hongryeon.py 의 WU 와 같은 틱에 친다), 효과는 모두 우리 3D 모델(tools/hongryeon_fx.py)이다.
// ═══════════════════════════════════════════════════════════════════════
import { ground, toward, yawOf, dist2, later, valid, sound, shake, combatants, title } from "./bosses.js";
import { defineBoss2, strike, glide, inShape, dirOf, hpOf, has } from "./boss2.js";
import { now } from "./boss2_kit.js";

// ───────── 효과 모델 놓기 (엔티티 bw:hr_*) ─────────
const LIFE = { hr_toll: 44, hr_burst: 44, hr_log: 48, hr_paper: 38, hr_silk_r: 24, hr_silk_l: 24, hr_bell: 140 };      // 틱
const MAX = 14, up = [];
function put(c, name, at, yaw = 0, size = 1) {
  let e; try { e = c.dim.spawnEntity(`bw:${name}`, at); } catch { return null; }
  const y = ((yaw % 360) + 540) % 360 - 180;
  try { e.setProperty("bw:size", size); e.setProperty("bw:yaw", y); e.teleport(at, { rotation: { x: 0, y } }); } catch {}
  const drop = () => { const i = up.indexOf(e); if (i >= 0) up.splice(i, 1); try { if (valid(e)) e.remove(); } catch {} };
  up.push(e); if (up.length > MAX) { const i = up.findIndex((q) => { try { return q.typeId !== "bw:hr_bell"; } catch { return true; } }); const old = up.splice(Math.max(0, i), 1)[0]; try { if (valid(old)) old.remove(); } catch {} }
  later(LIFE[name], drop); return e;
}
const fwd = (p, d, k) => ({ x: p.x + d.x * k, y: p.y, z: p.z + d.z * k });
const side = (d, s) => ({ x: -d.z * s, y: 0, z: d.x * s });
const bell = (c, at, pitch, vol = 1.6) => sound(c.dim, at, "block.bell.hit", pitch, vol, 64);
const aim = (c, b) => { const p = c.target; if (!p) return; b.yaw = yawOf(toward(c.boss.location, p.location)); try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} };
const gap = (c) => (c.target ? dist2(c.target.location, c.boss.location) : 4);
/** 물약을 마신 사람: 한 틱 사이에 체력이 최대치의 12% 넘게 오름 */
function healed(c, b) {
  const h = (b.vars.hp ??= new Map()); let who = null;
  for (const p of combatants(c.dim, c.boss.location, 24)) { const q = hpOf(p); if (!q) continue; const was = h.get(p.id) ?? q.currentValue; if (q.currentValue - was > q.effectiveMax * 0.12) who = p; h.set(p.id, q.currentValue); }
  return who;
}
/** 종소리 한 번: 바깥으로 달리는 낮은 고리(점프하거나 구르며 지난다). size 1 = 9블록. 꽃잎 세 줄이 같은 때에 솟는다 */
function ripple(c, b, cur, at, size, pct, tell = "white") {
  const g = ground(c.dim, at), hit = new Set(); put(c, "hr_toll", g, Math.random() * 360, size); shake(c.dim, g, 0.4 * size, 0.4, 32);
  for (let k = 1; k <= 9; k++) later(k, () => {
    if (!valid(c.boss) || b.cur !== cur) return;
    const r = (1 + k) * size;
    for (const p of combatants(c.dim, g, r + 3)) if (!hit.has(p.id) && inShape(p, ["ring", Math.max(0, r - 2.4 * size), r, 0.6], g, { x: 0, y: 0, z: 1 })) { hit.add(p.id); strike(c, b, p, pct, { tell, strong: true, kb: 0.9, up: 0.3, from: g }); }
  });
}
/** 앞으로 피어 나가는 꽃 (2페이즈: 뒤로만 구르는 사람을 따라간다) */
function path(c, b, cur) {
  if (b.phase < 2) return; const at = { ...c.boss.location }, d = dirOf(b.yaw);
  [4.2, 7.2].forEach((k, i) => later(7 + i * 5, () => { if (!valid(c.boss) || b.cur !== cur) return; const g = ground(c.dim, fwd(at, d, k)); put(c, "hr_burst", g, b.yaw, 0.5); sound(c.dim, g, "dig.nether_brick", 0.7, 1, 24); for (const p of combatants(c.dim, g, 3)) if (dist2(p.location, g) <= 1.9 && Math.abs(p.location.y - g.y) < 2) strike(c, b, p, 6, { tell: "white", strong: false, kb: 0.5, from: g }); }));
}
/** 붙잡음: ticks 동안 품에 안고 있다가 놓는다. 그동안 3타(강타 한 번)를 넣으면 풀린다 */
function embrace(c, b, p, ticks) {
  const h = (b.vars.hold = { p, n: 0 });
  for (let k = 0; k <= ticks; k++) later(Math.max(1, k), () => {
    if (b.vars.hold !== h) return;
    if (!valid(p) || !valid(c.boss) || b.mode === "groggy") { b.vars.hold = null; return; }
    if (k < ticks) { const l = c.boss.location, d = dirOf(b.yaw); try { p.teleport({ x: l.x + d.x * 1.9, y: l.y + 0.5, z: l.z + d.z * 1.9 }); } catch {} return; }
    b.vars.hold = null; strike(c, b, p, 12, { tell: "red", strong: false, kb: 1.6, up: 0.4 }); bell(c, c.boss.location, 0.7, 1.8); put(c, "hr_burst", ground(c.dim, c.boss.location), b.yaw, 0.8);
  });
}
const bare = { ring: (c, at) => bell(c, at, 0.55, 2) };

// ───────── 깨진 종의 원귀 홍련 (db_temple) — 「종을 치려고 팔을 드는 순간이 틈이다」 ─────────
// 1페이즈: 종에 갇혀 있다. 소매 · 종 몸통박치기 · 당목 · 부적 · 포옹 · 깨진 종소리(정박 / 엇박)
// 2페이즈(60%): 금줄이 끊기고 종이 연꽃으로 열린다. 소매 뒤로 꽃길이 따라가고, 꽃잎을 오므렸다 터뜨린다
// 3페이즈(30%): 「백팔 번뇌」 — 머리 위의 큰 종이 네 번 울린다. 마지막엔 큰 종도 핀다
// 틈: 종소리(TOLL · TOLL2)를 준비하는 동안 강공격을 맞으면 종에 금이 가며 자세가 크게 깎인다. 몸통박치기는 받아칠 수 있다
const silk = (s) => (c, at, d, b) => { put(c, s, { ...c.boss.location }, b.yaw, 1.1); sound(c.dim, at, "mob.enderdragon.flap", 1.3, 1, 32); };
defineBoss2("db_temple", {
  radius: 1.0, height: 4, rest: [18, 13, 11], ownFx: true, downAnim: "down", phaseLen: { 2: 68, 3: 30 }, phaseAnim: { 3: "slam" },
  moves: {
    // 자리 잡기: 말없이 옆으로 흐르거나 물러난다
    SIDE: { name: "옆으로", tell: "none", chain: true, anim: "glide", wu: 1, act: 15, link: 2, rec: 10,
      onAct(c, b, cur) { const v = b.vars; v.s = Math.random() < 0.3 ? -(v.s ?? 1) : v.s ?? 1; const d = side(cur.dir, v.s), k = gap(c) > 6 ? 0.8 : 0; glide(c, b, fwd(fwd(cur.at, d, 3.2), cur.dir, 3.2 * k), 15); } },
    BACK: { name: "물러나기", tell: "none", chain: true, anim: "glide", wu: 1, act: 9, link: 2, rec: 10, onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, -4.5), 9, 0.4); } },
    NEAR: { name: "다가서기", tell: "none", chain: true, anim: "glide", wu: 1, act: 14, link: 1, rec: 10, onAct(c, b, cur) { const k = Math.min(9, gap(c) - 3); if (k > 0.5) glide(c, b, fwd(cur.at, toward(cur.at, c.target.location), k), 14); } },
    // 소매
    S1: { name: "소매", tell: "white", melee: true, anim: "strike", wu: 15, lead: 15, act: 6, link: 2, rec: 17,
      onAct(c, b, cur) { const k = Math.min(1.8, gap(c) - 2.4); if (k > 0.3) glide(c, b, fwd(cur.at, cur.dir, k), 4); path(c, b, cur); },
      hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 4.8, 150], dmg: 9, kb: 0.4, fx: silk("hr_silk_r") }] },
    S2: { name: "되돌리는 소매", tell: "white", melee: true, anim: "strike2", wu: 10, lead: 10, act: 6, link: 2, rec: 19,
      onAct(c, b, cur) { const k = Math.min(1.8, gap(c) - 2.4); if (k > 0.3) glide(c, b, fwd(cur.at, cur.dir, k), 4); path(c, b, cur); },
      hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 4.8, 150], dmg: 10, kb: 0.7, fx: silk("hr_silk_l") }] },
    SPIN: { name: "휘감기", tell: "white", anim: "spin", noTurn: true, wu: 11, lead: 11, act: 7, link: 4, rec: 16,                       // 등 뒤로 돈 사람에게
      hits: [{ t: 1, len: 5, shape: ["circle", 4.6], dmg: 8, kb: 1.2, fx: (c, at, d, b) => { silk("hr_silk_r")(c, at, d, b); put(c, "hr_silk_r", { ...c.boss.location }, b.yaw + 180, 1.1); } }] },
    // 종
    TOLL: { name: "깨진 종소리", tell: "white", strong: true, anim: "slam", wu: 20, lead: 20, act: 12, link: 8, rec: 28, onAct(c, b, cur) { bare.ring(c, cur.at); ripple(c, b, cur, cur.at, 1, 13); } },
    TOLL2: { name: "늦은 종소리", tell: "white", strong: true, feint: true, anim: "slam2", wu: 38, lead: 38, act: 12, link: 10, rec: 32, onAct(c, b, cur) { bare.ring(c, cur.at); ripple(c, b, cur, cur.at, 1.25, 16); } },   // 팔을 든 채 거의 1초 더 기다린다
    RAM: { name: "종 몸통박치기", tell: "white", strong: true, anim: "ram", wu: 24, lead: 24, act: 9, link: 8, rec: 24,
      onWu(c) { sound(c.dim, c.boss.location, "random.anvil_use", 0.5, 1, 40); },
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, Math.min(10, gap(c) + 2.5)), 6, 0, (g) => { put(c, "hr_burst", ground(c.dim, g), b.yaw, 0.7); shake(c.dim, g, 0.5, 0.4, 24); }); bell(c, cur.at, 0.8); },
      hits: [{ t: 0, len: 7, follow: true, shape: ["line", 2.6, 2.8], dmg: 16, kb: 1.6, up: 0.4 }] },
    // 멀리
    LOG: { name: "당목", tell: "red", strong: true, noTurn: true, anim: "log", wu: 22, lead: 22, act: 7, link: 8, rec: 22,               // 등 뒤 어둠에서 종 치는 통나무가 나와 줄을 따라 지나간다. 옆으로 구른다
      onWu(c, b, cur) { aim(c, b); const at = { ...c.boss.location }; cur.ctx.at = at; put(c, "hr_log", at, b.yaw); sound(c.dim, at, "mob.camel.stand", 0.5, 1.4, 40); glide(c, b, fwd(at, side(dirOf(b.yaw), Math.random() < 0.5 ? 1 : -1), 2.8), 14); },
      onAct(c, b, cur) { sound(c.dim, cur.ctx.at, "mob.enderdragon.flap", 0.6, 1.6, 48); later(3, () => { if (valid(c.boss)) { bell(c, cur.ctx.at, 0.45, 1.4); shake(c.dim, cur.ctx.at, 0.5, 0.4, 32); } }); },
      hits: [{ t: 0, len: 2, at: "ctx", shape: ["line", 8, 2.2], dmg: 22, kb: 2.0, up: 0.5 }, { t: 2, len: 4, at: "ctx", shape: ["line", 18, 2.2], dmg: 22, kb: 2.0, up: 0.5 }] },
    PAPER: { name: "부적 비", tell: "none", anim: "cast", wu: 14, lead: 14, act: 48, link: 6, rec: 16,                                   // 손짓마다 한 번: 네 번 따라온다
      onAct(c, b, cur) {
        for (let k = 0; k < 4; k++) later(3 + 9 * k, () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          for (const p of combatants(c.dim, c.boss.location, 32).slice(0, 3)) { const g = ground(c.dim, p.location); put(c, "hr_paper", g, 0, 1); sound(c.dim, g, "item.book.page_turn", 0.7, 1.4, 24);
            later(15, () => { if (!valid(c.boss)) return; sound(c.dim, g, "dig.cloth", 0.6, 1.2, 24); for (const q of combatants(c.dim, g, 4)) if (dist2(q.location, g) <= 2.4 && Math.abs(q.location.y - g.y) < 3) strike(c, b, q, 8, { tell: "white", strong: false, from: g }); }); }
        });
      } },
    // 포옹: 막을 수 없다. 구른다
    HOLD: { name: "원한의 손길", tell: "red", strong: true, melee: true, anim: "reach", wu: 24, lead: 24, act: 8, link: 24, rec: 32,
      onWu(c) { sound(c.dim, c.boss.location, "mob.ghast.moan", 0.7, 1, 32); },
      onAct(c, b, cur) { const k = Math.min(5.5, gap(c) - 1.4); if (k > 0.3) glide(c, b, fwd(cur.at, cur.dir, k), 4); },
      hits: [{ t: 1, len: 5, follow: true, shape: ["cone", 3.0, 90], dmg: 8, onHit: (c, b, p) => { if (!b.vars.hold) embrace(c, b, p, 22); } }] },
    // 연꽃 (2페이즈부터)
    BUD: { name: "꽃봉오리", tell: "white", strong: true, noTurn: true, anim: "snap", wu: 26, lead: 26, act: 5, link: 8, rec: 26,
      onWu(c) { sound(c.dim, c.boss.location, "block.bell.resonate", 0.8, 1.2, 40); },
      hits: [{ t: 0, len: 4, shape: ["circle", 5.4], dmg: 17, kb: 1.8, up: 0.5, fx: (c, at, d, b) => { put(c, "hr_burst", ground(c.dim, at), b.yaw, 1.35); bell(c, at, 0.9, 1.8); shake(c.dim, at, 0.6, 0.5, 32); } }] },
    U: { name: "백팔 번뇌", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 26, lead: 26, act: 92, rec: 36,
      onWu(c, b, cur) { const at = ground(c.dim, c.boss.location); put(c, "hr_bell", { x: at.x, y: at.y + 6.2, z: at.z }, b.yaw, 4.6); sound(c.dim, at, "mob.wither.ambient", 0.5, 1.4, 64); later(26, () => valid(c.boss) && bell(c, at, 0.4, 1.4)); },
      onAct(c, b, cur) { [1, 1.4, 1, 1.6].forEach((size, i) => later(10 + 22 * i, () => { if (!valid(c.boss) || b.cur !== cur) return; bell(c, cur.at, 0.42, 2.4); ripple(c, b, cur, cur.at, size, 14, "red"); })); },
      onRec(c) { bell(c, c.boss.location, 1.2, 0.8); } },
  },
  combos: {
    1: [
      { seq: ["S1", "S2"], max: 5.5, w: 3 }, { seq: ["S1", "S2", "TOLL"], max: 5.5, w: 2 }, { seq: ["S1", "BACK", "RAM"], max: 5.5, w: 2 }, { seq: ["TOLL2"], max: 7, w: 1.4 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.5 },
      { seq: ["RAM"], min: 5, max: 12, w: 2 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 2 }, { seq: ["PAPER", "RAM"], min: 7, w: 1.4 }, { seq: ["LOG"], min: 7, w: 1.6 }, { seq: ["TOLL"], max: 6, w: 1 },
    ],
    2: [
      { seq: ["S1", "S2", "BUD"], max: 6, w: 3 }, { seq: ["S1", { m: "S2", d: 9 }, "SPIN"], max: 5.5, w: 2 }, { seq: ["TOLL", "TOLL2"], max: 7, w: 2 }, { seq: ["SIDE", "HOLD"], max: 7, w: 1.6 }, { seq: ["BACK", "LOG", "RAM"], max: 7, w: 1.5 },
      { seq: ["RAM", "S2", "BUD"], min: 5, max: 12, w: 2 }, { seq: ["PAPER", "NEAR", "HOLD"], min: 7, w: 1.6 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 2 }, { seq: ["LOG", { m: "LOG", d: 6 }], min: 8, w: 1.4 },
    ],
    3: [
      { seq: ["S1", "S2", "S1", { m: "BUD", d: 6 }], max: 6, w: 3 }, { seq: ["TOLL", "TOLL", "TOLL2"], max: 7, w: 2 }, { seq: ["S1", { m: "HOLD", d: 4 }], max: 6, w: 1.6 }, { seq: ["SPIN", "BACK", "RAM", "TOLL"], max: 6, w: 2 },
      { seq: ["RAM", { m: "RAM", d: 5 }, "BUD"], min: 5, max: 14, w: 2 }, { seq: ["PAPER", "RAM", "S2"], min: 6, w: 1.8 }, { seq: ["LOG", "NEAR", "S1", "S2"], min: 7, w: 2 }, { seq: ["NEAR", "S2", "BUD"], min: 5, w: 1 },
    ],
  },
  reactions: { guard: { seq: ["HOLD"], after: 34, cd: 220 }, behind: { seq: ["SPIN"], after: 26, cd: 90 }, flee: { seq: ["NEAR", "RAM"], after: 20, cd: 140 }, far: { seq: ["LOG", "NEAR"], after: 90, cd: 200 } },
  tick(c, b) {
    const v = b.vars, t = now(), p = healed(c, b);
    if (p && b.mode === "idle" && !b.cur && !b.pending && t >= (v.sip ?? 0)) { v.sip = t + 180; b.q = [{ m: dist2(p.location, c.boss.location) > 9 ? "LOG" : "RAM" }]; b.next = t; }      // 마시는 틈을 놓치지 않는다
  },
  onHurt(c, b, by, damage, lvl) {
    const v = b.vars, h = v.hold;
    if (h && h.p.id === by.id && (h.n += lvl >= 3 ? 3 : 1) >= 3) { v.hold = null; sound(c.dim, c.boss.location, "random.break", 0.8, 1, 24); }
    if (b.phase === 3 && !b.ultSeen) return 0;                                                                                            // 큰 종이 울리기 전에는 무너지지 않는다
    if (b.mode !== "wu" || (b.cur?.id !== "TOLL" && b.cur?.id !== "TOLL2") || lvl < 3) return 1;
    if (v.crack === b.cur.n) return 1; v.crack = b.cur.n;                                                                                 // 한 번 울릴 때 한 번만
    const at = c.boss.location; bell(c, at, 1.7, 1.6); sound(c.dim, at, "random.anvil_break", 0.7, 1.2, 40); put(c, "hr_burst", ground(c.dim, at), b.yaw, 0.55); shake(c.dim, at, 0.4, 0.3, 24);
    return 3.4;                                                                                                                           // 강타 9 → 30
  },
  onGroggy(c, b) { b.vars.hold = null; bell(c, c.boss.location, 0.35, 2); put(c, "hr_burst", ground(c.dim, c.boss.location), b.yaw, 0.7); },
  onPhase(c, b, to) {
    b.vars.hold = null; const at = { ...c.boss.location };
    if (to === 2) { for (let k = 6; k < 28; k += 7) later(k, () => sound(c.dim, at, "random.anvil_break", 0.5 + k / 60, 0.8, 40)); later(29, () => { if (!valid(c.boss)) return; bell(c, at, 0.35, 2.6); sound(c.dim, at, "random.explode", 0.7, 1, 48); shake(c.dim, at, 0.9, 0.8, 48); put(c, "hr_burst", ground(c.dim, at), b.yaw, 1.7); }); }
    else later(20, () => valid(c.boss) && bell(c, at, 0.4, 2));
  },
  onDeath(c, b) { b.vars.hold = null; bell(c, c.boss.location, 0.5, 1.4); for (const e of [...up]) try { if (e.typeId === "bw:hr_bell" || e.typeId === "bw:hr_log") e.remove(); } catch {} },
});
