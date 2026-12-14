// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 4 (docs/arcania_overhaul.md 4.8 ~ 4.10) — Lv37 응용 보스 셋. 교본이 아니므로 표 값 그대로, 안내 자막 없음
//   4.8 db_ruined_village 역병 허수아비 왕 · 4.9 db_out_desert 모래 전갈 여왕 세라크 · 4.10 db_out_snow 굶주린 백곰 흰이빨
//   근접 판정 거리 = 표의 거리 + 몸 반경. 엔진 hits 로 못 쓰는 판정(높이 제한 · 물고 흔들기 등)은 strike() 를 직접 부른다
// ═══════════════════════════════════════════════════════════════════════
import { world } from "@minecraft/server";
import { FX, FX4, fx, ground, toward, yawOf, rand, dist2, later, valid, sound, shake, combatants, title } from "./bosses.js";
import { defineBoss2, strike, glide, posture, hpOf, dirOf, angDiff, inShape, startMove } from "./boss2.js";
import { now, shadow, impact, fall } from "./boss2_kit.js";

// ───────── 셋이 같이 쓰는 것 ─────────
const P = (l, d, k, y) => ({ x: l.x + d.x * k, y: y ?? l.y, z: l.z + d.z * k });
const idle = (b) => b.mode === "idle" && !b.cur && !b.q.length && !b.pending;
const canStart = (b) => b.mode !== "groggy" && b.mode !== "phase" && b.mode !== "flinch";
const ultDue = (b) => b.phase === 3 && b.ultSeen && now() >= b.ultCd;
const turnTo = (c, b, at) => { b.yaw = yawOf(toward(c.boss.location, at)); try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} };
/** 추가 피해(약점 · 기습): 보스 체력을 더 깎는다. 1 아래로는 안 감 (페이즈 경계는 엔진이 다시 잡음) */
function bonus(c, damage, frac) { try { const h = hpOf(c.boss); if (h && h.currentValue > 1) h.setCurrentValue(Math.max(1, h.currentValue - damage * frac)); } catch {} }
/** 회복 감지: 물약 사용은 읽을 수 없어 「한 틱에 최대 체력의 12% 넘게 참」으로 본다. 200틱에 한 번 */
function drank(c, b) {
  const m = (b.vars.hpv ??= new Map()); let who = null;
  for (const p of combatants(c.dim, c.boss.location, 32)) {
    const h = hpOf(p); if (!h) continue;
    const was = m.get(p.id); m.set(p.id, h.currentValue);
    if (was > 0 && h.currentValue - was >= h.effectiveMax * 0.12) who = p;
  }
  if (!who || now() < (b.vars.healCd ?? 0)) return null;
  b.vars.healCd = now() + 200; return who;
}
/** 엔진 hits 밖의 판정: test 에 걸린 사람을 기술당 한 번만 침 */
function sweep(c, b, cur, key, test, pct, o = {}) {
  let n = 0;
  for (const p of combatants(c.dim, c.boss.location, 40)) {
    const k = `${cur.n}:${key}:${p.id}`; if (b.hitOnce.has(k) || !test(p)) continue;
    b.hitOnce.add(k);
    if (strike(c, b, p, pct, o)) { n++; try { o.onHit?.(p); } catch {} }
  }
  return n;
}
/** 스크립트가 붙잡아 두는 대역 엔티티(까마귀 · 허수아비): 아무도 못 치고, 맞은 횟수만 센다 */
function prop(c, id, at, name) {
  try {
    const e = c.dim.spawnEntity(id, at);
    e.addTag("rpg_b2"); e.addTag("b2_prop"); e.nameTag = name;
    e.addEffect("slowness", 20000000, { amplifier: 255, showParticles: false });
    return { e, id, name, pos: { ...at }, hp: hpOf(e)?.currentValue ?? 1 };
  } catch { return null; }
}
function propHit(o) {
  if (!valid(o.e)) return true;
  const h = hpOf(o.e);
  if (h && h.currentValue < o.hp - 0.01) { try { h.setCurrentValue(h.effectiveMax); } catch {} return true; }
  return false;
}
function propAgain(c, o) { const n = prop(c, o.id, o.pos, o.name); if (n) { o.e = n.e; o.hp = n.hp; } }
const propGone = (o) => { try { if (o && valid(o.e)) o.e.remove(); } catch {} };
/** 소환 몹: 한 번에 최대 4. 보스가 죽으면 40틱 뒤 사라짐 */
function summon(c, b, id, at, max = 4) {
  const L = (b.vars.adds ??= []);
  for (let i = L.length - 1; i >= 0; i--) if (!valid(L[i])) L.splice(i, 1);
  if (L.length >= max) return null;
  try { const g = ground(c.dim, at), e = c.dim.spawnEntity(id, g); L.push(e); FX4.dust(c.dim, g, "brown", 3, 12); return e; } catch { return null; }
}
function dismiss(b, delay = 1) { const L = b.vars.adds ?? []; b.vars.adds = []; later(delay, () => { for (const e of L) try { if (valid(e)) e.remove(); } catch {} }); }
/** 잡기: 붙잡힌 사람은 ticks 동안 못 움직이고, 그 사이 보스를 need 번 맞히면 풀린다 */
function grab(b, p, ticks, need, move) {
  if (b.vars.grab || p.typeId !== "minecraft:player") return;
  b.vars.grab = { p, id: p.id, n: 0, need, move, pending: true };
  try { p.addEffect("slowness", ticks + 4, { amplifier: 6, showParticles: false }); } catch {}
}
function letGo(c, b, freed) {
  const g = b.vars.grab; if (!g) return; b.vars.grab = null;
  try { g.p.removeEffect("slowness"); } catch {}
  if (freed) { posture(c, b, 10); FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 1.6 }, "gold", 2, 8); sound(c.dim, c.boss.location, "random.break", 0.9, 1, 24); }
}
/** tick 에서: 잡기 시작(붙들기 기술로 넘어감) · 풀림 · 기술이 끊기면 놓음 */
function tickGrab(c, b) {
  const g = b.vars.grab; if (!g) return;
  if (g.pending) { g.pending = false; if (!canStart(b) || !valid(g.p)) { letGo(c, b); return; } b.q = []; startMove(c, b, g.move); return; }
  if (!valid(g.p) || b.cur?.id !== g.move) letGo(c, b);
  else if (g.n >= g.need) letGo(c, b, true);
}
const hitGrab = (b, by) => { const g = b.vars.grab; if (g && by.id === g.id) g.n++; };

