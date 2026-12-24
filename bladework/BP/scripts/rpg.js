// Bridge to the Arcania RPG pack (Line Age). Both packs run side by side; nothing here does anything when that pack is absent.
// The RPG pack publishes each player's attack power (ATK of the held item x its stat, buff, enhancement and rank multipliers, x10)
// on the scoreboard objective below; Bladework then deals every hit itself and tags the target so the RPG combat listener skips it.
import { ItemTypes, world, system } from "@minecraft/server";

const POWER_OBJ = "bw_rpg_pow";
const HIT_TAG = "bw_hit";

let on;
/** True when the Arcania RPG pack is loaded (its items exist). */
export function rpgOn() {
  if (on === undefined) { try { on = !!ItemTypes.get("rpg:training_sword"); } catch { return false; } }
  return on;
}

/**
 * Arcania weapons -> Bladework weapon class (docs/arcania_overhaul.md 6.1). Phase 0 uses the nearest existing class; the five new classes
 * (scythe, staff, twin claws, greathammer, shield) and the bow draw come with phase 1. atk = the new ATK table (7.2.2), used until the
 * RPG pack has published a power value for the player.
 */
export const RPG_WEAPONS = {
  "rpg:training_sword": { cls: "sword", atk: 20 },
  "rpg:jt_warrior": { cls: "sword", atk: 75 },
  "rpg:jt_swordmaster": { cls: "longsword", atk: 115 },
  "rpg:jt_sword_emperor": { cls: "longsword", atk: 160 },
  "rpg:jt_berserker": { cls: "axe", atk: 115 },
  "rpg:jt_destroyer": { cls: "axe", atk: 160 },
  "rpg:jt_archer": { cls: "spear", atk: 75 },           // bow until phase 1-6
  "rpg:jt_sniper": { cls: "spear", atk: 115 },
  "rpg:jt_hawkeye": { cls: "spear", atk: 160 },
  "rpg:jt_hunter": { cls: "spear", atk: 115 },
  "rpg:jt_beastlord": { cls: "spear", atk: 160 },
  "rpg:jt_mage": { cls: "spear", atk: 75 },             // staff until phase 1-6
  "rpg:jt_elementalist": { cls: "spear", atk: 115 },
  "rpg:jt_archmage": { cls: "spear", atk: 160 },
  "rpg:jt_stormcaller": { cls: "spear", atk: 115 },
  "rpg:jt_stormlord": { cls: "spear", atk: 160 },
  "rpg:jt_cleric": { cls: "mace", atk: 75 },
  "rpg:jt_priest": { cls: "spear", atk: 115 },
  "rpg:jt_archbishop": { cls: "spear", atk: 160 },
  "rpg:jt_paladin": { cls: "mace", atk: 115 },          // greathammer until phase 1-3
  "rpg:jt_crusader": { cls: "mace", atk: 160 },
  "rpg:jt_soul_reaper": { cls: "greatsword", atk: 180 }, // scythe until phase 1-4
  "rpg:jt_chronomancer": { cls: "saber", atk: 180 },
  "rpg:jt_abyss_knight": { cls: "greatsword", atk: 180 },
  "rpg:jt_spirit_shepherd": { cls: "fist", atk: 180 },
  "rpg:cheongryong_sword": { cls: "azure", atk: 240, el: "azure" },
  "rpg:baekho_axe": { cls: "tiger", atk: 240 },   // the White Tiger kit: 3D claw marks for every blow, 습격 and 산군 강림 with the White Tiger itself (tiger.js)
  "rpg:jujak_bow": { cls: "ember", atk: 240, el: "ember" },   // the Vermilion Bird kit: fire seeds, jump-blink afterimages, the 3D ring of fire (jujak.js)
  "rpg:hyeonmu_shield": { cls: "tortoise", atk: 240 },   // the Black Tortoise kit: bashes that throw up its shell, the serpent, the dome, 현무붕지 (hyeonmu.js)
  "rpg:heukryong_sword": { cls: "blackdragon", atk: 260, qi: "blackdragon" },   // the Black Dragon kit: 묵뢰, 흑룡 포식, 용린옥 (heukryong.js)
  "rpg:hundun_scythe": { cls: "greatsword", atk: 210 },
  "rpg:qiongqi_claws": { cls: "dagger", atk: 210 },
  "rpg:taowu_hammer": { cls: "mace", atk: 210 },
  "rpg:taotie_maw": { cls: "fist", atk: 210 },
  "rpg:rex_trident": { cls: "rex_trident", atk: 190, qi: "rex_tide" },
  "rpg:rex_ice_spear": { cls: "rex_ice", atk: 190, qi: "rex_ice" },
  "rpg:rex_judgment_staff": { cls: "rex_staff", atk: 190, qi: "rex_star" },
  "rpg:rex_judgment_hammer": { cls: "rex_hammer", atk: 190, qi: "rex_judge" },
  "rpg:rex_nightmare": { cls: "rex_night", atk: 190, qi: "rex_night" },
  "rpg:rex_leviathan": { cls: "rex_levi", atk: 190, qi: "rex_levi" },
  "rpg:rex_balmung": { cls: "rex_balmung", atk: 190, qi: "rex_drake" },
};

