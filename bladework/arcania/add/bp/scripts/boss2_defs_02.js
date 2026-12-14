// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 ② (docs/arcania_overhaul.md 4.2 ~ 4.4): 포자 군주 미코스 · 트롤 족장 굴바 · 석탄 심장 골렘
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

// ───────── 4.3 협곡 트롤 족장 굴바 (db_wolf_valley) — 「흰 섬광은 쳐낼 수 있다」 + 「회복은 끊어라」 ─────────
// 바위: 던진 바위 · 산사태 바위가 필드에 남는다(3개 · 60초, 4타로 부숨, 땅 가르기가 지나가면 부서짐). 바위는 먹이다
// 재생: 가까운 바위를 주워 와 50틱 씹는다(10틱마다 2.5%, 3페이즈 2%, 불붙어 있으면 절반). 씹는 중 강타 1번 / 약타 3번 = 돌가루 사레 60틱(자세 ×2)
const ROCK = "rpg:m_rock_crab";
const drawRock = (c, o) => { gone(o.fx); o.fx = FX.model(c.dim, "boulder", "stone", o.pos, { size: 1.6, dur: 400 }); o.drawn = now(); };
function spawnRock(c, b, at) {
  const list = (b.vars.rocks ??= []);
  while (list.length >= 3) breakRock(c, b, list[0]);
  const pos = ground(c.dim, at), o = { pos, left: 4, born: now(), ...prop(c, ROCK, pos, "", ["b2_rock"], true) };   // 숨긴 몹(맞는 몸) + 바위 그림
  drawRock(c, o); list.push(o);
  later(1240, () => { gone(o.e); gone(o.fx); });
  return o;
}
function breakRock(c, b, o, quiet) {
  const list = b.vars.rocks ?? [], i = list.indexOf(o); if (i >= 0) list.splice(i, 1);
  gone(o.e); gone(o.fx);
  if (!quiet) { FX4.debris(c.dim, o.pos, "rock", 4, 14); FX4.dust(c.dim, o.pos, "grey", 5, 12); sound(c.dim, o.pos, "dig.stone", 0.6, 1.2, 32); }
}
function tickRocks(c, b) {
  const list = b.vars.rocks; if (!list?.length) return;
  const t = now();
  for (const o of [...list]) {
    if (t - o.born > 1200) { breakRock(c, b, o); continue; }
    if (wasHit(o)) {
      if (--o.left <= 0) { breakRock(c, b, o); continue; }
      if (!valid(o.e)) Object.assign(o, prop(c, ROCK, o.pos, "", ["b2_rock"], true));
      FX.spark(c.dim, { ...o.pos, y: o.pos.y + 1.2 }, "white", 1.6, 6); sound(c.dim, o.pos, "dig.stone", 1, 0.8, 24);
      if (free(b) && t >= (b.vars.punCd ?? 0)) { b.vars.punCd = t + 120; b.vars.aim = nearest(c, o.pos, 8); b.q = [{ m: "S1" }]; }   // 바위를 부수느라 등을 보인 사람에게 바위
    }
    if (t - o.drawn >= 380) drawRock(c, o);
    try { if (valid(o.e)) o.e.teleport(o.pos); } catch {}
  }
}
function throwRock(c, b, p, keep = true) {
  if (!p || !valid(p)) return;
  const at = { ...p.location };
  later(8, () => valid(c.boss) && FX.model(c.dim, "boulder", "stone", { ...at, y: at.y + 8 }, { size: 1.2, len: 8, dur: 10, mode: 7, pitch: 90 }));
  fall(c, b, at, 3, 18, 12, { color: "white", tell: "white", strong: false, kb: 1.2, onLand: (g) => { impact(c, g, 3, "white", "random.explode", 0.8); if (keep) spawnRock(c, b, g); } });
}
function eat(c, b) {                                                               // 가까운 바위로 가서(0.32블록/틱) 주워 씹는다
  const l = c.boss.location, r = [...(b.vars.rocks ?? [])].sort((x, y) => dist2(x.pos, l) - dist2(y.pos, l))[0];
  return r ? [{ m: "FETCH", d: Math.min(44, Math.round(Math.max(0, dist2(r.pos, l) - 2) / 0.32)) }, { m: "S3" }] : null;
}
const swing = (r, pct, o = {}) => [{ t: 0, len: 4, shape: ["cone", r, 150], dmg: pct, kb: 0.6, fx: (c, at, d) => { FX.slash(c.dim, { x: at.x + d.x * 2.4, y: at.y + 1.6, z: at.z + d.z * 2.4 }, d, "white", 4.4); sound(c.dim, at, "mob.ravager.bite", 0.6, 0.8, 32); }, ...o }];
const SMASH = { name: "곤봉 내려찍기", tell: "white", melee: true, anim: "slam", lead: 10, wu: 18, act: 3, rec: 30,     // 셋째 타: 받아치면 자세 18 · 곤봉이 튕겨 빈틈 +10. 박힌 동안 자세 ×2
  hits: [{ t: 0, len: 3, shape: ["line", 5.2, 1.5], dmg: 12, kb: 1.0, fx: (c, at, d) => { const g = fwd(at, d, 3.4); impact(c, g, 2, "white", "random.explode", 1.1); FX4.debris(c.dim, g, "rock", 3, 12); } }] };