// ═════════ 4.8 역병 허수아비 왕 (db_ruined_village) — 「까마귀가 눈이다. 둘 다 떨어뜨리면 왕은 소리만 듣는다」 ═════════
// 까마귀 둘: 어깨(perch) → 까마귀 떼 동안 날아다님(air, 대역 엔티티 · 2타 또는 내리꽂힐 때 받아치기) → 떨어짐(down, 200틱 · 3페이즈 160틱)
// 장님(둘 다 down): 표적 대신 「마지막 소리 난 곳」을 친다(P4 · P1 만). 소리 = 걷기 · 달리기 · 구르기 · 착지 · 공격 · 회복 · 투사체. 웅크려 걷기는 조용함
// 허수아비: 밭에 2 + 추수로 2(최대 3). 3타에 쓰러짐. 왕이 자리를 바꾼다(보라 섬광, 진짜 발밑에 그림자)
const CROW = "rpg:m_vulture", STRAW = "rpg:m_scarecrow", RAT = "rpg:m_plague_rat", GHOST = "rpg:m_village_ghost";
const EARS = new Set();                                                          // 싸우는 중인 왕들 (투사체 소리용)
const crowsOf = (b) => (b.vars.crows ??= [{ side: -1, st: "perch", hits: 0 }, { side: 1, st: "perch", hits: 0 }]);
const eyes = (b) => crowsOf(b).filter((k) => k.st !== "down").length;
const blind = (b) => eyes(b) === 0;
const straws = (b) => (b.vars.scare ?? []).filter((o) => valid(o.e));
const noise = (b, at) => { b.vars.noise = { x: at.x, y: at.y, z: at.z }; };
const realOf = (c, b) => (b.vars.real && valid(b.vars.real) ? b.vars.real : c.target);
const caw = (c, pitch = 0.6) => sound(c.dim, c.boss.location, "mob.parrot.hurt", pitch, 1.2, 40);
/** 지금 그 사람이 보이나: 까마귀 둘 = 다 봄 · 하나 = 그 어깨 쪽 180° · 없음 = 못 봄 */
function sees(c, b, p) {
  const L = crowsOf(b).filter((k) => k.st === "perch"); if (!L.length || !p) return false; if (L.length > 1) return true;
  return angDiff(yawOf(toward(c.boss.location, p.location)), b.yaw) * L[0].side > -25;
}
function crowDown(c, b, k, at) {
  if (k.st === "down") return;
  const g = ground(c.dim, at ?? k.o?.pos ?? c.boss.location);
  k.st = "down"; k.hits = 0; k.until = now() + (b.phase >= 3 ? 160 : 200);
  if (k.o && valid(k.o.e)) { k.o.pos = g; try { k.o.e.teleport(g); k.o.e.nameTag = "§8떨어진 까마귀"; } catch {} } else { propGone(k.o); k.o = prop(c, CROW, g, "§8떨어진 까마귀"); }
  FX4.debris(c.dim, g, "feather", 2.5, 14); sound(c.dim, g, "mob.parrot.hurt", 1.3, 1.2, 32);
  if (blind(b)) { b.vars.ambushed = false; const p = realOf(c, b); noise(b, p ? p.location : c.boss.location); title(c.dim, c.boss.location, "", "§8까마귀가 모두 떨어졌다 — 왕은 소리만 듣는다", 40, 30); }
}
function tickCrows(c, b) {
  const t = now();
  for (const k of crowsOf(b)) {
    if (k.st === "down") { if (t >= k.until) { k.st = "perch"; propGone(k.o); k.o = null; caw(c, 0.8); } else if (k.o && !valid(k.o.e) && t % 20 === 0) propAgain(c, k.o); continue; }
    if (k.st !== "air") continue;
    if (b.cur?.id !== "S1") { k.st = "perch"; k.hits = 0; propGone(k.o); k.o = null; continue; }   // 떼가 끝났거나 끊김 → 어깨로
    if (!k.o) continue;
    if (propHit(k.o)) { noise(b, k.o.pos); if (++k.hits >= 2) { crowDown(c, b, k); continue; } if (!valid(k.o.e)) propAgain(c, k.o); FX4.debris(c.dim, k.o.pos, "feather", 1.5, 10); }
    try { if (valid(k.o.e)) k.o.e.teleport(k.o.pos); } catch {}
  }
}
/** 까마귀 하나가 내리꽂힘: 바닥 원 → 판정. 받아치면 그 까마귀가 떨어진다 (onParry 가 b.vars.dive 를 봄) */
function dive(c, b, k, at, ticks, pct, ok = () => true) {
  const g = shadow(c, at, 2.6, ticks, "white");
  sound(c.dim, g, "mob.parrot.hurt", 0.5, 1, 32);
  later(ticks, () => {
    if (!valid(c.boss) || k.st === "down" || !ok()) return;
    b.vars.dive = { k, t: now(), at: g };
    FX4.debris(c.dim, g, "feather", 2.6, 10); sound(c.dim, g, "mob.phantom.swoop", 1.2, 1, 32);
    for (const p of combatants(c.dim, g, 4)) if (dist2(p.location, g) <= 2.6) strike(c, b, p, pct, { tell: "white", strong: false, from: g });
    if (k.o) k.o.pos = { ...g, y: g.y + 0.9 };
  });
}
function addStraw(c, b, at) {
  const L = (b.vars.scare ??= []); if (straws(b).length >= 3) return;
  const o = prop(c, STRAW, ground(c.dim, at), "§6허수아비"); if (!o) return;
  o.left = 3; L.push(o); FX4.dust(c.dim, o.pos, "brown", 3, 12);
}
function tickStraws(c, b) {
  const L = b.vars.scare; if (!L?.length) return;
  for (const o of [...L]) {
    if (propHit(o)) {
      noise(b, o.pos);
      if (--o.left <= 0) { propGone(o); L.splice(L.indexOf(o), 1); FX4.debris(c.dim, o.pos, "leaf", 3, 14); sound(c.dim, o.pos, "dig.grass", 0.7, 1.2, 24); continue; }
      if (!valid(o.e)) propAgain(c, o);
    }
    if (now() % 10 === 0) try { o.e.teleport(o.pos); } catch {}
  }
}
function hear(c, b) {
  const ear = (b.vars.ear ??= new Map()), t = now();
  for (const p of combatants(c.dim, c.boss.location, 32)) {
    const l = p.location, e = ear.get(p.id) ?? { x: l.x, z: l.z, loud: -999, air: false };
    const sp = Math.hypot(l.x - e.x, l.z - e.z);
    let sneak = false, onG = true; try { sneak = !!p.isSneaking; onG = p.isOnGround !== false; } catch {}
    if ((!sneak && sp > 0.15) || sp > 0.5 || (e.air && onG)) { e.loud = t; noise(b, l); }      // 걷기 · 달리기 / 구르기 / 착지
    e.x = l.x; e.z = l.z; e.air = !onG; ear.set(p.id, e);
  }
}
try {
  world.afterEvents.projectileHitBlock?.subscribe((ev) => {                      // 눈덩이 · 화살이 떨어진 곳도 소리
    try { for (const b of EARS) { if (now() - b.seen > 100) { EARS.delete(b); continue; } const at = ev.location, n = b.vars.at; if (n && dist2(at, n) < 32) noise(b, at); } } catch {}
  });
} catch {}
function pool(c, b, g) {
  fx(c.dim, "disc", "fill_green", { ...g, y: g.y + 0.03 }, { size: 6, dur: 120 }); FX4.splat(c.dim, g, "venom", 6, 120);
  for (let k = 0; k < 120; k += 10) later(k + 1, () => {
    if (!valid(c.boss)) return;
    try { for (const e of c.dim.getEntities({ location: g, maxDistance: 3, excludeTags: ["b2_prop"], excludeTypes: ["rpg:db_ruined_village", "rpg:fx"] })) { e.addEffect("poison", 40, { amplifier: 1, showParticles: false }); if (b.phase >= 2) e.addEffect("nausea", 80, { amplifier: 0, showParticles: false }); } } catch {}
  });
}
const aimBlind = (c, b) => { if (c.target?.id === "noise") turnTo(c, b, c.target.location); };

