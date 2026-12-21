// Sword qi (v6.8): every qi sword lays its own picture (bw:qi_<name><v>) along each cut, and each behaviour does what it
// says. Offline test, run like p0_bridge.mjs: node p7_qi.mjs (folder with ./scripts = BP/scripts and the stand-in).
import { world, Entity, Player, ItemStack, tick, dimension, system } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CUSTOM_WEAPONS } = await import("./scripts/generated_weapons.js");
const { QI } = await import("./scripts/qi_data.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const pics = []; dimension.spawnParticle = (id, at, v) => { if (id.startsWith("bw:qi_")) pics.push({ id, at: { ...at }, v: v?._f ?? {}, t: system.currentTick }); };
const items = Object.entries(CUSTOM_WEAPONS).filter(([, w]) => w.qi);
ok(items.length > 0 && items.every(([, w]) => QI[w.qi]), "every qi sword has its qi: " + items.length);
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
const st = getState(p); st.mode = st.mode || 1;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
const seen = {};
for (const [id, w] of items) {
  const foe = new Entity("minecraft:zombie", 0.3, 3, 9999);
  p.held = new ItemStack(id, 1); tick(2);
  const c = classify(p);
  if (c?.qi !== w.qi) { ok(false, id + " classifies with its qi: " + JSON.stringify(c)); continue; }
  pics.length = 0; const hp0 = foe.hp;
  for (let k = 0; k < 3; k++) { st.busyUntil = 0; st.hitLockUntil = 0; swing(); tick(16); }
  tick(40);
  const mine = pics.filter(x => x.id.startsWith("bw:qi_" + w.qi));
  seen[QI[w.qi].beh.b] = (seen[QI[w.qi].beh.b] ?? 0) + 1;
  ok(mine.length > 0 && foe.hp < hp0, `${id} (${QI[w.qi].beh.b}): ${mine.length} pictures, the foe struck for ${(hp0 - foe.hp).toFixed(0)}`);
  ok(mine.every(x => x.v.size > 0.5 && x.v.life > 0.1), `  its pictures have a size and a life`);
  foe.kill(); tick(2);
}
console.log("behaviours:", JSON.stringify(seen));
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
