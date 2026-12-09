import { world, system, Entity, Player, ItemStack, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: p.y >= 0 ? "minecraft:air" : "minecraft:stone", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { TITAN } = await import("./scripts/titan_data.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; const cw = console.warn; console.warn = (...a) => { warns.push(a.join(" ")); };
function fight(type, hp, seconds, script) {
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const p = new Player(0, -6); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 2000;
  const m = new Entity(type, 0, 0, hp); m.rot = { x: 0, y: 180 };
  const seen = {}, t0 = system.currentTick; let hurt = 0, lastHp = p.hp;
  log.length = 0;
  for (let i = 0; i < seconds * 20; i++) {
    script?.(p, m, i);
    tick(1);
    if (p.hp < lastHp) hurt++; lastHp = p.hp; if (p.hp < 1000) p.hp = 2000; if (!p.isValid) break;
    for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)/.exec(l); if (k) seen[k[1]] = (seen[k[1]] ?? 0) + 1; }
    log.length = 0;
  }
  return { p, m, seen, hurt };
}
// 1. a player standing in front of the King for two minutes: he attacks, the blows land, nothing throws
let r = fight("bw:thorn_king", 1000, 120);
console.log("king moves:", JSON.stringify(r.seen), "player hurt", r.hurt, "name", r.m.nameTag);
ok(r.seen.enter === 1, "king: entrance played once");
ok(["k1_a", "k1_b", "k3_a"].every(k => r.seen[k]), "king: strings ran (k1, k3)");
ok(r.hurt > 3, "king: a standing player is hit");
// 2. the same, with the player far back and to the side at times: charge and spikes appear
r = fight("bw:thorn_king", 1000, 180, (p, m, i) => { if (i % 400 === 0) p.location = { x: m.location.x + 3, y: 0, z: m.location.z - 11 }; });
console.log("king far:", JSON.stringify(r.seen));
ok(r.seen.k4_a || r.seen.k7_a || r.seen.kl3_a, "king: a ranged answer (dash, k4 or k7)");
// 3. hurting him: stance breaks, the phase turns at half, the ultimate comes at a quarter
r = fight("bw:thorn_king", 1000, 240, (p, m, i) => { if (i > 80 && i % 6 === 0 && m.isValid) m.applyDamage(9, { cause: "entityAttack", damagingEntity: p }); });
console.log("king hurt:", JSON.stringify(r.seen), "hp", r.m.hp, "props", JSON.stringify(r.m.properties));
ok(r.seen.collapse_a >= 1, "king: stance broke (collapse)");
ok(r.seen.phase === 1, "king: phase turn at half");
ok(r.seen.k8_a >= 1, "king: ultimate at a quarter");
// 4. a blow jumped: during K1 a player high in the air is not hit
// 5. the Sovereign
r = fight("bw:coil_sovereign", 1200, 150);
console.log("serpent moves:", JSON.stringify(r.seen), "hurt", r.hurt);
ok(r.seen.enter === 1 && (r.seen.s1x_a || r.seen.s2_a), "serpent: strings ran");
ok(r.seen.s4_a >= 1, "serpent: scythe rain came");
r = fight("bw:coil_sovereign", 1200, 300, (p, m, i) => { if (i > 80 && i % 6 === 0 && m.isValid) m.applyDamage(9, { cause: "entityAttack", damagingEntity: p }); });
console.log("serpent hurt:", JSON.stringify(r.seen), "hp", r.m.hp, "props", JSON.stringify(r.m.properties));
ok(r.seen.collapse_a >= 1 && r.seen.phase === 1 && r.seen.s8_a >= 1, "serpent: collapse, moult, ultimate");
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
