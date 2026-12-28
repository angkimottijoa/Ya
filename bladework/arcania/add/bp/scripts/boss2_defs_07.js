// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 · 〈강타〉 묶음 둘째 (docs/arcania/boss_redesign.md 1절): 수정 무덤 파수꾼 · 거인왕 요툰
//   치는 틱(wu)은 tools/colossimoves.py 의 WU 와 같아야 한다(tools/sim/boss2_colossi.mjs 가 지킨다). 몸은 tools/colossi.py, 효과는 tools/heavy_fx.py
// ═══════════════════════════════════════════════════════════════════════
import { ground, later, valid, sound, shake, combatants, dist2 } from "./bosses.js";
import { defineBoss2, strike, glide, dirOf, inShape } from "./boss2.js";
import { put, gone, fwd, side, aim, gap, sip, steps, lunge, fromBehind, land, boom, swish, alive, swing, slam, spin, pounce, crater, hurl, stuck, holdUlt, REACT, FORM } from "./boss2_fx.js";

// ───────── 수정 무덤 파수꾼 (db_crystal_tomb) — 「자란 순서대로 깨진다」 ─────────
// 1페이즈: 순서대로 판결한다. 수정이 1, 2, 3 자라면 1, 2, 3 깨진다. 이미 깨진 자리로 들어가면 안전하다
//          관을 열고 들이마실 때는 안이 비어 보인다: 앞에서 치면 자세가 2.5배
// 2페이즈(60%): 제 뚜껑을 떼어 왼손에 든다. 속이 늘 드러나 앞에서 치면 1.5배, 등은 돌이라 0.6배. 뚜껑으로 찍어 누른다
// 3페이즈(30%): 「마지막 판결」 — 다섯이 자라고, 망치 소리마다 하나씩, 끝으로 그 자신이 내려친다
const C = "crystal", chime = (c, at, p = 0.6, v = 1.6) => { sound(c.dim, at, "random.glass", p, v, 40); sound(c.dim, at, "block.bell.hit", p * 0.9, v * 0.5, 40); }, stone = (c, p = 0.5, v = 1.6) => sound(c.dim, c.boss.location, "dig.stone", p, v, 40);
/** 수정 하나: 자리에 자갈이 돋고 10틱 뒤 솟는다. 깨질 때까지 서 있다 */
const sprout = (c, b, at, tell) => { const g = ground(c.dim, at), s = { g, e: put(c, "hv_spire", g, Math.random() * 360, 1) }; sound(c.dim, g, "dig.gravel", 0.8, 1, 20); later(10, () => { if (!valid(c.boss)) return; chime(c, g, 1.2, 0.9); land(c, b, g, 1.5, 7, { tell, strong: false, up: 0.5, kb: 0.5 }); }); return s; };
const shatter = (c, b, s, r, pct, tell) => { gone(s.e); put(c, "hv_shatter", s.g, Math.random() * 360, r / 3.2); chime(c, s.g, 0.7, 1.6); shake(c.dim, s.g, 0.35, 0.25, 20); land(c, b, s.g, r, pct, { tell }); };
defineBoss2("db_crystal_tomb", {
  ...FORM, radius: 1.3, height: 4.6, rest: [20, 15, 12],
  moves: {
    ...steps(3.6),
    S1: { name: "돌망치", tell: "white", melee: true, anim: "strike", wu: 19, lead: 19, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 3.0); }, hits: swing(C, "r", 5.4, 10) },
    S2: { name: "되돌려 치기", tell: "white", melee: true, anim: "strike2", wu: 14, lead: 14, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 1.8, 3.0); }, hits: swing(C, "l", 5.4, 11) },
    SPIN: { name: "휘돌기", tell: "white", anim: "spin", noTurn: true, wu: 14, lead: 14, act: 8, link: 5, rec: 20, hits: spin(C, 5.4, 10) },
    SLAM: { name: "판결", tell: "white", strong: true, anim: "slam", wu: 24, lead: 24, act: 6, link: 14, rec: 32, hits: slam(C, 17, 8.8, 2.6) },
    SLAM2: { name: "미룬 판결", tell: "white", strong: true, feint: true, anim: "slam2", wu: 42, lead: 42, act: 6, link: 14, rec: 36, hits: slam(C, 20, 9.4, 2.8) },
    PUSH: { name: "밀어내기", tell: "red", melee: true, armor: true, anim: "push", wu: 12, lead: 12, act: 4, link: 6, rec: 16, hits: [{ t: 0, len: 3, follow: true, shape: ["cone", 4, 100], dmg: 6, kb: 2, up: 0.3, fx: (c) => stone(c, 0.8) }] },
    RAISE: { name: "세 가지 죄", tell: "white", strong: true, noTurn: true, anim: "raise", wu: 22, lead: 22, act: 42, link: 6, rec: 18,
      onWu(c, b, cur) { const v = b.vars, set = (v.sp = []), w = Math.random() < 0.5 ? 1 : -1; [0, 1, 2].forEach((i) => later(12 + 3 * i, () => { const p = c.target; if (!alive(c, b, cur) || !p || !valid(p)) return; const q = i ? fwd(set[0].g, side(dirOf(b.yaw), i === 1 ? w : -w), 4.4) : p.location; set.push(sprout(c, b, { x: q.x, y: p.location.y, z: q.z }, "white")); })); },
      onAct(c, b) { const set = b.vars.sp ?? []; [20, 30, 40].forEach((t, i) => later(t, () => { if (valid(c.boss) && set[i]) shatter(c, b, set[i], 3.2, 12, "white"); })); } },
    TOMB: { name: "입관", tell: "red", strong: true, noTurn: true, armor: true, anim: "tomb", wu: 26, lead: 26, act: 24, link: 12, rec: 30, onWu(c, b) { aim(c, b); stone(c, 0.4, 2); later(16, () => valid(c.boss) && b.cur?.id === "TOMB" && stone(c, 0.35, 2.4)); },
      onAct(c, b, cur) {                                                      // 20틱을 들이마시고 닫힌다. 걸어서 벗어날 수 있을 만큼만 끈다
        put(c, "hv_draw", ground(c.dim, cur.at), b.yaw, 1); sound(c.dim, cur.at, "mob.enderdragon.flap", 0.4, 2, 40); sound(c.dim, cur.at, "portal.travel", 1.6, 0.25, 32);
        for (let k = 1; k < 19; k += 3) later(k, () => { if (!alive(c, b, cur)) return; const o = c.boss.location; for (const p of combatants(c.dim, o, 9)) if (dist2(p.location, o) > 1.8 && inShape(p, ["cone", 8.6, 80], cur.at, cur.dir)) { const x = o.x - p.location.x, z = o.z - p.location.z, l = Math.hypot(x, z) || 1; try { p.applyKnockback(x / l, z / l, 0.34, 0.03); } catch {} } });
        later(20, () => { if (!alive(c, b, cur)) return; boom(c, cur.at, 1.1, 1); stone(c, 0.4, 2.6); shake(c.dim, cur.at, 0.6, 0.4, 28); for (const p of combatants(c.dim, cur.at, 6)) if (inShape(p, ["cone", 4, 120], cur.at, cur.dir)) strike(c, b, p, 20, { tell: "red", strong: true, kb: 2, up: 0.4 }); });
      } },
    PRESS: { name: "뚜껑 덮기", tell: "white", strong: true, anim: "press", wu: 22, lead: 22, act: 6, link: 13, rec: 30, hits: [{ t: 0, len: 3, shape: ["line", 5.4, 3.6], dmg: 17, kb: 0.8, up: 0.3, fx: (c, at, d, b) => { put(c, `hv_burst_${C}`, ground(c.dim, fwd(at, d, 3.4)), b.yaw, 0.75); boom(c, fwd(at, d, 3.4), 0.6); shake(c.dim, at, 0.7, 0.4, 32); } }] },
    U: { name: "마지막 판결", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 128, rec: 40, onWu(c) { chime(c, c.boss.location, 0.4, 2.4); },
      onAct(c, b, cur) {                                                      // 자란 순서대로 깨진다. 다 깨진 뒤에는 그에게서 떨어진다
        const set = [], a0 = b.yaw + Math.random() * 72, order = [0, 2, 4, 1, 3], w = Math.random() < 0.5 ? 1 : -1; b.vars.sp = set;
        order.forEach((n, i) => { later(Math.max(1, 4 * i), () => alive(c, b, cur) && set.push(sprout(c, b, fwd(cur.at, dirOf(a0 + 72 * n * w), 5.2), "red"))); later(40 + 14 * i, () => { if (!alive(c, b, cur) || !set[i]) return; sound(c.dim, cur.at, "random.anvil_land", 0.5 + 0.05 * i, 1.8, 48); shatter(c, b, set[i], 4.4, 13, "red"); }); });
        later(108, () => alive(c, b, cur) && chime(c, cur.at, 0.35, 2.6));
        later(120, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, cur.at); put(c, "hv_burst_crystal", g, b.yaw, 1.8); boom(c, g, 0.4, 2.4); chime(c, g, 0.5, 2.6); shake(c.dim, g, 1, 0.8, 48); land(c, b, g, 6.6, 26, { tell: "red", kb: 2.2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["S1", "S2"], max: 6.2, w: 3 }, { seq: ["S1", "SLAM"], max: 6.2, w: 2 }, { seq: ["SLAM2"], max: 7, w: 1.4 }, { seq: ["TOMB"], max: 7.5, w: 1.4 }, { seq: ["RAISE"], w: 2 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.2 }, { seq: ["RAISE", "NEAR", "S1"], min: 6, w: 2 }, { seq: ["NEAR", "S1", "S2"], min: 5, w: 1.6 }],
    2: [{ seq: ["S1", "PRESS"], max: 6.2, w: 3 }, { seq: ["S1", "S2", "SLAM"], max: 6.2, w: 2 }, { seq: ["S1", "SLAM2"], max: 6.2, w: 1.4 }, { seq: ["TOMB", "PRESS"], max: 7.5, w: 1.8 }, { seq: ["PUSH", "RAISE"], max: 4.8, w: 1.8 }, { seq: ["RAISE", "NEAR", "PRESS"], min: 5, w: 2.4 }, { seq: ["NEAR", "S1", "PRESS"], min: 5, w: 1.8 }],
    3: [{ seq: ["S1", "S2", "PRESS"], max: 6.2, w: 3 }, { seq: ["S1", "S2", "S1", "SLAM2"], max: 6.2, w: 2 }, { seq: ["PUSH", "TOMB", "PRESS"], max: 5, w: 2 }, { seq: ["PRESS", "SPIN", "SLAM"], max: 6.2, w: 2 }, { seq: ["RAISE", "NEAR", "S1", "PRESS"], min: 4, w: 2.4 }, { seq: ["BACK", "RAISE", "TOMB"], max: 7, w: 1.6 }, { seq: ["NEAR", "S1", "S2", "SLAM"], min: 5, w: 1.8 }],
  },
  reactions: REACT({ guard: ["PUSH", "RAISE"], flee: ["NEAR", "TOMB"], far: ["RAISE", "NEAR"] }),
  tick(c, b) { sip(c, b, "PUSH", "RAISE", 5); },
  onHurt(c, b, by, damage, lvl) {
    if (holdUlt(b)) return 0;
    const front = !fromBehind(c, b, by), open = b.cur?.id === "TOMB" && (b.mode === "act" || (b.mode === "wu" && b.cur.wuEnd - b.live < 10)) && front;
    if (open && b.vars.lit !== b.cur.n) { b.vars.lit = b.cur.n; chime(c, c.boss.location, 1.5, 1.6); shake(c.dim, c.boss.location, 0.3, 0.3, 20); }
    return (open ? 2.5 : b.phase === 1 ? 1 : front ? 1.5 : 0.6) * (stuck(b) && lvl >= 3 ? 2 : 1);
  },
  onPhase(c, b, to) { for (const s of b.vars.sp ?? []) gone(s.e); const at = { ...c.boss.location }; if (to !== 2) { chime(c, at, 0.4, 2.2); return; } [3, 8, 12, 15, 18].forEach((k) => later(k, () => { sound(c.dim, at, "dig.stone", 0.35, 2.4, 40); shake(c.dim, at, 0.25, 0.1, 16); })); later(32, () => { if (!valid(c.boss)) return; put(c, "hv_burst_crystal", ground(c.dim, at), b.yaw, 1.3); boom(c, at, 0.5, 2); chime(c, at, 0.6, 2.4); shake(c.dim, at, 0.9, 0.8, 48); }); },
  onDeath(c, b) { for (const s of b.vars.sp ?? []) gone(s.e); },
});

