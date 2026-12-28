// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 ② (docs/arcania_overhaul.md 4.2): 포자 군주 미코스 (굴바 · 석탄 심장 골렘은 boss2_defs_06.js)
//   수치는 기획서 표 그대로(피해 = 최대 HP %, 시간 = 틱). 4.2 는 교본 깃발(tutorial)을 켜므로 걸기 전 값(예비 − 4, 피해 ÷ 0.7)을 적고,
//   4.3 · 4.4 는 표가 이미 교본 수치라 깃발 없이 표 값과 쉼(18 / 14 / 12)을 그대로 적는다.
//   플레이어 피해는 모두 strike()/hits 로만 (막기 · 받아치기 · 상한이 그대로 걸림). 독 · 불은 맞았을 때 붙는 상태.
// ═══════════════════════════════════════════════════════════════════════
import { FX, FX4, fx, ground, toward, yawOf, rand, dist2, later, valid, sound, shake, combatants, title } from "./bosses.js";
import { defineBoss2, strike, hint, glide, posture, startMove, hpOf, dirOf, angDiff, has } from "./boss2.js";
import { now, shadow, heal, impact, fall } from "./boss2_kit.js";

const T = (pct) => pct / 0.7;                                                     // 교본 보스 표 값 → 엔진 값
const fwd = (at, d, k) => ({ x: at.x + d.x * k, y: at.y, z: at.z + d.z * k });
const frac = (boss) => { const h = hpOf(boss); return h ? h.currentValue / h.effectiveMax : 1; };
const free = (b) => b.mode === "idle" && !b.cur && !b.q.length && !b.pending;      // 쉬는 중이고 할 일이 안 잡혀 있음
const front = (boss, b, by) => Math.abs(angDiff(yawOf(toward(boss.location, by.location)), b.yaw)) <= 80;
const turn = (c, b, deg) => { b.yaw += deg; try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} };
const snap = (c, b, at) => { if (!at) return; b.yaw = yawOf(toward(c.boss.location, at)); try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} };   // 바닥 선을 예비 처음부터 보여 주는 기술: 방향을 먼저 굳힘
const burning = (e) => { try { return !!e.getComponent("minecraft:onfire"); } catch { return false; } };
const ignite = (p, secs) => { try { p.setOnFire(secs, true); } catch {} };
const gone = (e) => { try { if (valid(e)) e.remove(); } catch {} };
const nearest = (c, at, range = 40) => { let best = null, bd = 1e9; for (const p of combatants(c.dim, at, range)) { const d = dist2(p.location, at); if (d < bd) { bd = d; best = p; } } return best; };
/** 바닥 선 표시 (teleLine 과 같은 그림, 판정은 따로) */
function lineMark(c, from, dir, len, width, ticks, color = "white") {
  const g = ground(c.dim, from), yaw = yawOf(dir);
  fx(c.dim, "line", `line_${color}`, g, { size: width, len, dur: ticks, yaw });
  fx(c.dim, "line", `linefill_${color}`, { ...g, y: g.y + 0.02 }, { size: width, len, dur: ticks, mode: 5, yaw });
}
/** 주저앉음(사레 · 과열): 끊기지 않는 긴 예비로 세워 둔다. 그동안의 자세 피해 배수는 각 보스 onHurt 가 돌려줌 */
function stagger(c, b, id, extra = 0) {
  if (b.mode === "groggy" || b.mode === "phase") return false;
  b.q = []; b.fixed = null; startMove(c, b, id, extra);
  return true;
}
/** 서버가 모는 이동기 (앞 · 옆 · 뒤). 연계 첫머리에 붙는 짧은 걸음 */
const mover = (name, ticks, where, o = {}) => ({
  name, tell: "none", chain: true, anim: "idle", wu: 2, act: ticks, link: 2, rec: 10,
  onAct(c, b, cur) { const to = where(c, b, cur); if (to) glide(c, b, to, ticks, 0); try { o.fx?.(c, b, cur); } catch {} },
});
/** 얼려 둔 몹(지뢰 · 바위): 맞았는지는 체력이 줄었는지로 읽고, 줄면 다시 채운다 */
function prop(c, id, pos, name, tags, hide) {
  try {
    const e = c.dim.spawnEntity(id, pos);
    e.addTag("rpg_b2"); for (const t of tags) e.addTag(t);                        // Bladework: b2_strike 없는 접촉 피해는 지워짐 → 아무도 못 침
    if (name) e.nameTag = name;
    e.addEffect("slowness", 20000000, { amplifier: 255, showParticles: false });
    if (hide) e.addEffect("invisibility", 20000000, { amplifier: 0, showParticles: false });
    return { e, hp: hpOf(e)?.currentValue ?? 1 };
  } catch { return { e: null, hp: 1 }; }
}
function wasHit(o) {
  if (!valid(o.e)) return true;
  const h = hpOf(o.e);
  if (h && h.currentValue < o.hp - 0.01) { try { h.setCurrentValue(h.effectiveMax); } catch {} return true; }
  return false;
}

