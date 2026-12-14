// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 03 (docs/arcania_overhaul.md 4.5 ~ 4.7)
//   4.5 db_goblin_cave 니블(Lv31) · 4.6 db_x_nether_39 아그니(Lv31) · 4.7 db_orc_outpost 우르그(Lv34)
//   수치는 기획서 표 그대로(피해 = 최대 HP %, 시간 = 틱). 판정 거리는 표의 값 + 몸 반경.
// ═══════════════════════════════════════════════════════════════════════
import * as MC from "@minecraft/server";
import { world } from "@minecraft/server";
import { FX, FX4, fx, ground, toward, yawOf, rand, dist2, later, valid, sound, shake, combatants, title } from "./bosses.js";
import { defineBoss2, strike, glide, posture, flash, inShape, hpOf, dirOf, angDiff, has, setAnim } from "./boss2.js";
import { now, shadow, impact } from "./boss2_kit.js";

// ───────── 같이 쓰는 도구 ─────────
const PROP = "rpg:supply_crate";                                                  // 때릴 수 있는 고정 엔티티(폭탄 통 · 제단 화로)
const fwd = (at, d, k) => ({ x: at.x + d.x * k, y: at.y, z: at.z + d.z * k });
const idle = (b) => b.mode === "idle" && !b.cur && !b.q.length && !b.pending;
const oweUlt = (b) => { if (b.phase === 3 && !b.vars.ultDone && idle(b)) b.q = [{ m: "U" }]; };   // 첫 궁극기가 판정 전에 그로기로 지워졌으면 다시 건다 (궁극기는 반드시 본다)
const turn = (c, b, yaw) => { b.yaw = yaw; try { c.boss.setRotation({ x: 0, y: yaw }); } catch {} };
const aim = (c, b, p = c.target) => { if (p && valid(p)) turn(c, b, yawOf(toward(c.boss.location, p.location))); };
const isBehind = (c, b, by) => { try { return Math.abs(angDiff(yawOf(toward(c.boss.location, by.location)), b.yaw)) > 120; } catch { return false; } };
const burn = (p, secs) => { try { p.setOnFire(secs, true); } catch {} };
const say = (c, text, stay = 30) => { try { title(c.dim, c.boss.location, "", text, 48, stay); } catch {} };
const wipe = (list) => { for (const e of list ?? []) try { if (valid(e)) e.remove(); } catch {} };
const ringFx = (c, g, r, ticks, color) => [fx(c.dim, "disc", `circle_${color}`, g, { size: r * 2, dur: ticks }), fx(c.dim, "disc", `fill_${color}`, { ...g, y: g.y + 0.02 }, { size: r * 2, dur: ticks, mode: 1 })];
function lineFx(c, at, d, L, w, ticks, color) {
  const g = ground(c.dim, at), yaw = yawOf(d);
  fx(c.dim, "line", `line_${color}`, g, { size: w, len: L, dur: ticks, yaw });
  fx(c.dim, "line", `linefill_${color}`, { ...g, y: g.y + 0.02 }, { size: w, len: L, dur: ticks, mode: 5, yaw });
}
/** 떨어지는 것. cur 를 주면 그 기술이 끊겼을 때 판정도 사라진다 */
function drop(c, b, cur, at, r, ticks, pct, o = {}) {
  const g = shadow(c, at, r, ticks, o.color ?? "gold");
  later(ticks, () => {
    if (!valid(c.boss) || b.mode === "groggy" || (cur && b.cur !== cur)) return;
    for (const p of combatants(c.dim, g, r + 1)) if (dist2(p.location, g) <= r && strike(c, b, p, pct, { tell: o.tell ?? "white", strong: o.strong ?? false, kb: o.kb, up: o.up, from: g })) try { o.onHit?.(p); } catch {}
    try { o.onLand?.(g); } catch {}
  });
  return g;
}
/** ticks 동안 test(p) 에 걸린 사람을 한 번씩 침 (기술이 끊기면 멈춤) */
function sweep(c, b, cur, ticks, test, pct, o = {}) {
  const once = new Set();
  const go = () => {
    if (!valid(c.boss) || b.cur !== cur) return;
    for (const p of combatants(c.dim, c.boss.location, 48)) { if (once.has(p.id) || !test(p)) continue; once.add(p.id); if (strike(c, b, p, pct, { tell: o.tell ?? "white", strong: o.strong ?? false, kb: o.kb, from: o.from })) try { o.onHit?.(p); } catch {} }
  };
  go(); for (let k = 1; k < ticks; k++) later(k, go);
}
// 때릴 수 있는 고정물: 체력이 줄었으면 맞은 것 (강타는 2타)
function raiseProp(c, o, name) {
  try { const e = c.dim.spawnEntity(PROP, o.pos); e.addTag("b2_prop"); e.nameTag = name; o.e = e; o.hp = hpOf(e)?.currentValue ?? 0; } catch { o.e = null; }
}
function hitsOn(o) {
  if (!valid(o.e)) return 0;
  const h = hpOf(o.e); if (!h || h.currentValue >= o.hp - 0.01) return 0;
  const n = has(o.e, "bw_h3") || has(o.e, "bw_h4") ? 2 : 1;
  try { h.setCurrentValue(h.effectiveMax); } catch {} o.hp = h.currentValue;
  return n;
}
const sweepProps = (c) => { try { for (const e of c.dim.getEntities({ type: PROP, tags: ["b2_prop"], location: c.boss.location, maxDistance: 48 })) e.remove(); } catch {} };   // 지난 싸움이 남긴 것
// 졸개: 한 번에 최대 4. 보스가 죽으면 40틱 굳었다가 사라짐
const adds = (b) => (b.vars.adds = (b.vars.adds ?? []).filter(valid));
function call(c, b, ids, max = 4) {
  const list = adds(b), out = [], l = c.boss.location;
  for (const id of ids) {
    if (list.length >= max) break;
    try { const e = c.dim.spawnEntity(`rpg:m_${id}`, ground(c.dim, fwd(l, dirOf(rand(0, 360)), rand(3, 5)))); e.addTag("b2_add"); list.push(e); out.push(e); FX.smoke(c.dim, e.location, "grey", 2.5, 12); } catch {}
  }
  return out;
}
function stun(b, ticks) { for (const e of adds(b)) try { e.addEffect("slowness", ticks, { amplifier: 255, showParticles: false }); e.addEffect("weakness", ticks, { amplifier: 255, showParticles: false }); } catch {} }
function dismiss(b, delay = 0) {
  const list = b.vars.adds ?? []; b.vars.adds = [];
  if (!delay) { wipe(list); return; }
  for (const e of list) try { e.addEffect("slowness", delay + 10, { amplifier: 255, showParticles: false }); e.addEffect("weakness", delay + 10, { amplifier: 255, showParticles: false }); } catch {}
  later(delay, () => wipe(list));
}
// 회복(물약 · 음식)을 쓰기 시작한 사람: 보스가 그 틈을 벤다
const USE = new Map(), SIP = /potion_(hp|elixir)|apple|bread|stew|cooked|steak|honey_bottle/;
const eats = (it) => { try { return !!it && (/potion/.test(it.typeId) || SIP.test(it.typeId) || !!it.getComponent("minecraft:food")); } catch { return false; } };
const onUse = (ev) => { try { const id = ev.itemStack?.typeId ?? ""; if (ev.source?.typeId === "minecraft:player" && SIP.test(id)) USE.set(ev.source.id, now()); } catch {} };
try { world.afterEvents.itemStartUse?.subscribe(onUse); world.afterEvents.itemUse?.subscribe(onUse); } catch {}
function drinker(c) { const t = now(); for (const p of combatants(c.dim, c.boss.location, 24)) if (t - (USE.get(p.id) ?? -99) <= 6) return p; return null; }
// 잡기: ticks 동안 붙들고, 그 안에 need 번 치면 풀려남(강타 2번 몫). 못 풀면 done()
function grab(c, b, p, ticks, need, done) {
  const h = (b.vars.hold = { p, n: 0, need, until: now() + ticks });
  try { p.addEffect("slowness", ticks, { amplifier: 255, showParticles: false }); } catch {}
  say(c, `§c붙잡혔다! §f연타로 풀려나세요 §7(${need}번)`, 20);
  later(ticks, () => { if (b.vars.hold !== h) return; b.vars.hold = null; if (valid(c.boss) && valid(p) && b.mode !== "groggy") try { done(); } catch {} });
}
function freeIf(c, b, by, w) {
  const h = b.vars.hold; if (!h || h.p.id !== by.id) return;
  h.n += w; if (h.n < h.need) return;
  b.vars.hold = null; try { by.removeEffect("slowness"); } catch {}
  FX.spark(c.dim, { ...by.location, y: by.location.y + 1.2 }, "gold", 2, 8); say(c, "§e풀려났다!", 16);
}
const holdOn = (b) => { const h = b.vars.hold; if (!h) return; if (!valid(h.p)) { b.vars.hold = null; return; } if (b.mode === "idle" && !b.cur) b.next = Math.max(b.next, h.until); };
const coin = (c, at, n) => { try { c.dim.spawnItem(new MC.ItemStack("minecraft:gold_nugget", n), { ...at, y: at.y + 0.4 }); } catch {} FX4.debris(c.dim, at, "coin", 1.6, 14); };