defineBoss2("db_wolf_valley", {
  radius: 1.14, height: 3.8, rest: [18, 14, 12],
  moves: {
    RUN: mover("네 발 달리기", 20, (c) => { const p = c.target; if (!p) return null; const l = c.boss.location; return fwd(l, toward(l, p.location), Math.max(0, Math.min(6.4, dist2(l, p.location) - 6))); },
      { fx: (c, b, cur) => { for (const k of [0, 7, 14]) later(k + 1, () => valid(c.boss) && b.cur === cur && (FX4.dust(c.dim, c.boss.location, "brown", 3, 8), sound(c.dim, c.boss.location, "mob.ravager.step", 0.7, 0.9, 32))); } }),
    P1a: { name: "곤봉 휘두르기", tell: "white", melee: true, anim: "strike", wu: 16, act: 4, link: 4, rec: 16, hits: swing(5.15, 7) },
    P1b: { name: "곤봉 휘두르기", tell: "white", melee: true, chain: true, anim: "strike", wu: 10, act: 4, link: 4, rec: 16, hits: swing(5.15, 7) },
    P1c: { ...SMASH, chain: true },
    P2: { name: "짓밟기", tell: "white", melee: true, anim: "slam", wu: 14, act: 2, rec: 16,
      hits: [
        { t: 0, len: 2, shape: ["circle", 3.65], dmg: 8, kb: 1.1, up: 0.4, fx: (c, at) => impact(c, at, 3.65, "white", "random.explode", 0.9) },
        { t: 0, len: 2, shape: ["ring", 3.65, 4.65, 0.6], dmg: 5, kb: 0.7 },                                      // 충격 고리: 점프로 넘음
      ] },
    P3: { name: "물어뜯기", tell: "white", melee: true, chain: true, anim: "strike", wu: 12, act: 3, rec: 14,
      hits: [{ t: 0, len: 3, shape: ["cone", 3.15, 90], dmg: 7, fx: (c, at) => sound(c.dim, at, "mob.ravager.bite", 1.1, 1, 32) }] },
    P4: { name: "어깨 들이받기", tell: "white", melee: true, anim: "strike", lead: 6, wu: 20, act: 6, link: 8, rec: 20,
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, 4), 6, 0); FX4.dust(c.dim, cur.at, "brown", 4, 10); },
      hits: [{ t: 0, len: 6, follow: true, shape: ["line", 2.2, 2], dmg: 10, kb: 1.5, up: 0.4 }] },
    BSW: { name: "등 뒤 휘두르기", tell: "white", noTurn: true, anim: "strike", wu: 10, act: 3, rec: 14,              // 뒤잡기 반응: 뒤 반원
      onAct(c, b, cur) { cur.dir = { x: -cur.dir.x, y: 0, z: -cur.dir.z }; },
      hits: [{ t: 0, len: 3, shape: ["cone", 4.65, 180], dmg: 7, kb: 1.2, fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 2.2, y: at.y + 1.6, z: at.z + d.z * 2.2 }, d, "white", 4) }] },
    S1: { name: "바위 던지기", tell: "none", anim: "cast", lead: 6, wu: 22, act: 4, rec: 16,                          // 18틱 비행, 떨어진 바위는 남는다. 2페이즈부터 2개(12틱 뒤)
      onWu(c) { sound(c.dim, c.boss.location, "dig.stone", 0.5, 1.2, 40); FX4.debris(c.dim, c.boss.location, "rock", 2.4, 10); },
      onAct(c, b) {
        const p = valid(b.vars.aim) ? b.vars.aim : c.target; b.vars.aim = null;
        throwRock(c, b, p); sound(c.dim, c.boss.location, "mob.ravager.roar", 1.2, 0.7, 40);
        if (b.phase >= 2) later(12, () => valid(c.boss) && b.mode !== "groggy" && throwRock(c, b, p));
      } },
    S2: { name: "땅 가르기", tell: "none", armor: true, noTurn: true, anim: "slam", lead: 8, wu: 18, act: 20, rec: 18,   // r2.2 일곱 번, 3블록 간격. 줄 위의 바위는 부서진다
      onWu(c, b, cur) { snap(c, b, c.target?.location); lineMark(c, c.boss.location, dirOf(b.yaw), 23.2, 4.4, cur.wuEnd - now(), "gold"); sound(c.dim, c.boss.location, "dig.gravel", 0.5, 1.2, 40); },
      onAct(c, b, cur) {
        const hitp = new Set();
        for (let i = 0; i < 7; i++) later(1 + i * 3, () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          const g = ground(c.dim, fwd(cur.at, cur.dir, 3 * (i + 1)));
          FX.spike(c.dim, g, "rock", 2.4, 14); FX4.debris(c.dim, g, "rock", 2.6, 10); sound(c.dim, g, "dig.stone", 0.6 + i * 0.05, 1, 32);
          for (const p of combatants(c.dim, g, 4)) if (!hitp.has(p.id) && dist2(p.location, g) <= 2.2) { hitp.add(p.id); strike(c, b, p, 9, { tell: "white", strong: false, kb: 0.9, up: 0.5, from: g }); }
          for (const o of [...(b.vars.rocks ?? [])]) if (dist2(o.pos, g) <= 2.8) breakRock(c, b, o);
        });
      } },
    FETCH: { name: "바위 줍기", tell: "none", armor: true, noTurn: true, anim: "idle", wu: 6, act: 2, link: 2, rec: 10,
      onWu(c, b, cur) {
        const l = c.boss.location, r = [...(b.vars.rocks ?? [])].sort((x, y) => dist2(x.pos, l) - dist2(y.pos, l))[0];
        cur.ctx.rock = r; if (!r) return;
        snap(c, b, r.pos); glide(c, b, fwd(l, toward(l, r.pos), Math.max(0, dist2(l, r.pos) - 2)), cur.wuEnd - now() - 1, 0);
      },
      onAct(c, b, cur) {
        const r = cur.ctx.rock;
        if (!r || !(b.vars.rocks ?? []).includes(r)) { b.q = []; return; }          // 그새 부서졌다: 먹을 것이 없다
        breakRock(c, b, r, true); sound(c.dim, c.boss.location, "dig.stone", 0.5, 1.2, 32);
      } },
    S3: { name: "트롤 재생", tell: "none", heal: true, armor: true, noTurn: true, anim: "cast", lead: 99, wu: 50, act: 0, rec: 12,
      onWu(c, b, cur) {
        const boss = c.boss, rate = (b.phase >= 3 ? 0.02 : 0.025);
        cur.ctx.n = 0; b.vars.ate = 1; b.vars.eatAt = now() + 400;
        cur.ctx.fx = FX.model(c.dim, "boulder", "stone", { ...boss.location, y: boss.location.y + 3.2 }, { size: 1.0, dur: 50 });   // 들고 있는 바위
        for (const k of [10, 20, 30, 40, 49]) later(k, () => {
          if (!valid(boss) || b.cur !== cur || b.mode !== "wu") return;
          heal(boss, rate * (burning(boss) ? 0.5 : 1));                             // 불붙어 있으면 절반
          FX4.rise(c.dim, boss.location, "heal", 4, 3, 10); sound(c.dim, boss.location, "random.eat", 0.5, 1.4, 40); sound(c.dim, boss.location, "dig.stone", 1.3, 0.7, 40);
        });
      },
      onRec(c, b, cur) { gone(cur.ctx.fx); } },
    CHOKE: { name: "돌가루 사레", tell: "none", armor: true, noTurn: true, anim: "slam", lead: 99, wu: 46, act: 0, rec: 14 },   // 60틱
    U: { name: "산사태", tip: "그림자 밖으로 — 세 번 쏟아집니다", title: true, tell: "red", strong: true, anim: "roar", wu: 40, act: 38, rec: 30,
      onWu(c, b, cur) {
        const boss = c.boss, w = cur.wuEnd - now();
        for (const k of [8, 20, 32]) later(k, () => { if (valid(boss) && b.cur === cur) { sound(c.dim, boss.location, "random.explode", 0.5, 1, 48); shake(c.dim, boss.location, 0.4, 0.3, 40); } });   // 협곡 벽을 세 번
        for (let k = 0; k < 3; k++) later(Math.max(1, w - 24 + 18 * k), () => {       // 파마다 표적 원 + 무작위 2개 (모두 실제 피해), 그림자 24틱
          if (!valid(boss) || b.cur !== cur) return;
          const p = c.target && valid(c.target) ? c.target : nearest(c, boss.location); if (!p) return;
          const spots = [{ ...p.location }, ...[0, 1].map(() => fwd(p.location, dirOf(rand(0, 360)), rand(4.5, 8)))];
          spots.forEach((at, i) => {
            later(14, () => valid(boss) && FX.model(c.dim, "boulder", "stone", { ...at, y: at.y + 8 }, { size: 1.4, len: 8, dur: 10, mode: 7, pitch: 90 }));
            fall(c, b, at, 3.6, 24, 14, { color: "red", tell: "red", strong: true, kb: 1.3, onLand: (g) => { impact(c, g, 3.6, "white", "random.explode", 0.7); if (k === 2 && i > 0) spawnRock(c, b, g); } });   // 마지막 파의 바위 2개가 남는다
          });
        });
      },
      onRec(c) { title(c.dim, c.boss.location, "", "§e숨을 고릅니다 — §f지금!", 40, 30); } },
  },
  combos: {
    1: [
      { seq: ["P1a", "P1b", "P1c"], max: 5.5, w: 3 },
      { seq: ["P1a", "P1b", "P3"], max: 5.5, w: 2 },
      { seq: ["S1", "P4"], min: 4, w: 2 },
      { seq: ["S2"], w: 2 },
      { seq: ["RUN", "RUN", "P4"], min: 10, w: 3 },
      { seq: ["P2"], max: 3.8, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 60 },    // 발밑에 3초 이상
    ],
    2: [
      { seq: ["P1a", "P1b", "P1c", { m: "P2", d: 10 }], max: 5.5, w: 3 },
      { seq: ["S1", { m: "S2", d: 12 }], w: 2 },                                    // 같은 방향 — 땅 가르기가 방금 던진 바위를 부순다
      { seq: ["P4", "P1c"], min: 3, max: 8, w: 2 },
      { seq: ["RUN", "RUN", "P4"], min: 10, w: 3 },
      { seq: ["P2"], max: 3.8, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 60 },
    ],
    3: [
      { seq: ["P1a", "P1b", "P1c", { m: "P1c", d: 8 }], max: 5.5, w: 3 },           // 내려찍기 두 번
      { seq: ["S2", "S1"], w: 2 },
      { seq: ["RUN", "RUN", "P4"], min: 10, w: 2 },
      { seq: ["P2"], max: 3.8, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 60 },
    ],
  },
  reactions: {
    guard: { seq: ["P4"], after: 30, cd: 120 },
    behind: { seq: ["BSW"], after: 40, cd: 60 },
    far: { seq: (c, b) => (b.vars.rocks?.length ? ["S1"] : ["RUN", "RUN", "P4"]), after: 100, cd: 140 },
    flee: { seq: (c, b) => eat(c, b) ?? ["RUN", "RUN", "P4"], after: 1, cd: 160 },   // 도망은 곧 회복 허락
  },
  tick(c, b) {
    const p = c.target, t = now();
    b.vars.close = p && dist2(p.location, c.boss.location) < 3.8 ? (b.vars.close ?? 0) + 1 : 0;
    tickRocks(c, b);
    if (free(b) && b.vars.rocks?.length) {                                          // 45% 이하 첫 쉼에 꼭 한 번 · 3페이즈엔 궁극 뒤 20초마다 (바위가 있을 때만)
      if ((b.phase === 2 && !b.vars.ate && frac(c.boss) <= 0.45) || (b.phase === 3 && b.ultSeen && t >= (b.vars.eatAt ?? 0))) { b.vars.eatAt = t + 400; b.q = eat(c, b) ?? []; }
    }
    if (t % 100 === 0 && !p) for (const o of [...(b.vars.rocks ?? [])]) breakRock(c, b, o, true);   // 싸움이 끝나면 치움
  },
  onHurt(c, b, by, damage, lvl) {
    const cur = b.cur;
    if (cur?.id === "S3" && b.mode === "wu") {                                      // 씹는 중: 강타 1번 또는 약타 3번이면 입안에서 부서진다
      cur.ctx.n += lvl >= 3 ? 3 : 1; FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 3 }, "white", 2, 6);
      if (cur.ctx.n >= 3 && stagger(c, b, "CHOKE")) {
        const l = c.boss.location; gone(cur.ctx.fx);
        FX4.debris(c.dim, { ...l, y: l.y + 2.5 }, "rock", 4, 14); sound(c.dim, l, "dig.stone", 0.5, 1.4, 40);
        title(c.dim, l, "", "§7입안의 바위가 부서졌다! §f지금 몰아치세요", 40, 30);
      }
    }
    return b.cur?.id === "CHOKE" || (b.cur?.id === "P1c" && b.mode === "rec") ? 2 : 1;
  },
  onParry(c, b) {                                                                  // 셋째 타 받아치기: 자세 12 + 6 = 18, 빈틈 30 → 40
    if (b.cur?.id !== "P1c") return;
    posture(c, b, 6);
    later(1, () => { if (valid(c.boss) && !b.cur && b.mode === "idle") b.next += 10; });
  },
  onDeath(c, b) { for (const o of [...(b.vars.rocks ?? [])]) breakRock(c, b, o); },
});