defineBoss2("db_ruined_village", {
  radius: 0.7, height: 3.6, rest: [14, 10, 8],
  moves: {
    GL: { name: "미끄러지듯 접근", tell: "none", chain: true, anim: "idle", wu: 2, act: 20, link: 2, rec: 10,        // 치마를 끌며 0.2블록/틱
      onWu: aimBlind,
      onAct(c, b) { const p = c.target; if (!p) return; const l = c.boss.location, go = Math.min(4, Math.max(0, dist2(l, p.location) - 3)); if (go > 0.3) glide(c, b, P(l, toward(l, p.location), go), 20); } },
    W: { name: "흔들흔들", tell: "none", chain: true, anim: "idle", wu: 2, act: 20, link: 2, rec: 10,                 // 낫을 늘어뜨리고 옆으로 0.1블록/틱
      onAct(c, b) { const l = c.boss.location, d = dirOf(b.yaw + (Math.random() < 0.5 ? 90 : -90)); glide(c, b, P(l, d, 2), 20); caw(c, 1.4); } },
    SW: { name: "허수아비 바꿔치기", tell: "purple", anim: "cast", wu: 12, act: 2, link: 3, rec: 10,
      onWu(c) { sound(c.dim, c.boss.location, "dig.grass", 0.6, 1.4, 40); },
      onAct(c, b) {
        const boss = c.boss, p = realOf(c, b), l = { ...boss.location }; if (!p) return;
        let pick = null, best = 99; for (const o of straws(b)) { const d = dist2(o.pos, p.location); if (d < best && dist2(o.pos, l) < 40) { best = d; pick = o; } }
        if (!pick) { glide(c, b, P(l, toward(l, p.location), Math.min(4, Math.max(0, dist2(l, p.location) - 3))), 6); return; }
        const to = { ...pick.pos }; pick.pos = ground(c.dim, l);
        try { pick.e.teleport(pick.pos); boss.teleport(to); } catch {}
        b.yaw = yawOf(toward(to, p.location)); try { boss.setRotation({ x: 0, y: b.yaw }); } catch {}
        FX.burst(c.dim, l, "purple", 3, 10); FX.burst(c.dim, to, "purple", 3, 10); sound(c.dim, to, "dig.grass", 0.6, 1.4, 40);
        fx(c.dim, "disc", "fill_purple", { ...to, y: to.y + 0.03 }, { size: 2.2, dur: 30 });           // 진짜는 그림자가 있다
      } },
    P1: { name: "낫 휘두르기", tell: "white", strong: true, melee: true, anim: "strike", lead: 8, wu: 18, act: 5, link: 6, rec: 22,   // 발목 높이 반원: 점프로 넘는다
      onWu(c, b) { aimBlind(c, b); sound(c.dim, c.boss.location, "dig.gravel", 0.5, 1.2, 32); },
      onAct(c, b, cur) {
        FX.arc(c.dim, cur.at, cur.dir, "white", 5.7, 6); sound(c.dim, cur.at, "item.trident.throw", 0.6, 1, 32);
        const low = (p) => inShape(p, ["cone", 5.7, 180], cur.at, cur.dir) && p.location.y - cur.at.y < 0.6;
        sweep(c, b, cur, "a", low, 15, { kb: 0.8 });
        later(1, () => { if (b.cur === cur) sweep(c, b, cur, "a", low, 15, { kb: 0.8 }); });
      } },
    P2: { name: "되돌려 올려베기", tell: "white", melee: true, chain: true, anim: "strike", wu: 10, act: 4, link: 6, rec: 24,
      hits: [{ t: 0, len: 4, shape: ["cone", 5.2, 120], dmg: 12, kb: 0.9, up: 0.5, fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 2.5, y: at.y + 1.6, z: at.z + d.z * 2.5 }, d, "white", 4) }] },
    P3: { name: "낫 끌어당기기", tell: "white", anim: "strike", wu: 14, act: 4, link: 5, rec: 18,                     // 맞으면 2블록 끌려옴. 막고 있어도 끌림
      hits: [{ t: 0, len: 4, shape: ["line", 6.7, 1.2], dmg: 8,
        fx: (c, at, d) => { FX.slash(c.dim, { x: at.x + d.x * 5, y: at.y + 1.2, z: at.z + d.z * 5 }, d, "white", 3); for (const p of combatants(c.dim, at, 9)) if (inShape(p, ["line", 6.7, 1.2], at, d)) try { let g = false; try { g = p.hasTag("bw_guard"); } catch {} if (g) p.applyKnockback(-d.x, -d.z, 1.1, 0.15); } catch {} },
        onHit: (c, b, p) => { const d = toward(p.location, c.boss.location); try { p.applyKnockback(d.x, d.z, 1.1, 0.15); } catch {} } }] },
    P4: { name: "짚더미 내려찍기", tell: "white", strong: true, melee: true, anim: "slam", lead: 10, wu: 22, act: 3, rec: 30,   // 낫이 박힌다: 회수 중 자세 피해 ×2
      onWu: aimBlind,
      hits: [{ t: 0, len: 3, shape: ["line", 5.7, 1.5], dmg: 16, kb: 1.0, fx: (c, at, d) => { const g = P(at, d, 4); FX4.dust(c.dim, g, "brown", 5, 14); shake(c.dim, g, 0.5, 0.4, 24); sound(c.dim, g, "random.anvil_land", 0.5, 1, 40); } }] },
    BACK: { name: "자루 뒤찌르기", tell: "white", noTurn: true, anim: "strike", wu: 10, act: 3, rec: 14,              // 뒤잡기 반응: 까마귀가 울고, 돌아보지 않은 채 뒤로 찌름
      onWu(c) { caw(c, 1.0); },
      onAct(c, b, cur) { cur.dir = dirOf(b.yaw + 180); },
      hits: [{ t: 0, len: 3, shape: ["line", 3.7, 1.6], dmg: 7, kb: 1.0 }] },
    S1: { name: "까마귀 떼", tell: "none", anim: "cast", wu: 12, act: 48, rec: 14,                                   // 둘이 번갈아 4번(9틱 간격, 예고 12틱). 하나뿐이면 2번
      onWu(c) { caw(c, 0.6); },
      onAct(c, b, cur) {
        const flock = crowsOf(b).filter((k) => k.st === "perch"), l = c.boss.location; if (!flock.length) return;
        b.vars.s1cd = now() + 160;
        for (const k of flock) { k.st = "air"; k.hits = 0; propGone(k.o); k.o = prop(c, CROW, { x: l.x + k.side * 1.5, y: l.y + 3, z: l.z }, "§8까마귀"); }
        for (let i = 0; i < 4; i++) later(i * 9 + 1, () => {
          if (!valid(c.boss) || b.cur !== cur || (flock.length === 1 && i % 2)) return;
          const k = flock[i % flock.length].st === "air" ? flock[i % flock.length] : flock.find((x) => x.st === "air"), p = realOf(c, b);
          if (k && p && valid(p)) dive(c, b, k, p.location, 12, 7, () => b.cur === cur);
        });
      } },
    S2: { name: "역병 웅덩이", tell: "none", anim: "cast", wu: 18, act: 2, rec: 16,                                   // 낙하 원 r3 ×2 → 웅덩이 6초(독 II, 2페이즈부터 구역질도). 몹도 중독
      onWu(c, b, cur) {
        const p = realOf(c, b); if (!p) return; const d = dirOf(rand(0, 360)), n = cur.wuEnd - now() + 4;
        sound(c.dim, c.boss.location, "bucket.fill_water", 0.6, 1.2, 32);
        for (const at of [p.location, P(p.location, d, 4)]) fall(c, b, at, 3, n, 9, { color: "green", effects: [["poison", 60, 1]], onLand: (g) => { FX.burst(c.dim, g, "green", 5, 10); sound(c.dim, g, "random.splash", 0.7, 1, 32); pool(c, b, g); } });
      } },
    S3: { name: "추수", tell: "none", armor: true, anim: "roar", wu: 22, act: 2, rec: 18,                             // 허수아비 2(최대 3) + 역병 쥐 2, 2페이즈부터 마을 원혼 1
      onWu(c) { shake(c.dim, c.boss.location, 0.3, 1.0, 32); sound(c.dim, c.boss.location, "dig.grass", 0.5, 1.4, 40); },
      onAct(c, b) {
        const l = c.boss.location, p = realOf(c, b), o = p ? p.location : l, a = rand(0, 360);
        b.vars.s3cd = now() + 400;
        for (const k of [0, 180]) addStraw(c, b, P(o, dirOf(a + k), 6));
        for (const k of [90, 270]) summon(c, b, RAT, P(l, dirOf(b.yaw + k), 2.5));
        if (b.phase >= 2) summon(c, b, GHOST, P(l, dirOf(b.yaw + 180), 3));
      } },
    U: { name: "까마귀 폭풍", tip: "멈추지 마세요", title: true, tell: "red", strong: true, anim: "roar", lead: 20, wu: 40, act: 100, rec: 40,   // 6파 14틱. 웅크려 걸으면 3파째부터 1블록 빗나감
      onWu(c) { caw(c, 0.4); later(20, () => caw(c, 0.5)); },
      onAct(c, b, cur) {
        for (let w = 0; w < 6; w++) later(w * 14 + 1, () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          caw(c, 0.5 + w * 0.05);
          for (const p of combatants(c.dim, cur.at, 40).slice(0, 8)) {
            let at = p.location, quiet = false; try { quiet = !!p.isSneaking; } catch {}
            if (w >= 2 && quiet) at = P(at, dirOf(rand(0, 360)), 4.2);                               // 원 가장자리가 1블록 비켜남
            fall(c, b, at, 3.2, 14, 12, { tell: "red", strong: true, color: "red", onLand: (g) => { FX.rain(c.dim, g, "feather_white", 10, 2.4, 6); FX4.debris(c.dim, g, "feather", 4, 12); sound(c.dim, g, "mob.phantom.swoop", 0.8, 1, 32); } });
          }
        });
      },
      onRec(c, b) { for (const k of crowsOf(b)) crowDown(c, b, k, P(c.boss.location, dirOf(b.yaw + k.side * 90), 2.5)); } },   // 까마귀가 모두 지쳐 땅에
  },
  combos: {
    1: [
      { seq: ["P1", "P2"], max: 5.5, w: 3 },
      { seq: ["P3", "P1"], min: 3, max: 7.5, w: 3 },
      { seq: ["S1"], min: 4, w: 2, when: (c, b) => eyes(b) > 0 && now() >= (b.vars.s1cd ?? 0) },
      { seq: ["S2", "P4"], w: 2 },
      { seq: ["W", "P3", "P1"], min: 4, max: 8 },
      { seq: ["GL", "GL", "P3"], min: 8 },
      { seq: ["SW", "P3"], min: 10, w: 2, when: (c, b) => straws(b).length > 0 },
    ],
    2: [
      { seq: ["SW", "P4"], min: 3, w: 3, when: (c, b) => straws(b).length > 0 },
      { seq: ["P1", "P2", { m: "P1", d: 8 }], max: 5.5, w: 3 },
      { seq: ["S3", "S1"], w: 2, when: (c, b) => now() >= (b.vars.s3cd ?? 0) },
      { seq: ["P3", "P1"], min: 3, max: 7.5, w: 2 },
      { seq: ["S2", "P4"] },
      { seq: ["GL", "GL", "P3"], min: 8 },
    ],
    3: [
      { seq: ["P3", "P1", "P2"], max: 7.5, w: 3 },
      { seq: ["S2", "SW", "P1"], w: 2, when: (c, b) => straws(b).length > 0 },
      { seq: ["P1", { m: "P2", d: 8 }], max: 5.5, w: 2 },                                             // 지연기
      { seq: ["S1"], min: 4, when: (c, b) => eyes(b) > 0 && now() >= (b.vars.s1cd ?? 0) },
      { seq: ["S2", "P4"] },
      { seq: ["GL", "GL", "P3"], min: 8 },
    ],
  },
  reactions: {
    guard: { seq: ["P3", "P1"], after: 30, cd: 120 },
    behind: { seq: (c, b) => (sees(c, b, realOf(c, b)) ? ["BACK"] : null), after: 40, cd: 60 },         // 못 보면 기습 허용
    far: { seq: (c, b) => (eyes(b) > 0 ? ["S1"] : ["GL", "GL"]), after: 100, cd: 160 },
    flee: { seq: (c, b) => (straws(b).length ? ["SW", "P4"] : ["GL", "GL", "P3"]), after: 1, cd: 120 },
  },
  tick(c, b) {
    const real = c.target && valid(c.target) ? c.target : null, t = now(), l = c.boss.location;
    b.vars.real = real; b.vars.at = l; EARS.add(b);
    if (!real) { if (t % 100 === 0) { for (const o of b.vars.scare ?? []) propGone(o); b.vars.scare = []; for (const k of crowsOf(b)) { propGone(k.o); k.o = null; k.st = "perch"; } dismiss(b); b.vars.field = 0; } return; }
    if (!b.vars.field) { b.vars.field = 1; for (const a of [90, -90]) addStraw(c, b, P(l, dirOf(b.yaw + a), 7)); }   // 밭에 원래 서 있는 허수아비
    hear(c, b); tickCrows(c, b); tickStraws(c, b);
    const who = drank(c, b);                                                       // 회복: 마시는 소리는 장님에게도 들린다. 눈이 있으면 까마귀 하나가 바로 내리꽂힘
    if (who) { noise(b, who.location); const k = crowsOf(b).find((x) => x.st === "perch"); if (k && b.cur?.id !== "S1") dive(c, b, k, who.location, 9, 7); }
    // 장님(또는 한쪽 눈의 사각): 표적 대신 마지막 소리 난 곳
    const dark = blind(b);
    if (dark || !sees(c, b, real)) {
      const n = b.vars.noise ?? real.location, ghost = { id: "noise", typeId: "noise", location: n, isValid: () => true };
      if (!(b.cur?.id === "S1" || b.cur?.id === "U")) c.target = ghost;
      if (dark && idle(b) && !ultDue(b)) { const d = dist2(n, l); b.q = d > 5.5 ? [{ m: "GL" }] : [{ m: d < 4.5 && Math.random() < 0.5 ? "P1" : "P4" }]; }
    }
  },
  onHurt(c, b, by, damage) {
    const e = b.vars.ear?.get(by.id), quiet = !e || now() - e.loud > 30;
    const behind = Math.abs(angDiff(yawOf(toward(c.boss.location, by.location)), b.yaw)) > 120;
    noise(b, by.location); if (e) e.loud = now();                                  // 공격은 소리
    if (blind(b) && !b.vars.ambushed && behind && quiet) {                         // 기습: 피해 ×1.5, 자세 ×3
      b.vars.ambushed = true; bonus(c, damage, 0.5); FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 2 }, "gold", 3, 10); sound(c.dim, c.boss.location, "random.orb", 0.6, 1, 24);
      return 3;
    }
    return b.cur?.id === "P4" && b.mode === "rec" ? 2 : 1;
  },
  onParry(c, b) { const d = b.vars.dive; if (d && now() - d.t <= 3) { b.vars.dive = null; crowDown(c, b, d.k, d.at); } },
  onDeath(c, b) { EARS.delete(b); for (const o of b.vars.scare ?? []) propGone(o); for (const k of b.vars.crows ?? []) propGone(k.o); dismiss(b, 40); },
});

