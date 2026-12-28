// The duels with the four out of doors, one move at a time: standing there hurts, the right answer does not - and each one's own answer works.
// Run in the folder boss2_setup.sh makes: node boss2_warlords.mjs <tools/warlordmoves.py> <tools/taowumoves.py>
import fs from "node:fs";
import { tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"); await import("./scripts/boss2_defs_08.js"); const E = globalThis.__boss2;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; const warns = []; console.warn = (...a) => warns.push(a.join(" "));
let got = [], parry = false, cur = null; hooks.damage = (t, a, o) => { if (t.typeId !== "minecraft:player") return a; if (parry && !cur.hasTag("bw_red") && !cur.hasTag("bw_green")) { cur.addTag("bw_parried"); return 0; } got.push(a); return 1; };
let key, spec, most = 0; const valid = (e) => all.has(e.id);
function one(id, dist, act, phase = 1, o = {}) {
  for (const e of [...all.values()]) e.remove(); const def = { key, name: "x", color: "", lv: 60, grade: "calamity", lines: {} }, boss = (cur = new Entity("rpg:" + key, 0, 0, 8000)), p = new Entity("minecraft:player", 0, dist, 1000), c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } }; got = []; parry = !!o.parry; boss.health.currentValue = 4000;
  E.tick(c); const b = E.state(boss); b.phase = phase; b.ultSeen = phase < 3 || id !== "U"; b.next = 0; b.yaw = 0; b.q = (o.seq ?? [id]).map((m) => ({ m })); Object.assign(b.vars, o.vars ?? {}); let n0 = null; const ids = []; let low = b.posture, cost = 0, least = b.posture;
  tick(o.ticks ?? 260, (t) => { if (t % 2 === 0) E.tick(c); p.health.currentValue = 1000; const m = b.cur?.id; if (m && ids.at(-1)?.n !== b.cur.n) { ids.push({ m, n: b.cur.n }); if (process.env.DBG) console.log(t, m, b.vars.run, b.phase, JSON.stringify(b.q)); } if (m === id && n0 === null) n0 = t; if (!o.free && n0 !== null && b.mode === "idle" && !b.cur && !b.q.length) b.next = 1e9;
    if (n0 !== null) { act?.(t - n0, p, boss, b); if (o.blow && t - n0 === o.blow) { const at = { ...p.location }, r = (b.yaw + (o.from ?? 0)) * Math.PI / 180; p.location = { x: boss.location.x - Math.sin(r) * 3, y: 0, z: boss.location.z + Math.cos(r) * 3 }; low = b.posture; boss.addTag("bw_h3"); E.hurt(c, { cause: "entityAttack", damagingEntity: p }, 10); boss.removeTag("bw_h3"); cost = low - b.posture; p.location = at; } }
    least = Math.min(least, b.posture);
    if (valid(boss)) { let n = 0; for (const e of all.values()) if (e.typeId.startsWith("bw:")) n++; most = Math.max(most, n); } });
  parry = false; return { n: got.length, ids: ids.map((x) => x.m), cost: Math.round(cost * 10) / 10, posture: least, max: b.postureMax, boss, b, p };
}
const go = (t0, x, z, n = 6) => (t, p) => { if (t >= t0 && t < t0 + n) p.location = { x: p.location.x + x / n, y: p.location.y, z: p.location.z + z / n }; };
const jump = (t0) => (t, p) => { const k = t - t0; if (k >= 0 && k <= 12) p.location = { ...p.location, y: Math.max(0, 0.42 * k - 0.034 * k * k) }; };
const both = (...f) => (...a) => f.forEach((x) => x(...a)), W = (id) => spec.moves[id].wu;
const duel = (list) => { for (const [id, d, ph, how, act] of list) { const a = one(id, d, null, ph), b = one(id, d, act, ph); ok(a.n > 0, `${id}: whoever stands still is struck (${a.n})`); ok(b.n === 0, `${id}: ${how} - and it misses (${b.n})`); } };
const WU = Object.assign({}, ...process.argv.slice(2).map((f) => JSON.parse(fs.readFileSync(f, "utf8").match(/^WU = (\{[\s\S]*?\}\})/m)[1]))), SRC = process.argv.slice(2).map((f) => fs.readFileSync(f, "utf8")).join("\n");
const LIST = {
  goblin_king: [["KEY", 3.5, 1, "back away", go(9, 0, 5)], ["KEY2", 3.5, 1, "back away", go(4, 0, 5)], ["OVER", 4, 1, "step aside", go(17, 3.4, 0)], ["SPIN", 3, 1, "back away", go(5, 0, 5)], ["FLOP", 3.5, 1, "step aside", go(18, 4, 0)], ["SHOVE", 3, 2, "back away", go(5, 0, 6)], ["BOMB", 8, 1, "walk away from it", go(38, 4.5, 0, 14)]],
  lava_lord: [["LASH", 5, 1, "inside it", go(13, 0, -2.9, 7)], ["LASH2", 5, 1, "inside it", go(6, 0, -2.9, 7)], ["LASH", 5, 1, "over it", jump(17)], ["JAB", 2.6, 1, "back away", go(4, 0, 5)], ["CRACK", 5, 1, "step aside", go(23, 4, 0)], ["HOOK", 6, 1, "step aside", go(18, 3.6, 0)], ["SPIN", 3, 1, "back away", go(6, 0, 5)], ["STAMP", 9, 1, "keep walking", go(14, 9, 0, 40)]],
  frost_giant: [["HAUL", 3.5, 1, "back away", go(16, 0, 6)], ["DROP", 4, 1, "step aside", go(21, 4, 0)], ["SHELF", 6, 1, "off it before it breaks", go(24, 7, 0, 16)], ["SLIDE", 8, 1, "step aside", go(22, 4.4, 0)], ["SPIN", 3, 1, "back away", go(6, 0, 5)], ["CUT1", 3.5, 2, "back away", go(8, 0, 8)], ["CUT2", 3.5, 2, "back away", go(3, 0, 8)], ["CUT3", 3.5, 2, "step aside", go(11, 4, 0)], ["SKATE", 8, 2, "step aside", go(12, -5.6, 0)]],
  taowu: [["HOOK", 5, 1, "back away", go(8, 0, 8)], ["HOOK2", 5, 1, "back away", go(4, 0, 8)], ["TOSS", 5, 1, "back away", go(14, 0, 8)], ["FLING", 12, 2, "step aside once it is in the air", go(22, 5, 0, 10)], ["SPIN", 4, 1, "back away", go(6, 0, 7)], ["SHAKE", 6, 2, "right up against it", go(16, 0, -2.8, 7)], ["STOMP", 5, 1, "back away", go(16, 0, 5, 10)], ["POUNCE", 11, 2, "back away once it is in the air", go(22, 0, 8, 10)]],
};
for (const k of Object.keys(LIST)) {
  key = k; spec = B2.b2Specs().get(k); console.log("--", k); most = 0; duel(LIST[k]);
  const wu = WU[k], clips = SRC.slice(SRC.indexOf(`"${k}": {"idle"`)).split("\n")[0]; for (const [id, m] of Object.entries(spec.moves)) { if (!clips.includes(`"${m.anim}"`)) ok(false, `${id}: no clip ${m.anim}`); if (wu[m.anim] && (wu[m.anim] !== m.wu || m.lead !== m.wu)) ok(false, `${id}: the body strikes at ${wu[m.anim]}, the script at ${m.wu}`); }
  for (const a of [...Object.values(spec.phaseAnim), spec.downAnim]) if (!clips.includes(`"${a}"`)) ok(false, `no clip ${a}`);
  for (const list of Object.values(spec.combos)) for (const s of list) for (const x of s.seq) if (!spec.moves[x.m ?? x]) ok(false, "no move " + (x.m ?? x)); for (const [n, r] of Object.entries(spec.reactions)) for (const ph of [1, 2, 3]) for (const x of typeof r.seq === "function" ? r.seq({}, { phase: ph, vars: {} }) : r.seq) if (!spec.moves[x]) ok(false, `${n}: no move ${x}`);
  if (k === "goblin_king") {
    ok(one("BOMB", 3, null, 1, { blow: 12 }).cost > 4 * one("KEY", 3, null, 1, { blow: 6 }).cost, "a blow into the open wicket"); ok(one("FLOP", 3, null, 1, { blow: 40 }).cost >= 4 * one("KEY", 3, null, 1, { blow: 6 }).cost, "a blow while he lies on his door");
    const k1 = one("BOMB", 8, (t, p, boss, b) => { const q = b.vars.bombs?.[0]; p.getRotation = () => ({ x: 0, y: 180 }); if (t > W("BOMB") + 22 && q?.on) p.location = { ...q.g, y: 0 }; }); ok(k1.n === 0 && k1.ids.includes("DIZZY") && k1.posture <= k1.max - 35, `the bomb goes home: ${k1.ids.join(" ")}, posture ${k1.posture}/${k1.max}`);
    const t1 = one("TWIRL", 6, go(16, 0, 14, 60), 2); ok(t1.ids.includes("DIZZY"), "after the twirl he is dizzy");
    const u = one("U", 9, null, 3, { ticks: 330 }), v = one("U", 9, (t, p, boss, b) => { p.getRotation = () => ({ x: 0, y: 180 }); const q = b.vars.bombs?.find((x) => x.on); if (t < 48) p.location = { x: 6 * Math.sin(t / 14), y: 0, z: 9 }; else if (q) p.location = { x: q.g.x, y: 0, z: q.g.z + (t % 12 < 9 ? 2 : 0) }; }, 3, { ticks: 330 }); ok(u.n >= 3, `U: standing there, ${u.n} blows`); ok(v.ids.includes("DIZZY") && v.n <= 1, `U: one bomb sent back ends it (${v.n} blows; ${v.ids.join(" ")})`);
  }
  if (k === "lava_lord") {
    const h = one("HOOK", 7, null); ok(h.ids.join(" ").startsWith("HOOK JAB"), "whoever is caught gets the fist: " + h.ids.join(" "));
    const a = one("COOL", 3, null, 1, { blow: 30 }).cost, b = one("COOL", 3, null, 1, { blow: 62 }).cost; ok(a >= 2 * b, `struck while it sets (${a}) and after it has blown (${b})`); ok(one("COOL", 3, go(44, 0, 5, 12)).n === 0, "COOL: hit, and be gone before the steam"); ok(one("LASH", 9, null, 1, { vars: { heat: 5 }, ticks: 130, free: true }).ids.includes("COOL"), "used up, he sets");
    const u = one("U", 3.5, null, 3, { ticks: 330 }), at = (t) => { t -= W("U"); let r = 3.5; for (const [t0, to] of [[8, 7.5], [30, 3.5], [52, 7.5], [74, 3.5], [96, 7.5]]) if (t >= t0) r = r + (to - r) * Math.min(1, (t - t0) / 11); return r; }, v = one("U", 3.5, (t, p) => { p.location = { x: 0, y: 0, z: at(t) }; }, 3, { ticks: 330 }); ok(u.n >= 3, `U: standing there, ${u.n} blows`); ok(v.n === 0, `U: out, in, out, in, out (${v.n})`);
  }
  if (k === "frost_giant") {
    const s = one("DROP", 8, (t, p, boss, b) => { if (b.vars.ice?.length && !b.done) { b.done = 1; b.q = [{ m: "BACK" }, { m: "SLIDE" }]; } }, 1, { ticks: 200 }); ok(s.ids.includes("STUN") && s.n === 0, `the pillar stops the slide: ${s.ids.join(" ")}, posture ${s.posture}/${s.max}, struck ${s.n}`);
    ok(one("CUT3", 8, (t, p, boss, b) => { most = Math.max(most, 0); if (t === W("CUT3") + 6) s.ice = b.vars.ice?.length; }, 2) && s.ice === 1, "the blades leave a pillar too");
    const u = one("U", 7, null, 3, { ticks: 330 }), v = one("U", 7, (t, p, boss, b) => { const S = b.vars.sea; if (!S) return; const w = [0, 1, 2, 3].findIndex((i) => t < 14 + 28 * i + 23); if (w >= 0) { if (t < 14 + 28 * w) return; const want = (S.a0 + 60 * (1 - S.on[w])) * Math.PI / 180, k = Math.min(1, (t - 14 - 28 * w) / 16), to = { x: -7 * Math.sin(want), z: 7 * Math.cos(want) }; p.location = { x: p.location.x + (to.x - p.location.x) * k, y: 0, z: p.location.z + (to.z - p.location.z) * k }; } else if (t > W("U") + 122) p.location = { x: p.location.x * 1.06, y: 0, z: p.location.z * 1.06 }; }, 3, { ticks: 330 }); ok(u.n >= 2, `U: standing there, ${u.n} blows`); ok(v.n === 0, `U: always on the ice that is not there yet (${v.n})`);
  }
  if (k === "taowu") {
    ok(one("KICK", 5, null).n === 0, "KICK does not reach the front"); ok(one("KICK", -5, null).n > 0, "KICK reaches whoever is behind");
    const slip = (t, p, boss, b) => { if (!b.cur?.id.startsWith("CHARGE")) return; const k = t - (b.cur.t1 ??= t), w = b.cur.m.wu; if (k >= w - 5 && k < w + 1) { const d = B2.dirOf(b.yaw); p.location = { x: p.location.x - d.z * 0.95, y: 0, z: p.location.z + d.x * 0.95 }; } };
    for (const [ph, n] of [[1, 2], [2, 3], [3, 3]]) { const r = one("CHARGE", 10, slip, ph, { ticks: 330 }); ok(r.ids.filter((x) => x.startsWith("CHARGE")).length === n && r.ids.at(-1) === "PANT" && r.n === 0, `phase ${ph}: stepped aside ${n} times, then it is out of breath (${r.ids.join(" ")}; ${r.n})`); }
    const s = one("CHARGE", 10, null, 1); ok(s.n >= 1, `CHARGE: standing there, ${s.n}`); const q = one("CHARGE", 10, null, 1, { parry: true, ticks: 160 }); ok(q.n === 0 && q.ids.join(" ") === "CHARGE REEL" && q.max - q.posture >= 30, `CHARGE: met head on, it stops: ${q.ids.join(" ")}, posture ${q.posture}/${q.max}`);
    const f = (b) => one("REEL", 4, null, 1, { blow: b }).cost; ok(f(20) >= 2 * one("HOOK", 4, null, 1, { blow: 5 }).cost, "and then it is open");
    const u = one("U", 12, slip, 3, { ticks: 420 }), v = one("U", 12, null, 3, { ticks: 200, parry: true }); console.log("     U:", u.ids.join(" "), u.n, "|", v.ids.join(" "), v.n); ok(u.ids.filter((x) => x.startsWith("CHARGE")).length === 4 && u.n <= 1, `U: four, all stepped aside (${u.n})`); ok(v.ids.includes("REEL") && v.ids.filter((x) => x.startsWith("CHARGE")).length === 1, "U: met once, it is over");
    const g = one("STOMP", 13, null, 3); ok(g.n > 0, `STOMP, last: what comes out of the ground reaches far (${g.n})`);
  }
  ok(most <= 14, `at most ${most} effects at once`);
}
ok(!warns.length, "no script errors " + [...new Set(warns)].slice(0, 4).join(" | ")); console.log(fails ? fails + " FAILED" : "all passed"); process.exit(fails ? 1 : 0);
