// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈관통〉 묶음 둘째 (docs/arcania/boss_redesign.md): 달빛 사슴왕 은월(49) · 망자의 장군 아크론(82) · 궁기(85)
//   치는 틱(wu)은 tools/lancermoves.py 의 WU 와 같아야 한다(tools/sim/boss2_lancers.mjs 가 지킨다). 몸은 tools/lancers.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, angDiff, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, land, boom, swish, alive, swing, spin, pounce, crater, holdUlt, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 2); if (b.cur) endMove(c, b); else if (b.mode === "idle") b.next = 0; };
const lies = (name, anim, act, o) => ({ name, tell: "none", noTurn: true, strong: true, armor: true, anim, wu: 2, lead: 2, act, link: 4, rec: 10, ...o });
const talk = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: o.behind }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });
/** 연계를 n번 하고 나면 반드시 id: 기다리면 온다는 것을 알 수 있게 */
const turns = (n, id, list) => { const f = (s, k) => Object.assign((c, b) => { b.vars.turn = k ? (b.vars.turn ?? 0) + 1 : 0; return s; }, { list: s }); return [{ seq: f([].concat(id), 0), when: (c, b) => (b.vars.turn ?? 0) >= n, w: 1e5 }, ...list.map((x) => ({ ...x, seq: f(x.seq, 1) }))]; };
/** 찌르기 한 번: 길고 좁다 */
const stab = (m, len, w, pct, o = {}) => [{ t: 0, len: 3, follow: true, shape: ["line", len, w], dmg: pct, kb: 0.5, up: 0.12, fx: (c, at) => { swish(c, at, 1.1); sound(c.dim, at, "item.trident.throw", 0.8, 1.2, 32); }, ...o }];
const deep = (m, len, w, pct, o = {}) => stab(m, len, w, pct, { kb: 1.2, up: 0.3, fx: (c, at, d, b) => { swish(c, at, 0.7); put(c, `hv_crack_${m}`, fwd(ground(c.dim, at), d, 0.6), b.yaw, len / 9); boom(c, fwd(at, d, 4), 1, 1); shake(c.dim, at, 0.4, 0.3, 28); }, ...o });
/** 곧게 달리는 것(물줄기 · 화살): speed 블록/틱, len 까지. 몸 너비 w */
function shoot(c, b, live, o, d, len, speed, w, pct, opt = {}) {
  const hit = new Set(); for (let k = 0; k * speed < len; k++) later(1 + k, () => { if (!live()) return; for (const p of combatants(c.dim, o, len + 3)) { if (hit.has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z, a = x * d.x + z * d.z, s = Math.abs(x * d.z - z * d.x); if (a > k * speed - 1 && a <= (k + 1) * speed + 0.4 && s <= w / 2 + 0.3 && Math.abs(p.location.y - o.y) < 3.4) { hit.add(p.id); strike(c, b, p, pct, { tell: "white", kb: 0.5, up: 0.12, ...opt }); } } });
}

/** 땅에서 솟는 것: 0.6초 뒤 반지름 r */
function rise(c, b, name, at, r, pct, o = {}) { const g = ground(c.dim, at); put(c, name, g, Math.random() * 360, o.size ?? 1); sound(c.dim, g, "dig.gravel", 0.7, 1.2, 28); later(o.wait ?? 12, () => { if (!valid(c.boss) || (o.live && !o.live())) return; boom(c, g, o.pitch ?? 1.1, 0.9); shake(c.dim, g, 0.35, 0.25, 24); land(c, b, g, r, pct, { up: 0.7, kb: 0.5, ...(o.hit ?? {}) }); }); }
const around = (p, k, a) => ({ x: p.x + k * Math.sin(a), y: p.y, z: p.z + k * Math.cos(a) });
/** 달리는 이의 옆이나 뒤에서 쳤나 */
const flank = (c, cur, by) => Math.abs(angDiff(yawOf(toward(c.boss.location, by.location)), yawOf(cur.dir))) > 55;

// ───────── 달빛 사슴왕 은월 (db_moon_forest) — 「달이 다 차거든, 그 달을 돌려주어라」 ─────────
// 뿔 사이의 달이 싸울 때마다 조금씩 찬다(초승 → 보름). 다 차면 〈보름달〉: 고개를 뒤로 젖혔다가 달을 곧게 굴려 보낸다
//   그 달을 받아치면 되돌아가 그의 이마에서 깨진다(자세 45, 4초 무방비, 2배). 비키면 피할 수는 있지만 달은 다시 차기 시작한다
// 뛰고 나면 달빛 발자국이 남는다: 0.8초 뒤 그 자리에서 빛이 솟는다
// 2페이즈(60%): 뿔이 자란다. 발을 구르면 땅에서 뿔이 돋고, 걸음마다 발자국이 남는다
// 3페이즈(30%): 「만월」 — 하늘에서 발자국이 내려온다(걸어서 피한다). 그리고 달이 두 번 온다: 어느 것이든 받아치면 깨진다
const N = "night", chime = (c, at, p = 0.8, v = 1.8) => sound(c.dim, at, "block.bell.hit", p, v, 44), trot = (c, at, v = 1.2) => sound(c.dim, at, "mob.horse.wood", 0.8, v, 32);
const print = (c, b, at, pct, o = {}) => { chime(c, at, 1.5, 0.7); rise(c, b, "hv_hoof", at, 1.9, pct, { wait: 16, pitch: 1.4, ...o }); };
const wax = (c, b, n) => { if (b.vars.moon === n) return; if (n > (b.vars.moon ?? 1) && n > 1) chime(c, c.boss.location, 0.5 + 0.25 * n, n === 4 ? 2.4 : 1.2); b.vars.moon = n; try { c.boss.setProperty("rpg:moon", n); } catch {} };
const isBall = (b) => b.vars.ball && now() - b.vars.ball.t0 < 24;
/** 달: 24블록을 20틱에 간다. 받아친 사람 자리에서 되돌아간다 */
function rollMoon(c, b, live, pct) {
  aim(c, b); const o = { ...c.boss.location }, d = dirOf(b.yaw), hit = new Set(), ball = (b.vars.ball = { t0: now(), e: put(c, "hv_moon", ground(c.dim, o), b.yaw, 1), d, at: o }); wax(c, b, 0); chime(c, o, 0.4, 2.8); swish(c, o, 0.6);
  const on = () => valid(c.boss) && live() && b.vars.ball === ball;
  for (let k = 0; k < 20; k++) later(1 + k, () => { if (!on()) return; if (k % 4 === 0) sound(c.dim, fwd(o, d, 1.2 * k), "dig.stone", 0.7, 1.2, 28); for (const p of combatants(c.dim, o, 28)) { if (hit.has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z, a = x * d.x + z * d.z; if (a > 1.2 * k - 0.8 && a < 1.2 * k + 2.2 && Math.abs(x * d.z - z * d.x) < 1.6 && Math.abs(p.location.y - o.y) < 3.4) { hit.add(p.id); ball.p = { ...p.location }; ball.hit = now(); strike(c, b, p, pct, { tell: "white", strong: true, kb: 1.8, up: 0.5 }); } } });
  later(21, () => { if (!on() || ball.back) return; b.vars.ball = null; const g = ground(c.dim, fwd(o, d, 24)); put(c, "hv_burst_night", g, b.yaw, 0.9); boom(c, g, 1.2, 1); });
}
function returned(c, b) {
  const ball = b.vars.ball; if (!isBall(b) || ball.back || !ball.p || now() - ball.hit > 4) return; ball.back = true; gone(ball.e); const o = ball.p, to = c.boss.location, k = dist2(o, to), yaw = yawOf(toward(o, to)), e = put(c, "hv_moon", ground(c.dim, o), yaw, 1); put(c, "hv_burst_night", ground(c.dim, o), yaw, 0.6); chime(c, o, 1.6, 3); sound(c.dim, o, "random.anvil_land", 0.9, 1.6, 40);
  later(Math.max(2, Math.ceil(k / 1.2)), () => { gone(e); b.vars.ball = null; if (!valid(c.boss)) return; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_night", g, yaw, 1.4); sound(c.dim, g, "random.glass", 0.5, 2.8, 56); boom(c, g, 0.7, 2.2); shake(c.dim, g, 0.9, 0.5, 44); fall(c, b, "SHATTER", 23); });      // 받아친 값 22 는 엔진이 더한다
}
const trail = (c, b, cur, ts, pct) => { for (const t of ts) later(t, () => { if (alive(c, b, cur)) print(c, b, c.boss.location, pct); }); };
defineBoss2("db_moon_forest", {
  ...FORM, phaseAnim: { 3: "stamp" }, radius: 1.1, height: 5, rest: [13, 10, 8],
  hints: { LUNAR: "보름달이 굴러옵니다. 받아치면 그에게 되돌아갑니다", U: "발자국이 비치면 걸어서 벗어나고, 달이 오면 받아치세요" },
  moves: {
    ...steps(4.6),
    GORE1: W("뿔 훑기", "gore1", 13, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3.4); }, hits: swing(N, "r", 5.4, 11) }),
    GORE2: W("되훑기", "gore2", 9, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 3.4); }, hits: swing(N, "l", 5.4, 10) }),
    TOSS: W("떠 올리기", "toss", 16, { strong: true, melee: true, link: 6, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.2, 3); }, hits: [{ t: 0, len: 4, follow: true, shape: ["cone", 5.4, 70], dmg: 15, kb: 0.4, up: 1, fx: (c, at, d, b) => { put(c, "hv_crack_night", ground(c.dim, at), b.yaw, 0.7); boom(c, at, 1, 1); swish(c, at, 0.6); } }] }),
    STAMP: W("일어서 구르기", "stamp", 17, { strong: true, melee: true, noTurn: true, link: 6, rec: 24, hits: crater(N, 4.4, 14) }),
    KICK: W("뒷발질", "kick", 8, { noTurn: true, act: 5, link: 5, rec: 16, onAct(c, b, cur) { const o = c.boss.location, d = { x: -cur.dir.x, y: 0, z: -cur.dir.z }; swish(c, o, 0.8); put(c, "hv_crack_night", ground(c.dim, o), b.yaw + 180, 0.5); for (const p of combatants(c.dim, o, 7)) if (inShape(p, ["cone", 5, 90], o, d)) strike(c, b, p, 12, { tell: "white", strong: false, kb: 1.6, up: 0.4 }); } }),
    LEAP: W("달빛 도약", "leap", 18, { strong: true, link: 6, rec: 22, onWu(c, b, cur) { trot(c, c.boss.location); later(9, () => alive(c, b, cur) && print(c, b, c.boss.location, 11)); pounce(c, b, cur, 18, 8, 1.6); }, hits: crater(N, 3.6, 13), onAct(c, b, cur) { if (b.phase > 1) later(3, () => alive(c, b, cur) && [0, 1, 2].forEach((i) => print(c, b, fwd(c.boss.location, dirOf(b.yaw + 120 * i), 3.4), 11))); } }),
    DASH: W("뿔 돌진", "dash", 18, { strong: true, act: 11, link: 6, rec: 24, onWu: (c, b, cur) => { [7, 14].forEach((t) => later(t, () => alive(c, b, cur) && trot(c, c.boss.location, 1.8))); }, onAct(c, b, cur) { swish(c, cur.at, 0.6); glide(c, b, fwd(cur.at, cur.dir, Math.max(8, Math.min(17, gap(c) + 5))), 10, 0, null, () => b.cur === cur); trail(c, b, cur, b.phase > 1 ? [3, 6, 9] : [9], 11); }, hits: [{ t: 0, len: 10, follow: true, shape: ["line", 3.4, 2.2], dmg: 15, kb: 1.5, up: 0.45 }] }),
    PAW: W("돋는 뿔", "paw", 14, { act: 26, link: 5, rec: 18, onAct(c, b, cur) { trot(c, c.boss.location, 2); for (let i = 0; i < b.phase; i++) later(1 + 11 * i, () => { const p = c.target; if (alive(c, b, cur) && p && valid(p)) rise(c, b, "hv_thicket", p.location, 2.1, 12); }); } }),
    LUNAR: W("보름달", "moonshot", 34, { strong: true, armor: true, act: 22, link: 22, rec: 26, onWu(c, b, cur) { chime(c, c.boss.location, 0.5, 2.4); [10, 20, 29].forEach((t, i) => later(t, () => alive(c, b, cur) && chime(c, c.boss.location, 0.8 + 0.3 * i, 1.8))); for (const p of combatants(c.dim, c.boss.location, 24)) hint(c, p, "LUNAR"); }, onAct(c, b, cur) { rollMoon(c, b, () => b.cur === cur, 19); } }),
    SHATTER: lies("제 달에 맞았다", "down", 72),
    REEL: lies("달이 졌다", "down", 60),
    U: { name: "만월", title: true, tip: "발자국에서 벗어나고, 굴러오는 달은 받아치세요", tell: "red", strong: true, armor: true, anim: "roar", wu: 18, lead: 18, act: 146, rec: 14, onWu: (c, b) => { wax(c, b, 4); chime(c, c.boss.location, 0.35, 3); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), o = { tell: "red", kb: 0.8 }; [1, 20, 40, 60].forEach((t) => later(t, () => { const p = c.target; if (!live() || !p || !valid(p)) return; chime(c, c.boss.location, 0.6, 2.4); trot(c, c.boss.location, 2.4); shake(c.dim, c.boss.location, 0.3, 0.3, 36); const a = Math.random() * 6.28; print(c, b, p.location, 15, { live, hit: o }); [0, 2.09, 4.19].forEach((q, i) => later(3 + 3 * i, () => live() && print(c, b, around(p.location, 4.4, a + q), 15, { live, hit: o }))); }));
        [94, 122].forEach((t) => { later(t - 18, () => { if (!live()) return; wax(c, b, 4); chime(c, c.boss.location, 1, 2.4); }); for (let k = t - 14; k < t; k += 2) later(k, () => live() && aim(c, b)); later(t, () => live() && rollMoon(c, b, live, 22)); });
      } },
  },
  combos: {
    1: turns(3, "LUNAR", [{ seq: ["GORE1", "GORE2"], max: 6.5, w: 2.4 }, { seq: ["GORE1", "GORE2", "TOSS"], max: 6.5, w: 2 }, { seq: ["STAMP", "GORE1"], max: 5.5, w: 1.6 }, { seq: ["LEAP"], min: 4, max: 16, w: 2 }, { seq: ["BACK", "DASH"], max: 7, w: 1.6 }, { seq: ["DASH"], min: 6, w: 2.2 }]),
    2: turns(3, "LUNAR", [{ seq: ["GORE1", "GORE2", "TOSS"], max: 6.5, w: 2.4 }, { seq: ["STAMP", "PAW"], max: 5.5, w: 2 }, { seq: ["LEAP", "GORE1", "GORE2"], min: 4, max: 16, w: 2.2 }, { seq: ["BACK", "DASH"], max: 7, w: 1.6 }, { seq: ["PAW", "DASH"], min: 5, w: 2.4 }]),
    3: turns(3, "LUNAR", [{ seq: ["GORE1", "GORE2", "GORE1", "TOSS"], max: 6.5, w: 2.4 }, { seq: ["STAMP", "PAW"], max: 5.5, w: 2 }, { seq: ["LEAP", "LEAP"], min: 4, max: 16, w: 2 }, { seq: ["PAW", "GORE1", "TOSS"], w: 2 }, { seq: ["PAW", "DASH"], min: 5, w: 2.4 }]),
  },
  reactions: talk({ guard: ["TOSS"], behind: ["KICK"], flee: ["DASH"], far: ["LEAP", "GORE1"] }),
  tick(c, b) { sip(c, b, "GORE1", "DASH", 7); if (!isBall(b) && b.cur?.id !== "U" && b.cur?.id !== "SHATTER" && b.cur?.id !== "REEL" && !(b.cur?.id === "LUNAR" && b.mode !== "wu")) wax(c, b, Math.min(4, 1 + (b.vars.turn ?? 0))); },
  onParry(c, b) { returned(c, b); },
  onHurt(c, b) { if (holdUlt(b)) return 0; const id = b.cur?.id; return id === "SHATTER" || id === "REEL" ? 2 : 1; },
  onGroggy(c, b) { b.vars.ball = null; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.ball = null; b.vars.turn = to === 2 ? 2 : 0; chime(c, at, 0.4, 3); if (to === 2) later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_night", g, b.yaw, 1.5); for (let i = 0; i < 4; i++) put(c, "hv_thicket", ground(c.dim, fwd(at, dirOf(90 * i + 45), 4.4)), 90 * i, 0.9); boom(c, g, 0.6, 2); shake(c.dim, g, 0.8, 0.5, 40); }); },
});

