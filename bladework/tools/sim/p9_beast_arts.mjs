// The divine beasts' arts: the Azure Dragon's three (azure.js: 해일참, 유룡, 천해), the Vermilion Bird's sneak-twice (jujak.js: 화조도), the White Tiger's. Offline: node p9_beast_arts.mjs
import { world, system, Entity, Player, ItemStack, tick as tick_, log, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:cheongryong_sword", "rpg:jujak_bow", "rpg:baekho_axe"];
const bad = []; const warn = console.warn; console.warn = (...a) => { bad.push(a.join(" ")); warn(...a); };
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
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
const reset = () => { log.length = 0; dimension.spawns = []; st.busyUntil = 0; st.hitLockUntil = 0; st.iframeUntil = 0; st.artAt = 0; st.descentUntil = 0; parts = {}; total = 0; peak = 0; pushes = 0; tps = 0; push = { x: 0, z: 0 }; };
const sneak = on => { p.isSneaking = on; }, left = () => dimension.spawns.filter(e => e.isValid && e.typeId.startsWith("bw:")).map(e => e.typeId);
const foes = [[2, 4], [-4, 6], [5, 9], [0, 11]].map(([x, z]) => new Entity("minecraft:zombie", x, z, 90000));
const hit_ = (h0) => foes.every((e, i) => e.hp < h0[i]), rows = () => foes.map((e, i) => Math.round(1e5 - e.hp)).join(" ");
// 해일참: to one side, to the other, and let go
reset(); let h0 = foes.map(e => e.hp); sneak(true); tick(2); swing(); tick(2); sneak(false); tick(4); ok(by("azure_sweep").length === 1, "sneak + attack, 해일참: the sea is swept across"); tick(10); ok(by("azure_sweep_l").length === 1 && !by("azure_surge").length, "and back"); tick(12); ok(by("azure_surge").length === 1 && tps === 0, "and let go"); const h1 = foes.map(e => e.hp); tick(24); ok(foes.every((e, i) => e.hp < h1[i]), "it falls on all of them"); tick(60); ok(!left().length, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops());
// 유룡: down low, the rush, the cuts, up, the lightning; and with another sneak, away once more
const twice = () => { sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); }, crowd_ = () => foes.forEach((e, i) => { e.location = { x: 2 * i - 3, y: 0, z: 7 + i }; });
for (const more of [false, true]) {
  p.location = { x: 0, y: 0, z: 0 }; push = { x: 0, z: 0 }; crowd_(); reset(); h0 = foes.map(e => e.hp); twice(); tick(8); ok(by("flow_dragon").length === 1 && perm[2] === false && Math.hypot(p.location.x, p.location.z) < 1, "sneaking twice, 유룡: they go down, and it runs from the spear"); ok(foes.every((e, i) => e.hp === h0[i]), "nothing is struck yet");
  tick(14); ok(p.location.z > 7, "away, with it: " + p.location.z.toFixed(1)); if (more) { tick(3); sneak(true); tick(3); sneak(false); tick(9); ok(by("flow_again").length === 1, "and away once more"); tick(34); } else { tick(18); ok(!by("flow_again").length && by("flow_dragon")[0].isValid, "up round them"); tick(22); }
  ok(perm[2] === true && tps === 0, "they are free"); ok(hit_(h0), "all are struck: " + foes.map((e, i) => Math.round(h0[i] - e.hp))); tick(40); ok(!left().length, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops()); st.artAt = 0; tick(30);
}
function tops() { return Object.entries(parts).sort((a, b) => b[1] - a[1]).slice(0, 6).map(e => e.join(" ")).join(", "); }
// 천해
foes.forEach((e, i) => { e.location = { x: 2 * i - 3, y: 0, z: 9 + i }; }); p.location = { x: 0, y: 0, z: 0 }; push = { x: 0, z: 0 }; reset(); h0 = foes.map(e => e.hp); let up_ = 0, down_ = 0; const kb = p.applyKnockback; p.applyKnockback = (v, y) => { if (y > 0.6) up_ = system.currentTick; if (y < -1) down_ = system.currentTick; kb(v, y); }; const t0_ = system.currentTick;
sneak(true); tick(1); world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); p.isJumping = true; tick(3); p.isJumping = false; sneak(false); tick(6); ok(by("sky_sea").length === 1 && !by("azure_flight").length, "sneak + jump, 천해: the spear is thrown, and the sky is sea"); ok(perm[2] === false, "the wielder stands"); tick(14); const R = by("azure_flight")[0]; ok(!!R && !by("dragon_falls").length, "the dragon comes out of it"); tick(100);
ok(up_ > t0_ + 60 && down_ > up_ + 8 && down_ < t0_ + 100, "they are lifted, and come down with it: " + (up_ - t0_) + ", " + (down_ - t0_)); ok(!R.isValid && perm[2] === true, "it is gone into the ground, they are free"); ok(hit_(h0), "all are struck: " + foes.map((e, i) => Math.round(h0[i] - e.hp))); p.applyKnockback = kb; tick(20); ok(!by("sky_sea").some(e => e.isValid), "the sea has come down");
{ foes.forEach((e, i) => { e.location = { x: p.location.x + (i ? 5 * Math.cos(i * 2) : 0), y: 0, z: p.location.z + (i ? 2 + 4 * Math.abs(Math.sin(i * 2)) : 2) }; }); const strike = () => { const a = foes.map(e => e.hp); swing(); tick(12); return foes.reduce((n, e, i) => n + (e.hp < a[i]), 0); }; st.busyUntil = 0; const wet = strike(); tick(110); foes.forEach((e, i) => { e.location = { x: p.location.x + (i ? 5 * Math.cos(i * 2) : 0), y: 0, z: p.location.z + (i ? 2 + 4 * Math.abs(Math.sin(i * 2)) : 2) }; }); const dry = strike(); ok(wet === 4, "in the rain one blow reaches them all: " + wet + "; when it has stopped, " + dry); }
tick(60); ok(!left().length, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops());
// 염익난무
reset(); p.held = new ItemStack("rpg:jujak_bow", 1); const near_ = () => foes.forEach((e, i) => { e.location = { x: p.location.x + 2 * i - 3, y: 0, z: p.location.z + 4 }; }); near_(); tick(3); h0 = foes.map(e => e.hp); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(14); const FW = by("fire_wings")[0]; ok(!!FW && perm[2] !== false && !by("red_sun").length && !by("jujak_ghost").length, "주작 염익난무: wings of fire, and they are free to move");
for (let k = 0; k < 90; k++) { near_(); swing(); tick(1); } ok(hit_(h0), "the wings strike all before them: " + foes.map((e, i) => Math.round(h0[i] - e.hp))); ok(FW.getProperty("bw:heat") >= 1, "they are hot"); { const z0 = p.location.z; near_(); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(9); ok(FW.getProperty("bw:beat") === 5, "sneaking twice again: they go back"); tick(12); ok(p.location.z - z0 > 6, "and through: " + (p.location.z - z0).toFixed(1)); ok(FW.getProperty("bw:beat") === 6, "thrown open"); tick(24); ok(!FW.isValid, "and burnt away"); } console.log("     peak " + peak + " particles/s", tops()); tick(80);
// 백호
reset(); p.held = new ItemStack("rpg:baekho_axe", 1); foes.forEach((e, i) => { e.location = { x: p.location.x + 2 * i - 3, y: 0, z: p.location.z + 5 }; }); tick(3); const h3 = foes.map(e => e.hp); sneak(true); tick(2); sneak(false); tick(2); sneak(true); tick(1); sneak(false); tick(20);
const G = by("tiger_art")[0]; ok(!!G && perm[2] === false && by("tiger_peak").length === 1, "산군 강림: the mountain comes up, the Tiger on it; they stand"); tick(30); tick(45); ok(!by("tiger_peak").some(e => e.isValid), "the mountain is gone in pieces"); tick(20); ok(G.isValid && perm[2] === true, "it is still there, and they are free"); tick(30); ok(!G.isValid, "the wind has taken it"); ok(foes.every((e, i) => e.hp < h3[i]), "all are struck"); tick(60); ok(!left().length && perm[2] === true, "nothing left: " + left()); console.log("     peak " + peak + " particles/s", tops());
ok(!bad.length, "no errors: " + bad.slice(0, 5).join(" | "));
console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
