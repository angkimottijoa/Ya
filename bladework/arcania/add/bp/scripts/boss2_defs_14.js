// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈방어〉 묶음 둘째 (docs/arcania/boss_redesign.md): 청동 태엽 거상(61) · 산호 대게왕(72)
//   치는 틱(wu)은 tools/bulwarkmoves.py 의 WU 와 같아야 한다(tools/sim/boss2_bulwarks.mjs 가 지킨다). 몸은 tools/bulwarks.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, fwd, side, aim, gap, sip, steps, lunge, land, boom, swish, alive, swing, spin, pounce, crater, fromBehind, holdUlt, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 2); if (b.cur) endMove(c, b); else if (b.mode === "idle") b.next = 0; };
const lies = (name, anim, act, o) => ({ name, tell: "none", noTurn: true, strong: true, armor: true, anim, wu: 2, lead: 2, act, link: 4, rec: 10, ...o });
const talk = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: o.behind }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });
/** 연계를 n번 하고 나면 반드시 id: 기다리면 온다는 것을 알 수 있게 */
const turns = (n, id, list) => { const f = (s, k) => Object.assign((c, b) => { b.vars.turn = k ? (b.vars.turn ?? 0) + 1 : 0; return s; }, { list: s }); return [{ seq: f([].concat(id), 0), when: (c, b) => (b.vars.turn ?? 0) >= n, w: 1e5 }, ...list.map((x) => ({ ...x, seq: f(x.seq, 1) }))]; };
const around = (p, k, a) => ({ x: p.x + k * Math.sin(a), y: p.y, z: p.z + k * Math.cos(a) });
/** 길 위를 구르는 것: at(k) = k틱에 o 에서 d 로 나아간 거리(없으면 null). 폭의 절반 w */
function rolls(c, b, o, d, ticks, at, w, pct, opt, clear) { const hit = opt.hit ?? new Set(); for (let k = 1; k <= ticks; k++) later(k, () => { if (!valid(c.boss) || b.mode === "groggy") return; if (clear?.has(k)) hit.clear(); const a1 = at(k), a0 = at(k - 1) ?? a1; if (a1 === null) return; for (const p of combatants(c.dim, o, 22)) { if (hit.has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z, a = x * d.x + z * d.z, s = Math.abs(x * d.z - z * d.x); if (a >= Math.min(a0, a1) - 1 && a <= Math.max(a0, a1) + 1 && s <= w + 0.3 && Math.abs(p.location.y - o.y) < 4) { hit.add(p.id); strike(c, b, p, pct, { tell: "white", kb: 0.8, up: 0.35, from: fwd(o, d, a0), ...opt }); } } }); }

// ───────── 청동 태엽 거상 (db_spare_bronze) — 「태엽을 감는 것은 등이다. 등을 돌리면 멈춘다」 ─────────
// 기계답게 움직인다: 뚝, 멈췄다가, 뚝. 두 팔은 피스톤이라 멀리 뻗고, 허리 위는 발과 따로 돈다(등 뒤도 안전하지 않다)
// 〈태엽 감기〉: 연계 셋을 하고 나면 태엽이 풀려, 무릎을 꿇고 스스로 감는다(3.6초). 앞은 철판이라 덜 들어간다. 등 뒤의 태엽 열쇠를 세 번 치면(무거운 한 방은 둘로 친다) 태엽이 터진다(자세 45, 3.6초 무방비, 2배). 내버려 두면 너무 감긴 채로 다섯 번을 몰아친다
// 2페이즈(60%): 배의 문이 뜯기고 톱날이 돈다. 허리를 돌리며 다가오고, 톱니바퀴를 둘 굴린다
// 3페이즈(30%): 「태엽 폭주」 — 그의 키만 한 톱니바퀴가 땅에서 솟아 겨눈 자리를 가로지른다. 처음이 가장 빠르고, 태엽이 풀릴수록 느려진다. 마지막 하나는 한참 뒤에 온다
const M = "works", clank = (c, at, p = 0.7, v = 1.4) => sound(c.dim, at, "random.anvil_land", p, v, 40), tock = (c, at, p = 0.6, v = 1.4) => sound(c.dim, at, "random.click", p, v, 40), hiss = (c, at, p = 0.6, v = 1.6) => sound(c.dim, at, "random.fizz", p, v, 40);
const KEYS = 3, PULL = [8, 20, 34, 51, 72, 99, 137];                                       // tools/bulwarkmoves.py 의 ULT
const piston = (h, len, dmg) => ({ onAct(c, b, cur) { lunge(c, b, cur, 2, 5); hiss(c, cur.at, 0.9); }, hits: [{ t: 0, len: 4, follow: true, shape: ["line", len, 2.6], dmg, kb: 1.2, up: 0.25, fx: (c, at, d, b) => { put(c, "hv_crack_works", ground(c.dim, fwd(at, d, 2)), b.yaw + (h === "r" ? 3 : -3), 0.62); clank(c, fwd(at, d, 5), 0.6); shake(c.dim, at, 0.4, 0.2, 28); } }] });
/** 굴러 나갔다가 돌아오는 톱니바퀴 */
function bowl(c, b, pct) {
  const o = ground(c.dim, c.boss.location), d = dirOf(b.yaw); put(c, "hv_cog", o, b.yaw, 1); clank(c, o, 0.9); swish(c, o, 0.5);
  rolls(c, b, o, d, 36, (k) => (k <= 15 ? 15 * (1 - (1 - k / 15) ** 2) : k <= 23 ? 15 : 15 * (1 - ((k - 23) / 13) ** 2)), 0.85, pct, {}, new Set([23]));
  later(17, () => valid(c.boss) && tock(c, fwd(o, d, 12), 0.5, 1.8));
}
defineBoss2("db_spare_bronze", {
  ...FORM, downAnim: "sprung", phaseAnim: { 3: "hammer" }, radius: 2, height: 5.2, rest: [16, 15, 16],
  hints: { WIND: "태엽을 감는 동안 등 뒤의 열쇠를 세 번 치면 태엽이 터집니다", GEAR: "굴러간 톱니바퀴는 되돌아옵니다. 그 길로 다시 들어가지 마세요", U: "톱니바퀴가 솟은 자리에서 옆으로 비키세요. 갈수록 느려지고, 마지막 하나는 늦게 옵니다" },
  moves: {
    ...steps(5.4),
    PUNCH1: W("피스톤 주먹", "punch1", 15, { melee: true, link: 3, ...piston("r", 7.6, 12) }),
    PUNCH2: W("반대 주먹", "punch2", 11, { melee: true, link: 3, ...piston("l", 7.6, 12) }),
    HAMMER: W("두 주먹", "hammer", 21, { strong: true, melee: true, link: 8, rec: 28, onWu: (c, b, cur) => [5, 10, 15].forEach((t) => later(t, () => alive(c, b, cur) && tock(c, c.boss.location, 0.5 + t / 40))), onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.6, 3); if (b.phase > 1) hiss(c, cur.at, 0.5, 2); }, hits: crater(M, 5.4, 18) }),
    TURN: W("허리 돌리기", "turn", 14, { noTurn: true, strong: true, act: 8, link: 5, rec: 22, onWu: (c, b, cur) => [3, 6, 9].forEach((t) => later(t, () => alive(c, b, cur) && tock(c, c.boss.location, 1.1, 1.6))), onAct(c, b, cur) { const k = b.phase > 1 ? Math.min(5, gap(c) - 2.5) : 0; if (k > 0.5) glide(c, b, fwd(cur.at, toward(cur.at, c.target.location), k), 7, 0, null, () => b.cur === cur); }, hits: spin(M, 6.6, 14) }),
    STEAM: W("배기", "steam", 20, { strong: true, act: 16, link: 6, rec: 24, onWu: (c, b, cur) => { hiss(c, c.boss.location, 0.4, 1); later(12, () => alive(c, b, cur) && clank(c, c.boss.location, 1.2, 1)); },
      onAct(c, b, cur) { const o = { ...cur.at }, d = cur.dir, hit = new Set(); put(c, "hv_steam", ground(c.dim, o), b.yaw, 1); hiss(c, o, 0.5, 2.6); shake(c.dim, o, 0.3, 0.6, 28); for (let k = 0; k < 16; k++) later(1 + k, () => { if (!alive(c, b, cur)) return; for (const p of combatants(c.dim, o, 14)) { if (hit.has(p.id) || !inShape(p, ["cone", Math.min(11.6, 3 + 1.4 * k), 40], o, d)) continue; hit.add(p.id); strike(c, b, p, 14, { tell: "white", strong: true, kb: 1.3, up: 0.2, from: o }); } }); } }),
    GEAR: W("톱니 굴리기", "gear", 19, { act: 12, link: 6, rec: 26, onWu(c) { for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "GEAR"); }, onAct(c, b, cur) { bowl(c, b, 13); if (b.phase > 1) later(9, () => { if (!alive(c, b, cur)) return; aim(c, b); bowl(c, b, 13); }); } }),
    LEAP: W("도약 내려찍기", "leap", 24, { strong: true, link: 8, rec: 28, onWu(c, b, cur) { hiss(c, c.boss.location, 0.5, 1.6); pounce(c, b, cur, 24, 9, 2.6); }, hits: crater(M, 5.4, 17) }),
    WIND: { name: "태엽 감기", tell: "none", noTurn: true, strong: true, armor: true, anim: "wind", wu: 12, lead: 12, act: 72, link: 2, rec: 12, onWu(c, b) { b.vars.key = 0; hiss(c, c.boss.location, 0.4, 2); for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "WIND"); },
      onAct(c, b, cur) { for (let i = 0; i < 9; i++) later(1 + 8 * i, () => alive(c, b, cur) && tock(c, c.boss.location, 0.5 + 0.1 * i, 2)); later(71, () => { if (b.cur !== cur) return; const g = ground(c.dim, c.boss.location); clank(c, g, 1.4, 2); hiss(c, g, 0.7, 2); b.q = ["PUNCH1", "PUNCH2", "PUNCH1", "PUNCH2", "HAMMER"].map((m) => ({ m })); }); } },
    SPRUNG: lies("태엽이 터졌다", "sprung", 72),
    REEL: lies("태엽이 다 풀렸다", "sprung", 72),
    U: { name: "태엽 폭주", title: true, tip: "바퀴가 솟은 자리에서 옆으로 비키세요. 갈수록 느려지고, 마지막은 늦게 옵니다", tell: "red", strong: true, armor: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 164, rec: 14, onWu: (c) => { const l = c.boss.location; clank(c, l, 0.4, 2.8); hiss(c, l, 0.3, 2.6); shake(c.dim, l, 0.5, 1, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), g = ground(c.dim, c.boss.location); put(c, "hv_burst_works", g, b.yaw, 1.3); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.8, 0.5, 48); land(c, b, g, 4.4, 14, { tell: "red", kb: 1.6 }); b.vars.lanes = [];
        PULL.forEach((t, i) => later(t, () => {
          const q = c.target; if (!live() || !q || !valid(q)) return; const to = ground(c.dim, q.location), y0 = yawOf(toward(g, to)) + 90, y = y0 + (i % 2 ? 180 : 0) + Math.random() * 50 - 25;      // 그를 비켜, 겨눈 사람을 가로지른다
          tock(c, g, 1.2 - 0.1 * i, 2.4); clank(c, to, 0.5, 1.4); shake(c.dim, to, 0.3, 0.5, 30);
          for (const a of i === PULL.length - 1 ? [y, y + 90] : [y]) { const d = dirOf(a), hit = new Set(); put(c, "hv_greatcog", to, a, 1); b.vars.lanes.push({ o: to, d, t: now() }); rolls(c, b, to, d, 25, (k) => (k < 9 ? null : -12 + 23.8 * Math.min(1, (k - 9) / 15)), 1.25, 18, { tell: "red", strong: true, kb: 1.4, up: 0.5, hit }); }
          later(9, () => live() && sound(c.dim, to, "mob.irongolem.walk", 0.4, 2.6, 40));
        }));
        later(163, () => live() && (hiss(c, g, 0.3, 3), put(c, "hv_cogs", g, b.yaw, 1)));
      } },
  },
  combos: {
    1: turns(3, "WIND", [{ seq: ["PUNCH1", "PUNCH2"], max: 9, w: 2.4 }, { seq: ["PUNCH1", "HAMMER"], max: 7.6, w: 2 }, { seq: ["TURN"], max: 6, w: 1.4 }, { seq: ["STEAM"], min: 3, w: 1.6 }, { seq: ["GEAR", "PUNCH1"], min: 5, w: 2.2 }, { seq: ["NEAR", "PUNCH1", "PUNCH2"], min: 7, w: 2 }]),
    2: turns(3, "WIND", [{ seq: ["PUNCH1", "PUNCH2", "TURN"], max: 9, w: 2.4 }, { seq: ["TURN", "HAMMER"], max: 7.6, w: 2 }, { seq: ["STEAM", "PUNCH1"], min: 3, w: 1.8 }, { seq: ["GEAR", "LEAP"], min: 5, w: 2.4 }, { seq: ["LEAP", "TURN"], min: 6, w: 2 }, { seq: ["PUNCH1", "PUNCH2", "HAMMER"], max: 8, w: 1.6 }]),
    3: turns(3, "WIND", [{ seq: ["PUNCH1", "PUNCH2", "TURN", "HAMMER"], max: 9, w: 2.4 }, { seq: ["TURN", "STEAM"], max: 7.6, w: 1.8 }, { seq: ["GEAR", "LEAP", "TURN"], min: 5, w: 2.4 }, { seq: ["LEAP", "HAMMER"], min: 6, w: 2 }, { seq: ["STEAM", "PUNCH1", "PUNCH2"], min: 3, w: 1.8 }]),
  },
  reactions: talk({ guard: ["HAMMER"], behind: ["TURN"], flee: ["LEAP"], far: ["GEAR", "LEAP"] }),
  tick(c, b) { sip(c, b, "PUNCH2", "LEAP", 9); },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0; const id = b.cur?.id, l = c.boss.location; if (id === "SPRUNG" || id === "REEL") return 2; if (id !== "WIND" || (b.mode !== "act" && b.mode !== "wu")) return 1;
    if (!fromBehind(c, b, by)) { clank(c, l, 1.8, 0.7); return 0.4; }
    const n = (b.vars.key = (b.vars.key ?? 0) + (lvl >= 3 ? 2 : 1)); sound(c.dim, l, "random.orb", 0.7 + 0.2 * Math.min(n, 4), 1.4, 24); clank(c, l, 0.9 + 0.2 * n, 1); if (n < KEYS) return 1.2;
    const g = ground(c.dim, l); put(c, "hv_cogs", g, b.yaw, 1); clank(c, g, 0.4, 2.8); sound(c.dim, g, "random.break", 0.4, 2.8, 48); hiss(c, g, 0.4, 2.6); boom(c, g, 0.8, 2); shake(c.dim, g, 0.9, 0.5, 40); fall(c, b, "SPRUNG", 45); return 1;
  },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.turn = to === 2 ? 2 : 0; clank(c, at, 0.4, 3); hiss(c, at, 0.3, 2.4); if (to === 2) { [8, 14, 19, 23, 26].forEach((t) => later(t, () => tock(c, at, 0.4 + t / 30, 2.4))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_cogs", g, b.yaw, 1.15); put(c, "hv_burst_works", g, b.yaw, 1.5); sound(c.dim, g, "random.break", 0.4, 2.8, 48); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); } },
});

