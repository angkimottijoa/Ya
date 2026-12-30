// Boss engine v2 offline test (arcania/add/bp/scripts/boss2.js + boss2_defs.js).
// Set-up (a scratch folder): node_modules/@minecraft/server = boss2_fake/server.mjs, scripts/bosses.js = boss2_fake/bosses.mjs,
// scripts/levels.js = the Arcania original, scripts/boss2.js and boss2_defs.js = the add-on files. Then: node boss2_engine.mjs
// The other pack's rules are restated in hooks.damage: Bladework's before-hurt (no b2_strike -> cancelled; guard / parry by tell) and
// combat.js asking __boss2.cap() for the final amount.
import { system, tick, Entity, hooks, log, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js");
await import("./scripts/boss2_defs.js");
const { titles } = await import("./scripts/bosses.js");
const E = globalThis.__boss2;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => warns.push(a.join(" "));

const hits = [];                                   // { boss move, pct of max HP, tell }
hooks.damage = (target, amount, opts) => {
  const src = opts.damagingEntity;
  if (target.typeId !== "minecraft:player") return amount;
  if (src && src.hasTag("rpg_b2") && !src.hasTag("b2_strike")) return false;             // Bladework: contact damage of an engine boss
  const red = src?.hasTag("bw_red"), green = src?.hasTag("bw_green");
  if (target.parry && !red && !green) { src.addTag("bw_parried"); target.parried = (target.parried ?? 0) + 1; return false; }
  if (target.hasTag("bw_guard") && !red && !green) { target.blocked = (target.blocked ?? 0) + 1; return false; }
  const want = E.cap(src, target, amount * 1.1, target.health.effectiveMax);
  hits.push({ move: E.state(src)?.cur?.id ?? "?", pct: +(want / target.health.effectiveMax * 100).toFixed(2), red: !!red });
  return want;
};

const DEF = { key: "db_meadow", name: "젤리 왕 푸딩", color: "§a", lv: 10, grade: "elite", lines: { enrage: "화났다! 쪼개져 주마!", ult: "젤리 소나기다!" } };
function arena(def = DEF, hp = 4730, px = 3) {
  for (const e of [...all.values()]) e.remove();
  const boss = new Entity("rpg:" + def.key, 0, 0, hp), p = new Entity("minecraft:player", px, 0, 1000);
  const c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } };
  return { boss, p, c };
}
const moves = [];
function run(A, n, each) { tick(n, (t) => { if (t % 2 === 0) E.tick(A.c); const cur = E.state(A.boss)?.cur; if (cur && moves[moves.length - 1] !== cur) moves.push(cur); each?.(t); A.p.health.currentValue = 1000; }); }
function hit(A, dmg, lvl = 1, by = A.p) {
  const b = A.boss; b.addTag("bw_hit"); if (lvl >= 2) b.addTag("bw_h" + lvl);
  b.health.currentValue -= dmg; if (b.health.currentValue <= 0) { b.kill(); return; }
  E.hurt(A.c, { cause: "entityAttack", damagingEntity: by }, dmg);
  b.removeTag("bw_hit"); b.removeTag("bw_h" + lvl);
}

// 1. numbers
ok(Math.abs(B2.rawDamage(10, 10) - 10 / 100 * (100 + 6 * 50 + 8 * 40) / (1 - 120 / (120 + 740 + 12)) / 1.1) < 1e-6, "rawDamage(10%, Lv10) follows the reference formula: " + B2.rawDamage(10, 10).toFixed(1));
ok(E.has("db_meadow") && !E.has("db_old_mine"), "db_meadow has a v2 definition");

