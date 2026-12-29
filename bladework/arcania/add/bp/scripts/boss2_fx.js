// ═══════════════════════════════════════════════════════════════════════
// 새 디자인 보스들이 같이 쓰는 것 (boss2_defs_05.js 이후): 우리 3D 효과 모델 놓기 · 달리는 고리 · 붙잡기 · 돌진
//   효과는 엔티티 bw:<이름> (tools/hongryeon_fx.py · tools/heavy_fx.py). 한꺼번에 MAX 개까지만 살아 있다(휴대폰)
// ═══════════════════════════════════════════════════════════════════════
import { ground, toward, yawOf, dist2, later, valid, sound, shake, combatants } from "./bosses.js";
import { strike, glide, inShape, dirOf, hpOf, angDiff } from "./boss2.js";
import { now } from "./boss2_kit.js";

export const LIFE = { hr_toll: 44, hr_burst: 44, hr_log: 48, hr_paper: 38, hr_silk_r: 24, hr_silk_l: 24, hr_bell: 140, hv_chunk_earth: 12, hv_chunk_coal: 12, hv_hill: 18, hv_breath: 48, hv_prop: 46, hv_ring_clay: 34, hv_chunk_frost: 12, hv_spire: 160, hv_shatter: 36, hv_draw: 23, hv_aval: 46, hv_rock: 240,
  hv_pillar: 260, hv_floe: 46, hv_plate: 36, hv_inner: 38, hv_outer: 38, hv_bomb: 38, hv_chunk_bomb: 12, hv_chunk_fury: 12, hv_furrow: 48, hv_quills: 40, hv_prow: 28, hv_gore: 46, hv_quake: 46,
  hv_fan: 40, hv_sack: 240, hv_bone: 240, hv_chunk_bone: 12, hv_pup: 25, hv_bite: 32, hv_shot: 22, hv_volley: 52,
  hv_wingbone: 280, hv_judge: 32, hv_shard: 44, hv_pour: 40, hv_visage: 32, hv_scenery: 218,
  hv_jet: 26, hv_geyser: 42, hv_wave: 58, hv_spill: 34, hv_rank: 188, hv_rankfall: 44, hv_march: 64, hv_arrow: 22, hv_bolt: 32, hv_roots: 52, hv_skyfall: 68,
  hv_spears: 52, hv_host: 54, hv_steed: 80, hv_hoof: 42, hv_moon: 44, hv_thicket: 52, hv_needles: 44, hv_needlefall: 58, hv_gust: 34,
  hv_shoots: 52, hv_palisade: 78, hv_arm: 27, hv_chunk_grove: 12, hv_disc: 150, hv_wheel: 32, hv_bellow: 34,
  hv_cog: 44, hv_greatcog: 36, hv_steam: 34, hv_cogs: 48, hv_timbers: 48, hv_foam: 96, hv_chunk_foam: 12, hv_pincer: 40 };      // 틱