// ───────── 산호 대게왕 (db_spare_crab) — 「일어서면 배가 보인다. 물러서지 말고 배를 쳐라」 ─────────
// 앞은 두 집게가 막는다(0.6배). 쉬는 틈과 등 뒤는 그대로 들어간다. 발은 여덟, 옆으로 달린다
// 〈일어서기〉: 연계 셋마다 크게 일어섰다 덮친다(1.8초). 그 사이 발밑에 붙어 배를 세 번 치면(무거운 한 방이면 바로) 제 배에 눌려 뒤집힌다(자세 45, 3.6초 무방비, 2배). 못 치면 땅이 크게 꺼진다
// 거품: 밟으면 느려진다. 5초쯤 남는다
// 2페이즈(60%): 등의 배가 부서지고 닻이 남는다. 〈닻 돌리기〉는 붙으면 안전하고, 〈닻 던지기〉에 맞으면 끌려간다
// 3페이즈(30%): 「가라앉은 함대」 — 땅속으로 들어가 집게로 밑에서 친다. 땅이 부풀면 비킨다. 나중에는 양쪽에서 온다. 거품이 크게 끓는 자리에서 온몸이 솟는다
const R = "wreck", chirr = (c, p = 0.5, v = 2) => sound(c.dim, c.boss.location, "mob.spider.say", p, v, 48), wood = (c, at, p = 0.6, v = 1.8) => sound(c.dim, at, "dig.wood", p, v, 40), splash = (c, at, p = 0.7, v = 1.6) => sound(c.dim, at, "random.splash", p, v, 40), chain = (c, at, p = 0.7, v = 1.8) => sound(c.dim, at, "random.anvil_land", p, v, 36);
/** 거품 더미: 있는 동안 밟은 사람이 느려진다 */
const bed = (c, b, g, size = 1) => { const e = put(c, "hv_foam", g, Math.random() * 360, size); (b.vars.foam ??= []).push({ e, g, r: 2.5 * size, t: now() + 80 }); };
function spit(c, b, to) {
  const from = { ...c.boss.location }, d = Math.max(2, Math.min(22, dist2(from, to))), dir = toward(from, to), at = fwd(from, dir, d); put(c, "hv_chunk_foam", from, yawOf(dir), 1, d); splash(c, from, 1.2);
  later(12, () => { if (!valid(c.boss)) return; const g = ground(c.dim, { ...at, y: to.y }); bed(c, b, g); splash(c, g, 0.7); land(c, b, g, 2.0, 9, { strong: false, kb: 0.4, up: 0.15 }); });
}
/** 땅속에서 집게: 14틱 뒤에 솟는다 */
function nip(c, b, live, at) { const g = ground(c.dim, at); put(c, "hv_pincer", g, Math.random() * 360, 1); wood(c, g, 0.5, 1.4); shake(c.dim, g, 0.25, 0.5, 24); later(14, () => { if (!live()) return; boom(c, g, 1.1, 1); shake(c.dim, g, 0.5, 0.25, 28); land(c, b, g, 2.2, 17, { tell: "red", kb: 0.6, up: 0.8 }); }); later(19, () => live() && chain(c, g, 1.4, 1)); }
defineBoss2("db_spare_crab", {
  ...FORM, downAnim: "over", phaseAnim: { 3: "crush" }, radius: 2.4, height: 4.4, rest: [16, 15, 16],
  hints: { REAR: "일어선 동안 배를 세 번 치면(무거운 한 방이면 바로) 뒤집힙니다", SWING: "닻은 멀리 돕니다. 바짝 붙으세요", CAST: "닻에 맞으면 끌려갑니다. 옆으로 비키세요", U: "땅이 부풀면 비키세요. 거품이 크게 끓으면 멀리 벗어나세요" },
  moves: {
    ...steps(5.2),
    SNAP1: W("집게", "snap1", 13, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 4); }, hits: swing(R, "r", 6.4, 12) }),
    SNAP2: W("반대 집게", "snap2", 10, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 4); }, hits: swing(R, "l", 6.4, 12) }),
    CRUSH: W("집게 내려찍기", "crush", 18, { strong: true, melee: true, link: 6, rec: 26, onWu: (c) => chirr(c, 0.7, 1.4), onAct(c, b, cur) { lunge(c, b, cur, 2.4, 4.4, 3); const o = ground(c.dim, fwd(cur.at, cur.dir, Math.min(4.6, Math.max(3, gap(c))))); put(c, "hv_burst_wreck", o, b.yaw, 1); boom(c, o, 0.7, 1.6); shake(c.dim, o, 0.6, 0.4, 32); land(c, b, o, 3.8, 18); } }),
    RUSH: W("옆걸음 돌진", "rush", 18, { strong: true, act: 13, link: 6, rec: 26, onWu: (c, b, cur) => [4, 8, 12].forEach((t) => later(t, () => alive(c, b, cur) && wood(c, c.boss.location, 1.2, 1.2))), onAct(c, b, cur) { swish(c, cur.at, 0.5); glide(c, b, fwd(cur.at, cur.dir, Math.max(8, Math.min(18, gap(c) + 5))), 11, 0, null, () => b.cur === cur); for (let t = 1; t < 11; t += 3) later(t, () => alive(c, b, cur) && (wood(c, c.boss.location, 0.8), shake(c.dim, c.boss.location, 0.35, 0.15, 28))); }, hits: [{ t: 0, len: 11, follow: true, shape: ["line", 3.8, 4], dmg: 17, kb: 1.7, up: 0.5 }] }),
    SPIN: W("뱃머리 돌리기", "spin", 13, { noTurn: true, strong: true, act: 7, link: 5, rec: 22, hits: spin(R, 6.4, 14) }),
    FOAM: W("거품 뿜기", "foam", 18, { act: 16, link: 5, rec: 22, onAct(c, b, cur) { [0, 6, 11].forEach((t, i) => later(Math.max(1, t), () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; spit(c, b, i ? around(p.location, 0.8, Math.random() * 6.28) : { ...p.location }); })); } }),
    REAR: W("일어서 덮치기", "rear", 36, { strong: true, armor: true, noTurn: true, act: 8, link: 6, rec: 30, onWu(c, b) { b.vars.belly = 0; chirr(c, 0.4, 2.8); wood(c, c.boss.location, 0.4, 2); for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "REAR"); }, hits: crater(R, 7.2, 24) }),
    SWING: W("닻 돌리기", "swing", 18, { noTurn: true, strong: true, act: 8, link: 6, rec: 24, onWu(c, b, cur) { [2, 8, 14].forEach((t) => later(t, () => alive(c, b, cur) && chain(c, c.boss.location, 0.6 + t / 40, 1.4))); for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "SWING"); }, hits: [{ t: 1, len: 5, shape: ["ring", 4.2, 9.4, 3], dmg: 17, kb: 1.6, up: 0.4, fx: (c, at, d, b) => { const g = ground(c.dim, c.boss.location); put(c, "hv_sweep_wreck_r", g, b.yaw, 1.8); put(c, "hv_sweep_wreck_r", g, b.yaw + 180, 1.8); swish(c, at, 0.4); chain(c, at, 0.5); } }] }),
    CAST: W("닻 던지기", "cast", 17, { strong: true, act: 9, link: 4, rec: 26, onWu(c) { for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "CAST"); }, onAct(c, b, cur) { const o = { ...cur.at }, d = cur.dir, hit = new Set(); swish(c, o, 0.5); chain(c, o, 0.6); put(c, "hv_crack_wreck", ground(c.dim, fwd(o, d, 1.5)), b.yaw, 1.2); for (let k = 1; k <= 5; k++) later(k, () => { if (!alive(c, b, cur)) return; for (const p of combatants(c.dim, o, 14)) { if (hit.has(p.id) || !inShape(p, ["line", 2.3 * k, 1.8], o, d)) continue; hit.add(p.id); strike(c, b, p, 14, { tell: "white", strong: false, kb: 0.45 * Math.max(1, dist2(p.location, o) - 3), up: 0.3, from: fwd(p.location, d, 4) }); } }); later(5, () => alive(c, b, cur) && boom(c, fwd(o, d, 10), 0.8, 1.2)); } }),
    OVER: lies("제 배에 깔렸다", "over", 72),
    REEL: lies("뒤집혔다", "over", 72),
    U: { name: "가라앉은 함대", title: true, tip: "땅이 부풀면 비키세요. 거품이 크게 끓으면 멀리 벗어나세요", tell: "red", strong: true, armor: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 142, rec: 14, onWu: (c) => { chirr(c, 0.35, 3); shake(c.dim, c.boss.location, 0.4, 1, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), g = ground(c.dim, c.boss.location), tgt = () => (c.target && valid(c.target) ? c.target.location : g); put(c, "hv_burst_wreck", g, b.yaw, 1.3); boom(c, g, 0.6, 2); shake(c.dim, g, 0.7, 0.8, 48); land(c, b, g, 4.4, 14, { tell: "red", kb: 1.6 }); b.vars.nips = [];
        later(18, () => { if (live()) b.invulnUntil = now() + 100; });
        const at = (t, f) => later(t, () => { if (!live()) return; for (const q of f()) { b.vars.nips.push({ g: { ...q }, r: 2.2, t: now() }); nip(c, b, live, q); } });
        at(24, () => [{ ...tgt() }]); at(40, () => [{ ...tgt() }]); at(54, () => [{ ...tgt() }]);
        at(70, () => { const p = tgt(), s = side(toward(g, p), 1); return [fwd(p, s, 2.1), fwd(p, s, -2.1)]; }); at(86, () => { const p = tgt(), d = toward(g, p); return [fwd(p, d, 2.1), fwd(p, d, -2.1), { ...p }]; });
        later(92, () => { if (!live()) return; const o = ground(c.dim, tgt()); b.vars.well = { g: o, t: now() }; bed(c, b, o, 1.9); chirr(c, 0.35, 2.6); shake(c.dim, o, 0.4, 1.4, 40); glide(c, b, o, 20, 0, null, live); for (let i = 0; i < 4; i++) later(7 * i, () => live() && wood(c, o, 0.4 + 0.1 * i, 2)); });
        later(121, () => { if (!live()) return; const o = ground(c.dim, c.boss.location); put(c, "hv_timbers", o, b.yaw, 1); put(c, "hv_burst_wreck", o, b.yaw, 1.3); boom(c, o, 0.5, 2.6); splash(c, o, 0.4, 3); shake(c.dim, o, 1, 0.6, 56); land(c, b, o, 4.6, 24, { tell: "red", kb: 1.8, up: 0.9 }); });
        later(127, () => { if (!live()) return; const o = ground(c.dim, c.boss.location); put(c, "hv_burst_wreck", o, b.yaw + 20, 1.9); boom(c, o, 0.4, 2.6); shake(c.dim, o, 1, 0.8, 56); land(c, b, o, 6.8, 20, { tell: "red", kb: 2, up: 0.6 }); });
      } },
  },
  combos: {
    1: turns(3, "REAR", [{ seq: ["SNAP1", "SNAP2"], max: 7.6, w: 2.4 }, { seq: ["SNAP1", "CRUSH"], max: 7.6, w: 2 }, { seq: ["FOAM", "RUSH"], min: 5, w: 2.4 }, { seq: ["SIDE", "RUSH"], min: 5, w: 1.8 }, { seq: ["SPIN"], max: 6, w: 1.2 }, { seq: ["NEAR", "SNAP1", "SNAP2"], min: 6.6, w: 1.8 }]),
    2: turns(3, "REAR", [{ seq: ["SNAP1", "SNAP2", "CRUSH"], max: 7.6, w: 2.4 }, { seq: ["SWING", "SNAP1"], w: 2.2 }, { seq: ["CAST", "CRUSH"], min: 4, max: 12, w: 2.4 }, { seq: ["FOAM", "RUSH"], min: 5, w: 2 }, { seq: ["RUSH", "SPIN"], min: 5, w: 1.6 }]),
    3: turns(3, "REAR", [{ seq: ["SNAP1", "SNAP2", "CRUSH"], max: 7.6, w: 2.2 }, { seq: ["SWING", "SPIN"], w: 2.2 }, { seq: ["CAST", "SNAP1", "SNAP2"], min: 4, max: 12, w: 2.4 }, { seq: ["FOAM", "RUSH", "SPIN"], min: 5, w: 2 }, { seq: ["RUSH", "SWING"], min: 5, w: 1.8 }]),
  },
  reactions: talk({ guard: ["CRUSH"], behind: ["SPIN"], flee: ["RUSH"], far: ["FOAM", "RUSH"] }),
  tick(c, b) {
    sip(c, b, "SNAP2", "RUSH", 8); const f = b.vars.foam; if (!f?.length) return; const t = now(); b.vars.foam = f.filter((x) => t < x.t && x.e && valid(x.e)); if (t % 10 > 1) return;
    for (const p of combatants(c.dim, c.boss.location, 30)) if (b.vars.foam.some((x) => dist2(p.location, x.g) <= x.r && Math.abs(p.location.y - x.g.y) < 1.6)) try { p.addEffect("slowness", 16, { amplifier: 1, showParticles: false }); } catch {}
  },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0; const id = b.cur?.id, l = c.boss.location; if (id === "OVER" || id === "REEL") return 2; const back = fromBehind(c, b, by);
    if (id === "REAR" && b.mode === "wu") {
      if (back) return 1; const n = (b.vars.belly = (b.vars.belly ?? 0) + (lvl >= 3 ? 3 : 1)); sound(c.dim, l, "random.orb", 0.7 + 0.2 * Math.min(n, 4), 1.4, 24); if (n < 3) return 1.5;
      const g = ground(c.dim, fwd(l, dirOf(b.yaw), -3)); later(9, () => { if (!valid(c.boss)) return; put(c, "hv_timbers", g, b.yaw, 0.9); put(c, "hv_burst_wreck", g, b.yaw, 1.3); wood(c, g, 0.4, 3); boom(c, g, 0.6, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); chirr(c, 0.8, 2.6); fall(c, b, "OVER", 45); return 1;
    }
    if (back || b.mode === "rec" || b.mode === "idle") return 1; sound(c.dim, l, "random.break", 1.6, 0.5, 20); return 0.6;
  },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.turn = to === 2 ? 2 : 0; chirr(c, 0.4, 3); if (to === 2) { [10, 16, 22].forEach((t) => later(t, () => wood(c, at, 0.4 + t / 60, 2.4))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_timbers", g, b.yaw, 1.2); put(c, "hv_burst_wreck", g, b.yaw, 1.5); sound(c.dim, g, "random.break", 0.4, 2.8, 48); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); } },
});
