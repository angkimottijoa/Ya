// v6.0: moving before it strikes - the King leaps, glides and circles; the Sovereign springs, circles, weaves, rears.
import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: "x", location: p });
dimension.runCommand = () => {};
await import("./scripts/main.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); };
const reset = () => { for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false; };
const anims = () => { const out = []; for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)/.exec(l); if (k) out.push(k[1]); } return out; };
for (const type of ["bw:thorn_king", "bw:coil_sovereign"]) {
  const king = type.includes("king");
  // a player who keeps their distance (8-14 blocks off) and one who stays near: what does it do?
  for (const [name, keep] of [["far", 12], ["near", 6.5]]) {
    reset(); const p = new Player(0, keep); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = 9000;
    const m = new Entity(type, 0, 0, 9000); m.rot = { x: 0, y: 0 };
    const seen = {}; let maxStep = 0, last = { ...m.location }, landed = 0, close = 0;
    for (let i = 0; i < 1600; i++) {
      const dx = p.location.x - m.location.x, dz = p.location.z - m.location.z, d = Math.hypot(dx, dz) || 1;
      if (d < keep - 2 || d > keep + 6) p.location = { x: m.location.x + dx / d * keep, y: 0, z: m.location.z + dz / d * keep };
      tick(1);
      for (const a of anims()) seen[a] = (seen[a] ?? 0) + 1;
      const st = Math.hypot(m.location.x - last.x, m.location.z - last.z); maxStep = Math.max(maxStep, st); last = { ...m.location };
      const dd = Math.hypot(p.location.x - m.location.x, p.location.z - m.location.z); if (dd < 2 && p.location.y < 1) close++;          // (held up in a hand does not count)
      log.length = 0; if (p.hp < 5000) p.hp = 9000;
    }
    console.log(" ", type, name, JSON.stringify(seen), "max step", maxStep.toFixed(2), "inside", close);
    const moves = king ? ["kleap", "kleapc_a", "kskid", "kcircle_l", "kcircle_r", "kstalk"] : ["sspring_a", "scircle_l", "scircle_r", "sweave", "srear"];
    const used = moves.filter(k => seen[k]);
    if (name === "far") ok(used.length >= 2, `${type}: from afar it closes in with its own movements (${used.join(",")})`);
    else ok(used.some(k => /circle|rear/.test(k)), `${type}: up close it circles or rears before striking (${used.join(",")})`);
    ok(close === 0, `${type} ${name}: it never lands on top of the player`);
    ok(maxStep < 3, `${type} ${name}: no teleport-like jumps (largest step ${maxStep.toFixed(2)})`);
  }
}
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
