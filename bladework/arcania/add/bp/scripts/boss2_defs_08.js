// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈강타〉 묶음 셋째 (docs/arcania/boss_redesign.md 1절): 고블린 왕(35) · 용암 군주(65) · 서리 거인(70) · 도올(85)
//   치는 틱(wu)은 tools/warlordmoves.py · tools/taowumoves.py 의 WU 와 같아야 한다(tools/sim/boss2_warlords.mjs 가 지킨다). 몸은 tools/warlords.py · tools/taowu.py, 효과는 tools/heavy_fx.py
//   넷은 저마다 다른 것을 묻는다: 박자를 믿을 것인가 / 안으로 들어갈 것인가 / 어디에 세울 것인가 / 물러서지 않을 것인가
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, hint, angDiff } from "./boss2.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, fromBehind, land, boom, swish, alive, swing, slam, spin, pounce, crater, hurl, stuck, holdUlt, REACT, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });      // 몸은 예비가 시작될 때부터 움직인다
const growl = (c, p = 0.5, v = 2) => { sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 56); sound(c.dim, c.boss.location, "mob.enderdragon.growl", p, v * 0.5, 56); };
/** 스스로 무너진 틈: 하던 것을 버리고 그 기술로 넘어간다 */
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || !b.cur) return; b.q = [{ m: id }]; endMove(c, b); };
/** 그 모양 안의 사람들을 한 번 친다 */
const cast = (c, b, at, dir, shape, pct, o) => { let n = 0; for (const p of combatants(c.dim, at, (shape[1] ?? 6) + 4)) if (inShape(p, shape, at, dir) && strike(c, b, p, pct, { from: at, strong: true, ...o })) n++; return n; };