// ───────── 4.5 고블린 도둑 대장 니블 (db_goblin_cave) — 「붉은 섬광은 피해라 · 뒤를 잡아라 · 폭발은 편을 가리지 않는다」 ─────────
// 자루: 등 뒤에서만 맞는 약점(피해 ×1.3 · 자세 ×2). 찼을 때 3타(강타 2타 몫)면 터져 훔친 것 + 금화가 쏟아지고, 니블은 90틱 등을 보이며 줍는다
// 폭탄 통: 떨어진 뒤 30틱 심지. 치면 5블록 굴러감 → 니블(자세 25) · 졸개(즉사)도 휘말림
const R1 = 0.94;
const backOf = (p) => { let y = 0; try { y = p.getRotation().y; } catch {} return fwd(p.location, dirOf(y), -1.5); };
function steal(p) {
  try { const box = p.getComponent("minecraft:inventory")?.container; if (!box) return null; for (let i = 0; i < 9; i++) { const it = box.getItem(i); if (eats(it)) { box.setItem(i, undefined); return it; } } } catch {}
  return null;
}
function burstSack(c, b) {
  const v = b.vars, s = v.sack, l = c.boss.location, at = fwd(l, dirOf(b.yaw), -1.6);
  s.full = false; s.hits = 0; v.burst = (v.burst ?? 0) + 1;
  for (const it of s.loot.splice(0)) try { c.dim.spawnItem(it, { ...at, y: at.y + 0.5 }); } catch {}
  for (let i = 0; i < (s.gold ? 9 : 3); i++) coin(c, fwd(at, dirOf(rand(0, 360)), rand(0.5, 2.5)), 2);       // 금빛 자루는 3배
  s.gold = false;
  FX.burst(c.dim, at, "red", 3, 10); sound(c.dim, l, "random.orb", 0.7, 1.2, 40);
  title(c.dim, l, "§6§l자루가 터졌다!", "§f니블이 금화를 줍느라 등을 보입니다", 48, 40);
  stun(b, 60); v.lootDue = true;                                                 // 졸개도 금화에 몰려 60틱 멈춤
}
function keg(c, b, at, air, fuse, o = {}) {
  const g = ground(c.dim, at), t = now(), r = o.r ?? 3, color = o.color ?? "gold";
  const k = { pos: g, r, land: t + air, boom: t + air + fuse, fuse, pct: o.pct ?? 12, tell: o.tell ?? "white", strong: !!o.strong, color, e: null, hp: 0, vel: null, marks: ringFx(c, g, r, air + fuse, color) };
  FX.model(c.dim, "bomb3d", "iron", { ...g, y: g.y + 1 }, { size: 0.7, len: 10, dur: Math.max(4, air), mode: 7, spin: 400 });
  (b.vars.kegs ??= []).push(k);
  return k;
}
function boom(c, b, k) {
  const list = b.vars.kegs ?? [], i = list.indexOf(k); if (i >= 0) list.splice(i, 1);
  wipe(k.marks); wipe([k.e]);
  if (!valid(c.boss)) return;
  FX.burst(c.dim, k.pos, "red", k.r * 1.6, 12); impact(c, k.pos, k.r, "red");
  for (const p of combatants(c.dim, k.pos, k.r + 1)) if (dist2(p.location, k.pos) <= k.r) strike(c, b, p, k.pct, { tell: k.tell, strong: k.strong, kb: 1.2, up: 0.4, from: k.pos });
  for (const e of adds(b)) if (dist2(e.location, k.pos) <= k.r) try { e.kill(); } catch {}                      // 폭발은 편을 가리지 않는다
  if (k.fuse && dist2(c.boss.location, k.pos) <= k.r + R1) { posture(c, b, 25); say(c, "§e제 폭탄에 휘말렸다! §f니블이 휘청입니다", 24); }
}
function tickKegs(c, b) {
  const list = b.vars.kegs; if (!list?.length) return;
  const t = now();
  for (const k of [...list]) {
    if (k.fuse && !k.e && t >= k.land) { raiseProp(c, k, "§c폭탄 통 §7(치면 굴러감)"); sound(c.dim, k.pos, "random.fuse", 1, 1, 24); }
    if (k.e && hitsOn(k)) {                                                        // 되차기: 가장 가까운 사람 반대쪽으로 5블록
      let from = c.boss.location, best = 99;
      for (const p of combatants(c.dim, k.pos, 8)) { const d = dist2(p.location, k.pos); if (d < best) { best = d; from = p.location; } }
      const d = toward(from, k.pos); k.vel = { x: d.x * 0.625, z: d.z * 0.625, n: 8 }; k.boom = Math.max(k.boom, t + 14);
      wipe(k.marks); k.marks = null; sound(c.dim, k.pos, "random.door_close", 0.7, 1, 24);
    }
    if (k.vel) {
      k.pos = { x: k.pos.x + k.vel.x, y: k.pos.y, z: k.pos.z + k.vel.z };
      if (--k.vel.n <= 0) { k.vel = null; k.pos = ground(c.dim, { ...k.pos, y: k.pos.y + 1 }); k.marks = ringFx(c, k.pos, k.r, Math.max(2, k.boom - t), "red"); }
      try { if (valid(k.e)) k.e.teleport(k.pos); } catch {}
    }
    if (t >= k.boom) boom(c, b, k);
  }
}
const clearKegs = (b) => { for (const k of b.vars.kegs ?? []) { wipe(k.marks); wipe([k.e]); } b.vars.kegs = []; };
/** 단검 세 자루: 틱당 1.2블록으로 14블록. 처음 닿은 사람에서 멈춤(막거나 받아쳐도) */
function daggers(c, b, order) {
  const at = { ...c.boss.location }, yaw = b.yaw;
  order.forEach((a, i) => later(1 + i * 2, () => {
    if (!valid(c.boss)) return;
    const d = dirOf(yaw + a); let live = true;
    FX.shot(c.dim, at, d, 14, "feather_white", 1.4, 12); sound(c.dim, at, "random.bow", 1.5, 0.8, 24);
    for (let k = 0; k < 12; k++) later(k + 1, () => {
      if (!live || !valid(c.boss)) return;
      const from = fwd(at, d, 1.2 * k);
      for (const p of combatants(c.dim, from, 4)) if (live && inShape(p, ["line", 1.2, 1.2], from, d)) { live = false; strike(c, b, p, 6, { tell: "white", strong: false, from: at }); }
    });
  }));
}
const cut = (r, ang, dmg, t, more = {}) => ({ t, len: 2, shape: ["cone", r, ang], dmg, fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 1.6, y: at.y + 1.1, z: at.z + d.z * 1.6 }, d, "white", 2.6), ...more });

