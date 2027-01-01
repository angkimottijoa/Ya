// 공성전 — 성벽의 심장을 부수면 성문이 열리고, 수비대장을 쓰러뜨려야 메인 심장의 보호막이 걷힌다. 메인 심장이 부서지면 공격 쪽 승리.
//   모의 공성: 내 성을 수비대 상대로 친다 (혼자 됨, PvP 없음).  성 공격: 영주가 접속 중인 다른 성을 친다. 두 편 사이에만 PvP 가 켜진다.
//   심장은 둘레에 떠 있는 '맥' 으로만 다친다. 맥은 조금 깎일 때마다 자리를 옮기고, 때때로 맥동을 터뜨린다. 그 순간 패링하면 심장이 멎어 잠깐 세 배로 깎인다.
//   성은 빼앗기지 않는다. 끝나면 심장과 성문은 스스로 아문다. 도중에 서버가 꺼져도 다음에 켤 때 되돌린다 (r.mend, ST.war).
import { world, system, BlockPermutation, BlockVolume } from "@minecraft/server";
import { ActionFormData } from "./forms.js";
import { CASTLE_SITES } from "./castle_data.js";
import { data as pdata, addGold, msg } from "./player.js";
import { partyOf } from "./party.js";
import { TIERS } from "./fief_data.js";
import { FX, teleCircle } from "./bosses.js";
import { rawDamage } from "./boss2.js";