// ───────── 고블린 왕 (goblin_king) — 「그의 박자를 믿지 마라. 폭탄은 발로 차서 돌려준다」 ─────────
// 평타: 사슬에 매단 성문 열쇠. 같은 동작인데 두 번째가 빠르기도, 한참 늦기도 하다
// 1페이즈: 훔친 성문을 목에 걸었다. 앞은 문이 막는다(자세 0.4배), 등은 1.5배. 쪽문을 열어 폭탄을 꺼내는 순간은 앞이 2.5배
//          떨어진 폭탄에 몸으로 부딪치면 보던 쪽으로 차인다. 그에게 돌아가면 크게 휘청인다. 문째로 엎어지면 한참 못 일어난다
// 2페이즈(60%): 문을 떼어 방패로 든다(앞 0.3배). 강타 네 번이면 방패째 튕겨 나간다. 빙글빙글 돌고 나면 제가 어지럽다
// 3페이즈(30%): 「왕국의 전 재산」 — 폭탄 여덟, 그리고 그 자신. 하나라도 돌려주면 거기서 끝난다
const cackle = (c, p = 1.3) => { sound(c.dim, c.boss.location, "mob.witch.celebrate", p, 1.6, 40); sound(c.dim, c.boss.location, "mob.villager.yes", 0.5, 1.4, 40); }, chain = (c, p = 1) => sound(c.dim, c.boss.location, "block.chain.hit", p, 1.6, 32);
const blast = (c, b, g, tell) => { put(c, "hv_burst_coal", g, Math.random() * 360, 0.85); boom(c, g, 1.1, 1.5); shake(c.dim, g, 0.4, 0.3, 22); land(c, b, g, 3, 13, { tell }); };
function bomb(c, b, tell = "white") {
  const p = c.target; if (!p || !valid(p)) return;
  const from = { ...c.boss.location }, yaw = yawOf(toward(from, p.location)), far = dist2(from, p.location), to = far > 4.4 ? fwd({ ...p.location }, dirOf(yaw), -2) : { ...p.location }, d = Math.max(2, Math.min(22, dist2(from, to)));      // 발치 두 걸음 앞에 떨어진다: 한 발 다가서면 차인다
  put(c, "hv_chunk_bomb", from, yaw, 1, d); swish(c, from, 1.1); sound(c.dim, from, "random.fuse", 1, 1.4, 32);
  later(12, () => {
    if (!valid(c.boss)) return; const k = { g: ground(c.dim, to), e: null, on: true }; k.e = put(c, "hv_bomb", k.g, yaw + 180, 1); (b.vars.bombs ??= []).push(k); sound(c.dim, k.g, "random.anvil_land", 1.6, 0.4, 20); sound(c.dim, k.g, "random.fuse", 1.2, 1.4, 28);
    const off = new Set(), end = () => { k.on = false; gone(k.e); const i = b.vars.bombs?.indexOf(k) ?? -1; if (i >= 0) b.vars.bombs.splice(i, 1); };
    if (valid(p) && dist2(p.location, k.g) < 6) hint(c, p, "BOMB");
    for (let t = 6; t <= 34; t++) later(t, () => {
      if (!k.on) return; if (!valid(c.boss)) { end(); return; }
      if (t === 34) { end(); blast(c, b, k.g, tell); return; }
      for (const q of combatants(c.dim, k.g, 5)) if (dist2(q.location, k.g) > 1.4) off.add(q.id); else if (off.has(q.id) && dist2(q.location, k.g) < 1.25 && Math.abs(q.location.y - k.g.y) < 1.6) { end(); kick(c, b, k.g, q); return; }
    });
  });
}
/** 차인 폭탄: 보던 쪽이 그의 쪽이면(좌우 55도) 그에게 간다 */
function kick(c, b, g, p) {
  let y = yawOf(toward(p.location, g)); try { y = p.getRotation().y; } catch {}
  const o = c.boss.location, home = yawOf(toward(g, o)), his = Math.abs(angDiff(home, y)) < 55 && dist2(g, o) < 20, yaw = his ? home : y, d = his ? Math.max(2, dist2(g, o)) : 9, to = his ? null : fwd(g, dirOf(yaw), d);
  put(c, "hv_chunk_bomb", g, yaw, 1, d); sound(c.dim, g, "random.anvil_land", 1.3, 1, 28); swish(c, g, 1.3);
  later(11, () => {
    if (!valid(c.boss)) return; const at = ground(c.dim, to ?? c.boss.location); put(c, "hv_burst_coal", at, yaw, 1); boom(c, at, 0.9, 1.8); shake(c.dim, at, 0.5, 0.35, 28);
    if (dist2(c.boss.location, at) > 3.4) return; put(c, "hv_burst_wood", at, yaw + 40, 0.8); sound(c.dim, at, "mob.villager.hit", 0.5, 2, 40); for (const k of b.vars.bombs ?? []) { k.on = false; gone(k.e); } b.vars.bombs = [];
    b.lastHit = b.live; if (b.cur && b.cur.id !== "DIZZY") fall(c, b, "DIZZY", 35); else { posture(c, b, 35); if (b.mode === "idle") { b.q = [{ m: "DIZZY" }]; b.next = 0; } }
  });
}
const G = "earth";
defineBoss2("goblin_king", {
  ...FORM, phaseAnim: { 3: "laugh" }, phaseLen: { 2: 68, 3: 32 }, radius: 1.2, height: 3.8, rest: [20, 16, 14],
  hints: { BOMB: "폭탄에 몸을 부딪치면 보는 쪽으로 찹니다" },
  moves: {
    ...steps(3.4),
    KEY: W("열쇠 돌리기", "key", 14, { melee: true, link: 2, onWu: (c) => chain(c, 1.2), onAct(c, b, cur) { lunge(c, b, cur, 2.2, 2.8); }, hits: swing(G, "r", 4.9, 8, { shape: ["cone", 4.9, 150] }) }),
    KEY2: W("되돌아오는 열쇠", "key2", 9, { melee: true, link: 2, onWu: (c) => chain(c, 1.5), onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.8); }, hits: swing(G, "l", 5, 8, { shape: ["cone", 5, 150] }) }),
    OVER: W("깡충 내려치기", "over", 21, { melee: true, link: 6, rec: 26, onWu: (c) => chain(c, 0.8), onAct(c, b, cur) { lunge(c, b, cur, 1.6, 3.2, 2); }, hits: slam(G, 12, 6.4, 1.8) }),
    SPIN: W("휘돌리기", "spin", 12, { noTurn: true, hits: spin(G, 5, 8) }),
    FLOP: W("문째로 엎어지기", "flop", 24, { strong: true, link: 44, rec: 46, onWu: (c, b, cur) => later(8, () => alive(c, b, cur) && cackle(c, 0.9)), onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.4, 2); }, hits: [{ t: 0, len: 3, shape: ["line", 5, 3.4], dmg: 17, kb: 1.1, up: 0.4, fx: (c, at, d, b) => { const g = ground(c.dim, fwd(at, d, 2.6)); put(c, "hv_burst_earth", g, b.yaw, 0.95); boom(c, g, 0.7, 1.8); shake(c.dim, g, 0.7, 0.45, 32); } }] }),
    BOMB: W("쪽문의 폭탄", "bomb", 19, { strong: true, act: 18, link: 6, rec: 24, onWu: (c) => sound(c.dim, c.boss.location, "random.door_open", 0.7, 1.6, 32), onAct: (c, b) => bomb(c, b) }),
    LAUGH: { name: "비웃음", tell: "none", noTurn: true, anim: "laugh", wu: 2, lead: 2, act: 28, link: 2, rec: 10, onAct: (c) => cackle(c) },
    SHOVE: W("문 밀치기", "shove", 11, { tell: "red", melee: true, armor: true, link: 5, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.4, 3); }, hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 3.8, 100], dmg: 7, kb: 2, up: 0.3, fx: (c, at) => { sound(c.dim, at, "random.door_close", 0.5, 2.4, 32); shake(c.dim, at, 0.3, 0.2, 18); } }] }),
    TWIRL: W("빙글빙글", "twirl", 18, { strong: true, act: 60, link: 1, rec: 8, onWu: (c) => chain(c, 0.7), hits: [0, 12, 24, 36, 48].map((t, i) => ({ t, len: 10, follow: true, shape: ["circle", 4.4], dmg: 9, kb: 1.1, up: 0.25, fx: (c, at, d, b) => { put(c, "hv_sweep_earth_r", ground(c.dim, at), b.yaw + 97 * i, 1); swish(c, at, 0.7 + 0.06 * i); chain(c, 0.8 + 0.1 * i); } })),
      onAct(c, b, cur) { b.q = [{ m: "DIZZY" }]; for (let t = 1; t < 56; t++) later(t, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p) || gap(c) < 1.6) return; const o = c.boss.location, d = toward(o, p.location), to = fwd(o, d, 0.17); try { if (c.dim.getBlockFromRay({ ...o, y: o.y + 1 }, d, { maxDistance: 1.6, includePassableBlocks: false })) return; } catch {} try { c.boss.teleport(to, { rotation: { x: 0, y: b.yaw } }); } catch {} }); } }),
    DIZZY: { name: "어질어질", tell: "none", noTurn: true, armor: true, strong: true, anim: "dizzy", wu: 2, lead: 2, act: 52, link: 6, rec: 10, onAct(c) { sound(c.dim, c.boss.location, "mob.villager.no", 0.6, 1.8, 32); } },
    U: { name: "왕국의 전 재산", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 132, rec: 50, onWu: (c) => cackle(c, 0.8),
      onAct(c, b, cur) {
        for (let i = 0; i < 8; i++) later(Math.max(1, 8 + 13 * i), () => { if (!alive(c, b, cur)) return; aim(c, b); bomb(c, b, "red"); });
        later(112, () => { if (!alive(c, b, cur)) return; aim(c, b); cackle(c, 0.7); const k = Math.min(16, gap(c) - 2.2); if (k > 0.4) glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? cur.at).y }, 15, 3, null, () => b.cur === cur); });
        later(128, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 1.6)); put(c, "hv_burst_earth", g, b.yaw, 1.4); boom(c, g, 0.5, 2.4); shake(c.dim, g, 0.9, 0.7, 44); land(c, b, g, 4.8, 20, { tell: "red", kb: 1.8, up: 0.5 }); });
      } },
  },
  combos: {
    1: [{ seq: ["KEY", "KEY2"], max: 5.8, w: 3 }, { seq: ["KEY", { m: "KEY2", d: 9 }], max: 5.8, w: 2 }, { seq: ["KEY", "KEY2", "OVER"], max: 5.8, w: 1.6 }, { seq: ["FLOP"], max: 6, w: 1.8 }, { seq: ["BACK", "BOMB"], max: 6, w: 1.8 }, { seq: ["BOMB", "LAUGH"], min: 5, w: 2.4 }, { seq: ["NEAR", "KEY", { m: "KEY2", d: 6 }], min: 5, w: 1.8 }],
    2: [{ seq: ["KEY", "SHOVE"], max: 5.8, w: 2.4 }, { seq: ["KEY", { m: "KEY2", d: 10 }, "KEY"], max: 5.8, w: 2 }, { seq: ["SHOVE", "OVER"], max: 5, w: 2 }, { seq: ["KEY", "KEY2", "FLOP"], max: 5.8, w: 1.8 }, { seq: ["TWIRL"], max: 10, w: 1.8 }, { seq: ["BOMB", "BOMB"], min: 5, w: 2.4 }, { seq: ["NEAR", "SHOVE", "KEY2"], min: 5, w: 1.8 }],
    3: [{ seq: ["KEY", "KEY2", { m: "KEY", d: 7 }, "OVER"], max: 5.8, w: 2.4 }, { seq: ["SHOVE", "FLOP"], max: 5, w: 2 }, { seq: ["BACK", "BOMB", "TWIRL"], max: 7, w: 2 }, { seq: ["OVER", { m: "OVER", d: 7 }], max: 6, w: 1.8 }, { seq: ["TWIRL"], max: 10, w: 1.6 }, { seq: ["BOMB", "BOMB", "LAUGH"], min: 5, w: 2 }, { seq: ["NEAR", "KEY", "SHOVE", "OVER"], min: 5, w: 2 }],
  },
  reactions: REACT({ guard: ["FLOP"], flee: ["BOMB"], far: ["BOMB", "NEAR"] }),
  tick(c, b) { sip(c, b, "OVER", "BOMB", 6); },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0; const front = !fromBehind(c, b, by), id = b.cur?.id;
    if (id === "DIZZY" || (id === "FLOP" && b.mode === "rec")) return 2;
    if (id === "BOMB" && b.mode === "wu" && front) return 2.5;
    if (!front) return 1.5; if (id === "LAUGH") return 1.2; sound(c.dim, c.boss.location, "dig.wood", 0.7, 1.2, 20);
    if (b.phase > 1 && lvl >= 3 && b.mode !== "act" && (b.vars.gate = (b.vars.gate ?? 0) + 1) >= 4) { b.vars.gate = 0; const g = ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 1.6)); put(c, "hv_burst_wood", g, b.yaw, 0.7); sound(c.dim, g, "random.door_close", 0.4, 2.6, 40); if (b.cur) fall(c, b, "DIZZY"); else { b.q = [{ m: "DIZZY" }]; b.next = 0; } return 4; }
    return b.phase === 1 ? 0.4 : 0.3;
  },
  onPhase(c, b, to) { for (const k of b.vars.bombs ?? []) { k.on = false; gone(k.e); } b.vars.bombs = []; const at = { ...c.boss.location }; cackle(c, 0.6); if (to !== 2) return; [7, 13, 20].forEach((k) => later(k, () => sound(c.dim, at, "dig.wood", 0.4, 2.4, 40))); later(28, () => { if (!valid(c.boss)) return; put(c, "hv_burst_wood", ground(c.dim, at), b.yaw, 0.9); sound(c.dim, at, "random.door_close", 0.4, 2.8, 40); shake(c.dim, at, 0.7, 0.5, 36); }); },
  onDeath(c, b) { for (const k of b.vars.bombs ?? []) { k.on = false; gone(k.e); } },
});