// 2. a passive player next to the king: moves run wind-up -> hit -> recovery, hits cost the table's % (x1.3 without armour, x0.7 tutorial)
let A = arena();
run(A, 900);
const names = [...new Set(moves.map((m) => m.id))];
ok(E.tick(A.c) === true && A.boss.hasTag("rpg_b2"), "the old loop skips a v2 boss (tick() true) and the boss is tagged rpg_b2");
ok(names.length >= 4 && names.includes("P2") && names.includes("P2b"), "moves used in 45 s at 3 blocks: " + names.join(" "));
ok(hits.length >= 6 && hits.every((h) => h.pct <= 45.01), `${hits.length} hits landed, none above 45% of max HP (largest ${Math.max(...hits.map((h) => h.pct))}%)`);
const p2 = hits.find((h) => h.move === "P2"), p2b = hits.find((h) => h.move === "P2b");
ok(p2 && Math.abs(p2.pct - 5 * 1.3 * B2.ease(10)) < 0.05 && p2b && Math.abs(p2b.pct - 7 * 1.3 * B2.ease(10)) < 0.05, `왕홀 톡톡 costs 5% / 7% x1.3 (no armour) x its level's ease: ${p2?.pct}% / ${p2b?.pct}%`);
ok(!A.boss.tags.has("b2_strike") && !A.boss.tags.has("bw_red"), "strike tags never stay on the boss");
ok(log.some((l) => l.startsWith("bar §e")), "first time a move lands the tutorial line is shown once: " + log.filter((l) => l.startsWith("bar §e")).length + " lines");
// wind-ups are never shorter than the table
const short = moves.filter((m) => !m.m.chain && m.wuEnd - m.t0 < (m.m.wu ?? 12) + 4);
ok(short.length === 0, "tutorial boss: every non-chained wind-up is the table's +4 ticks");

// 3. stance -> groggy 80 ticks -> stands with +15%
A = arena(); run(A, 10); log.length = 0;
for (let k = 0; k < 8; k++) hit(A, 5, 4);
let b = E.state(A.boss);
ok(b.mode === "groggy" && log.includes("cmd scriptevent bw:groggy 80"), "8 execution-weight hits (16 x 8 >= 120) break the stance and tell Bladework");
run(A, 4); ok(A.boss.nameTag.endsWith("무너짐"), "the name tag shows the broken stance: " + JSON.stringify(A.boss.nameTag));
let n = 4; run(A, 120, () => { if (b.mode === "groggy") n++; });
ok(n >= 78 && n <= 82 && Math.abs(b.postureMax - 138) < 0.01 && b.posture === b.postureMax && A.boss.nameTag === "", `groggy for ${n} ticks, then stance max 120 -> ${b.postureMax}`);

// 4. flinch: light hits do not hold a boss, whatever it is doing; a heavy one breaks a wind-up, but not twice in a row
A = arena(); run(A, 45); b = E.state(A.boss); b.posture = 1e6; b.mode = "idle"; b.cur = null; b.q = []; b.next = system.currentTick + 2;
const trace = []; let broke = 0, landed = 0; hits.length = 0; run(A, 300, (t) => { b.posture = 1e6; const cur = b.cur; if (t % 5 === 0) { hit(A, 1, 1); if (cur && !b.cur) broke++; } trace.push(b.mode === "flinch" ? 1 : 0); }); landed = hits.length;
const share = trace.reduce((a, x) => a + x, 0) / trace.length;
ok(share < 0.2 && broke === 0 && landed >= 3, `struck four times a second for 15 s it is held ${Math.round(share * 100)}% of the time, loses no move, and lands ${landed} blows of its own`);
let cuts = 0, tries = 0, lastCut = -999, gapMin = 999; run(A, 600, (t) => { b.posture = 1e6; if (b.mode === "wu" && !b.cur.m.strong && !b.cur.m.armor) { const n0 = b.cur; tries++; hit(A, 1, 3); if (b.cur !== n0) { cuts++; gapMin = Math.min(gapMin, t - lastCut); lastCut = t; } } });
ok(cuts >= 2 && gapMin >= 80, `heavy blows broke ${cuts} wind-ups in 30 s, never within ${gapMin} ticks of each other`);