// ═════════ 4.9 모래 전갈 여왕 세라크 (db_out_desert) — 「독침을 쳐내면 꼬리가 땅에 박힌다 — 잘라라」 ═════════
// 독 표식: 독침 · 집게에 맞으면 +1(10초, 3페이즈 14초). 3이면 마비 20틱 + 여왕의 독침 찌르기(예비 36 — 풀리고 16틱 안에 피한다)
// 꼬리: P3 · P4 셋째 · 뒤 내리찍기를 받아치면 40틱 박힘. 박힌 동안 맞은 만큼 내구(강타 6대분)가 깎이고 0이면 잘림 → 독 · P3 · P4 없음
// 알 주머니: 그로기 · 땅속 돌진 회수(반쯤 묻힘) 중 8대면 터짐 → 새끼 부르기 없음
const SCORP = "rpg:m_sand_scorpion", SCARAB = "rpg:m_scarab";
const tail = (c, b) => !b.vars.cut, noTail = (c, b) => !!b.vars.cut;
const hugged = (c, b) => (b.vars.close ?? 0) >= 50;
function venom(c, b, p) {
  if (b.vars.cut || p.typeId !== "minecraft:player") return;
  const M = (b.vars.venom ??= new Map()), t = now(), v = M.get(p.id), n = (v && v.until > t ? v.n : 0) + 1;
  if (n < 3) { M.set(p.id, { n, until: t + (b.phase >= 3 ? 280 : 200) }); try { p.onScreenDisplay.setActionBar(`§2독 ${"●".repeat(n)}${"○".repeat(3 - n)}`); } catch {} return; }
  M.delete(p.id); b.vars.para = t + 60; b.q = [];                                // 마비: 하던 연계는 버린다
  try { p.addEffect("slowness", 20, { amplifier: 6, showParticles: false }); p.addEffect("weakness", 20, { amplifier: 3, showParticles: false }); p.onScreenDisplay.setActionBar("§2§l마비!"); } catch {}
  FX.burst(c.dim, p.location, "green", 2.5, 10);
}
function cutTail(c, b) {
  b.vars.cut = true; b.vars.venom = new Map();
  const l = c.boss.location; FX4.splat(c.dim, l, "venom", 5, 60); FX4.debris(c.dim, l, "bone", 4, 16); sound(c.dim, l, "mob.spider.death", 0.6, 1.4, 48); shake(c.dim, l, 0.6, 0.5, 32);
  title(c.dim, l, "", "§6독침이 잘렸다!", 40, 30); posture(c, b, 25);
}
/** 꼬리로 찍기: 판정 5틱 전의 표적 자리(꼬리가 닿는 7.5블록 안)를 찍는다 */
const stab = (wu, o = {}) => ({
  name: "독침 연타", tell: "white", melee: true, anim: "strike", lead: 6, wu, act: 2, link: 2, rec: 20, ...o,
  onWu(c, b, cur) { later(Math.max(1, cur.wuEnd - now() - 5), () => { if (b.cur === cur) pin(c, b, cur); }); },
  onAct(c, b, cur) { if (!cur.ctx.at) pin(c, b, cur); },
  hits: [{ t: 0, len: 2, at: "ctx", shape: ["circle", 1.4], dmg: 7, onHit: o.last ? venom : undefined, fx: (c, at) => { FX4.dust(c.dim, at, "brown", 2.8, 10); sound(c.dim, at, "dig.sand", 0.7, 1.2, 24); } }],
});
function pin(c, b, cur) {
  const p = b.fixed && valid(b.fixed) ? b.fixed : c.target, l = c.boss.location;
  const to = p ? p.location : P(l, dirOf(b.yaw), 3), d = Math.min(7.5, dist2(l, to));
  cur.ctx.at = ground(c.dim, P(l, toward(l, to), d, to.y));
}
const claw = (side, wu, o = {}) => ({
  name: "집게 협공", tell: "white", melee: true, anim: "strike", wu, act: 4, link: 4, rec: 18, ...o,
  onAct(c, b, cur) { cur.dir = dirOf(b.yaw + side * 30); },
  hits: [{ t: 0, len: 4, shape: ["cone", 4.75, 100], dmg: 9, kb: 0.6, onHit: o.poison ? venom : undefined, fx: (c, at, d) => FX.claw(c.dim, P(at, d, 2.6), d, "gold", 4, 8) }],
});
/** 땅속 돌진: 모래 물결 n개(3틱 간격, 표적을 따라감) → 마지막 자리에서 솟음 */
const burrow = (n) => ({
  name: "땅속 돌진", tell: "none", armor: true, anim: "slam", lead: 10, wu: 16, act: n * 3 + 14, rec: 22,
  onWu(c, b, cur) {
    const l = c.boss.location, p = c.target; sound(c.dim, l, "dig.sand", 0.5, 1.4, 40); FX.smoke(c.dim, l, "sand", 5, 16);
    if (p) { const d = toward(l, p.location), g = ground(c.dim, l); fx(c.dim, "line", "line_gold", g, { size: 2.2, len: Math.min(24, dist2(l, p.location) + 2), dur: cur.wuEnd - now(), yaw: yawOf(d) }); }
  },
  onAct(c, b, cur) {
    const boss = c.boss; let pos = { ...boss.location }; cur.ctx.at = pos;
    try { boss.addEffect("invisibility", n * 3 + 9, { showParticles: false }); } catch {}
    for (let k = 0; k < n; k++) later(k * 3 + 1, () => {
      if (!valid(boss) || b.cur !== cur) return;
      const p = b.fixed && valid(b.fixed) ? b.fixed : c.target, to = p && valid(p) ? p.location : pos;
      pos = ground(c.dim, P(pos, toward(pos, to), Math.min(2.4, dist2(pos, to)), to.y)); cur.ctx.at = pos;
      fall(c, b, pos, 2.2, 9, 8, { color: "gold", onLand: (g) => { FX4.dust(c.dim, g, "brown", 4.4, 10); sound(c.dim, g, "dig.sand", 0.8, 0.8, 24); } });
      glide(c, b, pos, 3);
    });
    later(n * 3, () => { if (valid(boss) && b.cur === cur) shadow(c, cur.ctx.at, 3, 9, "gold"); });
  },
  onBreak(c) { try { c.boss.removeEffect("invisibility"); } catch {} },
  hits: [{ t: n * 3 + 9, len: 3, at: "ctx", shape: ["circle", 3], dmg: 13, strong: true, kb: 1.3, up: 0.5, fx: (c, at) => { impact(c, at, 3, "gold", "dig.sand", 0.5); FX.smoke(c.dim, at, "sand", 6, 16); } }],
});
/** 모래 폭풍의 그늘: 기둥 셋의 바람 반대편(폭 2.5 · 길이 4) + 여왕 몸 뒤 */
function shaded(c, b, p) {
  const w = b.vars.wind; if (!w) return false;
  for (const s of b.vars.pillars ?? []) if (inShape(p, ["line", 4.6, 2.5], s, w)) return true;
  return inShape(p, ["line", 5.25, 2.5], c.boss.location, w);
}