// ───────── 용암 군주 (lava_lord) — 「채찍은 안쪽이 비어 있다. 다 식으면 쳐라」 ─────────
// 평타: 오른팔이 통째로 용암 채찍이다. 2.6 ~ 6.8블록을 낮게 쓸고 지나간다 — 품 안으로 들어가거나 뛰어넘는다. 품에 있으면 돌 주먹이 온다
// 쓸 때마다 몸이 달아오른다(왼쪽 가슴이 점점 밝게 들린다: 소리). 다 쓰면 검게 굳는다: 그동안 자세 피해 2배, 끝에 김을 터뜨린다
// 2페이즈(60%): 껍질이 떨어져 속이 드러난다. 더 오래 달아오르고 더 길게 굳는다
// 3페이즈(30%): 「산을 부르다」 — 안, 밖, 안, 밖, 안. 그리고 그 자신. 그 뒤에는 아무것도 남지 않는다
const hiss = (c, at, p = 0.6, v = 2) => { sound(c.dim, at, "random.fizz", p, v, 40); sound(c.dim, at, "liquid.lava", p, v, 32); }, L = "lava";
const plate = (c, b, at, pct, tell = "white") => { const g = ground(c.dim, at); put(c, "hv_plate", g, Math.random() * 360, 1); hiss(c, g, 1.2, 0.8); later(10, () => { if (!valid(c.boss)) return; boom(c, g, 1.1, 0.8); land(c, b, g, 2, pct, { tell, up: 0.6, kb: 0.6 }); }); };
const hot = (c, b, n = 1) => { b.vars.heat = (b.vars.heat ?? 0) + n; sound(c.dim, c.boss.location, "fire.ignite", 0.5 + 0.12 * b.vars.heat, 1.4, 32); };
const whip = (h, pct) => [{ t: 1, len: 4, shape: ["arc", 6.8, 170, 2.6, 0.9], dmg: pct, kb: 0.8, up: 0.3, fx: (c, at, d, b) => { put(c, `hv_sweep_lava_${h}`, ground(c.dim, c.boss.location), b.yaw, 1.4); swish(c, at, 0.6); hiss(c, at, 0.9, 1.4); } }];
defineBoss2("lava_lord", {
  ...FORM, phaseAnim: { 3: "stamp" }, phaseLen: { 2: 68, 3: 40 }, radius: 1.3, height: 4.8, rest: [20, 15, 14],
  hints: { LASH: "채찍은 품 안에 닿지 않습니다. 파고들거나 뛰어넘으세요", LASH2: "채찍은 품 안에 닿지 않습니다. 파고들거나 뛰어넘으세요" },
  moves: {
    ...steps(5.2),
    LASH: W("용암 채찍", "lash", 21, { melee: true, link: 3, rec: 22, onAct: (c, b) => hot(c, b), hits: whip("r", 12) }),
    LASH2: W("되감는 채찍", "lash2", 14, { melee: true, link: 3, rec: 22, onAct: (c, b) => hot(c, b), hits: whip("l", 12) }),
    CRACK: W("땅을 가르는 채찍", "crack", 27, { strong: true, act: 22, link: 6, rec: 28, onAct(c, b, cur) { hot(c, b); [3.2, 6, 8.8, 11.6].forEach((k, i) => later(4 + 3 * i, () => alive(c, b, cur) && plate(c, b, fwd(cur.at, cur.dir, k), 13))); }, hits: slam(L, 16, 8, 2) }),
    HOOK: W("낚아채기", "hook", 22, { tell: "red", strong: true, act: 12, link: 2, rec: 26, onAct: (c, b) => hot(c, b), hits: [{ t: 0, len: 5, shape: ["line", 8.6, 1.6], dmg: 6, fx: (c, at) => { swish(c, at, 0.9); hiss(c, at, 1, 1.4); }, onHit(c, b, p) { b.q = [{ m: "JAB" }]; const cur = b.cur, from = { ...p.location }; for (let k = 1; k <= 7; k++) later(k, () => { if (!valid(p) || !alive(c, b, cur)) return; const to = fwd(c.boss.location, dirOf(b.yaw), 2.6), u = k / 7; try { p.teleport({ x: from.x + (to.x - from.x) * u, y: from.y + (c.boss.location.y - from.y) * u + 0.7 * Math.sin(Math.PI * u), z: from.z + (to.z - from.z) * u }); } catch {} }); } }] }),
    JAB: W("돌 주먹", "jab", 10, { melee: true, link: 4, onAct(c, b, cur) { lunge(c, b, cur, 1.4, 2.4, 3); }, hits: [{ t: 0, len: 3, follow: true, shape: ["cone", 4.2, 90], dmg: 11, kb: 1.4, up: 0.35, fx: (c, at, d) => { boom(c, fwd(at, d, 2.6), 1.2, 0.9); shake(c.dim, at, 0.3, 0.2, 18); } }] }),
    STAMP: W("발밑의 불", "stamp", 16, { strong: true, noTurn: true, act: 34, link: 6, rec: 20, onAct(c, b, cur) { hot(c, b); [0, 10, 20].forEach((t) => later(Math.max(1, t), () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; boom(c, c.boss.location, 0.6, 1.1); shake(c.dim, c.boss.location, 0.35, 0.2, 24); plate(c, b, p.location, 12); })); } }),
    SPIN: W("휘감기", "spin", 16, { noTurn: true, act: 8, onAct: (c, b) => hot(c, b), hits: spin(L, 5.6, 11) }),
    COOL: { name: "굳는다", tell: "green", noTurn: true, strong: true, armor: true, anim: "cool", wu: 8, lead: 8, act: 60, link: 6, rec: 14, onWu: (c) => hiss(c, c.boss.location, 0.4, 2.6),
      onAct(c, b, cur) { b.vars.heat = 0; [12, 24, 36].forEach((t) => later(t, () => alive(c, b, cur) && sound(c.dim, cur.at, "dig.stone", 0.4 + t / 60, 1.6, 32))); later(50, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, c.boss.location); b.vars.blown = cur.n; put(c, "hv_burst_lava", g, b.yaw, 1.2); hiss(c, g, 0.5, 2.6); boom(c, g, 0.8, 1.6); shake(c.dim, g, 0.6, 0.4, 32); land(c, b, g, 4.8, 12, { tell: "green", kb: 1.8, up: 0.4 }); }); } },
    U: { name: "산을 부르다", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 150, rec: 62, onWu(c) { growl(c, 0.4, 2.4); hiss(c, c.boss.location, 0.4, 2.6); },
      onAct(c, b, cur) {
        [0, 1, 2, 3, 4].forEach((i) => { const inner = i % 2 === 0; later(6 + 22 * i, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, cur.at); put(c, inner ? "hv_inner" : "hv_outer", g, Math.random() * 360, 1); hiss(c, g, inner ? 0.6 : 0.9, 1.8); }); later(20 + 22 * i, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, cur.at); boom(c, g, inner ? 0.6 : 0.8, 1.8); shake(c.dim, g, 0.5, 0.3, 36); cast(c, b, g, cur.dir, inner ? ["circle", 4.6] : ["ring", 5, 11, 3], 14, { tell: "red", kb: 0.5, up: 0.6 }); }); });
        later(140, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, cur.at); b.vars.heat = 0; put(c, "hv_burst_lava", g, b.yaw, 1.8); put(c, "hv_inner", g, 30, 1); growl(c, 0.35, 2.6); boom(c, g, 0.4, 2.6); shake(c.dim, g, 1, 0.9, 52); land(c, b, g, 6.6, 26, { tell: "red", kb: 2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["LASH", "LASH2"], max: 7.6, w: 3 }, { seq: ["LASH", "CRACK"], max: 7.6, w: 2 }, { seq: ["LASH", { m: "LASH2", d: 8 }], max: 7.6, w: 1.4 }, { seq: ["JAB", "LASH"], max: 3.6, w: 3 }, { seq: ["STAMP"], w: 1.6 }, { seq: ["HOOK"], min: 4, max: 9, w: 1.6 }, { seq: ["STAMP", "NEAR", "LASH"], min: 7, w: 2 }, { seq: ["NEAR", "LASH", "LASH2"], min: 7, w: 1.6 }],
    2: [{ seq: ["LASH", "LASH2", "JAB"], max: 7.6, w: 3 }, { seq: ["LASH", "LASH2", "CRACK"], max: 7.6, w: 2 }, { seq: ["JAB", "BACK", "LASH"], max: 3.8, w: 3 }, { seq: ["LASH", "HOOK"], max: 8, w: 2 }, { seq: ["STAMP", "LASH"], max: 9, w: 2 }, { seq: ["CRACK", "STAMP"], w: 1.6 }, { seq: ["STAMP", "NEAR", "HOOK"], min: 7, w: 2 }],
    3: [{ seq: ["LASH", "LASH2", "LASH", "CRACK"], max: 7.6, w: 3 }, { seq: ["LASH", { m: "LASH2", d: 9 }, "JAB"], max: 7.6, w: 2 }, { seq: ["JAB", "SPIN", "HOOK"], max: 3.8, w: 3 }, { seq: ["STAMP", "HOOK"], max: 9, w: 2 }, { seq: ["HOOK", "STAMP", "LASH"], min: 4, max: 9, w: 2 }, { seq: ["STAMP", "NEAR", "LASH", "LASH2"], min: 7, w: 2 }],
  },
  reactions: REACT({ guard: ["HOOK"], flee: ["STAMP"], far: ["STAMP", "NEAR"] }),
  tick(c, b) { sip(c, b, "JAB", "STAMP", 5); if (b.mode === "idle" && !b.cur && !b.q.length && (b.vars.heat ?? 0) >= [5, 6, 7][b.phase - 1]) b.q = [{ m: "COOL" }]; },
  onHurt(c, b, by, damage, lvl) { if (holdUlt(b)) return 0; if ((b.cur?.id === "COOL" && b.vars.blown !== b.cur.n) || (b.cur?.id === "U" && b.mode === "rec")) return 2; return b.phase === 1 ? 0.8 : 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.heat = 0; growl(c, 0.4, 2.2); if (to !== 2) return; for (let k = 8; k < 28; k += 5) later(k, () => hiss(c, at, 0.4 + k / 60, 1.8)); later(30, () => { if (!valid(c.boss)) return; put(c, "hv_burst_lava", ground(c.dim, at), b.yaw, 1.5); boom(c, at, 0.5, 2.2); shake(c.dim, at, 0.9, 0.8, 48); }); },
});

