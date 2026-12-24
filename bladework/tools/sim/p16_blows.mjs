// what the last blow of a chain throws up (BP/scripts/blows.js): once a chain, not with the others, small, and gone in a little over a second
import { world, system, Entity, Player, ItemStack, tick, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"]; const bad = []; console.warn = (...a) => bad.push(a.join(" ").slice(0, 200)); let fails = 0; const ok = (c, t) => { console.log((c ? "ok   " : "FAIL ") + t); if (!c) fails++; };
await import("./scripts/main.js"); const { getState } = await import("./scripts/state.js"); const { classify } = await import("./scripts/weapons.js"); const { CLASSES } = await import("./scripts/moves.js");
world.scoreboard.addObjective("bw_rpg_pow"); dimension.spawnParticle = () => {}; dimension.getBlock = q => ({ isAir: q.y >= 0, isLiquid: false, typeId: "x", location: q });
const p = new Player(0, 0); p.inputPermissions = { setPermissionCategory() {} }; world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3); const st = getState(p); st.mode = st.mode || 1;
for (const [id, model] of Object.entries({ "rpg:cheongryong_sword": "azure_break", "rpg:baekho_axe": "tiger_rend", "rpg:jujak_bow": "ember_fan", "rpg:hyeonmu_shield": "jade_bite", "rpg:heukryong_sword": "black_shatter" })) {
  p.held = new ItemStack(id, 1); tick(3); const w = classify(p), n = CLASSES[w?.cls]?.combo?.length; if (!n) { ok(false, id + ": no such weapon"); continue; }
  dimension.spawns = []; st.gauge = 0; st.combo = 0; st.cur = null; st.busyUntil = st.hitLockUntil = 0; const foe = new Entity("minecraft:zombie", 0, 3, 1e9), seen = new Set(), at = [], moves = []; let last = null;
  for (let t = 0; t < 400; t++) { foe.location = { x: p.location.x, y: 0, z: p.location.z + 3 }; if (t % 3 === 0) swing(); tick(1); if (st.cur && st.cur !== last) { last = st.cur; moves.push(st.cur.move); } for (const e of dimension.spawns) if (e.typeId === "bw:" + model && !seen.has(e)) { seen.add(e); at.push(t); } }
  const lasts = moves.filter(m => m === CLASSES[w.cls].combo.at(-1)).length; ok(at.length >= 2 && Math.abs(at.length - lasts) <= 1, `${id} (${w.cls}): ${at.length} of them in ${moves.length} blows, ${lasts} of which ended a chain`);
  ok(at.every((t, i) => !i || t - at[i - 1] > 23), "never two at once"); tick(40); ok(!dimension.spawns.some(e => e.typeId === "bw:" + model && e.isValid), "and gone"); foe.kill(); tick(20);
}
function swing() { world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" }); }
ok(!bad.length, "no errors: " + bad.slice(0, 3)); console.log(fails ? fails + " failed" : "all passed"); process.exit(fails ? 1 : 0);