defineBoss2("db_goblin_cave", {
  radius: R1, height: 3.4, rest: [18, 14, 12],
  moves: {
    // 이동
    DASH: { name: "달려들기", tell: "none", chain: true, anim: "idle", wu: 2, act: 8, link: 2, rec: 10,      // 낮게 달려와 미끄러질 거리(6블록)까지
      onAct(c, b, cur) { const p = c.target; if (!p) return; const go = Math.min(8, dist2(p.location, cur.at) - 6); if (go > 0.5) glide(c, b, fwd(cur.at, toward(cur.at, p.location), go), 8); FX4.dust(c.dim, cur.at, "brown", 2.5, 8); } },
    BF: { name: "공중제비", tell: "none", chain: true, anim: "idle", wu: 2, act: 8, link: 2, rec: 10,         // 뒤로 3블록
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, -3), 8, 1.4); } },
    SS: { name: "옆걸음", tell: "none", chain: true, anim: "idle", wu: 2, act: 6, link: 2, rec: 10,           // 옆으로 크게 3블록
      onAct(c, b, cur) { const s = Math.random() < 0.5 ? 90 : -90; glide(c, b, fwd(cur.at, dirOf(b.yaw + s), 3), 6, 0.8); } },
    LAUGH: { name: "금화 세기", tell: "none", chain: true, anim: "roar", wu: 2, act: 30, link: 2, rec: 10,     // 도망 반응: 금화를 세며 웃는다 (회복 없음)
      onAct(c) { sound(c.dim, c.boss.location, "mob.witch.celebrate", 1.3, 1.2, 48); FX4.debris(c.dim, { ...c.boss.location, y: c.boss.location.y + 2 }, "coin", 2, 24); } },
    LOOT: { name: "내 보물", tell: "none", anim: "idle", noTurn: true, wu: 2, act: 90, rec: 10,                // 자루가 터짐: 등을 보이고 금화를 주우러 기어 다님
      onAct(c, b, cur) { const p = c.target; if (p) turn(c, b, yawOf(toward(p.location, cur.at))); glide(c, b, fwd(cur.at, dirOf(b.yaw), 3), 60); say(c, `${c.def.color}${c.def.name} §f「내… 내 보물…!」`, 40); } },
    // 근접
    P1: { name: "쌍단검 난도질", tell: "white", melee: true, anim: "strike", wu: 12, act: 10, link: 2, rec: 14,
      hits: [cut(2.5 + R1, 90, 4, 0), cut(2.5 + R1, 90, 4, 8)] },
    P1c: { name: "쌍단검 난도질", tell: "white", melee: true, chain: true, anim: "strike", lead: 6, wu: 6, act: 2, rec: 14,   // 셋째 타: 받아치면 자세 15
      hits: [cut(2.5 + R1, 90, 4, 0, { kb: 0.6 })] },
    P2: { name: "미끄러져 찌르기", tell: "white", anim: "strike", wu: 16, act: 6, link: 6, rec: 16,
      onWu(c) { FX4.dust(c.dim, c.boss.location, "brown", 3, 12); },
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, 4), 6); },
      hits: [{ t: 0, len: 6, follow: true, shape: ["line", 1.5 + R1, 1.5], dmg: 8, kb: 0.8, fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 2, y: at.y + 0.9, z: at.z + d.z * 2 }, d, "white", 3) }] },
    P3: { name: "단검 회전", tell: "white", melee: true, anim: "strike", wu: 14, act: 4, link: 6, rec: 18,
      hits: [{ t: 0, len: 4, shape: ["circle", 2.8 + R1], dmg: 7, kb: 0.9, fx: (c, at) => FX.wave(c.dim, at, 2.8 + R1, "white", 6) }] },
    TURN: { name: "홱 돌아 찌르기", tell: "white", anim: "strike", lead: 6, noTurn: true, wu: 8, act: 3, link: 4, rec: 14,   // 뒤잡기 반응: 자루를 감싸 쥐고 돌아서 찌름
      onAct(c, b, cur) { aim(c, b); cur.dir = dirOf(b.yaw); b.vars.turnAt = now(); },
      hits: [cut(2.5 + R1, 70, 6, 0, { len: 3, kb: 0.7 })] },
    // 기술
    S1: { name: "단검 세 자루", tell: "white", anim: "cast", wu: 14, act: 2, link: 6, rec: 14, onAct(c, b) { daggers(c, b, [-25, 0, 25]); } },
    S1b: { name: "단검 세 자루", tell: "white", anim: "cast", wu: 14, act: 2, link: 6, rec: 14, onAct(c, b) { daggers(c, b, [25, 0, -25]); } },   // 좌우 반전
    S2: { name: "뒤통수 치기", tell: "red", strong: true, anim: "slam", lead: 6, wu: 22, act: 6, rec: 18,       // 잡기: 표적 등 뒤 1.5블록에 떨어져 붙잡고 훔친다
      onWu(c, b, cur) {
        const v = b.vars, p = v.mark && valid(v.mark) ? v.mark : c.target; v.mark = null; v.s2At = now() + 500;
        if (!p) { cur.ctx.at = { ...c.boss.location }; return; }
        b.fixed = p; cur.ctx.at = shadow(c, backOf(p), 2 + 0.4, 12, "red");
        later(12, () => { if (valid(c.boss) && b.cur === cur && valid(p)) cur.ctx.at = shadow(c, backOf(p), 2 + 0.4, 14, "red"); });   // 판정 10틱 전에 한 번 다시 잡는다
      },
      onAct(c, b, cur) { glide(c, b, cur.ctx.at, 4, 3); },
      hits: [{ t: 4, len: 2, at: "ctx", shape: ["circle", 2 + 0.4], dmg: 4, fx: (c, at) => impact(c, at, 2.4, "red", "mob.zombie.wood", 0.8),
        onHit: (c, b, p) => grab(c, b, p, 30, 6, () => {
          const s = b.vars.sack, it = steal(p);
          strike(c, b, p, 6, { tell: "red", strong: false, kb: 1.0 });
          s.full = true; s.hits = 0; if (it) s.loot.push(it);
          sound(c.dim, c.boss.location, "mob.witch.celebrate", 1.4, 1, 32);
          say(c, it ? "§c물건을 도둑맞았다! §f등의 자루를 터뜨리면 되찾습니다" : "§c니블이 자루를 채웠다 — §f등의 자루를 노리세요", 40);
        }) }],
      onRec(c, b) { const p = b.fixed; if (!b.vars.hold && p && valid(p)) turn(c, b, yawOf(toward(p.location, c.boss.location))); } },   // 빗나가면 자루가 표적 쪽을 향함
    S3: { name: "훔친 폭탄", tell: "none", anim: "cast", wu: 18, act: 2, link: 6, rec: 14,
      onWu(c) { sound(c.dim, c.boss.location, "random.fuse", 1.2, 1, 32); },
      onAct(c, b, cur) { const p = c.target, at = p ? p.location : fwd(cur.at, cur.dir, 5); keg(c, b, at, 10, 30); keg(c, b, fwd(at, dirOf(rand(0, 360)), 3.5), 10, 30); } },
    S4: { name: "졸개 부르기", tell: "none", anim: "roar", wu: 20, act: 2, link: 6, rec: 16,
      onWu(c) { sound(c.dim, c.boss.location, "note.flute", 2, 1.4, 48); },
      onAct(c, b) { call(c, b, b.phase >= 2 ? ["goblin_grunt", "goblin_grunt", "goblin_shaman"] : ["goblin_grunt", "goblin_grunt", "goblin_bomber"]); } },
    U: { name: "보물 폭탄 잔치", tip: "원 밖으로 — 반짝이는 주머니는 욕심", title: true, tell: "red", strong: true, anim: "roar", wu: 40, act: 72, rec: 40,
      onAct(c, b, cur) {
        b.vars.ultDone = true;
        const wave = () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          const list = combatants(c.dim, cur.at, 40).slice(0, 4);
          for (const p of list) {
            const k = keg(c, b, p.location, 14, 0, { r: 2.8, pct: 12, tell: "red", strong: true, color: "red" });
            for (let i = 0; i < 2 && p === list[0]; i++) coin(c, fwd(k.pos, dirOf(rand(0, 360)), rand(1, 2.4)), 2);   // 금화 주머니 2개: 원 안에 떨어진다
          }
          sound(c.dim, cur.at, "random.orb", 0.6, 1, 40);
        };
        wave(); for (let i = 1; i < 5; i++) later(i * 14, wave);
      },
      onRec(c) { say(c, "§e빈 자루를 털고 있습니다 — §f지금!", 30); } },
  },
  combos: {
    1: [
      { seq: ["P1", "P1c"], max: 4, w: 3 },
      { seq: ["P2", { m: "P1", d: 8 }, "P1c"], min: 3, max: 9, w: 2 },
      { seq: ["BF", "S1"], max: 8, w: 2 },
      { seq: ["S1"], min: 6, max: 14 },
      { seq: ["S3", "P2"], min: 3, w: 2 },
      { seq: ["DASH", "P2"], min: 9, w: 3 },
      { seq: ["SS", "S2"], max: 12, w: 9, when: (c, b) => now() >= (b.vars.s2At ?? Infinity) },                   // 25초마다
    ],
    2: [
      { seq: ["P1", "P1c", "SS", { m: "S2", d: 8 }], max: 4, w: 3 },                                            // 연타 뒤에 돌아 들어온다
      { seq: ["S1", { m: "S1b", d: 10 }], min: 4, max: 14, w: 2 },
      { seq: ["BF", "S1", { m: "S1b", d: 10 }], max: 5 },
      { seq: ["S4", "S3"], w: 2, when: (c, b) => adds(b).length < 2 },
      { seq: ["P2", { m: "P1", d: 8 }, "P1c"], min: 3, max: 9, w: 2 },
      { seq: ["S3", "P2"], min: 3 },
      { seq: ["DASH", "P2"], min: 9, w: 3 },
    ],
    3: [
      { seq: ["P2", "P3", "S2"], min: 2, max: 9, w: 3 },
      { seq: ["S3", "S1"], min: 3, w: 2 },
      { seq: ["P1", "P1c"], max: 4, w: 2 },
      { seq: ["DASH", "P2"], min: 9, w: 3 },
      { seq: ["SS", "S2"], max: 12, w: 3, when: (c, b) => !b.vars.sack?.full },                                 // 자루가 비었으면 다시 채우려 든다
    ],
  },
  reactions: {
    guard: { seq: ["SS", "S2"], after: 30, cd: 160 },                                                           // 가드는 앞만 막는다
    behind: { seq: (c, b) => (now() - (b.vars.turnAt ?? -999) < 100 ? ["TURN", "BF"] : ["TURN"]), after: 20, cd: 50 },
    far: { seq: (c, b) => (adds(b).length < 3 ? ["S1", "S4"] : ["S1"]), after: 100, cd: 160 },
    flee: { seq: ["LAUGH", "DASH", "P2"], after: 1, cd: 140 },
  },
  tick(c, b) {
    const v = b.vars, t = now();
    if (!v.sack) { v.sack = { full: true, hits: 0, loot: [], gold: false }; v.s2At = t + 300; sweepProps(c); }
    tickKegs(c, b); holdOn(b); oweUlt(b);
    if (v.lootDue && b.mode === "idle" && !b.cur && !b.pending) { v.lootDue = false; b.q = [{ m: "LOOT" }]; b.next = t; }
    else if (idle(b) && c.target && t >= (v.sipCd ?? 0)) { const p = drinker(c); if (p) { v.sipCd = t + 200; v.mark = p; b.q = [{ m: "S2" }]; b.next = t; } }   // 회복 반응: 마시는 사람에게 즉시
    if (!c.target && t % 100 === 0) { dismiss(b); clearKegs(b); }
  },
  onHurt(c, b, by, damage, lvl) {
    const v = b.vars, s = v.sack, w = lvl >= 3 ? 2 : 1;
    freeIf(c, b, by, w);
    if (!s || !isBehind(c, b, by) || b.mode === "phase") return 1;
    try { const h = hpOf(c.boss); if (h && h.currentValue > 1) h.setCurrentValue(Math.max(1, h.currentValue - damage * 0.3)); } catch {}   // 등의 자루 = 약점 ×1.3
    FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 1.8 }, "gold", 1.6, 6);
    if (s.full && (s.hits += w) >= 3) burstSack(c, b);
    return 2;
  },
  onParry(c, b) { if (b.cur?.id === "P1c") posture(c, b, 3); },
  onPhase(c, b, to) {
    if (to === 2) later(20, () => { if (valid(c.boss)) call(c, b, ["goblin_grunt", "goblin_grunt"]); });
    if (to === 3 && b.vars.sack && !b.vars.burst) { b.vars.sack.gold = true; b.vars.sack.full = true; later(30, () => valid(c.boss) && say(c, "§6자루가 금빛으로 빛납니다 — §f지금 터뜨리면 금화 3배", 50)); }
  },
  onGroggy(c, b) { b.vars.hold = null; },
  onDeath(c, b) { clearKegs(b); dismiss(b, 40); try { for (const it of b.vars.sack?.loot ?? []) c.dim.spawnItem(it, c.boss.location); } catch {} },   // 자루 속에 남은 것은 시체에서 나온다
});