for (const m of ["earth", "coal", "clay", "crystal", "frost", "berg", "lava", "wood", "fury", "road", "loot", "marrow", "deck", "vow", "chaos", "mere", "fired", "root", "tide", "night", "thorn", "grove", "mail", "works", "wreck"]) Object.assign(LIFE, { [`hv_crack_${m}`]: 42, [`hv_burst_${m}`]: 42, [`hv_sweep_${m}_r`]: 28, [`hv_sweep_${m}_l`]: 28 });
const MAX = 14, KEEP = new Set(["bw:hr_bell", "bw:hv_spire", "bw:hv_rock", "bw:hv_pillar", "bw:hv_bomb", "bw:hv_sack", "bw:hv_bone", "bw:hv_wingbone", "bw:hv_scenery", "bw:hv_rank", "bw:hv_wave", "bw:hv_march", "bw:hv_host", "bw:hv_moon", "bw:hv_palisade", "bw:hv_disc", "bw:hv_arm", "bw:hv_cog", "bw:hv_greatcog", "bw:hv_pincer"]);
export const up = [];
export function put(c, name, at, yaw = 0, size = 1, pitch = 0) {
  let e; try { e = c.dim.spawnEntity(`bw:${name}`, at); } catch { return null; }
  const y = ((yaw % 360) + 540) % 360 - 180;
  try { e.setProperty("bw:size", size); e.setProperty("bw:yaw", y); if (pitch) e.setProperty("bw:pitch", pitch); e.teleport(at, { rotation: { x: 0, y } }); } catch {}
  const drop = () => { const i = up.indexOf(e); if (i >= 0) up.splice(i, 1); try { if (valid(e)) e.remove(); } catch {} };
  up.push(e); if (up.length > MAX) { const i = up.findIndex((q) => { try { return !KEEP.has(q.typeId); } catch { return true; } }); const old = up.splice(Math.max(0, i), 1)[0]; try { if (valid(old)) old.remove(); } catch {} }
  later(LIFE[name], drop); return e;
}
/** 놓아둔 것을 먼저 치운다 */
export const gone = (e) => { const i = up.indexOf(e); if (i >= 0) up.splice(i, 1); try { if (valid(e)) e.remove(); } catch {} };
export const fwd = (p, d, k) => ({ x: p.x + d.x * k, y: p.y, z: p.z + d.z * k });
export const side = (d, s) => ({ x: -d.z * s, y: 0, z: d.x * s });
export const aim = (c, b) => { const p = c.target; if (!p || !valid(p)) return; b.yaw = yawOf(toward(c.boss.location, p.location)); try { c.boss.setRotation({ x: 0, y: b.yaw }); } catch {} };
export const gap = (c) => (c.target ? dist2(c.target.location, c.boss.location) : 4);
/** 물약을 마신 사람: 한 틱 사이에 체력이 최대치의 12% 넘게 오름 */
export function healed(c, b) {
  const h = (b.vars.hp ??= new Map()); let who = null;
  for (const p of combatants(c.dim, c.boss.location, 24)) { const q = hpOf(p); if (!q) continue; const was = h.get(p.id) ?? q.currentValue; if (q.currentValue - was > q.effectiveMax * 0.12) who = p; h.set(p.id, q.currentValue); }
  return who;
}
/** 마시는 틈을 놓치지 않는다 */
export function sip(c, b, near, far, edge = 9) { const v = b.vars, t = now(), p = healed(c, b); if (p && b.mode === "idle" && !b.cur && !b.pending && t >= (v.sip ?? 0)) { v.sip = t + 180; b.q = [{ m: dist2(p.location, c.boss.location) > edge ? far : near }]; b.next = t; } }
/** 바깥으로 달리는 낮은 고리(점프하거나 구르며 지난다). size 1 = 9블록 / 9틱 */
export function ripple(c, b, cur, at, size, pct, tell = "white", name = "hr_toll") {
  const g = ground(c.dim, at), hit = new Set(); put(c, name, g, Math.random() * 360, size); shake(c.dim, g, 0.4 * size, 0.4, 32);
  for (let k = 1; k <= 9; k++) later(k, () => {
    if (!valid(c.boss) || b.cur !== cur) return;
    const r = (1 + k) * size;
    for (const p of combatants(c.dim, g, r + 3)) if (!hit.has(p.id) && inShape(p, ["ring", Math.max(0, r - 2.4 * size), r, 0.6], g, { x: 0, y: 0, z: 1 })) { hit.add(p.id); strike(c, b, p, pct, { tell, strong: true, kb: 0.9, up: 0.3, from: g }); }
  });
}
/** 붙잡음: ticks 동안 앞 k블록 · 높이 y 에 붙들고 있다가 놓는다. at: { 틱: 할 일 }. 그동안 3타(강타 한 번)를 넣으면 풀린다 */
export function hold(c, b, p, ticks, { k: far = 1.9, y = 0.5, at = {}, end }) {
  const h = (b.vars.hold = { p, n: 0 });
  for (let k = 0; k <= ticks; k++) later(Math.max(1, k), () => {
    if (b.vars.hold !== h) return;
    if (!valid(p) || !valid(c.boss) || b.mode === "groggy" || b.mode === "phase") { b.vars.hold = null; return; }
    if (k < ticks) { const l = c.boss.location, d = dirOf(b.yaw); try { p.teleport({ x: l.x + d.x * far, y: l.y + y, z: l.z + d.z * far }); } catch {} at[k]?.(); return; }
    b.vars.hold = null; end();
  });
}
export const wrest = (c, b, by, lvl) => { const h = b.vars.hold; if (h && h.p.id === by.id && (h.n += lvl >= 3 ? 3 : 1) >= 3) { b.vars.hold = null; sound(c.dim, c.boss.location, "random.break", 0.8, 1, 24); } };
/** 앞으로 붙는 걸음: 사람 앞 stand 블록까지, 많아야 most */
export const lunge = (c, b, cur, most, stand, ticks = 4) => { const k = Math.min(most, gap(c) - stand); if (k > 0.3) glide(c, b, fwd(cur.at, cur.dir, k), ticks); };
/** 맞은 쪽이 등인가 */
export const fromBehind = (c, b, by) => Math.abs(angDiff(yawOf(toward(c.boss.location, by.location)), b.yaw)) > 115;
/** 한 자리를 침 (던진 것이 떨어진 곳) */
export function land(c, b, g, r, pct, o = {}) { for (const p of combatants(c.dim, g, r + 3)) if (dist2(p.location, g) <= r && Math.abs(p.location.y - g.y) < 3) strike(c, b, p, pct, { tell: "white", strong: true, kb: 1, up: 0.35, from: g, ...o }); }
/** 자리 잡기: 말없이 옆으로 흐르거나 물러나거나 다가선다 */
export const steps = (reach) => ({
  SIDE: { name: "옆으로", tell: "none", chain: true, anim: "glide", wu: 1, act: 15, link: 2, rec: 10, onAct(c, b, cur) { const v = b.vars; v.s = Math.random() < 0.3 ? -(v.s ?? 1) : v.s ?? 1; const k = gap(c) > 6 ? 0.8 : 0; glide(c, b, fwd(fwd(cur.at, side(cur.dir, v.s), 3.2), cur.dir, 3.2 * k), 15); } },
  BACK: { name: "물러나기", tell: "none", chain: true, anim: "glide", wu: 1, act: 9, link: 2, rec: 10, onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, -4.5), 9, 0.4); } },
  NEAR: { name: "다가서기", tell: "none", chain: true, anim: "glide", wu: 1, act: 14, link: 1, rec: 10, onAct(c, b, cur) { const k = Math.min(9, gap(c) - reach); if (k > 0.5) glide(c, b, fwd(cur.at, toward(cur.at, c.target.location), k), 14); } },
});

