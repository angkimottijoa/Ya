// v5.6: from behind it wheels round at once; from afar it dashes in.
import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: "x", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); };
const fwd = m => { const y = (m.rot?.y ?? 0) * Math.PI / 180; return { x: -Math.sin(y), z: Math.cos(y) }; };
for (const type of ["bw:thorn_king", "bw:coil_sovereign"]) {
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const p = new Player(0, -5); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 5000;
  const m = new Entity(type, 0, 0, 5000); m.rot = { x: 0, y: 180 };
  // 1. behind it, hitting it every 8 ticks: how long until it answers (a blow lands on the player or it faces them)
  let answered = [], hits = 0, last = p.hp, hitAt = -1;
  for (let i = 0; i < 1200; i++) {
    const f = fwd(m), back = type.includes("king") ? 3.2 : 4.8;
    if (hitAt < 0) p.location = { x: m.location.x - f.x * back, y: 0, z: m.location.z - f.z * back };      // (it steps behind again only once it has been answered)
    if (i > 80 && i % 8 === 0) { m.applyDamage(3, { cause: "entityAttack", damagingEntity: p }); if (hitAt < 0) hitAt = i; }
    tick(1); log.length = 0;
    if (p.hp < last && hitAt >= 0) { answered.push(i - hitAt); hitAt = -1; } last = p.hp; if (p.hp < 2000) p.hp = 5000;
  }
  answered.sort((a, b) => a - b);
  console.log(type, "behind: answered", answered.length, "times; median ticks", answered[answered.length >> 1]);
  ok(answered.length >= 10 && answered[answered.length >> 1] <= 30, type + ": a player hacking at its back is answered within 1.5 s");
  // 2. far off: it closes 14 blocks fast
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const q = new Player(0, -16); world.afterEvents.playerSpawn.fire({ player: q, initialSpawn: true }); q.hp = q.max = 5000;
  const n = new Entity(type, 0, 0, 5000); n.rot = { x: 0, y: 180 };
  let closeAt = -1;
  for (let i = 0; i < 400; i++) { tick(1); log.length = 0; if (i > 70 && closeAt < 0 && Math.hypot(q.location.x - n.location.x, q.location.z - n.location.z) < 7.5) closeAt = i - 70; }
  console.log("  closed 16 -> 7.5 blocks in", closeAt, "ticks after entrance");
  ok(closeAt >= 0 && closeAt <= 30, type + ": closes the distance fast");
}
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