let F = null; export const bind = (api) => { F = api; };
const HOUR = 3600000, NODE = "rpg:castle_heart", GUARD = "rpg:m_castle_guard", CAPTAIN = "rpg:m_castle_captain", STEP = 5;
const MIN = [0, 6, 7, 8, 9, 10, 11, 12], HP = { wall: [0, 36, 44, 52, 60, 70, 80, 90], main: [0, 60, 72, 84, 96, 110, 125, 140] }, LV = [0, 40, 50, 60, 70, 80, 90, 100], BAND = [0, 2, 3, 3, 4, 4, 5, 5];
const PULSE = { wall: 220, main: 180 }, CAST = 30, REACH = 5, STUN = 100, SAFE = { lost: 24 * HOUR, held: HOUR };
const NAME = { wall: "성벽의 심장", main: "메인 심장" }, DEAD = [[["orange_stained_glass", "red_stained_glass"], "gray_stained_glass"], [["shroomlight"], "black_concrete"]];
const comma = (n) => String(Math.floor(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","), clock = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`, now = () => system.currentTick;
const online = (id) => world.getAllPlayers().find((p) => p.id === id), today = () => Math.floor((Date.now() + 9 * HOUR) / (24 * HOUR));
const flat = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), live = (e) => { try { return !!e?.isValid; } catch { return false; } };
export const fee = (t) => 1000 * t, prize = (t) => 1500 * t, plunder = (t) => 3000 * t;
/** 지금 벌어지는 공성전 (한 번에 하나) */
let B = null; export const busy = (k) => B?.k === k; export const current = () => B;

// ───────── 편 ─────────
const sideOf = (id) => (B ? B.att.has(id) ? 1 : B.def.has(id) ? 2 : 0 : 0);
/** 두 플레이어가 서로 칠 수 있나: 1 적 · -1 안 됨 · 0 공성전과 상관없음 */
export const side = (a, b) => { const x = sideOf(a), y = sideOf(b); return !x && !y ? 0 : x && y && x !== y && !B.mock ? 1 : -1; };
/** 수비대는 수비하는 쪽을 다치게 하지 않는다 */
export const spares = (e, p) => { try { return e.hasTag("siege_guard") && sideOf(p.id) !== 1; } catch { return false; } };
globalThis.__rpgSiege = { side, spares, busy, fights: (id) => !!B && !B.mock && !!sideOf(id) };
const TAGS = ["siege_att", "siege_def", "siege_none"];
function mark(p, t) { for (const v of TAGS) try { const has = p.hasTag(v); if (v === t && !has) p.addTag(v); else if (v !== t && has) p.removeTag(v); } catch {} }
const people = (s) => [...(s === 1 ? B.att : B.def).keys()].map(online).filter(Boolean), everyone = () => [...people(1), ...people(2)];
const say = (t) => { for (const p of everyone()) msg(p, t); }, big = (a, b, snd) => { for (const p of everyone()) try { p.onScreenDisplay.setTitle(a, { subtitle: b, fadeInDuration: 4, stayDuration: 50, fadeOutDuration: 14 }); if (snd) p.playSound(snd); } catch {} };

/** 골드를 준다. 접속해 있지 않으면 맡아 두었다가 들어올 때 준다 */
function give(id, n) { if (!n) return; const p = online(id); if (p) return addGold(p, n); const o = F.load().owe ??= {}; o[id] = (o[id] ?? 0) + n; F.save(); }
function settle() { const o = F.load().owe; if (o) for (const p of world.getAllPlayers()) if (o[p.id]) { const n = o[p.id]; delete o[p.id]; F.save(); addGold(p, n); msg(p, `§6[공성전] §f맡아 둔 골드 §6+${comma(n)}골드`); } }
// ───────── 월드 규칙: 싸우는 동안만 바꾸고 되돌린다 ─────────
function rules(on) {
  const st = F.load(), g = world.gameRules, set = (k, v) => { try { g[k] = v; } catch { try { F.dim().runCommand(`gamerule ${k} ${v}`); } catch {} } };
  if (on) { let keep = false, pvp = false; try { keep = !!g.keepInventory; pvp = !!g.pvp; } catch {} st.war = { keep, pvp }; set("keepInventory", true); if (!B.mock) set("pvp", true); }
  else if (st.war) { set("keepInventory", st.war.keep); set("pvp", st.war.pvp); delete st.war; }
  F.save();
}

// ───────── 블록: 성문과 심장 ─────────
const areaCmd = (c) => { try { F.dim().runCommand(c); } catch {} };
function hold(k, on) {                            // 성문과 메인 심장 둘레는 내내 불러 둔다
  for (const id of ["rpgsiege_a", "rpgsiege_b"]) areaCmd(`tickingarea remove ${id}`); if (!on) return;
  const s = TIERS[F.rec(k).tier].siege; for (const [id, b] of [["rpgsiege_a", s.wall.box], ["rpgsiege_b", s.main.box]]) { const a = F.W(k, [b[0] - 20, 0, b[2] - 24]), c = F.W(k, [b[3] + 20, 0, b[5] + 24]); areaCmd(`tickingarea add ${a.x} 0 ${a.z} ${c.x} 0 ${c.z} ${id} true`); }
}
const seen = (k, l) => { try { return !!F.dim().getBlock(F.W(k, l)); } catch { return false; } };
const ready = (k) => { const s = TIERS[F.rec(k).tier].siege; return [s.wall.box, s.main.box].every((b) => [[b[0] - 2, b[2] - 2], [b[3] + 2, b[2] - 2], [b[0] - 2, b[5] + 2], [b[3] + 2, b[5] + 2]].every(([x, z]) => seen(k, [x, b[1], z]))) && TIERS[F.rec(k).tier].bars.every((l) => seen(k, l)); };
function bars(k, shut) { const p = BlockPermutation.resolve(shut ? "minecraft:iron_bars" : "minecraft:air"); for (const l of TIERS[F.rec(k).tier].bars) F.dim().setBlockPermutation(F.W(k, l), p); }
function heartBlocks(k, which, dead) {
  const b = TIERS[F.rec(k).tier].siege[which].box, v = new BlockVolume(F.W(k, b), F.W(k, b.slice(3))), id = (n) => `minecraft:${n}`;
  for (const [from, to] of DEAD) { const a = which === "wall" ? from[0] : from[1] ?? from[0]; F.dim().fillBlocks(v, id(dead ? to : a), { blockFilter: { includeTypes: [id(dead ? a : to)] } }); }
}
let mending = null, mendAt = 0;
function mend() {                                 // 끝난 성을 제 모습으로: 심장이 다시 뛰고 성문이 열린 채로 돌아온다
  if (B || now() < mendAt) return; const k = mending ?? Object.keys(F.load().sites).find((v) => F.rec(v).mend); if (!k) return; const r = F.rec(k);
  if (!mending) { mending = k; hold(k, true); return; }
  if (!ready(k)) return;
  try { bars(k, false); heartBlocks(k, "wall", false); heartBlocks(k, "main", false); for (const q of F.dim().getEntities({ tags: ["siege_thing"] })) q.remove(); delete r.mend; F.save(); } catch { return; }
  hold(k, false); mending = null;
}

// ───────── 시작 ─────────
/** mock: 내 성을 수비대 상대로 */
export function start(k, p, mock) {
  const r = F.rec(k); if (B || r.mend || mending || r.job || !r.tier) return false; const t = r.tier;
  B = { k, t, mock, att: new Map(), def: new Map(), ph: "prep", at: now(), prep: mock ? 300 : 1200, end: 0, units: 0, max: 0, node: null, spot: 0, seg: 0, pulse: 0, casting: 0, stun: 0, mid: 0, groups: [], guards: new Map(), ghost: new Map(), swings: new Map(), fell: 0, quiet: 0, began: 0, said: false, by: p.id };
  B.lv = 0; r.mend = 1; F.save(); join(p, 1); if (!mock) { const o = online(r.owner); if (o) join(o, 2); } rules(true); hold(k, true);
  const s = TIERS[t].siege; B.groups = [{ at: s.wall.post, n: BAND[t], where: "wall" }, ...s.mid.map((m, i) => ({ at: m.post, n: Math.min(m.post.length, BAND[t]), where: "mid", i, c: m.at })), { at: s.main.post, n: BAND[t], where: "main" }];
  const nm = CASTLE_SITES[k].name; if (mock) big("§6모의 공성", `§f${nm}`, "random.levelup"); else { big("§c공성전", `§f${nm}`, "mob.wither.spawn"); for (const q of world.getAllPlayers()) if (!sideOf(q.id)) msg(q, `§c[공성전] §f${p.name} 이(가) ${r.ownerName}의 ${nm} 을(를) 공격합니다`); }
  return true;
}
function join(p, s) {
  (s === 1 ? B.att : B.def).set(p.id, { name: p.name, gone: 0 }); mark(p, s === 1 ? "siege_att" : "siege_def"); if (s === 1) { place(p); msg(p, `§c[공성전] §f성벽의 심장을 부수면 성문이 열립니다. §e심장의 맥동을 패링하면 심장이 멎습니다`); }
  else { msg(p, "§c[공성전] §f내 성이 공격받고 있습니다. §7메뉴 › 내 영지 › 성으로 귀환"); try { p.setDynamicProperty("rpg:castle_home", 0); } catch {} }
  const a = [...B.att.keys()].map(online).filter(Boolean); B.lv = Math.max(LV[B.t] - 15, Math.min(120, Math.round(a.reduce((n, q) => n + (pdata(q).lv ?? 1), 0) / Math.max(1, a.length))));
}
function place(p, wait = 0) {                     // 시작 · 부활 자리
  const T = TIERS[B.t], l = sideOf(p.id) === 2 ? T.home : B.mid ? T.siege.mid[B.mid - 1].at : B.ph === "main" ? T.siege.wall.weak[0] : T.landing, k = B.k;
  system.runTimeout(() => { if (!live(p)) return; const look = T.siege[B?.ph === "main" ? "main" : "wall"].box; try { p.teleport(F.W(k, l, .5), { dimension: F.dim(), facingLocation: F.W(k, [(look[0] + look[3]) / 2, look[1] + 4, (look[2] + look[5]) / 2], .5) }); p.addEffect("resistance", 60, { amplifier: 4, showParticles: false }); } catch {} }, wait);
}

// ───────── 수비대 ─────────
function spawn(type, l) {
  let e; try { e = F.dim().spawnEntity(type, F.W(B.k, l, .5)); for (const t of ["siege_guard", "siege_thing", "rpg_hostile"]) e.addTag(t); } catch { return null; }
  try { globalThis.__rpgSetupMob?.(e, B.lv); } catch {} B.guards.set(e.id, { e, l }); return e;
}
const near = (l, d) => people(1).some((p) => { const c = F.W(B.k, l, .5); return flat(p.location, c) < d && Math.abs(p.location.y - c.y) < 12; });
function guardTick() {
  const more = B.att.size - 1;
  for (const g of B.groups) {
    if (g.up) continue; if (g.where === "wall" ? B.ph !== "wall" : B.ph !== "main") continue;
    if (!near(g.c ?? g.at[0], g.where === "wall" ? 40 : 26)) continue; g.up = true; g.ids = g.at.slice(0, Math.min(g.at.length, g.n + more)).map((l) => spawn(GUARD, l)?.id).filter(Boolean);
    if (g.where === "main") { const c = spawn(CAPTAIN, g.at[0]); B.captain = c?.id ?? "none"; big("§c수비대장", "§f쓰러뜨리면 메인 심장의 보호막이 걷힙니다", "mob.wither.spawn"); }
  }
  for (const [id, g] of B.guards) { if (!live(g.e)) { B.guards.delete(id); continue; } const c = F.W(B.k, g.l, .5); if (flat(g.e.location, c) > 34 || g.e.location.y < c.y - 8) try { g.e.teleport(c); } catch {} }
  for (const g of B.groups) if (g.where === "mid" && g.up && !g.won && !g.ids.some((id) => B.guards.has(id)) && near(g.c, 9)) { g.won = true; B.mid = Math.max(B.mid, g.i + 1); B.end += 1200; big("§a거점 점령", "§f여기서 부활합니다 §7· §e시간 +1:00", "random.levelup"); }
}

// ───────── 심장 ─────────
function beat(which) {                            // 맥을 세운다
  const s = TIERS[B.t].siege[which]; B.ph = which; B.max = HP[which][B.t] * (1 + .6 * (B.att.size - 1)); B.units = B.max; B.seg = 0; B.spot = 0; B.pulse = now() + 160; B.stun = 0; B.last = now(); node(s.weak[0]);
}
function node(l) {
  if (!live(B.node)) { try { B.node = F.dim().spawnEntity(NODE, F.W(B.k, l, .5)); B.node.addTag("siege_thing"); B.node.setProperty("rpg:main", B.ph === "main"); } catch { B.node = null; return; } }
  else { FX.smoke(F.dim(), B.node.location, "dark", 2, 10); try { B.node.teleport(F.W(B.k, l, .5)); } catch {} }
  FX.nova(F.dim(), F.W(B.k, l, .5), B.ph === "main" ? "red" : "gold", 5);
}
const shield = () => B.ph === "main" && (!B.captain || B.captain !== "none" && B.guards.has(B.captain));
function strike(p, dmg) {
  if (!B || !["wall", "main"].includes(B.ph) || sideOf(p.id) !== 1) return; const s = B.swings.get(p.id) ?? { t: -99, avg: dmg }, t = now(); if (t - s.t < 6) return; s.t = t;
  const k = Math.max(.5, Math.min(2.5, dmg / Math.max(1, s.avg))); s.avg = s.avg * .9 + dmg * .1; B.swings.set(p.id, s);
  if (shield()) { if (t >= (s.told ?? 0)) { s.told = t + 60; bar(p, "§7수비대장이 살아 있는 동안은 다치지 않습니다"); } try { p.playSound("bw.clash", { volume: .5, pitch: .7 }); } catch {} return; }
  B.units -= k * (t < B.stun ? 3 : 1); B.last = t; if (t < B.stun) FX.spark(F.dim(), { ...B.node.location, y: B.node.location.y + 1.2 }, "gold", 3);
  if (B.units <= 0) return broken();
  const w = TIERS[B.t].siege[B.ph].weak, seg = Math.floor((1 - B.units / B.max) * 6); if (seg > B.seg) { B.seg = seg; if (t >= B.stun) { B.spot = (B.spot + 1) % w.length; B.casting = 0; B.pulse = Math.max(B.pulse, t + 60); node(w[B.spot]); } if (B.ph === "main" && (seg === 2 || seg === 4)) relief(); }
}
function relief() { const g = B.groups.at(-1), n = Math.min(2 + (B.t > 4 ? 1 : 0) + B.att.size - 1, 12 - B.guards.size); for (let i = 0; i < n; i++) spawn(GUARD, g.at[(i * 2 + B.seg) % g.at.length]); say("§c[공성전] §f수비대 증원이 도착했습니다"); }
function heartTick() {
  const t = now(), w = TIERS[B.t].siege[B.ph].weak; if (!live(B.node)) node(w[B.spot]); const e = B.node; if (!e) return; { const c = F.W(B.k, w[B.spot], .5); if (flat(e.location, c) > .4 || Math.abs(e.location.y - c.y) > .4) try { e.clearVelocity(); e.teleport(c); } catch {} }      // 맞아도 밀려나지 않는다
  let hit = false; try { hit = e.hasTag("bw_parried"); } catch {} if (hit) try { e.removeTag("bw_parried"); e.removeTag("bw_perfect"); } catch {}
  if (hit && B.casting && !shield()) { B.casting = 0; B.stun = t + STUN; B.pulse = t + STUN + 80; try { e.setProperty("rpg:still", true); } catch {} FX.nova(F.dim(), e.location, "white", 9); big("§e심장이 멎었다", "§f지금 몰아치세요", "bw.clash"); }
  if (B.stun && t >= B.stun) { B.stun = 0; try { e.setProperty("rpg:still", false); } catch {} B.spot = (B.spot + 1) % w.length; node(w[B.spot]); }
  if (!B.stun && t >= B.pulse && near(w[B.spot], 12)) {
    B.pulse = t + PULSE[B.ph]; B.casting = t; const at = { ...e.location };
    teleCircle({ dim: F.dim(), boss: e, def: { key: "castle_heart" } }, at, REACH, CAST, "red", () => {
      if (!B || B.node !== e || !B.casting) return; FX.nova(F.dim(), at, "red", REACH * 2);
      for (const p of people(1)) { if (flat(p.location, at) > REACH || Math.abs(p.location.y - at.y) > 4) continue; try { p.applyDamage(rawDamage(15, B.lv), { cause: "entityAttack", damagingEntity: e }); } catch {} }
      system.runTimeout(() => { if (B) B.casting = 0; }, 10);
    });
  }
  const top = B.max * (1 - B.seg / 6); if (t - B.last > 240 && B.units < top) B.units = Math.min(top, B.units + STEP / 40);      // 오래 내버려 두면 조금 아문다 (이미 옮긴 자리까지만)
}
function broken() {
  const which = B.ph, at = { ...B.node.location }; try { B.node.remove(); } catch {} B.node = null; B.casting = 0; FX.nova(F.dim(), at, which === "main" ? "red" : "gold", 16); FX.burst(F.dim(), at, which === "main" ? "red" : "gold", 9);
  try { heartBlocks(B.k, which, true); } catch {}
  if (which === "main") return finish(1);
  try { bars(B.k, false); } catch {} B.groups[0].up = true; big("§6성문이 열렸다", "§f안쪽의 메인 심장으로", "random.explode"); beat("main");
}

// ───────── 흐름 ─────────
const bar = (p, t) => { try { p.onScreenDisplay.setActionBar(t); } catch {} };
function tick() {
  if (!B) { if (now() % 20 === 0) mend(); if (now() % 200 === 0) settle(); return; }
  const r = F.rec(B.k), t = now(); if (!r.tier || r.job) return finish(0, "성이 공사에 들어가 공성전을 그만둡니다");
  if (t % 20 === 0) { if (!B.mock) for (const p of world.getAllPlayers()) if (!sideOf(p.id)) mark(p, "siege_none"); roll(); if (!B) return; }
  if (B.ph === "prep") {
    const left = Math.ceil((B.prep - (t - B.at)) / 20); if (!B.shut && ready(B.k)) { try { for (const q of F.dim().getEntities({ tags: ["siege_thing"] })) q.remove(); heartBlocks(B.k, "wall", false); heartBlocks(B.k, "main", false); bars(B.k, true); B.shut = true; } catch {} }
    for (const p of everyone()) { bar(p, `§6공성전 시작까지 §f${Math.max(0, left)}초`); if (sideOf(p.id) === 1) fence(p); }
    if (left <= 0 && B.shut) { beat("wall"); B.began = t; B.end = t + MIN[B.t] * 1200; big("§c공성 시작", "§f성벽의 심장을 부수세요", "mob.ravager.roar"); } else if (left < -30) finish(0, "성을 불러오지 못해 공성전을 그만둡니다");
    return;
  }
  for (const p of people(1)) if (B.ph === "wall") fence(p);
  if (t % 10 === 0) guardTick(); heartTick();
  if (B && t % 10 === 0) { const n = Math.max(1, Math.ceil(B.units / B.max * 100)), left = (B.end - t) / 20, c = left < 60 ? "§c" : "§f", s = shield() ? "§7보호막" : t < B.stun ? "§e멎음" : `§f${n}%`; for (const p of everyone()) bar(p, `§6${NAME[B.ph]} ${s} §7| ${c}${clock(Math.max(0, left))}`); if (left <= 0) finish(2); }
}
function fence(p) {                               // 성문이 닫혀 있는 동안 공격 쪽은 안으로 들어갈 수 없다
  const h = F.at(p.location); if (h?.k !== B.k || h.l[2] <= TIERS[B.t].bars[0][2] || now() < (B.ghost.get(p.id) ?? 0)) return; B.ghost.set(p.id, now() + 20); place(p); bar(p, "§c성벽의 심장을 먼저 부숴야 합니다");
}
function roll() {                                 // 떠난 사람 정리
  for (const m of [B.att, B.def]) for (const [id, v] of m) { const p = online(id); let here = false; try { here = !!p && p.dimension.id === "minecraft:overworld" && F.at(p.location)?.k === B.k; } catch {} if (here || m === B.def && p || p && dead(p)) { v.gone = 0; continue; } v.gone += 20; if (v.gone < (m === B.def ? 2400 : 600)) continue; m.delete(id); if (p) { mark(p, null); msg(p, "§7[공성전] 전장을 떠났습니다"); } }
  if (!B.att.size) return finish(2, "공격하던 사람이 모두 떠났습니다");
  if (!B.mock && !B.def.size) finish(B.ph === "prep" ? 0 : 1, "수비하던 사람이 모두 떠났습니다");
}
const dead = (p) => { try { return (p.getComponent("minecraft:health")?.currentValue ?? 1) <= 0; } catch { return false; } };

// ───────── 끝 ─────────
/** won: 1 공격 승리 · 2 수비 승리 · 0 무효 */
export function finish(won, why) {
  const b = B; if (!b) return; const r = F.rec(b.k), t = b.t, att = people(1), def = people(2), nm = CASTLE_SITES[b.k].name, sec = Math.floor((now() - b.began) / 20);
  const title = (ps, a, c, s) => { for (const p of ps) try { p.onScreenDisplay.setTitle(a, { subtitle: c, fadeInDuration: 5, stayDuration: 90, fadeOutDuration: 20 }); p.playSound(s); } catch {} };
  if (b.mock) {
    const w = r.war ??= { best: {} }, o = att.find((p) => p.id === b.by);
    if (won === 1) {
      const rec = !w.best[t] || sec < w.best[t], first = !w.best[t], daily = w.day !== today(); if (rec) w.best[t] = sec; title(att, "§6§l공성 성공", `§f${clock(sec)}${rec && !first ? " §e새 기록" : ""}`, "ui.toast.challenge_complete");
      if (daily || first) { w.day = today(); const g = prize(t) * (first ? 3 : 1); for (const p of att) { const v = p.id === b.by ? g : Math.floor(g / 3); addGold(p, v); msg(p, `§6[공성전] §f${first ? "첫 함락 보상" : "오늘의 보상"} §6+${comma(v)}골드`); } if (o) try { globalThis.__rpgRank?.add?.(o, 0, "clear", "모의 공성", { lv: b.lv }); } catch {} } else for (const p of att) msg(p, "§7[공성전] 오늘의 보상은 이미 받았습니다");
    } else title(att, "§7공성 실패", `§f${why ?? "시간이 다 되었습니다"}`, "mob.wither.death");
  } else if (won) {
    const o = online(r.owner); r.safe = Date.now() + (won === 1 ? SAFE.lost : SAFE.held);
    if (won === 1) {
      const have = o ? pdata(o).gold ?? 0 : 0, take = Math.min(plunder(t), Math.floor(have * .05)); if (o && take) addGold(o, -take); give(b.by, b.paid);
      const pot = take + prize(t), each = Math.floor(pot / Math.max(1, att.length)); for (const p of att) { addGold(p, each); msg(p, `§6[공성전] §f전리품 §6+${comma(each)}골드`); } if (o) msg(o, `§c[공성전] §f메인 심장이 부서져 §6${comma(take)}골드§f를 빼앗겼습니다. §7하루 동안 공격받지 않습니다`);
      title(att, "§6§l함락", `§f${nm}`, "ui.toast.challenge_complete"); title(def, "§c성이 함락되었다", "§f심장은 곧 다시 뜁니다", "mob.wither.death");
    } else {
      const daily = r.heldDay !== today(), pot = (b.paid ?? 0) + (daily ? prize(t) : 0); r.heldDay = today(); for (const p of def) { const v = Math.floor(pot / def.length); addGold(p, v); msg(p, `§6[공성전] §f수비 보상 §6+${comma(v)}골드`); } title(def, "§6§l수비 성공", `§f${nm}`, "ui.toast.challenge_complete"); title(att, "§7공성 실패", `§f${why ?? "시간이 다 되었습니다"}`, "mob.wither.death");
    }
    for (const q of world.getAllPlayers()) if (!sideOf(q.id)) msg(q, `§c[공성전] §f${nm} ${won === 1 ? "함락" : "수비 성공"}`);
  } else { give(b.by, b.paid); say(`§7[공성전] ${why ?? "공성전을 그만둡니다"}`); }
  for (const g of b.guards.values()) try { g.e.remove(); } catch {} try { b.node?.remove(); } catch {}
  B = null; rules(false); for (const p of world.getAllPlayers()) mark(p, null); r.mend = 1; mending = b.k; mendAt = now() + 200; F.save();
}

system.runInterval(tick, STEP);
const sub = (e, f) => { try { world.afterEvents[e]?.subscribe(f); } catch {} };
sub("entityHurt", ({ hurtEntity: e, damageSource: s, damage }) => {
  let id; try { id = e.typeId; } catch { return; } if (id !== NODE) return; const h = e.getComponent("minecraft:health"); try { h?.resetToMaxValue(); } catch {}
  const p = s?.damagingEntity; if (B && e.id === B.node?.id && p?.typeId === "minecraft:player" && damage > 0) strike(p, damage);
});
sub("entityDie", ({ deadEntity: e }) => {
  if (!B) return; let id, type; try { id = e.id; type = e.typeId; } catch { return; }
  if (B.guards.delete(id) && id === B.captain) { B.captain = "none"; big("§6보호막이 걷혔다", "§f메인 심장을 부수세요", "random.glass"); }
  if (type === "minecraft:player" && sideOf(id) === 1 && B.ph !== "prep") { B.end -= 200; say(`§c[공성전] §f${B.att.get(id).name} 쓰러짐 §7· 남은 시간 -10초`); }
});
sub("playerSpawn", ({ player: p, initialSpawn }) => { if (!B || !sideOf(p.id)) { if (initialSpawn) mark(p, null); return; } mark(p, sideOf(p.id) === 1 ? "siege_att" : "siege_def"); place(p, 5); });
sub("entityLoad", ({ entity: e }) => { try { if (e.hasTag("siege_thing") && !(B && (B.guards.has(e.id) || B.node?.id === e.id))) e.remove(); } catch {} });
system.runTimeout(() => { const w = F.load().war; if (w && !B) { rules(false); if (w.paid) give(...w.paid); } for (const p of world.getAllPlayers()) if (!B) mark(p, null); }, 40);          // 싸우다 서버가 꺼졌으면 규칙을 되돌린다

// ───────── 창 ─────────
const wait = (ms) => (ms > HOUR ? `${Math.ceil(ms / HOUR)}시간` : `${Math.ceil(ms / 60000)}분`), mine = (k, p) => F.rec(k).owner === p.id, mate = (a, b) => !!partyOf(a)?.members.includes(b);
/** 공격할 수 없는 까닭 (없으면 null) */
export function why(k, p) { const r = F.rec(k); return r.job ? "공사 중" : r.mend ? "심장이 아무는 중" : !r.owner ? "주인 없음" : mate(p.id, r.owner) ? "같은 파티" : r.peace ? "공성을 받지 않음" : !online(r.owner) ? "영주가 접속하지 않음" : (r.safe ?? 0) > Date.now() ? `${wait(r.safe - Date.now())} 동안 보호` : null; }
function callers(p) { if (!B || sideOf(p.id)) return 0; for (const [m, s] of [[B.att, 1], [B.def, 2]]) for (const id of m.keys()) if (mate(p.id, id)) return s; return 0; }
export async function open(p) {
  const k = F.siteOfPlayer(p), r = k && mine(k, p) && F.rec(k).tier ? F.rec(k) : null, f = new ActionFormData().title("§6공성전"), acts = [], add = (t, fn) => { f.button(t); acts.push(fn); }, s = callers(p);
  const best = r?.war?.best?.[r.tier]; f.body([B ? `§c${CASTLE_SITES[B.k].name}에서 ${B.mock ? "모의 공성" : "공성전"}이 벌어지고 있습니다` : "", r ? `§f모의 공성 최고 기록 §e${best ? clock(best) : "없음"}` : "", r && (r.safe ?? 0) > Date.now() ? `§a${wait(r.safe - Date.now())} 동안 공격받지 않습니다` : ""].filter(Boolean).join("\n") || "§7영주가 접속해 있는 성을 공격할 수 있습니다");
  if (s) add(`§a합류하기\n§7${s === 1 ? "공격" : "수비"} 편`, () => { if (callers(p) === s) join(p, s); });
  if (sideOf(p.id) === 1) add("§c그만두기\n§7전장에서 나갑니다", () => { if (sideOf(p.id) !== 1) return; B.att.delete(p.id); mark(p, null); if (!B.att.size) finish(2, "공격을 그만두었습니다"); });
  if (!B) { if (r) add(`§e모의 공성\n§7${r.mend ? "심장이 아무는 중" : r.war?.day === today() ? "오늘의 보상 받음" : `보상 ${comma(prize(r.tier) * (best ? 1 : 3))}골드`}`, () => mock(p, k)); add("§c성 공격\n§7다른 영주의 성", () => targets(p)); }
  if (r) add(r.peace ? "§f공격 받기 §7꺼짐\n§7누르면 켜집니다" : "§f공격 받기 §a켜짐\n§7누르면 꺼집니다", () => { if (busy(k)) return msg(p, "§7[공성전] 싸우는 동안은 바꿀 수 없습니다"); r.peace = !r.peace; F.save(); return open(p); });
  add("§f싸우는 법", () => help(p)); add("뒤로", () => F.openMenu(p)); const a = await f.show(p); if (!a.canceled) return acts[a.selection]?.();
}
async function help(p) {
  const a = await new ActionFormData().title("싸우는 법").body(["§e1  성벽의 심장", "§f심장 둘레에 떠 있는 맥을 때립니다. 깎일 때마다 자리를 옮깁니다.", "§e2  맥동", "§f붉은 원이 다 차면 터집니다. 그 순간 패링하면 심장이 멎고 잠시 세 배로 깎입니다.", "§e3  거점", "§f수비대를 쓰러뜨리면 그 자리에서 부활하고 시간이 1분 늘어납니다.", "§e4  메인 심장", "§f수비대장을 쓰러뜨리면 보호막이 걷힙니다. 부수면 이깁니다.", "§7공격 쪽이 쓰러질 때마다 시간이 10초 줄어듭니다. 물건은 잃지 않습니다."].join("\n")).button("뒤로").show(p); if (!a.canceled) return open(p);
}
async function mock(p, k) {
  const r = F.rec(k), t = r.tier, a = await new ActionFormData().title("모의 공성").body(`§f${CASTLE_SITES[k].name} §7· 제한 ${MIN[t]}분\n§f내 성을 수비대 상대로 공격합니다.\n§f성과 물건은 잃지 않습니다.`).button("§a시작").button("뒤로").show(p); if (a.canceled) return; if (a.selection !== 0) return open(p);
  if (!mine(k, p) || r.tier !== t) return; if (!start(k, p, true)) msg(p, r.job ? "§7[공성전] 성을 다 지으면 할 수 있습니다" : "§7[공성전] 심장이 아무는 중입니다. 잠시 뒤에 다시 해 주세요");
}
async function targets(p) {
  const ks = Object.keys(F.load().sites).filter((k) => F.rec(k).tier && !mine(k, p)), f = new ActionFormData().title("성 공격"); f.body(ks.length ? "§f지면 공격 비용은 수비한 영주에게 갑니다" : "§7공격할 수 있는 다른 성이 없습니다");
  for (const k of ks) { const w = why(k, p), t = F.rec(k).tier; f.button(`${w ? "§7" : "§c"}${CASTLE_SITES[k].name}\n§7${F.rec(k).ownerName ?? ""} · ${w ?? `비용 ${comma(fee(t))}골드`}`); }
  f.button("뒤로"); const a = await f.show(p); if (a.canceled) return; const k = ks[a.selection]; if (!k) return open(p); const w = why(k, p); if (w) { msg(p, `§7[공성전] ${w}`); return targets(p); } return attack(p, k);
}
async function attack(p, k) {
  const r = F.rec(k), t = r.tier, a = await new ActionFormData().title(CASTLE_SITES[k].name).body(`§f영주 §e${r.ownerName} §7· 제한 ${MIN[t]}분\n§f비용 §6${comma(fee(t))}골드 §7(이기면 돌려받음)\n§f이기면 §6${comma(prize(t))}골드§f와 영주가 가진 골드의 5%`).button("§c공격").button("뒤로").show(p); if (a.canceled) return; if (a.selection !== 0) return targets(p);
  const w = why(k, p) ?? (B ? "다른 공성전이 벌어지고 있습니다" : r.tier !== t ? "성이 바뀌었습니다" : pdata(p).gold < fee(t) ? "골드가 부족합니다" : null); if (w) return msg(p, `§c[공성전] ${w}`);
  if (start(k, p, false)) { addGold(p, -fee(t)); B.paid = fee(t); F.load().war.paid = [p.id, fee(t)]; F.save(); } else msg(p, "§7[공성전] 지금은 공격할 수 없습니다");
}
