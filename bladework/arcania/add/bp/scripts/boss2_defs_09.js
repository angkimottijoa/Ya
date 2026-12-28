// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈연타〉 묶음 첫째 (docs/arcania/boss_redesign.md): 도적 두목(13) · 니블(31) · 가름(35) · 바락(37)
//   치는 틱(wu)은 tools/flurrymoves.py · tools/houndmoves.py 의 WU 와 같아야 한다(tools/sim/boss2_flurry.mjs 가 지킨다). 몸은 tools/flurry.py · tools/hound.py, 효과는 tools/heavy_fx.py
//   넷 다 빠르게 잇는다. 끊는 법이 저마다 다르다: 마지막 한 방을 헛치게 한다 / 달아나는 것을 쫓는다 / 뼈다귀를 찬다 / 총알을 돌려준다
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, setAnim, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, fromBehind, land, boom, swish, alive, swing, slam, spin, pounce, crater, holdUlt, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });      // 몸은 예비가 시작될 때부터 움직인다
/** 하던 것을 버리고 그 기술로 넘어간다 */
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 2); if (b.cur) endMove(c, b); else if (b.mode === "idle") b.next = 0; };
/** 헛친 끝: 곧바로 그 기술로 이어진다 */
const after = (b, id) => { b.q = [{ m: id }]; b.until = now() + 2; };
const lies = (name, anim, act, o) => ({ name, tell: "none", noTurn: true, strong: true, armor: true, anim, wu: 2, lead: 2, act, link: 4, rec: 10, ...o });      // 틈: 끊기지 않고 끝까지 간다
const talk = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: o.behind }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });

// ───────── 도적 두목 (bandit_chief) — 「딱, 딱… 쿵. 쿵을 피하면 네 차례다」 ─────────
// 교본 보스. 두 번은 가볍고 세 번째 왼손 도끼는 온몸으로 찍는다. 살에 맞지 않으면 땅에 박혀 두 손으로 뽑는다: 그동안 자세 피해 2배
// 왼손잡이다. 크게 휘두르는 왼손은 그의 오른쪽으로 다 쏠린다 — 플레이어가 자기 오른쪽으로 돌면 아무것도 닿지 않는다
// 2페이즈(60%): 늑대 가죽을 뒤집어쓴다. 네발로 뛰어들어 두 도끼로 할퀸다
// 3페이즈(30%): 「밤사냥」 — 세 번 덮치고, 마지막 도끼. 그것도 땅에 박힌다
const R = "road", wolf = (c, p = 0.6, v = 1.8) => { sound(c.dim, c.boss.location, "mob.wolf.growl", p, v, 48); sound(c.dim, c.boss.location, "mob.ravager.roar", p + 0.5, v * 0.4, 40); };
const wedge = (c, b, cur) => { if (!cur.ctx.flesh) after(b, "STUCK"); };
defineBoss2("bandit_chief", {
  ...FORM, tutorial: true, phaseAnim: { 3: "ram" }, radius: 0.9, height: 3.1, rest: [22, 18, 16],
  hints: { HEAVY: "세 번째는 무겁습니다. 옆으로 피하면 도끼가 땅에 박힙니다", LEFT: "왼손잡이입니다. 오른쪽으로 돌면 닿지 않습니다", RAM: "붉은 섬광은 막을 수 없습니다. 비켜서세요" },
  moves: {
    ...steps(3.2),
    CHOP1: W("도끼 하나", "chop1", 13, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.3); }, hits: swing(R, "r", 3.9, 8, { shape: ["cone", 3.9, 130], kb: 0.4 }) }),
    CHOP2: W("도끼 둘", "chop2", 10, { melee: true, chain: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 2.3); }, hits: swing(R, "l", 3.9, 8, { shape: ["cone", 3.9, 130], kb: 0.4 }) }),
    HEAVY: W("왼손 도끼 찍기", "heavy", 22, { strong: true, melee: true, rec: 26, onWu: (c, b, cur) => later(10, () => alive(c, b, cur) && swish(c, c.boss.location, 1.3)), onAct(c, b, cur) { lunge(c, b, cur, 1.6, 2.6, 2); }, onRec: wedge, hits: slam(R, 16, 5, 1.6).map((h) => ({ ...h, onHit: (c, b) => { b.cur.ctx.flesh = true; } })) }),
    STUCK: lies("도끼가 박혔다", "stuck", 46, { onAct(c, b, cur) { [7, 21, 34].forEach((t) => later(t, () => alive(c, b, cur) && (sound(c.dim, cur.at, "dig.wood", 0.6, 1.4, 28), sound(c.dim, cur.at, "mob.pillager.idle", 0.6, 1, 28)))); } }),
    LEFT: W("왼손 크게 휘두르기", "left", 19, { strong: true, melee: true, link: 6, rec: 28, onAct(c, b, cur) { lunge(c, b, cur, 1.4, 2.4); }, hits: [{ t: 0, len: 4, follow: true, turn: 48, shape: ["cone", 5, 150], dmg: 14, kb: 1.3, up: 0.3, fx: (c, at, d) => { put(c, "hv_sweep_road_l", ground(c.dim, c.boss.location), yawOf(d), 1.06); swish(c, at, 0.6); } }] }),
    RAM: W("어깨로 받기", "ram", 14, { tell: "red", strong: true, act: 8, link: 5, rec: 26, onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, Math.min(6, gap(c) + 1)), 7); }, hits: [{ t: 0, len: 7, follow: true, shape: ["line", 2.2, 1.6], dmg: 12, kb: 1.8, up: 0.4, fx: (c, at) => { swish(c, at, 0.8); shake(c.dim, at, 0.3, 0.2, 18); } }] }),
    SPIN: W("휘돌기", "spin", 11, { noTurn: true, link: 5, hits: spin(R, 3.8, 9) }),
    LEAP: W("네발로 덮치기", "leap", 18, { link: 3, rec: 22, onWu(c, b, cur) { wolf(c, 0.9, 1.4); pounce(c, b, cur, cur.wuEnd - cur.t0, 8, 1.9); }, hits: crater(R, 3, 13) }),
    CLAW1: W("할퀴기", "claw1", 9, { melee: true, chain: true, link: 1, onAct(c, b, cur) { lunge(c, b, cur, 2.2, 2.1, 3); }, hits: swing(R, "r", 3.8, 7, { shape: ["cone", 3.8, 120], kb: 0.25 }) }),
    CLAW2: W("되할퀴기", "claw2", 7, { melee: true, chain: true, link: 1, onAct(c, b, cur) { lunge(c, b, cur, 2.2, 2.1, 3); }, hits: swing(R, "l", 3.8, 7, { shape: ["cone", 3.8, 120], kb: 0.25 }) }),
    U: { name: "밤사냥", title: true, tip: "마지막 도끼까지 피하세요", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 78, rec: 30, onWu: (c) => wolf(c, 0.45, 2.6), onRec: wedge,
      onAct(c, b, cur) {
        const jump = (t, n, stand) => later(Math.max(1, t - n), () => { if (!alive(c, b, cur)) return; aim(c, b); swish(c, c.boss.location, 0.7); const k = Math.max(0, Math.min(16, gap(c) - stand)); glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? cur.at).y }, n - 1, 2); });
        [12, 28, 44].forEach((t, i) => { jump(t, 7, 1.5); later(t, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_road", g, b.yaw + 50 * i, 0.85); boom(c, g, 0.9, 1.3); shake(c.dim, g, 0.4, 0.3, 24); land(c, b, g, 3, 11, { tell: "red" }); }); });
        jump(66, 6, 2.6); later(68, () => { if (!alive(c, b, cur)) return; const o = c.boss.location, d = dirOf(b.yaw), g = ground(c.dim, o); put(c, "hv_crack_road", g, b.yaw, 1); put(c, "hv_burst_road", ground(c.dim, fwd(o, d, 2.6)), b.yaw, 1.1); boom(c, g, 0.5, 2); shake(c.dim, g, 0.8, 0.5, 36); for (const p of combatants(c.dim, o, 9)) if (inShape(p, ["line", 6.4, 2.2], o, d) && strike(c, b, p, 22, { tell: "red", strong: true, kb: 1.5, up: 0.5 })) cur.ctx.flesh = true; });
      } },
  },
  combos: {
    1: [{ seq: ["CHOP1", "CHOP2", "HEAVY"], max: 5.4, w: 4 }, { seq: ["CHOP1", "CHOP2"], max: 5.4, w: 1.4 }, { seq: ["LEFT"], max: 5, w: 2.2 }, { seq: ["RAM"], min: 3, max: 7, w: 1.6 }, { seq: ["NEAR", "CHOP1", "CHOP2", "HEAVY"], min: 5, w: 2 }, { seq: ["NEAR", "HEAVY"], min: 5, w: 1.4 }, { seq: ["SIDE", "LEFT"], max: 7, w: 1.6 }],
    2: [{ seq: ["CLAW1", "CLAW2", "CLAW1", "HEAVY"], max: 5.4, w: 3 }, { seq: ["CHOP1", "CHOP2", "LEFT"], max: 5.4, w: 2 }, { seq: ["LEAP", "CLAW2"], min: 4, max: 13, w: 2.4 }, { seq: ["BACK", "LEAP", "HEAVY"], max: 6, w: 2 }, { seq: ["RAM", "LEFT"], min: 3, max: 7, w: 1.6 }, { seq: ["NEAR", "LEAP", "CLAW1"], min: 9, w: 2 }],
    3: [{ seq: ["CLAW1", "CLAW2", "CLAW1", "CLAW2", "HEAVY"], max: 5.4, w: 3 }, { seq: ["CHOP1", "CHOP2", "HEAVY"], max: 5.4, w: 1.8 }, { seq: ["LEAP", "LEAP", "HEAVY"], min: 4, max: 13, w: 2 }, { seq: ["BACK", "LEAP", "LEFT"], max: 6, w: 2 }, { seq: ["RAM", "HEAVY"], min: 3, max: 7, w: 1.6 }, { seq: ["NEAR", "CLAW1", "CLAW2", "HEAVY"], min: 5, w: 2.2 }],
  },
  reactions: talk({ guard: ["RAM"], behind: ["SPIN"], flee: ["NEAR", "RAM"], far: ["NEAR", "HEAVY"] }),
  tick(c, b) { sip(c, b, "RAM", "NEAR", 6); },
  onHurt(c, b, by) { if (holdUlt(b)) return 0; if (b.cur?.id === "STUCK") return 2; return fromBehind(c, b, by) ? 1.3 : 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; wolf(c, 0.5, 2.2); if (to !== 2) return; later(29, () => { if (!valid(c.boss)) return; put(c, "hv_burst_road", ground(c.dim, at), b.yaw, 0.9); wolf(c, 0.4, 2.8); shake(c.dim, at, 0.6, 0.5, 32); }); },
});

