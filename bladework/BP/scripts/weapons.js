import { system, EquipmentSlot } from "@minecraft/server";
import { CUSTOM_WEAPONS } from "./generated_weapons.js";
import { rpgOn, RPG_WEAPONS, rpgPower } from "./rpg.js";
import { balanceOf } from "./balance.js";
import { kept, unkeep } from "./util.js";

// Only the Steel Blade uses the combat system for now; set true to include vanilla swords, axes and so on.
const ALL_WEAPONS = false;
const TIER = ["wooden", "stone", "iron", "golden", "diamond", "netherite", "copper"];
const SWORD = { wooden: 5, stone: 6, iron: 7, golden: 5, diamond: 8, netherite: 9, copper: 6 };
const AXE = { wooden: 4, stone: 5, iron: 6, golden: 4, diamond: 7, netherite: 8, copper: 5 };

function vanilla(id) {
  if (id === "minecraft:trident") return { cls: "spear", dmg: 9 };
  if (id === "minecraft:mace") return { cls: "mace", dmg: 6 };
  const m = /^minecraft:([a-z]+)_(sword|axe|spear)$/.exec(id);
  if (!m || !TIER.includes(m[1])) return null;
  if (m[2] === "sword") return { cls: "sword", dmg: SWORD[m[1]] };
  if (m[2] === "axe") return { cls: "axe", dmg: AXE[m[1]] };
  return { cls: "spear", dmg: SWORD[m[1]] - 1 };
}

export function heldItem(player) {
  try { return kept(player, "minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand); } catch { /* an old handle */ }
  try { unkeep(player, "minecraft:equippable"); return player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand); }
  catch { return undefined; }
}

/** Weapon info for whatever the player holds, or null when it is not a combat item.
 *  Lag: read once per player per tick (the main loop, the defence, the attack and the events of one tick share it). */
const MEMO = new Map();
export function classify(player) {
  let id; try { id = player.id; } catch { return classifyNow(player); }
  const t = system.currentTick, m = MEMO.get(id);
  if (m && m.t === t) return m.w;
  const w = classifyNow(player);
  MEMO.set(id, { t, w }); if (MEMO.size > 64) for (const [k, v] of MEMO) if (v.t !== t) MEMO.delete(k);
  return w;
}
function classifyNow(player) {
  const item = heldItem(player);
  if (!item) return null;
  if (item.typeId === "minecraft:bow") return { cls: "bow", dmg: 0, fire: 0, item, shield: false };
  let base = CUSTOM_WEAPONS[item.typeId] ?? (ALL_WEAPONS ? vanilla(item.typeId) : null);
  if (!base && rpgOn()) {                       // an Arcania weapon: its damage per unit is the RPG attack power
    const r = RPG_WEAPONS[item.typeId];
    if (r) return { cls: r.cls, dmg: rpgPower(player, item.typeId) * balanceOf(r.cls).k, k: balanceOf(r.cls).k, fire: 0, item, shield: false, el: r.el, qi: r.qi, qiK: 0.35, rpg: true };
  }
  if (!base) return null;
  let dmg = base.dmg, fire = 0;
  try {
    const ench = item.getComponent("minecraft:enchantable");
    const sharp = ench?.getEnchantment("sharpness");
    if (sharp) dmg += 1.25 * sharp.level;
    fire = ench?.getEnchantment("fire_aspect")?.level ?? 0;
  } catch { /* enchantments unavailable */ }
  let shield = false;        // a shield in the off hand changes how this player guards, and adds the bash
  try { shield = player.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId === "minecraft:shield"; } catch { /* keep false */ }
  return { cls: base.cls, dmg, fire, item, shield, el: base.el, qi: base.qi };       // el: the element of an elemental weapon; qi: a qi sword's qi (qi.js)
}
