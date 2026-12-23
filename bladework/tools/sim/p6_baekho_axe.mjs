// The White Tiger's Axe (rpg:baekho_axe) carries the White Tiger kit (v6.6): every blow is a swipe of painted
// claws (bw:tiger_cut0/1, three gashes to each), sneak + attack is 습격, sneaking twice is 천붕 with the giant White Tiger (bw:white_tiger).
// Offline test, run like p0_bridge.mjs: node p6_baekho_axe.mjs (folder with ./scripts = BP/scripts and the stand-in @minecraft/server)
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
const near = (a, b) => Math.abs(a - b) < .02;      // (the weapon's own share, k, is in BP/scripts/balance.js)
globalThis.__items = ["rpg:training_sword", "rpg:baekho_axe"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CLASSES } = await import("./scripts/moves.js");
let drawn = []; dimension.spawnParticle = (id, at, v) => { drawn.push({ id, at, v: v?._f ?? {} }); }; const cuts = () => drawn.filter(d => d.id.startsWith("bw:tiger_cut")), n_ = id => drawn.filter(d => d.id === "bw:" + id).length;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:baekho_axe", 1); tick(3);
const w = classify(p);
ok(w?.cls === "tiger" && w.rpg && near(w.dmg, 240 * w.k), "the axe is a White Tiger weapon on the RPG power: " + JSON.stringify(w && { cls: w.cls, el: w.el, dmg: w.dmg }));
const cls = CLASSES.tiger;
ok(cls.combo.every(mv => mv.claws?.length && !mv.vfx) && cls.dash.claws.length === 5 && cls.air.claws[0].ang === -90, "every blow is claws, no sword-qi arcs");
ok(cls.skill.ambush && cls.art.apex, "sneak + attack is 습격, sneaking twice is 천붕");
const foes = [new Entity("minecraft:zombie", 0, 3, 5000), new Entity("minecraft:zombie", 2, 4, 5000), new Entity("minecraft:zombie", -3, 5, 5000)];
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999; st.hitLockUntil = 0; st.busyUntil = 0;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
// combo: three blows, each tears claws with roll and size set on the model
log.length = 0; dimension.spawns = []; drawn = [];
for (let k = 0; k < 3; k++) { swing(); tick(k < 2 ? 13 : 24); }
ok(cuts().length === 8, "the combo tears 4 swipes (1 + 1 + 2), each two pictures: " + cuts().length);
ok(cuts().every(d => Math.abs(d.v["variable.ny"]) < 0.98 && d.v["variable.size"] > 2), "none lies quite level: " + cuts().map(d => d.v["variable.ny"].toFixed(2)).join(", "));
ok(foes.some(f => f.hp < 5000), "and the blows land");
// 습격: sneak + attack
tick(20); log.length = 0; dimension.spawns = []; drawn = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
const hp0 = foes.map(f => f.hp);
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1); swing(); tick(70);
const tps = log.filter(l => l === `move #${p.id}`).length;
ok(tps >= 3, "습격 puts the wielder behind each foe in turn: " + tps);
ok(cuts().length >= 6, "raking each with a claw: " + cuts().length);
ok(foes.every((f, i) => f.hp < hp0[i]), "and every foe is struck");
// 천붕: sneak twice
tick(20); log.length = 0; dimension.spawns = []; drawn = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999;
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(5); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1);
tick(24);
const by = id => dimension.spawns.filter(e => e.typeId === "bw:" + id);
const tiger = by("tiger_art")[0];
ok(n_("tiger_rend_open") === 1, "천붕 tears the air open (bw:tiger_rend_open)");
ok(!!tiger && tiger.properties?.["bw:size"] > 3, "and the White Tiger leaps out of it: " + JSON.stringify(tiger?.properties));
const th = foes.map(f => f.hp), tl = { ...tiger.location }; tick(30); const t2 = foes.map(f => f.hp); tick(10); ok(foes.some((f, i) => f.hp < t2[i] - 100), "and strikes where it lands: " + foes.map((f, i) => Math.round(t2[i] - f.hp)));
tick(80);
ok(tiger.location.x === tl.x && tiger.location.z === tl.z && log.filter(l => l === `move #${tiger.id}`).length <= 1, "its entity never moves: the movement is all its own");
ok(cuts().length >= 2, "with its great claw: " + cuts().length);
ok(log.filter(l => /summon bw:tiger_axe/.test(l)).length === 1, "one great axe falls"); ok(log.filter(l => /summon bw:tiger_fissure/.test(l)).length === 3 && log.filter(l => /summon bw:tiger_ridge/.test(l)).length === 4, "the ground splits, and four ridges of rock stand up");
ok(log.filter(l => /summon bw:tiger_maw/.test(l)).length >= 1, "the fangs close round the blow"); ok(log.filter(l => /summon bw:tiger_crag/.test(l)).length >= 1, "the ground breaks up"); ok(n_("tiger_fangs") === 0, "no painted tufts");
tick(20); ok(!tiger.isValid, "and it is gone after");
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