// ───────── 니블 (db_goblin_cave) — 「도망치게 두지 마라. 자루는 셋, 그는 하나」 ─────────
// 1페이즈: 제 몸보다 큰 자루를 멨다. 단검은 가볍고 빠르다. 달려들어 주머니를 스치면(물건은 줄지 않는다) 신이 나서 달아난다 — 쫓아가 한 대만 때려도 자루째 구른다
//          놓치면 비웃으며 자세를 되찾는다. 헛손질하면 제 발에 걸려 넘어진다. 등의 자루는 1.6배
// 2페이즈(60%): 자루를 내던지고 두 배로 날쌔진다. 머리 위로 넘어가 등을 찌르고, 단검 다섯 자루를 부채처럼 던진다. 자루 셋 사이에 숨는다
// 3페이즈(30%): 「야바위」 — 더 빨리, 더 여러 번 섞는다. 움찔거리는 자루, 짤랑거리는 쪽이 그다. 맞히면 크게 무너진다
const L = "loot", tee = (c, p = 1.5, v = 1.5) => { sound(c.dim, c.boss.location, "mob.witch.celebrate", p, v, 40); }, coins = (c, at, p = 1.4, v = 1) => { sound(c.dim, at, "random.orb", p * 0.6, v, 28); sound(c.dim, at, "block.chain.hit", p, v * 0.7, 28); };
const FANS = [-34, -17, 0, 17, 34];
function reveal(c, b) { const h = b.vars.hide; if (!h) return; b.vars.hide = null; for (const k of h.bags) gone(k.e); try { c.boss.nameTag = b.name0 ?? c.boss.nameTag; b.seg = null; } catch {} }
/** 자루 셋. 하나는 그다 */
function shell(c, b, cur, swaps, wait, red) {
  const o = { ...c.boss.location }, d = c.target && valid(c.target) ? toward(o, c.target.location) : cur.dir, s = side(d, 1), tell = red ? "red" : "white"; b.yaw = yawOf(d);
  const spot = (i) => ground(c.dim, fwd(o, s, (i - 1) * 3.4)), h = (b.vars.hide = { bags: [], me: 1, open: false, cur });
  setAnim(c.boss, "hide"); try { c.boss.nameTag = ""; } catch {} put(c, "hv_burst_loot", ground(c.dim, o), b.yaw, 0.7); coins(c, o, 1, 1.6); tee(c, 1.7);
  for (const i of [0, 2]) h.bags.push({ i, e: put(c, "hv_sack", spot(i), b.yaw, 1.2) });
  const at = (who) => (who === "me" ? h.me : who.i), move = (who, l) => { if (who === "me") { try { c.boss.teleport(l, { rotation: { x: 0, y: b.yaw } }); } catch {} } else try { who.e?.teleport(l, { rotation: { x: 0, y: b.yaw } }); } catch {} };
  let T = 14; const live = () => alive(c, b, cur) && b.vars.hide === h;
  for (let n = 0; n < swaps; n++) {
    const len = Math.max(8, 14 - 2 * n - (red ? 1 : 0)), t0 = T; T += len + 5; let two;
    for (let t = 0; t <= len; t++) later(t0 + t, () => {
      if (!live()) return; if (!two) { const all = ["me", ...h.bags], skip = Math.floor(Math.random() * 3); two = all.filter((x, i) => i !== skip); two.push(at(two[0]), at(two[1])); swish(c, o, 1.5); }
      const [x, y, i, j] = two, u = t / len, a = Math.PI * u, mid = (i + j) / 2, r = (j - i) / 2; for (const [who, q] of [[x, 1], [y, -1]]) { const p = fwd(fwd(o, s, (mid - q * r * Math.cos(a) - 1) * 3.4), d, q * Math.abs(r) * 1.5 * Math.sin(a)); move(who, ground(c.dim, p)); }
      if (t === len) { if (x === "me") h.me = j; else x.i = j; if (y === "me") h.me = i; else y.i = i; }
    });
  }
  for (let t = 1; t < wait; t++) later(T + t, () => {
    if (!live()) return; h.open = true; if (t % 26 === 6) coins(c, c.boss.location, 1.3, 0.9); if (t % 26 === 16) sound(c.dim, c.boss.location, "dig.cloth", 1.2, 1, 20);
    if (t === wait - 1) { reveal(c, b); tee(c, 1.3, 2); put(c, "hv_burst_loot", ground(c.dim, c.boss.location), b.yaw, 0.8); b.q = [{ m: "FLIP" }, { m: "STAB2" }, { m: "STAB3" }]; endMove(c, b); return; }
    for (const p of combatants(c.dim, o, 16)) {
      if (dist2(p.location, c.boss.location) < 1.9) { found(c, b); return; }
      const k = h.bags.find((x) => x.e && dist2(p.location, spot(x.i)) < 1.6); if (!k) continue;
      const g = spot(k.i); h.bags.splice(h.bags.indexOf(k), 1); gone(k.e); put(c, "hv_burst_loot", g, b.yaw, 0.9); boom(c, g, 1.2, 1.2); tee(c, 1.6, 1.8); land(c, b, g, 2.6, red ? 12 : 9, { tell, kb: 1.2, up: 0.5 });
    }
  });
  return T + wait;
}
function found(c, b) { const at = ground(c.dim, c.boss.location); reveal(c, b); put(c, "hv_burst_loot", at, b.yaw, 1.1); coins(c, at, 0.9, 2); sound(c.dim, at, "mob.villager.hit", 1.4, 2, 40); shake(c.dim, at, 0.5, 0.3, 28); fall(c, b, "DIZZY", 55); }
const caught = (c, b) => { const at = ground(c.dim, c.boss.location); put(c, "hv_burst_loot", at, b.yaw, 0.8); coins(c, at, 0.9, 2); sound(c.dim, at, "mob.villager.hit", 1.4, 1.8, 40); fall(c, b, "DIZZY", 30); };
const jab = (h, pct, o) => swing(L, h, 3.5, pct, { shape: ["cone", 3.5, 90], kb: 0.2, up: 0.1, fx: (c, at, d) => { swish(c, at, 1.6); put(c, `hv_sweep_loot_${h}`, ground(c.dim, c.boss.location), yawOf(d), 0.62); }, ...o });
defineBoss2("db_goblin_cave", {
  ...FORM, downAnim: "trip", phaseAnim: { 3: "laugh" }, radius: 0.9, height: 2.6, rest: [18, 14, 13],
  hints: { LOOT: "달아납니다! 쫓아가 한 대만 때리면 굴러 넘어집니다", U: "짤랑거리는 자루를 찾으세요" },
  moves: {
    ...steps(3),
    STAB1: W("콕", "stab1", 9, { melee: true, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 1.9, 3); }, hits: jab("r", 6) }),
    STAB2: W("콕콕", "stab2", 6, { melee: true, link: 1, rec: 16, onAct(c, b, cur) { lunge(c, b, cur, 2, 1.9, 3); }, hits: jab("l", 6) }),
    STAB3: W("두 자루로", "stab3", 13, { melee: true, link: 4, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 1.9, 3); }, hits: jab("r", 11, { kb: 0.8, up: 0.3 }) }),
    SWING: W("자루 휘두르기", "swing", 18, { strong: true, melee: true, link: 5, rec: 28, onWu: (c, b, cur) => later(8, () => alive(c, b, cur) && coins(c, c.boss.location, 0.8, 1.4)), onAct(c, b, cur) { lunge(c, b, cur, 1.6, 2.6); }, hits: swing(L, "r", 4.8, 14, { kb: 1.6, up: 0.4 }) }),
    LOOT: W("슬쩍하기", "loot", 20, { act: 11, link: 1, rec: 26, onWu: (c) => tee(c, 1.8, 1), onAct(c, b, cur) { swish(c, cur.at, 1.2); glide(c, b, fwd(cur.at, cur.dir, Math.max(4, Math.min(10, gap(c) + 2.5))), 10); }, hits: [{ t: 0, len: 10, follow: true, shape: ["circle", 1.7], dmg: 7, kb: 0.3, up: 0.1, onHit(c, b) { b.cur.ctx.got = true; coins(c, c.boss.location, 1.6, 2); } }], onRec(c, b, cur) { after(b, cur.ctx.got ? "RUN" : "STUMBLE"); } }),
    RUN: { name: "내뺀다", tell: "none", noTurn: true, strong: true, armor: true, anim: "run", wu: 1, lead: 1, act: 64, link: 1, rec: 6,
      onAct(c, b, cur) {
        const v = b.vars; v.s = -(v.s ?? 1); tee(c, 1.9, 1.6);
        for (let t = 1; t < 64; t++) later(t, () => {
          const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; const o = c.boss.location, base = yawOf(toward(p.location, o)); if (t % 8 === 0) coins(c, o, 1.5, 0.8);
          for (const a of [32, -32, 75, -75, 115, -115]) { const y = base + a * v.s, d = dirOf(y); try { if (c.dim.getBlockFromRay({ x: o.x, y: o.y + 1, z: o.z }, d, { maxDistance: 1.8, includePassableBlocks: false })) continue; } catch {} const g = ground(c.dim, fwd(o, d, 0.2)); if (Math.abs(g.y - o.y) > 1.3) continue; b.yaw = y; try { c.boss.teleport(g, { rotation: { x: 0, y } }); } catch {} return; }
        });
      },
      onRec(c, b) { b.posture = Math.min(b.postureMax, b.posture + 20); after(b, "LAUGH"); } },
    LAUGH: { name: "메롱", tell: "none", noTurn: true, anim: "laugh", wu: 2, lead: 2, act: 28, link: 2, rec: 10, onAct(c, b) { aim(c, b); tee(c); } },
    STUMBLE: lies("제 발에 걸렸다", "trip", 44, { onAct: (c) => { coins(c, c.boss.location, 0.9, 1.6); sound(c.dim, c.boss.location, "mob.villager.hit", 1.5, 1.4, 28); } }),
    DIZZY: lies("자루째 굴렀다", "trip", 62),
    FAN: W("단검 부채", "fan", 12, { act: 9, link: 5, rec: 20,
      onAct(c, b, cur) { const hit = new Set(), dirs = FANS.map((a) => dirOf(b.yaw + a)); put(c, "hv_fan", { ...cur.at }, b.yaw, 1); swish(c, cur.at, 1.8); for (let k = 0; k < 7; k++) later(k + 1, () => { if (!valid(c.boss)) return; for (const p of combatants(c.dim, cur.at, 14)) { const r = Math.hypot(p.location.x - cur.at.x, p.location.z - cur.at.z); if (hit.has(p.id) || r < 1.6 * k - 0.3 || r > 1.6 * k + 1.9) continue; if (dirs.some((d) => inShape(p, ["line", 11.4, 0.5], cur.at, d))) { hit.add(p.id); strike(c, b, p, 9, { tell: "white", kb: 0.4, up: 0.15, from: cur.at }); } } }); } }),
    FLIP: W("머리 위로", "flip", 11, { noTurn: true, link: 1, rec: 20, onWu(c, b, cur) { aim(c, b); later(4, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; const d = toward(c.boss.location, p.location), k = Math.min(12, dist2(p.location, c.boss.location) + 1.9); swish(c, c.boss.location, 1.3); glide(c, b, { ...fwd(c.boss.location, d, k), y: ground(c.dim, p.location).y }, 6, 2.6, () => alive(c, b, cur) && aim(c, b)); }); }, hits: jab("r", 9) }),
    HIDE: { name: "어느 자루일까", tell: "none", noTurn: true, strong: true, armor: true, anim: "laugh", wu: 8, lead: 8, act: 130, link: 1, rec: 6, onAct(c, b, cur) { shell(c, b, cur, 2, 74, false); } },
    U: { name: "야바위", title: true, tip: "짤랑거리는 자루를 찾으세요", tell: "red", strong: true, noTurn: true, anim: "laugh", wu: 20, lead: 20, act: 190, link: 1, rec: 6, onWu: (c) => tee(c, 1.1, 2.2), onAct(c, b, cur) { shell(c, b, cur, 5, 92, true); } },
    SPIN: W("휘두르며 돌기", "flip", 11, { noTurn: true, link: 2, rec: 18, hits: spin(L, 3.4, 8) }),
  },
  combos: {
    1: [{ seq: ["STAB1", "STAB2"], max: 5, w: 1.6 }, { seq: ["STAB1", "STAB2", "STAB3"], max: 5, w: 3 }, { seq: ["STAB1", "STAB2", "SWING"], max: 5, w: 2 }, { seq: ["BACK", "LOOT"], max: 6, w: 2.4 }, { seq: ["LOOT"], min: 4, max: 11, w: 2.4 }, { seq: ["NEAR", "SWING"], min: 5, w: 1.4 }],
    2: [{ seq: ["STAB1", "STAB2", "STAB1", "STAB3"], max: 5, w: 2.6 }, { seq: ["FLIP", "STAB2", "STAB3"], max: 9, w: 2.4 }, { seq: ["BACK", "FAN"], max: 6, w: 2 }, { seq: ["FAN", "FLIP", "STAB3"], min: 4, w: 2 }, { seq: ["BACK", "HIDE"], w: 1.5 }, { seq: ["SIDE", "FAN", "LAUGH"], min: 4, w: 1.4 }],
    3: [{ seq: ["STAB1", "STAB2", "STAB1", "STAB2", "STAB3"], max: 5, w: 2.6 }, { seq: ["FLIP", "STAB2", "FLIP", "STAB3"], max: 9, w: 2.4 }, { seq: ["BACK", "FAN", "FAN"], max: 7, w: 2 }, { seq: ["FAN", "FLIP", "STAB2", "STAB3"], min: 4, w: 2 }, { seq: ["SIDE", "FLIP", "LAUGH"], w: 1.6 }],
  },
  reactions: { ...talk({ guard: ["SWING"], behind: ["SPIN"] }), guard: { after: 34, cd: 200, seq: (c, b) => (b.phase === 1 ? ["SWING"] : ["FLIP", "STAB3"]) }, behind: { after: 24, cd: 90, seq: (c, b) => (b.phase === 1 ? ["SWING"] : ["SPIN"]) }, flee: { after: 20, cd: 140, seq: (c, b) => (b.phase === 1 ? ["NEAR", "LOOT"] : ["NEAR", "FAN"]) }, far: { after: 90, cd: 200, seq: (c, b) => (b.phase === 1 ? ["LOOT"] : ["FAN", "NEAR"]) } },
  tick(c, b) { const h = b.vars.hide; if (h) { if (b.cur !== h.cur) reveal(c, b); else try { if (c.boss.nameTag) c.boss.nameTag = ""; } catch {} } sip(c, b, "STAB3", b.phase === 1 ? "LOOT" : "FAN", 5); },
  onHurt(c, b, by) {
    const h = b.vars.hide, id = b.cur?.id; if (h) { if (h.open) found(c, b); return 0; } if (holdUlt(b)) return 0;
    if (id === "RUN") { caught(c, b); return 1; } if (id === "DIZZY" || id === "STUMBLE") return 1.8; if (id === "LAUGH") return 1.3; return b.phase === 1 && fromBehind(c, b, by) ? 1.6 : 1;
  },
  onGroggy: reveal, onDeath: (c, b) => { for (const k of b.vars.hide?.bags ?? []) gone(k.e); },
  onPhase(c, b, to) { reveal(c, b); const at = { ...c.boss.location }; tee(c, 1.2, 2); if (to !== 2) return; later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, fwd(at, dirOf(b.yaw), -1.4)); put(c, "hv_burst_loot", g, b.yaw, 1.3); coins(c, g, 0.8, 2.6); boom(c, g, 0.8, 1.6); shake(c.dim, g, 0.6, 0.4, 32); }); },
});

