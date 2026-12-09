import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: "x", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
function run(type, seconds, pos) {
  for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false;
  const p = new Player(0, -5); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 5000;
  const m = new Entity(type, 0, 0, 5000); m.rot = { x: 0, y: 180 };
  const by = {}, n = {}; let cur = "-", last = p.hp; log.length = 0;
  for (let i = 0; i < seconds * 20; i++) {
    pos(p, m, i, cur); tick(1);
    for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)_a/.exec(l); if (k) { cur = k[1]; n[cur] = (n[cur] ?? 0) + 1; } }
    log.length = 0;
    if (p.hp < last) by[cur] = (by[cur] ?? 0) + 1; last = p.hp;
  }
  return Object.keys(n).map(k => `${k} ${by[k] ?? 0}/${n[k]}`).join("  ");
}
const front = d => (p, m) => { p.location = { x: m.location.x, y: 0, z: m.location.z - d }; };
let since = 0, was = "";
const late = (d, move, wind, side) => (p, m, i, cur) => { if (cur !== was) { was = cur; since = 0; } since++; const off = cur === move && since >= wind - 3 && since < wind + 14 ? side : 0; if (cur !== move || since < wind + 14) p.location = { x: off, y: 0, z: -d }; };
console.log("king, late sidestep k3 :", run("bw:thorn_king", 150, late(4.5, "k3", 22, 2.2)));
console.log("king, late sidestep k4 :", run("bw:thorn_king", 150, late(10, "k4", 20, 2.6)));
console.log("serpent, late side s5  :", run("bw:coil_sovereign", 200, late(11, "s5", 16, 3.2)));
console.log("serpent, late side s2  :", run("bw:coil_sovereign", 200, late(5, "s2", 20, 3.0)));
