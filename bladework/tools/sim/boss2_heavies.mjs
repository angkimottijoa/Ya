// The duel with the heavy three, one move at a time: standing there hurts, the right answer does not. Run in the folder boss2_setup.sh makes: node boss2_heavies.mjs <tools/heavymoves.py>
import fs from "node:fs";
import { tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_06.js"); const E = globalThis.__boss2;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; const warns = []; console.warn = (...a) => warns.push(a.join(" "));
let got = []; hooks.damage = (t, a, o) => { if (t.typeId !== "minecraft:player") return a; got.push(a); return 1; };
let key, spec, most = 0;
function one(id, dist, act, phase = 1, blow = null, from = 0) {
  for (const e of [...all.values()]) e.remove(); const def = { key, name: "x", color: "", lv: 30, grade: "heroic", lines: {} }, boss = new Entity("rpg:" + key, 0, 0, 8000), p = new Entity("minecraft:player", 0, dist, 1000), c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } }; got = [];
  E.tick(c); const b = E.state(boss); b.phase = phase; b.ultSeen = phase < 3 || id !== "U"; b.next = 0; b.yaw = 0; b.q = [{ m: id }]; let n0 = null, low = b.posture, post = b.posture, held = false;
  tick(230, (t) => { if (t % 2 === 0) E.tick(c); p.health.currentValue = 1000; if (b.cur?.id === id && n0 === null) n0 = t; if (n0 !== null && b.mode === "idle" && !b.cur) { b.q = []; b.next = 1e9; } if (b.vars.hold) held = true;
    if (n0 !== null) { act?.(t - n0, p, boss); if (blow && t - n0 === blow) { const at = { ...p.location }; const r = (b.yaw + from) * Math.PI / 180; p.location = { x: boss.location.x - Math.sin(r) * 3, y: 0, z: boss.location.z + Math.cos(r) * 3 }; post = b.posture; boss.addTag("bw_h3"); E.hurt(c, { cause: "entityAttack", damagingEntity: p }, 10); boss.removeTag("bw_h3"); low = b.posture; p.location = at; } }
    if (valid(boss)) { let n = 0; for (const e of all.values()) if (e.typeId.startsWith("bw:")) n++; most = Math.max(most, n); } });
  return { n: got.length, sum: got.reduce((a, x) => a + x, 0), cost: Math.round((post - low) * 10) / 10, held, move: n0 !== null };
}
const valid = (e) => all.has(e.id);
const go = (t0, x, z, n = 6) => (t, p) => { if (t >= t0 && t < t0 + n) p.location = { x: p.location.x + x / n, y: 0, z: p.location.z + z / n }; };
const jump = (t0) => (t, p) => { const k = t - t0; if (k >= 0 && k <= 12) p.location = { ...p.location, y: Math.max(0, 0.42 * k - 0.034 * k * k) + (k > 0 && k < 11 ? 0.15 : 0) }; };
const both = (...f) => (t, p, b) => f.forEach((x) => x(t, p, b)), W = (id) => spec.moves[id].wu, run = (t, p) => { p.location = { x: p.location.x + 0.24, y: 0, z: p.location.z }; };
const duel = (list) => { for (const [id, d, ph, how, act] of list) { const a = one(id, d, null, ph), b = one(id, d, act, ph); ok(a.move && a.n > 0, `${id}: whoever stands still is struck (${a.n})`); ok(b.n === 0, `${id}: ${how} - and it misses (${b.n})`); } };
const src = fs.readFileSync(process.argv[2], "utf8"), WU = JSON.parse(src.match(/^WU = (\{[\s\S]*?\}\})/m)[1]);
const common = () => [["S1", 3.5, 1, "back away", go(W("S1") - 5, 0, 5)], ["S2", 3.5, 1, "back away", go(W("S2") - 5, 0, 5)], ["SPIN", 3, 1, "back away", go(4, 0, 4.5)], ["SLAM", 4, 1, "step aside", go(W("SLAM") - 4, 3.6, 0)], ["SLAM2", 4, 1, "step aside, late", go(W("SLAM2") - 3, 4.2, 0, 5)]];
for (const [k, list] of [
  ["db_wolf_valley", () => [["GRAB", 4, 1, "step aside", go(W("GRAB") - 2, 4.8, 1)], ["THROW", 12, 1, "step aside once it is in the air", go(W("THROW") + 2, 3.6, 0, 9)], ["LEAP", 11, 1, "back away once he is in the air", go(W("LEAP") - 8, 0, 4.6, 9)]]],
  ["db_old_mine", () => [["PUSH", 3, 1, "back away", go(5, 0, 3)], ["RAM", 7, 1, "step aside", go(W("RAM") - 3, 3.6, 0)], ["CAST", 10, 1, "keep moving", run], ["BREATH", 4, 1, "stay out of its reach", go(8, 0, 6, 16)]]],
  ["db_orc_outpost", () => [["F1", 3, 2, "back away", go(W("F1") - 4, 0, 6)], ["F2", 3, 2, "back away", go(W("F2") - 4, 0, 6)], ["DRUM", 4, 1, "jump", jump(W("DRUM"))], ["LEAP", 11, 1, "back away once he is in the air", go(W("LEAP") - 7, 0, 4.4, 8)], ["RAM", 7, 1, "step aside", go(W("RAM") - 3, 3.4, 0)], ["GRAB", 3.5, 1, "step aside", go(W("GRAB") - 2, 4.6, 1)]]],
]) {
  key = k; spec = B2.b2Specs().get(k); console.log("--", k); most = 0; duel([...common(), ...list()]);
  const wu = WU[k], clips = src.match(new RegExp(`^    "${k}": table\\(.*$`, "m"))[0]; for (const [id, m] of Object.entries(spec.moves)) { if (!wu[m.anim] && !clips.includes(`"${m.anim}"`) && m.anim !== "glide") ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
  for (const list of Object.values(spec.combos)) for (const s of list) for (const x of s.seq) if (!spec.moves[x.m ?? x]) ok(false, "no move " + (x.m ?? x)); for (const [n, r] of Object.entries(spec.reactions)) for (const x of r.seq) if (!spec.moves[x]) ok(false, `${n}: no move ${x}`);
  const a = one("SLAM", 3, null, 1, W("SLAM") + 14).cost, b = one("SLAM", 3, null, 1, 6).cost; ok(a >= 2 * b, `a heavy blow into the stuck weapon (${a} against ${b})`);
  const u = one("U", 6, null, 3); ok(u.n >= 4, `U: standing there, ${u.n} blows`);
  if (k === "db_wolf_valley") { ok(one("GRAB", 3, null).held, "GRAB: it holds"); const f = one("S1", 3, null, 1, 6).cost, g = one("S1", 3, null, 1, 6, 180).cost, f2 = one("S1", 3, null, 2, 6).cost, g2 = one("S1", 3, null, 2, 6, 180).cost; ok(g < f && g2 > f2 * 2, `his back: guarded while the hill is on it (${g} < ${f}), bare after (${g2} > ${f2})`); const v = one("U", 6, both(...[12, 30, 48].map((t, i) => go(W("U") + t - 5, 0, i ? 0.1 : 11, 6)), go(W("U") + 90, 7.2, 0, 14)), 3); ok(v.n === 0, `U: out of the cracks, then out from under the hill (${v.n})`); }
  if (k === "db_old_mine") { const s = W("BREATH"), f = one("BREATH", 3, null, 1, s + 4).cost, g = one("BREATH", 3, null, 1, s + 4, 180).cost; ok(f > 2 * g, `the heart, while the doors are open (${f} against ${g})`); const v = one("U", 9, (t, p) => { if (t > W("U")) p.location = { x: p.location.x + 0.13, y: 0, z: p.location.z + 0.13 }; }, 3); console.log("     U, walking away:", v.n); ok(v.n <= 1, "U: whoever keeps walking comes through"); }
  if (k === "db_orc_outpost") { ok(one("GRAB", 3, null).held, "GRAB: it holds"); const f = one("DRUM", 3, null, 1, 8).cost, g = one("S1", 3, null, 1, 6).cost; ok(f >= 3 * g, `arms over his shoulders, chest open (${f} against ${g})`); const v = one("U", 5, both(...[0, 1, 2, 3].map((i) => jump(W("U") + 8 + 14 * i - (i > 1 ? 1 : 1))), go(W("U") + 72, 0, 6.4, 8)), 3); ok(v.n === 0, `U: four jumps and away (${v.n})`); }
  ok(most <= 14, `at most ${most} effects at once`);
}
ok(!warns.length, "no script errors " + warns.slice(0, 3).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
