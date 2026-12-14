// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 (docs/arcania_overhaul.md 4장). 보스 하나 = defineBoss2(key, { moves, combos, reactions, … })
//   수치는 기획서 표 그대로: 피해는 「최대 HP %」, 시간은 틱. 교본 보스(tutorial)는 엔진이 예비 +4 · 피해 ×0.7 을 걸므로
//   여기엔 걸기 전 값(표의 예비 − 4, 표의 피해 ÷ 0.7)을 적는다.
// ═══════════════════════════════════════════════════════════════════════
import { system } from "@minecraft/server";
import { FX, FX4, fx, ground, toward, rand, dist2, later, valid, sound, shake, combatants, title } from "./bosses.js";
import { defineBoss2, strike, hint, glide, posture, groggy, hpOf, tag, has, dirOf } from "./boss2.js";

const now = () => system.currentTick;
const T = (pct) => pct / 0.7;                                                     // 교본 보스 표 값 → 엔진 값
/** 바닥 그림자(떨어지는 자리): 테두리 + 차오르는 속. 마지막 6틱은 붉게 진해짐 */
function shadow(c, at, r, ticks, color = "green") {
  const g = ground(c.dim, at);
  fx(c.dim, "disc", `circle_${color}`, g, { size: r * 2, dur: ticks });
  fx(c.dim, "disc", `fill_${color}`, { ...g, y: g.y + 0.02 }, { size: r * 2, dur: ticks, mode: 1 });
  if (ticks > 8) later(ticks - 6, () => valid(c.boss) && fx(c.dim, "disc", "circle_red", { ...g, y: g.y + 0.04 }, { size: r * 2, dur: 6 }));
  return g;
}
const heal = (boss, frac) => { try { const h = hpOf(boss); if (h && h.currentValue > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * frac)); } catch {} };

