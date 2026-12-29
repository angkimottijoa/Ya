// The duels with those who thrust, one move at a time: standing there hurts, the right answer does not - and each one's own answer works.
// Run in the folder boss2_setup.sh makes: node boss2_pierce.mjs <tools/piercemoves.py>
import fs from "node:fs";
import { tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_11.js"); const E = globalThis.__boss2;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; const warns = []; console.warn = (...a) => warns.push(a.join(" "));
let got = [], parry = false, cur = null; hooks.damage = (t, a, o) => { if (t.typeId !== "minecraft:player") return a; if (parry && !cur.hasTag("bw_red") && !cur.hasTag("bw_green")) { cur.addTag("bw_parried"); return 0; } got.push(a); return 1; };
let key, spec, most = 0; const valid = (e) => all.has(e.id);
function one(id, dist, act, phase = 1, o = {}) {
  for (const e of [...all.values()]) e.remove(); const def = { key, name: "x", color: "", lv: 60, grade: "calamity", lines: {} }, boss = (cur = new Entity("rpg:" + key, 0, 0, 8000)), p = new Entity("minecraft:player", 0, dist, 1000), c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } }; got = []; parry = !!o.parry; boss.health.currentValue = phase === 1 ? 6000 : 4000; boss.nameTag = "who";
  E.tick(c); const b = E.state(boss); b.phase = phase; b.ultSeen = phase < 3 || id !== "U"; b.next = 0; b.yaw = 0; b.q = (o.seq ?? [id]).map((m) => ({ m })); Object.assign(b.vars, o.vars ?? {}); let n0 = null; const ids = []; let low = b.posture, cost = 0, least = b.posture;
  tick(o.ticks ?? 260, (t) => { if (t % 2 === 0) E.tick(c); p.health.currentValue = 1000; const m = b.cur?.id; if (m && ids.at(-1)?.n !== b.cur.n) { ids.push({ m, n: b.cur.n }); if (process.env.DBG) console.log(t, m, b.vars.run, b.phase, JSON.stringify(b.q)); } if (m === id && n0 === null) n0 = t; if (!o.free && n0 !== null && b.mode === "idle" && !b.cur && !b.q.length) b.next = 1e9;
    if (n0 !== null) { act?.(t - n0, p, boss, b); if (o.blow && t - n0 === o.blow) { const at = { ...p.location }, r = (b.yaw + (o.from ?? 0)) * Math.PI / 180; p.location = { x: boss.location.x - Math.sin(r) * 3, y: 0, z: boss.location.z + Math.cos(r) * 3 }; low = b.posture; boss.addTag("bw_h3"); E.hurt(c, { cause: "entityAttack", damagingEntity: p }, 10); boss.removeTag("bw_h3"); cost = low - b.posture; p.location = at; } }
    least = Math.min(least, b.posture);
    if (valid(boss)) { let n = 0; for (const e of all.values()) if (e.typeId.startsWith("bw:")) n++; most = Math.max(most, n); } });
  parry = false; return { least0: least, n: got.length, ids: ids.map((x) => x.m), cost: Math.round(cost * 10) / 10, posture: least, max: b.postureMax, boss, b, p };
}
const go = (t0, x, z, n = 6) => (t, p) => { if (t >= t0 && t < t0 + n) p.location = { x: p.location.x + x / n, y: p.location.y, z: p.location.z + z / n }; };
const jump = (t0) => (t, p) => { const k = t - t0; if (k >= 0 && k <= 12) p.location = { ...p.location, y: Math.max(0, 0.42 * k - 0.034 * k * k) }; };
const both = (...f) => (...a) => f.forEach((x) => x(...a)), W = (id) => spec.moves[id].wu;
const duel = (list) => { for (const [id, d, ph, how, act] of list) { const a = one(id, d, null, ph), b = one(id, d, act, ph); ok(a.n > 0, `${id}: whoever stands still is struck (${a.n})`); ok(b.n === 0, `${id}: ${how} - and it misses (${b.n})`); } };
const WU = Object.assign({}, ...process.argv.slice(2).map((f) => JSON.parse(fs.readFileSync(f, "utf8").match(/^WU = (\{[\s\S]*?\}\})/m)[1]))), SRC = process.argv.slice(2).map((f) => fs.readFileSync(f, "utf8")).join("\n");
const LIST = {
  db_lake: [["STAB1", 4, 1, "step aside", go(9, 3, 0)], ["STAB2", 4, 1, "step aside", go(4, 3, 0)], ["STAB3", 4, 1, "step aside", go(12, 3, 0)], ["SWEEP", 3, 1, "back away", go(8, 0, 6)], ["JET", 8, 1, "step aside", go(16, 3, 0)], ["GEYSER", 7, 2, "keep walking", go(16, 14, 0, 60)], ["LEAP", 8, 1, "out from under it", go(14, 5, 0)], ["RUDE", 4, 1, "step aside", go(4, 3.4, 0)]],
  elf_queen: [["SHOT1", 9, 1, "step aside", go(10, 2.4, 0)], ["SHOT2", 9, 1, "step aside", go(5, 2.4, 0)], ["FAN", 9, 1, "between two of them", go(12, 1.35, 0)], ["WHIP", 3, 1, "back away", go(6, 0, 5)], ["ROOT", 8, 2, "keep walking", go(14, 11, 0, 50)], ["DRAW", 9, 1, "step aside late", go(34, 3, 0)], ["SHOT1", 9, 2, "step aside and keep on", go(10, 6, 0, 24)]],
  db_x_desert_13: [["STAB1", 5, 1, "step aside", go(10, 3, 0)], ["STAB2", 5, 1, "step aside", go(5, 3, 0)], ["SWEEP", 4, 1, "back away", go(9, 0, 6)], ["TRIPLE", 5, 2, "keep going round", (t, p, boss) => { if (t < 10 || t > 36) return; const o = boss.location, x = p.location.x - o.x, z = p.location.z - o.z, a = 0.058, c = Math.cos(a), s = Math.sin(a); p.location = { x: o.x + x * c - z * s, y: 0, z: o.z + x * s + z * c }; }], ["CHARGE", 9, 1, "step aside", go(16, 3.6, 0)], ["STOMP", 3.6, 1, "back away", go(8, 0, 6)], ["RANK", 7, 1, "back off from the rank", go(18, 0, 6)], ["FIST", 8, 1, "step aside", go(10, 3, 0)], ["SCATTER", 5, 1, "run before he is whole", go(56, 0, 8, 10)]],
};
for (const k of Object.keys(LIST)) {
  key = k; spec = B2.b2Specs().get(k); console.log("--", k); most = 0; duel(LIST[k]);
  const wu = WU[k], clips = SRC.slice(SRC.indexOf(`"${k}": {"idle"`)).split("\n")[0]; for (const [id, m] of Object.entries(spec.moves)) { if (!clips.includes(`"${m.anim}"`)) ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
  for (const a of [...Object.values(spec.phaseAnim), spec.downAnim]) if (!clips.includes(`"${a}"`)) ok(false, `no clip ${a}`);
  for (const list of Object.values(spec.combos)) for (const s of list) for (const x of s.seq.list ?? s.seq) if (!spec.moves[x.m ?? x]) ok(false, "no move " + (x.m ?? x)); for (const [n, r] of Object.entries(spec.reactions)) for (const ph of [1, 2, 3]) for (const x of typeof r.seq === "function" ? r.seq({}, { phase: ph, vars: {} }) : r.seq) if (!spec.moves[x]) ok(false, `${n}: no move ${x}`);
  
  const walkTo = (p, q, v = 0.27) => { const dx = q.x - p.location.x, dz = q.z - p.location.z, d = Math.hypot(dx, dz), m = Math.min(d, v); if (d > 0.03) p.location = { x: p.location.x + dx / d * m, y: 0, z: p.location.z + dz / d * m }; };
  /** to the empty place of the last wall that is on its way */
  const gapOf = (g, p) => { const a = (p.location.x - g.at.x) * g.d.x + (p.location.z - g.at.z) * g.d.z; return { x: g.at.x + g.d.x * a, z: g.at.z + g.d.z * a }; };
  const through = (t, p, b, wait, v) => { for (const q of b.vars.gaps ?? []) q.t0 ??= t; const g = (b.vars.gaps ?? []).find((q) => { return (p.location.x - q.at.x) * q.d.x + (p.location.z - q.at.z) * q.d.z > v * Math.max(0, t - q.t0 - wait) - 1.4; }); if (g) walkTo(p, gapOf(g, p)); };
  const c0 = () => one(k === "elf_queen" ? "SHOT1" : "STAB1", 3, null, 1, { blow: 3 }).cost;
  if (k === "db_lake") {
    const sit = (t, p) => { p.isSneaking = t > 22 && t < 40; }, a = one("BOW", 4, sit), r = one("BOW", 4, null, 1, { blow: 24 }), n = one("BOW", 6, null); ok(a.ids.join(" ") === "BOW SPILL" && a.n === 0 && a.max - a.least0 >= 45, `bowed to, he bows: ${a.ids.join(" ")}, posture ${a.least0}/${a.max}`); ok(r.ids.join(" ") === "BOW RUDE" && r.n > 0, `struck at his bow: ${r.ids.join(" ")} (${r.n})`); ok(n.ids.join(" ") === "BOW JET" && n.n > 0, `not answered: ${n.ids.join(" ")} (${n.n})`);
    const p1 = c0(), p2 = one("STAB1", 3, null, 2, { blow: 3 }).cost, sp = one("SPILL", 3, null, 2, { blow: 20 }).cost; ok(p2 < 0.8 * p1 && sp >= 2 * p1, `a blow: ${p1}, on the water ${p2}, spilled ${sp}`);
    for (let i = 0; i < 5; i++) { const u = one("U", 7, null, 3, { ticks: 330 }), v = one("U", 7, (t, p, boss, b) => b.cur?.id === "U" && through(t, p, b, 18, 24 / 26), 3, { ticks: 330 }); ok(u.n >= 3, `U: standing there, ${u.n}`); ok(v.n === 0 && v.ids.includes("REEL"), `U: through the gaps, ${v.n}`); }
  }
  if (k === "elf_queen") {
    const a = one("DRAW", 6, null, 1, { blow: 20 }), e = one("DRAW", 6, null, 1, { blow: 3 }); ok(a.ids.join(" ") === "DRAW SNAP" && a.n === 0 && a.max - a.least0 >= 45, `struck while she draws: ${a.ids.join(" ")}, posture ${a.least0}/${a.max}`); ok(e.ids.join(" ") === "DRAW" && e.n > 0, "too early does nothing"); const w = one("SNAP", 3, null, 1, { blow: 20 }).cost, z = c0(); ok(w >= 2 * z, `a blow while the bow is broken ${w} for ${z}`);
    const walk = (t, p) => { if (t > 20 && t < 150) { const a = t * 0.05; p.location = { x: p.location.x + 0.22 * Math.cos(a), y: 0, z: p.location.z + 0.22 * Math.sin(a) }; } }; let sum = 0; for (let i = 0; i < 6; i++) { const u = one("U", 8, null, 3, { ticks: 320 }), v = one("U", 8, walk, 3, { ticks: 320, blow: 20 + 112 }); ok(u.n >= 4, `U: standing there, ${u.n}`); sum += v.n; ok(v.ids.includes("SNAP"), `U: walking, and the bow broken at the last: ${v.n}, ${v.ids.join(" ")}`); } ok(sum <= 11, `U: walking, struck ${sum} times in six`);
  }
  if (k === "db_x_desert_13") {
    const a = one("RANK", 9, null, 1, { seq: ["RANK", "CHARGE"] }), n = one("CHARGE", 9, null); ok(a.ids.join(" ") === "RANK CHARGE TRIP" && a.n === 0 && a.max - a.least0 >= 40, `through his own rank: ${a.ids.join(" ")}, posture ${a.least0}/${a.max}, struck ${a.n}`); ok(n.ids.join(" ") === "CHARGE" && n.n > 0, "with nothing between, he runs you down"); const two = one("RANK", 7, null, 2); ok(two.n >= 2, `two ranks, standing between: ${two.n}`); const w = one("TRIP", 3, null, 1, { blow: 20 }).cost, z = c0(); ok(w >= 2 * z, `a blow while he is down ${w} for ${z}`);
    const hb = one("SCATTER", 5, null, 1, { blow: 26 }), he = one("SCATTER", 5, null, 1, { blow: 8 }), fi = one("FIST", 9, null); ok(hb.ids.join(" ") === "SCATTER REEL" && hb.n === 0 && hb.max - hb.least0 >= 25, `his heart struck: ${hb.ids.join(" ")}, posture ${hb.least0}/${hb.max}, struck ${hb.n}`); ok(he.ids.join(" ") === "SCATTER" && he.n > 0, "too early does nothing"); ok(fi.n === 2, `the fist, out and home: ${fi.n}`);
    let hits = 0; for (let i = 0; i < 6; i++) { const u = one("U", 9, null, 3, { ticks: 330 }), v = one("U", 9, (t, p, boss, b) => { if (b.cur?.id !== "U") return; if (t > 122) { walkTo(p, { x: p.location.x + (p.location.x - boss.location.x), z: p.location.z + (p.location.z - boss.location.z) }); return; } through(t, p, b, 12, 0.55); }, 3, { ticks: 330 }); ok(u.n >= 3, `U: standing there, ${u.n}`); hits += v.n; ok(v.ids.includes("REEL"), `U: in the empty places, ${v.n}`); } ok(hits <= 2, `U: in the empty places, struck ${hits} times in six`);
  }
  ok(most <= 14, `at most ${most} effects at once`);
}
ok(!warns.length, "no script errors " + [...new Set(warns)].slice(0, 4).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
