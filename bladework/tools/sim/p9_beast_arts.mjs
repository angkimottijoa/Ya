// The divine beasts' arts (v6.12): sneak + attack rushes the Azure wielder on with the water about them (flow.js), sneaking twice goes from foe
// to foe (chain.js), sneak + jump calls the dragon down while they stand (descent.js); the Vermilion Bird (jujak.js) likewise. Offline: node p9_beast_arts.mjs
import { world, system, Entity, Player, ItemStack, tick as tick_, log, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:cheongryong_sword", "rpg:jujak_bow", "rpg:baekho_axe"];
const bad = []; const warn = console.warn; console.warn = (...a) => { bad.push(a.join(" ")); warn(...a); };
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { flowing } = await import("./scripts/flow.js");
const { pursuing } = await import("./scripts/chain.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow");
let parts = {}, total = 0, peak = 0, recent = []; dimension.spawnParticle = id => { parts[id] = (parts[id] ?? 0) + 1; total++; recent.push(system.currentTick); };
// solid ground below y 0
dimension.getBlock = q => ({ isAir: q.y >= 0, isLiquid: false, typeId: q.y >= 0 ? "minecraft:air" : "minecraft:stone", location: q });
const p = new Player(0, 0); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true });
// a push carries them on and wears off, as on the ground; a move from place to place is counted
let push = { x: 0, z: 0 }, pushes = 0, tps = 0, far = 0; p.applyKnockback = v => { push = { x: v.x, z: v.z }; if (Math.hypot(v.x, v.z) > 0.01) pushes++; };
const tele = p.teleport.bind(p); p.teleport = (to, o) => { const d = Math.hypot(to.x - p.location.x, to.z - p.location.z); if (d > 0.2) tps++; tele(to, o); };
const perm = {}; p.inputPermissions = { setPermissionCategory: (c, on) => { perm[c] = on; } };
const tick = (n = 1) => { for (let i = 0; i < n; i++) { p.location = { x: p.location.x + push.x, y: p.location.y, z: p.location.z + push.z }; push = { x: push.x * 0.6, z: push.z * 0.6 }; tick_(1); recent = recent.filter(t => t > system.currentTick - 20); peak = Math.max(peak, recent.length); } };
tick(3); p.held = new ItemStack("rpg:cheongryong_sword", 1); tick(3);
const st = getState(p); st.mode = st.mode || 1;
const by = id => (dimension.spawns ?? []).filter(e => e.typeId === "bw:" + id), swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
const reset = () => { log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.iframeUntil = 0; st.gauge = 9999; st.descentUntil = 0; parts = {}; total = 0; peak = 0; pushes = 0; tps = 0; push = { x: 0, z: 0 }; };
const sneak = on => { p.isSneaking = on; }, left = () => dimension.spawns.filter(e => e.isValid && e.typeId.startsWith("bw:")).map(e => e.typeId);
const foes = [[2, 4], [-4, 6], [5, 9], [0, 11]].map(([x, z]) => new Entity("minecraft:zombie", x, z, 90000));
// 쉬우
reset(); sneak(true); tick(2); swing(); tick(2); sneak(false); const z0 = p.location.z; tick(44);
ok(by("azure_arc").length > 5 && flowing(p), "sneak + attack: the water runs"); ok(p.location.z - z0 > 12 && tps === 0, "and carries them on, pushed, never moved: " + (p.location.z - z0).toFixed(1) + " blocks, " + tps + " teleports");
tick(22); ok(by("azure_dragon").length === 1, "the dragon comes out of it"); const D = by("azure_dragon")[0]; let jerk = 0, was = null, dir = null;
for (let k = 0; k < 80 && D.isValid; k++) { const l = { ...D.location }; if (was) { const d = { x: l.x - was.x, y: l.y - was.y, z: l.z - was.z }, n = Math.hypot(d.x, d.y, d.z); if (dir && n > 0.05) jerk = Math.max(jerk, Math.acos(Math.max(-1, Math.min(1, (d.x * dir.x + d.y * dir.y + d.z * dir.z) / n))) * 57.3); if (n > 0.05) dir = { x: d.x / n, y: d.y / n, z: d.z / n }; } was = l; tick(1); }
ok(jerk < 40, "its head never turns more than " + jerk.toFixed(0) + " degrees in a tick"); tick(20); ok(!left().length, "nothing left: " + left()); console.log("     peak " + peak + " particles/s");
// 쉬쉬: from foe to foe
p.location = { x: 0, y: 0, z: 0 }; reset(); const hp = foes.map(e => e.hp); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false);
let T = 0; const order = []; for (; T < 160; T++) { tick(1); foes.forEach((e, i) => { if (e.hp < hp[i] - 1 && !order.includes(i)) order.push(i); }); if (T > 8 && !pursuing(p)) break; }
ok(order.length === 4, "sneaking twice: every foe is cut, one by one: " + order); ok(tps === 0 && pushes > 8, "pushed from one to the next (" + pushes + " pushes), never moved from place to place"); ok(T < 110, "all of it in " + T + " ticks");
tick(60); ok(!left().length, "nothing left: " + left()); ok((parts["bw:el_geyser"] ?? 0) > 4, "the water breaks out where they were cut: " + parts["bw:el_geyser"]); console.log("     peak " + peak + " particles/s", tops());
function tops() { return Object.entries(parts).sort((a, b) => b[1] - a[1]).slice(0, 6).map(e => e.join(" ")).join(", "); }
// with no one there
const all = foes.map(e => ({ ...e.location })); foes.forEach(e => { e.location = { x: 500, y: 0, z: 500 }; }); p.location = { x: 0, y: 0, z: 0 }; reset(); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(90);
ok(!pursuing(p) && pushes > 5 && (parts["bw:sky_bolt0"] ?? 0) + (parts["bw:sky_bolt1"] ?? 0) + (parts["bw:sky_bolt2"] ?? 0) >= 3, "with no one there: three cuts ahead, and it ends"); tick(60);
// 강림
foes.forEach((e, i) => { e.location = { x: 2 * i - 3, y: 0, z: 11 + i }; }); p.location = { x: 0, y: 0, z: 0 }; reset(); const h2 = foes.map(e => e.hp); sneak(true); tick(1); world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); p.isJumping = true; tick(3); p.isJumping = false; sneak(false);
ok((parts["bw:storm_puff"] ?? 0) >= 1, "sneak + jump: the cloud gathers (" + parts["bw:storm_puff"] + ")"); ok(perm[2] === false && perm[6] === false, "the wielder stands: neither walks nor jumps");
tick(30); const at = { ...p.location }; ok(Math.hypot(at.x, at.z) < 0.01, "and is not moved"); const R = by("azure_dragon")[0]; ok(!!R, "the dragon comes out of it"); jerk = 0; was = dir = null; let low = 99, high = 0, n = 0, step = [99, 0];
for (; n < 260 && R?.isValid; n++) { const l = { ...R.location }; if (was) { const d = { x: l.x - was.x, y: l.y - was.y, z: l.z - was.z }, q = Math.hypot(d.x, d.y, d.z); step = [Math.min(step[0], q), Math.max(step[1], q)]; if (dir) jerk = Math.max(jerk, Math.acos(Math.max(-1, Math.min(1, (d.x * dir.x + d.y * dir.y + d.z * dir.z) / q))) * 57.3); dir = { x: d.x / q, y: d.y / q, z: d.z / q }; } if (l.y > 0) low = Math.min(low, l.y); high = Math.max(high, l.y); was = l; tick(1); }
ok(jerk < 22, "its way never breaks: at most " + jerk.toFixed(1) + " degrees a tick; " + step.map(v => v.toFixed(2)) + " blocks a tick; " + n + " ticks in the air"); ok(perm[2] === true && perm[6] === true, "the wielder is free again");
ok(was && was.y < -5, "it goes on down into the ground: " + was?.y.toFixed(1)); ok(foes.every((e, i) => e.hp < h2[i]), "all are struck: " + foes.map((e, i) => Math.round(h2[i] - e.hp))); tick(60); ok(!left().length, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops());
// 주작
reset(); p.held = new ItemStack("rpg:jujak_bow", 1); tick(3); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(18);
ok(by("phoenix").length === 1, "주작: the bird is born of the whirl"); ok(perm[2] === false, "and they stand while it is called"); tick(60); ok(perm[2] === true && !by("phoenix")[0]?.isValid, "it is in them: they are free");
tick(280); ok(by("phoenix").length === 2, "it goes up out of the last burst: " + by("phoenix").length); tick(80); ok(!left().filter(x => x.includes("phoenix")).length, "gone into the sky");
// 백호
reset(); p.held = new ItemStack("rpg:baekho_axe", 1); foes.forEach((e, i) => { e.location = { x: p.location.x + 2 * i - 3, y: 0, z: p.location.z + 5 }; }); tick(3); const h3 = foes.map(e => e.hp); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(20);
const G = by("white_tiger")[0]; ok(!!G && perm[2] === false && (parts["bw:tiger_rend_open"] ?? 0) === 1, "천붕: the wound opens, the tiger leaps, they stand"); tick(30); const big = G?.properties["bw:size"]; tick(38); ok(G && G.properties["bw:size"] >= 2.6 && (!G.isValid || G.location.y > 0.5), "it goes home at its full size (" + big + "), by the way it came"); tick(12); ok(!G?.isValid && parts["bw:tiger_rend_shut"] === 1, "and the wound closes"); ok(foes.every((e, i) => e.hp < h3[i]), "all are struck"); tick(60); ok(!left().length && perm[2] === true, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops());
ok(!bad.length, "no errors: " + bad.slice(0, 5).join(" | "));
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