// ───────── 가름 (db_spare_bonehound) — 「개는 개다. 뼈다귀를 차라」 ─────────
// 평타: 이어 문다. 첫 이빨이 그의 오른쪽에서 오면 두 번, 왼쪽에서 오면 네 번. 마지막은 물고 흔든다
// 덮칠 때마다 제 뼈가 하나 빠져 땅에 구른다(12초). 몸으로 차면 보던 쪽으로 날아가고, 그는 무엇을 하던 중이든 물러 간다. 등을 돌리고 씹는 동안 자세 피해 2배
// 2페이즈(60%): 갈비뼈가 열리고 새끼들이 나온다. 한 줄로 달려든다: 비켜서거나 박자에 맞춰 받아친다
// 3페이즈(30%): 「달 없는 사냥」 — 여덟 마리가 사방에서 차례로, 마지막에 어미가. 그 한 번을 받아치면 뼈가 다 흩어진다
const M = "marrow", howl = (c, p = 0.5, v = 2.2) => { sound(c.dim, c.boss.location, "mob.wolf.growl", p, v, 56); sound(c.dim, c.boss.location, "mob.wolf.whine", p * 0.8, v, 56); }, rattle = (c, at, p = 0.8, v = 1.4) => sound(c.dim, at, "mob.skeleton.hurt", p, v, 32);
const drop = (b, k) => { k.on = false; gone(k.e); const B = b.vars.bones ?? [], i = B.indexOf(k); if (i >= 0) B.splice(i, 1); };
function shed(c, b, at) {
  const k = { g: ground(c.dim, at), e: null, on: true }, under = new Set(), B = (b.vars.bones ??= []); k.e = put(c, "hv_bone", k.g, Math.random() * 360, 1); B.push(k); while (B.length > 3) drop(b, B[0]); rattle(c, k.g, 1.2); let told = false;
  for (let t = 6; t <= 236; t += 2) later(t, () => {
    if (!k.on) return; if (!valid(c.boss) || t === 236) { drop(b, k); return; }
    for (const q of combatants(c.dim, k.g, 6)) { const r = dist2(q.location, k.g); if (!told && r < 5) { told = true; hint(c, q, "BONE"); } if (t === 6 && r < 1.5) under.add(q.id); else if (r > 1.5) under.delete(q.id); else if (!under.has(q.id) && r < 1.3 && Math.abs(q.location.y - k.g.y) < 1.6) { punt(c, b, k, q); return; } }
  });
}
function punt(c, b, k, p) {
  let y = yawOf(toward(p.location, k.g)); try { y = p.getRotation().y; } catch {}
  drop(b, k); const to = ground(c.dim, fwd(k.g, dirOf(y), 9)); put(c, "hv_chunk_bone", k.g, y, 1, 9); swish(c, k.g, 1.5); rattle(c, k.g, 1.5, 1.6);
  later(11, () => { if (!valid(c.boss)) return; rattle(c, to, 1, 1.4); const n = { g: to, e: put(c, "hv_bone", to, y, 1), on: true }; if (b.mode === "groggy" || b.mode === "phase" || ["U", "CHEW", "FETCH", "REEL"].includes(b.cur?.id)) { gone(n.e); return; } if (b.vars.prey) gone(b.vars.prey.e); b.vars.prey = n; sound(c.dim, c.boss.location, "mob.wolf.bark", 0.6, 2, 40); fall(c, b, "FETCH"); if (b.mode === "flinch") { b.mode = "idle"; b.next = 0; } });
}
/** 새끼 한 마리: 그때 서 있던 자리를 지나 열세 블록을 달린다 */
function pup(c, b, from, to, pct) {
  const g = ground(c.dim, from), y = yawOf(toward(g, to)), d = dirOf(y), hit = new Set(), e = put(c, "hv_pup", g, y, 1); sound(c.dim, g, "mob.wolf.bark", 1.5, 1.4, 32);
  for (let t = 2; t <= 20; t++) later(t, () => { if (!valid(c.boss) || b.mode === "groggy" || !e) return; const at = fwd(g, d, 0.65 * t); for (const p of combatants(c.dim, at, 5)) if (!hit.has(p.id) && dist2(p.location, at) < 1.2 && Math.abs(p.location.y - at.y) < 1.7) { hit.add(p.id); b.vars.pup = now(); strike(c, b, p, pct, { tell: "white", strong: false, kb: 0.4, up: 0.2, from: at }); } });
}
const round = (c, a, r) => { const o = c.target.location, u = a * Math.PI / 180; return { x: o.x - Math.sin(u) * r, y: o.y, z: o.z + Math.cos(u) * r }; };
const fang = (pct, o) => [{ t: 0, len: 3, follow: true, shape: ["cone", 5.2, 80], dmg: pct, kb: 0.4, up: 0.15, fx: (c, at, d, b) => { const g = ground(c.dim, fwd(c.boss.location, d, 0.9)); put(c, "hv_bite", g, b.yaw, 1); sound(c.dim, g, "mob.evocation_fangs.attack", 0.8, 1.4, 32); swish(c, g, 0.9); }, ...o }];
const bound = { link: 8, rec: 30, onRec(c, b, cur) { shed(c, b, fwd(fwd(cur.at, side(cur.dir, Math.random() < 0.5 ? 1 : -1), 3.4), cur.dir, 1)); } };
defineBoss2("db_spare_bonehound", {
  ...FORM, downAnim: "reel", phaseAnim: { 3: "howl" }, phaseLen: { 2: 68, 3: 60 }, radius: 1.6, height: 3.4, rest: [18, 15, 14],
  hints: { BONE: "뼈다귀를 몸으로 차면 가름이 물러 갑니다" },
  moves: {
    ...steps(3.8),
    BITE1: W("물기", "bite1", 11, { melee: true, link: 1, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.3, 3); }, hits: fang(8) }),
    BITE2: W("되물기", "bite2", 8, { melee: true, link: 1, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.3, 3); }, hits: fang(8) }),
    BITE3: W("물고 흔들기", "bite3", 16, { strong: true, melee: true, link: 6, rec: 28, onWu: (c) => sound(c.dim, c.boss.location, "mob.wolf.growl", 0.7, 1.4, 32), onAct(c, b, cur) { lunge(c, b, cur, 3, 3.3, 3); }, hits: fang(14, { kb: 1.4, up: 0.4 }) }),
    RAKE: W("앞발 두 번", "rake", 15, { melee: true, link: 5, rec: 26, act: 9, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3.2, 4); }, hits: [...swing(M, "r", 5.2, 8, { shape: ["cone", 5.2, 110], kb: 0.2, len: 3 }), ...swing(M, "l", 5.2, 9, { t: 4, shape: ["cone", 5.2, 110], kb: 0.8 })] }),
    POUNCE: W("덮치기", "pounce", 24, { strong: true, ...bound, onWu(c, b, cur) { rattle(c, c.boss.location, 0.7); pounce(c, b, cur, 24, 7, 2.6); }, hits: crater(M, 4, 15) }),
    LAST: W("어미", "pounce", 24, { strong: true, ...bound, rec: 48, onWu(c, b, cur) { howl(c, 0.45); pounce(c, b, cur, 24, 7, 2.6); }, hits: crater(M, 4.6, 24) }),
    KICK: W("뒷발질", "kick", 8, { noTurn: true, act: 5, link: 6, rec: 18, onAct(c, b, cur) { const o = c.boss.location, d = dirOf(b.yaw + 180); swish(c, o, 0.8); put(c, "hv_crack_marrow", ground(c.dim, fwd(o, d, 1.4)), b.yaw + 180, 0.5); for (const p of combatants(c.dim, o, 8)) if (inShape(p, ["cone", 5, 100], o, d)) strike(c, b, p, 10, { tell: "white", strong: false, kb: 1.6, up: 0.4 }); } }),
    FETCH: { name: "물러 간다", tell: "none", noTurn: true, strong: true, armor: true, anim: "glide", wu: 1, lead: 1, act: 20, link: 1, rec: 4, onAct(c, b, cur) { const k = b.vars.prey; if (!k) return; const o = c.boss.location, d = toward(o, k.g), L = Math.max(0, dist2(o, k.g) - 2.2); b.yaw = yawOf(d); try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} if (L > 0.3) glide(c, b, { ...fwd(o, d, L), y: k.g.y }, 18, 0, null, () => b.cur === cur); }, onRec: (c, b) => after(b, "CHEW") },
    CHEW: lies("뼈다귀에 정신이 팔렸다", "chew", 56, { onAct(c, b, cur) { for (let t = 8; t < 54; t += 7) later(t, () => alive(c, b, cur) && sound(c.dim, cur.at, "random.eat", 0.5, 1.6, 28)); }, onRec(c, b) { gone(b.vars.prey?.e); b.vars.prey = null; rattle(c, c.boss.location, 0.9); } }),
    REEL: lies("뼈가 흩어졌다", "reel", 66),
    LITTER: { name: "새끼들", tell: "white", strong: true, armor: true, noTurn: true, anim: "howl", wu: 18, lead: 18, act: 38, link: 16, rec: 24, onWu: (c) => howl(c), onAct(c, b, cur) { const n = b.phase === 2 ? 3 : 4, a0 = b.yaw + 180, s = Math.random() < 0.5 ? 1 : -1; for (let i = 0; i < n; i++) later(3 + 9 * i, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; pup(c, b, round(c, a0 + s * (i - (n - 1) / 2) * 55, 8), p.location, 7); }); } },
    U: { name: "달 없는 사냥", title: true, tip: "마지막을 받아치세요", tell: "red", strong: true, noTurn: true, anim: "howl", wu: 20, lead: 20, act: 112, link: 1, rec: 20, onWu: (c) => howl(c, 0.35, 3),
      onAct(c, b, cur) {
        const a0 = Math.random() * 360, s = Math.random() < 0.5 ? 1 : -1; for (let i = 0; i < 8; i++) later(4 + 12 * i, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; pup(c, b, round(c, a0 + s * 135 * i, 8.5), p.location, 8); });
        later(44, () => { if (!alive(c, b, cur)) return; setAnim(c.boss, "glide"); let y = c.target ? yawOf(toward(c.target.location, c.boss.location)) : 0, r = Math.max(6, Math.min(11, gap(c))); for (let t = 1; t <= 64; t++) later(t, () => { if (!alive(c, b, cur) || !c.target || !valid(c.target)) return; r += (8.5 - r) * 0.06; y += s * 2.4; const g = ground(c.dim, round(c, y, r)); if (Math.abs(g.y - c.boss.location.y) > 1.4) return; b.yaw = y + s * 90; try { c.boss.teleport(g, { rotation: { x: 0, y: b.yaw } }); } catch {} }); });
      }, onRec: (c, b) => after(b, "LAST") },
  },
  combos: {
    1: [{ seq: ["BITE1", "BITE2"], max: 6.4, w: 2.6 }, { seq: [{ m: "BITE2", d: 3 }, "BITE1", "BITE2", "BITE3"], max: 6.4, w: 2.6 }, { seq: ["RAKE"], max: 6.4, w: 1.8 }, { seq: ["BACK", "POUNCE"], max: 7, w: 2 }, { seq: ["POUNCE"], min: 5, max: 16, w: 3 }, { seq: ["SIDE", "RAKE"], max: 8, w: 1.4 }, { seq: ["NEAR", "POUNCE"], min: 10, w: 1.4 }],
    2: [{ seq: ["BITE1", "BITE2"], max: 6.4, w: 2 }, { seq: [{ m: "BITE2", d: 3 }, "BITE1", "BITE2", "BITE3"], max: 6.4, w: 2.4 }, { seq: ["RAKE", "BITE3"], max: 6.4, w: 2 }, { seq: ["LITTER", "POUNCE"], w: 2.2 }, { seq: ["POUNCE", "BITE1", "BITE2"], min: 5, max: 16, w: 2.4 }, { seq: ["SIDE", "POUNCE"], w: 1.6 }],
    3: [{ seq: ["BITE1", "BITE2", "RAKE"], max: 6.4, w: 2.2 }, { seq: [{ m: "BITE2", d: 3 }, "BITE1", "BITE2", "BITE1", "BITE3"], max: 6.4, w: 2.4 }, { seq: ["LITTER", "POUNCE", "BITE3"], w: 2.4 }, { seq: ["POUNCE", { m: "POUNCE", d: 4 }], min: 4, max: 16, w: 2.4 }, { seq: ["SIDE", "RAKE", "POUNCE"], w: 1.8 }],
  },
  reactions: talk({ guard: ["BITE3"], behind: ["KICK"], flee: ["POUNCE"], far: ["NEAR", "POUNCE"] }),
  tick(c, b) { sip(c, b, "BITE3", "POUNCE", 6); },
  onParry(c, b) {
    if (now() - (b.vars.pup ?? -9) <= 2) { b.vars.pup = -9; const p = c.target; if (p && valid(p)) rattle(c, p.location, 1.6, 1.2); posture(c, b, 6); return true; }
    if (b.cur?.id !== "LAST") return false; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_marrow", g, b.yaw, 1.5); boom(c, g, 0.7, 2.2); rattle(c, g, 0.5, 2.4); shake(c.dim, g, 0.9, 0.6, 40); fall(c, b, "REEL", 48); return true;
  },
  onHurt(c, b, by) { if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "CHEW" || id === "REEL") return 2; return id === "FETCH" ? 1.4 : fromBehind(c, b, by) ? 1.2 : 1; },
  onGroggy(c, b) { gone(b.vars.prey?.e); b.vars.prey = null; },
  onDeath(c, b) { gone(b.vars.prey?.e); for (const k of [...(b.vars.bones ?? [])]) drop(b, k); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; howl(c, 0.45, 2.4); if (to !== 2) return; [12, 19, 25].forEach((t) => later(t, () => rattle(c, at, 0.5 + t / 50, 2))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_marrow", g, b.yaw, 1.2); howl(c, 0.35, 3); shake(c.dim, g, 0.7, 0.5, 40); [70, 180, 290].forEach((a) => { const y = b.yaw + a; put(c, "hv_pup", fwd(g, dirOf(y), 1.5), y, 1); }); }); },
});

