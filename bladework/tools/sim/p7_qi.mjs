// Sword qi (v6.11): every qi sword bends its own qi round the blade's path (bw:qa_<name><v>_arc / _ring / _lance), each kind of
// blow in its own shape, about the swordsman; and each behaviour does what it says. QI_DUMP=file writes what was drawn. Offline test, run like p0_bridge.mjs: node p7_qi.mjs (folder with ./scripts = BP/scripts and the stand-in).
import { world, Entity, Player, ItemStack, tick, dimension, system } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"];
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { classify } = await import("./scripts/weapons.js");
const { CUSTOM_WEAPONS } = await import("./scripts/generated_weapons.js");
const { QI } = await import("./scripts/qi_data.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const pics = []; dimension.spawnParticle = (id, at, v) => { if (/^bw:q[aip]_/.test(id)) pics.push({ id, at: { ...at }, v: Object.fromEntries(Object.entries(v?._f ?? {}).map(([k, x]) => [k.replace("variable.", ""), x])), t: system.currentTick }); };
const items = Object.entries(CUSTOM_WEAPONS).filter(([, w]) => w.qi);
ok(items.length > 0 && items.every(([, w]) => QI[w.qi]), "every qi sword has its qi: " + items.length);
const p = new Player(0, 0);
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
const st = getState(p); st.mode = st.mode || 1;
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
const tally = []; let most = 0;
const seen = {}, dump = process.env.QI_DUMP ? {} : null;
for (const [id, w] of items) {
  const foe = new Entity("minecraft:zombie", p.location.x + 0.3, p.location.z + (w.cls === "dagger" ? 1.6 : 3), 9999);
  p.held = new ItemStack(id, 1); tick(2);
  const c = classify(p);
  if (c?.qi !== w.qi) { ok(false, id + " classifies with its qi: " + JSON.stringify(c)); continue; }
  pics.length = 0; const hp0 = foe.hp;
  const blows = [];
  for (let k = 0; k < 5; k++) { st.busyUntil = 0; st.hitLockUntil = 0; const t0 = system.currentTick; swing(); tick(20); blows.push({ anim: st.cur?.move?.anim ?? "", t0, at: { ...p.location } }); }
  tick(40);
  // its weapon skill (parry button + attack): staged - the qi gathered in, broken round the swordsman, let go
  pics.length && (pics.skill = pics.length); st.busyUntil = 0; st.hitLockUntil = 0; st.free = true; const struck = hp0 - foe.hp; foe.kill(); tick(2); system.afterEvents.scriptEventReceive.fire({ id: "bw:parry", message: "", sourceEntity: p }); tick(1);
  const t0 = system.currentTick; swing(); const anim = st.cur?.move?.anim ?? "", was = st.cur?.isSkill; tick(70); st.free = false; blows.push({ anim, t0, at: { ...p.location }, skill: true });
    const drawn = pics.slice(pics.skill ?? 0), off = drawn.filter(x => /^bw:qp_/.test(x.id)).length; tally.push([w.qi, anim, !!was, drawn.length, off]);
    ok(was && drawn.length > 20, `${id} skill ${anim}: ${drawn.length} drawn, ${off} thrown off`); most = Math.max(most, ...[...new Set(drawn.map(x => x.t))].map(t => drawn.filter(x => x.t >= t && x.t < t + 20).length));
  if (dump) dump[w.qi] = { blows, pics: pics.map(x => ({ ...x })) };
  const mine = pics.slice(0, pics.skill).filter(x => /^bw:q[ai]_/.test(x.id) && x.id.replace(/^bw:q[ai]_/, "").startsWith(w.qi));
  seen[QI[w.qi].beh.b] = (seen[QI[w.qi].beh.b] ?? 0) + 1;
  ok(mine.length > 0 && struck > 0, `${id} (${QI[w.qi].beh.b}): ${mine.length} pictures, the foe struck for ${struck.toFixed(0)}`);
  ok(mine.every(x => x.v.size > 0.3 && x.v.life > 0.1), `  its pictures have a size and a life`);
  if (QI[w.qi].bent) {
    const shape = sh => mine.filter(x => x.id.endsWith("_" + sh)), here = x => Math.hypot(x.at.x - p.location.x, x.at.z - p.location.z);
    ok(shape("arc").length > 0 && shape("arc").filter(x => !(x.v.speed > 0)).every(x => here(x) < 4), `  its cuts open round the swordsman (${shape("arc").length} arcs, ${shape("ring").length} rings, ${shape("lance").length} lances)`);
    ok(["dx", "dy", "dz", "mx", "my", "mz", "speed", "drag", "ax", "ay", "az", "rot", "rate", "hold", "grow", "swell"].every(k => mine.every(x => Number.isFinite(x.v[k]))), "  every number its particles read is set");
    if (w.cls === "sword") ok(shape("ring").length > 0 && shape("lance").length > 0, "  a spin is a spiral and a thrust a lance");
  }
  tick(2);
}
if (dump) (await import("fs")).writeFileSync(process.env.QI_DUMP, JSON.stringify(dump));
ok(most < 220, "at most " + most + " particles started in any second of a skill");
console.log("behaviours:", JSON.stringify(seen));
console.log(fails ? fails + " failed" : "all passed");
process.exit(fails ? 1 : 0);