// ───────── 망자의 장군 아크론 (db_dead_plain) — 「지나갈 때, 옆구리를 쳐라」 ─────────
// 말 위에서 내려다보고 찌른다: 창이 길다. 말이 일어서면 물러난다
// 〈기마 돌격〉: 창을 겨누고 말이 땅을 두 번 긁는다. 앞에서는 막을 수 없는 창이지만, 비켜서서 지나가는 옆구리나 뒤를 치면 안장에서 끌려 내려온다(자세 45, 4초 무방비, 2배)
//   지나친 뒤 말이 옆으로 미끄러져 서는 동안(1초)도 옆구리다
// 2페이즈(60%): 말이 쓰러지고, 그가 말에서 몸을 뜯어내 제 발로 걷는다. 땅에서 물에 잠긴 창들이 솟는다. 제 발로 달려올 때도 답은 같다 — 다만 달린 길에 창이 솟는다
// 3페이즈(30%): 「전군, 돌격」 — 물에서 일어난 기병대가 네 쪽에서 지나간다. 가운데 두 필 사이가 비어 있다. 다섯 번째는 그 자신이다
const T = "tide", neigh = (c, at, p = 0.5, v = 2) => sound(c.dim, at, "mob.horse.death", p, v, 48), gallop = (c, at, v = 1.4) => { sound(c.dim, at, "mob.horse.gallop", 0.55, v, 40); }, horn = (c, at, p = 0.5, v = 3) => sound(c.dim, at, "horn.call.1", p, v, 64);
const spear = (c, b, at, pct = 14, o = {}) => rise(c, b, "hv_spears", at, 2.1 * (o.size ?? 1), pct, { pitch: 0.9, ...o });
const RUNS = new Set(["RIDE", "RAM"]);
function charge(c, b, cur) {
  const o = { ...cur.at }, far = Math.max(9, Math.min(20, gap(c) + 4.5)), foot = b.phase > 1; swish(c, o, 0.5); neigh(c, o, 0.8, foot ? 0 : 1.4);
  const run = glide(c, b, fwd(o, cur.dir, far), 11, 0, null, () => b.cur === cur);
  for (let t = 1; t <= 11; t += 2) later(t, () => { if (!alive(c, b, cur)) return; gallop(c, c.boss.location, 2); shake(c.dim, c.boss.location, 0.3, 0.12, 28); });
  if (foot) { const L = Math.hypot(run.end.x - o.x, run.end.z - o.z); for (let k = 2; k < L - 3; k += 3.6) later(4 + Math.round(11 * k / L), () => valid(c.boss) && b.mode !== "groggy" && spear(c, b, fwd(o, cur.dir, k), 13, { size: 0.75 })); } else later(1, () => put(c, "hv_crack_tide", ground(c.dim, o), b.yaw, 1.2));
}
function unseat(c, b) { const g = ground(c.dim, c.boss.location); put(c, "hv_burst_tide", g, b.yaw, 1.3); neigh(c, g, 0.7, 2.4); boom(c, g, 0.6, 2.2); sound(c.dim, g, "random.anvil_land", 0.5, 2.4, 48); shake(c.dim, g, 0.9, 0.5, 40); fall(c, b, b.phase > 1 ? "DRAG2" : "DRAG", 45); }
/** 기병 한 줄: 12틱 동안 솟고, 26틱에 26블록을 간다. 가운데가 비어 있다 */
function host(c, b, live, yaw, off) {
  const p = c.target; if (!p || !valid(p)) return; const d = dirOf(yaw), at = ground(c.dim, fwd(fwd(p.location, d, -12), side(d, 1), off)), hit = new Set(); (b.vars.gaps ??= []).push({ at, d }); put(c, "hv_host", at, yaw, 1); neigh(c, at, 0.7, 1.6);
  for (let k = 0; k < 26; k++) later(12 + k, () => { if (!live()) return; if (k % 4 === 0) { gallop(c, fwd(at, d, k), 2); shake(c.dim, fwd(at, d, k), 0.3, 0.15, 24); } for (const q of combatants(c.dim, at, 38)) { if (hit.has(q.id)) continue; const x = q.location.x - at.x, z = q.location.z - at.z, a = x * d.x + z * d.z, l = Math.abs(x * d.z - z * d.x); if (a > k - 1 && a < k + 2.6 && l > 1.7 && l < 7.4 && Math.abs(q.location.y - at.y) < 3.4) { hit.add(q.id); strike(c, b, q, 22, { tell: "red", strong: true, kb: 1.5, up: 0.5, from: fwd(q.location, d, -1) }); } } });
}
defineBoss2("db_dead_plain", {
  ...FORM, phaseAnim: { 3: "forest" }, phaseLen: { 2: 72, 3: 30 }, radius: 1.6, height: 5.6, rest: [13, 9, 7],
  hints: { RIDE: "비켜서서, 지나가는 옆구리를 치면 안장에서 끌려 내려옵니다", RAM: "비켜서서, 지나가는 등을 치세요. 달린 길에는 창이 솟습니다", U: "기병대 가운데 두 필 사이가 비어 있습니다" },
  moves: {
    ...steps(5.4),
    LANCE1: W("기창", "lance1", 14, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 4.4); }, hits: stab(T, 7.6, 1.6, 15) }),
    LANCE2: W("되찌르기", "lance2", 10, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 4.4); }, hits: stab(T, 7.6, 1.6, 14) }),
    MOW: W("기창 후리기", "mow", 16, { strong: true, melee: true, link: 6, rec: 24, hits: swing(T, "r", 7, 18) }),
    REAR: W("말발굽", "rear", 18, { strong: true, melee: true, noTurn: true, link: 6, rec: 26, onWu: (c) => neigh(c, c.boss.location, 0.9, 1.4), hits: crater(T, 5, 19) }),
    RIDE: W("기마 돌격", "ride", 24, { strong: true, armor: true, act: 12, link: 22, rec: 26, onWu(c, b, cur) { horn(c, c.boss.location, 0.7, 2); [10, 16].forEach((t) => later(t, () => alive(c, b, cur) && gallop(c, c.boss.location, 2.4))); for (const p of combatants(c.dim, c.boss.location, 24)) hint(c, p, "RIDE"); }, onAct: charge, hits: [{ t: 0, len: 11, follow: true, shape: ["line", 4.2, 2.4], dmg: 23, kb: 1.9, up: 0.6 }] }),
    STAB1: W("창 한 번", "stab1", 13, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.8, 3.8); }, hits: stab(T, 7.4, 1.6, 15) }),
    TRIPLE: W("세 번 찌르기", "triple", 15, { strong: true, melee: true, act: 20, link: 6, rec: 26, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.8); for (const t of [8, 16]) later(t - 5, () => { if (!alive(c, b, cur)) return; aim(c, b); const k = Math.min(3, gap(c) - 3.8); if (k > 0.3) glide(c, b, fwd(c.boss.location, dirOf(b.yaw), k), 5); }); }, hits: [...stab(T, 7.4, 1.3, 13, { strong: false }), ...stab(T, 7.4, 1.3, 13, { t: 8, aim: true, strong: false }), ...deep(T, 9, 1.5, 19, { t: 16, aim: true })] }),
    SWEEP: W("창대로 쓸기", "sweep", 14, { strong: true, melee: true, link: 5, rec: 22, hits: swing(T, "r", 6.4, 17) }),
    FOREST: W("솟는 창", "forest", 16, { strong: true, act: 24, link: 6, rec: 22, onAct(c, b, cur) { const o = c.boss.location, g = gap(c), n = Math.max(2, Math.ceil(g / 3.6)); horn(c, o, 1, 1.2); boom(c, o, 0.8, 1.4); shake(c.dim, o, 0.5, 0.3, 32); for (let i = 1; i <= Math.min(5, n + 1); i++) later(3 * i, () => alive(c, b, cur) && spear(c, b, fwd(o, cur.dir, 3.6 * i), 15)); later(20, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; spear(c, b, p.location, 15); if (b.phase > 2) for (const s of [-1, 1]) spear(c, b, fwd(p.location, side(cur.dir, s), 4), 15); }); } }),
    RAM: W("제 발로 돌격", "ram", 20, { strong: true, armor: true, act: 12, link: 20, rec: 26, onWu(c, b) { horn(c, c.boss.location, 0.8, 2); for (const p of combatants(c.dim, c.boss.location, 24)) hint(c, p, "RAM"); }, onAct: charge, hits: [{ t: 0, len: 11, follow: true, shape: ["line", 3.8, 2.2], dmg: 22, kb: 1.8, up: 0.5 }] }),
    DRAG: lies("안장에서 끌려 내려왔다", "drag", 74),
    DRAG2: lies("붙들려 쓰러졌다", "down", 70),
    REEL: lies("명령이 다했다", "down", 74),
    U: { name: "전군, 돌격", title: true, tip: "가운데 두 필 사이로. 다섯 번째는 장군이다", tell: "red", strong: true, armor: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 122, rec: 14, onWu: (c, b) => { b.vars.gaps = []; horn(c, c.boss.location, 0.5, 4); shake(c.dim, c.boss.location, 0.4, 1.2, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), w = b.yaw + 180 + (Math.random() * 40 - 20); [1, 26, 52, 78].forEach((t, i) => later(t, () => { if (!live()) return; horn(c, c.boss.location, 0.7 + 0.1 * i, 2.6); host(c, b, live, w + [0, 90, 180, 270][i], (Math.random() < 0.5 ? 1 : -1) * (2 + Math.random() * 1.6)); }));
        for (let k = 92; k < 104; k += 2) later(k, () => live() && aim(c, b)); later(109, () => { if (!live()) return; const d = dirOf(b.yaw), hit = new Set(); swish(c, c.boss.location, 0.4); neigh(c, c.boss.location, 0.5, 2); glide(c, b, fwd(c.boss.location, d, Math.max(8, Math.min(22, gap(c) + 5))), 11, 0, null, live); for (let t = 0; t < 11; t++) later(1 + t, () => { if (!live()) return; for (const p of combatants(c.dim, c.boss.location, 8)) if (!hit.has(p.id) && inShape(p, ["line", 3.8, 2.4], c.boss.location, d)) { hit.add(p.id); strike(c, b, p, 28, { tell: "red", strong: true, kb: 2, up: 0.6 }); } }); });
      } },
  },
  combos: {
    1: turns(2, "RIDE", [{ seq: ["LANCE1", "LANCE2"], max: 8.4, w: 2.2 }, { seq: ["LANCE1", "LANCE2", "MOW"], max: 8.4, w: 2.4 }, { seq: ["REAR", "LANCE1"], max: 6.4, w: 2 }, { seq: ["MOW", "REAR"], max: 7.4, w: 1.6 }, { seq: ["NEAR", "LANCE1", "MOW"], min: 7, w: 2.4 }, { seq: ["SIDE", "LANCE1", "LANCE2"], min: 5, w: 1.4 }]),
    2: turns(2, "RAM", [{ seq: ["TRIPLE"], max: 8, w: 2.2 }, { seq: ["STAB1", "SWEEP", "TRIPLE"], max: 8, w: 2.4 }, { seq: ["SWEEP", "FOREST"], max: 7, w: 2 }, { seq: ["FOREST", "STAB1"], min: 5, w: 2.6 }, { seq: ["NEAR", "TRIPLE"], min: 7, w: 2 }]),
    3: turns(2, "RAM", [{ seq: ["TRIPLE", "SWEEP"], max: 8, w: 2.4 }, { seq: ["STAB1", "STAB1", "SWEEP", "FOREST"], max: 8, w: 2.4 }, { seq: ["SWEEP", "FOREST", "STAB1"], max: 7, w: 2 }, { seq: ["FOREST", "NEAR", "TRIPLE"], min: 5, w: 2.6 }, { seq: ["NEAR", "STAB1", "TRIPLE"], min: 7, w: 2 }]),
  },
  reactions: { guard: { after: 34, cd: 200, seq: (c, b) => (b.phase === 1 ? ["REAR"] : ["SWEEP"]) }, behind: { after: 24, cd: 90, seq: (c, b) => (b.phase === 1 ? ["REAR"] : ["SWEEP"]) }, flee: { after: 20, cd: 140, seq: (c, b) => (b.phase === 1 ? ["RIDE"] : ["FOREST"]) }, far: { after: 90, cd: 200, seq: (c, b) => (b.phase === 1 ? ["NEAR", "LANCE1"] : ["NEAR", "STAB1"]) } },
  tick(c, b) { sip(c, b, b.phase === 1 ? "LANCE1" : "STAB1", b.phase === 1 ? "RIDE" : "FOREST", 7); },
  onHurt(c, b, by, dmg, lvl) { if (holdUlt(b)) return 0; const cur = b.cur, id = cur?.id; if (RUNS.has(id) && (b.mode === "act" || b.mode === "rec") && cur.dir && flank(c, cur, by)) { unseat(c, b); return 1; } return id === "DRAG" || id === "DRAG2" || id === "REEL" ? 2 : 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.turn = to === 2 ? 1 : 0; if (to !== 2) { horn(c, at, 0.5, 3); return; } neigh(c, at, 0.4, 3); [8, 14, 21].forEach((t) => later(t, () => sound(c.dim, at, "dig.wood", 0.5, 2, 40))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_steed", g, b.yaw, 1.28); put(c, "hv_burst_tide", g, b.yaw, 1.6); sound(c.dim, g, "random.break", 0.4, 2.6, 48); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); },
});