// ───────── 4.6 잿불 주술사 아그니 (db_x_nether_39) — 「보라 섬광 = 순간이동, 그림자 있는 것이 진짜 · 시전자는 붙어서 끊는다」 ─────────
// 제단 화로 넷(등장 자리 대각선 9블록): 켜진 수 = 십자 줄 수 = 의식 고리 수, 건너뛰기는 켜진 화로로만
//   끄기: 아그니가 6블록 밖일 때 3타(강타 2타 몫). 켜기: 폭탄병 졸개가 달려가 8초 · 아그니가 직접 40틱(끊을 수 있음) · 60% 에 하나 저절로
//   모두 꺼지면 지팡이 근접전만 + 자세 회복 정지
const R2 = 0.75;
const lit = (b) => (b.vars.br ?? []).filter((o) => o.lit);
const anyLit = (c, b) => lit(b).length > 0;
const brName = (o) => (o.lit ? "§6제단 화로 §c(불)" : "§8꺼진 화로");
function braziers(c, b) {
  const v = b.vars; if (v.br) return v.br;
  sweepProps(c);
  const h = (v.home = ground(c.dim, c.boss.location));
  v.br = [45, 135, 225, 315].map((a) => {
    const d = dirOf(a); let far = 9;
    try { const hit = c.dim.getBlockFromRay({ x: h.x, y: h.y + 1, z: h.z }, d, { maxDistance: 9, includePassableBlocks: false }); if (hit?.block) far = Math.max(3, Math.hypot(hit.block.location.x + 0.5 - h.x, hit.block.location.z + 0.5 - h.z) - 1.5); } catch {}
    const o = { pos: ground(c.dim, fwd(h, d, far)), lit: true, n: 0, e: null, hp: 0 };
    raiseProp(c, o, brName(o));
    return o;
  });
  return v.br;
}
function setFire(c, b, o, on) {
  o.lit = on; o.n = 0; try { if (valid(o.e)) o.e.nameTag = brName(o); } catch {}
  if (on) { FX.pillar(c.dim, o.pos, "fire", 6, 1.6, 14); sound(c.dim, o.pos, "fire.ignite", 0.8, 1.2, 40); }
  else { FX.smoke(c.dim, o.pos, "grey", 3, 20); sound(c.dim, o.pos, "random.fizz", 0.7, 1.2, 40); }
}
function tickBraziers(c, b) {
  const v = b.vars, t = now(), boss = c.boss.location;
  for (const o of braziers(c, b)) {
    if (!valid(o.e)) { if (t % 40 === 0) raiseProp(c, o, brName(o)); continue; }
    if (o.lit && t % 20 === 0) FX.flame(c.dim, o.pos, "fire", 2.6, 1.4, 22);
    const n = hitsOn(o); if (!n || !o.lit) continue;
    if (dist2(o.pos, boss) <= 6) {                                                 // 곁에 있으면 꺼지지 않는다 → 유인해서 떼어 놓고
      FX.spark(c.dim, { ...o.pos, y: o.pos.y + 1 }, "red", 1.4, 6);
      if (t >= (v.brTip ?? 0)) { v.brTip = t + 300; say(c, "§7아그니가 곁에 있으면 화로는 꺼지지 않습니다 — §f멀리 끌어내세요", 40); }
      continue;
    }
    let who = null, best = 6; for (const p of combatants(c.dim, o.pos, 6)) { const d = dist2(p.location, o.pos); if (d < best) { best = d; who = p; } }
    if (who) { v.snuffer = who; v.snuffAt = t; }
    if ((o.n += n) < 3) { FX.smoke(c.dim, o.pos, "grey", 1.6, 8); continue; }
    setFire(c, b, o, false);
    const left = lit(b).length;
    if (left) say(c, `§7화로가 꺼졌습니다 §f(남은 불 ${left})`, 30); else title(c.dim, boss, "§7§l제단의 불이 모두 꺼졌다", "§f아그니에게 남은 것은 지팡이뿐입니다", 48, 40);
  }
  // 불씨 운반: 폭탄병 하나가 꺼진 화로로 달려가 8초 동안 불을 붙인다 (가는 길에 잡으면 끝)
  const r = v.runner;
  if (r && (!valid(r.e) || r.o.lit)) { try { if (valid(r.e)) r.e.removeEffect("slowness"); } catch {} v.runner = null; }
  else if (r) {
    const l = r.e.location, d = dist2(l, r.o.pos);
    if (d > 1.6) { const k = toward(l, r.o.pos); r.at = 0; try { r.e.teleport({ x: l.x + k.x * 0.22, y: l.y, z: l.z + k.z * 0.22 }, { facingLocation: r.o.pos }); } catch {} }
    else { r.at ||= t; if (t % 20 === 0) FX.spark(c.dim, { ...r.o.pos, y: r.o.pos.y + 1 }, "gold", 1.4, 8); if (t - r.at >= 160) { setFire(c, b, r.o, true); say(c, "§c화로가 다시 타오릅니다", 24); } }
  } else if (t % 40 === 0) {
    const o = v.br.find((x) => !x.lit), e = o && adds(b).find((x) => x.typeId === "rpg:m_goblin_bomber");
    if (e) { v.runner = { e, o, at: 0 }; try { e.nameTag = "§c불씨 운반 고블린"; e.addEffect("slowness", 20000, { amplifier: 255, showParticles: false }); } catch {} }
  }
}
const nearestOut = (c, b) => (b.vars.br ?? []).filter((o) => !o.lit).sort((x, y) => dist2(x.pos, c.boss.location) - dist2(y.pos, c.boss.location))[0];
function ember(c, at) {                                                            // 잔불 자국 2초 (3페이즈)
  const g = ground(c.dim, at);
  fx(c.dim, "disc", "fill_gold", g, { size: 2.4, dur: 40 }); FX.flame(c.dim, g, "fire", 1.2, 1.2, 40);
  for (const k of [10, 20, 30]) later(k, () => { if (valid(c.boss)) for (const p of combatants(c.dim, g, 3)) if (dist2(p.location, g) <= 1.2) burn(p, 1); });
}
const beamFx = (c, at, d, t = 8) => { FX.beam(c.dim, at, d, 16, "fire", 2.6, t); sound(c.dim, at, "mob.blaze.shoot", 0.7, 1, 40); };

