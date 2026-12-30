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
const key = () => system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p });     // (hotbar slot 8, the parry button)
key(); tick(8);
ok(st.guarding && p.hasTag("bw_guard"), "holding the guard publishes bw_guard");
const rnd = Math.random; Math.random = () => 0.999;     // (luck has no say in it)
ok(blow(["b2_strike"]) === true, "a white strike is stopped by the guard");
ok(blow(["b2_strike", "bw_red"]) === false, "a red strike goes through the guard");
ok(blow(["b2_strike", "bw_green"]) === false, "a green breath goes through the guard (halved by the engine)");
st.artAt = system.currentTick + 100;
boss.removeTag("bw_parried");
st.guardStart = system.currentTick; tick(1);                                             // (guard raised just now: inside the parry window)
const c1 = blow(["b2_strike"]); tick(1);
ok(c1 === true && boss.hasTag("bw_parried"), "a parried white strike tells the engine (bw_parried), whatever the dice say");
ok(boss.hasTag("bw_perfect") && st.buffMul >= 2 && st.buffUntil > system.currentTick + 20 && st.artAt <= system.currentTick + 41, `…at the last moment it is perfect: a ${st.buffMul}x counter, the art ${100 - (st.artAt - system.currentTick)} ticks nearer`);
boss.removeTag("bw_perfect"); boss.removeTag("bw_parried"); st.guardStart = system.currentTick - 5; st.guardSpam = false; ok(blow(["b2_strike"]) === true, "five ticks early:"); tick(1); ok(boss.hasTag("bw_parried") && !boss.hasTag("bw_perfect") && st.buffMul < 2, "…still a parry, no longer a perfect one");
boss.removeTag("bw_parried"); st.guardStart = system.currentTick - 9; blow(["b2_strike"]); tick(1); ok(!boss.hasTag("bw_parried"), "nine ticks early it is only a guard");
boss.removeTag("bw_parried"); st.guardStart = system.currentTick;
ok(blow(["b2_strike", "bw_red"]) === false && !boss.hasTag("bw_parried"), "a red strike cannot be parried");
ok(blow(["b2_strike", "bw_green"]) === false && !boss.hasTag("bw_parried"), "a green breath cannot be parried");
Math.random = rnd;
tick(20);
ok(!p.hasTag("bw_guard"), "the guard comes down by itself: bw_guard cleared");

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

// 5. Bladework's own giants in an Arcania world
const pow = world.scoreboard.getObjective("bw_rpg_pow") ?? world.scoreboard.addObjective("bw_rpg_pow"); pow.setScore(p, 4000); system.currentTick += 300; tick(1);
const { TITAN_UNIT, sharePct } = await import("./scripts/rpg.js");
const dummy = new Entity("minecraft:slime", 0, 2.5, 1e6); dummy.max = 1e6; dummy.setOnFire = () => {}; boss.remove?.(); boss.location = { x: 500, y: 0, z: 500 };
const hitsOn = (id) => log.filter((l) => l.startsWith("dmg " + id)).map((l) => +l.split(" ")[2]);
st.hitLockUntil = 0; st.busyUntil = 0; st.combo = 0; log.length = 0; const r0 = Math.random; Math.random = () => 0.5;
swing(); tick(16); const onMob = hitsOn("minecraft:slime")[0];
dummy.location = { x: 600, y: 0, z: 600 };
const king = new Entity("bw:thorn_king", 0, 2.5, 1600); king.max = 1600; king.setOnFire = () => {};
let onKing;                                    // (the King may guard or step away: take the first opening cut that lands)
for (let i = 0; i < 40 && onKing === undefined; i++) { king.location = { x: p.location.x, y: 0, z: p.location.z + 2.5 }; st.hitLockUntil = 0; st.busyUntil = 0; st.combo = 0; st.comboUntil = 0; st.cur = null; log.length = 0; swing(); tick(16); onKing = hitsOn("bw:thorn_king")[0]; }
Math.random = r0;
ok(onMob >= 400 * 0.3 && onKing > 0 && Math.abs(onKing / onMob - TITAN_UNIT / 400) < 1e-6, `an Arcania weapon (power 400) hits a mob for ${onMob} and a giant for ${onKing} (as a ${TITAN_UNIT}-damage blade)`);
sharePct(king, 26); ok(king.hasTag("b2_pct_29"), "a giant's 26-damage blow is tagged as 29% of max HP"); sharePct(king, 26, 0.3); ok(king.hasTag("b2_pct_30") && !king.hasTag("b2_pct_29"), "its ultimate as its own share (30%)");
tick(4); ok(!king.getTags().some((t) => t.startsWith("b2_pct_")), "the share tag is gone after the blow");

console.log(fails ? `${fails} FAILED` : "all passed");
process.exit(fails ? 1 : 0);
