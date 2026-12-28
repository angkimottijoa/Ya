// The duel with the coffin and the mountain king, one move at a time: standing there hurts, the right answer does not. Run in the folder boss2_setup.sh makes: node boss2_colossi.mjs <tools/colossimoves.py>
import fs from "node:fs";
import { tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_07.js"); const E = globalThis.__boss2;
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
const until = (f) => (t, p) => { const at = f(t); if (at) p.location = { x: at[0], y: 0, z: at[1] }; };
const near = (q, at, r) => q.filter((e) => Math.hypot(e.location.x - at[0], e.location.z - at[1]) < r).length;
for (const [k, list] of [
  ["db_crystal_tomb", () => [["S1", 3.5, 1, "back away", go(W("S1") - 5, 0, 5)], ["S2", 3.5, 1, "back away", go(W("S2") - 5, 0, 5)], ["SPIN", 3, 1, "back away", go(5, 0, 5)], ["SLAM", 4, 1, "step aside", go(W("SLAM") - 4, 3.6, 0)], ["SLAM2", 4, 1, "step aside, late", go(W("SLAM2") - 3, 4.4, 0, 5)], ["PUSH", 3, 1, "back away", go(5, 0, 4)], ["PRESS", 4, 2, "back away", go(W("PRESS") - 6, 0, 4.5)], ["TOMB", 6, 1, "stay out of reach", null],
    ["RAISE", 8, 1, "off the first as it comes up, back onto it once it has broken", both(go(13, 0, 6, 8), go(W("RAISE") + 21, 0, -6, 5))]]],
  ["db_giant_valley", () => [["S1", 3.5, 1, "back away", go(W("S1") - 5, 0, 5)], ["S2", 3.5, 1, "back away", go(W("S2") - 5, 0, 5)], ["B1", 4, 2, "back away", go(W("B1") - 5, 0, 7)], ["B2", 4, 2, "back away", go(W("B2") - 5, 0, 7)], ["SPIN", 3, 1, "back away", go(8, 0, 5)], ["SLAM", 4, 1, "step aside", go(W("SLAM") - 4, 3.8, 0)], ["SLAM2", 4, 1, "step aside, late", go(W("SLAM2") - 3, 4.6, 0, 5)], ["CLAP", 4, 1, "back away", go(W("CLAP") - 4, 0, 6)], ["THROW", 12, 1, "step aside once it is in the air", go(W("THROW") + 2, 4, 0, 9)], ["LEAP", 11, 1, "back away once he is in the air", go(W("LEAP") - 8, 0, 5.2, 9)], ["AVAL", 10, 2, "run across it", go(W("AVAL") - 2, 4.6, 0, 11)]]],
]) {
  key = k; spec = B2.b2Specs().get(k); console.log("--", k); most = 0; duel(list().filter((x) => x[4]));
  const wu = WU[k], clips = src.slice(src.indexOf(`    "${k}": {"idle"`)).split("\n")[0]; for (const [id, m] of Object.entries(spec.moves)) { if (!clips.includes(`"${m.anim}"`)) ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
  for (const list of Object.values(spec.combos)) for (const s of list) for (const x of s.seq) if (!spec.moves[x.m ?? x]) ok(false, "no move " + (x.m ?? x)); for (const [n, r] of Object.entries(spec.reactions)) for (const x of r.seq) if (!spec.moves[x]) ok(false, `${n}: no move ${x}`);
  const a = one("SLAM", 3, null, 1, W("SLAM") + 14).cost, b = one("SLAM", 3, null, 1, 6).cost; ok(a >= 2 * b, `a heavy blow into the stuck weapon (${a} against ${b})`);
  const u = one("U", 6, null, 3); ok(u.n >= 2, `U: standing there, ${u.n} blows`);
  if (k === "db_crystal_tomb") {
    ok(one("TOMB", 3, null).n > 0, "TOMB: whoever is before the open coffin when it shuts is in it"); ok(one("TOMB", 3, go(20, 0, 4, 12)).n === 0, "TOMB: walked away in time");
    const f = one("TOMB", 3, null, 1, W("TOMB") + 6).cost, g = one("TOMB", 3, null, 1, W("TOMB") + 6, 180).cost; ok(f > 2 * g, `into it while it is open (${f} against ${g})`); const f2 = one("S1", 3, null, 2, 6).cost, g2 = one("S1", 3, null, 2, 6, 180).cost; ok(f2 > 2 * g2, `without its lid: front ${f2}, back ${g2}`);
    // the last sentence: go where one has already broken, then away from it
    let set = []; const v = one("U", 9.5, (t, p, boss) => { const s = globalThis.__boss2.state(boss).vars.sp ?? []; const w = W("U"); if (t < w + 41 || !s[0]) return; const g = s[0].g; if (t < w + 104) { const k = Math.min(1, (t - w - 41) / 14); p.location = { x: k * g.x, y: 0, z: 9.5 + k * (g.z - 9.5) }; } else { const l = Math.hypot(g.x, g.z), k = Math.min(1, (t - w - 104) / 14); p.location = { x: g.x * (1 + k * 3 / l), y: 0, z: g.z * (1 + k * 3 / l) }; } }, 3); console.log("     U, to where the first one broke and then away:", v.n); ok(v.n <= 1, "U: whoever minds the order comes through");
  } else {
    // a rock between: throw, then the slope comes at it
    const cover = (dodge) => { const got0 = one("AVAL", 11, (t, p, boss) => { const v = globalThis.__boss2.state(boss).vars; if (t === 1 && dodge) v.rocks = [{ g: { x: 0, y: 0, z: 9 }, e: null }]; if (t === W("AVAL") + 17 && dodge) left = v.rocks.length; }, 2); return got0.n; }; let left = 1; const n1 = cover(false), n2 = cover(true); ok(n1 > 0 && n2 === 0, `AVAL: struck in the open (${n1}), not behind a rock (${n2})`); later_ok(() => left);
    const f = one("S1", 3, null, 2, 6).cost, g = one("S1", 3, null, 2, 6, 180).cost; ok(g < f, `the mountain on his back: ${g} < ${f}`);
    const v = one("U", 9, both(...[10, 34, 58, 82].map((t, i) => go(W("U") + t - 1, i % 2 ? -5 : 5, 0, 10)), go(W("U") + 107, 0, 7, 11)), 3); console.log("     U, across every slope and away:", v.n); ok(v.n <= 1, "U: running across, then away");
  }
  ok(most <= 14, `at most ${most} effects at once`);
}
function later_ok(f) { ok(f() === 0, "the rock breaks with it"); }
ok(!warns.length, "no script errors " + warns.slice(0, 3).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
