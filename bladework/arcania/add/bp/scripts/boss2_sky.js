// ═══════════════════════════════════════════════════════════════════════
// 하늘을 도는 넷(청룡 · 주작 · 황룡 · 흑룡): 떠 있기만 하면 칼이 닿을 틈이 없다.
//   기술 몇 번 뒤 한 번씩 표적 위로 내리꽂혀 내려앉는다. 땅에 있는 동안은 자세 피해 1.5배, 그동안 한 번 크게 휘돈다. 무너지면 하늘에서 떨어진다
// ═══════════════════════════════════════════════════════════════════════
import { ground, dist2, later, valid, sound, shake, combatants, teleCircle, lerpMove, hurt } from "./bosses.js";
import { setSky } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, boom } from "./boss2_fx.js";

const LOOK = { cheongryong: ["storm_coil", "tide"], jujak: ["wing_gust", "lava"], hwangryong: ["tail_whip", "vow"], heukryong: ["tail_whip", "night"] };
export const SKY = { every: 420, angry: 320, fall: 24, stay: 110, sweepAt: 44, sweep: 22 };
const pose = (boss, s) => { try { boss.setProperty("rpg:attack_state", s); } catch {} };
const poseOf = (boss) => { try { return boss.getProperty("rpg:attack_state") ?? "idle"; } catch { return "idle"; } };
const around = (c, g, r, base, opt) => { for (const p of combatants(c.dim, g, r + 3)) if (dist2(p.location, g) <= r && Math.abs(p.location.y - g.y) < 5) hurt(c, p, base, { ...opt, from: g }); };

setSky((c, b) => {
  const look = LOOK[c.def.key], t = now(), s = c.st; if (!look || !c.def.flying) return false;
  if (b.mode === "groggy") { if (!b.fell) { b.fell = true; b.land = null; const g = ground(c.dim, c.boss.location); if (c.boss.location.y - g.y > 2) { lerpMove(c.boss, g, 12); later(12, () => { if (valid(c.boss)) { put(c, `hv_burst_${look[1]}`, g, 0, 2); boom(c, g, 0.5, 2); shake(c.dim, g, 0.9, 0.6, 40); } }); } } return false; }
  b.fell = false; b.landAt ??= t + 260;
  if (b.land) {
    if (t < b.land.until && c.target) { s.next = Math.max(s.next, b.land.until + 14); return true; }
    b.land = null; b.landAt = t + (s.enraged ? SKY.angry : SKY.every); return false;
  }
  if (t < b.landAt || !c.target || s.egg || (s.barrier ?? 0) > 0 || poseOf(c.boss) !== "idle" || dist2(c.target.location, c.boss.location) > 34) return false;
  const g = ground(c.dim, c.target.location), me = (b.land = { until: t + SKY.fall + SKY.stay, down: t + SKY.fall }), here = () => valid(c.boss) && b.land === me && b.mode !== "groggy";
  s.next = me.until + 14; try { c.boss.setProperty("rpg:moving", false); } catch {}
  sound(c.dim, c.boss.location, "mob.enderdragon.growl", 0.8, 2, 80);
  teleCircle(c, g, 5.5, SKY.fall, "red", (at) => { if (here()) around(c, at, 5.5, 85, { kb: 1.6, up: 0.6 }); });
  later(4, () => { if (here()) lerpMove(c.boss, g, SKY.fall - 4, c.target?.location); });
  later(SKY.fall, () => { if (!here()) return; put(c, `hv_burst_${look[1]}`, g, 0, 2.2); boom(c, g, 0.5, 2); shake(c.dim, g, 1, 0.7, 48); });
  later(SKY.fall + SKY.sweepAt, () => { if (!here()) return; pose(c.boss, look[0]);
    teleCircle(c, g, 9, SKY.sweep, "red", (at) => { if (!here()) return; put(c, `hv_sweep_${look[1]}_r`, at, 0, 2); put(c, `hv_sweep_${look[1]}_r`, at, 180, 2); around(c, at, 9, 70, { kb: 1.8, up: 0.5 }); });
    later(SKY.sweep + 14, () => { if (valid(c.boss) && poseOf(c.boss) === look[0]) pose(c.boss, "idle"); }); });
  return true;
});