// ───────── 서리 거인 (frost_giant) — 「그가 세운 얼음이 그를 막는다」 ─────────
// 1페이즈: 왼손이 빙산에 얼어붙었다. 끌고 다니고, 들어서 떨어뜨린다. 떨어진 자리에 얼음 기둥이 남는다(13초, 세 개까지)
//          배로 미끄러져 오는 것은 막을 수 없다. 기둥 뒤에 서면 그가 기둥을 들이받고 쓰러진다
// 2페이즈(60%): 얼음이 깨져 양손이 풀린다. 전혀 다른 것이 된다: 고드름 쌍검, 스케이트처럼 지나가며 베기. 쌍검을 땅에 박으면 기둥이 선다
// 3페이즈(30%): 「얼어붙은 바다」 — 발밑이 얼음판 여섯 조각이 되고, 셋씩 깨진다. 판이 깔리지 않은 곳이 다음에 설 곳이다
const F = "berg", ice = (c, at, p = 0.6, v = 1.8) => { sound(c.dim, at, "random.glass", p, v, 44); sound(c.dim, at, "dig.stone", p * 0.8, v * 0.8, 40); };
const raise = (c, b, at) => { const R = (b.vars.ice ??= []), g = ground(c.dim, at), k = { g, e: put(c, "hv_pillar", g, Math.random() * 360, 1) }; R.push(k); while (R.length > 3) gone(R.shift().e); later(250, () => { const i = R.indexOf(k); if (i >= 0) R.splice(i, 1); }); ice(c, g, 0.5, 1.6); };
const crash = (c, b, k) => { const R = b.vars.ice ?? [], i = R.indexOf(k); if (i >= 0) R.splice(i, 1); gone(k.e); put(c, "hv_burst_berg", k.g, Math.random() * 360, 1.1); ice(c, k.g, 0.4, 2.6); boom(c, k.g, 0.7, 2); shake(c.dim, k.g, 0.8, 0.6, 40); };
const floe = (c, b, at, yaw, size, pct, tell, live) => { const g = ground(c.dim, at); put(c, "hv_floe", g, yaw, size); ice(c, g, 1.3, 1); later(14, () => live() && ice(c, g, 1.6, 0.8)); later(22, () => { if (!live()) return; ice(c, g, 0.6, 1.8); shake(c.dim, g, 0.35, 0.25, 28); cast(c, b, g, dirOf(yaw), ["cone", 9.6 * size, 60], pct, { tell, kb: 0.5, up: 0.7 }); }); };
const blade = (h, r, dmg, o) => [{ t: 0, len: 3, follow: true, shape: ["cone", r, 140], dmg, kb: 0.6, up: 0.2, fx: (c, at, d, b) => { put(c, `hv_sweep_berg_${h}`, ground(c.dim, c.boss.location), b.yaw, r / 4.7); swish(c, at, 1.1); sound(c.dim, at, "random.glass", 1.5, 0.6, 24); }, ...o }];
defineBoss2("frost_giant", {
  ...FORM, phaseAnim: { 3: "shelf" }, phaseLen: { 2: 68, 3: 40 }, radius: 1.2, height: 5, rest: [22, 15, 14],
  hints: { SLIDE: "얼음 기둥 뒤에 서면 그가 들이받고 쓰러집니다" },
  moves: {
    ...steps(3.6),
    HAUL: W("빙산 끌기", "haul", 22, { strong: true, melee: true, link: 5, rec: 26, onAct(c, b, cur) { lunge(c, b, cur, 2.2, 3); }, hits: swing(F, "l", 5.4, 14, { kb: 1.4 }) }),
    DROP: W("빙산 떨구기", "drop", 25, { strong: true, link: 12, rec: 32, onAct(c, b, cur) { later(3, () => valid(c.boss) && raise(c, b, fwd(cur.at, cur.dir, 6))); }, hits: slam(F, 18, 7.6, 3) }),
    SHELF: W("얼음 선반", "shelf", 20, { strong: true, act: 10, link: 5, rec: 24, onAct(c, b, cur) { boom(c, cur.at, 0.8, 1); floe(c, b, cur.at, b.yaw, 1, 15, "white", () => valid(c.boss)); } }),
    SLIDE: W("배로 미끄러지기", "slide", 26, { tell: "red", strong: true, act: 20, link: 10, rec: 34, onWu: (c) => growl(c, 0.7, 1.4),
      onAct(c, b, cur) {
        const hit = new Set(), len = Math.max(12, Math.min(18, gap(c) + 5)); put(c, "hv_prow", ground(c.dim, cur.at), b.yaw, 1); swish(c, cur.at, 0.4); sound(c.dim, cur.at, "dig.snow", 0.4, 2.4, 40);
        glide(c, b, fwd(cur.at, cur.dir, len), 17, 0, null, () => {
          if (b.cur !== cur) return false; const o = c.boss.location;
          for (const k of b.vars.ice ?? []) if (dist2(k.g, fwd(o, cur.dir, 1.6)) < 2.4) { crash(c, b, k); growl(c, 0.9, 1.8); fall(c, b, "STUN", 45); return false; }
          for (const p of combatants(c.dim, o, 6)) if (!hit.has(p.id) && inShape(p, ["line", 4.6, 3], o, cur.dir)) { hit.add(p.id); if (strike(c, b, p, 20, { tell: "red", strong: true, kb: 2, up: 0.5 })) hint(c, p, "SLIDE"); }
          return true;
        });
      } }),
    STUN: { name: "들이받음", tell: "none", noTurn: true, strong: true, armor: true, anim: "down", wu: 2, lead: 2, act: 64, link: 6, rec: 14 },
    SPIN: W("휘돌기", "spin", 14, { noTurn: true, act: 8, hits: spin(F, 5.4, 12) }),
    CUT1: W("고드름 베기", "cut1", 13, { melee: true, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 3, 2.8, 3); }, hits: blade("r", 5.4, 10) }),
    CUT2: W("이어 베기", "cut2", 8, { melee: true, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.8, 3); }, hits: blade("l", 5.4, 10) }),
    CUT3: W("엇갈려 내려 베기", "cut3", 15, { strong: true, link: 8, rec: 26, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3, 2); later(3, () => valid(c.boss) && raise(c, b, fwd(c.boss.location, cur.dir, 5.6))); }, hits: slam(F, 16, 6.8, 2.6) }),
    SKATE: W("스쳐 베기", "skate", 15, { act: 11, link: 4, rec: 18, onAct(c, b, cur) { const s = (b.vars.s = -(b.vars.s ?? 1)), len = Math.min(15, gap(c) + 4.5), hit = new Set(); swish(c, cur.at, 1); put(c, "hv_sweep_berg_r", ground(c.dim, cur.at), b.yaw, 1.1); glide(c, b, fwd(fwd(cur.at, cur.dir, len), side(cur.dir, s), 1.8), 9, 0, null, () => { if (b.cur !== cur) return false; for (const p of combatants(c.dim, c.boss.location, 6)) if (!hit.has(p.id) && inShape(p, ["circle", 3.4], c.boss.location, cur.dir)) { hit.add(p.id); strike(c, b, p, 12, { tell: "white", strong: false, kb: 0.6, up: 0.2 }); } return true; }); } }),
    U: { name: "얼어붙은 바다", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 138, rec: 44,
      onWu(c, b, cur) { growl(c, 0.45, 2.4); for (const k of b.vars.ice ?? []) gone(k.e); b.vars.ice = []; const at = { ...c.boss.location }, a0 = b.yaw + 30, live = () => alive(c, b, cur), on = []; let q = Math.random() < 0.5 ? 0 : 1; for (let i = 0; i < 4; i++) { on.push(q); q = i === 1 || Math.random() < 0.75 ? 1 - q : q; } b.vars.sea = { a0, on }; on.forEach((o, i) => later(14 + 28 * i, () => { if (!live()) return; for (let j = 0; j < 3; j++) floe(c, b, at, a0 + 60 * o + 120 * j, 1.4, 15, "red", live); })); },
      onAct(c, b, cur) {
        later(119, () => { if (!alive(c, b, cur)) return; aim(c, b); growl(c, 0.6, 2.2); const k = Math.min(18, gap(c) - 2.6); if (k > 0.4) glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? cur.at).y }, 12, 3.4, null, () => b.cur === cur); });
        later(132, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_berg", g, b.yaw, 1.7); ice(c, g, 0.4, 2.6); boom(c, g, 0.4, 2.4); shake(c.dim, g, 1, 0.8, 48); land(c, b, g, 5.8, 26, { tell: "red", kb: 2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["HAUL", "DROP"], max: 6.4, w: 2.4 }, { seq: ["DROP"], max: 8, w: 1.6 }, { seq: ["HAUL", "SPIN"], max: 6.4, w: 1.8 }, { seq: ["HAUL", "SHELF"], max: 6.4, w: 2 }, { seq: ["DROP", "BACK", "SLIDE"], max: 7, w: 2 }, { seq: ["SHELF", "NEAR", "HAUL"], min: 4, w: 2.2 }, { seq: ["SLIDE"], min: 7, max: 18, w: 2, when: (c, b) => (b.vars.ice ?? []).length > 0 }, { seq: ["NEAR", "HAUL"], min: 6, w: 1.6 }],
    2: [{ seq: ["CUT1", "CUT2"], max: 6.4, w: 2.4 }, { seq: ["CUT1", "CUT2", "CUT3"], max: 6.4, w: 2.6 }, { seq: ["CUT1", { m: "CUT2", d: 7 }, "CUT1"], max: 6.4, w: 1.6 }, { seq: ["SKATE", "CUT1", "CUT2"], max: 14, w: 2.4 }, { seq: ["SKATE", "SHELF", "CUT1"], min: 4, max: 14, w: 1.8 }, { seq: ["CUT3", "BACK", "SLIDE"], max: 7, w: 1.8 }, { seq: ["SLIDE"], min: 7, max: 18, w: 1.6 }, { seq: ["NEAR", "CUT1", "CUT2"], min: 6, w: 1.4 }],
    3: [{ seq: ["CUT1", "CUT2", "CUT1", "CUT2", "CUT3"], max: 6.4, w: 2.8 }, { seq: ["SKATE", "SKATE", "SKATE", "CUT3"], max: 14, w: 2.4 }, { seq: ["SHELF", "SKATE", "CUT1", "CUT2"], max: 12, w: 2 }, { seq: ["CUT1", "CUT2", "SPIN", { m: "CUT3", d: 5 }], max: 6.4, w: 2 }, { seq: ["CUT3", "SLIDE"], max: 7, w: 1.8 }, { seq: ["SLIDE", "SKATE", "CUT1"], min: 6, max: 18, w: 1.8 }, { seq: ["SKATE", "SKATE", "CUT1", "CUT2"], min: 9, w: 1.4 }],
  },
  reactions: { guard: { after: 34, cd: 200, seq: (c, b) => (b.phase === 1 ? ["SHELF"] : ["SLIDE"]) }, behind: { after: 24, cd: 90, seq: ["SPIN"] }, flee: { after: 20, cd: 140, seq: (c, b) => (b.phase === 1 ? ["SLIDE"] : ["SKATE", "CUT1"]) }, far: { after: 90, cd: 200, seq: (c, b) => (b.phase === 1 ? ["SLIDE"] : ["SKATE", "SKATE", "CUT1"]) } },
  tick(c, b) { sip(c, b, b.phase === 1 ? "HAUL" : "CUT1", b.phase === 1 ? "SLIDE" : "SKATE", 6); },
  onHurt(c, b, by, damage, lvl) { if (holdUlt(b)) return 0; if (b.cur?.id === "STUN") return 1.8; return ((b.cur?.id === "DROP" || b.cur?.id === "CUT3") && b.mode === "rec" && lvl >= 3 ? 2 : 1); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; growl(c, 0.5, 2.2); if (to !== 2) return; [9, 17, 25].forEach((k) => later(k, () => { ice(c, at, 0.5 + k / 50, 2); shake(c.dim, at, 0.3, 0.15, 20); })); later(30, () => { if (!valid(c.boss)) return; put(c, "hv_burst_berg", ground(c.dim, at), b.yaw, 1.5); ice(c, at, 0.35, 2.8); shake(c.dim, at, 0.9, 0.8, 48); }); },
  onDeath(c, b) { for (const k of b.vars.ice ?? []) gone(k.e); },
});

