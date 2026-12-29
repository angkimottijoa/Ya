// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈관통〉 묶음 첫째 (docs/arcania/boss_redesign.md): 갓파 대왕(45) · 엘프 여왕(46) · 테라코타 거신 병사(68)
//   치는 틱(wu)은 tools/piercemoves.py 의 WU 와 같아야 한다(tools/sim/boss2_pierce.mjs 가 지킨다). 몸은 tools/pierce.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2, toward, yawOf } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape, posture, endMove, angDiff, hint } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, fromBehind, land, boom, swish, alive, swing, pounce, crater, holdUlt, FORM } from "./boss2_fx.js";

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

// ───────── 안개 호수의 갓파 대왕 (db_lake) — 「그가 인사하거든, 너도 고개를 숙여라」 ─────────
// 창은 길고 곧다: 옆으로 비키면 된다. 우산은 가까운 옆을 쓴다
// 〈인사〉: 세 번 싸우고 나면 반드시 멈춰 서서 고개를 숙인다. 그 앞에서 웅크리면(인사하면) 그도 깊이 숙이다가 머리의 물을 다 쏟는다(자세 45, 4초 무방비, 2배)
//   인사하는 이를 치면 화를 낸다. 못 본 척해도 화를 낸다
// 2페이즈(60%): 제 그릇에 금이 가고, 흘러내린 물이 갑옷이 된다(받는 피해 0.7배) → 같은 인사로 쏟아진다. 발밑에서 물기둥이 솟는다
// 3페이즈(30%): 「호수 해일」 — 끊긴 데가 하나 있는 물의 벽이 네 번 온다. 끊긴 데로 지나가라
const M = "mere", splash = (c, at, p = 0.7, v = 1.6) => sound(c.dim, at, "random.splash", p, v, 40), croak = (c, p = 0.5, v = 1.6) => sound(c.dim, c.boss.location, "mob.frog.ambient", p, v, 48);
function spout(c, b, at, live, pct = 12) { const g = ground(c.dim, at); put(c, "hv_geyser", g, Math.random() * 360, 1); splash(c, g, 1.3, 0.8); later(16, () => { if (!live()) return; splash(c, g, 0.5, 2); boom(c, g, 1.2, 0.9); shake(c.dim, g, 0.4, 0.25, 24); land(c, b, g, 2, pct, { up: 0.9, kb: 0.4 }); }); }
/** 끊긴 데가 하나 있는 벽: 0.9초 동안 솟고, 26틱에 24블록을 간다 */
function wall(c, b, live, off) {
  aim(c, b); const o = c.boss.location, d = dirOf(b.yaw), s = side(d, 1), at = ground(c.dim, fwd(fwd(o, d, -4), s, off)), hit = new Set(); (b.vars.gaps ??= []).push({ at, d }); put(c, "hv_wave", at, b.yaw, 1); splash(c, o, 0.4, 2);
  for (let k = 0; k < 26; k++) later(18 + k, () => { if (!live()) return; if (k % 8 === 0) splash(c, fwd(at, d, k), 0.4, 2); const f = 24 * k / 26; for (const p of combatants(c.dim, at, 40)) { if (hit.has(p.id)) continue; const x = p.location.x - at.x, z = p.location.z - at.z, a = x * d.x + z * d.z, l = Math.abs(x * d.z - z * d.x); if (a > f - 0.9 && a < f + 1.5 && l > 1.9 && l < 13.4 && Math.abs(p.location.y - at.y) < 3.5) { hit.add(p.id); strike(c, b, p, 22, { tell: "red", strong: true, kb: 1.3, up: 0.5, from: fwd(p.location, d, -1) }); } } });
}
const bows = (c, b) => combatants(c.dim, c.boss.location, 10).some((p) => { try { return p.isSneaking && Math.abs(angDiff(yawOf(toward(c.boss.location, p.location)), b.yaw)) < 100; } catch { return false; } });
defineBoss2("db_lake", {
  ...FORM, phaseAnim: { 3: "geyser" }, radius: 1.2, height: 4.6, rest: [13, 10, 10],
  hints: { BOW: "인사할 때는 치지 마세요. 앞에서 웅크리면(인사하면) 머리의 물을 쏟습니다", WET: "물갑옷이 막습니다. 인사를 받아 주면 쏟아집니다", U: "물의 벽에 끊긴 데가 하나 있습니다" },
  moves: {
    ...steps(4.4),
    STAB1: W("창 한 번", "stab1", 13, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2, 3.2); }, hits: stab(M, 6.4, 1.5, 10) }),
    STAB2: W("창 또 한 번", "stab2", 8, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2, 3.2); }, hits: stab(M, 6.4, 1.5, 9) }),
    STAB3: W("깊이 찌르기", "stab3", 16, { strong: true, melee: true, link: 6, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 3, 3); }, hits: deep(M, 8, 1.8, 15) }),
    SWEEP: W("우산 쓸기", "sweep", 14, { melee: true, link: 5, hits: swing(M, "l", 5, 12) }),
    JET: W("물줄기 창", "jet", 20, { strong: true, act: 14, link: 6, rec: 22, onWu: (c) => splash(c, c.boss.location, 1.2, 1), onAct(c, b, cur) { const o = { ...cur.at }; put(c, "hv_jet", ground(c.dim, o), b.yaw, 1); splash(c, o, 0.5, 2); boom(c, o, 1.2, 1); shoot(c, b, () => valid(c.boss), o, cur.dir, 14, 3.4, 1.8, 16, { strong: true, kb: 1.6, up: 0.3 }); } }),
    GEYSER: W("물기둥", "geyser", 16, { act: 12, link: 5, rec: 20, onAct(c, b, cur) { const n = b.phase; for (let i = 0; i < n; i++) later(1 + 12 * i, () => { const p = c.target; if (valid(c.boss) && b.mode !== "groggy" && p && valid(p)) spout(c, b, p.location, () => valid(c.boss)); }); } }),
    LEAP: W("뛰어 덮치기", "leap", 20, { strong: true, link: 6, rec: 24, onWu: (c, b, cur) => { croak(c, 0.7); pounce(c, b, cur, 20, 9, 1.4); }, hits: crater(M, 4.2, 15) }),
    BOW: { name: "인사", tell: "green", noTurn: true, strong: true, armor: true, anim: "bow", wu: 14, lead: 14, act: 38, link: 4, rec: 10, onWu(c, b) { b.vars.rude = false; croak(c, 0.5, 2); for (const p of combatants(c.dim, c.boss.location, 12)) hint(c, p, "BOW"); },
      onAct(c, b, cur) { let done = false; for (let t = 1; t < 38; t++) later(t, () => { if (done || !alive(c, b, cur)) return; if (b.vars.rude) { done = true; croak(c, 0.8, 2); aim(c, b); fall(c, b, "RUDE"); } else if (bows(c, b)) { done = true; fall(c, b, "SPILL", 45); } }); later(37, () => { if (!done && alive(c, b, cur)) b.q = [{ m: "JET" }]; }); } },
    RUDE: W("무례하다", "stab2", 8, { tell: "red", strong: true, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 4, 3); }, hits: deep(M, 7, 1.8, 16) }),
    SPILL: lies("물을 쏟았다", "spill", 72, { onWu: (c, b, cur) => { later(8, () => { if (!alive(c, b, cur)) return; const o = c.boss.location; put(c, "hv_spill", ground(c.dim, o), b.yaw, 1.2); splash(c, o, 0.5, 2.4); if (b.phase > 1) put(c, "hv_burst_mere", ground(c.dim, o), b.yaw, 1); }); [22, 40, 58].forEach((t) => later(t, () => alive(c, b, cur) && croak(c, 1.3, 1))); } }),
    REEL: lies("힘이 다했다", "down", 64),
    U: { name: "호수 해일", title: true, tip: "물의 벽에 끊긴 데로 지나가세요", tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 124, rec: 14, onWu: (c, b) => { b.vars.gaps = []; croak(c, 0.35, 2.6); splash(c, c.boss.location, 0.3, 2.4); shake(c.dim, c.boss.location, 0.4, 1.4, 40); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) { const live = () => alive(c, b, cur); let s = Math.random() < 0.5 ? 1 : -1; [4, 34, 64, 94].forEach((h, i) => later(Math.max(1, h - 18), () => { if (!live()) return; wall(c, b, live, s * (2.6 + Math.random() * 2.2)); s = Math.random() < 0.7 ? -s : s; })); } },
  },
  combos: {
    1: turns(3, "BOW", [{ seq: ["STAB1", "STAB2", "STAB3"], max: 7, w: 3 }, { seq: ["STAB1", "SWEEP"], max: 5.5, w: 2 }, { seq: ["JET"], min: 5, w: 2 }, { seq: ["LEAP"], min: 5, max: 16, w: 1.6 }, { seq: ["NEAR", "STAB1", "STAB3"], min: 6, w: 2 }]),
    2: turns(3, "BOW", [{ seq: ["STAB1", "STAB2", "STAB2", "STAB3"], max: 7, w: 3 }, { seq: ["SWEEP", "BACK", "JET"], max: 5.5, w: 2 }, { seq: ["GEYSER", "STAB1", "STAB3"], w: 2.2 }, { seq: ["LEAP", "SWEEP"], min: 5, max: 16, w: 1.8 }, { seq: ["GEYSER", "JET"], min: 5, w: 1.8 }]),
    3: turns(3, "BOW", [{ seq: ["STAB1", "STAB2", "SWEEP", "STAB3"], max: 7, w: 3 }, { seq: ["SWEEP", "BACK", "JET"], max: 5.5, w: 2 }, { seq: ["GEYSER", "STAB1", "STAB3"], w: 2.4 }, { seq: ["LEAP", "STAB1", "SWEEP"], min: 5, max: 16, w: 2 }, { seq: ["GEYSER", "LEAP"], min: 5, w: 1.8 }]),
  },
  reactions: talk({ guard: ["STAB3"], behind: ["SWEEP"], flee: ["JET"], far: ["NEAR", "STAB1", "STAB3"] }),
  tick(c, b) { sip(c, b, "STAB1", "JET", 7); },
  onHurt(c, b, by) { if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "BOW") { if (b.mode === "act") b.vars.rude = true; return 0; } if (id === "SPILL" || id === "REEL") return 2; if (b.phase > 1) { hint(c, by, "WET"); return 0.7; } return 1; },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.turn = to === 2 ? 2 : 0; croak(c, 0.4, 2.4); if (to === 2) later(28, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); sound(c.dim, g, "random.glass", 0.6, 2.2, 48); splash(c, g, 0.4, 2.4); put(c, "hv_burst_mere", g, b.yaw, 1.3); shake(c.dim, g, 0.6, 0.4, 36); }); },
});

