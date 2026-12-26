// 일격 and 염익낙화 (sneak + jump of the White Tiger's Axe and the Vermilion's blades). Run like p0_bridge.mjs: node p18_leaps.mjs
import { world, system, Player, Entity, ItemStack, tick, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:baekho_axe", "rpg:jujak_bow", "rpg:training_sword"];
await import("./scripts/main.js"); const { getState } = await import("./scripts/state.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); }; world.scoreboard.addObjective("bw_rpg_pow");
const open = q => ({ isAir: q.y >= 0, isLiquid: false, typeId: "x", location: q }), hall = q => ({ isAir: q.y >= 0 && q.y < 4 && Math.abs(q.z) < 9, isLiquid: false, typeId: "x", location: q });
const p = new Player(0, 0); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3); const st = getState(p); st.mode = st.mode || 1;
const cast = (id, block) => {
  dimension.getBlock = block; p.held = new ItemStack(id, 1); p.location = { x: 0, y: 0, z: 0 }; p.isSneaking = p.isJumping = false; tick(200); Object.assign(st, { busyUntil: 0, stunUntil: 0, hitLockUntil: 0, descentUntil: 0, artAt: 0, cur: null, fallAsked: undefined }); dimension.spawns = [];
  const foes = [[0, 3], [3, 5], [-3, 6], [4, 8], [-4, 8.5]].map(([x, z]) => new Entity("minecraft:zombie", x, z, 1e7)), at = []; let last = foes.map(e => e.hp);
  p.isSneaking = true; tick(1); world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); tick(1); p.isSneaking = false;
  let up = 0; for (let t = 0; t < 110; t++) { tick(1); foes.forEach((e, i) => { if (e.hp < last[i]) at.push(t); last[i] = e.hp; }); if (system.currentTick < st.busyUntil) up = t; }
  const n = {}; for (const e of dimension.spawns) n[e.typeId] = (n[e.typeId] ?? 0) + 1; const hurt = foes.filter(e => e.hp < 1e7).length; foes.forEach(e => e.kill()); tick(60);
  return { n, hurt, at: [...new Set(at)], up };
};
for (const [where, block] of [["open field", open], ["low hall", hall]]) {
  const a = cast("rpg:baekho_axe", block); console.log(where, JSON.stringify(a));
  ok(a.n["bw:tiger_blow"] === 1 && a.n["bw:blow_night"] === 1 && a.n["bw:blow_ground"] === 1 && a.n["bw:blow_moon"] === 1, `${where}: the Tiger, the night, the ground`); ok(a.hurt === 5, `${where}: all five struck (${a.hurt})`); ok(a.at.length >= 1 && Math.min(...a.at) >= 56 && Math.max(...a.at) <= 70, `${where}: one blow (${a.at})`); ok(a.up <= 106, `${where}: free at ${a.up}`);
  const b = cast("rpg:jujak_bow", block); console.log(where, JSON.stringify(b));
  ok(b.n["bw:ember_wings"] === 1 && b.n["bw:ember_quill"] >= 10 && b.n["bw:ember_bloom"] === 1, `${where}: the Bird, its feathers, the flower`); ok(b.hurt === 5, `${where}: all five struck (${b.hurt})`); ok(b.at.length >= 5 && Math.max(...b.at) >= 60, `${where}: burns on`); ok(b.up <= 60, `${where}: free at ${b.up}`);
}
tick(200); ok(!warns.length, "no errors: " + warns.slice(0, 3).join(" | ").slice(0, 400));
console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
