// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈강타〉 묶음 (docs/arcania/boss_redesign.md 1절): 굴바 · 석탄 심장 골렘 · 우르그
//   느리고, 한 방이 무겁다. 바닥 원 없이 몸동작을 읽는다. 치는 틱(wu)은 tools/heavymoves.py 의 WU 와 같아야 한다(tools/sim/boss2_heavies.mjs 가 지킨다). 효과는 tools/heavy_fx.py
//   셋의 공통 규칙: 크게 내리친 뒤에는 무기가 땅에 박혀 있다. 그때 강공격을 넣으면 자세가 두 배로 깎인다
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape } from "./boss2.js";
import { put, fwd, aim, gap, sip, ripple, hold, wrest, steps, lunge, fromBehind, land } from "./boss2_fx.js";

const boom = (c, at, pitch = 0.7, vol = 1.4) => { sound(c.dim, at, "random.explode", pitch, vol, 48); sound(c.dim, at, "dig.stone", 0.5, 1.6, 40); };
const swish = (c, at, pitch) => sound(c.dim, at, "mob.enderdragon.flap", pitch, 1.4, 40);
const alive = (c, b, cur) => valid(c.boss) && b.cur === cur;
/** 휘두름: 땅에서 뜯긴 것이 앞서 날아간다 */
const swing = (m, h, r, dmg, o = {}) => [{ t: 0, len: 4, follow: true, shape: ["cone", r, 165], dmg, kb: 0.9, up: 0.25, fx: (c, at, d, b) => { put(c, `hv_sweep_${m}_${h}`, ground(c.dim, c.boss.location), b.yaw, r / 4.7); swish(c, at, 0.6); }, ...o }];
/** 내려찍기: 치는 자리에서 앞으로 땅이 갈라진다 */
const slam = (m, dmg, len, w) => [{ t: 0, len: 2, shape: ["line", len * 0.62, w + 0.8], dmg, kb: 1.2, up: 0.45, fx: (c, at, d, b) => { put(c, `hv_crack_${m}`, ground(c.dim, at), b.yaw, len / 8); boom(c, fwd(at, d, 4)); shake(c.dim, at, 0.6, 0.4, 32); } }, { t: 2, len: 3, shape: ["line", len, w], dmg, kb: 1.2, up: 0.45 }];
const spin = (m, r, dmg) => [{ t: 1, len: 5, shape: ["circle", r], dmg, kb: 1.5, up: 0.3, fx: (c, at, d, b) => { const g = ground(c.dim, c.boss.location); put(c, `hv_sweep_${m}_r`, g, b.yaw, r / 4.7); put(c, `hv_sweep_${m}_r`, g, b.yaw + 180, r / 4.7); swish(c, at, 0.5); } }];
/** 뛰어 덮침: 치기 n틱 전에 떠올라 그때 있던 자리로 떨어진다 */
const pounce = (c, b, cur, wu, n, stand) => later(wu - n, () => { if (b.cur !== cur || !valid(c.boss)) return; const k = Math.min(17, gap(c) - stand); swish(c, c.boss.location, 0.4); aim(c, b); glide(c, b, k > 0.4 ? { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? c.boss.location).y } : { ...c.boss.location }, n - 1, 2.4); });
const crater = (m, r, dmg) => [{ t: 0, len: 2, shape: ["circle", r], dmg, kb: 1.4, up: 0.5, fx: (c, at, d, b) => { put(c, `hv_burst_${m}`, ground(c.dim, at), b.yaw, r / 3.6); boom(c, at, 0.6, 1.6); shake(c.dim, at, 0.7, 0.5, 36); } }];
/** 던짐: ticks 뒤 그때 겨눈 자리에 떨어진다 */
function hurl(c, b, name, m, to, ticks, r, dmg, o = {}) {
  const from = { ...c.boss.location }, d = Math.max(2, Math.min(24, Math.hypot(to.x - from.x, to.z - from.z))), yaw = Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;
  put(c, name, from, yaw, 1, d); swish(c, from, 0.7);
  later(ticks, () => { if (!valid(c.boss)) return; const g = ground(c.dim, { x: to.x, y: to.y, z: to.z }); put(c, `hv_burst_${m}`, g, yaw, r / 3.6); boom(c, g, 0.9, 1.1); shake(c.dim, g, 0.35, 0.3, 20); land(c, b, g, r, dmg, o); });
}
/** 땅에 박힌 무기 */
const STUCK = new Set(["SLAM", "SLAM2", "LEAP", "U"]);
const stuck = (b) => b.mode === "rec" && STUCK.has(b.cur?.id);
const holdUlt = (b) => b.phase === 3 && !b.ultSeen;                             // 필살기를 보기 전에는 무너지지 않는다
const clear = (c, b) => { b.vars.hold = null; };
const REACT = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: ["SPIN"] }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });
const FORM = { ownFx: true, downAnim: "down", phaseLen: { 2: 68, 3: 30 }, phaseAnim: { 3: "slam" } };