defineBoss2("db_out_desert", {
  radius: 1.25, height: 3.6, rest: [14, 10, 8],
  moves: {
    SS: { name: "옆걸음질", tell: "none", chain: true, anim: "idle", wu: 2, act: 15, link: 2, rec: 10,                // 게처럼 0.2블록/틱
      onAct(c, b) { glide(c, b, P(c.boss.location, dirOf(b.yaw + (Math.random() < 0.5 ? 90 : -90)), 3), 15); } },
    P1: claw(1, 14),
    P1b: claw(-1, 8, { chain: true, poison: true, link: 6 }),
    P1c: claw(1, 8, { chain: true, link: 6 }),                                     // 꼬리가 잘린 뒤 늘어나는 셋째 타
    P2: { name: "집게 잡기", tell: "red", strong: true, melee: true, anim: "slam", lead: 10, wu: 24, act: 4, rec: 24,   // 잡히면 20틱 안에 풀어야 함 — 못 풀면 독침
      hits: [{ t: 0, len: 4, shape: ["cone", 4.05, 90], dmg: 8, strong: false, onHit: (c, b, p) => grab(b, p, 22, 2, "HOLD"), fx: (c, at, d) => { FX.claw(c.dim, P(at, d, 2.4), d, "red", 4, 8); sound(c.dim, at, "random.anvil_land", 1.4, 0.8, 32); } }] },
    HOLD: { name: "집게 잡기", tell: "none", noTurn: true, anim: "strike", lead: 6, wu: 2, act: 22, rec: 18,
      onAct(c, b, cur) {
        later(18, () => {
          const g = b.vars.grab; if (!g || b.cur !== cur || !valid(g.p)) return;
          b.vars.grab = null;
          if (dist2(g.p.location, c.boss.location) <= 7 && strike(c, b, g.p, 14, { tell: "red", strong: true, kb: 1.0 })) { venom(c, b, g.p); FX.burst(c.dim, g.p.location, "green", 3, 10); }
        });
      } },
    P3: { name: "독침 찌르기", tell: "white", anim: "strike", lead: 6, wu: 20, act: 4, rec: 22,                       // 받아치면 꼬리가 박힌다
      onWu(c, b) { const l = c.boss.location; FX.orb(c.dim, P(l, dirOf(b.yaw), -0.5, l.y + 3.6), "poison", 1.2, 20); sound(c.dim, l, "mob.spider.say", 0.5, 1.2, 32); },
      hits: [{ t: 0, len: 4, shape: ["line", 8.25, 1.6], dmg: 14, kb: 0.8, onHit: venom, fx: (c, at, d) => fx(c.dim, "beam", "beam_poison", { x: at.x, y: at.y + 1.4, z: at.z }, { size: 1.2, len: 8.25, dur: 5, mode: 5, yaw: yawOf(d) }) }] },
    P4a: stab(14, { link: 2 }),
    P4b: stab(10, { chain: true, link: 2 }),
    P4c: stab(10, { chain: true, last: true, lead: 9 }),                           // 셋째만 꼬리가 높이
    BK: stab(10, { name: "꼬리 내리찍기", melee: false, last: true, noTurn: true, rec: 16 }),   // 뒤잡기 반응: 뒤는 꼬리의 영역
    STUCK: { name: "박힌 꼬리", tell: "none", noTurn: true, anim: "slam", lead: 2, wu: 2, act: 40, rec: 10,
      onAct(c) { const l = c.boss.location; FX4.dust(c.dim, l, "brown", 6, 14); sound(c.dim, l, "random.anvil_land", 0.7, 1.2, 40); shake(c.dim, l, 0.4, 0.4, 24); } },
    P5: { name: "다리 짓밟기", tell: "white", anim: "slam", wu: 12, act: 8, rec: 14,
      hits: [{ t: 0, len: 8, shape: ["ring", 1.0, 4.75, 3], dmg: 8, kb: 1.1, fx: (c, at) => { for (const k of [0, 3, 6]) later(k + 1, () => { FX4.dust(c.dim, at, "brown", 9, 8); sound(c.dim, at, "dig.sand", 0.5, 1.2, 24); }); shake(c.dim, at, 0.4, 0.5, 24); } }] },
    S1: burrow(8),
    S1L: burrow(10),                                                               // 2페이즈부터 물결 10
    S2: { name: "새끼 부르기", tell: "none", armor: true, anim: "roar", wu: 20, act: 2, rec: 18,                      // 새끼 전갈 2 + 풍뎅이 1
      onWu(c) { sound(c.dim, c.boss.location, "mob.spider.say", 1.5, 1.4, 40); },
      onAct(c, b) { const l = c.boss.location; b.vars.s2cd = now() + 500; b.vars.callNow = 0; for (const [id, a] of [[SCORP, 120], [SCORP, 240], [SCARAB, 180]]) summon(c, b, id, P(l, dirOf(b.yaw + a), 3)); } },
    U: { name: "모래 폭풍", tip: "기둥 뒤 그늘로", title: true, tell: "red", strong: true, anim: "roar", lead: 30, wu: 60, act: 20, rec: 30,
      onWu(c, b) {
        const l = ground(c.dim, c.boss.location), w = dirOf(rand(0, 360)), yaw = yawOf(w), side = { x: w.z, y: 0, z: -w.x };
        b.vars.wind = w; b.vars.pillars ??= [60, 180, 300].map((a) => ground(c.dim, P(l, dirOf(a), 7)));          // 사암 기둥 자리는 싸움 내내 같다
        for (const s of b.vars.pillars) { FX.model(c.dim, "boulder", "stone", s, { size: 2.2, dur: 84, mode: 3 }); FX.spike(c.dim, s, "rock", 3, 84); fx(c.dim, "line", "line_gold", { ...s, y: s.y + 0.03 }, { size: 2.5, len: 4.6, dur: 62, yaw }); }
        for (const k of [-8, 0, 8]) for (const t0 of [1, 20, 40]) later(t0, () => { if (valid(c.boss) && b.cur?.id === "U") fx(c.dim, "line", "linefill_gold", P(P(l, w, -16), side, k), { size: 1.2, len: 32, dur: 20, mode: 5, yaw }); });   // 모래가 바람 방향으로 흐른다
        sound(c.dim, l, "mob.ravager.roar", 0.6, 1.6, 64);
      },
      onAct(c, b, cur) {
        const l = c.boss.location, w = b.vars.wind;
        FX.tornado(c.dim, l, "sand", 14, 12, 20); FX.smoke(c.dim, l, "sand", 12, 20); shake(c.dim, l, 0.8, 1.0, 48); sound(c.dim, l, "mob.wither.shoot", 0.5, 1.6, 64);
        fx(c.dim, "beam", "beam_sand", P(l, w, -20, l.y + 1.5), { size: 6, len: 40, dur: 14, mode: 5, yaw: yawOf(w) });
        sweep(c, b, cur, "u", (p) => !shaded(c, b, p), 30, { tell: "red", strong: true, kb: 1.6 });
      },
      onEnd(c, b) { b.vars.wind = null; if (!b.vars.cut && combatants(c.dim, c.boss.location, 5.5).length) b.q = [{ m: "BK" }]; } },   // 여왕 뒤에 숨었으면 꼬리가 온다
  },
  combos: {
    1: [
      { seq: ["P1", "P1b", "P3"], max: 5.5, w: 3, when: tail },
      { seq: ["S1", "P1", "P1b"], min: 5, w: 2 },
      { seq: ["P4a", "P4b", "P4c"], max: 6.5, w: 2, when: tail },
      { seq: ["P1", "P1b", { m: "P2", d: 12 }], max: 5.5, w: 2 },
      { seq: ["SS", "P3"], min: 4, max: 9, w: 2, when: tail },
      { seq: ["P1", "P1b", "P1c"], max: 5.5, w: 3, when: noTail },
      { seq: ["P5", "P2"], max: 5, w: 3, when: noTail },
      { seq: ["P5"], max: 5, w: 6, when: hugged },
    ],
    2: [
      { seq: ["S1L", "P2"], min: 4, w: 3 },                                        // 솟자마자 잡기
      { seq: ["P3", "P4a", "P4b", "P4c"], max: 7, w: 3, when: tail },
      { seq: ["S2", "P1", "P1b"], w: 2, when: (c, b) => !b.vars.eggsOut && now() >= (b.vars.s2cd ?? 0) },
      { seq: ["P1", "P1b", { m: "P2", d: 12 }], max: 5.5, w: 2 },
      { seq: ["P1", "P1b", "P1c"], max: 5.5, w: 3, when: noTail },
      { seq: ["P5", "P2"], max: 5, w: 3, when: noTail },
      { seq: ["P5"], max: 5, w: 6, when: hugged },
    ],
    3: [
      { seq: ["P1", "P1b", "P1", "P1b", { m: "P3", d: 8 }], max: 5.5, w: 3, when: tail },   // 지연기
      { seq: ["S1L", { m: "S1L", d: 10 }], min: 4, w: 2 },
      { seq: ["P4a", "P4b", "P4c", "P2"], max: 6.5, w: 2, when: tail },
      { seq: ["P1", "P1b", { m: "P2", d: 12 }], max: 5.5 },
      { seq: ["P1", "P1b", "P1c", "P1"], max: 5.5, w: 3, when: noTail },
      { seq: ["P5", "P2"], max: 5, w: 3, when: noTail },
      { seq: ["P5"], max: 5, w: 6, when: hugged },
    ],
  },
  reactions: {
    guard: { seq: ["P2"], after: 30, cd: 120 },
    behind: { seq: (c, b) => (b.vars.cut ? ["P5"] : ["BK"]), after: 40, cd: 60 },
    far: { seq: (c, b) => [b.phase >= 2 ? "S1L" : "S1"], after: 100, cd: 160 },
    flee: { seq: (c, b) => [b.phase >= 2 ? "S1L" : "S1"], after: 1, cd: 120 },      // 땅속으로 들어가 도망친 사람 자리에서 솟는다
  },
  tick(c, b) {
    const p = c.target, t = now();
    if (!p) { if (t % 100 === 0) { dismiss(b); letGo(c, b); } return; }
    b.vars.close = dist2(p.location, c.boss.location) < 4.2 ? (b.vars.close ?? 0) + 1 : 0;
    tickGrab(c, b);
    const who = drank(c, b);
    if (idle(b) && !ultDue(b)) {
      if (b.vars.para && !b.vars.cut) { if (t <= b.vars.para) b.q = [{ m: "P3", d: 16 }]; b.vars.para = 0; }   // 마비 → 독침 찌르기(예비 36틱: 풀린 뒤 피할 수 있다)
      else if (b.vars.callNow && !b.vars.eggsOut) b.q = [{ m: "S2" }];                                   // 60%: 새끼 부르기 한 번 즉시
      else if (who && !b.vars.cut) b.q = [{ m: "P3", d: -4 }];                                           // 회복 → 독침 찌르기(예비 16)
    }
  },
  onHurt(c, b, by, damage, lvl) {
    hitGrab(b, by);
    if (b.cur?.id === "STUCK" && !b.vars.cut) {                                    // 박힌 꼬리: 강타 6대분
      b.vars.tail = (b.vars.tail ?? 6) - (lvl >= 3 ? 1 : 0.5);
      FX4.debris(c.dim, c.boss.location, "bone", 2, 8);
      if (b.vars.tail <= 0) cutTail(c, b);
    } else if (!b.vars.eggsOut && (b.mode === "groggy" || ((b.cur?.id === "S1" || b.cur?.id === "S1L") && b.mode === "rec"))) {   // 등이 낮다: 알 주머니
      b.vars.eggs = (b.vars.eggs ?? 8) - 1;
      if (b.vars.eggs <= 0) { b.vars.eggsOut = true; b.vars.callNow = 0; const l = c.boss.location; FX4.splat(c.dim, l, "venom", 4, 40); sound(c.dim, l, "mob.turtle_baby.born", 0.6, 1.4, 32); title(c.dim, l, "", "§6알 주머니가 터졌다!", 40, 30); }
    }
    return 1;
  },
  onParry(c, b) {
    if (b.vars.cut || !b.cur || !canStart(b) || !["P3", "P4c", "BK"].includes(b.cur.id)) return;
    b.q = []; startMove(c, b, "STUCK");                                            // 독침이 땅에 박힘 (40틱)
  },
  onPhase(c, b, to) { if (to === 2) b.vars.callNow = 1; },
  onGroggy(c, b) { letGo(c, b); },
  onDeath(c, b) { dismiss(b, 40); const g = b.vars.grab; if (g) try { g.p.removeEffect("slowness"); } catch {} },
});

