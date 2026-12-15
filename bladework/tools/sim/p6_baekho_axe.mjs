// The White Tiger's Axe (rpg:baekho_axe) carries the White Tiger kit (v6.6): every blow tears 3D claw marks
// (bw:tiger_claw), sneak + attack is 습격, sneaking twice is 천붕 with the giant White Tiger (bw:white_tiger).
// Offline test, run like p0_bridge.mjs: node p6_baekho_axe.mjs (folder with ./scripts = BP/scripts and the stand-in @minecraft/server)
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:baekho_axe"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CLASSES } = await import("./scripts/moves.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:baekho_axe", 1); tick(3);
const w = classify(p);
ok(w?.cls === "tiger" && w.rpg && w.dmg === 240, "the axe is a White Tiger weapon on the RPG power: " + JSON.stringify(w && { cls: w.cls, el: w.el, dmg: w.dmg }));
const cls = CLASSES.tiger;
ok(cls.combo.every(mv => mv.claws?.length && !mv.vfx) && cls.dash.claws.length === 5 && cls.air.claws[0].roll === 90, "every blow is claws, no sword-qi arcs");
ok(cls.skill.ambush && cls.art.apex, "sneak + attack is 습격, sneaking twice is 천붕");
const foes = [new Entity("minecraft:zombie", 0, 3, 5000), new Entity("minecraft:zombie", 2, 4, 5000), new Entity("minecraft:zombie", -3, 5, 5000)];
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999; st.hitLockUntil = 0; st.busyUntil = 0;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
// combo: three blows, each tears claws with roll and size set on the model
log.length = 0; dimension.spawns = [];
for (let k = 0; k < 3; k++) { swing(); tick(k < 2 ? 13 : 24); }
const claws = dimension.spawns.filter(e => e.typeId === "bw:tiger_claw");
ok(claws.length === 4, "the combo tears 4 claws (1 + 1 + 2): " + claws.length);
ok(claws[0].properties?.["bw:roll"] === -50 && claws[1].properties?.["bw:roll"] === 50 && claws[3].properties?.["bw:size"] === 1.8, "rolled and grown: " + JSON.stringify(claws.map(c => c.properties)));
ok(foes.some(f => f.hp < 5000), "and the blows land");
// 습격: sneak + attack
tick(20); log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
const hp0 = foes.map(f => f.hp);
p.isSneaking = true; swing(); p.isSneaking = false; tick(70);
const tps = log.filter(l => l === `move #${p.id}`).length;
ok(tps >= 3, "습격 puts the wielder behind each foe in turn: " + tps);
ok(dimension.spawns.filter(e => e.typeId === "bw:tiger_claw").length >= 3, "raking each with a claw");
ok(foes.every((f, i) => f.hp < hp0[i]), "and every foe is struck");
// 천붕: sneak twice
tick(20); log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
p.isSneaking = true; tick(1); p.isSneaking = false; tick(2); p.isSneaking = true; tick(1); p.isSneaking = false;
tick(60);
const tiger = dimension.spawns.find(e => e.typeId === "bw:white_tiger");
ok(!!tiger && tiger.properties?.["bw:size"] === 3 && tiger.properties?.["bw:pose"] === 1, "천붕 calls the giant White Tiger in its pounce: " + JSON.stringify(tiger?.properties));
ok(log.filter(l => tiger && l === `move #${tiger.id}`).length >= 8, "it comes down on them");
ok(dimension.spawns.filter(e => e.typeId === "bw:tiger_claw").some(c => c.properties?.["bw:size"] === 2.6), "with one giant claw");
ok(tiger && !tiger.isValid, "and is gone after");
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
