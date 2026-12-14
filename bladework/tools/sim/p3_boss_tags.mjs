// Bladework's side of the boss engine v2 tags (see arcania/add/bp/scripts/boss2.js). Same set-up as p0_bridge.mjs: node p3_boss_tags.mjs
import { world, system, Entity, Player, ItemStack, tick, log } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:jt_warrior"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { isStunned } = await import("./scripts/status.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:jt_warrior", 1); tick(3);
const st = getState(p);
const boss = new Entity("rpg:db_meadow", 0, 2.5, 100000); boss.max = 100000; boss.setOnFire = () => {}; boss.addTag("rpg_b2");
const blow = (tags = []) => { for (const t of tags) boss.addTag(t); const ev = { hurtEntity: p, damage: 10, damageSource: { cause: "entityAttack", damagingEntity: boss }, cancel: false };
  world.beforeEvents.entityHurt.fire(ev); for (const t of tags) boss.removeTag(t); return ev.cancel; };

// 1. contact damage of an engine boss never lands; an announced strike does
ok(blow() === true, "a boss hit without b2_strike is cancelled");
ok(blow(["b2_strike"]) === false, "an announced strike lands on a player who is not defending");

// 2. guard: white is stopped, red goes through, green goes through (the engine halves it); the guard is published as a tag
p.isSneaking = true; tick(30);
ok(st.guarding && p.hasTag("bw_guard"), "holding the guard publishes bw_guard");
const rnd = Math.random; Math.random = () => 0.999;     // (no lucky parry)
ok(blow(["b2_strike"]) === true, "a white strike is stopped by the guard");
ok(blow(["b2_strike", "bw_red"]) === false, "a red strike goes through the guard");
ok(blow(["b2_strike", "bw_green"]) === false, "a green breath goes through the guard (halved by the engine)");
Math.random = () => 0;                                                                  // (every parry roll succeeds)
boss.removeTag("bw_parried");
st.guardStart = system.currentTick; tick(1);                                             // (guard raised just now: inside the parry window)
const c1 = blow(["b2_strike"]); tick(1);
ok(c1 === true && boss.hasTag("bw_parried"), "a parried white strike tells the engine (bw_parried)");
boss.removeTag("bw_parried"); st.guardStart = system.currentTick;
ok(blow(["b2_strike", "bw_red"]) === false && !boss.hasTag("bw_parried"), "a red strike cannot be parried");
ok(blow(["b2_strike", "bw_green"]) === false && !boss.hasTag("bw_parried"), "a green breath cannot be parried");
Math.random = rnd;
p.isSneaking = false; tick(4);
ok(!p.hasTag("bw_guard"), "letting go clears bw_guard");

// 3. the weight of the player's blow is tagged for the engine; Bladework's own stun meter leaves engine bosses alone
const seen = new Set();
world.afterEvents.entityHurt.subscribe(({ hurtEntity }) => { if (hurtEntity === boss) for (const t of ["bw_hit", "bw_h2", "bw_h3", "bw_h4"]) if (boss.hasTag(t)) seen.add(t); });
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "Attack" });
for (let i = 0; i < 14; i++) { swing(); tick(16); }
ok(seen.has("bw_hit"), "hits on the boss are tagged: " + [...seen].join(" "));
ok(!isStunned(boss.id), "14 hits do not fill Bladework's own stun meter on an engine boss");
tick(5); ok(!["bw_hit", "bw_h2", "bw_h3", "bw_h4"].some((t) => boss.hasTag(t)), "the tags are cleared after the hit");

// 4. the engine's groggy opens the boss to an execution
system.afterEvents.scriptEventReceive.fire({ id: "bw:groggy", message: "80", sourceEntity: boss }); tick(2);
ok(isStunned(boss.id), "scriptevent bw:groggy stuns the boss for Bladework (execution prompt)");
tick(90); ok(!isStunned(boss.id), "…for its 80 ticks");

console.log(fails ? `${fails} FAILED` : "all passed");
process.exit(fails ? 1 : 0);