// 5. phases: health holds at 60%, 40 invulnerable ticks, the half appears; 30% -> ultimate, red and unguardable
A = arena(); run(A, 10); b = E.state(A.boss); const max = A.boss.health.effectiveMax; b.posture = 1e6;
hit(A, max * 0.55);
ok(Math.abs(A.boss.health.currentValue - max * 0.6) < 0.01 && b.pending === 2, "a blow through 60% stops at 60% and the phase turn is pending");
run(A, 80, () => { b.posture = 1e6; });
ok(b.phase === 2 && titles.some((t) => t.includes("2 페이즈") && t.includes("쪼개져")), "phase 2 with its line");
const half = (b.vars.blobs ?? []).find((o) => o.kind === "half");
ok(!!half, "the half splits off at 60%");
A = arena(); run(A, 10); b = E.state(A.boss); b.posture = 1e6; hit(A, max * 0.5); run(A, 4); 
const hp0 = A.boss.health.currentValue; let inv = 0; run(A, 60, () => { if (b.mode === "phase") { inv++; hit(A, 100); } });
ok(inv >= 36 && Math.abs(A.boss.health.currentValue - hp0) < 0.01, `damage during the ${inv}-tick phase turn is given back`);
b.vars.blobs?.forEach((o) => o.e?.remove()); b.vars.blobs = []; b.posture = 1e6; b.cur = null; b.q = []; b.mode = "idle";
hit(A, max * 0.4); run(A, 3); hits.length = 0; A.p.addTag("bw_guard"); A.p.blocked = 0;
let sawUlt = false, ultTag = false; run(A, 260, () => { b.posture = 1e6; if (b.cur?.id === "U") { sawUlt = true; ultTag ||= A.boss.hasTag("b2_ult"); } });
ok(b.phase === 3 && sawUlt && ultTag, "30%: phase 3 opens with the ultimate (b2_ult while it runs)");
const u = hits.filter((h) => h.move === "U" && h.red);
ok(u.length >= 2 && u.every((h) => h.red), `젤리 소나기 goes through a held guard: ${u.length} red hits on a guarding player who stood still`);
const total = u.reduce((a, h) => a + h.pct, 0);
ok(total <= 80.01, `one ultimate costs at most 80% of max HP in all: ${total.toFixed(1)}%`);
ok(b.ultCd > system.currentTick + 250, "the ultimate comes back only after its 600-tick cooldown");
A.p.removeTag("bw_guard");

// 6. guard and parry on white moves
A = arena(); A.p.addTag("bw_guard"); A.p.blocked = 0; hits.length = 0; moves.length = 0; run(A, 400, () => { const x = E.state(A.boss); if (x) x.posture = Math.max(x.posture, 60); });
ok(A.p.blocked > 0 && moves.some((m) => m.id === "P4"), `a held guard stops white hits (${A.p.blocked}) and is answered with 깔고 앉기`);
A = arena(); A.p.parry = true; run(A, 10); b = E.state(A.boss); const before = b.posture; let cut = false;
run(A, 400, () => { if (A.p.parried && !cut) cut = true; });
const mid = b.posture; run(A, 500);
ok(cut && mid < before, `a parry costs the king stance (${before} -> ${mid.toFixed(0)} after 20 s) and knocks a blob loose`);
ok(A.p.parried >= 2 && b.breaks >= 1, `parrying alone breaks the stance: ${A.p.parried} parries, ${b.breaks} break(s)`);
A.p.parry = false;

// 7. two players: the boss takes less from each
A = arena(); run(A, 10); b = E.state(A.boss); b.posture = 1e6; const p2nd = new Entity("minecraft:player", -3, 0, 1000);
hit(A, 100); const h1 = A.boss.health.currentValue; hit(A, 100, 1, p2nd); const lost = h1 - A.boss.health.currentValue;
ok(Math.abs(lost - 100 / 1.6) < 0.01, `with two attackers a 100 hit takes ${lost.toFixed(1)} (÷1.6)`);
p2nd.remove();

