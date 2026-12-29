// The duels with the giant and the crab, one move at a time: standing there hurts, the right answer does not - and each one's own answer works.
// Run in the folder boss2_setup.sh makes: node boss2_bulwarks.mjs <tools/bulwarkmoves.py>
import fs from "node:fs";
import { system, tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_14.js"); const E = globalThis.__boss2;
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
  db_spare_bronze: [["PUNCH1", 6, 1, "step aside", go(10, 4, 0)], ["PUNCH2", 6, 1, "step aside", go(6, 4, 0)], ["HAMMER", 4, 1, "back away", go(12, 0, 7)], ["TURN", 4, 1, "back away", go(8, 0, 6)], ["STEAM", 7, 1, "round the side of it", go(12, 6, -3, 9)], ["GEAR", 8, 1, "step aside, and stay aside", go(14, 3, 0)], ["LEAP", 8, 1, "out from under it", go(16, 7, 0, 9)]],
  db_spare_crab: [["SNAP1", 4, 1, "back away", go(7, 0, 6)], ["SNAP2", 4, 1, "back away", go(4, 0, 6)], ["CRUSH", 5, 1, "step aside", go(12, 6, 0)], ["RUSH", 8, 1, "step aside", go(14, 5, 0)], ["SPIN", 4, 1, "back away", go(7, 0, 6)], ["FOAM", 8, 1, "keep walking", go(14, 9, 0, 34)], ["REAR", 5, 1, "back away", go(12, 0, 6, 20)], ["SWING", 6, 2, "close in", go(8, 0, -3)], ["CAST", 8, 2, "step aside", go(12, 4, 0)]],
};
for (const k of Object.keys(LIST)) {
  key = k; spec = B2.b2Specs().get(k); console.log("--", k); most = 0; duel(LIST[k]);
  const wu = WU[k], clips = SRC.slice(SRC.indexOf(`${{ db_spare_bronze: "B_", db_spare_crab: "C_" }[k]}: {"idle"`)).split("}")[0]; for (const [id, m] of Object.entries(spec.moves)) { if (!clips.includes(`"${m.anim}"`)) ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
  for (const a of [...Object.values(spec.phaseAnim), spec.downAnim]) if (!clips.includes(`"${a}"`)) ok(false, `no clip ${a}`);
  for (const list of Object.values(spec.combos)) for (const s of list) for (const x of s.seq.list ?? s.seq) if (!spec.moves[x.m ?? x]) ok(false, "no move " + (x.m ?? x)); for (const [n, r] of Object.entries(spec.reactions)) for (const ph of [1, 2, 3]) for (const x of typeof r.seq === "function" ? r.seq({}, { phase: ph, vars: {} }) : r.seq) if (!spec.moves[x]) ok(false, `${n}: no move ${x}`);
  
  const walkTo = (p, q, v = 0.27) => { const dx = q.x - p.location.x, dz = q.z - p.location.z, d = Math.hypot(dx, dz), m = Math.min(d, v); if (d > 0.03) p.location = { x: p.location.x + dx / d * m, y: 0, z: p.location.z + dz / d * m }; };
  /** to the empty place of the last wall that is on its way */
  const gapOf = (g, p) => { const a = (p.location.x - g.at.x) * g.d.x + (p.location.z - g.at.z) * g.d.z; return { x: g.at.x + g.d.x * a, z: g.at.z + g.d.z * a }; };
  const through = (t, p, b, wait, v) => { for (const q of b.vars.gaps ?? []) q.t0 ??= t; const g = (b.vars.gaps ?? []).find((q) => { return (p.location.x - q.at.x) * q.d.x + (p.location.z - q.at.z) * q.d.z > v * Math.max(0, t - q.t0 - wait) - 1.4; }); if (g) walkTo(p, gapOf(g, p)); };
  const T = () => system.currentTick, first = { db_spare_bronze: "TURN", db_spare_crab: "SPIN" }[k], c0 = () => one(first, 3, null, 1, { blow: 3 }).cost, hitAt = (c, p, h) => { if (h) c.addTag("bw_h3"); const m = E.hurt({ boss: c, target: p, def: { key: k, lines: {}, grade: "calamity" }, dim: c.dimension, st: { next: 0 } }, { cause: "entityAttack", damagingEntity: p }, 10); if (h) c.removeTag("bw_h3"); return m; };
  const back = (p, boss, b, r) => { const y = b.yaw * Math.PI / 180; p.location = { x: boss.location.x + Math.sin(y) * r, y: 0, z: boss.location.z - Math.cos(y) * r }; };
  if (k === "db_spare_bronze") {
    const cut = (n, h, behind = true) => (t, p, boss, b) => { if (b.cur?.id !== "WIND") return; if (behind) back(p, boss, b, 3); const j = (t - 20) / 14; if (Number.isInteger(j) && j >= 0 && j < n) hitAt(boss, p, h); };
    const a = one("WIND", 5, cut(3, false)), h = one("WIND", 5, cut(2, true)), two = one("WIND", 5, cut(2, false)), f = one("WIND", 5, cut(5, true, false)), n = one("WIND", 5, null);
    ok(a.ids.join(" ") === "WIND SPRUNG" && a.max - a.least0 >= 45, `three at the key: ${a.ids.join(" ")}, posture ${a.least0}/${a.max}`); ok(h.ids.join(" ") === "WIND SPRUNG", `or two heavy: ${h.ids.join(" ")}`); ok(!two.ids.includes("SPRUNG"), "two light are not enough"); ok(!f.ids.includes("SPRUNG"), `not from the front: ${f.ids.join(" ")}`); ok(n.ids.length === 6 && n.n > 2, `left alone: ${n.ids.join(" ")} (${n.n})`);
    const w = one("SPRUNG", 3, null, 1, { blow: 20 }).cost, q = c0(); ok(w >= 2 * q, `a blow while he is down ${w} for ${q}`);
    let sum = 0; for (let i = 0; i < 8; i++) { const u = one("U", 7, null, 3, { ticks: 380 }), v = one("U", 7, (t, p, boss, b) => { for (const l of b.vars.lanes ?? []) { const age = T() - l.t; if (age < 5 || age > 24) continue; const dx = p.location.x - l.o.x, dz = p.location.z - l.o.z, s = dx * -l.d.z + dz * l.d.x, g = Math.sign(s || (Math.hypot(p.location.x, p.location.z) > 14 ? -1 : 1)); if (Math.abs(s) < 2.4) p.location = { x: p.location.x - l.d.z * g * 0.24, y: 0, z: p.location.z + l.d.x * g * 0.24 }; } }, 3, { ticks: 380 }); ok(u.n >= 5, `U: standing there, ${u.n}`); sum += v.n; ok(v.ids.includes("REEL"), `U: out of each lane, ${v.n}`); } ok(sum <= 3, `U: out of each lane, struck ${sum} times in eight`);
  }
  if (k === "db_spare_crab") {
    const cut = (n, h) => (t, p, boss, b) => { if (b.cur?.id !== "REAR") return; const j = (t - 8) / 9; if (Number.isInteger(j) && j >= 0 && j < n) hitAt(boss, p, h); };
    const a = one("REAR", 4, cut(3, false)), h = one("REAR", 4, cut(1, true)), two = one("REAR", 4, cut(2, false));
    ok(a.ids.join(" ") === "REAR OVER" && a.n === 0 && a.max - a.least0 >= 45, `three at the belly: ${a.ids.join(" ")}, posture ${a.least0}/${a.max}`); ok(h.ids.join(" ") === "REAR OVER" && h.n === 0, "or one heavy"); ok(two.ids.join(" ") === "REAR" && two.n > 0, `two are not enough (${two.n})`);
    const w = one("OVER", 3, null, 1, { blow: 20 }).cost, q = c0(); ok(w >= 2 * q, `a blow while it lies there ${w} for ${q}`);
    const pull = one("CAST", 9, null, 2); console.log("     the anchor leaves you at", Math.hypot(pull.p.location.x - pull.boss.location.x, pull.p.location.z - pull.boss.location.z).toFixed(1));
    let slow = 0; one("FOAM", 8, (t, p) => { if (p.effects?.size ?? p.effects?.length) slow++; }); console.log("     slowed for", slow);
    let sum = 0; for (let i = 0; i < 8; i++) { const u = one("U", 7, null, 3, { ticks: 380 }), v = one("U", 7, (t, p, boss, b) => { const w = b.vars.well; if (w && T() - w.t > 4 && T() - w.t < 44 && b.cur?.id === "U") { const dx = p.location.x - w.g.x, dz = p.location.z - w.g.z || 0.01, d = Math.hypot(dx, dz); if (d < 7.6) p.location = { x: p.location.x + dx / d * 0.26, y: 0, z: p.location.z + dz / d * 0.26 }; return; } const near = (b.vars.nips ?? []).filter((q) => T() - q.t > 3 && T() - q.t < 16); if (!near.length) return; const far = (x, z) => Math.min(...near.map((q) => Math.hypot(x - q.g.x, z - q.g.z))); if (far(p.location.x, p.location.z) > 2.9) return; let best = null; for (let j = 0; j < 16; j++) { const a = j * Math.PI / 8, d = far(p.location.x + 2.6 * Math.sin(a), p.location.z + 2.6 * Math.cos(a)); if (!best || d > best.d + 0.01) best = { d, a }; } p.location = { x: p.location.x + 0.26 * Math.sin(best.a), y: 0, z: p.location.z + 0.26 * Math.cos(best.a) }; }, 3, { ticks: 380 }); ok(u.n >= 5, `U: standing there, ${u.n}`); sum += v.n; ok(v.ids.includes("REEL"), `U: away from what swells, ${v.n}`); } ok(sum <= 5, `U: away from what swells, struck ${sum} times in eight`);
  }
  ok(most <= 14, `at most ${most} effects at once`);
}
ok(!warns.length, "no script errors " + [...new Set(warns)].slice(0, 4).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
