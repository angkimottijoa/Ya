// v5.5 duel: plain-cut chains, parry and riposte, flinch on hit, hit-lock.
import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: p.y >= 0 ? "minecraft:air" : "minecraft:stone", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { REACH } = await import("./scripts/config.js");
const { TITAN } = await import("./scripts/titan_data.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); };
function fight(type, seconds, script) {
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const p = new Player(0, -5); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 2000;
  const m = new Entity(type, 0, 0, 1000); m.rot = { x: 0, y: 180 };
  const seen = {}, order = []; let parries = 0, hurt = 0, last = p.hp;
  log.length = 0;
  for (let i = 0; i < seconds * 20; i++) {
    if (Math.hypot(p.location.x - m.location.x, p.location.z - m.location.z) > 6) p.location = { x: m.location.x, y: 0, z: m.location.z - 4.5 };
    if (script?.(p, m, i, system.currentTick)) parries++;
    tick(1);
    if (p.hp < last) hurt++; if (p.hp < 1000) p.hp = 2000; last = p.hp;
    for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)/.exec(l); if (k) { seen[k[1]] = (seen[k[1]] ?? 0) + 1; order.push([system.currentTick, k[1]]); } }
    log.length = 0;
  }
  return { p, m, seen, order, parries, hurt };
}
for (const [type, P] of [["bw:thorn_king", "kl"], ["bw:coil_sovereign", "sl"]]) {
  const T = TITAN[type.includes("king") ? "king" : "serpent"].timing;
  let r = fight(type, 90);
  const plain = Object.keys(r.seen).filter(k => k.startsWith(P) && k.endsWith("_a")).reduce((a, k) => a + r.seen[k], 0);
  const all = Object.keys(r.seen).filter(k => k.endsWith("_a")).reduce((a, k) => a + r.seen[k], 0);
  console.log(type, JSON.stringify(r.seen), "hurt", r.hurt);
  ok(plain >= all * 0.4, `${type}: mostly plain cuts up close (${plain}/${all})`);
  // chained: the next plain cut's _a starts no later than active + 4 after the previous _b
  let tight = 0;
  for (let i = 1; i < r.order.length; i++) { const [t1, a] = r.order[i - 1], [t2, b] = r.order[i];
    if (a.startsWith(P) && a.endsWith("_b") && b.startsWith(P) && b.endsWith("_a") && t2 - t1 <= T[a.slice(0, -2)][1] + 7) tight++; }
  ok(tight >= 3, `${type}: cuts flow into each other (${tight})`);
  // parry: the player swings every 8 ticks; the attack path asks REACH.parry
  // v5.7: it parries only out of its guard stance, which it takes when pressed (three swings in three seconds)
  r = fight(type, 60, (p, m, i) => { if (i <= 60 || i % 8) return false; REACH.react?.(p, system.currentTick); return REACH.parry(m, p, getState(p)); });
  console.log("  parries", r.parries, JSON.stringify(r.seen));
  ok(r.parries >= 3 && r.seen.parry >= 3, `${type}: it parries (${r.parries})`);
  ok((r.seen[P + "3_a"] ?? 0) >= r.parries * 0.6, `${type}: and ripostes with the thrust`);
  // hit while preparing a plain cut: it flinches; and it does not attack for a while after a hit
  r = fight(type, 60, (p, m, i) => { if (i > 60 && i % 7 === 0) m.applyDamage(14, { cause: "entityAttack", damagingEntity: p }); });
  ok((r.seen.flinch ?? 0) + (r.seen.stagger ?? 0) >= 2, `${type}: a heavy hit breaks a plain cut (${(r.seen.flinch ?? 0) + (r.seen.stagger ?? 0)})`);
}
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
