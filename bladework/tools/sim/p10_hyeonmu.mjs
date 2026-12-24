// The Tortoise's Shield (hyeonmu.js): the serpent hunts beside a wielder who walks and fights on, the dome goes with them and throws
// foes out, 현무붕지 runs its spires ahead; and the Vermilion Bird's fledglings. Run like p0_bridge.mjs: node p10_hyeonmu.mjs
import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:hyeonmu_shield", "rpg:jujak_bow"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { beastShock, emberFire } = await import("./scripts/spectacle.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; const cw = console.warn; console.warn = (...a) => { warns.push(a.join(" ")); };
world.scoreboard.addObjective("bw_rpg_pow");
const p = new Player(0, 0); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
p.held = new ItemStack("rpg:hyeonmu_shield", 1); tick(3);
const st = getState(p); st.mode = st.mode || 1; st.gauge = 9999;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" }), key = () => system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p });
const by = id => (dimension.spawns ?? []).filter(e => e.typeId === "bw:" + id), reset = () => { log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.gauge = 9999; };
const walk = n => { for (let k = 0; k < n; k++) { p.location = { ...p.location, x: p.location.x + 0.2 }; tick(1); } };
ok(classify(p)?.cls === "tortoise", "the shield's class: " + classify(p)?.cls);
const foes = [new Entity("minecraft:zombie", 3, 1, 9000), new Entity("minecraft:zombie", 6, -2, 9000), new Entity("minecraft:zombie", 9, 2, 9000)];
reset(); swing(); tick(10); ok(by("shell_shock").length === 1, "a bash throws up the shell"); tick(20);
reset(); key(); tick(1); swing(); tick(10); ok(by("black_serpent").length === 1, "사신독굴: the serpent comes"); const hp = foes.map(e => e.hp);
let far = 0; const s = by("black_serpent")[0]; for (let k = 0; k < 40; k++) { walk(1); far = Math.max(far, Math.hypot(s.location.x - p.location.x, s.location.z - p.location.z)); }
swing(); tick(12); ok(by("shell_shock").length >= 2, "and they fight on beside it"); tick(40); ok(foes.filter((e, i) => e.hp < hp[i]).length === 3, "it bites every one of them: " + foes.map((e, i) => hp[i] - e.hp)); ok(far < 11, "never far from them: " + far.toFixed(1));
tick(20); ok(by("jade_spires").length >= 1, "and comes up out of the ground at the end"); tick(80); ok(by("black_serpent").every(e => !e.isValid), "gone");
reset(); key(); tick(5); key(); tick(16); ok(by("shell_dome").length === 1, "천수진: the shell over them"); const dome = by("shell_dome")[0]; walk(30); ok(Math.hypot(dome.location.x - p.location.x, dome.location.z - p.location.z) < 1, "it goes with them");
tick(100); ok(by("jade_spires").length === 5 && !dome.isValid, "flung open into a fence of spires"); tick(60);
const jump = () => { if (world.afterEvents.playerButtonInput?.fire) world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); else { p.isJumping = true; tick(2); p.isJumping = false; } };
reset(); foes[0].location = { x: p.location.x, y: 0, z: p.location.z + 12 }; const h0 = foes[0].hp; key(); tick(1); jump(); tick(12); ok(by("basalt_pen").length === 1, "석화의 눈: the columns shut them in"); ok(by("serpent_flight").length === 1, "석화의 눈: the serpent comes up"); tick(12); ok(by("stone_eye").length === 1, "the eye opens over them"); tick(36); ok(by("stone_crust").length >= 1 && by("stone_patch").length > 4, "what it looks on goes to stone"); const h1_ = foes[0].hp; tick(48); ok(foes[0].hp < h1_ - 50, "and is broken: struck for " + (h0 - foes[0].hp)); ok(by("crust_burst").length >= 1 && by("hex_field").length >= 2, "in pieces"); tick(200);
ok(dimension.spawns.every(e => !e.isValid || !e.typeId.startsWith("bw:")), "nothing left behind: " + dimension.spawns.filter(e => e.isValid).map(e => e.typeId));
reset(); p.held = new ItemStack("rpg:jujak_bow", 1); tick(3); foes[1].location = { x: p.location.x + 3, y: 0, z: p.location.z }; const h1 = foes[1].hp; key(); tick(5); key(); tick(125);
const ch = by("phoenix_chick"); ok(ch.length === 3, "three fledglings fly with them"); let near = 99; for (let k = 0; k < 80; k++) { walk(1); for (let i = 0; i < 3; i++) for (let j = i + 1; j < 3; j++) near = Math.min(near, Math.hypot(ch[i].location.x - ch[j].location.x, ch[i].location.y - ch[j].location.y, ch[i].location.z - ch[j].location.z)); }
console.log("     the closest two of them came: " + near.toFixed(2) + " blocks"); ok(near > 0.9, "never in each other's feathers"); ok(foes[1].hp < h1, "they strike"); tick(120); ok(ch.every(e => !e.isValid), "gone at the end");
st.ember = 1; ok(emberFire("plumes", p) === "ember_plumes", "menu: wings"); st.ember = 2; ok(emberFire("vortex", p) === "flame_vortex", "menu: flames"); st.ember = 0; ok(emberFire("plumes", p) !== emberFire("plumes", p), "or by turns");
ok(!warns.length, "no errors: " + warns.slice(0, 3).join(" | ").slice(0, 400));
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
