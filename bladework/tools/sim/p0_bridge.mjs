// Phase 0 (two-pack bridge) offline test. Run from a folder holding a copy of BP/scripts as ./scripts and the stand-in
// @minecraft/server (with ItemTypes, scoreboard and tags): node p0_bridge.mjs
// The RPG side is the patched combat.js player-attacker rule, restated here: a target tagged "bw_hit" is skipped, otherwise the RPG adds
// (damage - 1 + ATK) x dealMul - damage. Arcania items "exist" through globalThis.__items.
import { world, system, Entity, Player, ItemStack, tick, log } from "@minecraft/server";
const near = (a, b) => Math.abs(a - b) < .02;      // (the weapon's own share, k, is in BP/scripts/balance.js)
globalThis.__items = ["rpg:training_sword", "rpg:jt_warrior", "rpg:jt_swordmaster", "rpg:baekho_axe", "rpg:cheongryong_sword", "rpg:jt_soul_reaper"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { RPG_WEAPONS } = await import("./scripts/rpg.js");
const { interceptMobHit } = await import("./scripts/mobs.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };

// the RPG pack: power objective + its damage listener (patched rule)
const DEAL = 1.8;
const pow = world.scoreboard.addObjective("bw_rpg_pow");
let rpgExtra = 0, rpgSkipped = 0, rpgCalls = 0;
world.afterEvents.entityHurt.subscribe(({ hurtEntity, damage, damageSource }) => {
  const atk = damageSource.damagingEntity;
  if (atk?.typeId !== "minecraft:player") return;
  rpgCalls++;
  if (hurtEntity.hasTag("bw_hit")) { rpgSkipped++; return; }
  const ia = RPG_WEAPONS[atk.held?.typeId]?.atk ?? 0;
  const extra = (damage - 1 + ia) * DEAL - damage; rpgExtra += extra; hurtEntity.hp -= extra;
});

const swing = p => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "Attack" });
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
const gifts = log.filter(l => l.startsWith("give "));
ok(gifts.length === 1 && gifts[0] === "give bw:combat_codex", "with the RPG pack only the Codex is given: " + gifts.join(", "));
const st = getState(p);
const hold = id => { p.held = new ItemStack(id, 1); tick(3); st.hitLockUntil = 0; st.busyUntil = 0; st.combo = 0; st.comboUntil = 0; };

// 1. classification: every Arcania weapon maps to an existing class
const { CLASSES } = await import("./scripts/moves.js");
ok(Object.values(RPG_WEAPONS).every(w => CLASSES[w.cls]), "all " + Object.keys(RPG_WEAPONS).length + " Arcania weapons map to an existing class");
hold("rpg:jt_warrior");
let w = classify(p);
ok(w?.cls === "sword" && near(w.dmg, 75 * w.k) && w.rpg, "no published power yet: the ATK table (75): " + JSON.stringify(w && { cls: w.cls, dmg: w.dmg }));
pow.setScore(p, 1350);                     // the RPG pack publishes 75 x 1.8 = 135.0
system.currentTick += 300; tick(1);        // (objective lookup is cached for 200 ticks)
w = classify(p);
ok(near(w?.dmg, 135 * w?.k), "published power is the unit damage: " + w?.dmg);

// 2. a combo on a dummy: every hit is tagged, the RPG listener adds nothing, damage = power x move multiplier (x1.5 on a crit)
const dummy = new Entity("minecraft:slime", 0, 2.5, 100000); dummy.max = 100000; dummy.setOnFire = () => {};
const hp0 = dummy.hp; log.length = 0; rpgExtra = 0; rpgSkipped = 0; rpgCalls = 0;
for (let i = 0; i < 12; i++) { swing(p); tick(16); }
const hits = log.filter(l => l.startsWith("dmg minecraft:slime")).map(l => +l.split(" ")[2]);
ok(hits.length >= 8, "the combo landed: " + hits.length + " hits");
ok(rpgCalls === hits.length && rpgSkipped === rpgCalls && rpgExtra === 0, `RPG listener skipped every Bladework hit (${rpgSkipped}/${rpgCalls}), added ${rpgExtra}`);
const mults = hits.map(h => +(h / w.dmg).toFixed(3));
console.log("hit / power:", mults.join(" "));
ok(hits.every(h => h >= w.dmg * 0.3 && h <= w.dmg * 6), "each hit is power x a move multiplier");
ok(Math.abs((hp0 - dummy.hp) - hits.reduce((a, b) => a + b, 0)) < 1e-6, "HP changed only by Bladework's hits");
tick(5);
ok(!dummy.hasTag("bw_hit"), "the tag is cleared after the hit");

// 3. a vanilla click with an Arcania weapon in combat mode is cancelled (the move deals the damage)
log.length = 0;
const before = dummy.hp; st.hitLockUntil = 0; st.busyUntil = 0;
const pre = { hurtEntity: dummy, damage: 1, damageSource: { cause: "entityAttack", damagingEntity: p }, cancel: false };
world.beforeEvents.entityHurt.fire(pre);
ok(pre.cancel, "vanilla melee with an Arcania weapon is replaced by the move");
tick(20);

// 4. other weapons map: Cheongryong -> azure class (its element), soul reaper -> greatsword
hold("rpg:cheongryong_sword"); w = classify(p);
ok(w?.cls === "azure" && w.el === "azure", "Cheongryong spear uses the azure spear class");
hold("rpg:jt_soul_reaper"); w = classify(p);
ok(w?.cls === "greatsword", "soul reaper scythe -> greatsword until phase 1-4");
hold("minecraft:stick"); ok(classify(p) === null, "other items are not weapons");

// 5. Arcania mobs are not intercepted, vanilla zombies are
ok(interceptMobHit({ typeId: "rpg:m_slime_green", id: "x" }) === null, "rpg:* mobs keep their own AI");
const z = new Entity("minecraft:zombie", 5, 5); ok(interceptMobHit(z) !== null, "zombies still get wind-ups");

// 6. an Arcania action-bar notice reaches the HUD (scriptevent bw:ntf)
hold("rpg:jt_warrior");
system.afterEvents.scriptEventReceive.fire({ id: "bw:ntf", message: "§e열쇠! §f낡은 열쇠", sourceEntity: p });
tick(4);
ok(p.bar.includes("낡은 열쇠"), "the notice is drawn inside the Bladework HUD");
tick(60);
ok(!p.bar.includes("낡은 열쇠"), "and goes after its time");

console.log(fails ? `${fails} FAILED` : "all passed");
process.exit(fails ? 1 : 0);
