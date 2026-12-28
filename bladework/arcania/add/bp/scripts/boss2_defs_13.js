// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈방어〉 묶음 첫째 (docs/arcania/boss_redesign.md): 대숲의 왕 흑죽(42) · 흑철 갈기 사자왕(46)
//   치는 틱(wu)은 tools/wardenmoves.py 의 WU 와 같아야 한다(tools/sim/boss2_wardens.mjs 가 지킨다). 몸은 tools/wardens.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, angDiff, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, land, boom, swish, alive, swing, spin, pounce, crater, hurl, fromBehind, holdUlt, FORM } from "./boss2_fx.js";

const W = (name, anim, wu, o) => ({ name, tell: "white", anim, wu, lead: wu, act: 6, link: 4, rec: 20, ...o });
const fall = (c, b, id, cost = 0) => { if (cost) posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 2); if (b.cur) endMove(c, b); else if (b.mode === "idle") b.next = 0; };
const lies = (name, anim, act, o) => ({ name, tell: "none", noTurn: true, strong: true, armor: true, anim, wu: 2, lead: 2, act, link: 4, rec: 10, ...o });
const talk = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: o.behind }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });
/** 연계를 n번 하고 나면 반드시 id: 기다리면 온다는 것을 알 수 있게 */
const turns = (n, id, list) => { const f = (s, k) => Object.assign((c, b) => { b.vars.turn = k ? (b.vars.turn ?? 0) + 1 : 0; return s; }, { list: s }); return [{ seq: f([].concat(id), 0), when: (c, b) => (b.vars.turn ?? 0) >= n, w: 1e5 }, ...list.map((x) => ({ ...x, seq: f(x.seq, 1) }))]; };
/** 곧게 달리는 것(물줄기 · 화살): speed 블록/틱, len 까지. 몸 너비 w */
function shoot(c, b, live, o, d, len, speed, w, pct, opt = {}) {
  const hit = new Set(); for (let k = 0; k * speed < len; k++) later(1 + k, () => { if (!live()) return; for (const p of combatants(c.dim, o, len + 3)) { if (hit.has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z, a = x * d.x + z * d.z, s = Math.abs(x * d.z - z * d.x); if (a > k * speed - 1 && a <= (k + 1) * speed + 0.4 && s <= w / 2 + 0.3 && Math.abs(p.location.y - o.y) < 3.4) { hit.add(p.id); strike(c, b, p, pct, { tell: "white", kb: 0.5, up: 0.12, ...opt }); } } });
}

/** 땅에서 솟는 것: 0.6초 뒤 반지름 r */
function rise(c, b, name, at, r, pct, o = {}) { const g = ground(c.dim, at); put(c, name, g, Math.random() * 360, o.size ?? 1); sound(c.dim, g, "dig.gravel", 0.7, 1.2, 28); later(o.wait ?? 12, () => { if (!valid(c.boss) || (o.live && !o.live())) return; boom(c, g, o.pitch ?? 1.1, 0.9); shake(c.dim, g, 0.35, 0.25, 24); land(c, b, g, r, pct, { up: 0.7, kb: 0.5, ...(o.hit ?? {}) }); }); }
const around = (p, k, a) => ({ x: p.x + k * Math.sin(a), y: p.y, z: p.z + k * Math.cos(a) });
/** 달리는 이의 옆이나 뒤에서 쳤나 */
const flank = (c, cur, by) => Math.abs(angDiff(yawOf(toward(c.boss.location, by.location)), yawOf(cur.dir))) > 55;

// ───────── 대숲의 왕 흑죽 (db_bamboo) — 「대나무는 결대로 쪼개진다. 약하게 두드리지 말고, 세게 한 번」 ─────────
// 느리고 무겁다: 앞발은 문짝만 하고, 일어서면 물러난다
// 〈대숲 방벽〉: 주저앉아 대숲을 머리 위로 당기고 앞에 울타리를 세운다. 약한 타격은 튕기고, 친 사람 발밑에서 죽창이 솟는다. 무거운 한 방(강타 · 연계의 마무리 · 스킬)이면 울타리가 결대로 쪼개지고 뒤로 나자빠진다(자세 45, 3.6초 무방비, 2배). 내버려 두면 울타리째 밀고 나온다
// 2페이즈(60%): 등의 대숲이 쪼개져 전부 창이 된다. 한 그루를 입에 물고 휘두르고, 구른 땅에서 죽창이 솟는다
// 3페이즈(30%): 「대숲 회오리」 — 죽창의 두 줄기가 그를 가운데 두고 돈다. 같은 쪽으로 돌며 걷는다. 도중에 한 번 거꾸로 돈다
const G = "grove", grunt = (c, p = 0.6, v = 1.8) => sound(c.dim, c.boss.location, "mob.ravager.ambient", p, v, 44), roar = (c, p = 0.5, v = 2.4) => sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 56), clack = (c, at, p = 1, v = 1.4) => sound(c.dim, at, "dig.bamboo", p, v, 36);
const sprout = (c, b, at, pct, o = {}) => { clack(c, at, 0.8); rise(c, b, "hv_shoots", at, 2.1, pct, { pitch: 1.2, ...o }); };
/** 한 줄로 솟는 죽창: at 에서 d 로 n번 */
const file = (c, b, live, at, d, n, pct, gapK = 3.4, wait = 3) => { for (let i = 1; i <= n; i++) later(1 + wait * (i - 1), () => live() && sprout(c, b, fwd(at, d, 1.6 + gapK * i), pct)); };
const braced = (b) => b.cur?.id === "BRACE" && b.mode === "act" && !b.vars.split;
const unwall = (b) => { if (b.vars.wall) gone(b.vars.wall); b.vars.wall = null; };
defineBoss2("db_bamboo", {
  ...FORM, downAnim: "split", phaseAnim: { 3: "stomp" }, radius: 2, height: 5, rest: [16, 15, 16],
  hints: { BRACE: "약한 타격은 튕깁니다. 무거운 한 방(연계의 마무리나 스킬)이면 쪼개집니다", U: "죽창 줄기가 도는 쪽으로 같이 도세요. 도중에 거꾸로 돕니다" },
  moves: {
    ...steps(5),
    SWIPE1: W("앞발", "swipe1", 14, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 4); }, hits: swing(G, "r", 6.2, 11) }),
    SWIPE2: W("반대 앞발", "swipe2", 10, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 4); }, hits: swing(G, "l", 6.2, 11) }),
    SLAM: W("일어서 덮기", "slam", 20, { strong: true, melee: true, link: 8, rec: 28, onWu: (c) => roar(c, 0.8, 1.2), onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.4, 3); if (b.phase === 3) for (const a of [-60, 0, 60]) later(4, () => alive(c, b, cur) && file(c, b, () => valid(c.boss), c.boss.location, dirOf(b.yaw + a), 2, 11, 3.6)); }, hits: crater(G, 5.2, 16) }),
    STOMP: W("구르기", "stomp", 16, { strong: true, act: 18, link: 6, rec: 24, onAct(c, b, cur) { const o = { ...c.boss.location }; put(c, "hv_burst_grove", ground(c.dim, fwd(o, cur.dir, 2.4)), b.yaw, 0.7); boom(c, o, 0.8, 1.4); shake(c.dim, o, 0.5, 0.3, 30); land(c, b, ground(c.dim, fwd(o, cur.dir, 1.6)), 3.2, 13); for (const a of b.phase === 1 ? [0] : [-42, 0, 42]) file(c, b, () => valid(c.boss), o, dirOf(b.yaw + a), a ? 3 : 4, 12); } }),
    RUSH: W("들이받기", "rush", 20, { strong: true, act: 13, link: 8, rec: 28, onWu(c, b, cur) { grunt(c, 0.7); [10, 16].forEach((t) => later(t, () => alive(c, b, cur) && sound(c.dim, c.boss.location, "dig.gravel", 0.5, 1.8, 32))); }, onAct(c, b, cur) { swish(c, cur.at, 0.5); glide(c, b, fwd(cur.at, cur.dir, Math.max(7, Math.min(16, gap(c) + 4))), 11, 0, null, () => b.cur === cur); for (let t = 1; t < 11; t += 3) later(t, () => alive(c, b, cur) && (boom(c, c.boss.location, 1.2, 0.8), shake(c.dim, c.boss.location, 0.35, 0.15, 28))); }, hits: [{ t: 0, len: 11, follow: true, shape: ["line", 3.8, 3.2], dmg: 16, kb: 1.7, up: 0.5 }] }),
    TOSS: W("대나무 던지기", "toss", 16, { act: 14, link: 5, rec: 20, onWu: (c, b, cur) => later(10, () => alive(c, b, cur) && clack(c, c.boss.location, 0.6, 2)), onAct(c, b) { const p = c.target; if (p && valid(p)) hurl(c, b, "hv_chunk_grove", G, { ...p.location }, 12, 2.8, 13); } }),
    WHIRL: W("몸 돌려 후리기", "whirl", 14, { noTurn: true, strong: true, act: 7, link: 5, rec: 22, hits: spin(G, 6.2, 13) }),
    POLE: W("통대 휘두르기", "pole", 15, { strong: true, melee: true, link: 6, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 2, 5); }, hits: swing(G, "r", 7.6, 15) }),
    BRACE: { name: "대숲 방벽", tell: "none", noTurn: true, strong: true, armor: true, anim: "brace", wu: 12, lead: 12, act: 62, link: 2, rec: 6, onWu(c, b) { b.vars.split = false; grunt(c, 0.5, 2); for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "BRACE"); },
      onAct(c, b, cur) { const g = ground(c.dim, c.boss.location); b.vars.wall = put(c, "hv_palisade", g, b.yaw, 0.88); clack(c, g, 0.5, 2.4); boom(c, g, 1.2, 1); later(61, () => { if (b.cur !== cur || b.vars.split) return; unwall(b); put(c, "hv_burst_grove", ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 3)), b.yaw, 0.8); b.q = [{ m: "RUSH" }]; }); } },
    SPLIT: lies("결대로 쪼개졌다", "split", 72),
    REEL: lies("대숲이 누웠다", "split", 72),
    U: { name: "대숲 회오리", title: true, tip: "도는 쪽으로 같이 걸으세요. 도중에 거꾸로 돕니다", tell: "red", strong: true, armor: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 126, rec: 14, onWu: (c) => { roar(c, 0.45, 3); shake(c.dim, c.boss.location, 0.4, 1, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), g = ground(c.dim, c.boss.location), way = Math.random() < 0.5 ? 1 : -1, y0 = c.target ? yawOf(toward(g, c.target.location)) - 70 * way : b.yaw; put(c, "hv_burst_grove", g, b.yaw, 1.3); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.5, 48); land(c, b, g, 4.6, 14, { tell: "red", kb: 1.6 });
        b.vars.arms = { g, way, y: y0 };
        for (let i = 0; i < 11; i++) later(8 + 9 * i, () => { if (!live()) return; const a = b.vars.arms; if (i === 6) { a.way = -a.way; roar(c, 0.8, 2.4); } a.y += 21 * a.way; grunt(c, 0.8, 1); for (const q of [0, 180]) { const y = a.y + q, d = dirOf(y); put(c, "hv_arm", g, y, 1); clack(c, fwd(g, d, 5), 0.7 + 0.03 * i, 2); later(7, () => { if (!live()) return; for (const p of combatants(c.dim, g, 20)) if (inShape(p, ["line", 17.4, 2.0], g, d)) strike(c, b, p, 17, { tell: "red", strong: true, kb: 0.6, up: 0.7, from: g }); }); } });
        later(122, () => { if (!live()) return; aim(c, b); const o = ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 2)); put(c, "hv_burst_grove", o, b.yaw, 1.7); boom(c, o, 0.4, 2.6); shake(c.dim, o, 1, 0.8, 56); land(c, b, o, 6, 24, { tell: "red", kb: 2, up: 0.7 }); });
      } },
  },
  combos: {
    1: turns(3, "BRACE", [{ seq: ["SWIPE1", "SWIPE2"], max: 7.4, w: 2.4 }, { seq: ["SWIPE1", "SLAM"], max: 7.4, w: 2 }, { seq: ["STOMP"], min: 3, w: 1.8 }, { seq: ["TOSS", "RUSH"], min: 6, w: 2.4 }, { seq: ["NEAR", "SWIPE1", "SWIPE2"], min: 6.4, w: 2 }, { seq: ["SLAM"], max: 6, w: 1.2 }]),
    2: turns(3, "BRACE", [{ seq: ["SWIPE1", "SWIPE2", "POLE"], max: 7.4, w: 2.4 }, { seq: ["POLE", "SLAM"], max: 7.8, w: 2 }, { seq: ["STOMP", "SWIPE1"], w: 2 }, { seq: ["TOSS", "TOSS", "RUSH"], min: 6, w: 2.2 }, { seq: ["NEAR", "POLE"], min: 6.4, w: 1.8 }, { seq: ["WHIRL", "SLAM"], max: 6, w: 1.4 }]),
    3: turns(3, "BRACE", [{ seq: ["SWIPE1", "SWIPE2", "POLE", "SLAM"], max: 7.4, w: 2.4 }, { seq: ["POLE", "WHIRL"], max: 7.8, w: 2 }, { seq: ["STOMP", "SWIPE1", "SWIPE2"], w: 2 }, { seq: ["TOSS", "RUSH", "SLAM"], min: 5, w: 2.2 }, { seq: ["NEAR", "POLE", "SLAM"], min: 6.4, w: 1.8 }]),
  },
  reactions: talk({ guard: ["SLAM"], behind: ["WHIRL"], flee: ["RUSH"], far: ["TOSS", "RUSH"] }),
  tick(c, b) { sip(c, b, "SWIPE2", "RUSH", 8); if (b.vars.wall && b.cur?.id !== "BRACE") unwall(b); },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "SPLIT" || id === "REEL") return 2; if (!braced(b)) return 1;
    const g = ground(c.dim, c.boss.location), f = ground(c.dim, fwd(g, dirOf(b.yaw), 3.2));
    if (lvl >= 3) { b.vars.split = true; unwall(b); put(c, "hv_burst_grove", f, b.yaw, 1.25); clack(c, f, 0.4, 3); sound(c.dim, f, "random.break", 0.5, 2.8, 48); boom(c, f, 0.8, 2); shake(c.dim, f, 0.9, 0.5, 40); fall(c, b, "SPLIT", 45); return 1; }
    sound(c.dim, f, "random.anvil_land", 1.7, 0.7, 24); clack(c, f, 1.4, 1.8); if (now() - (b.vars.back ?? -99) > 10 && by && valid(by)) { b.vars.back = now(); sprout(c, b, by.location, 10); } return 0;
  },
  onGroggy(c, b) { unwall(b); },
  onDeath(c, b) { unwall(b); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; unwall(b); b.vars.turn = to === 2 ? 2 : 0; roar(c, 0.45, 3); if (to === 2) { [10, 16, 22].forEach((t) => later(t, () => clack(c, at, 0.5 + t / 60, 2.4))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_grove", g, b.yaw, 1.6); for (let i = 0; i < 4; i++) put(c, "hv_shoots", ground(c.dim, fwd(at, dirOf(90 * i + 45), 4.6)), 90 * i, 0.9); sound(c.dim, g, "random.break", 0.4, 2.8, 48); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); } },
});

// ───────── 흑철 갈기 사자왕 (db_spare_lion) — 「갈기를 던진 사이, 맨목을 쳐라」 ─────────
// 갈기가 덮고 있는 동안 앞에서 치면 쇳소리가 나고 덜 들어간다(0.6배). 등 뒤는 비어 있다
// 〈갈기 던지기〉: 갈기를 털어 쇠판 셋을 날린다. 쇠판은 둘레에 부딪혀 튕겨 다닌다. 그동안(6초) 그의 목은 맨목이다(1.5배). 쇠판을 피하며 네 번 치면(무거운 것은 둘로 친다) 부름에 돌아온 갈기가 제 목에 박힌다(자세 45, 3.6초 무방비, 2배). 못 치면 갈기를 도로 쓴다
//   돌아오는 쇠판은 지나는 길에 있는 사람을 친다: 그와 쇠판 사이에 서지 말 것
// 2페이즈(60%): 갈기가 펼쳐진다. 쇠판이 넷이 되고, 갈기를 앞세워 들이받고, 앞으로 고함을 친다
// 3페이즈(30%): 「왕의 갈기」 — 여덟 갈래로 세 번 던졌다 거둔다. 갈래 사이에 서 있는다. 던질 때마다 갈래가 반씩 틀어진다: 방금 쇠판이 지나간 길이 다음의 빈자리다
const I = "mail", snarl = (c, p = 0.7, v = 2) => sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 56), ring = (c, at, p = 1, v = 1.2) => sound(c.dim, at, "random.anvil_land", p, v, 36), RANGE = 10.5, NECK = 4;
const wear = (c, b, on) => { b.vars.off = !on; try { c.boss.setProperty("rpg:mane", on ? 1 : 0); } catch {} };
const sweepUp = (b) => { for (const d of b.vars.discs ?? []) gone(d.e); b.vars.discs = null; };
/** 던진 갈기를 말없이 거둔다 (자세가 무너지거나 페이즈가 바뀔 때) */
const putBack = (c, b) => { if (!b.vars.off) return; sweepUp(b); b.vars.neck = 0; wear(c, b, true); };
const cutBy = (c, b, d, pct, o = {}) => { for (const p of combatants(c.dim, d.p, 3)) { if (dist2(p.location, d.p) > 1.35 || Math.abs(p.location.y - d.p.y) > 2.4 || now() - (d.hit.get(p.id) ?? -99) < 20) continue; d.hit.set(p.id, now()); strike(c, b, p, pct, { tell: "white", strong: false, kb: 0.6, up: 0.2, from: d.p, ...o }); } };
function loose(c, b) {
  const o = ground(c.dim, c.boss.location), n = b.phase === 1 ? 3 : 4, discs = (b.vars.discs = []); wear(c, b, false); b.vars.neck = 0; b.vars.offTo = now() + 120; swish(c, o, 0.6); ring(c, o, 0.7, 2);
  for (let i = 0; i < n; i++) { const d = dirOf(b.yaw + (i - (n - 1) / 2) * 44), p = fwd(o, d, 2.4); discs.push({ p, d, e: put(c, "hv_disc", p, 0, 1), hit: new Map() }); }
  const run = () => {
    if (!valid(c.boss) || b.vars.discs !== discs) return; if (b.vars.home) return;
    for (const d of discs) {
      let q = fwd(d.p, d.d, 0.46); if (dist2(q, o) > RANGE) { const t = c.target && valid(c.target) ? c.target.location : o, y = yawOf(toward(d.p, t)) + (Math.random() * 50 - 25); d.d = dirOf(y); q = fwd(d.p, d.d, 0.46); ring(c, d.p, 1.5, 0.8); }
      d.p = { ...q, y: o.y }; try { d.e?.teleport(d.p); } catch {} cutBy(c, b, d, 10);
    }
    later(1, run);
  };
  later(1, run);
}
/** 부름: 11틱에 걸쳐 목으로 돌아온다 */
function home(c, b, cur) {
  const discs = b.vars.discs ?? []; b.vars.home = true; for (const d of discs) d.from = { ...d.p }, d.hit.clear();
  for (let k = 1; k <= 11; k++) later(k, () => { if (!valid(c.boss) || b.vars.discs !== discs) return; const to = c.boss.location, u = k / 11, w = u * u; for (const d of discs) { d.p = { x: d.from.x + (to.x - d.from.x) * w, y: d.from.y, z: d.from.z + (to.z - d.from.z) * w }; try { d.e?.teleport(d.p); } catch {} cutBy(c, b, d, 12); } });
  later(12, () => { b.vars.home = false; if (!valid(c.boss)) return; const had = b.vars.neck ?? 0, g = ground(c.dim, c.boss.location); sweepUp(b); wear(c, b, true); b.vars.neck = 0; if (b.cur !== cur) return;
    if (had >= NECK) { put(c, "hv_burst_mail", g, b.yaw, 1.3); ring(c, g, 0.5, 2.6); sound(c.dim, g, "mob.ravager.stun", 0.7, 2.4, 48); boom(c, g, 0.7, 2); shake(c.dim, g, 0.9, 0.5, 40); fall(c, b, "STUCK", 45); } else { ring(c, g, 0.8, 2); shake(c.dim, g, 0.4, 0.3, 28); } });
}
defineBoss2("db_spare_lion", {
  ...FORM, downAnim: "down", phaseAnim: { 3: "call" }, radius: 1.9, height: 4.4, rest: [16, 15, 16],
  hints: { THROW: "갈기가 날아간 사이 목이 비었습니다. 네 번 치면, 돌아온 갈기가 제 목에 박힙니다", CALL: "돌아오는 쇠판과 그 사이에 서지 마세요", U: "정면에서 비켜 갈래 사이에 서세요. 다 돌아오면, 방금 쇠판이 지나간 길로 옮기세요" },
  moves: {
    ...steps(4.8),
    CLAW1: W("철갑 앞발", "claw1", 12, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 3, 3.8); }, hits: swing(I, "r", 5.8, 11) }),
    CLAW2: W("반대 앞발", "claw2", 9, { melee: true, link: 2, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.8); }, hits: swing(I, "l", 5.8, 11) }),
    MAUL: W("일어서 덮기", "maul", 17, { strong: true, melee: true, link: 6, rec: 24, onWu: (c) => snarl(c, 1, 1), onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.2, 3); }, hits: crater(I, 4.6, 16) }),
    POUNCE: W("왕의 도약", "pounce", 20, { strong: true, link: 6, rec: 24, onWu(c, b, cur) { snarl(c, 1.1, 1); pounce(c, b, cur, 20, 8, 2.4); }, hits: crater(I, 4.4, 15) }),
    RUSH: W("갈기 돌진", "rush", 18, { strong: true, act: 12, link: 6, rec: 26, onWu: (c) => ring(c, c.boss.location, 0.9, 1.4), onAct(c, b, cur) { swish(c, cur.at, 0.6); glide(c, b, fwd(cur.at, cur.dir, Math.max(7, Math.min(17, gap(c) + 4))), 10, 0, null, () => b.cur === cur); for (let t = 1; t < 10; t += 3) later(t, () => alive(c, b, cur) && shake(c.dim, c.boss.location, 0.3, 0.15, 28)); }, hits: [{ t: 0, len: 10, follow: true, shape: ["line", 3.6, 2.8], dmg: 16, kb: 1.7, up: 0.5 }] }),
    TAIL: W("꼬리 휘돌리기", "tail", 12, { noTurn: true, strong: true, act: 7, link: 5, rec: 18, hits: spin(I, 5.6, 12) }),
    BELLOW: W("고함", "bellow", 22, { strong: true, act: 14, link: 6, rec: 22, onAct(c, b, cur) { const o = { ...cur.at }; snarl(c, 0.6, 3); put(c, "hv_bellow", ground(c.dim, o), b.yaw, 0.95); shake(c.dim, o, 0.6, 0.5, 36); const hit = new Set(); for (let k = 0; k < 11; k++) later(1 + k, () => { if (!valid(c.boss)) return; for (const p of combatants(c.dim, o, 16)) { if (hit.has(p.id) || !inShape(p, ["cone", 1.6 + 1.2 * k, 54], o, cur.dir)) continue; hit.add(p.id); strike(c, b, p, 13, { tell: "white", strong: true, kb: 2.6, up: 0.4, from: o }); } }); } }),
    THROW: W("갈기 던지기", "throw", 20, { strong: true, armor: true, act: 10, link: 4, rec: 20, onWu(c, b, cur) { [6, 11, 15].forEach((t, i) => later(t, () => alive(c, b, cur) && ring(c, c.boss.location, 1.1 + 0.2 * i, 1))); for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "THROW"); }, onAct: (c, b) => loose(c, b) }),
    CALL: { name: "부름", tell: "white", noTurn: true, strong: true, armor: true, anim: "call", wu: 18, lead: 18, act: 14, link: 6, rec: 22, onWu(c, b) { for (const p of combatants(c.dim, c.boss.location, 22)) hint(c, p, "CALL"); }, onAct(c, b, cur) { snarl(c, 0.6, 3); if (b.vars.off) home(c, b, cur); } },
    STUCK: lies("제 갈기에 찔렸다", "down", 72),
    REEL: lies("갈기가 내려앉았다", "down", 72),
    U: { name: "왕의 갈기", title: true, tip: "갈래 사이에 서고, 다 돌아오면 방금 지나간 길로 옮기세요", tell: "red", strong: true, armor: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 112, rec: 14, onWu: (c, b) => { putBack(c, b); snarl(c, 0.45, 3); shake(c.dim, c.boss.location, 0.4, 1, 48); }, onRec(c, b) { wear(c, b, true); b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), g = ground(c.dim, c.boss.location); b.vars.wheel = [];
        [1, 38, 76].forEach((t, i) => later(t, () => { if (!live()) return; const y = b.yaw + 22.5 * i; b.vars.wheel.push({ g, y, t: now() }); wear(c, b, false); put(c, "hv_wheel", g, y, 1); swish(c, g, 0.6); ring(c, g, 0.6, 2.4); shake(c.dim, g, 0.5, 0.3, 40);
          for (const [t0, a, z] of [[0, 1.2, 13], [15, 13, 1.2]]) { const hit = new Set(); if (t0) later(t0, () => live() && snarl(c, 0.8, 2)); for (let k = 1; k <= 12; k++) later(t0 + k, () => { if (!live()) return; const u = k / 12, r = a + (z - a) * (t0 ? u * u : 1 - (1 - u) * (1 - u)); for (const p of combatants(c.dim, g, 16)) { if (hit.has(p.id) || Math.abs(dist2(p.location, g) - r) > 1.7 || Math.abs(p.location.y - g.y) > 2.6) continue; const off = Math.abs(angDiff(0, ((yawOf(toward(g, p.location)) - y) % 45 + 67.5) % 45 - 22.5)); if (Math.sin(off * Math.PI / 180) * dist2(p.location, g) > 1.15) continue; hit.add(p.id); strike(c, b, p, 17, { tell: "red", strong: true, kb: 0.7, up: 0.4, from: g }); } }); }
          later(28, () => { if (!live()) return; wear(c, b, true); ring(c, g, 0.9, 1.8); }); }));
      } },
  },
  combos: {
    1: turns(3, "THROW", [{ seq: ["CLAW1", "CLAW2"], max: 7, w: 2.4 }, { seq: ["CLAW1", "CLAW2", "MAUL"], max: 7, w: 2 }, { seq: ["POUNCE", "CLAW2"], min: 5, max: 17, w: 2.2 }, { seq: ["BACK", "RUSH"], max: 6, w: 1.2 }, { seq: ["RUSH"], min: 6, w: 1.8 }, { seq: ["SIDE", "CLAW1", "CLAW2"], min: 4, w: 1.6 }]),
    2: turns(3, "THROW", [{ seq: ["CLAW1", "CLAW2", "MAUL"], max: 7, w: 2.4 }, { seq: ["BELLOW", "POUNCE"], min: 3, w: 2.2 }, { seq: ["POUNCE", "CLAW1", "TAIL"], min: 5, max: 17, w: 2 }, { seq: ["BACK", "RUSH"], max: 6, w: 1.4 }, { seq: ["RUSH", "TAIL"], min: 6, w: 1.8 }]),
    3: turns(3, "THROW", [{ seq: ["CLAW1", "CLAW2", "MAUL"], max: 7, w: 2.4 }, { seq: ["BELLOW", "POUNCE", "CLAW1"], min: 3, w: 2.2 }, { seq: ["POUNCE", "TAIL", "MAUL"], min: 5, max: 17, w: 2 }, { seq: ["BACK", "RUSH", "TAIL"], max: 6, w: 1.4 }, { seq: ["RUSH", "CLAW1", "CLAW2"], min: 6, w: 2 }]),
  },
  reactions: talk({ guard: ["MAUL"], behind: ["TAIL"], flee: ["POUNCE"], far: ["RUSH"] }),
  tick(c, b) {
    sip(c, b, "CLAW2", "POUNCE", 7); const v = b.vars; if (!v.off || b.cur?.id === "U" || b.cur?.id === "CALL") return; b.q = b.q.filter((x) => x.m !== "THROW"); if (b.phase !== v.ph) { v.ph = b.phase; }
    if (b.mode === "idle" && !b.cur && (now() >= v.offTo || (v.neck ?? 0) >= NECK)) { b.q = [{ m: "CALL" }]; b.next = Math.min(b.next, now()); }
  },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0; const id = b.cur?.id, v = b.vars; if (id === "STUCK" || id === "REEL") return 2;
    if (v.off) { const n = (v.neck = (v.neck ?? 0) + (lvl >= 3 ? 2 : 1)); sound(c.dim, c.boss.location, "random.orb", 0.7 + 0.18 * Math.min(n, 5), 1.2, 24); if (n >= NECK) v.offTo = 0; return 1.5; }
    if (fromBehind(c, b, by)) return 1; ring(c, c.boss.location, 1.8, 0.5); return 0.6;
  },
  onGroggy(c, b) { putBack(c, b); b.vars.home = false; },
  onDeath(c, b) { sweepUp(b); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; putBack(c, b); b.vars.home = false; b.vars.turn = to === 2 ? 2 : 0; snarl(c, 0.45, 3); if (to === 2) later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); put(c, "hv_burst_mail", g, b.yaw, 1.6); ring(c, g, 0.5, 2.8); boom(c, g, 0.5, 2.2); shake(c.dim, g, 0.9, 0.6, 44); }); },
});