// ───────── 〈강타〉 보스들의 공통 몸짓 (boss2_defs_06.js · 07.js). m = 땅의 종류(earth coal clay crystal frost) ─────────
export const boom = (c, at, pitch = 0.7, vol = 1.4) => { sound(c.dim, at, "random.explode", pitch, vol, 48); sound(c.dim, at, "dig.stone", 0.5, 1.6, 40); };
export const swish = (c, at, pitch) => sound(c.dim, at, "mob.enderdragon.flap", pitch, 1.4, 40);
export const alive = (c, b, cur) => valid(c.boss) && b.cur === cur;
/** 휘두름: 땅에서 뜯긴 것이 앞서 날아간다 */
export const swing = (m, h, r, dmg, o = {}) => [{ t: 0, len: 4, follow: true, shape: ["cone", r, 165], dmg, kb: 0.9, up: 0.25, fx: (c, at, d, b) => { put(c, `hv_sweep_${m}_${h}`, ground(c.dim, c.boss.location), b.yaw, r / 4.7); swish(c, at, 0.6); }, ...o }];
/** 내려찍기: 치는 자리에서 앞으로 땅이 갈라진다 */
export const slam = (m, dmg, len, w) => [{ t: 0, len: 2, shape: ["line", len * 0.62, w + 0.8], dmg, kb: 1.2, up: 0.45, fx: (c, at, d, b) => { put(c, `hv_crack_${m}`, ground(c.dim, at), b.yaw, len / 8); boom(c, fwd(at, d, 4)); shake(c.dim, at, 0.6, 0.4, 32); } }, { t: 2, len: 3, shape: ["line", len, w], dmg, kb: 1.2, up: 0.45 }];
export const spin = (m, r, dmg) => [{ t: 1, len: 5, shape: ["circle", r], dmg, kb: 1.5, up: 0.3, fx: (c, at, d, b) => { const g = ground(c.dim, c.boss.location); put(c, `hv_sweep_${m}_r`, g, b.yaw, r / 4.7); put(c, `hv_sweep_${m}_r`, g, b.yaw + 180, r / 4.7); swish(c, at, 0.5); } }];
/** 뛰어 덮침: 치기 n틱 전에 떠올라 그때 있던 자리로 떨어진다 */
export const pounce = (c, b, cur, wu, n, stand) => later(wu - n, () => { if (b.cur !== cur || !valid(c.boss)) return; const k = Math.min(17, gap(c) - stand); swish(c, c.boss.location, 0.4); aim(c, b); glide(c, b, k > 0.4 ? { ...fwd(c.boss.location, dirOf(b.yaw), k), y: ground(c.dim, c.target?.location ?? c.boss.location).y } : { ...c.boss.location }, n - 1, 2.4); });
export const crater = (m, r, dmg) => [{ t: 0, len: 2, shape: ["circle", r], dmg, kb: 1.4, up: 0.5, fx: (c, at, d, b) => { put(c, `hv_burst_${m}`, ground(c.dim, at), b.yaw, r / 3.6); boom(c, at, 0.6, 1.6); shake(c.dim, at, 0.7, 0.5, 36); } }];
/** 던짐: ticks 뒤 그때 겨눈 자리에 떨어진다 */
export function hurl(c, b, name, m, to, ticks, r, dmg, o = {}) {
  const from = { ...c.boss.location }, d = Math.max(2, Math.min(24, Math.hypot(to.x - from.x, to.z - from.z))), yaw = Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;
  put(c, name, from, yaw, 1, d); swish(c, from, 0.7);
  later(ticks, () => { if (!valid(c.boss)) return; const g = ground(c.dim, { x: to.x, y: to.y, z: to.z }); put(c, `hv_burst_${m}`, g, yaw, r / 3.6); boom(c, g, 0.9, 1.1); shake(c.dim, g, 0.35, 0.3, 20); land(c, b, g, r, dmg, o); });
}
/** 땅에 박힌 무기 */
export const STUCK = new Set(["SLAM", "SLAM2", "LEAP", "PRESS", "U"]);
export const stuck = (b) => b.mode === "rec" && STUCK.has(b.cur?.id);
export const holdUlt = (b) => b.phase === 3 && !b.ultSeen;                             // 필살기를 보기 전에는 무너지지 않는다
export const clear = (c, b) => { b.vars.hold = null; };
export const REACT = (o) => ({ guard: { after: 34, cd: 200, seq: o.guard }, behind: { after: 24, cd: 90, seq: ["SPIN"] }, flee: { after: 20, cd: 140, seq: o.flee }, far: { after: 90, cd: 200, seq: o.far } });
export const FORM = { ownFx: true, downAnim: "down", phaseLen: { 2: 68, 3: 30 }, phaseAnim: { 3: "slam" } };