// ───────── 4.1 젤리 왕 푸딩 (db_meadow) — 첫 보스: 「그림자를 보고 굴러라」 ─────────
// 덩이: 스크립트가 모는 초록 슬라임. 맞으면 튕겨 나가고(한 번 더 맞으면 터짐) 40틱 뒤부터 왕에게 기어가 흡수됨(왕 체력 +2%)
// 반쪽(60%): 왕에게 굴러와 닿으면 합체(체력 +8% + 공짜 파동). 맞을 때마다 튕김 · 8대면 터지고 왕이 즉시 무너짐
const BLOB = "rpg:m_green_slime";
function spawnBlob(c, b, at, kind = "blob") {
  const list = (b.vars.blobs ??= []);
  if (kind === "blob" && list.filter((x) => x.kind === "blob").length >= 4) return null;
  const pos = ground(c.dim, at);
  const o = { kind, pos, left: kind === "half" ? 8 : 2, vel: null, wake: now() + 40, e: null };
  raise(c, o); list.push(o);
  FX.burst(c.dim, pos, "green", kind === "half" ? 4 : 2, 10);
  return o;
}
function raise(c, o) {
  try {
    const e = c.dim.spawnEntity(BLOB, o.pos); o.e = e;
    e.addTag("rpg_b2"); e.addTag("b2_blob");                                       // Bladework: b2_strike 없는 접촉 피해는 지워짐 → 덩이는 아무도 못 침
    e.nameTag = o.kind === "half" ? `§a푸딩 반쪽 §7(${o.left})` : "§a젤리 덩이";
    e.addEffect("slowness", 20000000, { amplifier: 255, showParticles: false });
    o.hp = hpOf(e)?.currentValue ?? 1;
  } catch { o.e = null; }
}
function bounce(c, o, far) {
  let from = c.boss.location, best = 99;
  for (const p of combatants(c.dim, o.pos, 8)) { const d = dist2(p.location, o.pos); if (d < best) { best = d; from = p.location; } }
  const d = toward(from, o.pos); o.vel = { x: d.x * far / 10, z: d.z * far / 10, n: 10 }; o.wake = now() + 40;
  sound(c.dim, o.pos, "mob.slime.big", 1.3, 0.8, 24);
}
function pop(c, b, o, quiet) {
  const list = b.vars.blobs ?? []; const i = list.indexOf(o); if (i >= 0) list.splice(i, 1);
  try { if (valid(o.e)) o.e.remove(); } catch {}
  if (!quiet) { FX.burst(c.dim, o.pos, "green", o.kind === "half" ? 6 : 3, 12); sound(c.dim, o.pos, "mob.slime.small", 0.8, 1, 24); }
}
function tickBlobs(c, b) {
  const list = b.vars.blobs; if (!list?.length) return;
  const t = now(), king = c.boss.location;
  for (const o of [...list]) {
    // 맞았나: 죽었거나 체력이 줄었으면 한 대
    let hit = false;
    if (!valid(o.e)) hit = true;
    else { const h = hpOf(o.e); if (h && h.currentValue < o.hp - 0.01) { hit = true; try { h.setCurrentValue(h.effectiveMax); } catch {} } try { o.pos = { ...o.e.location }; } catch {} }
    if (hit) {
      o.left--;
      if (o.left <= 0) {
        pop(c, b, o);
        if (o.kind === "half" && b.mode !== "groggy" && b.mode !== "phase") { title(c.dim, king, "§a§l반쪽이 터졌다!", "§f왕이 무너집니다", 48, 30); groggy(c, b); }
        continue;
      }
      if (!valid(o.e)) raise(c, o);
      else if (o.kind === "half") try { o.e.nameTag = `§a푸딩 반쪽 §7(${o.left})`; } catch {}
      bounce(c, o, o.kind === "half" ? 5 : 6);
    }
    if (!valid(o.e)) continue;
    if (o.vel) { o.pos = { x: o.pos.x + o.vel.x, y: o.pos.y, z: o.pos.z + o.vel.z }; if (--o.vel.n <= 0) o.vel = null; }
    else if (t >= o.wake && !(o.kind === "half" && b.phase >= 3)) { const d = toward(o.pos, king), sp = o.kind === "half" ? 0.12 : 0.08; o.pos = { x: o.pos.x + d.x * sp, y: o.pos.y, z: o.pos.z + d.z * sp }; }
    if (t % 5 === 0) o.pos = ground(c.dim, { ...o.pos, y: o.pos.y + 1 });
    try { o.e.teleport(o.pos); } catch {}
    // 왕에게 닿음
    if (!o.vel && t >= o.wake && dist2(o.pos, king) < (o.kind === "half" ? 2.2 : 1.9) && b.mode !== "phase" && !(o.kind === "half" && b.phase >= 3)) {
      pop(c, b, o, true); FX4.rise(c.dim, king, "heal", 4, 3, 20); sound(c.dim, king, "mob.slime.big", 0.7, 1, 32);
      if (o.kind === "half") { heal(c.boss, 0.08); title(c.dim, king, "§a§l합 체 !", "§7체력을 되찾았습니다 — 반쪽을 떨어뜨려 놓으세요", 48, 30); if (!b.cur && b.mode === "idle") b.q = [{ m: "P3", d: -10 }]; later(300, () => { if (valid(c.boss) && b.phase === 2) spawnBlob(c, b, { x: king.x + rand(-6, 6), y: king.y, z: king.z + rand(-6, 6) }, "half"); }); }
      else heal(c.boss, 0.02);
    }
  }
}
/** 착지 원 안의 덩이는 깔려 터지고 왕이 자세 피해 15 (제 새끼를 깔았다) */
function squash(c, b, at, r) {
  for (const o of [...(b.vars.blobs ?? [])]) if (o.kind === "blob" && dist2(o.pos, at) <= r) { pop(c, b, o); posture(c, b, 15); title(c.dim, at, "", "§a덩이를 깔았다! §f왕이 휘청입니다", 32, 20); }
}
const land = (c, at, r) => { FX4.dust(c.dim, at, "brown", r * 2.2, 14); FX.wave(c.dim, at, r, "green", 8); shake(c.dim, at, 0.5, 0.4, 24); sound(c.dim, at, "mob.slime.big", 0.6, 1.4, 40); };
const leap = (name, wu, far) => ({
  name, tell: "none", anim: "slam", lead: 10, wu, act: 12, rec: 22,
  onWu(c, b, cur) { const p = c.target; cur.ctx.at = shadow(c, p ? p.location : c.boss.location, 3.5, cur.wuEnd - now() + 9); sound(c.dim, c.boss.location, "mob.slime.attack", 0.6, 1.2, 40); },
  onAct(c, b, cur) { glide(c, b, cur.ctx.at, 8, far ? 6 : 4); },
  hits: [
    { t: 8, len: 3, at: "ctx", shape: ["circle", 3.5], dmg: T(12), kb: 1.4, up: 0.45, fx: (c, at, d, b) => { land(c, at, 3.5); squash(c, b, at, 3.5); } },
    { t: 8, len: 3, at: "ctx", shape: ["ring", 3.5, 4.5, 0.6], dmg: T(12) * 0.5, kb: 0.8 },
  ],
});
function drop(c, b, at, r, pct, sticky) {
  const g = shadow(c, at, r, 20);
  later(20, () => {
    if (!valid(c.boss)) return;
    FX.burst(c.dim, g, "green", r * 1.6, 10); sound(c.dim, g, "mob.slime.small", 0.9, 1, 24);
    for (const p of combatants(c.dim, g, r + 1)) if (dist2(p.location, g) <= r && strike(c, b, p, pct, { tell: "white", from: g })) hint(c, p, "S1");
    if (!sticky) return;
    fx(c.dim, "disc", "fill_green", { ...g, y: g.y + 0.03 }, { size: r * 2, dur: 80 });
    for (let k = 0; k < 80; k += 10) later(k, () => { try { for (const e of c.dim.getEntities({ location: g, maxDistance: r, excludeTags: ["b2_blob"], excludeTypes: ["rpg:db_meadow"] })) e.addEffect("slowness", 30, { amplifier: 0, showParticles: false }); } catch {} });
  });
}

