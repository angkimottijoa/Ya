// The divine beasts' arts in the round (v6.11): the Azure Spear's water goes where the wielder goes (flow.js), 청룡 강림 calls the
// dragon down (descent.js), the Vermilion Bird is a bird (jujak.js). Offline, run like p0_bridge.mjs: node p9_beast_arts.mjs
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
import { writeFileSync } from "node:fs";
globalThis.__items = ["rpg:training_sword", "rpg:cheongryong_sword", "rpg:jujak_bow"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { flowing } = await import("./scripts/flow.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
let parts = 0; const old = dimension.spawnParticle; dimension.spawnParticle = (...a) => { parts++; return old?.apply(dimension, a); };
const p = new Player(0, 0); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:cheongryong_sword", 1); tick(3);
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" }), key = () => system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p });
const by = id => (dimension.spawns ?? []).filter(e => e.typeId === "bw:" + id), reset = () => { log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999; parts = 0; };
ok(classify(p)?.cls === "azure", "the Azure Dragon's weapon: " + classify(p)?.cls);
const foe = new Entity("minecraft:zombie", 2, 2, 9000);
reset(); key(); tick(1); swing(); tick(4);
ok(by("azure_arc").length >= 1 && flowing(p), "modifier + attack: the water of the coil begins to run");
let moved = 0, far = 0, most = 0; const trace = [];
const arc = e => ({ id: e.id, at: { ...e.location }, q: { ...e.properties }, t: system.currentTick });
const seen = new Map(), look = () => { let n = 0; for (const e of by("azure_arc")) { if (!seen.has(e.id)) seen.set(e.id, arc(e)); if (e.isValid) n++; } most = Math.max(most, n); };
for (let k = 0; k < 72; k++) {                                     // stand, run a ring, then a dash, then stand: never moved by the art, never left by the water
  const a = k * 0.1, v = k < 18 ? { x: 0, z: 0 } : k < 45 ? { x: 0.28 * Math.cos(a), z: 0.28 * Math.sin(a) } : k < 60 ? { x: 0.4, z: 0 } : { x: 0, z: 0 };
  p.location = { x: p.location.x + v.x, y: p.location.y, z: p.location.z + v.z }; const want = { ...p.location }; const n0 = seen.size; tick(1); look();
  moved += Math.hypot(p.location.x - want.x, p.location.z - want.z);
  for (const [id, r] of seen) if (r.t === system.currentTick) far = Math.max(far, Math.hypot(r.at.x - p.location.x, r.at.z - p.location.z));
  trace.push({ p: { ...p.location } });
}
ok(moved < 1e-6, "the art never moves the wielder: " + moved.toFixed(3));
ok(far < 5.5, "and the water is always laid about them: at most " + far.toFixed(1) + " blocks off");
ok(most <= 20, "never too many stretches of it at once: " + most);
if (process.env.TRACE) writeFileSync(process.env.TRACE, JSON.stringify({ trace, arcs: [...seen.values()] }));
tick(6); ok(by("azure_knot").length === 1 && Math.hypot(by("azure_knot")[0].location.x - p.location.x, by("azure_knot")[0].location.z - p.location.z) < 3.5, "it winds into the knot by their side");
swing(); tick(4);
ok(by("azure_dragon").length === 1, "attack again: the dragon comes out of it");
tick(110);
ok(!by("azure_dragon")[0].isValid && by("azure_arc").every(s => !s.isValid) && !by("azure_knot")[0].isValid && !flowing(p), "and all of it is gone at the end"); ok(foe.hp < 9000, "having struck the foe: " + (9000 - foe.hp));
console.log("     " + Math.round(parts / (195 / 20)) + " particles/s on average");
// 청룡 강림
reset(); foe.location = { x: p.location.x + 2, y: p.location.y, z: p.location.z + 7 }; const hp = foe.hp;
key(); tick(1); (world.afterEvents.playerButtonInput?.fire ? world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }) : (p.isJumping = true)); tick(3); p.isJumping = false;
ok(by("storm_cloud").length === 1, "modifier + jump: the thunderhead gathers"); tick(40);
ok(by("azure_dragon").length === 1 && by("jujak").length === 0, "the dragon (the model) comes down out of it"); tick(60);
ok(by("sky_bolt").length >= 5, "lightning strikes: " + by("sky_bolt").length); tick(40);
ok(by("azure_wave").length >= 1, "and the sea breaks out where it dives"); ok(foe.hp < hp, "the foe is struck: " + (hp - foe.hp)); tick(40);
ok(dimension.spawns.every(e => !e.isValid || !e.typeId.startsWith("bw:")), "nothing is left behind: " + dimension.spawns.filter(e => e.isValid).map(e => e.typeId).join(","));
// 주작
reset(); p.held = new ItemStack("rpg:jujak_bow", 1); tick(3); key(); tick(5); key(); tick(20);
ok(by("ember_vortex").length === 1 && by("phoenix").length === 1, "pressed twice: a whirl of fire, and the Vermilion Bird in it"); const bird = by("phoenix")[0]; const y0 = bird.location.y; tick(12); ok(bird.location.y > y0 + 1, "it climbs"); tick(60); ok(!bird.isValid, "and folds itself into them");
tick(230); ok(by("phoenix").length === 2, "and goes up out of the last burst: " + by("phoenix").length); tick(80); ok(!by("phoenix")[1]?.isValid, "gone into the sky");
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
