// The v5.4 additions: grabs (hold, struggle, throw), dodges, the roar's close camera; the camera always comes back.
import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: p.y >= 0 ? "minecraft:air" : "minecraft:stone", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { REACH } = await import("./scripts/config.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); };
function fight(type, hp, seconds, script) {
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const p = new Player(0, -5); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 2000;
  p.getViewDirection = () => { const dx = m.location.x - p.location.x, dz = m.location.z - p.location.z, n = Math.hypot(dx, dz) || 1; return { x: dx / n, y: 0, z: dz / n }; };
  const m = new Entity(type, 0, 0, hp); m.rot = { x: 0, y: 180 };
  const seen = {}, cam = { free: 0, clear: 0 }, bars = new Set(); let tp = 0, lastCam = "";
  log.length = 0;
  for (let i = 0; i < seconds * 20; i++) {
    script?.(p, m, i);
    tick(1);
    if (p.hp < 1000) p.hp = 2000; if (!p.isValid) break;
    if (p.bar) bars.add(p.bar);
    for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)/.exec(l); if (k) seen[k[1]] = (seen[k[1]] ?? 0) + 1;
      if (l.startsWith("camera minecraft:free")) { cam.free++; lastCam = "free"; } if (l === "camera clear") { cam.clear++; lastCam = "clear"; } if (l === `move #${p.id}`) tp++; }
    log.length = 0;
  }
  // the fight over (the player walks away): whatever camera was on must come back
  p.location = { x: 500, y: 0, z: 500 };
  for (let i = 0; i < 120; i++) { tick(1); for (const l of log) { if (l.startsWith("camera minecraft:free")) lastCam = "free"; if (l === "camera clear") lastCam = "clear"; } log.length = 0; }
  return { p, m, seen, cam, lastCam, tp, bars: [...bars].join(" ") };
}
const guard = (p, m, i) => { const st = getState(p); st.guarding = true; st.guardStart = 0; if (Math.hypot(p.location.x - m.location.x, p.location.z - m.location.z) > 7) p.location = { x: m.location.x, y: 0, z: m.location.z - 5 }; };
for (const [type, hold] of [["bw:thorn_king", "kg_hold"], ["bw:coil_sovereign", "s10_hold"]]) {
  let r = fight(type, 1000, 150, guard);
  console.log(type, JSON.stringify(r.seen), "cam", JSON.stringify(r.cam), "tp", r.tp);
  ok(r.seen[hold] >= 1 || r.seen.s6_hold >= 1, type + ": a guarding player is grabbed");
  ok(r.cam.free > 0 && r.lastCam === "clear", type + ": the close camera came and went back");
  // struggling: swing while held
  r = fight(type, 1000, 150, (p, m, i) => { guard(p, m, i); if (i % 3 === 0) REACH.react?.(p, system.currentTick); });
  console.log("  struggle bars:", r.bars.slice(0, 160));
  ok(/탈출/.test(r.bars), type + ": the held player tore free");
  ok(r.lastCam !== "free", type + ": camera released after struggle");
  // dodges: a player swinging at it while it is idle
  r = fight(type, 1000, 60, (p, m, i) => { if (Math.hypot(p.location.x - m.location.x, p.location.z - m.location.z) > 6) p.location = { x: m.location.x, y: 0, z: m.location.z - 4 }; if (i % 5 === 0) REACH.react?.(p, system.currentTick); });
  const dodges = Object.keys(r.seen).filter(k => k.startsWith("dodge")).reduce((a, k) => a + r.seen[k], 0);
  console.log("  dodge run:", JSON.stringify(r.seen));
  ok(dodges >= 2, type + ": it dodges (" + dodges + ")");
  // roar + ultimate camera
  r = fight(type, 1000, 240, (p, m, i) => { if (i > 80 && i % 6 === 0 && m.isValid) m.applyDamage(9, { cause: "entityAttack", damagingEntity: p }); });
  ok(r.seen[(type.includes("king") ? "k8" : "s8") + "_roar"] >= 1 && r.lastCam === "clear", type + ": roar before the ultimate, camera back");
}
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