// 8. blobs: 분열 spits four; a hit bounces one away, the second pops it; one that reaches the king heals 2%
A = arena(); run(A, 10); b = E.state(A.boss); b.posture = 1e6; hit(A, max * 0.25); 
run(A, 70, () => { b.posture = 1e6; });
let blobs = (b.vars.blobs ?? []).filter((o) => o.kind === "blob");
ok(blobs.length === 4, "at 80% the king splits off 4 blobs: " + blobs.length);
if (blobs.length) {
  const o = blobs[0], d0 = Math.hypot(o.pos.x, o.pos.z); A.p.teleport({ x: o.pos.x * 0.5, y: 0, z: o.pos.z * 0.5 });
  o.e.health.currentValue -= 10; run(A, 14, () => { b.posture = 1e6; });
  const d1 = Math.hypot(o.pos.x - 0, o.pos.z - 0);
  ok(o.left === 1 && d1 > d0 + 3, `a hit blob is not killed, it bounces away (${d0.toFixed(1)} -> ${d1.toFixed(1)} blocks from where the king stood)`);
  o.e.kill(); run(A, 3); ok(!b.vars.blobs.includes(o), "the second hit pops it");
  const q = b.vars.blobs.find((x) => x.kind === "blob"), hpB = A.boss.health.currentValue; q.wake = 0; q.pos = { ...A.boss.location, x: A.boss.location.x + 1 }; q.e.teleport(q.pos);
  b.mode = "flinch"; b.until = system.currentTick + 6; run(A, 4);
  ok(!b.vars.blobs.includes(q) && A.boss.health.currentValue > hpB, "a blob that crawls back is absorbed: +" + ((A.boss.health.currentValue - hpB) / max * 100).toFixed(1) + "% health");
}

// 9. an old-table boss: common rules only
const OLD = { key: "db_old_mine", name: "석탄 심장 골렘", color: "§7", lv: 25, grade: "elite" };
A = arena(OLD, 5160); ok(E.tick(A.c) === false && A.boss.hasTag("rpg_b2"), "an old-table boss keeps its own skill loop (tick() false)");
for (let k = 0; k < 8; k++) hit(A, 5, 4);
ok(E.tick(A.c) === true && A.c.st.next > system.currentTick + 60, "…but its stance breaks too: groggy, and its next skill waits");
A.boss.addTag("b2_strike"); hits.length = 0; A.p.applyDamage(900, { cause: "entityAttack", damagingEntity: A.boss }); A.boss.removeTag("b2_strike");
ok(hits[0]?.pct === 45, "an old skill hit is capped at 45% of max HP: " + hits[0]?.pct + "%");
ok(A.p.applyDamage(50, { cause: "entityAttack", damagingEntity: A.boss }) === false, "boss contact damage without an announced move never lands");
tick(90); ok(E.tick(A.c) === false, "after 80 ticks it gets up");

// 10. Bladework's own giants: a blow carries its share of max HP as a tag
const giant = new Entity("bw:thorn_king", 0, 0, 1600); giant.addTag("b2_pct_29");
ok(E.cap(giant, A.p, 26 * 3.1, 1000) === 290 && E.cap(giant, A.p, 5, 400) === 116, "a giant's heavy blow (26 raw) costs 29% of max HP whatever the level");
giant.removeTag("b2_pct_29"); giant.addTag("b2_pct_80"); ok(E.cap(giant, A.p, 9999, 1000) === 450, "…and never more than 45%");
giant.remove();

ok(warns.length === 0, "no script errors: " + warns.slice(0, 3).join(" | "));
console.log(fails ? `\n${fails} FAILED` : "\nall passed");
process.exit(fails ? 1 : 0);