// ───────── 엘프 여왕 (elf_queen) — 「시위를 다 당겼을 때 뛰어들어라. 활이 부러진다」 ─────────
// 물러나며 쏜다. 화살은 곧다: 놓는 순간 옆으로. 붙으면 활이 다시 가지가 되어 후려친다
// 〈가득 당김〉: 두 번 싸우고 나면 반드시 귀까지 당긴다(1.9초). 그 사이 두 대(강타 한 번)를 넣으면 시위가 끊기고 활이 부러진다(자세 45, 4초 무방비, 2배). 두면 끝까지 꿰뚫는다
// 2페이즈(60%): 잎이 지고 겨울나무가 된다. 화살이 가리킨 자리에서 뿌리가 솟는다
// 3페이즈(30%): 「마지막 계절」 — 하늘로 네 번 쏘고, 그것들이 떨어진다. 그 뒤 마지막 한 발: 이때도 활은 부러진다
const Q = "root", creak = (c, p = 1, v = 1.4) => sound(c.dim, c.boss.location, "random.bow", p, v, 40), wood = (c, at, p = 0.7, v = 1.6) => sound(c.dim, at, "dig.wood", p, v, 36);
function loose(c, b, at, yaw, big, pct, tell = "white") { const d = dirOf(yaw); put(c, big ? "hv_bolt" : "hv_arrow", ground(c.dim, at), yaw, 1); creak(c, big ? 0.5 : 1.1, big ? 2.4 : 1.6); if (big) { boom(c, at, 0.8, 1.6); shake(c.dim, at, 0.7, 0.4, 40); } shoot(c, b, () => valid(c.boss), { ...at }, d, 24, 3.4, big ? 2 : 1, pct, big ? { tell, strong: true, kb: 1.8, up: 0.45 } : { tell }); }
function sprout(c, b, at, pct = 11) { const g = ground(c.dim, at); put(c, "hv_roots", g, Math.random() * 360, 1); wood(c, g, 0.6, 1.2); later(12, () => { if (!valid(c.boss)) return; wood(c, g, 0.4, 2.2); shake(c.dim, g, 0.35, 0.25, 24); land(c, b, g, 2, pct, { up: 0.6, kb: 0.5 }); }); }
function star(c, b, at, live) { const g = ground(c.dim, at); put(c, "hv_skyfall", g, Math.random() * 360, 1); later(20, () => { if (!live()) return; boom(c, g, 1, 1.2); shake(c.dim, g, 0.4, 0.25, 28); land(c, b, g, 2, 15, { tell: "red", kb: 0.8 }); }); }
const arrow = (pct) => (c, b, cur) => { loose(c, b, cur.at, b.yaw, false, pct); const p = c.target; if (b.phase > 1 && p && valid(p) && gap(c) < 24) { const at = { ...p.location }; later(7, () => valid(c.boss) && sprout(c, b, at)); } };
const snap = (c, b) => { b.vars.cut = 0; const o = c.boss.location; sound(c.dim, o, "random.break", 0.5, 2.4, 48); wood(c, o, 0.4, 2.4); shake(c.dim, o, 0.7, 0.4, 36); put(c, "hv_burst_root", ground(c.dim, o), b.yaw, 0.8); for (const p of combatants(c.dim, o, 32)) try { p.onScreenDisplay.setActionBar("§6활이 부러졌다"); } catch {} fall(c, b, "SNAP", 45); };
defineBoss2("elf_queen", {
  ...FORM, phaseAnim: { 3: "rootshot" }, radius: 0.9, height: 4.8, rest: [13, 9, 7],
  hints: { DRAW: "시위를 가득 당기는 동안 때리면 활이 부러집니다", U: "떨어지는 화살은 걸으면 피합니다. 마지막 한 발 전에 활을 부러뜨리세요" },
  moves: {
    ...steps(7),
    SHOT1: W("한 발", "shot1", 14, { link: 3, act: 5, onAct: arrow(10) }),
    SHOT2: W("또 한 발", "shot2", 9, { link: 3, act: 5, onAct: arrow(9) }),
    FAN: W("세 발", "fan", 16, { link: 5, act: 6, onAct(c, b, cur) { for (const a of [-17, 0, 17]) loose(c, b, cur.at, b.yaw + a, false, 11); } }),
    WHIP: W("가지 후려치기", "whip", 12, { link: 3, melee: true, hits: swing(Q, "l", 5, 12, { kb: 1.4 }) }),
    ROOT: W("뿌리 화살", "rootshot", 16, { act: 26, link: 5, rec: 18, onAct(c, b, cur) { creak(c, 0.7); for (let i = 0; i < 3; i++) later(1 + 9 * i, () => { const p = c.target; if (alive(c, b, cur) && p && valid(p)) sprout(c, b, p.location, 12); }); } }),
    DRAW: W("가득 당김", "draw", 38, { strong: true, armor: true, act: 9, link: 6, rec: 24, onWu(c, b, cur) { b.vars.cut = 0; [8, 18, 28].forEach((t, i) => later(t, () => alive(c, b, cur) && b.mode === "wu" && wood(c, c.boss.location, 0.7 + 0.25 * i, 1.6))); for (const p of combatants(c.dim, c.boss.location, 20)) hint(c, p, "DRAW"); }, onAct(c, b, cur) { loose(c, b, cur.at, b.yaw, true, 22); } }),
    SNAP: lies("활이 부러졌다", "snap", 72),
    REEL: lies("힘이 다했다", "down", 60),
    U: { name: "마지막 계절", title: true, tip: "떨어지는 화살은 걸어서, 마지막 한 발은 활을 부러뜨려서", tell: "red", strong: true, armor: true, anim: "roar", wu: 20, lead: 20, act: 140, rec: 14, onWu: (c, b) => { b.vars.cut = 0; sound(c.dim, c.boss.location, "ambient.weather.rain", 0.5, 1.6, 48); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur); [1, 16, 32, 48].forEach((t, i) => later(t, () => { if (!live()) return; creak(c, 0.8 + 0.1 * i, 2); for (let k = 0; k < 3; k++) later(8 + 5 * k, () => { const p = c.target; if (!live() || !p || !valid(p)) return; const a = Math.random() * 6.28, q = k ? 3 + Math.random() * 2.5 : 0; star(c, b, { x: p.location.x + q * Math.sin(a), y: p.location.y, z: p.location.z + q * Math.cos(a) }, live); }); }));
        [106, 114, 122].forEach((t, i) => later(t, () => live() && wood(c, c.boss.location, 0.7 + 0.25 * i, 2))); for (let t = 98; t < 128; t += 2) later(t, () => live() && aim(c, b)); later(132, () => live() && loose(c, b, c.boss.location, b.yaw, true, 26, "red"));
      } },
  },
  combos: {
    1: turns(2, "DRAW", [{ seq: ["SHOT1", "SHOT2"], min: 4, w: 3 }, { seq: ["SIDE", "SHOT1", "SHOT2"], min: 3, w: 2 }, { seq: ["FAN"], min: 4, w: 1.8 }, { seq: ["WHIP", "BACK", "SHOT1"], max: 4.6, w: 3 }, { seq: ["WHIP", "BACK", "FAN"], max: 4.6, w: 2 }]),
    2: turns(2, "DRAW", [{ seq: ["SHOT1", "SHOT2", "FAN"], min: 4, w: 3 }, { seq: ["ROOT", "FAN"], min: 4, w: 2.2 }, { seq: ["SIDE", "SHOT1", "SHOT2"], min: 3, w: 1.6 }, { seq: ["WHIP", "BACK", "FAN"], max: 4.6, w: 3 }, { seq: ["WHIP", "ROOT"], max: 4.6, w: 2 }]),
    3: turns(2, "DRAW", [{ seq: ["SHOT1", "SHOT2", "SHOT2", "FAN"], min: 4, w: 3 }, { seq: ["ROOT", "SHOT1", "SHOT2"], min: 4, w: 2.4 }, { seq: ["SIDE", "FAN", "SHOT2"], min: 3, w: 1.8 }, { seq: ["WHIP", "BACK", "FAN", "SHOT2"], max: 4.6, w: 3 }, { seq: ["WHIP", "ROOT", "SHOT1"], max: 4.6, w: 2 }]),
  },
  reactions: talk({ guard: ["FAN"], behind: ["WHIP"], flee: ["SHOT1", "SHOT2"], far: ["SHOT1", "SHOT2"] }),
  tick(c, b) { sip(c, b, "WHIP", "SHOT2", 5); },
  onHurt(c, b, by, dmg, lvl) {
    if (holdUlt(b)) return 0; const cur = b.cur, id = cur?.id, back = (id === "DRAW" && b.mode === "wu" && now() - cur.t0 >= 8) || (id === "U" && b.mode === "act" && now() - cur.act0 >= 104 && now() - cur.act0 < 132);
    if (back) { b.vars.cut = (b.vars.cut ?? 0) + (lvl >= 3 ? 2 : 1); wood(c, c.boss.location, 1.2, 1.6); if (b.vars.cut >= 2) { snap(c, b); return 0; } return 1; }
    return id === "SNAP" || id === "REEL" ? 2 : 1;
  },
  onPhase(c, b, to) { const at = { ...c.boss.location }; b.vars.cut = 0; b.vars.turn = 0; if (to === 2) later(28, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); wood(c, g, 0.4, 2.4); put(c, "hv_burst_root", g, b.yaw, 1.3); for (let i = 0; i < 4; i++) put(c, "hv_roots", ground(c.dim, fwd(at, dirOf(90 * i + 45), 4)), 90 * i, 0.9); shake(c.dim, g, 0.7, 0.5, 40); }); },
});