defineBoss2("db_x_nether_39", {
  radius: R2, height: 3.4, rest: [18, 14, 12],
  moves: {
    // 이동
    APP: { name: "다가서기", tell: "none", chain: true, anim: "idle", wu: 2, act: 10, link: 2, rec: 10,        // 화로가 다 꺼졌을 때만 스스로 다가온다
      onAct(c, b, cur) { const p = c.target; if (!p) return; const go = Math.min(10, dist2(p.location, cur.at) - 2.5); if (go > 0.5) glide(c, b, fwd(cur.at, toward(cur.at, p.location), go), 10); } },
    BACK: { name: "뒷걸음", tell: "none", chain: true, anim: "idle", wu: 2, act: 12, link: 2, rec: 10,
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, -2.5), 12); } },
    HOP: { name: "불꽃 건너뛰기", tell: "purple", armor: true, anim: "cast", wu: 10, act: 2, link: 2, rec: 10,   // 켜진 화로로. 떠난 자리엔 그림자 없는 잔불 분신(10틱 뒤 터짐)
      onAct(c, b, cur) {
        const v = b.vars, p = c.target, from = { ...c.boss.location };
        const o = lit(b).filter((x) => dist2(x.pos, from) > 4).sort((x, y) => (p ? dist2(y.pos, p.location) - dist2(x.pos, p.location) : 0))[0];
        v.close = 0; v.hopCd = now() + 160;
        if (!o) { glide(c, b, fwd(from, cur.dir, -4), 6); return; }
        const to = ground(c.dim, fwd(o.pos, toward(o.pos, v.home), 2));
        try { c.boss.teleport(to); } catch {}
        aim(c, b); FX.burst(c.dim, to, "purple", 3, 8); fx(c.dim, "disc", "circle_purple", to, { size: 2.2, dur: 20 }); sound(c.dim, to, "mob.endermen.portal", 1.2, 1, 40);   // 그림자 있는 쪽이 진짜
        FX.flame(c.dim, from, "fire", 3.4, 1.5, 12);
        later(10, () => { if (!valid(c.boss)) return; FX.burst(c.dim, from, "red", 3.2, 10); for (const q of combatants(c.dim, from, 3)) if (dist2(q.location, from) <= 2) strike(c, b, q, 6, { tell: "white", strong: false, kb: 0.8, from }); });
      } },
    GO: { name: "화로로", tell: "none", chain: true, anim: "idle", wu: 2, act: 20, link: 2, rec: 10,           // 도망 반응: 가장 가까운 꺼진 화로로 간다
      onAct(c, b) { const o = nearestOut(c, b); if (o) glide(c, b, fwd(o.pos, toward(o.pos, b.vars.home), 1.8), 20); } },
    RELIT: { name: "화로 되살리기", tell: "none", heal: true, anim: "cast", wu: 40, act: 2, rec: 14,           // 끊을 수 있다
      onAct(c, b) { const o = nearestOut(c, b); if (o && dist2(o.pos, c.boss.location) <= 5) { setFire(c, b, o, true); say(c, "§c아그니가 화로를 되살렸습니다", 24); } } },
    // 근접
    P1: { name: "지팡이 찌르기", tell: "white", melee: true, anim: "strike", wu: 12, act: 14, link: 4, rec: 16,   // 찌르고 그대로 올려친다
      hits: [{ t: 0, len: 3, shape: ["line", 2.5 + R2, 1.4], dmg: 5 },
        { t: 11, len: 3, shape: ["cone", 2.5 + R2, 90], dmg: 7, kb: 0.9, up: 0.5, fx: (c, at, d) => FX.slash(c.dim, { x: at.x + d.x * 1.6, y: at.y + 1.4, z: at.z + d.z * 1.6 }, d, "red", 3) }] },
    P2: { name: "화로 흔들기", tell: "white", melee: true, anim: "slam", wu: 16, act: 6, link: 6, rec: 18,
      hits: [{ t: 0, len: 6, shape: ["circle", 3 + R2], dmg: 8, kb: 0.8, onHit: (c, b, p) => burn(p, 2),
        fx: (c, at) => { FX.wave(c.dim, at, 3 + R2, "red", 8); FX.flame(c.dim, at, "fire", 3, 3, 10); for (const p of combatants(c.dim, at, 5)) if (dist2(p.location, at) <= 3 + R2 && has(p, "bw_guard")) burn(p, 1); } }] },   // 막아도 불 1초
    SKIRT: { name: "잿불 쓸기", tell: "white", anim: "strike", noTurn: true, wu: 10, act: 3, link: 2, rec: 14,   // 뒤잡기 반응: 치마자락으로 뒤 반원
      onAct(c, b, cur) { cur.dir = dirOf(b.yaw + 180); },
      hits: [{ t: 0, len: 3, shape: ["cone", 3 + R2, 180], dmg: 5, kb: 1.0, fx: (c, at) => FX.wave(c.dim, at, 3 + R2, "red", 6) }] },
    // 기술
    S1: { name: "화염 줄기", tell: "green", anim: "cast", noTurn: true, wu: 18, act: 8, link: 8, rec: 18,
      onWu(c, b) { aim(c, b); lineFx(c, c.boss.location, dirOf(b.yaw), 16 + R2, 2.6, 18, "gold"); },
      hits: [{ t: 0, len: 8, shape: ["line", 16 + R2, 2.6], dmg: 10, onHit: (c, b, p) => burn(p, 3), fx: (c, at, d) => beamFx(c, at, d) }] },
    S1s: { name: "화염 줄기", tell: "green", anim: "cast", noTurn: true, wu: 18, act: 12, link: 8, rec: 18,     // 쓸기: 표적을 지나 66° (앞 줄기와 반대로)
      onWu(c, b, cur) {
        aim(c, b); const s = (b.vars.swing = -(b.vars.swing ?? 1)); cur.ctx.s = s;
        lineFx(c, c.boss.location, dirOf(b.yaw + s * 33), 16 + R2, 2.6, 30, "gold"); turn(c, b, b.yaw - s * 33); lineFx(c, c.boss.location, dirOf(b.yaw), 16 + R2, 2.6, 18, "gold");
      },
      onAct(c, b, cur) { for (let k = 1; k <= 11; k++) later(k, () => { if (!valid(c.boss) || b.cur !== cur) return; turn(c, b, b.yaw + cur.ctx.s * 6); if (k % 3 === 0) FX.beam(c.dim, c.boss.location, dirOf(b.yaw), 16, "fire", 2.6, 4); }); },
      hits: [{ t: 0, len: 12, aim: true, shape: ["line", 16 + R2, 2.6], dmg: 10, onHit: (c, b, p) => burn(p, 3), fx: (c, at, d) => beamFx(c, at, d, 4) }] },
    S2: { name: "제단의 십자", tell: "white", anim: "roar", noTurn: true, wu: 22, act: 6, rec: 20,             // 켜진 화로마다 아그니를 지나는 불줄기
      onWu(c, b, cur) {
        const l = c.boss.location, wu = cur.wuEnd - now();
        cur.ctx.lines = lit(b).map((o) => {
          const far = dist2(o.pos, l), d = far < 0.6 ? dirOf(b.yaw) : toward(o.pos, l), len = Math.min(44, far + 14);
          lineFx(c, o.pos, d, len, 2.6, wu, "gold"); FX.pillar(c.dim, o.pos, "fire", 7, 1.6, wu);
          return { at: { x: o.pos.x, y: l.y, z: o.pos.z }, d, len };
        });
      },
      onAct(c, b, cur) {
        const L = cur.ctx.lines ?? [];
        for (const q of L) FX.beam(c.dim, q.at, q.d, q.len, "fire", 2.6, 8);
        sound(c.dim, c.boss.location, "mob.blaze.shoot", 0.5, 1.2, 48);
        sweep(c, b, cur, 6, (p) => L.some((q) => inShape(p, ["line", q.len, 2.6], q.at, q.d)), 12, { onHit: (p) => burn(p, 2) });
      } },
    S3: { name: "낙인", tell: "none", anim: "cast", wu: 18, act: 8, link: 4, rec: 14,                          // 표적 발밑 + 2블록 옆, 6틱 차
      onWu(c, b, cur) {
        const v = b.vars, t = now(), p = v.mark && valid(v.mark) ? v.mark : v.snuffer && valid(v.snuffer) && t - (v.snuffAt ?? -999) < 100 ? v.snuffer : c.target; v.mark = null;   // 마시는 사람 · 화로 끄는 사람 먼저
        if (!p) return;
        let vel = { x: 0, z: 0 }; try { vel = p.getVelocity(); } catch {}
        const sp = Math.hypot(vel.x, vel.z), d = sp > 0.05 ? { x: vel.x / sp, z: vel.z / sp } : dirOf(rand(0, 360)), o = { onHit: (q) => burn(q, 2), onLand: (g) => FX.flame(c.dim, g, "fire", 3, 2.4, 10) };
        sound(c.dim, c.boss.location, "fire.ignite", 0.6, 1.2, 40);
        drop(c, b, cur, p.location, 2.4, 18, 9, o); drop(c, b, cur, fwd(p.location, d, 2), 2.4, 24, 9, o);
      } },
    S4: { name: "불씨 졸개 부르기", tell: "none", heal: true, anim: "cast", wu: 22, act: 2, link: 8, rec: 18,   // 예비 중에 끊으면(자세 피해 ×2) 소환 취소
      onWu(c) { FX.crack(c.dim, c.boss.location, "lava", 5, 22); sound(c.dim, c.boss.location, "dig.sand", 0.6, 1.4, 40); },
      onAct(c, b) { call(c, b, b.phase >= 2 ? ["goblin_bomber", "moss_troll"] : ["goblin_bomber", "coal_golem"]); } },
    U: { name: "잿불 의식", tip: "고리 사이 틈으로 — 꺼진 화로만큼 고리가 빕니다", title: true, tell: "red", strong: true, anim: "roar", wu: 40, act: 70, rec: 40,
      onWu(c, b) { const h = b.vars.home; if (!h) return; FX.burst(c.dim, c.boss.location, "purple", 3, 8); try { c.boss.teleport(h); } catch {} fx(c.dim, "disc", "circle_purple", h, { size: 2.2, dur: 30 }); },   // 가운데 제단으로
      onAct(c, b, cur) {
        b.vars.ultDone = true;
        const at = ground(c.dim, cur.at), R = [8, 13, 18].slice(0, Math.max(1, lit(b).length));                  // 고리 수 = 켜진 화로 수 (최소 1)
        R.forEach((r, i) => later(1 + i * 22, () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          fx(c.dim, "disc", "donut_red", at, { size: r * 2, dur: 22 }); sound(c.dim, at, "block.bell.hit", 0.5, 1, 48);
          later(22, () => {
            if (!valid(c.boss) || b.cur !== cur) return;
            FX.wave(c.dim, at, r, "red", 8); shake(c.dim, at, 0.4, 0.4, 32); sound(c.dim, at, "mob.blaze.shoot", 0.5, 1.2, 48);
            sweep(c, b, cur, 2, (p) => { const d = dist2(p.location, at); return d >= r * 0.42 && d <= r && Math.abs(p.location.y - at.y) < 5; }, 13, { tell: "red", strong: true, from: at, onHit: (p) => burn(p, 3) });
          });
        }));
      },
      onRec(c) { say(c, "§e무릎 꿇고 숨을 고릅니다 — §f지금!", 30); } },
  },
  combos: {
    1: [
      { seq: ["S1"], min: 4.5, w: 3, when: anyLit },
      { seq: ["S3", "S1"], min: 4.5, w: 2, when: anyLit },
      { seq: ["P1", "BACK", "S3"], max: 4.5, w: 3, when: anyLit },
      { seq: ["S2"], w: 2, when: anyLit },
      { seq: ["P1"], max: 4.5 },
      { seq: ["P2"], max: 4.2 },
      { seq: ["APP", "P1"], min: 4.5, w: 0.02 },                                                                  // 불이 있으면 사실상 고르지 않는다
      { seq: ["APP", "P2"], min: 4.5, when: (c, b) => !anyLit(c, b) },
    ],
    2: [
      { seq: ["HOP", { m: "S2", d: 10 }], w: 3, when: anyLit },                                                   // 도착하자마자 십자
      { seq: ["S4", "S1"], min: 4, w: 2, when: (c, b) => anyLit(c, b) && adds(b).length < 3 },
      { seq: ["P2", "HOP"], max: 4.2, w: 3, when: anyLit },
      { seq: ["S1"], min: 4.5, w: 2, when: anyLit },
      { seq: ["S3", "S1"], min: 4.5, w: 2, when: anyLit },
      { seq: ["P1"], max: 4.5 },
      { seq: ["P2"], max: 4.2 },
      { seq: ["APP", "P1"], min: 4.5, w: 0.02 },
      { seq: ["APP", "P2"], min: 4.5, when: (c, b) => !anyLit(c, b) },
    ],
    3: [
      { seq: ["S1", { m: "S1s", d: 14 }], min: 4.5, w: 3, when: anyLit },
      { seq: ["S3", "S2"], w: 2, when: anyLit },
      { seq: ["P1", "P2", "HOP"], max: 4.5, w: 3, when: anyLit },
      { seq: ["P1", "P2"], max: 4.5 },
      { seq: ["P2"], max: 4.2 },
      { seq: ["APP", "P1"], min: 4.5, w: 0.02 },
      { seq: ["APP", "P1", "P2"], min: 4.5, when: (c, b) => !anyLit(c, b) },
    ],
  },
  reactions: {
    guard: { seq: ["P2"], after: 30, cd: 120 },
    behind: { seq: (c, b) => (anyLit(c, b) ? ["SKIRT", "HOP"] : ["SKIRT", "BACK"]), after: 30, cd: 80 },
    far: { seq: (c, b) => (anyLit(c, b) ? ["S1", "S3"] : ["APP", "P1"]), after: 100, cd: 160 },
    flee: { seq: (c, b) => (nearestOut(c, b) ? ["GO", "RELIT"] : anyLit(c, b) ? ["S1"] : ["APP", "P1"]), after: 60, cd: 200 },   // 건너뛴 직후의 먼 거리는 도망이 아니다 → 3초 넘게 멀 때만
  },
  tick(c, b) {
    const v = b.vars, t = now(), p = c.target, l = c.boss.location;
    tickBraziers(c, b); oweUlt(b);
    const fires = lit(b).length;
    v.close = p && dist2(p.location, l) < 4 ? (v.close ?? 0) + 1 : 0;
    if (!fires) b.lastHit = t;                                                     // 불이 없으면 자세가 돌아오지 않는다
    if (idle(b) && p) {
      const d = t >= (v.sipCd ?? 0) && fires ? drinker(c) : null;
      if (d) { v.sipCd = t + 160; v.mark = d; b.q = [{ m: "S3" }]; b.next = t; }                                // 회복 반응: 마시는 자리에 낙인
      else if (fires && v.close >= 40 && t >= (v.hopCd ?? 0)) { b.q = [{ m: "HOP" }]; b.next = t; }             // 2초 넘게 붙으면 건너뛴다
    }
    if (b.phase === 3 && t % 6 === 0) { const a = v.trail; if (!a || dist2(a, l) > 0.8) { v.trail = { ...l }; if (a && dist2(a, l) < 6) ember(c, a); } }
    if (!p && t % 100 === 0) { dismiss(b); for (const o of v.br) if (!o.lit) setFire(c, b, o, true); }          // 싸움이 끝나면 처음으로
  },
  onPhase(c, b, to) {
    if (to !== 2 || b.vars.relit) return;
    const o = (b.vars.br ?? []).find((x) => !x.lit); if (!o) return;
    b.vars.relit = true; later(20, () => { if (valid(c.boss)) { setFire(c, b, o, true); say(c, "§c꺼진 화로 하나가 저절로 타오릅니다", 30); } });
  },
  onDeath(c, b) { wipe((b.vars.br ?? []).map((o) => o.e)); dismiss(b, 40); },
});