// ───────── 4.2 포자 군주 미코스 (db_shroom_cave) — 교본: 「초록 섬광은 받아치지 마라, 막으면 절반」 + 「끊을 수 있는 기술이 있다」 ─────────
// 버섯 지뢰: S1 이 심은 버섯은 부풀어 남는다(5개 · 45초). 밟거나 치면 터짐(r1.5, 4% + 독 2초)
// 깊은 들숨: 반경 7(2페이즈 8)의 버섯이 빨려 가 얼굴 앞에서 터지면 사레(70틱, 2페이즈 60 · 자세 ×2). 버섯이 없으면 들숨 중 정면 2타로도 사레
const MINE = "rpg:m_shroom", ADDS = ["rpg:m_shroom", "rpg:m_spore_beetle"];
const POISON3 = [["poison", 60, 0]];
function plant(c, b, at) {
  const list = (b.vars.mines ??= []);
  while (list.length >= 5) popMine(c, b, list[0], false, true);
  const pos = ground(c.dim, at), o = { pos, born: now(), ...prop(c, MINE, pos, "§d부푼 버섯", ["b2_mine"]) };
  list.push(o);
  FX.burst(c.dim, pos, "purple", 2.2, 10); sound(c.dim, pos, "dig.grass", 0.7, 1, 24);
  later(940, () => gone(o.e));                                                     // 싸움이 멎어 틱이 안 돌아도 남지 않게
}
function popMine(c, b, o, harm, quiet) {
  const list = b.vars.mines ?? [], i = list.indexOf(o); if (i >= 0) list.splice(i, 1);
  gone(o.e);
  if (quiet) return;
  FX.burst(c.dim, o.pos, "green", 3.2, 12); FX.wave(c.dim, o.pos, 1.5, "green", 6); sound(c.dim, o.pos, "mob.slime.small", 0.6, 1, 24);
  if (!harm || !valid(c.boss)) return;
  for (const p of combatants(c.dim, o.pos, 3)) if (dist2(p.location, o.pos) <= 1.5 && strike(c, b, p, T(4), { tell: "green", strong: false, effects: [["poison", 40, 0]], from: o.pos })) hint(c, p, "MINE");
}
function cough(c, b) {
  if (b.cur?.id === "COUGH" || !stagger(c, b, "COUGH", b.phase >= 2 ? -10 : 0)) return;
  const l = c.boss.location;
  title(c.dim, l, "", "§a사레가 들렸다! §f지금 몰아치세요", 40, 30);
  FX.burst(c.dim, l, "green", 4, 12); sound(c.dim, l, "mob.villager.no", 0.6, 1.4, 40); shake(c.dim, l, 0.3, 0.3, 24);
}
function tickMines(c, b) {
  const list = b.vars.mines; if (!list?.length) return;
  const t = now(), boss = c.boss.location, m = b.cur?.m, pullR = m?.inhale && b.mode === "wu" ? m.inhale + (b.phase >= 2 ? 1 : 0) : 0;
  for (const o of [...list]) {
    if (t - o.born > 900) { popMine(c, b, o, false, true); FX.burst(c.dim, o.pos, "purple", 1.6, 8); continue; }
    if (wasHit(o)) { popMine(c, b, o, true); continue; }                            // 쳤다: 함부로 건드리면 손해
    if (t - o.born > 10 && combatants(c.dim, o.pos, 2).some((p) => dist2(p.location, o.pos) < 1.0)) { popMine(c, b, o, true); continue; }   // 밟았다
    if (pullR && t - o.born >= 6 && dist2(o.pos, boss) <= pullR) {                  // 들숨에 빨려 감 (갓 심은 것은 6틱 뒤부터)
      const d = toward(o.pos, boss); o.pos = { x: o.pos.x + d.x * 0.45, y: boss.y + 0.4, z: o.pos.z + d.z * 0.45 };
      if (dist2(o.pos, boss) < 1.9) { popMine(c, b, o, false); cough(c, b); continue; }
    }
    try { o.e.teleport(o.pos); } catch {}
  }
}
function inhale(c, b) {                                                            // 들숨: 사람을 끌어당김 (틱당 약 0.12블록)
  const m = b.cur?.m; if (!m?.inhale || b.mode !== "wu") return;
  const t = now(), o = c.boss.location, r = m.inhale + (b.phase >= 2 ? 1 : 0);
  if (t % 3 === 0) for (const p of combatants(c.dim, o, r)) { const dx = o.x - p.location.x, dz = o.z - p.location.z, l = Math.hypot(dx, dz) || 1; if (l > 2.5) try { p.applyKnockback(dx / l, dz / l, 0.36, 0.03); } catch {} }
  if (t % 8 === 0) { FX.wave(c.dim, o, 2, "green", 6); sound(c.dim, o, "mob.ravager.roar", 1.8, 0.5, 40); }
}
const breath = (c, b) => { FX.arc(c.dim, c.boss.location, dirOf(b.yaw), "green", 7.2, 6); };