let obj = null, objAt = -999;
function powerObjective() {
  const t = system.currentTick;
  if (obj && t - objAt < 200) return obj;
  objAt = t;
  try { obj = world.scoreboard.getObjective(POWER_OBJ) ?? null; } catch { obj = null; }
  return obj;
}

/** The per-unit damage of a held Arcania weapon: its ATK with the player's RPG multipliers, as the RPG pack last published it. */
export function rpgPower(player, typeId) {
  const o = powerObjective();
  if (o) {
    try {
      const s = o.getScore(player);
      if (s !== undefined && s > 0) return s / 10;
    } catch { /* not on the board yet */ }
  }
  return RPG_WEAPONS[typeId]?.atk ?? 1;
}

/** Marks a target as struck by Bladework for the next two ticks, so the RPG damage listener does not add its own bonus to the hit. */
export function markHit(target, level = 1) {
  const lv = level >= 2 ? "bw_h" + Math.min(4, level) : null;          // (the boss engine reads the blow's weight for stance damage)
  try { target.addTag(HIT_TAG); if (lv) target.addTag(lv); } catch { return; }
  system.runTimeout(() => { try { target.removeTag(HIT_TAG); if (lv) target.removeTag(lv); } catch { /* gone */ } }, 2);
}

/** An Arcania boss driven by its v2 engine (boss2.js): its stance, flinches and tells are the engine's, not Bladework's. */
export const isRpgBoss = e => { try { return e.typeId.startsWith("rpg:") && e.hasTag("rpg_b2"); } catch { return false; } };
/** How the blow an Arcania boss is landing right now may be answered: "red" (no guard, no parry), "green" (no parry; guarding halves it - the engine halves), or null. */
export function rpgTell(e) {
  try { if (!e?.typeId?.startsWith("rpg:")) return null; return e.hasTag("bw_red") ? "red" : e.hasTag("bw_green") ? "green" : null; } catch { return null; }
}

/** The RPG critical hit: 5% for x1.5 (docs 7.2.1). */
export const rpgCrit = () => (Math.random() < 0.05 ? 1.5 : 1);

// ---- Bladework's own giants inside an Arcania world ------------------------------------------------------------------
// Their numbers are vanilla-sized (1,600 health, blows of 14 - 26). Arcania players have hundreds of health and hit for hundreds, so:
//   a giant's blow costs a share of the player's max health (its raw damage x 1.1 %, an ultimate its own share; never above 45%):
//     the giant carries the share as a tag for an instant and Arcania's damage rule (boss2.cap) reads it;
//   an Arcania weapon hits a giant as a Bladework weapon of TITAN_UNIT damage would (the move's multiplier still counts).
export const TITAN_UNIT = 10;
export function sharePct(mob, raw, share = 0) {
  if (!rpgOn()) return;
  const tag = "b2_pct_" + Math.max(1, Math.min(45, Math.round(share ? share * 100 : raw * 1.1)));
  try { for (const t of mob.getTags()) if (t.startsWith("b2_pct_") && t !== tag) mob.removeTag(t); mob.addTag(tag); } catch { return; }
  system.runTimeout(() => { try { mob.removeTag(tag); } catch { /* gone */ } }, 2);
}