defineBoss2("db_meadow", {
  tutorial: true, radius: 1.25, height: 3.4, rest: [14, 10, 8],
  hints: {
    P1: "바닥 그림자가 보이면 밖으로 구르세요", P1L: "바닥 그림자가 보이면 밖으로 구르세요", P2b: "흰 섬광은 받아칠 수 있습니다 — 맞는 순간 막기", P3: "낮은 물결은 점프로 넘으세요",
    P4: "붙어서 막기만 하면 깔립니다 — 밖으로 구르세요", S1: "바닥 원이 보이면 밖으로 나가세요", U: "붉은 섬광은 막을 수 없습니다 — 그림자를 피하세요",
  },
  moves: {
    H: { name: "통통", tell: "none", chain: true, anim: "idle", wu: 2, act: 10, link: 2, rec: 10,                 // 통통 튀어 다가옴 (3블록)
      onAct(c, b) { const p = c.target; if (!p) return; const d = toward(c.boss.location, p.location), l = c.boss.location; glide(c, b, { x: l.x + d.x * 3, y: l.y, z: l.z + d.z * 3 }, 8, 1.2, (at) => sound(c.dim, at, "mob.slime.small", 0.7, 0.8, 24)); } },
    P1: leap("몸통 박치기", 10),
    P1L: leap("멀리 뛰는 박치기", 14, true),
    P2: { name: "왕홀 톡톡", tell: "white", melee: true, anim: "strike", wu: 10, act: 3, link: 5, rec: 12,
      hits: [{ t: 0, len: 3, shape: ["cone", 3.8, 70], dmg: T(5), fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 2, y: at.y + 1.2, z: at.z + d.z * 2 }, d, "green") }] },
    P2b: { name: "왕홀 톡톡", tell: "white", melee: true, chain: true, anim: "strike", wu: 8, act: 3, rec: 14,
      hits: [{ t: 0, len: 3, shape: ["cone", 4.0, 70], dmg: T(7), kb: 0.9, fx: (c, at, d) => { FX.slash(c.dim, { x: at.x + d.x * 2, y: at.y + 1.2, z: at.z + d.z * 2 }, d, "green"); sound(c.dim, at, "random.anvil_land", 1.6, 0.4, 24); } }] },
    P3: { name: "출렁 파동", tell: "none", anim: "roar", lead: 6, wu: 16, act: 6, rec: 18,
      onWu(c, b, cur) { for (const k of [0, 7, 14]) later(k + 1, () => { if (valid(c.boss) && b.cur === cur) { sound(c.dim, c.boss.location, "mob.slime.big", 0.8 + k * 0.03, 1, 40); FX.wave(c.dim, c.boss.location, 2, "green", 5); } }); },
      hits: [{ t: 0, len: 6, shape: ["ring", 1.0, 2.0, 0.6], grow: 0.75, dmg: T(8), kb: 0.7, fx: (c, at) => { FX.wave(c.dim, at, 6.5, "green", 8); FX4.ripple(c.dim, at, 13, 10); } }] },
    P4: { name: "깔고 앉기", tell: "white", anim: "slam", wu: 16, act: 2, rec: 20,
      onWu(c) { shadow(c, c.boss.location, 3.2, 20); },
      hits: [{ t: 0, len: 2, shape: ["circle", 3.2], dmg: T(10), kb: 1.2, fx: (c, at, d, b) => { land(c, at, 3.2); squash(c, b, at, 3.2); } }] },
    CAPE: { name: "망토 털기", tell: "white", chain: true, anim: "strike", wu: 8, act: 3, rec: 12, noTurn: true,   // 뒤잡기 반응: 빙글 돌며 밀쳐냄
      onAct(c, b) { b.yaw += 180; try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} },
      hits: [{ t: 0, len: 3, shape: ["circle", 3.7], dmg: T(4), kb: 1.6, fx: (c, at) => FX.wave(c.dim, at, 3.7, "green", 6) }] },
    S1: { name: "끈적이 방울", tell: "none", anim: "cast", wu: 14, act: 4, rec: 14,
      onWu(c) { sound(c.dim, c.boss.location, "mob.slime.attack", 1.2, 1, 32); },
      onAct(c, b) {
        const p = c.target; if (!p) return;
        let v = { x: 0, z: 0 }; try { v = p.getVelocity(); } catch {}
        const l = Math.hypot(v.x, v.z), d = l > 0.05 ? { x: v.x / l, z: v.z / l } : dirOf(rand(0, 360));
        drop(c, b, p.location, 2.4, T(6), true); drop(c, b, { x: p.location.x + d.x * 3, y: p.location.y, z: p.location.z + d.z * 3 }, 2.4, T(6), true);
      } },
    S2: { name: "분열", tell: "none", armor: true, anim: "roar", wu: 16, act: 2, rec: 20,
      onWu(c) { sound(c.dim, c.boss.location, "mob.slime.big", 1.5, 1.4, 40); },
      onAct(c, b) { const l = c.boss.location; for (const a of [0, 90, 180, 270]) { const d = dirOf(a + 45); spawnBlob(c, b, { x: l.x + d.x * 4, y: l.y, z: l.z + d.z * 4 }); }
        title(c.dim, l, "", "§a젤리 덩이! §f쳐서 멀리 보내세요 — 왕에게 돌아가면 체력이 찹니다", 40, 40); } },
    U: { name: "젤리 소나기", tip: "그림자를 피하세요", title: true, tell: "red", strong: true, anim: "roar", wu: 40, act: 88, rec: 40,
      onAct(c, b, cur) {
        const boss = c.boss, up = { ...boss.location, y: boss.location.y + 14 };
        try { boss.teleport(up); } catch {}
        const hold = system.runInterval(() => { if (!valid(boss) || b.cur !== cur || cur.down) { system.clearRun(hold); return; } try { boss.teleport(cur.sky ?? up); } catch {} }, 1);
        [2, 20, 38, 64].forEach((t0, i) => later(t0, () => {                    // 넷째는 8틱 늦다
          if (!valid(boss) || b.cur !== cur) return;
          const p = c.target && valid(c.target) ? c.target : combatants(c.dim, cur.at, 40)[0]; if (!p) return;
          const at = shadow(c, p.location, 3.5, 18, "red"), smalls = [0, 1].map(() => ({ x: at.x + rand(-6, 6), y: at.y, z: at.z + rand(-6, 6) }));
          for (const s of smalls) drop(c, b, s, 1.5, T(3), false);
          cur.sky = { x: at.x, y: at.y + 14, z: at.z };
          later(14, () => { if (!valid(boss) || b.cur !== cur) return; cur.down = true; glide(c, b, at, 4, 0); });
          later(18, () => {
            if (!valid(boss) || b.cur !== cur) return;
            land(c, at, 3.5); squash(c, b, at, 3.5);
            for (const q of combatants(c.dim, at, 5)) if (dist2(q.location, at) <= 3.5 && strike(c, b, q, T(14), { tell: "red", strong: true, kb: 1.5, up: 0.5, from: at })) hint(c, q, "U");
            if (i < 3) { cur.down = false; cur.sky = { x: at.x, y: at.y + 14, z: at.z }; try { boss.teleport(cur.sky); } catch {}
              const again = system.runInterval(() => { if (!valid(boss) || b.cur !== cur || cur.down) { system.clearRun(again); return; } try { boss.teleport(cur.sky); } catch {} }, 1); }
          });
        }));
      },
      onRec(c) { title(c.dim, c.boss.location, "", "§e뒤집혀 버둥거립니다 — §f지금!", 40, 30); },
      onBreak(c, b) { try { c.boss.teleport(ground(c.dim, c.boss.location)); } catch {} } },
  },
  combos: {
    1: [
      { seq: ["H", "H", "H", "P1"], min: 10 },
      { seq: ["P1"], min: 4, max: 16, w: 2 },
      { seq: ["P2", "P2b"], max: 4.5, w: 3 },
      { seq: ["P3", "P2", "P2b"], max: 6, w: 2 },
      { seq: ["S1", { m: "P1", d: 10 }], min: 4, w: 2 },
      { seq: ["P4"], max: 3.6, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 50 },
    ],
    2: [
      { seq: ["P2", "P2b", { m: "P1", d: 10 }], max: 5, w: 3 },
      { seq: ["S1", "P3"], w: 2 },
      { seq: ["P3"], max: 7, w: 2 },
      { seq: ["H", "H", "H", "P1"], min: 10 },
      { seq: ["P1"], min: 4, max: 16, w: 2 },
      { seq: ["P4"], max: 3.6, w: 6, when: (c, b) => (b.vars.close ?? 0) >= 50 },
    ],
    3: [
      { seq: ["P1", { m: "P1", d: 14 }], w: 3 },
      { seq: ["P3", "P1"], max: 7, w: 2 },
      { seq: ["S1", "P2", "P2b"], max: 8, w: 2 },
    ],
  },
  reactions: {
    guard: { seq: ["P4"], after: 30, cd: 120 },
    behind: { seq: ["CAPE"], after: 40, cd: 60 },
    far: { seq: ["P1L"], after: 100, cd: 140 },
    flee: { seq: ["H", "H", "H", "P1L"], after: 1, cd: 100 },
  },
  tick(c, b) {
    const p = c.target, t = now();
    b.vars.close = p && dist2(p.location, c.boss.location) < 3.6 ? (b.vars.close ?? 0) + 1 : 0;
    tickBlobs(c, b);
    // 분열은 체력 80% · 45% 에 한 번씩 꼭
    if (b.mode === "idle" && !b.cur && !b.q.length && !b.pending) {
      const h = hpOf(c.boss), f = h ? h.currentValue / h.effectiveMax : 1;
      if (f <= 0.8 && !b.vars.s2a) { b.vars.s2a = 1; b.q = [{ m: "S2" }]; }
      else if (f <= 0.45 && !b.vars.s2b) { b.vars.s2b = 1; b.q = [{ m: "S2" }]; }
    }
    if (t % 100 === 0 && !p) for (const o of [...(b.vars.blobs ?? [])]) pop(c, b, o, true);      // 싸움이 끝나면 치움
  },
  onHurt(c, b, by, damage, lvl) { if (lvl >= 3 && b.mode !== "phase") spawnBlob(c, b, by.location ? { x: (c.boss.location.x * 2 + by.location.x) / 3 + rand(-1, 1), y: c.boss.location.y, z: (c.boss.location.z * 2 + by.location.z) / 3 + rand(-1, 1) } : c.boss.location); return 1; },
  onParry(c, b) { const l = c.boss.location, d = dirOf(rand(0, 360)); spawnBlob(c, b, { x: l.x + d.x * 2.5, y: l.y, z: l.z + d.z * 2.5 }); },
  onPhase(c, b, to) {
    if (to !== 2) return;
    const l = c.boss.location, d = dirOf(b.yaw + 180);
    later(20, () => { if (!valid(c.boss)) return; spawnBlob(c, b, { x: l.x + d.x * 7, y: l.y, z: l.z + d.z * 7 }, "half"); title(c.dim, l, "", "§a반쪽이 왕에게 굴러갑니다 — §f쳐서 떨어뜨려 놓으세요 §7(8대면 터지고 왕이 무너짐)", 48, 50); });
  },
  onGroggy(c, b) { try { const g = ground(c.dim, c.boss.location); if (c.boss.location.y - g.y > 1.5) c.boss.teleport(g); } catch {} },
  onDeath(c, b) { for (const o of [...(b.vars.blobs ?? [])]) pop(c, b, o); },
});
