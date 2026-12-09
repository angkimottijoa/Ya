// Dumps every move of BP/scripts/moves.js as JSON (for tools/blades.py): its clip, length, hit ticks and reaches.
import * as M from "../BP/scripts/moves.js";
const out = {}, seen = new Set();
const walk = (v, cls) => {
  if (!v || typeof v !== "object" || seen.has(v)) return;
  seen.add(v);
  if (typeof v.anim === "string" && Array.isArray(v.hits)) {
    if (!out[v.anim]) out[v.anim] = { cls, dur: v.dur, thrust: !!v.thrust, hits: v.hits.map(h => ({ t: h.t, range: h.range, arc: h.arc })),
      scripted: !!(v.pass || v.far || v.hits.some(h => h.detonate || h.only)) };
    return;
  }
  for (const k of Object.keys(v)) walk(v[k], cls);
};
for (const [cls, c] of Object.entries(M.CLASSES)) walk(c, c.kind ?? cls);
for (const [k, v] of Object.entries(M)) if (k !== "CLASSES") walk(v, null);
console.log(JSON.stringify(out));
