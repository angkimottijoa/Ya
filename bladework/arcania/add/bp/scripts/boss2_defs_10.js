// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈연타〉 묶음 둘째 (docs/arcania/boss_redesign.md): 타락한 성기사(56) · 혼돈의 왕 카오스(120)
//   치는 틱(wu)은 tools/oathmoves.py 의 WU 와 같아야 한다(tools/sim/boss2_oath.mjs 가 지킨다). 몸은 tools/oath.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, setAnim, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, fromBehind, land, boom, swish, alive, swing, slam, spin, crater, holdUlt, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 2); if (b.cur) endMove(c, b); else if (b.mode === "idle") b.next = 0; };
const lies = (name, anim, act, o) => ({ name, tell: "none", noTurn: true, strong: true, armor: true, anim, wu: 2, lead: 2, act, link: 4, rec: 10, ...o });
const talk = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: o.behind }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });

// ───────── 타락한 성기사 (fallen_knight) — 「서약 앞에서는 치지 마라. 날개가 있던 자리로 돌아가라」 ─────────
// 평타: 한 번, 되돌려 한 번, 그리고 오래 들고 있는 내려찍기. 박자가 엇갈린다
// 〈서약〉: 칼을 땅에 꽂고 고개를 숙인다. 돌아보지 않는다. 앞에서 치면 되받아치고, 등을 치면 돌껍질이 깨진다(자세 45, 그 뒤 2배). 내버려 두면 자세를 되찾는다
// 2페이즈(60%): 칼을 버리고 제 등에서 날개뼈 둘을 뽑는다. 다섯까지 잇는다. 손을 들면 뼈가 하나 떨어지고, 조금 뒤 빛으로 터진다
// 3페이즈(30%): 「일곱 날개뼈」 — 네가 서 있던 자리마다 떨어져 박힌다. 다 모이면 한꺼번에 터진다: 한쪽에 몰아 두고 빠져나와라. 마지막에 그가 온다
const V = "vow", bell = (c, p = 0.7, v = 1.6) => { sound(c.dim, c.boss.location, "block.bell.hit", p, v, 48); }, stone = (c, at, p = 0.7, v = 1.6) => sound(c.dim, at, "dig.stone", p, v, 32);
/** 날개뼈 하나: 0.8초 뒤 떨어져 박힌다 */
function drop(c, b, at, pct, live, tell = "white") {
  const g = ground(c.dim, at), k = { g, e: put(c, "hv_wingbone", g, Math.random() * 360, 1), down: now() + 16 }; (b.vars.wb ??= []).push(k); swish(c, g, 1.6);
  later(16, () => { if (!live()) return; stone(c, g, 0.6, 2); shake(c.dim, g, 0.4, 0.25, 24); land(c, b, g, 1.9, pct, { tell, kb: 0.8 }); }); return k;
}
/** 박힌 뼈가 빛으로 터진다 */
function judge(c, b, k, pct, tell = "white") {
  const l = b.vars.wb ?? []; if (!l.includes(k)) return; l.splice(l.indexOf(k), 1); gone(k.e); put(c, "hv_judge", k.g, Math.random() * 360, 1); sound(c.dim, k.g, "random.glass", 0.6, 2, 40); boom(c, k.g, 1.1, 1.2); shake(c.dim, k.g, 0.4, 0.3, 28); land(c, b, k.g, 2.7, pct, { tell, kb: 1.1, up: 0.5 });
}
const sweepClear = (b) => { for (const k of b.vars.wb ?? []) gone(k.e); b.vars.wb = []; };
const blade = (h, pct, o) => swing(V, h, 5, pct, { shape: ["cone", 5, 140], kb: 0.45, up: 0.15, ...o });
defineBoss2("fallen_knight", {
  ...FORM, phaseAnim: { 3: "cast" }, radius: 1.1, height: 4.7, rest: [13, 9, 7],
  hints: { COUNTER: "서약 중에는 정면을 치지 말고 등 뒤로 돌아가세요", OVER: "오래 들고 있다가 내려칩니다. 내려올 때 피하세요", CAST: "떨어진 날개뼈는 곧 터집니다" },
  moves: {
    ...steps(3.8),
    CUT1: W("한 번", "cut1", 14, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 2.8); }, hits: blade("r", 10) }),
    CUT2: W("되돌려 한 번", "cut2", 9, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.2, 2.8); }, hits: blade("l", 10) }),
    CUT3: W("왼손으로", "cut3", 9, { melee: true, chain: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.2, 2.8); }, hits: blade("l", 9) }),
    OVER: W("심판", "over", 26, { strong: true, melee: true, link: 6, rec: 25, onWu: (c, b, cur) => later(12, () => alive(c, b, cur) && bell(c, 0.9, 0.8)), onAct(c, b, cur) { lunge(c, b, cur, 2, 3, 2); }, hits: slam(V, 19, 7, 2) }),
    LUNGE: W("꿰뚫기", "lunge", 16, { strong: true, act: 9, link: 6, rec: 25, onAct(c, b, cur) { swish(c, cur.at, 0.7); glide(c, b, fwd(cur.at, cur.dir, Math.max(5, Math.min(12, gap(c) + 2))), 8); }, hits: [{ t: 0, len: 8, follow: true, shape: ["line", 3.8, 1.3], dmg: 16, kb: 1.2, up: 0.3, fx: (c, at, d, b) => put(c, "hv_crack_vow", ground(c.dim, at), b.yaw, 0.85) }] }),
    SPIN: W("날개처럼 돌기", "spin", 12, { noTurn: true, link: 5, hits: spin(V, 5, 12) }),
    VOW: { name: "서약", tell: "green", noTurn: true, strong: true, armor: true, anim: "vow", wu: 10, lead: 10, act: 54, link: 4, rec: 12, onWu: (c, b, cur) => { b.vars.vow = null; later(9, () => alive(c, b, cur) && (stone(c, cur.at ?? c.boss.location, 0.6, 1.6), bell(c, 0.5, 1.6))); },
      onAct(c, b, cur) { for (let t = 1; t < 54; t += 2) later(t, () => { if (!alive(c, b, cur) || !b.vars.vow) return; const w = b.vars.vow; b.vars.vow = null; fall(c, b, w === "back" ? "CRACKED" : "COUNTER", w === "back" ? 45 : 0); if (w === "back" && valid(c.boss)) { const g = ground(c.dim, c.boss.location); put(c, "hv_burst_vow", g, b.yaw, 1); sound(c.dim, g, "random.glass", 0.5, 2.4, 40); stone(c, g, 0.5, 2.4); shake(c.dim, g, 0.7, 0.4, 32); } }); },
      onRec(c, b) { b.posture = Math.min(b.postureMax, b.posture + 24); bell(c, 1.2, 1); } },
    COUNTER: W("되받아치기", "counter", 6, { tell: "red", strong: true, link: 6, rec: 20, onAct(c, b, cur) { aim(c, b); cur.dir = dirOf(b.yaw); lunge(c, b, cur, 3, 2.6, 2); }, hits: [{ t: 0, len: 3, follow: true, aim: true, shape: ["cone", 5, 130], dmg: 16, kb: 1.4, up: 0.7, fx: (c, at, d, b) => { put(c, "hv_crack_vow", ground(c.dim, at), b.yaw, 0.7); swish(c, at, 0.8); } }] }),
    CRACKED: lies("돌껍질이 깨졌다", "down", 66),
    CROSS: W("두 뼈로 가르기", "cross", 17, { strong: true, melee: true, link: 5, rec: 23, onAct(c, b, cur) { lunge(c, b, cur, 2.8, 2.8); }, hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 5.6, 150], dmg: 17, kb: 1.4, up: 0.4, fx: (c, at, d, b) => { const g = ground(c.dim, c.boss.location); put(c, "hv_sweep_vow_r", g, b.yaw, 1.1); put(c, "hv_sweep_vow_l", g, b.yaw, 1.1); swish(c, at, 0.6); } }] }),
    CAST: W("손을 든다", "cast", 18, { act: 5, link: 4, rec: 18, onWu: (c) => bell(c, 1.3, 1.2), onAct(c, b, cur) { const p = c.target; if (!p || !valid(p)) return; const k = drop(c, b, p.location, 11, () => valid(c.boss)); later(46, () => valid(c.boss) && b.phase > 1 && judge(c, b, k, 13)); } }),
    REEL: lies("힘이 다했다", "down", 60),
    U: { name: "일곱 날개뼈", title: true, tip: "뼈를 한쪽에 몰아 두고 빠져나오세요", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 148, rec: 20, onWu: (c, b) => { sweepClear(b); bell(c, 0.4, 2.6); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), bones = []; for (let i = 0; i < 7; i++) later(Math.max(1, 12 * i), () => { const p = c.target; if (!live() || !p || !valid(p)) return; bell(c, 0.8 + 0.08 * i, 1.2); bones.push(drop(c, b, p.location, 12, live, "red")); });
        [90, 98, 104].forEach((t, i) => later(t, () => live() && bell(c, 0.5 + 0.1 * i, 2.2)));
        later(108, () => { if (live()) bones.forEach((k, i) => later(1 + i, () => valid(c.boss) && judge(c, b, k, 24, "red"))); });
        later(122, () => live() && aim(c, b)); later(133, () => { if (!live()) return; aim(c, b); swish(c, c.boss.location, 0.6); const o = c.boss.location; glide(c, b, { ...fwd(o, dirOf(b.yaw), Math.max(0, Math.min(14, gap(c) - 3))), y: ground(c.dim, c.target?.location ?? o).y }, 6, 1.6); });
        later(140, () => { if (!live()) return; const o = c.boss.location, d = dirOf(b.yaw), g = ground(c.dim, o); put(c, "hv_crack_vow", g, b.yaw, 1); put(c, "hv_burst_vow", ground(c.dim, fwd(o, d, 2.6)), b.yaw, 1); boom(c, g, 0.6, 2); shake(c.dim, g, 0.8, 0.5, 36); for (const p of combatants(c.dim, o, 9)) if (inShape(p, ["line", 6.6, 2.4], o, d)) strike(c, b, p, 22, { tell: "red", strong: true, kb: 1.5, up: 0.5 }); });
      } },
  },
  combos: {
    1: [{ seq: ["CUT1", "CUT2", "OVER"], max: 6.4, w: 3 }, { seq: ["CUT1", "CUT2"], max: 6.4, w: 1.6 }, { seq: ["CUT1", "OVER"], max: 6.4, w: 1.6 }, { seq: ["LUNGE"], min: 5, max: 12, w: 2.4 }, { seq: ["VOW"], max: 9, w: 2.2 }, { seq: ["NEAR", "CUT1", "CUT2"], min: 6, w: 2 }, { seq: ["SIDE", "LUNGE"], min: 3, w: 1.4 }],
    2: [{ seq: ["CUT1", "CUT3", "CUT2", "CROSS"], max: 6.4, w: 2.6 }, { seq: ["CUT1", "CUT3", "CUT1", { m: "CROSS", d: 8 }], max: 6.4, w: 2 }, { seq: ["CAST", "LUNGE"], min: 4, w: 2.4 }, { seq: ["BACK", "CAST", "CUT1"], max: 6, w: 1.6 }, { seq: ["LUNGE", "CUT3"], min: 5, max: 12, w: 2 }, { seq: ["VOW"], max: 9, w: 1.8 }, { seq: ["NEAR", "CUT1", "CUT3", "CROSS"], min: 6, w: 2 }],
    3: [{ seq: ["CUT1", "CUT3", "CUT2", "CUT3", "CROSS"], max: 6.4, w: 2.6 }, { seq: ["CUT1", "CUT3", { m: "OVER", d: 6 }], max: 6.4, w: 2 }, { seq: ["CAST", "CAST", "LUNGE"], min: 4, w: 2.2 }, { seq: ["LUNGE", "CUT3", "CROSS"], min: 5, max: 12, w: 2 }, { seq: ["VOW"], max: 9, w: 1.8 }, { seq: ["BACK", "CAST", "LUNGE"], max: 6, w: 1.6 }, { seq: ["NEAR", "CUT1", "CUT3", "CROSS"], min: 6, w: 2 }],
  },
  reactions: talk({ guard: ["OVER"], behind: ["SPIN"], flee: ["NEAR", "LUNGE"], far: ["NEAR", "LUNGE"] }),
  tick(c, b) { sip(c, b, "COUNTER", "LUNGE", 5); },
  onHurt(c, b, by) {
    if (holdUlt(b)) return 0; const id = b.cur?.id, back = fromBehind(c, b, by);
    if (id === "VOW" && b.mode === "act") { b.vars.vow ??= back ? "back" : "front"; if (!back) { sound(c.dim, c.boss.location, "random.anvil_land", 1.4, 1.2, 32); hint(c, by, "COUNTER"); } return 0; }
    return id === "CRACKED" || id === "REEL" ? 2 : back ? 1.3 : 1;
  },
  onGroggy(c, b) { sweepClear(b); }, onDeath(c, b) { sweepClear(b); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; sweepClear(b); bell(c, 0.4, 2.6); if (to !== 2) return; [19, 23, 26].forEach((t) => later(t, () => sound(c.dim, at, "mob.zombie.woodbreak", 0.6 + t / 60, 1.4, 40))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_vow", g, b.yaw, 1.2); sound(c.dim, g, "random.glass", 0.5, 2.6, 48); boom(c, g, 0.6, 2); shake(c.dim, g, 0.8, 0.5, 40); }); },
});

