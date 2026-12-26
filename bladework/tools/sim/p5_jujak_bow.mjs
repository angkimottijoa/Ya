// The Jujak Bow (rpg:jujak_bow) carries the Bladework Vermilion Bird kit (v6.5). Offline test, run like p0_bridge.mjs:
// node p5_jujak_bow.mjs   (folder with ./scripts = BP/scripts and the stand-in @minecraft/server)
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
const near = (a, b) => Math.abs(a - b) < .02;      // (the weapon's own share, k, is in BP/scripts/balance.js)
globalThis.__items = ["rpg:training_sword", "rpg:jujak_bow"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CLASSES } = await import("./scripts/moves.js");
const { blazing } = await import("./scripts/jujak.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:jujak_bow", 1); tick(3);
const w = classify(p);
ok(w?.cls === "ember" && w.el === "ember" && w.rpg && near(w.dmg, 240 * w.k), "the bow is a Vermilion Bird weapon on the RPG power: " + JSON.stringify(w && { cls: w.cls, el: w.el, dmg: w.dmg }));
ok(CLASSES[w.cls].art?.jujak === true, "its sneak-twice art is the Vermilion Bird");
const foe = new Entity("minecraft:zombie", 0, 3, 200);
const st = getState(p); st.mode = st.mode || 1; st.artAt = 0; st.hitLockUntil = 0; st.busyUntil = 0;
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(5); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1);
tick(62);
ok(blazing(p.id), "sneaking twice sets the Vermilion Bird burning");
// every attack is a blow of the wings, and they grow hot; at the end they go back, and through
foe.location = { x: p.location.x, y: 0, z: p.location.z + 4 }; const W = dimension.spawns?.find(e => e.typeId === "bw:fire_wings"), beats = new Set(); let hp = foe.hp; ok(!!W, "wings open on them (bw:fire_wings)");
for (let k = 0; k < 95; k++) { foe.location = { x: p.location.x, y: 0, z: p.location.z + 4 }; foe.hp = Math.max(foe.hp, 1e6); world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" }); tick(1); beats.add(W?.getProperty("bw:beat")); }
ok([1, 2, 3, 4].every(k => beats.has(k)), "attacks strike with them: left, right, down, both: " + [...beats]); ok(W?.getProperty("bw:heat") >= 1, "and make them hot: " + W?.getProperty("bw:heat")); ok(blazing(p.id), "still burning");
tick(140);
ok(!blazing(p.id), "and the art ends");
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
