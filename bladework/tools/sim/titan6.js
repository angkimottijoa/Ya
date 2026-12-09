// v5.7: sword waves, the charged cut on an opening, the guard stance, rare grabs, mashing that only softens a hold.
import { world, system, Entity, Player, tick, log, dimension } from "@minecraft/server";
dimension.getBlock = p => ({ isAir: p.y >= 0, isSolid: p.y < 0, isLiquid: false, typeId: "x", location: p });
dimension.runCommand = () => {};
const sig = () => { const subs = []; return { subscribe: f => subs.push(f), fire: e => subs.forEach(f => f(e)) }; };
world.afterEvents.itemStartUse = sig(); world.afterEvents.itemStopUse = sig(); world.afterEvents.itemCompleteUse = sig();
await import("./scripts/main.js");
const { getState } = await import("./scripts/state.js");
const { TITAN_TEST } = await import("./scripts/titan.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => { warns.push(a.join(" ")); };
const DBG = process.env.DBG;
const reset = () => { for (const e of [...dimension.entities]) if (e.isValid) e.isValid = false; };
const spawnP = (x, z, hp = 5000) => { const p = new Player(x, z); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); p.hp = p.max = hp; return p; };
const anims = () => { const out = []; for (const l of log) { const k = /mobanim #\d+ animation\.bw\.\w+\.(\w+)/.exec(l); if (k) out.push(k[1]); } return out; };

for (const type of ["bw:thorn_king", "bw:coil_sovereign"]) {
  const king = type.includes("king"), CK = king ? "kc" : "sc";
  // 1. waves, one at a time against a still player (the giant faces +z: rot 0)
  const waveCase = (o, px, pz, py = 0) => {
    reset(); const p = spawnP(px, pz); p.location.y = py; const m = new Entity(type, 0, 0, 5000); m.rot = { x: 0, y: 0 };
    tick(1); const b = TITAN_TEST.brains.get(m.id); b.yaw = 0; b.state = "enter"; b.until = system.currentTick + 999;   // (frozen: only the wave acts)
    const h0 = p.hp; TITAN_TEST.wave(m, b, o);
    for (let i = 0; i < 30; i++) { p.location.y = py; tick(1); }
    log.length = 0; return h0 - p.hp;
  };
  ok(waveCase({ shape: "arc", half: 50, range: 15, raw: 14 }, 0, 10) > 0, `${type}: a crescent cuts a player standing in its way`);
  ok(waveCase({ shape: "arc", half: 50, range: 15, raw: 14 }, 9, 2) === 0, `${type}: ... not one wide of its arc`);
  ok(waveCase({ shape: "low", half: 50, range: 15, raw: 14 }, 0, 9, 1.2) === 0, `${type}: a low wave is jumped`);
  ok(waveCase({ shape: "low", half: 50, range: 15, raw: 14 }, 0, 9, 0) > 0, `${type}: ... and cuts one standing`);
  ok(waveCase({ shape: "line", range: 20, raw: 14 }, 0, 12) > 0 && waveCase({ shape: "line", range: 20, raw: 14 }, 1.8, 12) === 0, `${type}: an upright blade misses a step aside`);
  ok(waveCase({ shape: "ring", range: 10, raw: 14 }, -6, -3) > 0, `${type}: a ring cuts all round`);

  // 2. the charged cut: a player drinking at 8 blocks is caught (heavy damage, the close camera, the title)
  const charged = (escape) => {
    reset(); const p = spawnP(0, 8, 100); const m = new Entity(type, 0, 0, 5000); m.rot = { x: 0, y: 0 };
    for (let i = 0; i < 75; i++) { p.location = { x: 0, y: 0, z: m.location.z + 8 }; tick(1); } log.length = 0;
    let seen = [], minHp = p.hp, title = false, cam = 0, startAt = -1;
    world.afterEvents.itemStartUse.fire({ source: p, itemStack: { typeId: "minecraft:potion" } });
    for (let i = 0; i < 90; i++) {
      if (startAt < 0) p.location = { x: m.location.x, y: 0, z: m.location.z + 8 };
      if (escape && startAt >= 0 && i - startAt === 12) p.location = { x: m.location.x + 7, y: 0, z: m.location.z + 8 };      // after the lock it runs clear
      tick(1);
      for (const a of anims()) { seen.push(a); if (startAt < 0 && /_a$/.test(a) && (a.startsWith(CK) || a === (king ? "k3_a" : "s2_a"))) startAt = i; }
      for (const l of log) { if (l.startsWith("title") && i - startAt <= 40) title = true; if (l.startsWith("camera")) cam++; if (DBG && /camera|title/.test(l)) console.log("   ", i, l); }
      if (startAt < 0) { p.hp = 100; } log.length = 0; if (startAt < 0 || i - startAt <= 34) minHp = Math.min(minHp, p.hp); if (p.hp < 30) p.hp = 30;
    }
    world.afterEvents.itemStopUse.fire({ source: p });
    return { seen, lost: 100 - minHp, title, cam, startAt };
  };
  let r = charged(false);
  console.log(" ", type, "charged:", r.startAt, "lost", r.lost, "title", r.title, "cam", r.cam, r.seen.slice(0, 6).join(","));
  ok(r.startAt >= 0 && r.startAt < 30, `${type}: drinking in its sight draws the charged cut`);
  ok(r.lost >= 40 && r.title && r.cam >= 3, `${type}: caught in the field: a heavy blow, the title, the close camera`);
  r = charged(true);
  console.log(" ", type, "escaped:", "lost", r.lost);
  ok(r.startAt >= 0 && r.lost < 25 && !r.title, `${type}: leaving the field after it locks escapes the blow`);

  // 3. grabs are rare: against a player who guards all the time, over 60 s
  reset(); { const p = spawnP(0, 5); const m = new Entity(type, 0, 0, 5000); m.rot = { x: 0, y: 180 }; let grabs = 0;
    for (let i = 0; i < 1200; i++) { if (Math.hypot(p.location.x - m.location.x, p.location.z - m.location.z) > 6) p.location = { x: m.location.x, y: 0, z: m.location.z - 4.5 };
      const st = getState(p); st.guarding = true; st.guardStart = 0; tick(1); for (const a of anims()) if (/^(kg|s6|s10|sx)_a$/.test(a)) grabs++; log.length = 0; if (p.hp < 2000) p.hp = 5000; }
    console.log(" ", type, "grabs in 60 s against a turtle:", grabs);
    ok(grabs >= 1 && grabs <= 5, `${type}: grabs are a punishment, not a habit (${grabs})`); }
}
ok(warns.length === 0, "no script warnings" + (warns.length ? ": " + warns.slice(0, 3).join(" | ") : ""));
console.log(fails ? `${fails} FAILED` : "all passed");