// ═════════ 4.10 굶주린 백곰 흰이빨 (db_out_snow) — 「무거운 놈을 깨진 얼음 위로 꾀어라」 ═════════
// 얼음판: 싸움이 시작된 자리를 가운데로 12×12, 3×3 칸(칸 4블록). 칸마다 금 0 → 1 → 2(구멍, 200틱 뒤 다시 얾)
//   금 +1: 덮치기 · 일어서 내려찍기 착지, 고드름. 금 1단계 칸에 곰이 착지하면 깨지고 빠진다(100틱 허우적: 자세 피해 ×2 · 피해 ×1.5 → 나와서 얼음 포효)
//   블록은 바꾸지 않는다: 금 · 구멍 · 테두리를 바닥 효과로만 보여 줌
const CELL = 4, HALF = 6;
const iceOf = (c, b) => (b.vars.ice ??= { o: ground(c.dim, c.boss.location), lv: Array(9).fill(0), until: Array(9).fill(0) });
const cellOf = (I, at) => { const x = Math.floor((at.x - I.o.x + HALF) / CELL), z = Math.floor((at.z - I.o.z + HALF) / CELL); return x < 0 || x > 2 || z < 0 || z > 2 ? -1 : z * 3 + x; };
const cellAt = (I, i) => ({ x: I.o.x - CELL + (i % 3) * CELL, y: I.o.y, z: I.o.z - CELL + Math.floor(i / 3) * CELL });
const onIce = (c, b) => cellOf(iceOf(c, b), c.boss.location) >= 0;
/** 금 +1. 곰 착지(heavy)가 금 1단계 칸이면 깨지고 true */
function crack(c, b, at, heavy) {
  const I = iceOf(c, b), i = cellOf(I, at); if (i < 0 || I.lv[i] === 2) return false;
  const g = cellAt(I, i);
  if (I.lv[i] === 0) { I.lv[i] = 1; FX.crack(c.dim, g, "ice", CELL, 40); sound(c.dim, g, "random.glass", 0.6, 1.2, 40); return false; }
  I.lv[i] = 2; I.until[i] = now() + 200;
  FX.splash(c.dim, g, "cyan", 4, 4, 14); FX4.debris(c.dim, g, "ice", 4, 16); sound(c.dim, g, "random.glass", 0.4, 1.6, 48); sound(c.dim, g, "random.splash", 0.6, 1.4, 48);
  if (heavy) b.vars.sink = g;
  return !!heavy;
}
function tickIce(c, b) {
  const I = iceOf(c, b), t = now();
  for (let i = 0; i < 9; i++) if (I.lv[i] === 2 && t >= I.until[i]) I.lv[i] = 0;
  if (t % 200 === 1) for (const [a, k] of [[0, -HALF], [0, HALF], [90, -HALF], [90, HALF]]) {             // 얼음판 테두리
    const from = a ? { x: I.o.x + HALF, y: I.o.y + 0.03, z: I.o.z + k } : { x: I.o.x + k, y: I.o.y + 0.03, z: I.o.z - HALF };
    fx(c.dim, "line", "line_blue", from, { size: 0.4, len: HALF * 2, dur: 200, yaw: a });
  }
  if (t % 40 === 1) for (let i = 0; i < 9; i++) {
    const g = cellAt(I, i);
    if (I.lv[i] === 1) FX.crack(c.dim, g, "ice", CELL, 42);                                               // 흰 금
    else if (I.lv[i] === 2) { fx(c.dim, "disc", "fill_blue", { ...g, y: g.y + 0.04 }, { size: CELL, dur: 42 }); FX4.ripple(c.dim, g, CELL, 40); }
  }
  if (t % 20 === 0) for (const p of combatants(c.dim, I.o, 12)) {                                          // 구멍에 빠진 사람: 느림 III + 동상(초당 1%)
    const i = cellOf(I, p.location); if (i < 0 || I.lv[i] !== 2 || p.location.y - I.o.y > 1) continue;
    try { p.addEffect("slowness", 30, { amplifier: 2, showParticles: false }); } catch {}
    strike(c, b, p, 1, { tell: "red", strong: false });
  }
}
const slip = (c, b) => { if (onIce(c, b)) b.until += 6; };                         // 얼음 위에선 미끄러져 회수 +6
const swipe = (side, wu, o = {}) => ({
  name: "앞발 할퀴기", tell: "white", melee: true, anim: "strike", wu, act: 4, link: 4, rec: 18, ...o,
  onAct(c, b, cur) { cur.dir = dirOf(b.yaw + side * 20); },
  onRec: slip,
  hits: [{ t: 0, len: 4, shape: ["cone", 4.35, 120], dmg: 10, kb: 0.7, fx: (c, at, d) => { FX.claw(c.dim, P(at, d, 2.4), d, "white", 4.5, 8); sound(c.dim, at, "mob.polarbear.warning", 1.3, 0.8, 24); } }],
});
const BANDS = [[8, 13, 18], [5.5, 10.5, 15.5], [8, 13, 18]];                      // 눈사태 3파의 고리 띠(폭 3). 파마다 틈이 바뀐다
function markBands(c, at, w, ticks) { const g = ground(c.dim, at); for (const r of BANDS[w]) for (const k of [-1.5, 1.5]) fx(c.dim, "disc", "circle_red", { ...g, y: g.y + 0.03 }, { size: (r + k) * 2, dur: ticks }); }