// ───────── 궁기 (qiongqi) — 「앉아서 너를 보거든, 등을 돌려라. 그것은 정직한 자만 문다」 ─────────
// 앞발은 문짝만 하고 멀리 온다. 고슴도치 털이 다섯 갈래로 날아온다: 갈래 사이에 선다. 날개를 치면 땅이 밀려온다: 옆으로 비킨다
// 〈노려보기〉: 앉아서 이쪽을 본다. 심장 소리가 빨라지다 눈이 커지는 순간, 마주 보고 있으면 물린다(큰 피해). 등을 돌리고 있으면 제 편인 줄 알고 드러누워 배를 보인다(자세 45, 4초 무방비, 2.2배)
// 2페이즈(60%): 붉은 털이 더 선다. 하늘로 쏜 털이 세 번 떨어진다
// 3페이즈(30%): 「천 개의 바늘」 — 세 번 하늘로 턴다. 걸어서 피한다. 그리고 앉아서 본다: 이때도 등을 돌리면 드러눕는다
const Q = "thorn", growl = (c, p = 0.5, v = 2) => sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 56), purr = (c, p = 0.4, v = 2) => sound(c.dim, c.boss.location, "mob.cat.purr", p, v, 48), beat = (c, at, p = 0.6, v = 2) => sound(c.dim, at, "mob.warden.heartbeat", p, v, 48);
/** 이쪽을 보고 있나 (앞쪽 95도 안) */
const faces = (c, p) => { try { let y; try { const v = p.getViewDirection(); y = yawOf({ x: v.x, y: 0, z: v.z }); } catch { y = p.getRotation().y; } return Math.abs(angDiff(yawOf(toward(p.location, c.boss.location)), y)) < 95; } catch { return true; } };
const needles = (c, b, at, live, pct, o = {}) => rise(c, b, "hv_needlefall", at, 2.5, pct, { wait: 18, pitch: 1.3, live, ...o });
/** 앉아서 보다가 at 틱에 마음을 정한다 */
function stare(c, b, cur, t0, n) {
  const live = () => alive(c, b, cur); [0, 12, 22, 29, 34].forEach((t) => t < n && later(Math.max(1, t0 + t), () => { if (!live()) return; beat(c, c.boss.location, 0.6 + t / 60, 2.4); for (const p of combatants(c.dim, c.boss.location, 26)) hint(c, p, "STARE"); }));
  for (let k = 2; k < n; k += 2) later(t0 + k, () => live() && aim(c, b));
  later(t0 + n, () => { if (!live()) return; const p = c.target; if (p && valid(p) && dist2(p.location, c.boss.location) < 30 && !faces(c, p)) { purr(c, 0.4, 3); try { p.onScreenDisplay.setActionBar("§6제 편인 줄 안다. 배를 보인다"); } catch {} fall(c, b, "DUPED", 45); return; } growl(c, 0.6, 3); fall(c, b, "BITE"); });
}
defineBoss2("qiongqi", {
  ...FORM, phaseAnim: { 3: "volley" }, radius: 2.4, height: 5.6, rest: [14, 11, 9],
  hints: { STARE: "눈을 마주치지 마세요. 등을 돌리면 제 편인 줄 압니다", VOLLEY: "털은 다섯 갈래로 날아옵니다. 갈래 사이에 서세요", U: "떨어지는 털은 걸어서 피하고, 앉아서 보거든 등을 돌리세요" },
  moves: {
    ...steps(5.6),
    CLAW1: W("앞발", "claw1", 13, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 3.4, 4.4); }, hits: swing(Q, "r", 6.8, 16) }),
    CLAW2: W("반대 앞발", "claw2", 9, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 3, 4.4); }, hits: swing(Q, "l", 6.8, 15) }),
    MAUL: W("일어서 덮기", "maul", 18, { strong: true, melee: true, link: 6, rec: 26, onWu: (c) => growl(c, 0.8, 1.2), onAct(c, b, cur) { lunge(c, b, cur, 3, 3.6, 3); }, hits: [...crater(Q, 5.4, 21), { t: 1, len: 2, shape: ["line", 9, 3], dmg: 19, kb: 1.2, up: 0.5, fx: (c, at, d, b) => put(c, "hv_crack_thorn", ground(c.dim, at), b.yaw, 1.3) }] }),
    POUNCE: W("덮치기", "pounce", 22, { strong: true, link: 6, rec: 26, onWu(c, b, cur) { growl(c, 1, 1); pounce(c, b, cur, 22, 7, 3); }, hits: crater(Q, 5, 20) }),
    VOLLEY: W("가시 털", "volley", 18, { strong: true, act: 10, link: 6, rec: 24, onWu(c, b, cur) { for (let t = 4; t < 17; t += 4) later(t, () => alive(c, b, cur) && sound(c.dim, c.boss.location, "random.bow", 0.5 + t / 40, 1.2, 32)); for (const p of combatants(c.dim, c.boss.location, 20)) hint(c, p, "VOLLEY"); }, onAct(c, b, cur) { const o = { ...cur.at }; put(c, "hv_needles", ground(c.dim, o), b.yaw, 1); swish(c, o, 1.2); for (let i = 0; i < 5; i++) shoot(c, b, () => valid(c.boss), o, dirOf(b.yaw - 36 + 18 * i), 17, 3, 0.9, 18, { strong: true, kb: 0.8 }); } }),
    GUST: W("날갯짓", "gust", 18, { strong: true, act: 14, link: 6, rec: 22, onAct(c, b, cur) { const o = { ...cur.at }; put(c, "hv_gust", ground(c.dim, o), b.yaw, 1); swish(c, o, 0.3); sound(c.dim, o, "mob.enderdragon.flap", 0.5, 3, 48); shoot(c, b, () => valid(c.boss), o, cur.dir, 15, 1.25, 5, 16, { strong: true, kb: 2.8, up: 0.55, from: o }); } }),
    TAIL: W("꼬리 휘돌리기", "tail", 13, { noTurn: true, strong: true, act: 7, link: 5, rec: 20, hits: spin(Q, 7, 17) }),
    RAIN: W("하늘로 쏜 털", "volley", 18, { act: 26, link: 6, rec: 20, onAct(c, b, cur) { swish(c, c.boss.location, 1.4); sound(c.dim, c.boss.location, "random.bow", 0.5, 2.4, 44); for (let i = 0; i < 3; i++) later(1 + 9 * i, () => { const p = c.target; if (alive(c, b, cur) && p && valid(p)) needles(c, b, p.location, () => valid(c.boss), 17); }); } }),
    STARE: { name: "노려보기", tell: "green", strong: true, armor: true, anim: "stare", wu: 10, lead: 10, act: 41, link: 4, rec: 10, onWu: (c) => purr(c, 0.6, 1.4), onAct(c, b, cur) { stare(c, b, cur, 0, 38); } },
    BITE: W("정직한 자를 문다", "bite", 9, { tell: "red", strong: true, link: 6, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 12, 3, 3); }, hits: [{ t: 1, len: 4, follow: true, shape: ["line", 6.4, 3], dmg: 30, kb: 1.6, up: 0.6, fx: (c, at, d, b) => { put(c, "hv_bite", ground(c.dim, fwd(at, d, 3)), b.yaw, 1.6); boom(c, at, 0.8, 1.8); shake(c.dim, at, 0.6, 0.4, 32); } }] }),
    DUPED: lies("배를 보인다", "duped", 74, { onWu: (c, b, cur) => { [14, 34, 54].forEach((t) => later(t, () => alive(c, b, cur) && purr(c, 0.5, 2.4))); } }),
    REEL: lies("털이 다 빠졌다", "down", 74),
    U: { name: "천 개의 바늘", title: true, tip: "걸어서 피하고, 앉아서 보거든 등을 돌리세요", tell: "red", strong: true, armor: true, anim: "roar", wu: 20, lead: 20, act: 122, rec: 14, onWu: (c) => { growl(c, 0.4, 3); shake(c.dim, c.boss.location, 0.4, 1, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), h = { hit: { tell: "red", kb: 0.8 } }; [1, 28, 56].forEach((t, i) => later(t, () => { const p = c.target; if (!live() || !p || !valid(p)) return; growl(c, 0.7 + 0.1 * i, 2); swish(c, c.boss.location, 1.2); const a = Math.random() * 6.28; needles(c, b, p.location, live, 20, h); [0, 2.09, 4.19].forEach((q, k) => later(4 + 4 * k, () => live() && valid(p) && needles(c, b, around(p.location, 4.6, a + q), live, 20, h))); }));
        stare(c, b, cur, 80, 38);
      } },
  },
  combos: {
    1: turns(3, "STARE", [{ seq: ["CLAW1", "CLAW2"], max: 8.4, w: 2 }, { seq: ["CLAW1", "CLAW2", "MAUL"], max: 8.4, w: 2.2 }, { seq: ["VOLLEY"], min: 5, w: 2.2 }, { seq: ["GUST", "POUNCE"], min: 4, w: 2 }, { seq: ["MAUL"], max: 7.4, w: 1.4 }, { seq: ["NEAR", "CLAW1", "CLAW2"], min: 7, w: 1.6 }]),
    2: turns(3, "STARE", [{ seq: ["CLAW1", "CLAW2", "MAUL"], max: 8.4, w: 2.4 }, { seq: ["CLAW1", "TAIL", "VOLLEY"], max: 8.4, w: 2 }, { seq: ["RAIN", "CLAW1", "CLAW2"], w: 2 }, { seq: ["GUST", "POUNCE", "TAIL"], min: 4, w: 2 }, { seq: ["VOLLEY", "POUNCE"], min: 5, w: 2.2 }]),
    3: turns(3, "STARE", [{ seq: ["CLAW1", "CLAW2", "CLAW1", "MAUL"], max: 8.4, w: 2.4 }, { seq: ["CLAW1", "TAIL", "VOLLEY"], max: 8.4, w: 2 }, { seq: ["RAIN", "POUNCE", "CLAW2"], w: 2.2 }, { seq: ["GUST", "POUNCE", "TAIL"], min: 4, w: 2 }, { seq: ["RAIN", "VOLLEY", "POUNCE"], min: 5, w: 2 }]),
  },
  reactions: talk({ guard: ["MAUL"], behind: ["TAIL"], flee: ["POUNCE"], far: ["GUST", "POUNCE"] }),
  tick(c, b) { sip(c, b, "CLAW2", "POUNCE", 8); },
  onHurt(c, b) { if (holdUlt(b)) return 0; const id = b.cur?.id; return id === "DUPED" ? 2.2 : id === "REEL" ? 2 : 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.turn = to === 2 ? 2 : 0; growl(c, 0.4, 3); if (to === 2) later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_thorn", g, b.yaw, 1.7); for (const a of [0, 120, 240]) put(c, "hv_needles", g, b.yaw + a, 0.8); swish(c, g, 0.3); boom(c, g, 0.5, 2); shake(c.dim, g, 0.9, 0.6, 44); }); },
});
