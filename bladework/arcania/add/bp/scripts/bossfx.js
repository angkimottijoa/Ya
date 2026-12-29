// ═══════════════════════════════════════════════════════════════════════
// What a boss of the old tables throws up, in our own 3D pieces (tools/heavy_fx.py): stone, coal, frost, tide ... that stand in the world like anything else.
//   The old ones were flat half-transparent sheets (rpg:fx). A sheet like that hides whatever is drawn after it, the boss too: it went out of sight behind its own effects.
//   bosses.js fx() hands everything here but the marks on the ground (those stay rpg:fx, cut out hard and flat: tools/telegraph_art.py).
//   draw(dim, shape, tex, at, opts) -> the entity, or null. Nothing here covers a boss: pieces lie on the ground, few at a time.
// ═══════════════════════════════════════════════════════════════════════
import { system } from "@minecraft/server";
const MAX = 14, PER_TICK = 3, up = [], near = [];
const LIFE = { crack: 42, burst: 42, sweep: 28, chunk: 12 };
const KIND = [[/ice|snow|frost|cyan|diamond/, "frost"], [/crystal|amethyst|pearl|lightning|bolt_blue|spark_blue/, "crystal"], [/water|splash|ripple|bubble|blue/, "tide"], [/lava|fire|sun|crimson|ruby/, "lava"], [/red|blood|orange/, "fury"],
  [/void|dark|ink|purple|soul|runes|spirit/, "night"], [/poison|venom|thorn|vine/, "thorn"], [/jade|green|leaf|nature|emerald|heal|motes_green/, "grove"], [/bone|skull|shell/, "marrow"], [/coin/, "loot"], [/holy|white|gold|topaz|pink|petal|feather|stardust|heart/, "vow"], [/sand/, "clay"], [/wood/, "deck"], [/iron/, "mail"]];
const THROWN = { frost: "frost", crystal: "frost", tide: "foam", lava: "coal", fury: "fury", night: "coal", thorn: "grove", grove: "grove", marrow: "bone" };
export const kindOf = (tex) => { for (const [re, m] of KIND) if (re.test(tex)) return m; return "earth"; };
const drop = (e) => { const i = up.indexOf(e); if (i >= 0) up.splice(i, 1); try { if (e.isValid) e.remove(); } catch { /* gone */ } };
let tick = -1, made = 0;
/** One piece, unless the same thing has just been put there (the old tables pile four or five sheets on one blow: one piece says it) */
function put(dim, name, at, yaw, size, life, far = 0) {
  const t = system.currentTick; if (t !== tick) { tick = t; made = 0; } if (made >= PER_TICK) return null;
  while (near.length && t - near[0].t > 5) near.shift();
  if (near.some((q) => q.kind === name.slice(0, 6) && Math.hypot(q.x - at.x, q.z - at.z) < 1.2 + size)) return null;
  let e; try { e = dim.spawnEntity(`bw:${name}`, at); } catch { return null; }
  const y = ((yaw % 360) + 540) % 360 - 180;
  try { e.setProperty("bw:size", size); e.setProperty("bw:yaw", y); if (far) e.setProperty("bw:pitch", far); e.teleport(at, { rotation: { x: 0, y } }); } catch { /* as it is */ }
  made++; near.push({ t, kind: name.slice(0, 6), x: at.x, z: at.z }); up.push(e); if (up.length > MAX) drop(up[0]);
  system.runTimeout(() => drop(e), life); return e;
}
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export function draw(dim, shape, tex, at, { size = 1, len = size, dur = 20, mode = 0, yaw = 0 } = {}) {
  const m = kindOf(tex), solid = m === "loot" ? "mail" : m;
  if (shape === "missile" || (shape === "beam")) {
    if (mode === 7) return null;                                                         // (what falls is told by its mark, and shown where it lands)
    return shape === "beam" ? put(dim, `hv_crack_${solid}`, at, yaw, clamp(len / 8, 0.7, 2.2), LIFE.crack) : put(dim, `hv_chunk_${THROWN[m] ?? "earth"}`, at, yaw, clamp(size / 2, 0.7, 1.6), LIFE.chunk, clamp(len, 2, 24));
  }
  if (shape === "slash" || /^(arc_|fb_slash_|fb_claw_)/.test(tex)) return put(dim, `hv_sweep_${m}_${Math.random() < 0.5 ? "r" : "l"}`, at, yaw, clamp(size / 5, 0.6, 2), LIFE.sweep);
  if (/^fb_crack_/.test(tex)) return put(dim, `hv_burst_${m}`, at, yaw, clamp(size / 7.2, 0.6, 2.6), LIFE.burst);
  if (/^(sigil_|magic_|fb_runes|fb_motes|fb_heal|fb_stardust|fb_skull|fb_smoke|fb_spark|pillar_arrow|orb_heart)/.test(tex)) return null;      // (signs in the air, and haze: gone)
  if (shape === "orb") return put(dim, `hv_chunk_${THROWN[m] ?? "earth"}`, at, yaw, clamp(size / 1.8, 0.6, 2.2), clamp(dur, 6, 60));
  if (/^mat_/.test(tex)) return /boulder|meteor|bomb|pearl|skull/.test(shape) ? put(dim, `hv_chunk_${THROWN[m] ?? "earth"}`, at, yaw, clamp(size, 0.7, 2.2), clamp(dur, 6, 40)) : null;
  if (shape === "flame" || shape === "pillar") return put(dim, `hv_burst_${m}`, at, yaw, clamp(Math.max(size, len * 0.4) / 2.6, 0.6, 2.2), LIFE.burst);
  if (shape === "spike" || shape === "cluster" || shape === "shards") return put(dim, `hv_burst_${m}`, at, yaw, clamp(size / 2.2, 0.6, 1.8), LIFE.burst);
  return size < 2.5 ? null : put(dim, `hv_burst_${m}`, at, yaw, clamp(size / 7.2, 0.6, 2.8), LIFE.burst);      // (waves, bursts, rings of dust: the ground breaks up as wide)
}