// ───────── 테라코타 거신 병사 (db_x_desert_13) — 「그의 돌진을 그의 병사들에게 돌려주어라」 ─────────
// 〈줄 세우기〉: 창 자루로 땅을 찍으면 흙 병사 다섯이 한 줄로 일어나 아홉 초쯤 서서 세 번 함께 찌른다. 그 뒤 그는 옆으로 돌아 돌진한다
//   줄을 사이에 두고 서 있으면 제 병사들을 들이받고 넘어진다(자세 40, 3초 무방비, 2배)
// 흙 조각들은 서로 붙어 있지 않다. 〈주먹 날리기〉: 왼 주먹이 열여섯 블록을 날아갔다가 같은 길로 돌아온다
// 〈흩어지기〉: 스스로 무너져 흙더미가 되고 불씨 같은 심장만 남는다. 1.5초 안에 심장을 두 대(강타 한 번) 치면 짜 맞추지 못한다(자세 25, 2배). 두면 네 머리 위에서 다시 짜인다
// 2페이즈(60%): 겉흙이 떨어지고 속의 병사들이 드러난다. 찌르기가 세 번 이어지고, 줄이 둘 선다(너의 뒤에도)
// 3페이즈(30%): 「흙의 진법」 — 네 쪽에서 빈자리 하나 있는 줄이 걸어온다. 빈자리에 서라. 마지막에 그가 땅을 찌른다
const T = "fired", clay = (c, at, p = 0.7, v = 1.6) => sound(c.dim, at, "dig.stone", p, v, 40), drum = (c, at, p = 0.5, v = 2) => sound(c.dim, at, "note.bd", p, v, 48);
const clearRanks = (b) => { for (const r of b.vars.ranks ?? []) gone(r.e); b.vars.ranks = []; };
/** 줄 하나: d 쪽을 보고 선다. 30·70·110틱에 앞 2.6블록을 찌른다 */
function rank(c, b, at, yaw) {
  const g = ground(c.dim, at), d = dirOf(yaw), r = { g, d, e: put(c, "hv_rank", g, yaw, 1), till: now() + 172 }, on = () => valid(c.boss) && (b.vars.ranks ?? []).includes(r); (b.vars.ranks ??= []).push(r); clay(c, g, 0.5, 2); later(172, () => { const l = b.vars.ranks ?? [], i = l.indexOf(r); if (i >= 0) l.splice(i, 1); });
  for (const t of [30, 70, 110]) { later(t - 7, () => on() && drum(c, g, 0.9, 1)); later(t, () => { if (!on()) return; swish(c, g, 1.2); for (const p of combatants(c.dim, g, 8)) { const x = p.location.x - g.x, z = p.location.z - g.z, a = x * d.x + z * d.z; if (a > -0.6 && a < 2.7 && Math.abs(x * d.z - z * d.x) < 4.5 && Math.abs(p.location.y - g.y) < 3) strike(c, b, p, 10, { tell: "white", strong: false, kb: 0.8, up: 0.2, from: fwd(p.location, d, -1) }); } }); }
}
/** 줄을 지나쳤나 */
const crosses = (b, p, q) => (b.vars.ranks ?? []).find((r) => { const f = (o) => (o.x - r.g.x) * r.d.x + (o.z - r.g.z) * r.d.z, l = (o) => Math.abs((o.x - r.g.x) * r.d.z - (o.z - r.g.z) * r.d.x); return f(p) * f(q) <= 0 && Math.min(l(p), l(q)) < 5; });
function march(c, b, live, yaw, off) {
  const p = c.target; if (!p || !valid(p)) return; const d = dirOf(yaw), at = ground(c.dim, fwd(fwd(p.location, d, -11), side(d, 1), off)), hit = new Set(); (b.vars.gaps ??= []).push({ at, d }); put(c, "hv_march", at, yaw, 1); clay(c, at, 0.5, 2);
  for (let k = 0; k < 40; k++) later(12 + k, () => { if (!live()) return; const f = 22 * k / 40; if (k % 5 === 0) drum(c, fwd(at, d, f), 0.8, 1.2); for (const q of combatants(c.dim, at, 36)) { if (hit.has(q.id)) continue; const x = q.location.x - at.x, z = q.location.z - at.z, a = x * d.x + z * d.z, l = Math.abs(x * d.z - z * d.x); if (a > f - 0.7 && a < f + 1.7 && l > 1.7 && l < 7.9 && Math.abs(q.location.y - at.y) < 3) { hit.add(q.id); strike(c, b, q, 18, { tell: "red", strong: true, kb: 1, up: 0.35, from: fwd(q.location, d, -1) }); } } });
}
defineBoss2("db_x_desert_13", {
  ...FORM, phaseAnim: { 3: "rank" }, radius: 1.3, height: 5.8, rest: [12, 9, 6],
  hints: { HEART: "흩어져 있는 동안 불타는 심장을 치면, 다시 짜이지 못합니다", RANK: "병사들의 줄을 사이에 두고 서면, 그가 제 병사를 들이받고 넘어집니다", U: "걸어오는 줄에 빈자리가 하나 있습니다" },
  moves: {
    ...steps(5),
    STAB1: W("창 한 번", "stab1", 14, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.8); }, hits: stab(T, 7.4, 1.6, 12) }),
    STAB2: W("창 또 한 번", "stab2", 9, { melee: true, link: 3, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.8); }, hits: stab(T, 7.4, 1.6, 11) }),
    SWEEP: W("창대로 쓸기", "sweep", 15, { strong: true, melee: true, link: 5, rec: 22, hits: swing(T, "r", 6.4, 14) }),
    TRIPLE: W("세 번 찌르기", "triple", 15, { strong: true, melee: true, act: 20, link: 6, rec: 26, onAct(c, b, cur) { lunge(c, b, cur, 2.6, 3.8); for (const t of [8, 16]) later(t - 5, () => { if (!alive(c, b, cur)) return; aim(c, b); const k = Math.min(3, gap(c) - 3.8); if (k > 0.3) glide(c, b, fwd(c.boss.location, dirOf(b.yaw), k), 5); }); }, hits: [...stab(T, 7.4, 1.3, 10, { strong: false }), ...stab(T, 7.4, 1.3, 10, { t: 8, aim: true, strong: false }), ...deep(T, 9, 1.5, 15, { t: 16, aim: true })] }),
    CHARGE: W("돌진", "charge", 20, { strong: true, armor: true, act: 11, link: 6, rec: 24, onWu: (c) => drum(c, c.boss.location, 0.5, 2.4), onAct(c, b, cur) {
      swish(c, cur.at, 0.5); const end = fwd(cur.at, cur.dir, Math.max(8, Math.min(18, gap(c) + 5))); let was = { ...cur.at }; glide(c, b, end, 10, 0, null, () => b.cur === cur);
      for (let t = 1; t <= 10; t++) later(t, () => { if (!alive(c, b, cur)) return; const o = { ...c.boss.location }, r = crosses(b, was, fwd(o, cur.dir, 1.8)); was = o; if (t % 3 === 0) clay(c, o, 0.6, 1.4); if (!r) return; b.vars.ranks = b.vars.ranks.filter((q) => q !== r); gone(r.e); const f = (r.d.x * cur.dir.x + r.d.z * cur.dir.z) >= 0 ? 0 : 180; put(c, "hv_rankfall", r.g, yawOf(r.d) + f, 1); boom(c, r.g, 0.6, 2.2); clay(c, r.g, 0.4, 2.4); shake(c.dim, r.g, 0.9, 0.5, 40); fall(c, b, "TRIP", 40); }); },
      hits: [{ t: 0, len: 10, follow: true, shape: ["line", 3.6, 2.4], dmg: 18, kb: 1.6, up: 0.45 }] }),
    RANK: W("줄 세우기", "rank", 16, { link: 3, rec: 14, noTurn: true, onAct(c, b, cur) { const o = c.boss.location, g = gap(c), k = Math.max(2.6, Math.min(6, g * 0.65)); clearRanks(b); boom(c, o, 0.8, 1.4); drum(c, o, 0.5, 2.4); shake(c.dim, o, 0.5, 0.4, 32); rank(c, b, fwd(o, cur.dir, k), b.yaw); if (b.phase > 1) rank(c, b, fwd(o, cur.dir, g + 4), b.yaw + 180); for (const p of combatants(c.dim, o, 20)) hint(c, p, "RANK"); } }),
    STOMP: W("짓밟기", "stomp", 16, { strong: true, melee: true, noTurn: true, link: 5, rec: 20, hits: crater(T, 4.6, 14) }),
    FIST: W("주먹 날리기", "fist", 14, { strong: true, act: 30, link: 5, rec: 14, noTurn: true, onWu: (c) => clay(c, c.boss.location, 1.1, 1.4), onAct(c, b, cur) {
      const o = { ...c.boss.location }, d = cur.dir, far = 16, out = (t) => 1.6 + (far - 1.6) * (t <= 12 ? 1 - (1 - t / 12) ** 3 : t <= 17 ? 1 : 1 - Math.min(1, (t - 17) / 11) ** 3), struck = [new Set(), new Set()]; swish(c, o, 0.6); boom(c, o, 1.3, 1);
      for (let t = 1; t <= 28; t++) later(t, () => { if (!alive(c, b, cur)) return; const a0 = Math.min(out(t - 1), out(t)) - 0.7, a1 = Math.max(out(t - 1), out(t)) + 0.7, back = t > 14 ? 1 : 0; if (t === 12) { const g = ground(c.dim, fwd(o, d, far)); boom(c, g, 1, 1.2); put(c, "hv_burst_fired", g, b.yaw, 0.7); } if (t === 18) swish(c, fwd(o, d, far), 0.9); if (t === 28) clay(c, o, 0.6, 2);
        for (const p of combatants(c.dim, o, 20)) { if (struck[back].has(p.id)) continue; const x = p.location.x - o.x, z = p.location.z - o.z, a = x * d.x + z * d.z; if (a > a0 && a < a1 && Math.abs(x * d.z - z * d.x) < 1.5 && Math.abs(p.location.y - o.y) < 3.4) { struck[back].add(p.id); strike(c, b, p, back ? 9 : 14, { tell: "white", strong: true, kb: 1.2, up: 0.3, from: fwd(p.location, d, back ? 1 : -1) }); } } }); } }),
    SCATTER: W("흩어지기", "scatter", 16, { tell: "green", strong: true, noTurn: true, act: 52, link: 6, rec: 18, onWu: (c, b) => { b.vars.heart = 0; clay(c, c.boss.location, 0.7, 2); for (const p of combatants(c.dim, c.boss.location, 14)) hint(c, p, "HEART"); }, onAct(c, b, cur) {
      const o = { ...c.boss.location }, g = ground(c.dim, o); clay(c, o, 0.5, 2.4); sound(c.dim, o, "random.break", 0.6, 1.8, 40); put(c, "hv_burst_fired", g, b.yaw, 0.9);
      for (let t = 4; t < 52; t += 4) later(t, () => { if (!alive(c, b, cur) || !b.vars.heart || t > 32) return; if (b.vars.heart >= 2) { put(c, "hv_burst_fired", ground(c.dim, o), b.yaw, 1.2); boom(c, o, 0.8, 1.8); shake(c.dim, o, 0.6, 0.4, 32); fall(c, b, "REEL", 25); } });
      later(32, () => { if (alive(c, b, cur)) { drum(c, o, 0.6, 2); swish(c, o, 0.5); } });
      later(39, () => { if (!alive(c, b, cur)) return; aim(c, b); const k = Math.max(0, Math.min(16, gap(c) - 0.6)), to = fwd(c.boss.location, dirOf(b.yaw), k); b.vars.fallAt = { ...to, y: ground(c.dim, c.target?.location ?? c.boss.location).y }; glide(c, b, b.vars.fallAt, 9, 1.2, null, () => b.cur === cur); });
      later(50, () => { if (!alive(c, b, cur)) return; const q = ground(c.dim, c.boss.location); put(c, "hv_burst_fired", q, b.yaw, 1.4); put(c, "hv_crack_fired", q, b.yaw, 0.9); boom(c, q, 0.6, 2); shake(c.dim, q, 0.8, 0.5, 40); land(c, b, q, 4.4, 17, { tell: "red", kb: 1.4, up: 0.5 }); }); } }),
    TRIP: lies("제 병사에 걸렸다", "down", 68),
    REEL: lies("진이 무너졌다", "down", 72),
    U: { name: "흙의 진법", title: true, tip: "걸어오는 줄의 빈자리에 서세요", tell: "red", strong: true, noTurn: true, armor: true, anim: "roar", wu: 20, lead: 20, act: 128, rec: 14, onWu: (c, b) => { clearRanks(b); b.vars.gaps = []; drum(c, c.boss.location, 0.4, 2.6); }, onRec(c, b) { b.q = [{ m: "REEL" }]; b.until = now() + 2; },
      onAct(c, b, cur) {
        const live = () => alive(c, b, cur), w = b.yaw + 180 + (Math.random() * 40 - 20); [1, 24, 48, 72].forEach((t, i) => later(t, () => { if (!live()) return; const o = c.boss.location; drum(c, o, 0.5, 2.6); shake(c.dim, o, 0.4, 0.3, 40); march(c, b, live, w + [0, 90, 180, 270][i], (Math.random() < 0.5 ? 1 : -1) * (2 + Math.random() * 1.8)); }));
        later(102, () => { if (!live()) return; aim(c, b); swish(c, c.boss.location, 0.5); glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), Math.max(0, Math.min(16, gap(c) - 2.4))), y: ground(c.dim, c.target?.location ?? c.boss.location).y }, 16, 2); });
        later(120, () => { if (!live()) return; const g = ground(c.dim, fwd(c.boss.location, dirOf(b.yaw), 2)); put(c, "hv_burst_fired", g, b.yaw, 1.4); put(c, "hv_crack_fired", ground(c.dim, c.boss.location), b.yaw, 1.3); boom(c, g, 0.5, 2.4); shake(c.dim, g, 1, 0.6, 48); land(c, b, g, 4.2, 26, { tell: "red", kb: 1.6, up: 0.6 }); });
      } },
  },
  combos: {
    1: turns(2, ["RANK", "SIDE", "CHARGE"], [{ seq: ["STAB1", "STAB2", "SWEEP"], max: 8, w: 3 }, { seq: ["STAB1", "STAB2"], max: 8, w: 1.6 }, { seq: ["STOMP", "STAB1"], max: 5.5, w: 1.8 }, { seq: ["CHARGE"], min: 7, w: 1.6 }, { seq: ["FIST"], min: 5, max: 18, w: 2.4 }, { seq: ["SCATTER"], w: 1.6 }, { seq: ["NEAR", "STAB1", "SWEEP"], min: 7, w: 2 }]),
    2: turns(2, ["RANK", "SIDE", "CHARGE"], [{ seq: ["TRIPLE", "SWEEP"], max: 8, w: 3 }, { seq: ["STAB1", "STAB2", "STOMP"], max: 8, w: 2 }, { seq: ["STOMP", "TRIPLE"], max: 5.5, w: 2 }, { seq: ["FIST", "CHARGE"], min: 6, max: 18, w: 2.4 }, { seq: ["SWEEP", "SCATTER"], w: 2 }, { seq: ["NEAR", "TRIPLE"], min: 7, w: 2 }]),
    3: turns(2, ["RANK", "SIDE", "CHARGE"], [{ seq: ["TRIPLE", "SWEEP", "STOMP"], max: 8, w: 3 }, { seq: ["STAB1", "STAB2", "TRIPLE"], max: 8, w: 2.4 }, { seq: ["STOMP", "TRIPLE"], max: 5.5, w: 2 }, { seq: ["CHARGE", "FIST"], min: 6, max: 18, w: 2 }, { seq: ["FIST", "SCATTER"], min: 4, w: 2.4 }, { seq: ["TRIPLE", "SCATTER"], max: 8, w: 1.6 }, { seq: ["NEAR", "TRIPLE", "SWEEP"], min: 7, w: 2 }]),
  },
  reactions: talk({ guard: ["SWEEP"], behind: ["STOMP"], flee: ["CHARGE"], far: ["FIST"] }),
  tick(c, b) { sip(c, b, "STAB1", "CHARGE", 7); },
  onHurt(c, b, by, dmg, lvl) { if (holdUlt(b)) return 0; const id = b.cur?.id; if (id === "SCATTER" && b.mode === "act" && now() - b.cur.act0 < 32) { b.vars.heart = (b.vars.heart ?? 0) + (lvl >= 3 ? 2 : 1); clay(c, c.boss.location, 1.5, 1.4); return 2; } return id === "TRIP" || id === "REEL" ? 2 : 1; },
  onGroggy(c, b) { clearRanks(b); }, onDeath(c, b) { clearRanks(b); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; clearRanks(b); b.vars.turn = 1; if (to !== 2) return; [7, 12, 18, 23].forEach((t) => later(t, () => clay(c, at, 0.8, 1.4))); later(29, () => { if (!valid(c.boss)) return; const g = ground(c.dim, at); clay(c, g, 0.4, 2.6); sound(c.dim, g, "random.break", 0.5, 2.2, 48); put(c, "hv_burst_fired", g, b.yaw, 1.5); shake(c.dim, g, 0.8, 0.5, 40); }); },
});