// ───────── 4.7 오크 전쟁 족장 우르그 (db_orc_outpost) — 「박자를 읽어라 · 빈틈(물약)을 보이면 벌이 온다」 ─────────
// 북 박자 14 / 12 / 10틱(페이즈). 모든 기술은 박 위에서 시작해 정확히 n박 뒤에 친다 → 기술을 페이즈별 박 길이로 따로 만든다(P2_1 · P2_2 · P2_3)
// 북(등 뒤 · 약타 10대 분량): 뒤에서, 또는 낙뢰 · 난타로 북을 앞에 돌렸을 때 앞에서도 맞음. 부수면 낙뢰 삭제 · 졸개 60틱 겁먹음 · 판정이 박보다 6틱 늦음 · 궁극기 약화
const R3 = 1.1, BEAT = [14, 12, 10];
const drumOk = (c, b) => !b.vars.broken;
const thump = (c, at, pitch = 0.6, vol = 1.2) => sound(c.dim, at, "note.bd", pitch, vol, 48);
function breakDrum(c, b) {
  b.vars.broken = true; stun(b, 60);
  FX4.debris(c.dim, { ...c.boss.location, y: c.boss.location.y + 2 }, "rock", 3, 16); sound(c.dim, c.boss.location, "random.break", 0.6, 1.4, 48);
  title(c.dim, c.boss.location, "§6§l북이 찢어졌다!", "§f박자가 흐트러집니다 — 반 박 늦게 옵니다", 48, 40);
}
/** 번개 줄: 우르그 정면 기준 yaw 에서 n 줄 */
const rays = (yaw, n) => Array.from({ length: n }, (_, i) => dirOf(yaw + i * (360 / n)));
function urgMoves(ph) {
  const B = BEAT[ph - 1], s = (id) => `${id}_${ph}`;
  const step = (name, side) => ({ name, tell: "none", chain: true, anim: "idle", wu: 2, act: B - 4, link: 1, rec: 10,   // 한 박에 한 걸음
    onAct(c, b, cur) {
      const p = c.target; if (!p) return;
      const v = b.vars, t = now(); if (side && t - (v.sideAt ?? -999) > 3 * B) v.side = Math.random() < 0.5 ? 90 : -90;                         // 한 연계 안에서는 같은 쪽으로
      if (side) v.sideAt = t;
      const d = side ? dirOf(b.yaw + v.side) : toward(cur.at, p.location), far = side ? 1.5 : Math.min(2, dist2(p.location, cur.at) - 3.5);
      if (far > 0.3) glide(c, b, fwd(cur.at, d, far), B - 5, 0.3, (at) => { FX4.dust(c.dim, at, "brown", 2.5, 6); sound(c.dim, at, "mob.ravager.step", 0.7, 1, 32); });
    } });
  const hammer = (extra) => ({ name: "천둥 망치", tell: "white", strong: true, melee: ph === 1, feint: !!extra, anim: "slam", wu: 2 * B + extra, act: 3, link: 12, rec: 26,
    onWu(c, b, cur) {
      later(B, () => { if (valid(c.boss) && b.cur === cur) FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 3.6 }, "gold", 2, 8); });                      // 망치에 전기
      if (extra) later(2 * B - 2, () => { if (valid(c.boss) && b.cur === cur) { FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 4 }, "white", 2.6, 6); sound(c.dim, c.boss.location, "random.anvil_land", 1.8, 0.5, 32); } });   // 엇박: 망치가 한 번 더 들린다
    },
    hits: [{ t: 0, len: 3, shape: ["line", (ph > 1 ? 10 : 4) + R3, 1.6], dmg: 16, kb: 1.0,
      fx: (c, at, d) => { impact(c, fwd(at, d, 3), 2, "gold", "random.explode", 0.8); if (ph > 1) { FX.beam(c.dim, at, d, 10 + R3, "lightning", 1.6, 8); sound(c.dim, at, "ambient.weather.thunder", 1.4, 0.6, 48); } } }] });   // 2페이즈부터 세로 번개
  return {
    [s("WALK")]: step("쿵쿵 걸음", false),
    [s("SIDE")]: step("옆걸음", true),
    [s("P1")]: hammer(0),
    [s("P1F")]: hammer(B >> 1),
    [s("P2")]: { name: "망치 가로 2연", tell: "white", melee: true, anim: "strike", wu: B, act: B + 4, link: 6, rec: 18,                                             // 박에 크게, 다음 박에 되돌려
      onAct(c, b, cur) {
        later(Math.max(1, B - 9), () => { if (valid(c.boss) && b.cur === cur) { setAnim(c.boss, "idle"); flash(c.boss, "white"); } });
        later(Math.max(2, B - 7), () => { if (valid(c.boss) && b.cur === cur) setAnim(c.boss, "strike"); });
      },
      hits: [0, B].map((t) => ({ t, len: 4, shape: ["cone", 4.5 + R3, 150], dmg: 9, kb: t ? 0.9 : 0.4, fx: (c, at, d) => { FX.slash(c.dim, { x: at.x + d.x * 2.6, y: at.y + 1.6, z: at.z + d.z * 2.6 }, d, "white", 5); sound(c.dim, at, "random.anvil_land", 1.4, 0.5, 32); } })) },
    [s("P3")]: { name: "박치기", tell: "white", melee: true, anim: "strike", wu: B, act: 3, link: 4, rec: 14,
      hits: [{ t: 0, len: 3, shape: ["cone", 2 + R3, 70], dmg: 8, kb: 0.5, effects: [["slowness", 10, 3]] }] },                                                       // 비틀 10틱
    [s("P4")]: { name: "어깨 걸이", tell: "red", strong: true, melee: true, anim: "strike", wu: Math.ceil(24 / B) * B, act: 4, link: 12, rec: 22,                       // 잡기(2페이즈부터): 붙잡아 2박 뒤 메친다
      hits: [{ t: 0, len: 4, shape: ["cone", 2.5 + R3, 110], dmg: 8,
        onHit: (c, b, p) => grab(c, b, p, 2 * B, 8, () => { strike(c, b, p, 10, { tell: "red", strong: false, kb: 1.2, up: 0.2 }); impact(c, p.location, 2, "white", "random.explode", 0.9); }) }] },
    [s("DRUM")]: { name: "북 치기", tell: "white", anim: "strike", noTurn: true, wu: B, act: 3, rec: 14,                                                                // 뒤잡기 반응: 등의 북으로 뒤 반원을 쳐냄
      onAct(c, b, cur) { cur.dir = dirOf(b.yaw + 180); },
      hits: [{ t: 0, len: 3, shape: ["cone", 3 + R3, 180], dmg: 8, kb: 1.5, fx: (c, at) => { FX.wave(c.dim, at, 3 + R3, "white", 6); thump(c, at, 0.5, 1.6); } }] },
    [s("S1")]: { name: "멧돼지 돌격", tell: "white", strong: true, anim: "strike", noTurn: true, wu: 2 * B, act: 10, link: 10, rec: 22,
      onWu(c, b, cur) {
        aim(c, b); lineFx(c, c.boss.location, dirOf(b.yaw), 18 + R3, 3, 2 * B, "white");
        for (const k of [1, B]) later(k, () => { if (valid(c.boss) && b.cur === cur) { FX4.dust(c.dim, c.boss.location, "brown", 3, 8); sound(c.dim, c.boss.location, "mob.ravager.step", 0.6, 1.2, 40); } });   // 땅을 두 번 찬다
      },
      onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, 18), 10); },
      hits: [{ t: 0, len: 10, follow: true, shape: ["line", 1.5 + R3, 3], dmg: 15, kb: 1.6, up: 0.4 }] },
    [s("S2")]: { name: "전쟁 북 낙뢰", tell: "none", anim: "cast", wu: B, act: 3 * B + 2, rec: 20,                                                                      // 4박 연타: 박마다 표적 발밑에 한 박 뒤 떨어지는 번개
      onWu(c, b, cur) {
        const bolt = () => {
          if (!valid(c.boss) || b.cur !== cur) return;
          thump(c, c.boss.location, 0.9, 1.6);
          for (const p of combatants(c.dim, c.boss.location, 32).slice(0, 4)) drop(c, b, cur, p.location, 2.8, B, 9, { color: "blue", onLand: (g) => { FX.bolt(c.dim, g, "blue", 12, 3, 8); sound(c.dim, g, "ambient.weather.thunder", 1.6, 0.5, 32); } });
        };
        bolt(); for (let k = 1; k < 4; k++) later(k * B, bolt);
      } },
    [s("S3")]: { name: "무리 소집", tell: "none", armor: true, anim: "roar", wu: 3 * B, act: 2, link: 4, rec: 16,                                                       // 북을 세 번 크게
      onWu(c, b, cur) { thump(c, c.boss.location, 0.5, 2); for (const k of [B, 2 * B]) later(k, () => { if (valid(c.boss) && b.cur === cur) thump(c, c.boss.location, 0.5, 2); }); },
      onAct(c, b) { call(c, b, ph >= 2 ? ["orc_warrior", "orc_warrior", "war_boar", "orc_shaman"] : ["orc_warrior", "orc_warrior", "war_boar"]); } },
    [s("S4")]: { name: "대기 천둥", tip: "장판이 멈춘 뒤 밖으로", title: true, tell: "red", strong: true, anim: "slam", wu: 4 * B, act: 3, rec: 30,                     // 대기검기: 회복하는 사람에게. 장판이 3박 따라오다 마지막 박에 멈춤
      onWu(c, b, cur) {
        const v = b.vars, p = v.mark && valid(v.mark) ? v.mark : c.target; v.mark = null;
        cur.ctx.at = { ...c.boss.location }; if (!p) return;
        b.fixed = p;
        const pin = () => { if (!valid(c.boss) || b.cur !== cur) return; if (valid(p)) cur.ctx.at = shadow(c, p.location, 3.4, B, "red"); FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 3.6 }, "red", 2.4, 6); thump(c, c.boss.location, 0.8, 1.6); };
        pin(); for (let k = 1; k < 4; k++) later(k * B, pin);
        later(4 * B - 6, () => { if (valid(c.boss) && b.cur === cur) glide(c, b, cur.ctx.at, 6, 4); });                                                              // 넷째 박에 뛰어올라 내리찍는다
      },
      hits: [{ t: 0, len: 3, at: "ctx", shape: ["circle", 3.4], dmg: 30, kb: 1.8, up: 0.5, fx: (c, at) => { impact(c, at, 3.4, "red"); FX.bolt(c.dim, at, "gold", 14, 4, 8); } }],
      onRec(c) { say(c, "§e망치가 땅에 박혔습니다 — §f지금!", 30); } },
  };
}

