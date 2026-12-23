// Bladework bridge (added to Line Age by bladework/tools/build_arcania.py; docs/arcania_overhaul.md 7, phase 0).
// Bladework runs as its own behaviour pack. Between the two packs:
//  - attack power: every 4 ticks each player's held-weapon ATK x dealMul (stats, buffs, enhancement, rank) x10 goes to the scoreboard
//    objective "bw_rpg_pow"; Bladework multiplies it by its move multipliers and deals the hit itself, tagging the target "bw_hit"
//    so combat.js does not add its own bonus a second time;
//  - action bar: Bladework redraws its HUD on the action bar every 2 ticks, so each Line Age action-bar notice is also sent to it
//    (scriptevent bw:ntf) and shown inside that HUD.
// Line Age's own skill inputs, dash and 3D-weapon swing are switched off by the patches (globalThis.__bwBridge).
import { world, system, ScreenDisplay } from "@minecraft/server";
import { ITEM_ATK } from "./item_atk.js";
import { dealMul } from "./combat.js";
import { inv } from "./itemdb.js";

globalThis.__bwBridge = true;

/** ATK of weapons that are not in ITEM_ATK (the Rex masterworks deal their damage through skills in Line Age). */
const EXTRA_ATK = {
  "rpg:rex_trident": 190, "rpg:rex_ice_spear": 190, "rpg:rex_judgment_staff": 190, "rpg:rex_judgment_hammer": 190,
  "rpg:rex_nightmare": 190, "rpg:rex_leviathan": 190, "rpg:rex_balmung": 190,
};
export const bwAtk = (id) => (id ? ITEM_ATK[id] ?? EXTRA_ATK[id] : undefined);

const OBJ = "bw_rpg_pow";
let obj;
function objective() {
  if (obj) return obj;
  try { obj = world.scoreboard.getObjective(OBJ) ?? world.scoreboard.addObjective(OBJ, "Bladework power"); } catch {}
  return obj;
}
system.runInterval(() => {
  const o = objective();
  if (!o) return;
  for (const p of world.getAllPlayers()) {
    const id = globalThis.__rpgHeld(p, 10);          // (perf.js: what is in the hand, asked once for all)
    const atk = bwAtk(id);
    if (!atk) continue;
    let v; try { v = Math.max(1, Math.round(atk * dealMul(p) * 10)); } catch { continue; }
    try { if (o.getScore(p) !== v) o.setScore(p, v); } catch {}
  }
}, 4);

// Action-bar notices -> Bladework HUD. titlefix.js tags each ScreenDisplay with its player (__rpgP).
const sent = new Map(); // pid -> { t, at }
try {
  const P = ScreenDisplay.prototype, orig = P.setActionBar;
  if (typeof orig === "function") P.setActionBar = function (text, ...rest) {
    const r = orig.call(this, text, ...rest);
    try {
      const p = this.__rpgP;
      if (p && typeof text === "string" && text.trim()) {
        const line = text.replace(/\n/g, " ").slice(0, 200), now = system.currentTick, last = sent.get(p.id);
        if (!last || last.t !== line || now - last.at > 20) {
          sent.set(p.id, { t: line, at: now });
          system.run(() => { try { p.runCommand(`scriptevent bw:ntf ${line}`); } catch {} });
        }
      }
    } catch {}
    return r;
  };
} catch {}
world.afterEvents.playerLeave?.subscribe(({ playerId }) => sent.delete(playerId));
