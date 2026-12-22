// Rex's Masterworks (rex.js): each of the seven strikes, and each of its three arts begins, hurts what it is aimed at, and leaves nothing. Offline: node p11_rex.mjs
import { world, system, Entity, Player, ItemStack, tick as tick_, log, dimension } from "@minecraft/server";
const IDS = ["trident", "ice_spear", "judgment_staff", "judgment_hammer", "nightmare", "leviathan", "balmung"].map(n => "rpg:rex_" + n);
globalThis.__items = ["rpg:training_sword", ...IDS]; const bad = []; console.warn = (...a) => bad.push(a.join(" "));
await import("./scripts/main.js"); const { getState } = await import("./scripts/state.js"); const { classify } = await import("./scripts/weapons.js"); const { CLASSES } = await import("./scripts/moves.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; world.scoreboard.addObjective("bw_rpg_pow");
let recent = [], peak = 0; dimension.spawnParticle = () => recent.push(system.currentTick); dimension.getBlock = q => ({ isAir: q.y >= 0, isLiquid: false, typeId: "x", location: q });
const p = new Player(0, 0), perm = {}; world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.inputPermissions = { setPermissionCategory: (c, on) => { perm[c] = on; } };
const tick = n => { for (let i = 0; i < n; i++) { tick_(1); recent = recent.filter(t => t > system.currentTick - 20); peak = Math.max(peak, recent.length); } };
const st = getState(p), foes = [[0, 5], [2, 6], [-2, 7]].map(([x, z]) => new Entity("minecraft:zombie", x, z, 1e6)), swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
const reset = () => { tick(3); dimension.spawns = []; st.busyUntil = st.hitLockUntil = st.iframeUntil = st.descentUntil = 0; st.gauge = 9999; st.mode = st.mode || 1; peak = 0; p.location = { x: 0, y: 0, z: 0 }; foes.forEach((e, i) => { e.location = { x: [0, 2, -2][i], y: 0, z: 5 + i }; }); };
const HOW = {
  "sneak + attack": () => { p.isSneaking = true; tick(2); swing(); tick(2); p.isSneaking = false; }, "sneak twice": () => { p.isSneaking = true; tick(2); p.isSneaking = false; tick(2); p.isSneaking = true; tick(1); p.isSneaking = false; },
  "sneak + jump": () => { p.isSneaking = true; tick(1); world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); p.isJumping = true; tick(2); p.isJumping = false; p.isSneaking = false; } };
for (const id of IDS) {
  p.held = new ItemStack(id, 1); tick(3); reset(); const w = classify(p); if (!CLASSES[w?.cls]?.rex) { ok(false, id + " is no masterwork: " + w?.cls); continue; }
  for (const [n, go] of Object.entries(HOW)) { reset(); const hp = foes.map(e => e.hp); go(); tick(60); if (n === "sneak twice") for (let k = 0; k < 3; k++) { swing(); tick(14); } tick(230); const hurt = foes.reduce((a, e, i) => a + hp[i] - e.hp, 0), left = dimension.spawns.filter(e => e.isValid && e.typeId.startsWith("bw:")).map(e => e.typeId);
    ok(hurt > 0 && !left.length && peak < 230 && perm[2] !== false, `${id.slice(8)}, ${n}: ${Math.round(hurt)} dealt, ${new Set(dimension.spawns.map(e => e.typeId)).size} models, peak ${peak}/s` + (left.length ? ", left: " + left : "")); }
}
ok(!bad.length, "no errors: " + [...new Set(bad)].slice(0, 6).join(" | ")); console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