// ───────── 도올 (taowu) — 「피하면 빨라진다. 정면에서 받아쳐야 멈춘다」 ─────────
// 돌진: 앞발로 땅을 긁으면 온다. 받아치면 그 자리에 멎고 한참 비틀거린다. 비키면 곧바로 돌아서 다시 온다(1페이즈 둘 · 그 뒤로 셋). 돌아서는 사이에 옆구리를 한두 번 칠 수 있고, 다 비켜 내면 숨이 차서 멈춘다
//       지나간 고랑은 뒤늦게 터진다: 지나간 자리로 돌아가지 말 것
// 1페이즈: 멧돼지. 엄니로 좌우를 훑고, 밑에서 떠 올리고, 뒤에 서면 찬다
// 2페이즈(60%): 갈기가 선다. 고양이였다: 웅크렸다 덮치고, 가시를 털어 사방에 박는다(붙어 있으면 맞지 않는다), 바위를 떠 던진다
// 3페이즈(30%): 가죽이 갈라져 속이 비친다. 뿔과 엄니가 자란다. 발을 구르면 땅속에서 엄니가 줄지어 솟는다. 「만겁의 돌진」 — 네 번. 한 번이라도 받아치면 끝난다
const T = "fury", MOST = [2, 3, 3], WILD = 4, hoof = (c, at, v = 1.4) => { sound(c.dim, at, "mob.horse.gallop", 0.45, v, 40); sound(c.dim, at, "dig.gravel", 0.5, v, 32); };
/** 땅속의 엄니: at 에서 17블록, 한 쌍에 2틱씩 */
const gore = (c, b, at, yaw, pct, tell) => { const d = dirOf(yaw), g = ground(c.dim, at), hit = new Set(); put(c, "hv_gore", g, yaw, 1); boom(c, g, 0.6, 1.6); shake(c.dim, g, 0.6, 0.6, 40); for (let i = 0; i < 6; i++) later(1 + 2 * i, () => { if (!valid(c.boss)) return; const o = fwd(g, d, 1.9 + 2.75 * i); sound(c.dim, o, "dig.stone", 0.5 + 0.05 * i, 1.6, 32); for (const p of combatants(c.dim, o, 7)) { if (hit.has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z; if (Math.abs(x * d.x + z * d.z) < 1.8 && Math.abs(x * d.z - z * d.x) < 2.1 + 0.2 * i && Math.abs(p.location.y - g.y) < 3) { hit.add(p.id); strike(c, b, p, pct, { tell, strong: true, kb: 0.7, up: 0.8, from: o }); } } }); };
/** 돌진: 20틱(15틱 달리고 미끄러진다). 앞을 받아치면 onParry 가 멈춘다 */
function rush(c, b, cur) {
  const v = b.vars, hit = new Set(), len = Math.max(12, Math.min(20, gap(c) + 6)), from = ground(c.dim, cur.at), u = !!v.wild; let struck = false; growl(c, 0.8, 1.6);
  const prow = put(c, "hv_prow", from, b.yaw, 1.3), trail = put(c, "hv_furrow", from, b.yaw, len / 14.75), run = glide(c, b, fwd(cur.at, cur.dir, len), 15, 0, null, (i) => {
    if (b.cur !== cur) { gone(prow); return false; } const o = c.boss.location; if (i % 3 === 1) { hoof(c, o); shake(c.dim, o, 0.3, 0.12, 24); } try { prow?.teleport(fwd(o, cur.dir, 2.6), { rotation: { x: 0, y: b.yaw } }); } catch {}
    for (const p of combatants(c.dim, o, 8)) if (!hit.has(p.id) && inShape(p, ["line", 5.6, 3.8], o, cur.dir)) { hit.add(p.id); if (strike(c, b, p, u ? 20 : 18, { tell: "white", strong: true, kb: 2, up: 0.7 })) { struck = true; hint(c, p, "CHARGE"); } } return true;
  });
  const real = Math.hypot(run.end.x - from.x, run.end.z - from.z), dir = { ...cur.dir }; later(16, () => gone(prow));
  later(31, () => { if (!valid(c.boss) || real < 3) return; boom(c, fwd(from, dir, real / 2), 0.7, 1.6); shake(c.dim, from, 0.5, 0.4, 36); for (const p of combatants(c.dim, from, real + 3)) if (inShape(p, ["line", real, 2.6], from, dir)) strike(c, b, p, 14, { tell: "white", strong: true, kb: 0.4, up: 0.9 }); });
  later(18, () => { if (b.cur !== cur) return; v.run = (v.run ?? 0) + 1; const most = u ? WILD : MOST[b.phase - 1]; if (struck && !u) { v.run = 0; b.q = b.phase === 3 ? [{ m: "POUNCE" }] : []; } else if (v.run < most) b.q = [{ m: v.run % 2 ? "CHARGE2" : "CHARGE3" }]; else { v.run = 0; v.wild = false; b.q = [{ m: "PANT" }]; } });
}
const charging = (id) => id === "CHARGE" || id === "CHARGE2" || id === "CHARGE3";
/** 무너지는 땅: 덮치기 · 구르기 · 변신. 갈라진 여덟 줄이 비친다 */
const quake = (r, dmg) => [{ t: 0, len: 2, shape: ["circle", r], dmg, kb: 1.5, up: 0.6, fx: (c, at, d, b) => { put(c, "hv_quake", ground(c.dim, at), b.yaw, r / 7.6); boom(c, at, 0.45, 2.2); shake(c.dim, at, 0.9, 0.6, 48); } }];
const tusk = (h, r, dmg) => swing(T, h, r, dmg, { shape: ["cone", r, 130], kb: 1.3, up: 0.45 });
defineBoss2("taowu", {
  ...FORM, forms: 3, downAnim: "reel", phaseAnim: { 3: "roar" }, phaseLen: { 2: 68, 3: 54 }, radius: 2.4, height: 5.4, rest: [18, 14, 12],
  hints: { CHARGE: "피할수록 다시 옵니다. 정면에서 받아치면 멈춥니다" },
  moves: {
    ...steps(5.4),
    HOOK: W("엄니 훑기", "hook", 13, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 3, 4.6); }, hits: tusk("r", 7.2, 14) }),
    HOOK2: W("되훑기", "hook2", 9, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 4.6); }, hits: tusk("l", 7.2, 14) }),
    TOSS: W("떠 올리기", "toss", 20, { strong: true, melee: true, link: 8, rec: 28, onAct(c, b, cur) { lunge(c, b, cur, 3, 4.4, 3); }, hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 7, 70], dmg: 18, kb: 0.4, up: 1.15, fx: (c, at, d, b) => { put(c, "hv_crack_fury", ground(c.dim, fwd(at, d, 2)), b.yaw, 0.7); boom(c, at, 0.9, 1.2); swish(c, at, 0.5); } }] }),
    FLING: W("바위 떠 던지기", "toss", 20, { strong: true, act: 14, link: 6, rec: 24, onAct(c, b) { const p = c.target; if (!p || !valid(p)) return; put(c, "hv_burst_fury", ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 4.6)), b.yaw, 0.6); hurl(c, b, "hv_chunk_fury", T, { ...p.location }, 12, 3.6, 17); } }),
    KICK: W("뒷발질", "kick", 9, { noTurn: true, act: 5, link: 6, rec: 18, onAct(c, b, cur) { const o = c.boss.location, d = { x: -cur.dir.x, y: 0, z: -cur.dir.z }; swish(c, o, 0.6); boom(c, fwd(o, d, 4), 1.1, 0.8); put(c, "hv_crack_earth", ground(c.dim, fwd(o, d, 2)), b.yaw + 180, 0.55); cast(c, b, o, d, ["cone", 6.4, 90], 15, { tell: "white", strong: false, kb: 2, up: 0.5 }); } }),
    SPIN: W("꼬리 휘돌리기", "whirl", 15, { noTurn: true, act: 9, link: 5, rec: 22, hits: spin(T, 7.6, 14) }),
    CHARGE: W("돌진", "charge", 28, { strong: true, act: 20, link: 14, rec: 26, onWu(c, b, cur) { b.vars.run = 0; growl(c, 0.6, 1.2); [9, 19].forEach((t) => later(t, () => alive(c, b, cur) && hoof(c, c.boss.location, 2))); }, onAct: rush }),
    CHARGE2: W("되돌아 돌진", "charge2", 15, { strong: true, act: 20, link: 14, rec: 26, onWu: (c) => hoof(c, c.boss.location, 2), onAct: rush }),
    CHARGE3: W("되돌아 돌진", "charge3", 15, { strong: true, act: 20, link: 14, rec: 26, onWu: (c) => hoof(c, c.boss.location, 2), onAct: rush }),
    REEL: { name: "멎었다", tell: "none", noTurn: true, strong: true, armor: true, anim: "reel", wu: 2, lead: 2, act: 60, link: 4, rec: 10 },
    PANT: { name: "숨이 차다", tell: "none", noTurn: true, strong: true, armor: true, anim: "reel", wu: 2, lead: 2, act: 40, link: 4, rec: 8, onAct: (c) => sound(c.dim, c.boss.location, "mob.ravager.stun", 0.6, 2, 40) },
    SHAKE: W("가시 털기", "shake", 22, { strong: true, noTurn: true, act: 10, link: 8, rec: 26, onWu: (c, b, cur) => { for (let t = 4; t < 20; t += 5) later(t, () => alive(c, b, cur) && sound(c.dim, c.boss.location, "random.bow", 0.5 + t / 40, 1, 32)); },
      onAct(c, b, cur) { const g = ground(c.dim, cur.at), hit = new Set(); put(c, "hv_quills", g, b.yaw, 1.45); swish(c, g, 1.2); [[3, 3.6, 5.4], [5, 5.4, 8], [6, 8, 10.6]].forEach(([t, r0, r1]) => later(t, () => { if (!valid(c.boss)) return; sound(c.dim, g, "random.bowhit", 0.6, 1.8, 36); for (const p of combatants(c.dim, g, 13)) if (!hit.has(p.id) && inShape(p, ["arc", r1, 360, r0, 3], g, cur.dir)) { hit.add(p.id); strike(c, b, p, 17, { tell: "white", strong: true, kb: 0.8, up: 0.3, from: g }); } })); } }),
    STOMP: W("일어서 구르기", "stomp", 26, { strong: true, act: 14, link: 10, rec: 30, onWu: (c) => growl(c, 0.6, 1.6), hits: quake(6.6, 20), onAct(c, b, cur) { if (b.phase === 3) [-28, 28, 0].forEach((a, i) => later(3 + 3 * i, () => alive(c, b, cur) && gore(c, b, fwd(cur.at, dirOf(b.yaw + a), 3), b.yaw + a, 17, "white"))); } }),
    POUNCE: W("덮치기", "pounce", 30, { strong: true, link: 8, rec: 28, onWu(c, b, cur) { sound(c.dim, c.boss.location, "mob.ravager.roar", 1.1, 0.8, 32); pounce(c, b, cur, 30, 11, 3.4); }, hits: quake(6, 21) }),
    U: { name: "만겁의 돌진", title: true, tip: "받아쳐라", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 30, link: 4, rec: 10,
      onAct(c, b, cur) {
        const g = ground(c.dim, cur.at); growl(c, 0.35, 3); put(c, "hv_quake", g, b.yaw, 1.15); shake(c.dim, g, 1, 1.4, 64); land(c, b, g, 7, 14, { tell: "red", kb: 2.4, up: 0.5 });
        b.vars.wild = true; [0, 120, 240].forEach((a, i) => later(8 + 3 * i, () => alive(c, b, cur) && gore(c, b, fwd(cur.at, dirOf(b.yaw + a), 3.4), b.yaw + a, 15, "red"))); later(28, () => { if (b.cur === cur) b.q = [{ m: "CHARGE" }]; });
      } },
  },
  combos: {
    1: [{ seq: ["HOOK", "HOOK2"], max: 8.4, w: 2.4 }, { seq: ["HOOK", "HOOK2", "TOSS"], max: 8.4, w: 2 }, { seq: ["TOSS"], max: 8, w: 1.8 }, { seq: ["STOMP"], max: 8, w: 1.6 }, { seq: ["HOOK", "STOMP"], max: 8.4, w: 1.6 }, { seq: ["BACK", "CHARGE"], max: 8, w: 1.8 }, { seq: ["CHARGE"], min: 6, w: 3 }, { seq: ["NEAR", "TOSS"], min: 7, w: 1.4 }],
    2: [{ seq: ["HOOK", "HOOK2", "SHAKE"], max: 8.4, w: 2.6 }, { seq: ["HOOK", { m: "HOOK2", d: 8 }, "TOSS"], max: 8.4, w: 2 }, { seq: ["STOMP", "SHAKE"], max: 8, w: 1.6 }, { seq: ["BACK", "POUNCE", "HOOK"], max: 9, w: 2 }, { seq: ["POUNCE", "HOOK2"], min: 6, max: 18, w: 2 }, { seq: ["FLING", "CHARGE"], min: 7, w: 2.4 }, { seq: ["CHARGE"], min: 6, w: 2.4 }],
    3: [{ seq: ["HOOK", "HOOK2", "HOOK", "TOSS"], max: 8.4, w: 2.6 }, { seq: ["HOOK", "HOOK2", "STOMP"], max: 8.4, w: 2.4 }, { seq: ["SHAKE", "POUNCE"], max: 9, w: 2 }, { seq: ["POUNCE", { m: "POUNCE", d: 6 }, "SPIN"], min: 5, max: 18, w: 2 }, { seq: ["TOSS", "STOMP"], max: 8, w: 2 }, { seq: ["FLING", "FLING", "CHARGE"], min: 7, w: 2.2 }, { seq: ["CHARGE"], min: 5, w: 2.4 }],
  },
  reactions: { guard: { after: 34, cd: 200, seq: ["TOSS"] }, behind: { after: 20, cd: 80, seq: () => (Math.random() < 0.6 ? ["KICK"] : ["SPIN"]) }, flee: { after: 16, cd: 120, seq: ["CHARGE"] }, far: { after: 70, cd: 160, seq: (c, b) => (b.phase === 1 ? ["CHARGE"] : ["FLING", "CHARGE"]) } },
  tick(c, b) { sip(c, b, "HOOK2", b.phase === 1 ? "CHARGE" : "POUNCE", 8); },
  onParry(c, b) {
    if (!charging(b.cur?.id)) return; const at = fwd(c.boss.location, dirOf(b.yaw), 3.4), g = ground(c.dim, at); put(c, "hv_burst_fury", g, b.yaw, 1.2); boom(c, g, 0.8, 2.2); sound(c.dim, g, "random.anvil_land", 0.5, 2.4, 56); sound(c.dim, g, "mob.ravager.stun", 0.7, 2, 48); shake(c.dim, g, 0.9, 0.6, 40);
    const fast = b.cur.id !== "CHARGE"; b.vars.run = 0; b.vars.wild = false; fall(c, b, "REEL", (fast ? 48 : 36) - 22);      // 받아친 값 22 는 엔진이 더한다. 빨라진 것을 받아칠수록 크다
  },
  onHurt(c, b, by, damage, lvl) { if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "REEL") return 2; if (id === "PANT") return 1.6; return fromBehind(c, b, by) ? 1 : 0.8; },
  onGroggy(c, b) { b.vars.run = 0; b.vars.wild = false; },
  onPhase(c, b, to) {
    const at = { ...c.boss.location }; b.vars.run = 0; b.vars.wild = false; growl(c, 0.45, 2.6);
    if (to === 2) later(32, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_quake", g, b.yaw, 1); put(c, "hv_quills", g, b.yaw, 1); growl(c, 0.35, 3); shake(c.dim, g, 1, 1, 56); });
    else { [4, 9, 14].forEach((t) => later(t, () => sound(c.dim, at, "dig.stone", 0.35 + t / 40, 2.4, 44))); later(20, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_quake", g, b.yaw, 1.25); put(c, "hv_burst_lava", g, b.yaw + 30, 1.2); [0, 90, 180, 270].forEach((a) => put(c, "hv_crack_fury", fwd(g, dirOf(b.yaw + a + 45), 3), b.yaw + a + 45, 1.2)); growl(c, 0.3, 3); boom(c, g, 0.4, 2.6); shake(c.dim, g, 1, 1.4, 64); }); }
  },
});
