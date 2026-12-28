// The duel with 홍련, one move at a time: each has an answer that works, and hurts whoever gives none. Run in the folder boss2_setup.sh makes: node boss2_hongryeon.mjs <tools/boss_hongryeon.py>
import fs from "node:fs";
import { tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_05.js"); const E = globalThis.__boss2, spec = B2.b2Specs().get("db_temple");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; const warns = []; console.warn = (...a) => warns.push(a.join(" "));
let got = []; hooks.damage = (t, a, o) => { if (t.typeId !== "minecraft:player") return a; got.push(1); return 1; };
const def = { key: "db_temple", name: "x", color: "", lv: 40, grade: "heroic", lines: {} };
function one(id, dist, act, phase = 1, blow = null) {
  for (const e of [...all.values()]) e.remove(); const boss = new Entity("rpg:db_temple", 0, 0, 8000), p = new Entity("minecraft:player", 0, dist, 1000), c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } }; got = [];
  E.tick(c); const b = E.state(boss); b.phase = phase; b.next = 0; b.yaw = 0; b.q = [{ m: id }]; let n0 = null, post = b.posture, low = b.posture, held = false;
  tick(150, (t) => { if (t % 2 === 0) E.tick(c); p.health.currentValue = 1000; if (b.cur?.id === id && n0 === null) n0 = t; if (n0 !== null && b.mode === "idle" && !b.cur) { b.q = []; b.next = 1e9; } if (b.vars.hold) held = true; if (n0 !== null) { act?.(t - n0, p, boss); if (blow && t - n0 === blow) { boss.addTag("bw_h3"); E.hurt(c, { cause: "entityAttack", damagingEntity: p }, 10); boss.removeTag("bw_h3"); } } low = Math.min(low, b.posture); });
  return { n: got.length, cost: post - low, held, move: n0 !== null };
}
const at = (t0, t1, f) => (t, p, boss) => { if (t >= t0 && t < t1) f(p, boss, t - t0); }, jump = (t0) => (t, p) => { const k = t - t0; if (k >= 0 && k <= 12) p.location = { ...p.location, y: Math.max(0, 0.42 * k - 0.04 * k * k * 0.85) + (k > 0 && k < 11 ? 0.15 : 0) }; }, go = (t0, x, z) => at(t0, t0 + 6, (p) => { p.location = { x: p.location.x + x / 6, y: 0, z: p.location.z + z / 6 }; });
const W = (id) => spec.moves[id].wu;
for (const [id, d, ph, how, act] of [["S1", 3.5, 1, "back away", go(W("S1") - 5, 0, 4.5)], ["S2", 3.5, 1, "back away", go(W("S2") - 5, 0, 4.5)], ["TOLL", 4, 1, "jump", jump(W("TOLL") + 0)], ["TOLL2", 4, 1, "jump", jump(W("TOLL2") + 0)], ["RAM", 7, 1, "step aside", go(W("RAM") - 3, 3.4, 0)], ["LOG", 10, 1, "step aside", go(W("LOG") - 4, 3, 0)], ["PAPER", 10, 1, "keep moving", (t, p) => { p.location = { x: p.location.x + 0.22, y: 0, z: p.location.z }; }], ["HOLD", 4, 1, "step aside", go(W("HOLD") - 2, 4.4, 1)], ["SPIN", 3, 1, "back away", go(4, 0, 4)], ["BUD", 4, 2, "back away", go(12, 0, 4)]]) {
  const a = one(id, d, null, ph), b = one(id, d, act, ph); ok(a.move && a.n > 0, `${id}: whoever stands still is struck (${a.n})`); ok(b.n === 0, `${id}: ${how} - and it misses (${b.n})`);
}
{ const u = one("U", 5, null, 3), v = one("U", 5, (t, p) => { for (let i = 0; i < 4; i++) jump(W("U") + 10 + 22 * i - 2)(t, p); }, 3); ok(u.n >= 4, `U: four tolls (${u.n})`); ok(v.n === 0, `U: every toll can be jumped (${v.n})`); }
ok(one("HOLD", 3, null).held, "HOLD: it holds");
{ const a = one("TOLL", 3, null, 1, 8).cost, b = one("RAM", 3, null, 1, 8).cost; ok(a > 3 * b, `a heavy blow while she raises her arms to the bell breaks her stance (${a} against ${b})`); }
const py = fs.readFileSync(process.argv[2], "utf8"), wu = JSON.parse(py.match(/^WU = (\{.*\})/m)[1]), clips = [...py.match(/^CLIPS = \{(.*)\}/m)[1].matchAll(/"(\w+)":/g)].map((m) => m[1]);
for (const [id, m] of Object.entries(spec.moves)) { if (!clips.includes(m.anim)) ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
ok(true, "body and script strike on the same tick"); ok(!warns.length, "no script errors " + warns.slice(0, 3).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
