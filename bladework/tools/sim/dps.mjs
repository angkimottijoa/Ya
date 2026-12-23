// Damage of an Arcania weapon over a fight, in units of its attack power. node dps.mjs <item> <distance> [swallow]
// (a folder with ./scripts = BP/scripts and the stand-in, like p0_bridge.mjs). "swallow": the foe can be hurt once in ten ticks, as in the game.
// combo: attacks alone for 30 s; each art: what one of it does, how long it holds the wielder, and the same 30 s with it used whenever the gauge is full.
import { world, system, Entity, Player, ItemStack, tick as tick_, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"]; const bad = new Set(); console.warn = (...a) => bad.add(a.join(" ").slice(0, 160));
let sd = 7; Math.random = () => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; };
if (process.argv[4] === "swallow") { const real = Entity.prototype.applyDamage; Entity.prototype.applyDamage = function (a, o) { const t = system.currentTick, h = this.hurtAt; if (h && t - h.t < 10) { if (a <= h.a) return false; const d = a - h.a; h.a = a; return real.call(this, d, o); } this.hurtAt = { t, a }; return real.call(this, a, o); }; }
await import("./scripts/main.js"); const { getState } = await import("./scripts/state.js"); const { classify } = await import("./scripts/weapons.js"); const { CLASSES } = await import("./scripts/moves.js");
world.scoreboard.addObjective("bw_rpg_pow"); dimension.spawnParticle = () => {}; dimension.getBlock = q => ({ isAir: q.y >= 0, isLiquid: false, typeId: "x", location: q });
const id = process.argv[2], D = +(process.argv[3] ?? 2.5), p = new Player(0, 0); p.inputPermissions = { setPermissionCategory() {} };
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick_(3); const st = getState(p); st.mode = st.mode || 1;
p.held = new ItemStack(id, 1); tick_(3); const w = classify(p), cls = CLASSES[w.cls], ATK = w.dmg / (w.k ?? 1);
const swing = () => world.afterEvents.playerSwingStart.fire({ player: p, swingSource: "attack" });
let foes = []; const hold = () => { if (p.location.y < 0) p.location.y = 0; foes.forEach((e, i) => { const a = [0, .5, -.5][i], r = D + (i ? .4 : 0); e.location = { x: p.location.x + Math.sin(a) * r, y: 0, z: p.location.z + Math.cos(a) * r }; }); };
const total = () => foes.reduce((a, e) => a + 1e8 - e.hp, 0) / ATK;
const set = n => { foes.forEach(e => e.kill()); tick_(320); foes = Array.from({ length: n }, () => { const e = new Entity("rpg:db_meadow", p.location.x, p.location.z + 3, 1e8); e.addTag("rpg_b2"); return e; }); st.busyUntil = st.hitLockUntil = st.iframeUntil = st.descentUntil = 0; st.gauge = 0; st.combo = 0; st.cur = null; p.isSneaking = p.isJumping = false; };
const HOW = {
  skill: k => { if (k === 0) p.isSneaking = true; if (k === 2) swing(); if (k === 4) p.isSneaking = false; },
  art: k => { p.isSneaking = k < 2 || k === 4; },
  fall: k => { if (k === 0) p.isSneaking = true; if (k === 1) { world.afterEvents.playerButtonInput.fire({ player: p, button: "Jump", newButtonState: "Pressed" }); p.isJumping = true; } if (k === 3) p.isJumping = p.isSneaking = false; } };
const run = (T, n, how) => { set(n); let k = -1, casts = 0, full = 0;
  for (let t = 0; t < T; t++) { hold(); const g0 = st.gauge, ready = st.gauge >= (cls.cost ?? 100); if (ready && !full) full = t;
    if (how && k < 0 && ready && system.currentTick >= Math.max(st.busyUntil, st.descentUntil ?? 0)) k = 0;
    if (k >= 0) { how(k); if (++k > 6) k = -1; } else if (t % 3 === 0 && !(how && ready && system.currentTick >= (st.descentUntil ?? 0))) swing();
    tick_(1); if (st.gauge < g0 - 50) casts++; }
  return { dps: +(total() / (T / 20)).toFixed(3), casts, full }; };
const once = (n, how) => { set(n); st.gauge = 9999; let free = 0; for (let t = 0; t < 330; t++) { hold(); how(t <= 6 ? t : 7); tick_(1); if (!free && t > 8 && system.currentTick >= st.busyUntil) free = t; } return [+total().toFixed(2), free]; };
const out = { id: id.replace("rpg:", ""), cls: w.cls, d: D, one: run(600, 1), three: run(600, 3) };
for (const h of ["skill", "art", "fall"]) { if (h === "art" && !cls.art || h === "fall" && !cls.descent) continue; const a = once(1, HOW[h]), b = once(3, HOW[h]); out[h] = { one: a[0], three: b[0], lock: a[1], rot: run(600, 1, HOW[h]) }; }
out.err = [...bad].slice(0, 3); console.log(JSON.stringify(out)); process.exit(0);