// ───────── 거인왕 요툰 (db_giant_valley) — 「그가 던진 바위 뒤에 서라. 눈사태가 갈라진다」 ─────────
// 1페이즈: 맨손. 던진 바위는 땅에 남는다(12초, 세 개까지)
// 2페이즈(60%): 왕관의 가장 높은 봉우리를 뽑아 든다. 길고 느리다. 땅을 퍼 올려 눈사태를 보낸다 — 옆으로 뛰거나, 남은 바위 뒤에 선다(바위는 그 한 번을 막고 부서진다)
// 3페이즈(30%): 「산이 깨어난다」 — 바위 셋이 떨어지고, 비탈 넷이 차례로 무너지고, 마지막에 그가 뛰어내린다
// 등은 산이 덮고 있어 0.6배. 땅에 박혔을 때가 기회다
const J = "frost", growl = (c, p = 0.5, v = 2) => { sound(c.dim, c.boss.location, "mob.ravager.roar", p, v, 56); sound(c.dim, c.boss.location, "mob.enderdragon.growl", p, v * 0.5, 56); }, rumble = (c, at, v = 2) => { sound(c.dim, at, "dig.snow", 0.4, v, 48); sound(c.dim, at, "random.explode", 0.35, v * 0.5, 48); };
/** 남는 바위 */
const leave = (c, b, g) => { const R = (b.vars.rocks ??= []), k = { g, e: put(c, "hv_rock", g, Math.random() * 360, 1) }; R.push(k); while (R.length > 3) gone(R.shift().e); later(228, () => { const i = R.indexOf(k); if (i >= 0) R.splice(i, 1); }); };
const smash = (c, b, k) => { const R = b.vars.rocks ?? [], i = R.indexOf(k); if (i < 0) return; R.splice(i, 1); gone(k.e); put(c, "hv_burst_frost", k.g, Math.random() * 360, 0.6); boom(c, k.g, 1, 1); };
/** 눈사태: at 에서 d 쪽으로 15블록을 18틱에. 폭 6. 바위가 있으면 거기서 갈라져 그 뒤는 비고, 바위는 부서진다 */
function slope(c, b, at, yaw, pct, tell) {
  const d = dirOf(yaw), g = ground(c.dim, at), hit = new Set(), lane = (q) => { const x = q.x - g.x, z = q.z - g.z; return { f: x * d.x + z * d.z, s: x * d.z - z * d.x }; }; put(c, "hv_aval", g, yaw, 1); rumble(c, g, 2.4); shake(c.dim, g, 0.6, 0.9, 40); const shed = [];
  for (let k = 1; k <= 18; k++) later(k, () => {
    if (!valid(c.boss)) return; const far = 1 + 14.2 * k / 18;
    for (const r of [...(b.vars.rocks ?? [])]) { const q = lane(r.g); if (q.f <= far && q.f > 1.2 && Math.abs(q.s) < 3) { shed.push(q); later(7, () => smash(c, b, r)); } }
    for (const p of combatants(c.dim, g, 18)) { if (hit.has(p.id)) continue; const q = lane(p.location); if (q.f > far || q.f < far - 2.6 || Math.abs(q.s) > 3.1 || p.location.y - g.y > 2.6) continue; if (shed.some((r) => q.f > r.f - 0.3 && q.f - r.f < 5 && Math.abs(q.s - r.s) < 1.7)) { hit.add(p.id); sound(c.dim, p.location, "dig.snow", 0.7, 2, 16); continue; } hit.add(p.id); strike(c, b, p, pct, { tell, strong: true, kb: 1.6, up: 0.4, from: { x: p.location.x - d.x, y: g.y, z: p.location.z - d.z } }); }
  });
}
const fist = (h, dmg) => swing(J, h, 4.7, dmg, { kb: 1.1 }), peak = (h, dmg) => swing(J, h, 7.4, dmg, { kb: 1.3 });
defineBoss2("db_giant_valley", {
  ...FORM, radius: 1.5, height: 5.4, rest: [20, 15, 12],
  moves: {
    ...steps(3.6),
    S1: { name: "손등", tell: "white", melee: true, anim: "strike", wu: 20, lead: 20, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.8); }, hits: fist("r", 10) },
    S2: { name: "반대쪽 손등", tell: "white", melee: true, anim: "strike2", wu: 14, lead: 14, act: 6, link: 3, rec: 20, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.8); }, hits: fist("l", 11) },
    B1: { name: "봉우리 휘두르기", tell: "white", strong: true, melee: true, anim: "bstrike", wu: 21, lead: 21, act: 6, link: 4, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 1.6, 4); }, hits: peak("r", 13) },
    B2: { name: "되돌려 휘두르기", tell: "white", strong: true, melee: true, anim: "bstrike2", wu: 15, lead: 15, act: 6, link: 4, rec: 24, onAct(c, b, cur) { lunge(c, b, cur, 1.6, 4); }, hits: peak("l", 13) },
    SPIN: { name: "발 구르기", tell: "white", strong: true, anim: "stomp", noTurn: true, wu: 20, lead: 20, act: 6, link: 6, rec: 20, hits: crater(J, 5, 12) },
    SLAM: { name: "두 손 내려찍기", tell: "white", strong: true, anim: "slam", wu: 25, lead: 25, act: 6, link: 14, rec: 32, hits: slam(J, 17, 8.8, 3) },
    SLAM2: { name: "뜸 들인 내려찍기", tell: "white", strong: true, feint: true, anim: "slam2", wu: 42, lead: 42, act: 6, link: 14, rec: 36, hits: slam(J, 20, 9.4, 3.2) },
    CLAP: { name: "맞부딪치기", tell: "red", strong: true, melee: true, anim: "clap", wu: 22, lead: 22, act: 5, link: 12, rec: 28, onAct(c, b, cur) { lunge(c, b, cur, 2.4, 2.8, 3); }, hits: [{ t: 0, len: 3, follow: true, shape: ["cone", 5, 80], dmg: 18, kb: 1, up: 0.5, fx: (c, at, d) => { boom(c, fwd(at, d, 3.4), 0.8, 1.8); put(c, "hv_burst_frost", ground(c.dim, fwd(at, d, 3.4)), 0, 0.55); shake(c.dim, at, 0.6, 0.35, 28); } }] },
    THROW: { name: "바위 던지기", tell: "white", strong: true, anim: "throw", wu: 36, lead: 36, act: 16, link: 6, rec: 20, onWu(c, b, cur) { later(9, () => alive(c, b, cur) && stone(c, 0.5, 2)); },
      onAct(c, b) { const p = c.target; if (!p || !valid(p)) return; const to = { ...p.location }; hurl(c, b, "hv_chunk_frost", J, to, 12, 2.8, 15); later(12, () => valid(c.boss) && leave(c, b, ground(c.dim, to))); } },
    LEAP: { name: "거인의 도약", tell: "white", strong: true, anim: "leap", wu: 30, lead: 30, act: 5, link: 14, rec: 30, onWu(c, b, cur) { pounce(c, b, cur, 30, 12, 2.8); }, hits: crater(J, 5.2, 18) },
    AVAL: { name: "눈사태", tell: "white", strong: true, anim: "aval", wu: 30, lead: 30, act: 20, link: 8, rec: 28, onWu(c) { rumble(c, c.boss.location, 1.2); }, onAct(c, b, cur) { slope(c, b, fwd(cur.at, cur.dir, 1.4), b.yaw, 18, "white"); } },
    U: { name: "산이 깨어난다", title: true, tell: "red", strong: true, noTurn: true, anim: "roar", wu: 20, lead: 20, act: 122, rec: 46,
      onWu(c, b, cur) { growl(c, 0.4, 2.6); const v = b.vars; for (const r of v.rocks ?? []) gone(r.e); v.rocks = []; [-52, 0, 52].forEach((a, i) => later(3 + 5 * i, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, fwd(c.boss.location, dirOf(b.yaw + a), 6.4)); put(c, "hv_burst_frost", g, a, 0.55); boom(c, g, 1, 1); leave(c, b, g); })); },
      onAct(c, b, cur) {
        [10, 34, 58, 82].forEach((t) => { later(t - 6, () => alive(c, b, cur) && aim(c, b)); later(t, () => { if (!alive(c, b, cur)) return; boom(c, cur.at, 0.5, 1.8); slope(c, b, fwd(cur.at, dirOf(b.yaw), 1.4), b.yaw, 14, "red"); }); });
        later(106, () => { if (!alive(c, b, cur)) return; aim(c, b); growl(c, 0.6, 2.2); const k = Math.min(18, gap(c) - 2.8); if (k > 0.4) glide(c, b, { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? cur.at).y }, 11, 3.4); });
        later(118, () => { if (!alive(c, b, cur)) return; const g = ground(c.dim, c.boss.location); put(c, "hv_burst_frost", g, b.yaw, 1.7); boom(c, g, 0.4, 2.4); shake(c.dim, g, 1, 0.8, 48); land(c, b, g, 5.8, 26, { tell: "red", kb: 2, up: 0.6 }); });
      } },
  },
  combos: {
    1: [{ seq: ["S1", "S2"], max: 6, w: 3 }, { seq: ["S1", "S2", "SLAM"], max: 6, w: 2 }, { seq: ["SLAM2"], max: 7, w: 1.4 }, { seq: ["CLAP"], max: 6, w: 1.4 }, { seq: ["SIDE", "S1", "S2"], max: 8, w: 1.2 }, { seq: ["LEAP"], min: 6, max: 18, w: 1.8 }, { seq: ["THROW"], min: 6, w: 2.4 }, { seq: ["NEAR", "S1", "CLAP"], min: 5, w: 1.6 }],
    2: [{ seq: ["B1", "B2"], max: 8, w: 3 }, { seq: ["B1", "SLAM"], max: 7, w: 2 }, { seq: ["SIDE", "SLAM2"], max: 7, w: 1.3 }, { seq: ["BACK", "AVAL"], max: 7, w: 1.6 }, { seq: ["THROW", "AVAL"], min: 6, w: 2.8 }, { seq: ["LEAP", "B2"], min: 6, max: 18, w: 1.8 }, { seq: ["NEAR", "B1", "B2"], min: 6, w: 1.8 }],
    3: [{ seq: ["B1", "B2", "SLAM"], max: 8, w: 3 }, { seq: ["B1", "B2", "B1", "SLAM2"], max: 8, w: 1.8 }, { seq: ["SLAM", "SPIN"], max: 6, w: 1.6 }, { seq: ["SPIN", "BACK", "AVAL"], max: 6, w: 2 }, { seq: ["THROW", "AVAL", "LEAP"], min: 6, w: 2.8 }, { seq: ["LEAP", { m: "LEAP", d: 4 }, "B2"], min: 6, max: 18, w: 1.6 }, { seq: ["NEAR", "B1", "B2", "AVAL"], min: 6, w: 2 }],
  },
  reactions: REACT({ guard: ["CLAP"], flee: ["THROW"], far: ["THROW", "NEAR"] }),
  tick(c, b) { sip(c, b, "S2", "LEAP", 6); },
  onHurt(c, b, by, damage, lvl) { if (holdUlt(b)) return 0; return (fromBehind(c, b, by) ? 0.6 : 1) * (stuck(b) && lvl >= 3 ? 2 : 1); },
  onPhase(c, b, to) { const at = { ...c.boss.location }; if (to !== 2) { growl(c, 0.4, 2.4); return; } for (let k = 12; k < 29; k += 4) later(k, () => sound(c.dim, at, "dig.stone", 0.35 + k / 90, 1.8, 40)); later(30, () => { if (!valid(c.boss)) return; put(c, "hv_burst_frost", ground(c.dim, at), b.yaw, 1.4); boom(c, at, 0.45, 2.2); growl(c, 0.6, 2.4); shake(c.dim, at, 1, 0.9, 56); }); },
  onDeath(c, b) { for (const r of b.vars.rocks ?? []) gone(r.e); },
});