defineBoss2("db_shroom_cave", {
  tutorial: true, radius: 1.25, height: 3.0, rest: [14, 14, 14],                    // 쉼 18틱 (교본 +4 는 엔진이 더함)
  hints: {
    P1: "흰 섬광은 받아칠 수 있습니다 — 맞는 순간 막기", P2: "크게 드는 지팡이는 옆으로 피하세요", P3: "초록 섬광은 받아칠 수 없습니다 — 막으면 절반, 쓸리는 반대로 도세요",
    S1: "바닥 원이 보이면 밖으로 나가세요", S2: "들숨에는 정면에서 두 번 치거나 버섯을 먹이세요 — 사레가 들립니다", CAPE: "등 뒤에도 포자가 날립니다",
    MINE: "부푼 버섯은 건드리면 터집니다 — 아껴 두었다가 들숨에 먹이세요", U: "붉은 섬광은 막을 수 없습니다 — 고리 사이 빈 띠로",
  },
  moves: {
    MIST: mover("포자 구름", 24, (c) => { const p = c.target; if (!p) return null; const l = c.boss.location; return fwd(l, toward(l, p.location), Math.max(0, Math.min(6, dist2(l, p.location) - 3.5))); },
      { fx: (c, b, cur) => { for (const k of [0, 6, 12, 18]) later(k + 1, () => valid(c.boss) && b.cur === cur && FX.smoke(c.dim, c.boss.location, "grey", 3, 14)); sound(c.dim, c.boss.location, "random.fizz", 0.5, 0.6, 32); } }),   // 경로에 포자 자국이 남는 이동 (보라 아님)
    STEP: mover("옆걸음", 20, (c, b) => { const d = dirOf(b.yaw + (Math.random() < 0.5 ? 90 : -90)); return fwd(c.boss.location, d, 2); }),
    BACK: mover("물러서기", 8, (c, b) => fwd(c.boss.location, dirOf(b.yaw + 180), 2.5)),
    P1: { name: "지팡이 휘두르기", tell: "white", melee: true, anim: "strike", wu: 10, act: 4, link: 6, rec: 14,
      hits: [{ t: 0, len: 4, shape: ["cone", 4.25, 120], dmg: T(6), fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 2, y: at.y + 1.2, z: at.z + d.z * 2 }, d, "white", 3.4) }] },
    P2: { name: "지팡이 찍기", tell: "white", strong: true, melee: true, anim: "slam", lead: 10, wu: 14, act: 3, rec: 20,
      onAct(c, b, cur) { cur.ctx.at = fwd(cur.at, cur.dir, 2.75); },
      hits: [{ t: 0, len: 3, at: "ctx", shape: ["circle", 1.8], dmg: T(9), kb: 0.8, fx: (c, at) => { impact(c, at, 1.8, "white", "dig.stone", 0.6); FX.burst(c.dim, at, "purple", 2, 10); } }] },
    P3: { name: "포자 내뿜기", tell: "green", anim: "cast", lead: 6, wu: 16, act: 16, rec: 18,                      // 부채꼴 60° 가 왼쪽 → 오른쪽으로 100° 쓸린다
      onWu(c, b, cur) { const w = cur.wuEnd - now(); for (let i = 0; i < 5; i++) later(w - 5 + i, () => { if (valid(c.boss) && b.cur === cur && b.mode === "wu") turn(c, b, -10); }); },
      onAct(c, b, cur) { for (let i = 1; i <= 16; i++) later(i, () => { if (!valid(c.boss) || b.cur !== cur || b.mode !== "act") return; turn(c, b, 6.25); if (i % 4 === 0) breath(c, b); }); },
      hits: [{ t: 0, len: 16, aim: true, shape: ["cone", 7.25, 60], dmg: T(7), effects: POISON3, fx: (c, at, d, b) => { breath(c, b); sound(c.dim, at, "random.fizz", 0.6, 1.2, 40); } }] },
    S1: { name: "버섯 터뜨리기", tell: "none", anim: "cast", wu: 14, act: 2, rec: 12,
      onWu(c, b, cur) {
        const p = c.target; if (!p) return;
        const w = cur.wuEnd - now(), d = dirOf(rand(0, 360)), near = { ...p.location };
        for (const k of [0, 6, 12]) later(k + 1, () => valid(c.boss) && b.cur === cur && sound(c.dim, c.boss.location, "dig.wood", 0.8, 1, 32));   // 지팡이로 땅을 세 번
        for (const at of [near, fwd(near, d, rand(2, 4))]) fall(c, b, at, 1.6, w, T(5), { color: "purple", tell: "white", strong: false, hintId: "S1", onLand: (g) => plant(c, b, g) });
      } },
    S2: { name: "깊은 들숨", tell: "green", armor: true, inhale: 7, anim: "roar", lead: 4, wu: 22, act: 4, rec: 20,
      onWu(c, b, cur) { cur.ctx.n = 0; sound(c.dim, c.boss.location, "mob.ravager.roar", 1.6, 0.8, 40); },
      hits: [{ t: 0, len: 4, shape: ["circle", 6.25], dmg: T(10), kb: 1.2, effects: POISON3, fx: (c, at) => { FX.burst(c.dim, at, "green", 9, 12); FX.wave(c.dim, at, 6.25, "green", 8); sound(c.dim, at, "random.fizz", 0.5, 1.4, 40); } }] },
    S2F: { name: "깊은 들숨", tell: "green", armor: true, inhale: 9, anim: "roar", lead: 4, wu: 22, act: 0, rec: 12,      // 도망 반응: 끌림만 (내뱉기 없음)
      onWu(c, b, cur) { cur.ctx.n = 0; sound(c.dim, c.boss.location, "mob.ravager.roar", 1.6, 0.8, 48); } },
    COUGH: { name: "사레", tell: "none", armor: true, noTurn: true, anim: "slam", lead: 99, wu: 56, act: 0, rec: 10 },   // 70틱 (2페이즈부터 60)
    S3: { name: "새싹 깨우기", tell: "none", armor: true, anim: "cast", wu: 16, act: 2, rec: 20,                    // 버섯 1 + 포자 딱정벌레 1 (필드 최대 2)
      onWu(c, b, cur) {
        const l = c.boss.location, w = cur.wuEnd - now();
        cur.ctx.spots = [90, -90].map((a) => ground(c.dim, fwd(l, dirOf(b.yaw + a), 3)));
        for (const g of cur.ctx.spots) fx(c.dim, "disc", "circle_purple", g, { size: 2.4, dur: w });                 // 땅이 부푼다
        sound(c.dim, l, "dig.grass", 0.5, 1.2, 32);
      },
      onAct(c, b, cur) {
        const adds = (b.vars.adds = (b.vars.adds ?? []).filter(valid));
        cur.ctx.spots.forEach((g, i) => { if (adds.length >= 2) return; try { const e = c.dim.spawnEntity(ADDS[i], g); e.addTag("b2_add"); adds.push(e); FX.burst(c.dim, g, "purple", 2.4, 10); } catch {} });
      } },
    CAPE: { name: "망토 털기", tell: "green", noTurn: true, anim: "strike", wu: 4, act: 2, rec: 12,                   // 뒤잡기 반응: 포자 가루, 그 뒤 돌아선다
      hits: [{ t: 0, len: 2, shape: ["circle", 3.75], dmg: T(3), effects: [["poison", 20, 0]], fx: (c, at) => { FX.burst(c.dim, at, "green", 5, 8); FX.wave(c.dim, at, 3.75, "green", 6); } }],
      onRec(c, b) { turn(c, b, 180); } },
    U: { name: "포자 폭풍", tip: "고리 사이 빈 띠로 — 다음 고리에 맞춰 움직이세요", title: true, tell: "red", strong: true, anim: "roar", wu: 36, act: 48, rec: 40,
      onWu(c, b, cur) {                                                             // 고리 띠 r3~6 → 7~10 → 11~14. 각 띠는 터지기 40틱 전부터 바닥에 보임
        const w = cur.wuEnd - now(), g = ground(c.dim, c.boss.location);
        [[3, 6], [7, 10], [11, 14]].forEach(([a, z], k) => later(Math.max(1, w - 40 + 22 * k), () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          for (const r of [a, z]) fx(c.dim, "disc", "circle_red", { ...g, y: g.y + 0.03 * (k + 1) }, { size: r * 2, dur: 40 });
          sound(c.dim, g, "block.bell.hit", 0.6 + k * 0.1, 0.8, 48);
        }));
      },
      hits: [[3, 6], [7, 10], [11, 14]].map(([a, z], k) => ({ t: 22 * k, len: 2, shape: ["ring", a, z, 2.5], dmg: T(12), effects: [["poison", 40, 0]],
        fx: (c, at) => { const m = (a + z) / 2; FX.wave(c.dim, at, z, "red", 8); for (let i = 0; i < 6; i++) FX.burst(c.dim, fwd(at, dirOf(i * 60 + k * 30), m), "purple", 3, 12); sound(c.dim, at, "mob.slime.big", 0.6, 1.3, 48); } })),
      onRec(c) { title(c.dim, c.boss.location, "", "§e숨이 차 지쳤습니다 — §f지금!", 40, 30); } },
  },
  combos: {
    1: [
      { seq: ["P1", { m: "P2", d: 10 }], max: 5, w: 3 },
      { seq: ["P3"], max: 8, w: 2 },
      { seq: ["S1", "P1"], w: 2 },
      { seq: ["S2"], max: 9 },
      { seq: ["S2"], max: 9, w: 8, when: (c, b) => (b.vars.mines?.length ?? 0) >= 2 },   // 필드 버섯 2개 이상이면 우선
      { seq: ["STEP", "P3"], min: 4, max: 9, w: 2 },
      { seq: ["MIST", "S1"], min: 9, w: 2 },
      { seq: ["MIST", "P3"], min: 9 },
      { seq: ["BACK", "P2"], max: 4, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 60 },   // 3초 붙어 있으면 한 걸음 빠지며 찍기
    ],
    2: [
      { seq: ["P3", "P1"], max: 8, w: 3 },
      { seq: ["S1", { m: "S2", d: 20 }], max: 10, w: 3 },                           // 심고 바로 들이쉰다
      { seq: ["S3", "P3"], max: 10, w: 2 },
      { seq: ["STEP", "P3"], min: 4, max: 9 },
      { seq: ["MIST", "S1"], min: 8, w: 2 },
      { seq: ["BACK", "P2"], max: 4, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 60 },
    ],
    3: [
      { seq: ["S2", "P3"], max: 10, w: 3 },                                         // 사레가 안 나면 숨을 연달아
      { seq: ["P1", { m: "P2", d: 4 }, "P3"], max: 5, w: 3 },
      { seq: ["S1", { m: "S2", d: 20 }], max: 10 },                                 // 들숨에 먹일 버섯이 끊기지 않게
      { seq: ["MIST", "S1"], min: 8, w: 2 },
    ],
  },
  reactions: {
    guard: { seq: ["P3"], after: 30, cd: 120 },                                     // 막아도 절반이 들어온다 — 초록 규칙 체험
    behind: { seq: ["CAPE"], after: 40, cd: 60 },
    far: { seq: ["MIST", "S1"], after: 100, cd: 140 },
    flee: { seq: ["MIST", "MIST", "S2F"], after: 1, cd: 120 },
  },
  tick(c, b) {
    const p = c.target, t = now(), l = c.boss.location;
    b.vars.close = p && dist2(p.location, l) < 4 ? (b.vars.close ?? 0) + 1 : 0;
    inhale(c, b); tickMines(c, b);
    if (b.phase >= 3 && t % 60 === 0) FX.smoke(c.dim, fwd(l, dirOf(rand(0, 360)), rand(2, 9)), "grey", 6, 50);   // 포자 안개 (시야만)
    if (t % 100 === 0 && !p) { for (const o of [...(b.vars.mines ?? [])]) popMine(c, b, o, false, true); for (const e of b.vars.adds ?? []) gone(e); b.vars.adds = []; }   // 싸움이 끝나면 치움
  },
  onHurt(c, b, by) {
    const cur = b.cur;
    if (cur?.m.inhale && b.mode === "wu" && front(c.boss, b, by)) {                 // 들숨 중 정면 2타 = 사레
      cur.ctx.n = (cur.ctx.n ?? 0) + 1; FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 2.4 }, "gold", 2, 8);
      if (cur.ctx.n >= 2) cough(c, b);
    }
    return b.cur?.id === "COUGH" ? 2 : 1;
  },
  onPhase(c, b, to) { if (to === 2) FX.burst(c.dim, { ...c.boss.location, y: c.boss.location.y + 2 }, "purple", 6, 20); },   // 갓이 보랏빛으로 부푼다 (들숨 반경 +1 · 사레 −10틱은 b.phase 로 읽음)
  onDeath(c, b) {
    for (const o of [...(b.vars.mines ?? [])]) popMine(c, b, o, false);
    const adds = b.vars.adds ?? []; later(40, () => { for (const e of adds) { try { if (valid(e)) FX.burst(e.dimension, e.location, "purple", 2, 8); } catch {} gone(e); } });   // 소환 몹: 40틱 뒤 사라짐
  },
});