// ───────── 혼돈의 왕 카오스 (db_chaos_throne) — 「얼굴을 바꾸는 틈에 때려라. 벗던 얼굴이 깨지고, 그 얼굴의 재주도 사라진다」 ─────────
// 빈 갑옷에 얼굴이 셋. 쓰고 있는 얼굴이 무엇을 할지 말해 준다: 웃음 = 빠르게 잇는다 · 울음 = 멀리서 떨어뜨리고 찌른다 · 노여움 = 크고 무겁다
// 〈얼굴 고르기〉: 세 번 싸울 때마다 손이 얼굴로 간다. 그 2초에 세 대(강타 한 번)를 넣으면 그 얼굴이 깨진다(자세 30, 그 뒤 2배) → 그 얼굴의 공격이 그 페이즈 내내 없다
//   셋을 다 깨면 갑옷이 무너져 오래 못 일어난다. 그 뒤 세 얼굴이 돌아온다
// 2페이즈(60%): 갑옷이 흩어져 팔이 여섯. 한 번 벨 때마다 뒤따르는 팔이 또 벤다. 〈여섯 팔〉은 왼쪽·오른쪽만 친다: 한가운데 서 있다가 마지막에만 비켜라
// 3페이즈(30%): 부서진 풍경을 걸친다. 「조각난 세계」 — 얼굴이 넷 이어 바뀐다. 웃으면 멀리, 울면 품으로, 노하면 등 뒤로. 깨 둔 얼굴의 차례에는 아무 일도 없다
const C = "chaos", FACE = ["웃는 얼굴", "우는 얼굴", "성난 얼굴"], VOICE = [["mob.witch.celebrate", 0.55], ["mob.ghast.moan", 0.55], ["mob.ravager.roar", 0.6]];
const prop = (c, k, v) => { try { c.boss.setProperty(k, v); } catch {} };
const voice = (c, f, v = 1.6) => sound(c.dim, c.boss.location, VOICE[f][0], VOICE[f][1], v, 48);
const broken = (b, f) => ((b.vars.gone ?? 0) >> f) & 1;
const wear = (c, b, f) => { b.vars.face = f; prop(c, "rpg:face", f); };
const heal = (c, b) => { b.vars.gone = 0; prop(c, "rpg:gone", 0); };
const nextFace = (b) => { const f = b.vars.face ?? 0; for (const k of [1, 2, 3]) if (!broken(b, (f + k) % 3)) return (f + k) % 3; return f; };
const claws = (h, pct, r = 5.8) => [...swing(C, h, r, pct, { shape: ["cone", r, 140], kb: 0.5, up: 0.15 })];
function twice(c, b, cur, pct, r = 5.8, h = "l") {                                     // 뒤따르는 팔
  if (b.phase < 2) return; later(6, () => { if (!alive(c, b, cur)) return; const o = c.boss.location, d = dirOf(b.yaw); put(c, `hv_sweep_${C}_${h}`, ground(c.dim, o), b.yaw, r / 4.7); swish(c, o, 0.9); for (const p of combatants(c.dim, o, r + 2)) if (inShape(p, ["cone", r, 140], o, d)) strike(c, b, p, pct, { tell: "white", kb: 0.5, up: 0.15 }); });
}
const shardAt = (c, b, at, pct, live, tell = "white") => { const g = ground(c.dim, at); put(c, "hv_shard", g, Math.random() * 360, 1); swish(c, g, 1.2); later(16, () => { if (!live()) return; boom(c, g, 0.9, 1.1); shake(c.dim, g, 0.4, 0.3, 24); land(c, b, g, 2.3, pct, { tell }); }); };
const bash = (c, b, at, r, pct, o = {}) => { const g = ground(c.dim, at); put(c, `hv_burst_${C}`, g, b.yaw, r / 3.6); boom(c, g, 0.7, 1.3); land(c, b, g, r, pct, o); };
const FAMILY = [
  { 1: [["J1", "J2", "J3"], ["J1", "J2"], ["J1", "J2", "SPIN"]], 2: [["J1", "J2", "J3", "SPIN"], ["J1", "J3", "J2"], ["SIX"]], 3: [["J1", "J2", "J3", "J1", "SPIN"], ["SIX"], ["J1", "J3", "J2", "SPIN"]] },
  { 1: [["RAIN"], ["LANCE"], ["LANCE", "RAIN"]], 2: [["RAIN", "LANCE"], ["LANCE", "LANCE"], ["BACK", "RAIN"]], 3: [["RAIN", "RAIN"], ["LANCE", "LANCE", "RAIN"], ["BACK", "RAIN", "LANCE"]] },
  { 1: [["SMASH"], ["RAM"], ["STAMP"]], 2: [["SMASH"], ["STAMP", "SMASH"], ["RAM", "STAMP"]], 3: [["STAMP", "SMASH"], ["RAM", "STAMP", "SMASH"], ["RAM", "SMASH"]] },
];
function choose(c, b) {
  const v = b.vars, f = (v.face ??= 0); v.n = (v.n ?? 0) + 1; if (v.n > 3) { v.n = 0; return ["TURN"]; }
  const l = FAMILY[f][b.phase], k = l.length > 1 ? ((v.last ?? -1) + 1 + Math.floor(Math.random() * (l.length - 1))) % l.length : 0; v.last = k; const q = l[k], far = gap(c) > 6.6;
  return far && f !== 1 && q[0] !== "RAM" ? ["NEAR", ...q] : q;
}
defineBoss2("db_chaos_throne", {
  ...FORM, forms: 3, phaseLen: { 2: 68, 3: 60 }, phaseAnim: { 3: "roar" }, radius: 1.6, height: 6.6, rest: [11, 8, 6],
  hints: { TURN: "얼굴을 바꾸는 틈에 때리면 그 얼굴이 깨집니다", SIX: "여섯 팔은 양옆만 칩니다. 한가운데에 서세요", RAIN: "계속 걸으면 맞지 않습니다", U: "웃으면 멀리 · 울면 가까이 · 노하면 등 뒤로" },
  moves: {
    ...steps(4.6),
    J1: W("웃으며 베기", "cut1", 15, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 3, 3.4); twice(c, b, cur, 6); }, hits: claws("r", 11) }),
    J2: W("되돌려 베기", "cut2", 9, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3.4); twice(c, b, cur, 6, 5.8, "r"); }, hits: claws("l", 10) }),
    J3: W("왼손으로 긁기", "cut3", 9, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3.4); twice(c, b, cur, 6); }, hits: claws("l", 10) }),
    SPIN: W("모두 한 바퀴", "spin", 13, { noTurn: true, link: 5, rec: 18, hits: spin(C, 6, 14) }),
    RAIN: W("울음", "cast", 18, { act: 22, link: 5, rec: 18, onWu: (c, b) => voice(c, 1, 0.9), onAct(c, b, cur) { for (let i = 0; i < 3; i++) later(1 + 8 * i, () => { const p = c.target; if (alive(c, b, cur) && p && valid(p)) shardAt(c, b, p.location, 12, () => valid(c.boss)); }); } }),
    LANCE: W("눈물 셋", "lance", 16, { link: 6, rec: 18, onAct(c, b, cur) { const o = ground(c.dim, cur.at); for (const a of [-24, 0, 24]) { const d = dirOf(b.yaw + a); put(c, `hv_crack_${C}`, fwd(o, d, 1.5), b.yaw + a, 1.5); } boom(c, o, 1, 1.2); shake(c.dim, o, 0.4, 0.3, 28); const hit = new Set(); for (let k = 0; k < 4; k++) later(1 + k, () => { if (!alive(c, b, cur)) return; for (const p of combatants(c.dim, o, 16)) if (!hit.has(p.id) && [-24, 0, 24].some((a) => inShape(p, ["line", 4 + 3 * k, 1.5], o, dirOf(cur.yaw0 + a)))) { hit.add(p.id); strike(c, b, p, 14, { tell: "white", kb: 0.9, up: 0.3 }); } }); cur.yaw0 = b.yaw; } }),
    SMASH: W("노여움", "smash", 26, { strong: true, melee: true, link: 6, rec: 23, onWu: (c, b) => voice(c, 2, 0.8), onAct(c, b, cur) { lunge(c, b, cur, 3, 3.6, 2); if (b.phase > 1) later(7, () => alive(c, b, cur) && bash(c, b, fwd(c.boss.location, dirOf(b.yaw), 5), 3, 12)); }, hits: slam(C, 20, 9, 2.6) }),
    RAM: W("밀고 들어오기", "ram", 18, { strong: true, act: 10, link: 6, rec: 21, onAct(c, b, cur) { swish(c, cur.at, 0.5); glide(c, b, fwd(cur.at, cur.dir, Math.max(5, Math.min(13, gap(c) + 1.5))), 8); }, hits: [{ t: 0, len: 8, follow: true, shape: ["line", 4.6, 2.2], dmg: 17, kb: 1.4, up: 0.4, fx: (c, at, d, b) => { put(c, `hv_crack_${C}`, ground(c.dim, at), b.yaw, 1); boom(c, at, 0.8, 1.2); } }] }),
    STAMP: W("짓밟기", "stomp", 16, { strong: true, melee: true, noTurn: true, link: 6, rec: 18, hits: crater(C, 4.6, 15) }),
    SIX: W("여섯 팔", "six", 18, { strong: true, armor: true, melee: true, act: 56, link: 6, rec: 24, onAct(c, b, cur) {
      lunge(c, b, cur, 3, 3.2); for (let i = 0; i < 6; i++) later(Math.max(1, 6 * i), () => { if (!alive(c, b, cur)) return; const s = i % 2 ? 1 : -1, d = dirOf(b.yaw), g = fwd(fwd(c.boss.location, d, 2.9), side(d, -s), 2.5); bash(c, b, g, 1.95, 9, { strong: false, kb: 0.4, up: 0.2 }); });
      later(43, () => { if (!alive(c, b, cur)) return; const o = c.boss.location, d = dirOf(b.yaw); put(c, `hv_crack_${C}`, ground(c.dim, o), b.yaw, 1.1); boom(c, fwd(o, d, 3), 0.6, 1.8); shake(c.dim, o, 0.7, 0.4, 32); for (const p of combatants(c.dim, o, 11)) if (inShape(p, ["line", 8.6, 2.2], o, d)) strike(c, b, p, 18, { tell: "white", strong: true, kb: 1.3, up: 0.5 }); }); } }),
    TURN: { name: "얼굴 고르기", tell: "green", noTurn: true, armor: true, strong: true, anim: "turn", wu: 10, lead: 10, act: 40, link: 4, rec: 10, onWu(c, b) { b.vars.crack = 0; sound(c.dim, c.boss.location, "mob.irongolem.repair", 0.5, 1.4, 40); },
      onAct(c, b, cur) { for (let t = 1; t < 40; t += 2) later(t, () => { if (!alive(c, b, cur) || (b.vars.crack ?? 0) < 3) return; const v = b.vars, f = v.face ?? 0; v.crack = 0; v.gone = (v.gone ?? 0) | (1 << f); prop(c, "rpg:gone", v.gone); put(c, "hv_visage", c.boss.location, b.yaw, 1.36); sound(c.dim, c.boss.location, "random.anvil_land", 0.5, 1.6, 48); sound(c.dim, c.boss.location, "random.glass", 0.5, 2.2, 48); shake(c.dim, c.boss.location, 0.6, 0.4, 32);
        const all = v.gone === 7; if (!all) wear(c, b, nextFace(b)); for (const p of combatants(c.dim, c.boss.location, 32)) try { p.onScreenDisplay.setActionBar(all ? "§6세 얼굴이 모두 깨졌다" : `§6${FACE[f]}이 깨졌다`); } catch {}
        fall(c, b, all ? "HOLLOW" : "FACELESS", all ? 60 : 30); }); },
      onRec(c, b) { wear(c, b, nextFace(b)); voice(c, b.vars.face, 1.2); } },
    FACELESS: lies("얼굴이 없다", "down", 60),
    HOLLOW: lies("갑옷이 무너졌다", "down", 130, { onEnd(c, b) { heal(c, b); wear(c, b, 0); } }),
    REEL: lies("말이 끝났다", "down", 80),
    U: { name: "조각난 세계", title: true, tip: "웃으면 멀리 · 울면 품으로 · 노하면 등 뒤로", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 200, rec: 12, onWu: (c) => { sound(c.dim, c.boss.location, "mob.wither.spawn", 0.5, 1.4, 64); shake(c.dim, c.boss.location, 0.7, 0.8, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), at = { ...c.boss.location }; put(c, "hv_scenery", ground(c.dim, at), 0, 1); boom(c, at, 0.5, 2);
        const deck = [0, 1, 2].sort(() => Math.random() - 0.5); deck.push(deck[Math.floor(Math.random() * 2)]);
        deck.forEach((f, i) => { const t0 = 24 + 44 * i, gone_ = broken(b, f), wu = [13, 18, 26][f], anim = ["spin", "cast", "smash"][f];
          later(t0, () => { if (!live()) return; aim(c, b); cur.dir = dirOf(b.yaw); wear(c, b, f); setAnim(c.boss, "idle"); gone_ ? sound(c.dim, c.boss.location, "random.break", 0.5, 1.4, 48) : voice(c, f, 2); (b.vars.said ??= []).push(f); });
          if (gone_) return;
          later(t0 + 34 - wu, () => live() && setAnim(c.boss, anim)); if (f === 1) later(t0 + 18, () => live() && put(c, "hv_pour", ground(c.dim, c.boss.location), Math.random() * 360, 1));
          later(t0 + 34, () => { if (!live()) return; const o = c.boss.location, d = dirOf(b.yaw), g = ground(c.dim, o); shake(c.dim, g, 0.8, 0.4, 40);
            if (f === 0) { for (const y of [0, 180]) put(c, `hv_sweep_${C}_r`, g, b.yaw + y, 1.6); put(c, `hv_burst_${C}`, g, b.yaw, 1.6); swish(c, g, 0.4); boom(c, g, 0.7, 1.8); land(c, b, g, 7.2, 24, { tell: "red", kb: 1.4 }); }
            if (f === 1) { boom(c, g, 0.8, 2); for (const p of combatants(c.dim, g, 15)) { const k = dist2(p.location, g); if (k > 3.6 && k < 14) strike(c, b, p, 24, { tell: "red", strong: true, kb: 0.8, up: 0.3 }); } }
            if (f === 2) { for (const a of [-40, 0, 40]) put(c, `hv_crack_${C}`, g, b.yaw + a, 1.5); boom(c, g, 0.5, 2.2); for (const p of combatants(c.dim, g, 15)) if (inShape(p, ["cone", 14, 190], g, d)) strike(c, b, p, 24, { tell: "red", strong: true, kb: 1.4, up: 0.6 }); }
          });
          later(t0 + 42, () => live() && setAnim(c.boss, "idle")); });
      } },
  },
  combos: { 1: [{ seq: choose, w: 1 }], 2: [{ seq: choose, w: 1 }], 3: [{ seq: choose, w: 1 }] },
  reactions: talk({ guard: (c, b) => (broken(b, 2) ? ["SPIN"] : ["SMASH"]), behind: ["STAMP"], flee: (c, b) => (broken(b, 1) ? ["NEAR"] : ["LANCE"]), far: ["NEAR"] }),
  tick(c, b) { if (b.vars.face === undefined) { heal(c, b); wear(c, b, 0); } },
  onHurt(c, b, by, dmg, lvl) { if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "TURN" && b.mode === "act") { b.vars.crack = (b.vars.crack ?? 0) + (lvl >= 3 ? 3 : 1); sound(c.dim, c.boss.location, "random.anvil_land", 0.9 + 0.15 * b.vars.crack, 0.9, 32); return 1.2; } return id === "FACELESS" || id === "HOLLOW" || id === "REEL" ? 2 : 1; },
  onDeath(c, b) { for (let i = 0; i < 3; i++) put(c, "hv_visage", { ...c.boss.location, y: c.boss.location.y - 1 + i }, 120 * i, 1.4); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; heal(c, b); b.vars.n = 0; wear(c, b, nextFace(b)); later(to === 2 ? 29 : 20, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, `hv_burst_${C}`, g, b.yaw, 1.6); boom(c, g, 0.5, 2.2); sound(c.dim, g, "random.glass", 0.4, 2.4, 48); shake(c.dim, g, 0.9, 0.6, 48); }); },
});
