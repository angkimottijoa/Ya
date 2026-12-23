// The Jujak Bow (rpg:jujak_bow) carries the Bladework Vermilion Bird kit (v6.5). Offline test, run like p0_bridge.mjs:
// node p5_jujak_bow.mjs   (folder with ./scripts = BP/scripts and the stand-in @minecraft/server)
import { world, system, Entity, Player, ItemStack, tick, log } from "@minecraft/server";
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
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999; st.hitLockUntil = 0; st.busyUntil = 0;
system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(5); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1);
tick(62);
ok(blazing(p.id), "sneaking twice sets the Vermilion Bird burning");
log.length = 0;
// jump-blinks while it burns leave the 3D ghost afterimages
for (let k = 0; k < 3; k++) { p.isJumping = true; p.isOnGround = false; tick(2); p.isJumping = false; p.isOnGround = true; tick(14); }
const ghosts = log.filter(l => l === "summon bw:jujak_ghost").length;
ok(ghosts > 0, "jump-blinks leave burning 3D afterimages (bw:jujak_ghost): " + ghosts);
tick(260);
const rings = log.filter(l => l === "summon bw:jujak_ring").length;
ok(rings === 1, "the finale calls up the 3D ring of fire (bw:jujak_ring): " + rings);
ok(!blazing(p.id), "and the art ends");
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
