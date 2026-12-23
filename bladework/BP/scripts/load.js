// Lag: how the game is keeping up, and how much is in the air. Read by motes.js and spectacle.js: past a certain number of pieces at once more of them cannot be
// told apart, only paid for; and when the ticks come late, less is thrown up until they come on time again.
import { system } from "@minecraft/server";
const FULL = 620, LATE = 300, MOST = 60;                 // (pieces in the air at once: as a rule, and when the ticks come late; ticks looked ahead)
let ema = 50, last = 0;
/** Every tick, from main.js. */
export function paceLoad() { const t = Date.now(), d = t - last; last = t; if (d > 0 && d < 1500) ema += (Math.min(d, 250) - ema) * (d > ema ? 0.08 : 0.04); }
/** Whether the ticks come late (under some 16 a second). */
export const late = () => ema > 62;
const air = new Float32Array(MOST); let head = 0;        // (how many are still in the air so many ticks from now)
function roll() { const now = system.currentTick, d = now - head; if (d <= 0) return; head = now; if (d >= MOST) air.fill(0); else { air.copyWithin(0, d); air.fill(0, MOST - d); } }
/** How many of `n` pieces living `life` seconds are let go: all while there is room, then fewer, never under a third. */
export function ration(n, life) {
  roll(); const top = late() ? LATE : FULL, room = (top - air[0]) / top, k = room > 0.5 ? 1 : Math.max(0.34, 0.34 + 1.32 * Math.max(0, room)), m = Math.max(1, Math.round(n * k));
  for (let i = 0, L = Math.min(MOST, Math.ceil((life || 0.6) * 20)); i < L; i++) air[i] += m;
  return m;
}