// ───────── 협곡 트롤 족장 굴바 (db_wolf_valley) — 「등에 진 언덕이 그를 지킨다. 무너지면 등이 빈다」 ─────────
// 1페이즈: 나무를 통째로 휘두른다. 등은 언덕이 막아 준다(자세 피해 0.6배)
// 2페이즈(60%): 언덕이 무너져 바위 갑옷이 된다. 앞은 단단하고(0.75배) 등은 맨살이다(1.8배)
// 3페이즈(30%): 「언덕 던지기」 — 세 번 내리찍고, 언덕 하나를 통째로 던진다. 던지고 나면 오래 비어 있다
const T = "earth", growl = (c, p = 0.8, v = 1.4) => sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 40);
defineBoss2("db_wolf_valley", {
  ...FORM, radius: 1.3, height: 4.4, rest: [20, 15, 12],
  moves: {
    ...steps(3.4),
    S1: { name: "나무 휘두르기", tell: "white", melee: true, anim: "strike", wu: 19, lead: 19, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.8); }, hits: swing(T, "r", 5.2, 10) },
    S2: { name: "되돌려 치기", tell: "white", melee: true, anim: "strike2", wu: 13, lead: 13, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.8); }, hits: swing(T, "l", 5.2, 11) },
    SPIN: { name: "휘돌기", tell: "white", anim: "spin", noTurn: true, wu: 13, lead: 13, act: 8, link: 5, rec: 20, hits: spin(T, 5.0, 10) },
    SLAM: { name: "내려찍기", tell: "white", strong: true, anim: "slam", wu: 24, lead: 24, act: 6, link: 14, rec: 32, hits: slam(T, 17, 8.4, 2.6) },
    SLAM2: { name: "뜸 들인 내려찍기", tell: "white", strong: true, feint: true, anim: "slam2", wu: 42, lead: 42, act: 6, link: 14, rec: 36, hits: slam(T, 20, 9, 2.8) },
    GRAB: { name: "집어삼키기", tell: "red", strong: true, melee: true, anim: "reach", wu: 22, lead: 22, act: 8, link: 26, rec: 30, onWu(c) { growl(c, 0.6); }, onAct(c, b, cur) { lunge(c, b, cur, 4, 1.8); },
      hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 3.8, 95], dmg: 6, onHit(c, b, p) { if (b.vars.hold) return; const bite = () => { sound(c.dim, c.boss.location, "random.eat", 0.5, 1.8, 24); strike(c, b, p, 6, { tell: "red", strong: false }); }; hold(c, b, p, 28, { k: 2.1, y: 2.1, at: { 16: bite, 22: bite }, end() { strike(c, b, p, 5, { tell: "red", strong: false, kb: 2, up: 0.4 }); } }); } }] },
    THROW: { name: "땅덩이 던지기", tell: "white", strong: true, anim: "throw", wu: 34, lead: 34, act: 14, link: 6, rec: 20, onWu(c, b, cur) { later(9, () => alive(c, b, cur) && (sound(c.dim, c.boss.location, "dig.grass", 0.5, 2, 32), sound(c.dim, c.boss.location, "dig.gravel", 0.5, 2, 32))); },
      onAct(c, b) { const p = c.target; if (p && valid(p)) hurl(c, b, "hv_chunk_earth", T, { ...p.location }, 12, 2.7, 15); } },
    LEAP: { name: "덮쳐 내리기", tell: "white", strong: true, anim: "leap", wu: 28, lead: 28, act: 5, link: 14, rec: 30, onWu(c, b, cur) { pounce(c, b, cur, 28, 11, 2.6); }, hits: crater(T, 4.6, 18) },
    U: { name: "언덕 던지기", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 110, rec: 44, onWu(c) { growl(c, 0.5, 2); },
      onAct(c, b, cur) {
        [12, 30, 48].forEach((t) => { later(t - 7, () => alive(c, b, cur) && aim(c, b)); later(t, () => { if (!alive(c, b, cur)) return; const at = ground(c.dim, c.boss.location); boom(c, at, 0.6, 1.8); shake(c.dim, at, 0.8, 0.5, 40);
          for (const a of [-34, 0, 34]) { const y = b.yaw + a, d = dirOf(y); put(c, "hv_crack_earth", at, y, 1.15); for (const p of combatants(c.dim, at, 14)) if (inShape(p, ["line", 9.4, 2.4], at, d)) strike(c, b, p, 14, { tell: "red", strong: true, kb: 1, up: 0.4 }); } }); });
        later(66, () => alive(c, b, cur) && (growl(c, 0.45, 2), sound(c.dim, c.boss.location, "dig.gravel", 0.4, 2.4, 40), shake(c.dim, c.boss.location, 0.5, 1.2, 40)));
        later(84, () => alive(c, b, cur) && aim(c, b));
        later(88, () => { if (alive(c, b, cur) && c.target && valid(c.target)) hurl(c, b, "hv_hill", T, { ...c.target.location }, 18, 5.6, 28, { tell: "red", kb: 2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["S1", "S2"], max: 6, w: 3 }, { seq: ["S1", "SLAM"], max: 6, w: 2 }, { seq: ["SLAM2"], max: 7, w: 1.4 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.4 }, { seq: ["GRAB"], max: 5.5, w: 1 }, { seq: ["LEAP"], min: 6, max: 18, w: 2 }, { seq: ["THROW"], min: 7, w: 2 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 2 }],
    2: [{ seq: ["S1", "S2", "SLAM"], max: 6, w: 3 }, { seq: ["S1", { m: "SLAM2" }], max: 6, w: 2 }, { seq: ["S1", "S2", "SPIN"], max: 6, w: 2 }, { seq: ["BACK", "THROW"], max: 6, w: 1.2 }, { seq: ["SIDE", "GRAB"], max: 7, w: 1.4 }, { seq: ["LEAP", "S2"], min: 6, max: 18, w: 2.4 }, { seq: ["THROW", "NEAR", "S1"], min: 7, w: 2 }, { seq: ["NEAR", "S1", "SLAM"], min: 5, w: 2 }],
    3: [{ seq: ["S1", "S2", "S1", "SLAM2"], max: 6, w: 3 }, { seq: ["SLAM", "SPIN", "SLAM"], max: 7, w: 2 }, { seq: ["S1", { m: "GRAB", d: 4 }], max: 6, w: 1.6 }, { seq: ["S1", "BACK", "LEAP"], max: 6, w: 2 }, { seq: ["LEAP", { m: "LEAP", d: 4 }], min: 6, max: 18, w: 2 }, { seq: ["THROW", "LEAP", "S2"], min: 7, w: 2 }, { seq: ["NEAR", "S1", "S2", "SLAM"], min: 5, w: 2 }],
  },
  reactions: REACT({ guard: ["GRAB"], flee: ["LEAP"], far: ["THROW", "NEAR"] }),
  tick(c, b) { sip(c, b, "S2", "LEAP", 6); },
  onHurt(c, b, by, damage, lvl) {
    wrest(c, b, by, lvl); if (holdUlt(b)) return 0;
    const back = fromBehind(c, b, by); return (b.phase === 1 ? (back ? 0.6 : 1) : back ? 1.8 : 0.75) * (stuck(b) && lvl >= 3 ? 2 : 1);
  },
  onGroggy: clear,
  onPhase(c, b, to) { clear(c, b); const at = { ...c.boss.location }; growl(c, 0.5, 2); if (to !== 2) return; for (let k = 9; k < 28; k += 6) later(k, () => sound(c.dim, at, "dig.gravel", 0.4 + k / 80, 1.6, 40)); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_earth", g, b.yaw, 1.5); boom(c, at, 0.5, 2); shake(c.dim, at, 0.9, 0.8, 48); growl(c, 0.7, 2); }); },
  onDeath: clear,
});

// ───────── 석탄 심장 골렘 (db_old_mine) — 「화로 문이 열릴 때 심장을 쳐라」 ─────────
// 1페이즈: 닫힌 화로. 곡괭이와 몸통 돌진, 석탄 세 움큼. 불을 뿜으려고 문을 여는 동안(앞에서) 자세가 2.5배로 깎인다
// 2페이즈(60%): 문이 떨어져 나가 심장이 늘 드러나 있다: 앞에서 치면 1.5배, 등은 철판이라 0.6배
// 3페이즈(30%): 「갱도 붕괴」 — 천장을 네 번 쳐 버팀목을 떨어뜨리고, 화로를 터뜨린 뒤 불이 꺼져 늘어진다
const K = "coal", clank = (c, p = 0.6, v = 1.4) => sound(c.dim, c.boss.location, "random.anvil_land", p, v, 40), roarFire = (c, v = 1.6) => sound(c.dim, c.boss.location, "mob.blaze.shoot", 0.5, v, 40);
defineBoss2("db_old_mine", {
  ...FORM, radius: 1.3, height: 4.4, rest: [20, 15, 12],
  moves: {
    ...steps(3.4),
    S1: { name: "곡괭이", tell: "white", melee: true, anim: "strike", wu: 18, lead: 18, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.7); }, hits: swing(K, "r", 5.0, 10) },
    S2: { name: "되돌려 찍기", tell: "white", melee: true, anim: "strike2", wu: 12, lead: 12, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.7); }, hits: swing(K, "l", 5.0, 11) },
    SPIN: { name: "휘돌기", tell: "white", anim: "spin", noTurn: true, wu: 13, lead: 13, act: 8, link: 5, rec: 20, hits: spin(K, 4.9, 10) },
    SLAM: { name: "채굴", tell: "white", strong: true, anim: "slam", wu: 23, lead: 23, act: 6, link: 14, rec: 34, hits: slam(K, 17, 8, 2.6) },
    SLAM2: { name: "뜸 들인 채굴", tell: "white", strong: true, feint: true, anim: "slam2", wu: 40, lead: 40, act: 6, link: 14, rec: 38, hits: slam(K, 20, 8.6, 2.8) },
    PUSH: { name: "밀쳐 내기", tell: "red", melee: true, armor: true, anim: "push", wu: 11, lead: 11, act: 4, link: 6, rec: 16, hits: [{ t: 0, len: 3, follow: true, shape: ["cone", 3.6, 100], dmg: 6, kb: 2, up: 0.3, fx: (c) => clank(c, 0.8) }] },
    RAM: { name: "몸통 돌진", tell: "white", strong: true, anim: "ram", wu: 24, lead: 24, act: 9, link: 10, rec: 26, onWu(c) { clank(c, 0.5); }, onAct(c, b, cur) { swish(c, cur.at, 0.5); glide(c, b, fwd(cur.at, cur.dir, Math.min(11, gap(c) + 2.5)), 6, 0, (g) => { put(c, "hv_burst_coal", ground(c.dim, g), b.yaw, 0.7); boom(c, g, 0.8, 1); shake(c.dim, g, 0.5, 0.4, 24); }); }, hits: [{ t: 0, len: 7, follow: true, shape: ["line", 2.8, 3], dmg: 16, kb: 1.8, up: 0.4 }] },
    CAST: { name: "석탄 세 움큼", tell: "none", anim: "cast", wu: 20, lead: 20, act: 42, link: 6, rec: 18, onAct(c, b, cur) { for (let i = 0; i < 3; i++) later(Math.max(1, 14 * i), () => { if (!alive(c, b, cur) || !c.target || !valid(c.target)) return; aim(c, b); hurl(c, b, "hv_chunk_coal", K, { ...c.target.location }, 12, 2.1, 9, { strong: false, kb: 0.6 }); }); } },
    BREATH: { name: "화로 열기", tell: "red", noTurn: true, armor: true, anim: "breath", wu: 26, lead: 26, act: 36, link: 10, rec: 30, onWu(c, b) { aim(c, b); sound(c.dim, c.boss.location, "block.furnace.lit", 0.5, 2.4, 40); },
      onAct(c, b, cur) {                                                      // 오른쪽에서 왼쪽으로(보스가 보기에) 훑는다. 같은 사람은 12틱에 한 번
        put(c, "hv_breath", ground(c.dim, cur.at), b.yaw, 1.1); roarFire(c, 2); const last = new Map();
        for (let k = 1; k <= 34; k += 1) later(k, () => { if (!alive(c, b, cur)) return; if (k % 9 === 0) roarFire(c, 1.2); const d = dirOf(b.yaw + 32 - 64 * k / 34); for (const p of combatants(c.dim, cur.at, 10)) if (k - (last.get(p.id) ?? -99) >= 12 && inShape(p, ["cone", 7.6, 42], cur.at, d)) { last.set(p.id, k); if (strike(c, b, p, 8, { tell: "red", strong: false })) try { p.setOnFire(2, true); } catch {} } });
      } },
    U: { name: "갱도 붕괴", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 96, rec: 48, onWu(c) { clank(c, 0.4, 2); },
      onAct(c, b, cur) {
        [10, 28, 46, 64].forEach((t, w) => later(t, () => {
          if (!alive(c, b, cur)) return; clank(c, 0.5, 2); shake(c.dim, cur.at, 0.6, 0.6, 40); const spots = combatants(c.dim, cur.at, 24).slice(0, 2).map((p) => ({ ...p.location }));
          for (let i = 0; spots.length < 4; i++) { const a = 1.9 * i + w * 0.8 + b.yaw, r = 4 + 2.3 * i; spots.push({ x: cur.at.x + Math.cos(a) * r, y: cur.at.y, z: cur.at.z + Math.sin(a) * r }); }
          for (const s of spots) { const g = ground(c.dim, s); put(c, "hv_prop", g, Math.random() * 360, 1); sound(c.dim, g, "dig.gravel", 0.8, 1, 20); later(16, () => { if (!valid(c.boss)) return; sound(c.dim, g, "dig.wood", 0.4, 2, 32); boom(c, g, 1, 0.8); land(c, b, g, 2.4, 15, { tell: "red" }); }); }
        }));
        later(78, () => alive(c, b, cur) && roarFire(c, 2.4));
        later(92, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, cur.at); put(c, "hv_burst_coal", g, b.yaw, 1.8); boom(c, g, 0.4, 2.4); shake(c.dim, g, 1, 0.8, 48); land(c, b, g, 6.4, 26, { tell: "red", kb: 2.2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["S1", "S2"], max: 6, w: 3 }, { seq: ["S1", "SLAM"], max: 6, w: 2 }, { seq: ["SLAM2"], max: 7, w: 1.4 }, { seq: ["BREATH"], max: 7, w: 1.4 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.2 }, { seq: ["RAM"], min: 5, max: 13, w: 2 }, { seq: ["CAST"], min: 7, w: 2 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 1.6 }],
    2: [{ seq: ["S1", "S2", "SLAM"], max: 6, w: 3 }, { seq: ["PUSH", "BREATH"], max: 4.5, w: 2 }, { seq: ["S1", "SLAM2"], max: 6, w: 1.6 }, { seq: ["BACK", "RAM"], max: 6, w: 1.6 }, { seq: ["RAM", "SPIN"], min: 5, max: 13, w: 2 }, { seq: ["CAST", "RAM"], min: 7, w: 2 }, { seq: ["NEAR", "BREATH"], min: 5, w: 1.6 }],
    3: [{ seq: ["S1", "S2", "S1", "SLAM2"], max: 6, w: 3 }, { seq: ["PUSH", "CAST"], max: 4.5, w: 1.4 }, { seq: ["SLAM", "BREATH"], max: 7, w: 2 }, { seq: ["SPIN", "BACK", "RAM"], max: 6, w: 2 }, { seq: ["RAM", { m: "RAM", d: 4 }, "S2"], min: 5, max: 14, w: 2 }, { seq: ["CAST", "RAM", "SLAM"], min: 7, w: 2 }, { seq: ["NEAR", "S1", "S2", "BREATH"], min: 5, w: 2 }],
  },
  reactions: REACT({ guard: ["PUSH", "SLAM"], flee: ["NEAR", "RAM"], far: ["CAST", "NEAR"] }),
  tick(c, b) { sip(c, b, "PUSH", "RAM", 5); },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0;
    const front = !fromBehind(c, b, by), open = b.cur?.id === "BREATH" && (b.mode !== "wu" || b.cur.wuEnd - b.live < 9) && front;
    if (open && b.vars.lit !== b.cur.n) { b.vars.lit = b.cur.n; clank(c, 1.5, 1.6); shake(c.dim, c.boss.location, 0.3, 0.3, 20); }
    return (open ? 2.5 : b.phase === 1 ? 1 : front ? 1.5 : 0.6) * (stuck(b) && lvl >= 3 ? 2 : 1);
  },
  onPhase(c, b, to) { const at = { ...c.boss.location }; if (to !== 2) { clank(c, 0.4, 2); return; } for (let k = 8; k < 28; k += 5) later(k, () => sound(c.dim, at, "random.anvil_use", 0.4 + k / 50, 1.4, 40)); later(29, () => { if (!valid(c.boss)) return; put(c, "hv_burst_coal", ground(c.dim, at), b.yaw, 1.4); boom(c, at, 0.5, 2); roarFire(c, 2.2); shake(c.dim, at, 0.9, 0.8, 48); }); },
});