// ───────── 4.4 석탄 심장 골렘 (db_old_mine) — 「약점이 열리면 빛난다」 + 「보스를 달구는 것도 플레이어의 일」 ─────────
// 열 0~100: 화로 분출 +30 · 광차 돌진 +15 · 숯불 낙하 +10 · 불붙은 채 맞으면 +2 · 돌진이 벽에 박히면 +30. 초당 −2 (2페이즈부터 −1, 식히는 중 −6)
// 100 = 과열 100틱: 무릎 꿇고 화로문이 열림 — 정면에서 치면 피해 ×2.5 · 자세 ×2. 끝나면 열 0. 열 70 이상이면 근접기에 불 3초
// 버팀목 3개: 싸움이 시작된 자리 둘레에 선다. 갱도 붕괴는 그 아래(r2.6)만 안전, 한 번 쓰면 하나가 그을려 다음엔 2개
const hot = (b, n) => (b.vars.heat ?? 0) >= n;
const overheated = (b) => b.cur?.id === "OVER";
const heat = (b, x) => { if (overheated(b) || b.vars.boil) return; b.vars.heat = Math.max(0, Math.min(100, (b.vars.heat ?? 0) + x)); if (b.vars.heat >= 100) b.vars.boil = 1; };   // 100 에 닿으면 식지 않고 과열을 기다린다
const scorch = (c, b, p) => { if (hot(b, 70)) ignite(p, 3); };
const drawProp = (c, o) => { gone(o.fx); o.fx = FX.model(c.dim, "tomb3d", o.burnt ? "crimson" : "wood", o.pos, { size: 1.5, dur: 400, yaw: o.yaw }); o.drawn = now(); };
function props(c, b, at) {                                                         // 버팀목 세우기 (보스가 12블록 넘게 끌려 나갔으면 그 자리에 다시)
  for (const o of b.vars.props ?? []) gone(o.fx);
  const old = b.vars.props ?? [];
  b.vars.mid = { ...at };
  b.vars.props = [30, 150, 270].map((a, i) => { const o = { pos: ground(c.dim, fwd(at, dirOf(a), 6.5)), yaw: a, burnt: !!old[i]?.burnt }; drawProp(c, o); return o; });
}
function wallAhead(c, from, d, max) {
  try { const h = c.dim.getBlockFromRay({ x: from.x, y: from.y + 1, z: from.z }, { x: d.x, y: 0, z: d.z }, { maxDistance: max, includePassableBlocks: false }); if (h?.block) return Math.hypot(h.block.location.x + 0.5 - from.x, h.block.location.z + 0.5 - from.z); } catch {}
  return 99;
}
function coal(c, b, at) {                                                          // 숯덩이: 20틱 뒤 떨어지고 그 자리는 3초 불 바닥
  const g = shadow(c, at, 2.4, 20, "red");
  later(20, () => {
    if (!valid(c.boss)) return;
    FX.burst(c.dim, g, "red", 4, 10); FX.flame(c.dim, g, "fire", 3, 2.4, 60); fx(c.dim, "disc", "fill_red", { ...g, y: g.y + 0.03 }, { size: 4.8, dur: 60 }); sound(c.dim, g, "random.explode", 1.3, 0.8, 32);
    for (const p of combatants(c.dim, g, 4)) if (dist2(p.location, g) <= 2.4 && strike(c, b, p, 8, { tell: "white", strong: false, from: g })) ignite(p, 3);
    for (const k of [20, 40, 60]) later(k, () => { if (!valid(c.boss)) return; for (const p of combatants(c.dim, g, 4)) if (dist2(p.location, g) <= 2.4 && strike(c, b, p, 2, { tell: "green", strong: false, from: g })) ignite(p, 1); });
  });
}
const hew = (pct) => [{ t: 0, len: 4, shape: ["cone", 4.8, 160], dmg: pct, kb: 0.7, onHit: scorch, fx: (c, at, d) => { FX.slash(c.dim, { x: at.x + d.x * 2.2, y: at.y + 1.6, z: at.z + d.z * 2.2 }, d, "red", 4.2); sound(c.dim, at, "random.anvil_land", 0.7, 0.4, 32); } }];