// ───────── 바락 (db_out_island) — 「칼, 칼, 총. 총알은 돌려줄 수 있다」 ─────────
// 평타: 칼 두 번 뒤에 총. 총알을 받아치면 그에게 돌아간다(자세 30)
// 1페이즈: 왼팔이 닻이다. 쇠사슬째 던져 아홉 블록을 찍는다: 맞으면 끌려가고, 빗나가면 제 팔에 묶인다 — 그동안 2배, 등은 2.4배
// 2페이즈(60%): 외투가 타 버리고 닻을 떼어 낸다. 그 자리에 대포가 있다. 탕… 탕탕. 칼끝을 세우고 내달린다
// 3페이즈(30%): 「일제 사격」 — 배가 쏜다. 줄지어 떨어지는 포탄의 빈 곳으로. 그 사이사이 그도 쏘고, 마지막 한 발은 돌려줄 수 있다
const D = "deck", hoy = (c, p = 0.6, v = 1.8) => { sound(c.dim, c.boss.location, "mob.pillager.celebrate", p, v, 48); sound(c.dim, c.boss.location, "mob.ravager.roar", p + 0.4, v * 0.4, 40); };
const GUNS = new Set(["SHOT", "SHOT2"]);
/** 한 발: 한 틱에 네 블록. 벽 뒤는 맞지 않는다 */
function fire(c, b, hand, pct, dir = dirOf(b.yaw)) {
  const o = { ...c.boss.location }, muz = fwd(fwd(o, dir, 0.8), side(dir, hand), 0.4), hit = new Set(), cur = b.cur; let far = 17; put(c, "hv_shot", muz, yawOf(dir), 1); sound(c.dim, o, "random.explode", 1.5, 1.6, 48); sound(c.dim, o, "firework.blast", 0.7, 1.8, 48);
  try { const w = c.dim.getBlockFromRay({ x: o.x, y: o.y + 1.4, z: o.z }, dir, { maxDistance: 17, includePassableBlocks: false }); if (w?.block) far = Math.hypot(w.block.location.x + 0.5 - o.x, w.block.location.z + 0.5 - o.z); } catch {}
  for (let k = 1; k <= 4; k++) later(k, () => { if (!valid(c.boss)) return; const r1 = Math.min(far, 0.8 + 4 * k); for (const p of combatants(c.dim, o, 20)) if (!hit.has(p.id) && inShape(p, ["line", r1, 0.7], o, dir)) { hit.add(p.id); b.vars.shot = { t: now(), p, cur }; strike(c, b, p, pct, { tell: "white", strong: false, kb: 0.7, up: 0.15, from: o }); } });
}
/** 포탄 한 줄: 0.9초 뒤 떨어진다. 가운데 한 자리만 비어 있다(멀면 그에게 가까운 쪽: 마지막 한 발이 닿게) */
function broadside(c, b, yaw, pct, live) {
  const p = c.target; if (!p || !valid(p)) return; const d = dirOf(yaw), s = side(d, 1), near = (q) => dist2(fwd({ ...p.location }, s, q), c.boss.location), k = gap(c) > 9 ? (near(3) < near(-3) ? 3 : -3) : (Math.random() < 0.5 ? 1 : -1) * 3, g = ground(c.dim, fwd({ ...p.location }, s, k)); put(c, "hv_volley", g, yaw, 1); sound(c.dim, g, "firework.launch", 0.5, 2, 48);
  later(18, () => { if (!live()) return; boom(c, g, 0.7, 2); shake(c.dim, g, 0.6, 0.35, 36); for (const q of combatants(c.dim, g, 18)) { const x = (q.location.x - g.x) * s.x + (q.location.z - g.z) * s.z, z = (q.location.x - g.x) * d.x + (q.location.z - g.z) * d.z; if (Math.abs(x) > 1.7 && Math.abs(x) < 13.4 && Math.abs(z) < 1.5 && Math.abs(q.location.y - g.y) < 3) strike(c, b, q, pct, { tell: "red", strong: true, kb: 0.8, up: 0.6, from: g }); } });
}
const cutlass = (h, pct, o) => swing(D, h, 4.4, pct, { shape: ["cone", 4.4, 120], kb: 0.4, up: 0.15, fx: (c, at, d) => { put(c, `hv_sweep_deck_${h}`, ground(c.dim, c.boss.location), yawOf(d), 0.86); swish(c, at, 1.2); }, ...o });
defineBoss2("db_out_island", {
  ...FORM, phaseAnim: { 3: "spin" }, radius: 1.1, height: 3.9, rest: [18, 14, 12],
  hints: { SHOT: "총알은 받아치면 돌아갑니다", CAST: "닻을 옆으로 피하면 제 팔에 묶입니다" },
  moves: {
    ...steps(3.6),
    CUT1: W("칼 하나", "cut1", 13, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.6); }, hits: cutlass("r", 9) }),
    CUT2: W("칼 둘", "cut2", 9, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2, 2.6); }, hits: cutlass("l", 9) }),
    SHOT: W("그리고 총", "shot", 15, { act: 8, link: 5, rec: 26, onWu: (c, b, cur) => later(5, () => alive(c, b, cur) && sound(c.dim, c.boss.location, "random.click", 0.8, 2, 32)), onAct: (c, b) => fire(c, b, 1, 13) }),
    SHOT2: W("왼손 대포", "shot2", 9, { act: 7, link: 2, rec: 24, onWu: (c) => sound(c.dim, c.boss.location, "random.click", 1.1, 2, 32), onAct: (c, b) => fire(c, b, -1, 11) }),
    SWING: W("닻 휘두르기", "swing", 19, { strong: true, melee: true, link: 6, rec: 30, onWu: (c) => sound(c.dim, c.boss.location, "block.chain.hit", 0.6, 2, 32), onAct(c, b, cur) { lunge(c, b, cur, 1.8, 3); }, hits: swing(D, "l", 5.4, 16, { kb: 1.5, up: 0.4 }) }),
    CAST: W("닻 던지기", "cast", 25, { strong: true, act: 10, link: 2, rec: 26, onWu(c, b, cur) { for (let t = 8; t < 24; t += 4) later(t, () => alive(c, b, cur) && (swish(c, c.boss.location, 0.7 + t / 40), sound(c.dim, c.boss.location, "block.chain.hit", 0.8, 1.4, 32))); },
      hits: [{ t: 1, len: 3, shape: ["line", 9.4, 1.5], dmg: 10, fx(c, at, d, b) { const g = ground(c.dim, fwd(at, d, 8)); later(2, () => valid(c.boss) && (put(c, "hv_burst_deck", g, b.yaw, 0.8), boom(c, g, 0.7, 1.8), shake(c.dim, g, 0.5, 0.3, 32))); },
        onHit(c, b, p) { const cur = b.cur, from = { ...p.location }; cur.ctx.got = true; sound(c.dim, from, "block.chain.hit", 0.5, 2.4, 32); for (let k = 1; k <= 7; k++) later(k + 1, () => { if (!valid(p) || !alive(c, b, cur)) return; const to = fwd(c.boss.location, cur.dir, 2.4), u = k / 7; try { p.teleport({ x: from.x + (to.x - from.x) * u, y: from.y + (c.boss.location.y - from.y) * u + 0.7 * Math.sin(Math.PI * u), z: from.z + (to.z - from.z) * u }); } catch {} }); } }],
      onRec(c, b, cur) { after(b, cur.ctx.got ? "CUT2" : "ANCHORED"); } }),
    ANCHORED: lies("제 닻에 묶였다", "stuck", 48, { onAct(c, b, cur) { [8, 20, 33].forEach((t) => later(t, () => alive(c, b, cur) && (sound(c.dim, cur.at, "block.chain.hit", 0.5, 2, 32), sound(c.dim, cur.at, "mob.pillager.idle", 0.5, 1.4, 28)))); } }),
    PEG: W("의족 차기", "peg", 10, { tell: "red", melee: true, armor: true, link: 3, hits: [{ t: 0, len: 3, follow: true, shape: ["cone", 3.6, 90], dmg: 7, kb: 2.2, up: 0.3, fx: (c, at) => { sound(c.dim, at, "dig.wood", 0.6, 2, 32); swish(c, at, 1); } }] }),
    RUSH: W("칼끝 세우고 내달리기", "rush", 16, { strong: true, act: 9, link: 5, rec: 32, onAct(c, b, cur) { swish(c, cur.at, 0.7); glide(c, b, fwd(cur.at, cur.dir, Math.max(5, Math.min(11, gap(c) + 2))), 8); }, hits: [{ t: 0, len: 8, follow: true, shape: ["line", 3.4, 1.2], dmg: 15, kb: 1.2, up: 0.3, fx: (c, at, d, b) => put(c, "hv_crack_deck", ground(c.dim, at), b.yaw, 0.8) }] }),
    SPIN: W("휘돌아 베기", "spin", 12, { noTurn: true, link: 5, hits: spin(D, 4.6, 11) }),
    REEL: lies("제 총알에 맞았다", "down", 66),
    U: { name: "일제 사격", title: true, tip: "빈 곳으로! 마지막 한 발은 돌려주세요", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 146, rec: 40, onWu: (c) => hoy(c, 0.45, 2.6),
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur); let y0 = b.yaw;
        [1, 32, 64, 96].forEach((t, i) => later(t, () => { if (!live()) return; aim(c, b); y0 = b.yaw + (i % 2 ? 90 : 0); hoy(c, 0.8, 1.2); broadside(c, b, y0, 14, live); if (i > 1) later(9, () => live() && broadside(c, b, y0 + 90, 14, live)); }));
        [49, 81, 133].forEach((t, i) => { later(t - 14, () => live() && (aim(c, b), sound(c.dim, c.boss.location, "random.click", i === 2 ? 0.6 : 1.1, 2.4, 40))); later(t - 5, () => live() && aim(c, b)); later(t, () => { if (live()) { cur.ctx.last = i === 2; fire(c, b, -1, i === 2 ? 20 : 11); } }); });
      } },
  },
  combos: {
    1: [{ seq: ["CUT1", "CUT2", "SHOT"], max: 6, w: 3 }, { seq: ["CUT1", "CUT2", "SWING"], max: 6, w: 1.8 }, { seq: ["SWING"], max: 6, w: 1.4 }, { seq: ["PEG", "SHOT"], max: 4, w: 1.6 }, { seq: ["BACK", "CAST"], max: 7, w: 1.8 }, { seq: ["CAST"], min: 4, max: 9.4, w: 3 }, { seq: ["SHOT", "NEAR", "CUT1"], min: 6, w: 1.8 }],
    2: [{ seq: ["CUT1", "CUT2", "SHOT2"], max: 6, w: 2.6 }, { seq: ["CUT1", "CUT2", "CUT1", "SHOT"], max: 6, w: 2.2 }, { seq: ["PEG", "SHOT2", { m: "SHOT2", d: 9 }, "SHOT2"], max: 4, w: 1.6 }, { seq: ["SHOT", { m: "SHOT2", d: 6 }, "SHOT2"], min: 4, w: 1.8 }, { seq: ["RUSH"], min: 4, max: 11, w: 2.4 }, { seq: ["NEAR", "CUT1", "CUT2"], min: 5, w: 1.8 }, { seq: ["BACK", "RUSH", "CUT2"], max: 6, w: 1.8 }],
    3: [{ seq: ["CUT1", "CUT2", "CUT1", "CUT2", "SHOT2"], max: 6, w: 2.6 }, { seq: ["PEG", "SHOT2", { m: "SHOT2", d: 9 }, "SHOT2"], max: 4, w: 1.8 }, { seq: ["RUSH", "CUT2", "SHOT2"], min: 4, max: 11, w: 2 }, { seq: ["BACK", "SHOT", "RUSH", "CUT2"], max: 7, w: 2 }, { seq: ["SHOT", { m: "SHOT2", d: 6 }, "SHOT"], min: 4, w: 2 }, { seq: ["NEAR", "CUT1", "CUT2"], min: 5, w: 1.8 }],
  },
  reactions: { ...talk({ guard: ["PEG"], behind: ["SPIN"], far: ["SHOT", "NEAR"] }), flee: { after: 20, cd: 140, seq: (c, b) => (b.phase === 1 ? ["NEAR", "CAST"] : ["SHOT", "NEAR"]) } },
  tick(c, b) { sip(c, b, "PEG", "SHOT", 4); },
  onParry(c, b) {
    const s = b.vars.shot, cur = b.cur; if (!s || now() - s.t > 2) return false; b.vars.shot = null; if (!valid(s.p)) return false;
    const from = s.p.location, d = toward(from, c.boss.location), g = ground(c.dim, c.boss.location); put(c, "hv_shot", { ...from, y: from.y - 1 }, yawOf(d), 1); sound(c.dim, from, "random.anvil_land", 1.6, 1.6, 40); swish(c, from, 1.8);
    later(3, () => { if (!valid(c.boss)) return; put(c, "hv_burst_deck", g, b.yaw, 0.6); sound(c.dim, g, "mob.pillager.hurt", 0.6, 2, 40); shake(c.dim, g, 0.4, 0.25, 28); });
    if (cur?.id === "U" && cur.ctx.last) { fall(c, b, "REEL", 50); return true; }
    posture(c, b, cur?.id === "U" ? 18 : 30); if (b.mode !== "groggy" && cur && b.cur === cur && GUNS.has(cur.id) && !b.q.some((x) => GUNS.has(x.m))) endMove(c, b, true); return true;
  },
  onHurt(c, b, by) { if (holdUlt(b)) return 0; const id = b.cur?.id, back = fromBehind(c, b, by); if (id === "ANCHORED") return back ? 2.4 : 2; return id === "REEL" ? 2 : back ? 1.3 : 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; hoy(c, 0.5, 2.2); if (to !== 2) return; [6, 12, 18, 23].forEach((t) => later(t, () => sound(c.dim, at, "fire.ignite", 0.6 + t / 50, 1.6, 32))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_deck", g, b.yaw, 1.3); boom(c, g, 0.6, 2.2); hoy(c, 0.45, 2.6); shake(c.dim, g, 0.8, 0.6, 40); }); },
});
