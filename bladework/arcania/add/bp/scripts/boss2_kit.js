// ═══════════════════════════════════════════════════════════════════════
// 보스 엔진 v2 정의 파일들이 같이 쓰는 도구 (boss2_defs*.js)
// ═══════════════════════════════════════════════════════════════════════
import { system } from "@minecraft/server";
import { FX, FX4, fx, ground, dist2, later, valid, sound, shake, combatants } from "./bosses.js";
import { strike, hint, hpOf } from "./boss2.js";

export const now = () => system.currentTick;
/** 바닥 그림자(떨어지는 자리): 테두리 + 차오르는 속. 마지막 6틱은 붉게 진해짐. color: blue gold green pink purple red white */
export function shadow(c, at, r, ticks, color = "green") {
  const g = ground(c.dim, at);
  fx(c.dim, "disc", `circle_${color}`, g, { size: r * 2, dur: ticks });
  fx(c.dim, "disc", `fill_${color}`, { ...g, y: g.y + 0.02 }, { size: r * 2, dur: ticks, mode: 1 });
  if (ticks > 8 && color !== "red") later(ticks - 6, () => valid(c.boss) && fx(c.dim, "disc", "circle_red", { ...g, y: g.y + 0.04 }, { size: r * 2, dur: 6 }));
  return g;
}
/** 보스 체력을 최대치의 frac 만큼 회복 */
export const heal = (boss, frac) => { try { const h = hpOf(boss); if (h && h.currentValue > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * frac)); } catch {} };
/** 착지 · 내려찍기 연출: 먼지 고리 + 물결 + 흔들림 + 소리 */
export const impact = (c, at, r, color = "white", snd = "random.explode", pitch = 0.7) => { FX4.dust(c.dim, at, "brown", r * 2.2, 14); FX.wave(c.dim, at, r, color, 8); shake(c.dim, at, 0.5, 0.4, 24); sound(c.dim, at, snd, pitch, 1.2, 40); };
/** 떨어지는 것: ticks 동안 바닥 원을 보여 주고 그 안의 사람을 침. o: { tell, strong, kb, effects, hintId, color, onLand(g) } */
export function fall(c, b, at, r, ticks, pct, o = {}) {
  const g = shadow(c, at, r, ticks, o.color ?? "green");
  later(ticks, () => {
    if (!valid(c.boss)) return;
    for (const p of combatants(c.dim, g, r + 1)) if (dist2(p.location, g) <= r && strike(c, b, p, pct, { tell: o.tell ?? "white", strong: o.strong, kb: o.kb, effects: o.effects, from: g }) && o.hintId) hint(c, p, o.hintId);
    try { o.onLand?.(g); } catch {}
  });
  return g;
}