defineBoss2("db_old_mine", {
  radius: 0.78, height: 3.8, rest: [18, 14, 12],
  moves: {
    P1: { name: "곡괭이 내려찍기", tell: "white", strong: true, melee: true, anim: "slam", lead: 10, wu: 22, act: 3, rec: 32,   // 박힌 곡괭이 팔: 회수 32틱 동안 자세 ×2
      hits: [{ t: 0, len: 3, shape: ["line", 5.3, 1.5], dmg: 13, kb: 1.0, onHit: scorch, fx: (c, at, d) => { const g = fwd(at, d, 3.4); impact(c, g, 2, "white", "random.anvil_land", 0.5); FX4.debris(c.dim, g, "rock", 3, 12); } }] },
    P2a: { name: "곡괭이 가로베기", tell: "white", melee: true, anim: "strike", wu: 16, act: 4, link: 4, rec: 18, hits: hew(8) },
    P2b: { name: "곡괭이 가로베기", tell: "white", melee: true, chain: true, anim: "strike", wu: 10, act: 4, link: 6, rec: 18, hits: hew(8) },
    P3: { name: "주먹 밀치기", tell: "white", melee: true, anim: "strike", wu: 12, act: 3, link: 6, rec: 14,
      hits: [{ t: 0, len: 3, shape: ["cone", 3.0, 100], dmg: 6, kb: 1.9, up: 0.3, onHit: scorch, fx: (c, at) => sound(c.dim, at, "random.anvil_land", 1.2, 0.4, 24) }] },
    S1: { name: "광차 돌진", tell: "white", strong: true, noTurn: true, anim: "strike", lead: 4, wu: 20, act: 10, link: 10, rec: 20,   // 폭 3 직선 최대 16. 표적이 벽 앞 3블록 안이면 멈추지 못하고 박힌다
      onWu(c, b, cur) {
        const l = c.boss.location; snap(c, b, c.target?.location);
        const d = dirOf(b.yaw), w = cur.wuEnd - now();
        cur.ctx.wall = wallAhead(c, l, d, 17);
        lineMark(c, l, d, Math.min(16, cur.ctx.wall), 3, w, "white");
        for (const k of [1, 7, 13]) later(k, () => { if (valid(c.boss) && b.cur === cur) { FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 0.3 }, "gold", 1.6, 6); sound(c.dim, c.boss.location, "minecart.base", 1.4, 0.9, 40); } });   // 바퀴가 헛돈다
      },
      onAct(c, b, cur) {
        const p = c.target, wall = cur.ctx.wall;
        let along = 8, sideways = 0;
        if (p) { const dx = p.location.x - cur.at.x, dz = p.location.z - cur.at.z; along = dx * cur.dir.x + dz * cur.dir.z; sideways = Math.abs(dx * cur.dir.z - dz * cur.dir.x); }
        cur.ctx.crash = wall <= 17 && along >= wall - 4 && along <= wall + 1 && sideways <= 4;
        const far = cur.ctx.crash ? wall : Math.min(16, Math.max(6, along + 3));
        heat(b, 15);
        glide(c, b, fwd(cur.at, cur.dir, far), 10, 0, (end) => {
          if (!cur.ctx.crash) return;
          impact(c, end, 3, "white", "random.anvil_land", 0.4); FX4.debris(c.dim, end, "rock", 4, 14);
          heat(b, 30); title(c.dim, end, "", "§7벽에 박혔다! §f달아오릅니다 — 지금!", 40, 30);
        });
        for (const k of [0, 3, 6, 9]) later(k + 1, () => valid(c.boss) && b.cur === cur && FX4.dust(c.dim, c.boss.location, "grey", 3, 8));
      },
      hits: [{ t: 0, len: 10, follow: true, shape: ["line", 2.6, 3], dmg: 12, kb: 1.6, up: 0.4, onHit: scorch }],
      onRec(c, b, cur) { if (cur.ctx.crash) { b.q = []; b.until = now() + 50; } } },   // 박힘 = 50틱 (연계는 끊긴다)
    S2: { name: "숯불 낙하", tell: "none", anim: "cast", lead: 6, wu: 20, act: 2, link: 6, rec: 16,
      onWu(c) { sound(c.dim, c.boss.location, "mob.blaze.breathe", 0.6, 1, 40); FX.smoke(c.dim, c.boss.location, "grey", 3, 16); },
      onAct(c, b) {
        const p = c.target; if (!p) return;
        heat(b, 10); sound(c.dim, c.boss.location, "mob.ghast.fireball", 0.7, 1, 40);
        coal(c, b, { ...p.location }); coal(c, b, fwd(p.location, dirOf(rand(0, 360)), rand(3, 4.5)));
      } },
    S3: { name: "화로 분출", tell: "white", strong: true, anim: "roar", lead: 8, wu: 24, act: 4, rec: 24,              // 열 40 이상일 때만. 막아도 불길은 조금 샌다
      onWu(c, b, cur) { shadow(c, c.boss.location, 6, cur.wuEnd - now(), "gold"); sound(c.dim, c.boss.location, "mob.blaze.breathe", 0.4, 1.4, 48); },
      onAct(c, b, cur) {
        heat(b, 30);
        later(2, () => { if (!valid(c.boss) || b.cur !== cur) return; for (const p of combatants(c.dim, cur.at, 8)) if (dist2(p.location, cur.at) <= 6 && has(p, "bw_guard")) strike(c, b, p, 3, { tell: "green", strong: false, from: cur.at }); });
      },
      hits: [{ t: 0, len: 4, shape: ["circle", 6], dmg: 14, kb: 1.2, onHit: (c, b, p) => ignite(p, 3), fx: (c, at) => { FX.burst(c.dim, at, "red", 10, 12); FX4.shock(c.dim, at, "orange", 13, 10); FX.flame(c.dim, at, "fire", 5, 5, 14); shake(c.dim, at, 0.6, 0.5, 32); sound(c.dim, at, "random.explode", 0.6, 1.3, 48); } }] },
    VENT: { name: "증기 배출", tell: "green", noTurn: true, anim: "cast", lead: 4, wu: 10, act: 4, rec: 12,            // 뒤잡기 반응: 등 뒤 김, 열 −5
      onAct(c, b, cur) { cur.dir = { x: -cur.dir.x, y: 0, z: -cur.dir.z }; heat(b, -5); },
      hits: [{ t: 0, len: 4, shape: ["cone", 3.8, 100], dmg: 5, kb: 0.9, fx: (c, at, d) => { FX.smoke(c.dim, fwd(at, d, 2), "grey", 4, 12); sound(c.dim, at, "random.fizz", 0.6, 1.2, 32); } }] },
    COOL: { name: "화로문 닫기", tell: "none", armor: true, anim: "cast", lead: 4, wu: 20, act: 0, link: 4, rec: 10,     // 도망 반응: 열을 식힌다 (5초, 초당 −6)
      onWu(c, b) { b.vars.coolUntil = now() + 100; sound(c.dim, c.boss.location, "random.door_close", 0.5, 1.2, 40); FX.smoke(c.dim, c.boss.location, "grey", 4, 20); } },
    OVER: { name: "과열", tell: "none", armor: true, noTurn: true, anim: "slam", lead: 99, wu: 86, act: 0, rec: 14,      // 100틱
      onWu(c, b, cur) {
        const boss = c.boss;
        for (let k = 1; k < 100; k += 12) later(k, () => { if (!valid(boss) || b.cur !== cur) return; const l = boss.location; FX.orb(c.dim, { ...l, y: l.y + 1.9 }, "sun", 1.6, 12); FX.smoke(c.dim, l, "grey", 3, 12); sound(c.dim, l, "random.fizz", 0.5, 0.7, 32); });
      } },
    U: { name: "갱도 붕괴", tip: "빛나는 버팀목 아래로", title: true, tell: "red", strong: true, anim: "roar", lead: 12, wu: 60, act: 2, rec: 30,
      onWu(c, b, cur) {
        const boss = c.boss, l = boss.location, w = cur.wuEnd - now();
        if (!b.vars.props || dist2(l, b.vars.mid) > 12) props(c, b, l);
        const all = b.vars.props, burnt = all.filter((o) => o.burnt);
        while (burnt.length > 1) burnt.pop().burnt = false;                          // 그을린 것은 하나까지: 안전한 버팀목은 언제나 2개 이상
        cur.ctx.safe = all.filter((o) => !o.burnt);
        for (const o of cur.ctx.safe) { fx(c.dim, "disc", "circle_white", { ...o.pos, y: o.pos.y + 0.03 }, { size: 5.2, dur: w }); FX.pillar(c.dim, o.pos, "holy", 7, 1.4, w); }   // 버팀목이 흰빛
        for (const o of all) if (o.burnt) { FX.smoke(c.dim, o.pos, "dark", 3, w); drawProp(c, o); }
        for (const k of [10, 24, 38, 50]) later(k, () => { if (!valid(boss) || b.cur !== cur) return; shake(c.dim, boss.location, 0.5, 0.4, 48); sound(c.dim, boss.location, "random.explode", 0.5, 0.9, 48); FX4.debris(c.dim, fwd(boss.location, dirOf(rand(0, 360)), rand(3, 9)), "rock", 3, 12); });   // 양팔로 천장을
      },
      onAct(c, b, cur) {
        const at = cur.at, safe = cur.ctx.safe ?? [];
        FX4.dust(c.dim, at, "grey", 26, 18); FX.crack(c.dim, at, "rock", 22, 24); shake(c.dim, at, 0.9, 0.9, 64); sound(c.dim, at, "random.explode", 0.4, 1.6, 64);
        for (let i = 0; i < 8; i++) FX4.debris(c.dim, fwd(at, dirOf(i * 45 + 20), rand(4, 12)), "rock", 5, 16);
        for (const p of combatants(c.dim, at, 40)) if (!safe.some((o) => dist2(p.location, o.pos) <= 2.6)) strike(c, b, p, 30, { tell: "red", strong: true, kb: 0.8, from: p.location });
        if (safe.length > 2) {                                                     // 쓴 버팀목 하나가 그을린다 → 다음 궁극엔 2개만 안전
          const p = c.target && valid(c.target) ? c.target : null, used = [...safe].sort((x, y) => (p ? dist2(x.pos, p.location) - dist2(y.pos, p.location) : 0))[0];
          used.burnt = true; drawProp(c, used); FX.smoke(c.dim, used.pos, "dark", 4, 40);
        }
      },
      onRec(c) { title(c.dim, c.boss.location, "", "§e팔이 늘어졌습니다 — §f지금!", 40, 30); } },
  },
  combos: {
    1: [
      { seq: ["P2a", "P2b", { m: "P1", d: 10 }], max: 5, w: 3 },
      { seq: ["P3", "P1"], max: 4, w: 2 },
      { seq: ["S2", "S1"], w: 2 },
      { seq: ["S3"], max: 7, w: 4, when: (c, b) => hot(b, 40) },
      { seq: ["S1"], min: 9, w: 3 },
    ],
    2: [
      { seq: ["S1", "P2a", "P2b"], w: 3 },                                          // 박히지 않았을 때만 이어짐
      { seq: ["P1", { m: "S3", d: 12 }], max: 5.5, w: 3, when: (c, b) => hot(b, 40) },
      { seq: ["S2", { m: "S2", d: 20 }], w: 3 },                                    // 열이 빠르게 오른다 — 과열을 자주 본다
      { seq: ["P3", "P1"], max: 4 },
    ],
    3: [
      { seq: ["P2a", "P2b", "P1", "S3"], max: 5, w: 4, when: (c, b) => hot(b, 40) },
      { seq: ["P2a", "P2b", "P1"], max: 5, w: 2 },
      { seq: ["S1", { m: "S1", d: 16 }], w: 2 },                                    // 두 번 돌진: 둘째는 지나쳐 간 반대쪽에서
    ],
  },
  reactions: {
    guard: { seq: (c, b) => (hot(b, 40) ? ["S3"] : ["P3"]), after: 30, cd: 120 },   // 불은 막기로 다 못 막는다
    behind: { seq: ["VENT"], after: 40, cd: 60 },
    far: { seq: ["S1"], after: 100, cd: 140 },                                      // 벽 유도 기회
    flee: { seq: ["COOL", "S1"], after: 1, cd: 160 },                               // 도망치면 과열이 멀어진다
  },
  tick(c, b) {
    const p = c.target, t = now(), boss = c.boss, l = boss.location;
    if (!b.vars.props && p) props(c, b, l);
    for (const o of b.vars.props ?? []) if (t - o.drawn >= 380) drawProp(c, o);
    if (t % 20 === 0) {
      if (!overheated(b)) heat(b, -(t < (b.vars.coolUntil ?? 0) ? 6 : b.phase >= 2 ? 1 : 2));
      const h = b.vars.heat ?? 0, chest = { ...l, y: l.y + 1.9 };                    // 균열 빛: 주황 → 붉음 → 흰빛, 70부터 김
      if (h >= 70) { FX.spark(c.dim, chest, "white", 1.8, 14); FX.smoke(c.dim, l, "grey", 2.4, 14); } else if (h >= 40) FX.spark(c.dim, chest, "red", 1.5, 14); else if (h >= 15) FX.spark(c.dim, chest, "gold", 1.2, 14);
    }
    if (b.vars.boil && free(b) && stagger(c, b, "OVER")) {                            // 하던 연계가 끝나면 과열
      b.vars.heat = 0; b.vars.boil = 0;
      title(c.dim, l, "§f§l과 열 !", "§7화로문이 열렸습니다 — §f정면에서 노심을 몰아치세요", 48, 40);
      FX.burst(c.dim, l, "white", 6, 14); sound(c.dim, l, "random.fizz", 0.4, 1.6, 48); shake(c.dim, l, 0.5, 0.5, 32);
    }
    if (t % 100 === 0 && !p) { b.vars.heat = 0; b.vars.boil = 0; for (const o of b.vars.props ?? []) gone(o.fx); b.vars.props = null; }   // 싸움이 끝나면 치움 (다시 싸우면 새로 선다)
  },
  onHurt(c, b, by, damage) {
    if (burning(c.boss)) heat(b, 2);                                               // 불 무기로 달군다
    if (overheated(b) && front(c.boss, b, by)) {                                    // 열린 노심: 피해 ×2.5 · 자세 ×2
      try { const h = hpOf(c.boss); if (h && h.currentValue > 1) h.setCurrentValue(Math.max(1, h.currentValue - damage * 1.5)); } catch {}
      FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 1.9 }, "white", 2.4, 6);
      return 2;
    }
    return b.cur?.id === "P1" && b.mode === "rec" ? 2 : 1;
  },
  onPhase(c, b, to) { if (to === 2) { FX.crack(c.dim, c.boss.location, "lava", 8, 30); heat(b, 10); } },   // 균열이 늘어난다 (열 자연 감소 −1 은 b.phase 로 읽음)
  onDeath(c, b) { for (const o of b.vars.props ?? []) gone(o.fx); b.vars.props = null; },
});