defineBoss2("db_orc_outpost", {
  radius: R3, height: 4, rest: BEAT,
  moves: {
    ...urgMoves(1), ...urgMoves(2), ...urgMoves(3),
    U: { name: "천둥 북 난타", tip: "박자에 맞춰 줄 사이 빈 틈으로", title: true, tell: "red", strong: true, anim: "roar", noTurn: true, wu: 20, act: 64, rec: 40,   // 2박 뒤부터 2박마다 4파, 파마다 22.5° 회전 (정면 기준)
      onWu(c, b, cur) {
        const n = (cur.ctx.n = b.vars.broken ? 2 : 4); cur.ctx.yaw = b.yaw;                                                                                          // 북이 부서졌으면 맨손 난타: 2줄 · 10%
        for (const d of rays(b.yaw, n)) lineFx(c, c.boss.location, d, 18 + R3, 3, 20, "red");
      },
      onAct(c, b, cur) {
        b.vars.ultDone = true;
        const n = cur.ctx.n, at = { ...cur.at }, pct = n === 4 ? 15 : 10;
        const wave = (k) => {
          if (!valid(c.boss) || b.cur !== cur) return;
          const L = rays(cur.ctx.yaw + k * 22.5, n);
          for (const d of L) FX.beam(c.dim, at, d, 18 + R3, "lightning", 3, 6);
          thump(c, at, 0.5, 2); shake(c.dim, at, 0.5, 0.3, 40); sound(c.dim, at, "ambient.weather.thunder", 1.5, 0.6, 48);
          sweep(c, b, cur, 3, (p) => L.some((d) => inShape(p, ["line", 18 + R3, 3], at, d)), pct, { tell: "red", strong: true, kb: 0.8, from: at });
          if (k < 3) for (const d of rays(cur.ctx.yaw + (k + 1) * 22.5, n)) lineFx(c, at, d, 18 + R3, 3, 20, "red");
        };
        wave(0); for (let k = 1; k < 4; k++) later(k * 20, () => wave(k));
      },
      onRec(c, b) { say(c, b.vars.broken ? "§e숨을 몰아쉽니다 — §f지금!" : "§e북이 앞에 있습니다 — §f지금 북을 치세요!", 30); } },
  },
  combos: {
    1: [
      { seq: ["P2_1", "P1_1"], max: 5, w: 3 },
      { seq: ["P3_1", "P2_1"], max: 3.5, w: 2 },
      { seq: ["S1_1", "P1_1"], min: 6, w: 3 },
      { seq: ["S2_1"], min: 3, w: 2, when: drumOk },
      { seq: ["WALK_1", "WALK_1", "P2_1"], min: 5, max: 12, w: 2 },
      { seq: ["SIDE_1", "SIDE_1", "WALK_1", "P2_1"], min: 5, max: 10 },
      { seq: ["WALK_1", "WALK_1", "WALK_1", "WALK_1", "P2_1"], min: 10 },
    ],
    2: [
      { seq: ["P2_2", "P4_2"], max: 5, w: 3 },                                                                    // 둘째 가로 뒤 한 박 쉬고 잡기
      { seq: ["S1_2", "S1_2"], min: 6, w: 3 },                                                                    // 반대에서 다시
      { seq: ["S3_2", "S2_2"], w: 2, when: (c, b) => drumOk(c, b) && adds(b).length < 2 },
      { seq: ["S2_2"], min: 3, when: drumOk },
      { seq: ["P2_2", "P1_2"], max: 5, w: 2 },
      { seq: ["P3_2", "P2_2"], max: 3.5 },
      { seq: ["WALK_2", "WALK_2", "P2_2"], min: 5, max: 12, w: 2 },
      { seq: ["SIDE_2", "SIDE_2", "SIDE_2", "P1_2"], min: 5, max: 10 },
    ],
    3: [
      { seq: ["P2_3", "P1F_3"], max: 5, w: 3, when: drumOk },                                                     // 엇박 페인트 (북이 살아 있을 때만)
      { seq: ["P2_3", "P1_3"], max: 5 },
      { seq: ["S2_3", "S1_3"], min: 3, w: 2, when: drumOk },
      { seq: ["P3_3", "P4_3", "P1_3"], max: 3.6, w: 3 },
      { seq: ["S1_3", "P1_3"], min: 6, w: 2 },
      { seq: ["WALK_3", "WALK_3", "P2_3"], min: 5, max: 12, w: 2 },
    ],
  },
  reactions: {
    guard: { seq: (c, b) => [b.phase >= 2 ? `P4_${b.phase}` : "P3_1"], after: 30, cd: 120 },
    behind: { seq: (c, b) => [`DRUM_${b.phase}`], after: 30, cd: 60 },
    far: { seq: (c, b) => (adds(b).length < 3 ? [`S1_${b.phase}`, `S3_${b.phase}`] : [`S1_${b.phase}`]), after: 100, cd: 180 },
    flee: { seq: (c, b) => (adds(b).length < 4 ? [`S3_${b.phase}`] : [`S1_${b.phase}`]), after: 1, cd: 200 },                                                           // 북을 세 번 쳐 오크들을 보낸다
  },
  tick(c, b) {
    const v = b.vars, t = now(), B = BEAT[b.phase - 1], p = c.target;
    if (v.B !== B) { v.B = B; v.b0 = t; }
    if (b.mode === "phase") v.b0 = b.until + 6;                                                                   // 페이즈 포효가 끝나는 틱이 새 박자의 첫 박
    holdOn(b); oweUlt(b);
    if (p && (t - v.b0) % B === 0 && b.mode !== "phase") { thump(c, c.boss.location, v.broken ? 0.4 : 0.6, v.broken ? 0.5 : 1.2); FX4.dust(c.dim, c.boss.location, "brown", 2.2, 5); }
    if (idle(b) && p && t >= (v.s4Cd ?? 0)) { const d = drinker(c); if (d) { v.s4Cd = t + 400; v.mark = d; b.q = [{ m: `S4_${b.phase}` }]; b.next = t; } }   // 회복 반응: 대기 천둥 (쿨 400틱)
    if (b.mode === "idle" && !b.cur) {                                                                            // 모든 기술은 박 위에서 시작한다 (북이 부서지면 6틱 늦게)
      const nb = Math.max(b.next, t), r = (((nb - v.b0 - (v.broken ? 6 : 0)) % B) + B) % B;
      if (r) b.next = nb + B - r;
    }
    if (!p && t % 100 === 0) dismiss(b);
  },
  onHurt(c, b, by, damage, lvl) {
    const v = b.vars, w = lvl >= 3 ? 2 : 1, id = b.cur?.id ?? "";
    freeIf(c, b, by, w);
    const open = isBehind(c, b, by) || (id.startsWith("S2") && b.mode !== "wu") || (id === "U" && b.mode === "rec");   // 북이 닿는 때
    if (open && !v.broken && b.mode !== "phase") {
      v.drum = (v.drum ?? 10) - w;
      FX.spark(c.dim, { ...c.boss.location, y: c.boss.location.y + 2.4 }, "white", 1.6, 6); thump(c, c.boss.location, 1.4, 0.8);
      if (v.drum <= 0) breakDrum(c, b);
    }
    return b.mode === "rec" && (id.startsWith("P1") || id.startsWith("S4") || (id.startsWith("P4") && !v.hold)) ? 2 : 1;   // 박힌 망치 손 · 빗나간 잡기의 왼손
  },
  onGroggy(c, b) { b.vars.hold = null; },
  onDeath(c, b) { dismiss(b, 40); },
});
