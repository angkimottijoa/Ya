// The White Tiger's Axe (rpg:baekho_axe) carries the White Tiger kit (v6.6): every blow is a swipe of claws in the
// round (bw:tiger_swipe, three gashes to each), sneak + attack is 습격, sneaking twice is 천붕 with the giant White Tiger (bw:white_tiger).
// Offline test, run like p0_bridge.mjs: node p6_baekho_axe.mjs (folder with ./scripts = BP/scripts and the stand-in @minecraft/server)
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:baekho_axe"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CLASSES } = await import("./scripts/moves.js");
const swipes = () => (dimension.spawns ?? []).filter(e => e.typeId === "bw:tiger_swipe");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:baekho_axe", 1); tick(3);
const w = classify(p);
ok(w?.cls === "tiger" && w.rpg && w.dmg === 240, "the axe is a White Tiger weapon on the RPG power: " + JSON.stringify(w && { cls: w.cls, el: w.el, dmg: w.dmg }));
const cls = CLASSES.tiger;
ok(cls.combo.every(mv => mv.claws?.length && !mv.vfx) && cls.dash.claws.length === 5 && cls.air.claws[0].ang === -90, "every blow is claws, no sword-qi arcs");
ok(cls.skill.ambush && cls.art.apex, "sneak + attack is 습격, sneaking twice is 천붕");
const foes = [new Entity("minecraft:zombie", 0, 3, 5000), new Entity("minecraft:zombie", 2, 4, 5000), new Entity("minecraft:zombie", -3, 5, 5000)];
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999; st.hitLockUntil = 0; st.busyUntil = 0;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
// combo: three blows, each tears claws with roll and size set on the model
log.length = 0; dimension.spawns = [];
for (let k = 0; k < 3; k++) { swing(); tick(k < 2 ? 13 : 24); }
ok(swipes().length === 4, "the combo tears 4 swipes (1 + 1 + 2): " + swipes().length);
ok(swipes().every(e => Math.abs(e.properties["bw:roll"]) <= 180 && e.properties["bw:size"] > 0.8), "each turned to the angle of its blow: " + swipes().map(e => e.properties["bw:roll"]).join(", "));
ok(foes.some(f => f.hp < 5000), "and the blows land");
// 습격: sneak + attack
tick(20); log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
const hp0 = foes.map(f => f.hp);
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1); swing(); tick(70);
const tps = log.filter(l => l === `move #${p.id}`).length;
ok(tps >= 3, "습격 puts the wielder behind each foe in turn: " + tps);
ok(swipes().length >= 3, "raking each with a claw: " + swipes().length);
ok(foes.every((f, i) => f.hp < hp0[i]), "and every foe is struck");
// 천붕: sneak twice
tick(20); log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(5); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1);
tick(24);
const by = id => dimension.spawns.filter(e => e.typeId === "bw:" + id);
const tiger = by("white_tiger")[0];
ok(by("tiger_rift").length === 1, "천붕 tears the air open (bw:tiger_rift)");
ok(!!tiger && tiger.properties?.["bw:pose"] >= 1, "and the White Tiger leaps out of it: " + JSON.stringify(tiger?.properties));
tick(80);
ok(log.filter(l => tiger && l === `move #${tiger.id}`).length >= 10, "it comes down on them");
ok(tiger.properties["bw:pose"] === 2, "and strikes where it lands");
ok(swipes().length >= 2, "with its great claw, and the axe's: " + swipes().length);
ok(by("tiger_fangs").length >= 1, "the fangs close round the blow: " + by("tiger_fangs").length);
ok(!tiger.isValid, "and it is gone after");
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
