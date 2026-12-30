// The third person a player chose stays theirs: guarding, parrying, with an empty hand, after a showpiece camera. Run like p0_bridge.mjs: node p13_view.mjs
import { world, system, Entity, Player, ItemStack, tick, log } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"]; await import("./scripts/main.js"); const { getState } = await import("./scripts/state.js"); const { finisherCamera } = await import("./scripts/feel.js"); const { classify } = await import("./scripts/weapons.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
world.scoreboard.addObjective("bw_rpg_pow"); const p = new Player(0, 0); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3); const sword = new ItemStack("rpg:training_sword", 1); p.held = sword; tick(3);
const cams = f => { log.length = 0; f(); return log.filter(l => /^camera (?!fade)/.test(l)); };
for (const [cam, name] of [[2, "bw:orbit"], [1, "minecraft:third_person"]]) {
  const st = getState(p); st.mode = st.mode || 1; st.cam = cam; let c = cams(() => tick(3)); ok(c.length && c.at(-1).includes(name), `camera ${cam} goes on: ${c}`);
  let up = 0; c = cams(() => { p.isSneaking = true; tick(30); up = st.guarding ? 9 : 0; p.isSneaking = false; tick(5); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "1", sourceEntity: p }); for (let i = 0; i < 24; i++) { tick(1); up += st.guarding ? 1 : 0; } }); ok(up >= 8 && up < 20 && !st.guarding && !c.length, `sneaking is no guard with Line Age, the button is one for a moment (${up}), and both leave the view alone: [${c}]`);
  const foe = new Entity("minecraft:zombie", 0, 2, 9000); c = cams(() => { tick(20); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "1", sourceEntity: p }); tick(1); const ev = { hurtEntity: p, damage: 4, damageSource: { cause: "entityAttack", damagingEntity: foe }, cancel: false }; world.beforeEvents.entityHurt?.fire?.(ev); tick(30); }); ok(!c.length, `a parry leaves it alone: [${c}]`);
  c = cams(() => { p.held = undefined; tick(30); }); ok(!classify(p) && !c.length, `an empty hand leaves it alone: [${c}]`);
  c = cams(() => { tick(5); p.isSneaking = false; tick(3); p.held = sword; tick(10); }); ok(!c.length, `and the blade taken up again: [${c}]`);
  c = cams(() => { p.location = { x: 0, y: 0, z: 0 }; st.stunUntil = 0; finisherCamera(p, st, foe, [[1, 3, 1, 2, 1, 0.1, "OutCubic"], [4, 2, 1, 1, 1, 0.1, "OutCubic"]], 9); tick(20); }); ok(!c.some(l => l.includes("clear")) && (c.length ? c.at(-1).includes(name) : true), `a showpiece hands it back without a flip: [${c}]`);
  c = cams(() => { system.afterEvents.scriptEventReceive.fire({ id: "bw:view", message: "1", sourceEntity: p }); tick(3); }); ok(c.at(-1)?.includes(name), `and so after a scene of Line Age: [${c}]`);
}
const st = getState(p); st.cam = 0; const c = cams(() => tick(5)); ok(c.length === 1 && c[0].includes("clear"), `switched off, it goes: [${c}]`); ok(!cams(() => tick(40)).length, "and is not touched again");
console.log(fails ? `${fails} FAILED` : "all passed"); process.exit(fails ? 1 : 0);