defineBoss2("db_out_snow", {
  radius: 0.85, height: 3.6, rest: [14, 10, 8],
  moves: {
    RUN: { name: "질주", tell: "none", chain: true, anim: "idle", wu: 2, act: 16, link: 2, rec: 10,                   // 네 발로 0.38블록/틱(2페이즈부터 +10%), 6블록 앞까지
      onAct(c, b) { const p = c.target; if (!p) return; const l = c.boss.location, go = Math.min(0.38 * 16 * (b.phase >= 2 ? 1.1 : 1), Math.max(0, dist2(l, p.location) - 6)); if (go > 0.3) glide(c, b, P(l, toward(l, p.location), go), 16); sound(c.dim, l, "mob.polarbear.step", 0.8, 1.2, 32); } },
    CIR: { name: "간 보기", tell: "none", chain: true, anim: "idle", wu: 2, act: 24, link: 2, rec: 10,                // 어깨를 낮추고 표적 둘레를 돈다
      onAct(c, b) {
        const p = c.target; if (!p) return; const l = c.boss.location, o = p.location, a = (Math.random() < 0.5 ? 30 : -30) * Math.PI / 180;
        const vx = l.x - o.x, vz = l.z - o.z; glide(c, b, { x: o.x + vx * Math.cos(a) - vz * Math.sin(a), y: l.y, z: o.z + vx * Math.sin(a) + vz * Math.cos(a) }, 24);
        sound(c.dim, l, "mob.polarbear.idle", 0.7, 1, 32);
      } },
    SNIFF: { name: "냄새 맡기", tell: "none", chain: true, anim: "idle", wu: 2, act: 20, link: 2, rec: 10,            // 도망 반응: 20틱은 공격하지 않고 코만 킁킁
      onAct(c) { for (const k of [1, 8, 15]) later(k, () => valid(c.boss) && sound(c.dim, c.boss.location, "mob.wolf.panting", 0.6, 1, 32)); } },
    P1: swipe(1, 14),
    P1b: swipe(-1, 10, { chain: true, link: 6 }),
    P2: { name: "물어 흔들기", tell: "red", strong: true, melee: true, anim: "strike", lead: 12, wu: 22, act: 4, rec: 22,   // 20% = 6 + 6 + 8. 물리면 흔드는 사이 풀어야 함
      onRec: slip,
      hits: [{ t: 0, len: 4, shape: ["cone", 3.35, 80], dmg: 6, strong: false, onHit: (c, b, p) => grab(b, p, 18, 2, "BITE"), fx: (c, at) => sound(c.dim, at, "mob.polarbear.warning", 0.6, 1.2, 32) }] },
    BITE: { name: "물어 흔들기", tell: "none", noTurn: true, anim: "strike", lead: 4, wu: 2, act: 18, rec: 18,
      onAct(c, b, cur) {
        for (const [k, pct, end] of [[8, 6, false], [16, 8, true]]) later(k, () => {
          const g = b.vars.grab; if (!g || b.cur !== cur || !valid(g.p)) return;
          if (end) b.vars.grab = null;
          if (dist2(g.p.location, c.boss.location) <= 6) strike(c, b, g.p, pct, { tell: "red", strong: end, kb: end ? 1.6 : 0 });
          shake(c.dim, c.boss.location, 0.4, 0.3, 16);
        });
      } },
    P3: { name: "일어서 내려찍기", tell: "white", strong: true, melee: true, noTurn: true, anim: "slam", lead: 10, wu: 24, act: 3, rec: 28,   // 회수 중 배가 드러남(피해 ×1.3)
      onWu(c, b, cur) { cur.ctx.at = shadow(c, P(c.boss.location, dirOf(b.yaw), 2.35), 2.8, cur.wuEnd - now() + 1, "white"); sound(c.dim, c.boss.location, "mob.polarbear.warning", 0.5, 1.6, 40); },
      onRec: slip,
      hits: [
        { t: 0, len: 3, at: "ctx", shape: ["circle", 2.8], dmg: 17, kb: 1.2, up: 0.4, fx: (c, at, d, b) => { impact(c, at, 2.8, "white", "random.explode", 0.8); FX4.dust(c.dim, at, "snow", 8, 12); crack(c, b, at, true); } },
        { t: 0, len: 3, at: "ctx", shape: ["ring", 2.8, 4.8, 0.6], dmg: 8, strong: false, kb: 0.7 },                // 충격 고리: 점프로 넘음
      ] },
    P4: { name: "몸통 박치기", tell: "white", melee: true, chain: true, anim: "strike", wu: 14, act: 5, rec: 16,
      onAct(c, b, cur) { glide(c, b, P(cur.at, cur.dir, 3), 5); },
      onRec: slip,
      hits: [{ t: 0, len: 5, follow: true, shape: ["line", 2.2, 2], dmg: 11, kb: 1.6, up: 0.3, effects: [["slowness", 20, 3]] }] },   // 넘어짐
    KICK: { name: "뒷발 차기", tell: "white", noTurn: true, anim: "strike", wu: 10, act: 3, rec: 14,                  // 뒤잡기 반응 → 몸을 홱 돌린다
      onAct(c, b, cur) { cur.dir = dirOf(b.yaw + 180); },
      onRec(c, b) { b.yaw += 180; try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} slip(c, b); },
      hits: [{ t: 0, len: 3, shape: ["cone", 3.85, 100], dmg: 9, kb: 1.3 }] },
    S1: { name: "덮치기", tell: "white", strong: true, anim: "slam", lead: 10, wu: 20, act: 12, rec: 24,              // 표적 자리에 떨어진다. 금 간 칸이면 빠진다
      onWu(c, b, cur) {
        const p = c.target, lure = b.vars.lure; let at = p ? p.location : c.boss.location;
        if (b.phase === 1 && lure && now() - lure.t < 80 && dist2(lure.at, c.boss.location) < 14) at = lure.at;     // 고드름이 금 낸 칸으로 (S3 → S1)
        b.vars.lure = null;
        cur.ctx.at = shadow(c, at, 4, cur.wuEnd - now() + 9, "white"); sound(c.dim, c.boss.location, "mob.polarbear.warning", 0.8, 1.2, 40);
      },
      onAct(c, b, cur) { glide(c, b, cur.ctx.at, 8, 3); },
      hits: [{ t: 8, len: 3, at: "ctx", shape: ["circle", 4], dmg: 16, kb: 1.4, up: 0.45, fx: (c, at, d, b) => { impact(c, at, 4, "white", "random.explode", 0.7); FX4.dust(c.dim, at, "snow", 9, 12); crack(c, b, at, true); } }] },
    SINK: { name: "얼음이 깨졌다", tell: "none", armor: true, noTurn: true, anim: "roar", lead: 2, wu: 2, act: 100, rec: 14,   // 물에 빠져 허우적
      onAct(c, b, cur) {
        const g = b.vars.sunk ?? c.boss.location; try { c.boss.teleport({ x: g.x, y: c.boss.location.y, z: g.z }); } catch {}
        title(c.dim, g, "", "§b얼음이 깨졌다 — §f지금!", 40, 30);
        for (let k = 0; k < 100; k += 20) later(k + 1, () => { if (valid(c.boss) && b.cur === cur) { FX.splash(c.dim, g, "blue", 3, 4, 14); sound(c.dim, g, "random.swim", 0.7, 1.2, 32); } });
      },
      onEnd(c, b) { b.q = [{ m: "S2" }]; } },                                      // 기어 나오면 털을 털며 얼음 포효
    S2: { name: "얼음 포효", tell: "green", anim: "roar", lead: 12, wu: 20, act: 6, rec: 20,
      onWu(c) { sound(c.dim, c.boss.location, "mob.polarbear.warning", 0.4, 1.8, 48); },
      hits: [{ t: 0, len: 6, shape: ["circle", 8], dmg: 9, effects: [["slowness", 80, 1]], fx: (c, at) => { FX.nova(c.dim, at, "cyan", 16, 12); FX.wave(c.dim, at, 8, "blue", 8); FX4.dust(c.dim, at, "snow", 16, 14); } }] },
    S3: { name: "고드름 낙하", tell: "none", anim: "slam", wu: 18, act: 2, rec: 18,                                   // 표적 + 2~5블록에 둘. 얼음 위면 금 +1
      onWu(c, b, cur) {
        const p = c.target; if (!p) return; const n = cur.wuEnd - now() + 4, a = rand(0, 360);
        shake(c.dim, c.boss.location, 0.4, 0.4, 32); sound(c.dim, c.boss.location, "random.explode", 1.4, 0.8, 40);
        const spots = [p.location, P(p.location, dirOf(a), rand(2, 5)), P(p.location, dirOf(a + rand(100, 260)), rand(2, 5))];
        b.vars.lure = { at: { ...p.location }, t: now() };
        for (const at of spots) fall(c, b, at, 2.4, n, 10, { color: "blue", kb: 0.6, onLand: (g) => { FX.model(c.dim, "icicle3d", "ice", g, { size: 1.6, dur: 16, mode: 3 }); FX.shards(c.dim, g, "ice", 2.4, 16); sound(c.dim, g, "random.glass", 1.2, 1, 32); crack(c, b, g, false); } });
      } },
    U: { name: "눈사태", tip: "고리 사이 틈으로", title: true, tell: "red", strong: true, anim: "roar", lead: 30, wu: 40, act: 50, rec: 40,   // 3파 22틱, 띠는 점프로 못 넘는다
      onWu(c, b, cur) { markBands(c, c.boss.location, 0, cur.wuEnd - now()); for (const k of [1, 14, 27]) later(k, () => valid(c.boss) && b.cur === cur && sound(c.dim, c.boss.location, "mob.polarbear.warning", 0.4, 1.8, 64)); },
      onAct(c, b, cur) { markBands(c, cur.at, 1, 22); later(22, () => { if (valid(c.boss) && b.cur === cur) markBands(c, cur.at, 2, 22); }); },
      hits: BANDS.flatMap((L, w) => L.map((r, j) => ({ t: w * 22, len: 2, shape: ["ring", r - 1.5, r + 1.5, 3], dmg: 15, kb: 1.0,
        fx: j ? undefined : (c, at) => { for (const q of L) { FX.wave(c.dim, at, q + 1.5, "white", 8); FX4.dust(c.dim, at, "snow", q * 2 + 3, 12); } shake(c.dim, at, 0.7, 0.6, 48); sound(c.dim, at, "random.explode", 0.5, 1.4, 64); } }))) },
  },
  combos: {
    1: [
      { seq: ["P1", "P1b", "P4"], max: 5, w: 3 },
      { seq: ["S1", "P1", "P1b"], min: 3, w: 2 },
      { seq: ["P3"], max: 5, w: 2 },
      { seq: ["S3", "S1"], min: 3, w: 2 },
      { seq: ["CIR", "S1"], min: 4, max: 10, w: 2 },
      { seq: ["RUN", "S1"], min: 10, w: 3 },
    ],
    2: [
      { seq: ["RUN", "S1", { m: "S1", d: 12 }], min: 6, w: 3 },                    // 두 번 덮치기
      { seq: ["P1", "P1b", "P2"], max: 5, w: 3 },
      { seq: ["P3", "S2"], max: 6, w: 2 },
      { seq: ["S1", { m: "S1", d: 12 }], min: 3, max: 8 },
      { seq: ["CIR", "S1"], min: 4, max: 10 },
    ],
    3: [
      { seq: ["P1", "P1b", "P3", "S1"], max: 5, w: 3 },
      { seq: ["S3", "P2"], max: 8, w: 2 },
      { seq: [{ m: "S1", d: 8 }], min: 3, w: 2 },                                   // 지연기: 웅크림 끝에서 8틱 더
      { seq: ["RUN", { m: "S1", d: 8 }], min: 10, w: 2 },
    ],
  },
  reactions: {
    guard: { seq: ["P2"], after: 30, cd: 120 },
    behind: { seq: ["KICK"], after: 40, cd: 60 },
    far: { seq: ["RUN", "S1"], after: 100, cd: 140 },
    flee: { seq: ["SNIFF", "RUN", "RUN"], after: 1, cd: 120 },
  },
  tick(c, b) {
    const p = c.target;
    if (!p) { if (now() % 100 === 0) letGo(c, b); return; }
    tickIce(c, b); tickGrab(c, b);
    if (b.vars.sink) { const g = b.vars.sink; b.vars.sink = null; if (canStart(b) && b.cur?.id !== "SINK") { b.vars.sunk = g; b.q = []; letGo(c, b); startMove(c, b, "SINK"); } }
    if (drank(c, b) && idle(b) && !ultDue(b)) b.q = [{ m: "S1", d: -4 }];           // 회복 → 덮치기(예비 16)
  },
  onHurt(c, b, by, damage) {
    hitGrab(b, by);
    if (b.cur?.id === "SINK") { bonus(c, damage, 0.5); return 2; }                  // 허우적: 피해 ×1.5 · 자세 ×2
    if (b.cur?.id === "P3" && b.mode === "rec") bonus(c, damage, 0.3);              // 드러난 배
    return 1;
  },
  onPhase(c, b, to) {
    if (to !== 3) return;
    const I = iceOf(c, b); for (let i = 0; i < 9; i++) if (I.lv[i] === 0) I.lv[i] = 1;                    // 30%: 얼음판 전체가 금 1단계
    sound(c.dim, I.o, "random.glass", 0.5, 1.6, 48);
  },
  onGroggy(c, b) { letGo(c, b); b.vars.sink = null; },
  onDeath(c, b) { const g = b.vars.grab; if (g) try { g.p.removeEffect("slowness"); } catch {} },
});
