// ═══════════════════════════════════════════════════════════════════════
// 새 디자인 보스들이 같이 쓰는 것 (boss2_defs_05.js 이후): 우리 3D 효과 모델 놓기 · 달리는 고리 · 붙잡기 · 돌진
//   효과는 엔티티 bw:<이름> (tools/hongryeon_fx.py · tools/heavy_fx.py). 한꺼번에 MAX 개까지만 살아 있다(휴대폰)
// ═══════════════════════════════════════════════════════════════════════
import { ground, toward, yawOf, dist2, later, valid, sound, shake, combatants } from "./bosses.js";
import { strike, glide, inShape, dirOf, hpOf, angDiff } from "./boss2.js";
import { now } from "./boss2_kit.js";

export const LIFE = { hr_toll: 44, hr_burst: 44, hr_log: 48, hr_paper: 38, hr_silk_r: 24, hr_silk_l: 24, hr_bell: 140, hv_chunk_earth: 12, hv_chunk_coal: 12, hv_hill: 18, hv_breath: 48, hv_prop: 46, hv_ring_clay: 34 };      // 틱
for (const m of ["earth", "coal", "clay"]) Object.assign(LIFE, { [`hv_crack_${m}`]: 42, [`hv_burst_${m}`]: 42, [`hv_sweep_${m}_r`]: 28, [`hv_sweep_${m}_l`]: 28 });
const MAX = 14, KEEP = "bw:hr_bell";
export const up = [];
export function put(c, name, at, yaw = 0, size = 1, pitch = 0) {
  let e; try { e = c.dim.spawnEntity(`bw:${name}`, at); } catch { return null; }
  const y = ((yaw % 360) + 540) % 360 - 180;
  try { e.setProperty("bw:size", size); e.setProperty("bw:yaw", y); if (pitch) e.setProperty("bw:pitch", pitch); e.teleport(at, { rotation: { x: 0, y } }); } catch {}
  const drop = () => { const i = up.indexOf(e); if (i >= 0) up.splice(i, 1); try { if (valid(e)) e.remove(); } catch {} };
  up.push(e); if (up.length > MAX) { const i = up.findIndex((q) => { try { return q.typeId !== KEEP; } catch { return true; } }); const old = up.splice(Math.max(0, i), 1)[0]; try { if (valid(old)) old.remove(); } catch {} }
  later(LIFE[name], drop); return e;
}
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