// ───────── 오크 전쟁 족장 우르그 (db_orc_outpost) — 「북을 치면 땅이 뛴다. 뛰어넘어라」 ─────────
// 1페이즈: 양손 북채와 어깨의 북. 북을 치면 낮은 땅 고리가 달려 나온다. 북을 치려고 두 팔을 넘긴 동안은 가슴이 비어 강공격에 자세가 3배로 깎인다
// 2페이즈(60%): 북이 찢기고 북채를 꺾는다. 짧지만 붙어 떨어지지 않는 맨주먹
// 3페이즈(30%): 「마지막 군고」 — 땅을 북 삼아 네 번 치고, 숨을 고르고, 뛰어내린다
const O = "clay", drum = (c, p = 0.5, v = 2.4) => { sound(c.dim, c.boss.location, "note.bd", p, v, 64); sound(c.dim, c.boss.location, "random.explode", 1.4, 0.7, 40); }, war = (c, p = 0.6, v = 1.8) => sound(c.dim, c.boss.location, "mob.ravager.roar", p + 0.3, v, 48);
const fist = (h, dmg) => swing(O, h, 3.9, dmg, { kb: 0.7 });
defineBoss2("db_orc_outpost", {
  ...FORM, radius: 1.2, height: 4.3, rest: [18, 12, 10],
  moves: {
    ...steps(3.1),
    S1: { name: "북채", tell: "white", melee: true, anim: "strike", wu: 14, lead: 14, act: 5, link: 2, rec: 18, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.4); }, hits: swing(O, "r", 4.6, 9) },
    S2: { name: "반대쪽 북채", tell: "white", melee: true, anim: "strike2", wu: 10, lead: 10, act: 5, link: 2, rec: 18, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.4); }, hits: swing(O, "l", 4.6, 9) },
    F1: { name: "주먹", tell: "white", melee: true, anim: "strike", wu: 14, lead: 14, act: 5, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 3.2, 2); }, hits: fist("r", 9) },
    F2: { name: "반대쪽 주먹", tell: "white", melee: true, anim: "strike2", wu: 10, lead: 10, act: 5, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 3.2, 2); }, hits: fist("l", 9) },
    SPIN: { name: "휘돌기", tell: "white", anim: "spin", noTurn: true, wu: 11, lead: 11, act: 8, link: 4, rec: 18, hits: spin(O, 4.4, 9) },
    SLAM: { name: "두 손 내려치기", tell: "white", strong: true, anim: "slam", wu: 20, lead: 20, act: 6, link: 12, rec: 28, hits: slam(O, 15, 7.4, 3) },
    SLAM2: { name: "엇박 내려치기", tell: "white", strong: true, feint: true, anim: "slam2", wu: 36, lead: 36, act: 6, link: 12, rec: 32, hits: slam(O, 18, 8, 3.2) },
    DRUM: { name: "진군 북", tell: "white", strong: true, anim: "drum", wu: 18, lead: 18, act: 11, link: 5, rec: 24, onAct(c, b, cur) { drum(c); ripple(c, b, cur, cur.at, 1, 12, "white", "hv_ring_clay"); } },
    LEAP: { name: "뛰어 내려치기", tell: "white", strong: true, anim: "leap", wu: 24, lead: 24, act: 5, link: 12, rec: 28, onWu(c, b, cur) { pounce(c, b, cur, 24, 10, 2.4); }, hits: crater(O, 4.2, 16) },
    RAM: { name: "들이받기", tell: "white", strong: true, anim: "ram", wu: 20, lead: 20, act: 8, link: 8, rec: 22, onWu(c) { war(c, 0.8, 1.2); }, onAct(c, b, cur) { swish(c, cur.at, 0.6); glide(c, b, fwd(cur.at, cur.dir, Math.min(11, gap(c) + 2)), 6); }, hits: [{ t: 0, len: 7, follow: true, shape: ["line", 2.6, 2.8], dmg: 14, kb: 1.6, up: 0.35 }] },
    GRAB: { name: "박치기", tell: "red", strong: true, melee: true, anim: "reach", wu: 16, lead: 16, act: 8, link: 20, rec: 26, onAct(c, b, cur) { lunge(c, b, cur, 3.6, 1.7); },
      hits: [{ t: 1, len: 4, follow: true, shape: ["cone", 3.4, 90], dmg: 4, onHit(c, b, p) { if (!b.vars.hold) hold(c, b, p, 20, { k: 1.9, y: 1.3, end() { clank(c, 0.4); shake(c.dim, c.boss.location, 0.6, 0.3, 16); strike(c, b, p, 14, { tell: "red", strong: false, kb: 2.2, up: 0.3 }); } }); } }] },
    U: { name: "마지막 군고", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 86, rec: 44, onWu(c) { war(c, 0.4, 2.4); },
      onAct(c, b, cur) {
        [1, 1, 1.2, 1.4].forEach((size, i) => later(8 + 14 * i, () => { if (!alive(c, b, cur)) return; drum(c, 0.5 - 0.03 * i, 3); ripple(c, b, cur, cur.at, size, 11, "red", "hv_ring_clay"); }));
        later(70, () => { if (!alive(c, b, cur)) return; aim(c, b); war(c, 0.6, 2); const k = Math.min(19, gap(c) - 2.2); if (k > 0.4) glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? cur.at).y }, 9, 3); });
        later(80, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_clay", g, b.yaw, 1.45); boom(c, g, 0.5, 2.2); drum(c, 0.4, 3); shake(c.dim, g, 0.9, 0.6, 44); land(c, b, g, 5, 24, { tell: "red", kb: 1.8, up: 0.55 }); });
      } },
  },
  combos: {
    1: [{ seq: ["S1", "S2"], max: 5.5, w: 3 }, { seq: ["S1", "S2", "SLAM"], max: 5.5, w: 2 }, { seq: ["DRUM"], max: 9, w: 2 }, { seq: ["DRUM", "DRUM"], max: 9, w: 1.2 }, { seq: ["SLAM2"], max: 6.5, w: 1.3 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.3 }, { seq: ["LEAP"], min: 6, max: 18, w: 2 }, { seq: ["RAM"], min: 5, max: 13, w: 1.6 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 2 }],
    2: [{ seq: ["F1", "F2", "F1"], max: 5.5, w: 3 }, { seq: ["F1", "F2", "SLAM"], max: 5.5, w: 2.4 }, { seq: ["F1", { m: "GRAB", d: 4 }], max: 5.5, w: 1.8 }, { seq: ["F1", "SLAM2"], max: 6, w: 1.4 }, { seq: ["BACK", "RAM", "F2"], max: 6, w: 1.4 }, { seq: ["LEAP", "F1", "F2"], min: 6, max: 18, w: 2.2 }, { seq: ["RAM", "SPIN"], min: 5, max: 13, w: 1.8 }, { seq: ["NEAR", "F1", "F2"], min: 5, w: 2 }],
    3: [{ seq: ["F1", "F2", "F1", "F2", "SLAM"], max: 5.5, w: 3 }, { seq: ["F1", "SPIN", "SLAM2"], max: 5.5, w: 2 }, { seq: ["F1", "F2", { m: "GRAB", d: 4 }], max: 5.5, w: 1.8 }, { seq: ["SLAM", "BACK", "LEAP"], max: 6.5, w: 2 }, { seq: ["LEAP", { m: "LEAP", d: 4 }], min: 6, max: 18, w: 2 }, { seq: ["RAM", "F2", "SLAM"], min: 5, max: 13, w: 2 }, { seq: ["NEAR", "F1", "F2", "SLAM"], min: 5, w: 2 }],
  },
  reactions: REACT({ guard: ["GRAB"], flee: ["RAM", "LEAP"], far: ["NEAR", "RAM"] }),
  tick(c, b) { sip(c, b, "RAM", "LEAP", 7); },
  onHurt(c, b, by, damage, lvl) {
    wrest(c, b, by, lvl); if (holdUlt(b)) return 0;
    if (b.cur?.id === "DRUM" && b.mode === "wu" && lvl >= 3 && b.vars.off !== b.cur.n) { b.vars.off = b.cur.n; sound(c.dim, c.boss.location, "note.bd", 1.6, 2, 32); return 3; }
    return stuck(b) && lvl >= 3 ? 2 : 1;
  },
  onGroggy: clear,
  onPhase(c, b, to) { clear(c, b); const at = { ...c.boss.location }; if (to !== 2) { war(c, 0.4, 2.2); return; } [8, 13, 18, 22, 25].forEach((k, i) => later(k, () => sound(c.dim, at, "note.bd", 0.6 + 0.12 * i, 2.4, 64))); later(29, () => { if (!valid(c.boss)) return; sound(c.dim, at, "dig.cloth", 0.4, 2.4, 40); sound(c.dim, at, "dig.wood", 0.5, 2, 40); put(c, "hv_burst_clay", ground(c.dim, at), b.yaw, 1.2); war(c, 0.5, 2.4); shake(c.dim, at, 0.9, 0.8, 48); }); },
  onDeath: clear,
});
