// What the game's own inventory shows on its left page (tools/lineage_inv.py): the player's numbers, written on the tool that is fixed in the ninth slot - one to a line, an empty line between, in the order of LINES there.
// Written only when a number has changed, as soon as another thing is in the hand and else every two seconds, never while the tool is in the hand (the hand would dip) - and the tool is put back exactly as it was read.
import { world, system } from "@minecraft/server";
import { data, xpNeed, maxMp } from "./player.js";
import * as J from "./jobs.js";
import { combatStats } from "./combat.js";
import { defenseOf, heldEnhMul } from "./enhance.js";
import { loreInfo } from "./itemlore.js";
import { weaponInfo } from "./itemdb.js";
import { bwAtk } from "./bw_bridge.js";
const SLOT = 8, TOOL = "rpg:menu", BAR = 40, last = new Map(), safe = (f, d) => { try { return f() ?? d; } catch { return d; } };
const few = (n) => { n = Math.round(n || 0); return n < 100000 ? n.toLocaleString("en-US") : `${(n / 10000).toFixed(n < 1e6 ? 1 : 0).replace(/\.0$/, "")}만`; };
/** The attack power of what is in the hand: what Bladework strikes with (the great weapons are not in the lists of the shops), and its forging. */
export const power = (p, id = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex)?.typeId) => Math.round((bwAtk(id) ?? safe(() => (loreInfo(id) ?? weaponInfo(id)).atk, 1) ?? 1) * safe(() => heldEnhMul(p), 1));
export function sheet(p) {
  const d = data(p), cs = combatStats(p), need = Math.max(1, xpNeed(d.lv)), full = Math.max(0, Math.min(BAR, Math.round((d.xp ?? 0) / need * BAR)));
  const one = [`${d.lv}`, safe(() => (J.PATHS[J.currentPath(d)] ?? J.PATHS.novice).name, "모험가"), `§a${"|".repeat(full)}§8${"|".repeat(BAR - full)}`, `${few(d.xp)}/${few(need)}`,
    few(safe(() => p.getComponent("minecraft:health").effectiveMax, 0)), few(safe(() => power(p), 1)), few(safe(() => defenseOf(p).total, 0))];
  const rows = [`${few(d.gold)}G`, few(maxMp(p)), `+${cs.melee}%`, `+${cs.ranged}%`, `+${cs.magic}%`, `${cs.crit}% x${cs.critDmg / 100}`];
  return [...one.flatMap((t) => [`§r${t}`, "§r "]), ...rows.map((t) => `§r${t}`)];
}
export function write(p) {
  if (p.selectedSlotIndex === SLOT) return false;
  const c = p.getComponent("minecraft:inventory")?.container, it = c?.getItem(SLOT); if (it?.typeId !== TOOL) return false;
  const L = sheet(p), s = L.join("\n"); if (last.get(p.id) === s && it.getLore().length === L.length) return false;
  it.setLore(L); c.setItem(SLOT, it); last.set(p.id, s); return true;
}
const seen = new Map(); let turn = 0;
system.runInterval(() => { turn++; for (const p of world.getAllPlayers()) try { const k = `${p.selectedSlotIndex}${globalThis.__rpgHeld?.(p, 4)}`; if (turn % 10 && seen.get(p.id) === k) continue; seen.set(p.id, k); write(p); } catch { /* not in the world yet */ } }, 4);
world.afterEvents.playerLeave.subscribe((ev) => { last.delete(ev.playerId); seen.delete(ev.playerId); });
