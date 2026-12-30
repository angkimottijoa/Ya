// The bosses that keep their old table (boss2_defs_15.js) and the four of the sky (boss2_sky.js): each temper's own answer works, the table's skills still come, and there is time to strike.
// Run in the folder boss2_setup.sh makes: node boss2_duels.mjs
import { system, tick, Entity, hooks, all, dim } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js"), { TEMPER } = await import("./scripts/boss2_defs_15.js"); await import("./scripts/boss2_sky.js"); const { hurt } = await import("./scripts/bosses.js"); const E = globalThis.__boss2;
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; }; const warns = []; console.warn = (...a) => warns.push(a.join(" "));
let got = [], parry = null, cur = null;
hooks.damage = (t, a, o) => { if (t.typeId !== "minecraft:player") return a; if (parry?.() && !cur.hasTag("bw_red") && !cur.hasTag("bw_green")) { cur.addTag("bw_parried"); return false; } const w = E.cap(cur, t, a, 1000); got.push({ t: system.currentTick, m: E.state(cur)?.cur?.id ?? "-", w }); return 1; };
function set(key, dist = 4, lv = 60, fly = false) {
  for (const e of [...all.values()]) e.remove(); const ran = [];
  const sk = (id, dur, cd, base) => ({ id, anim: "cast", dur, cd, weight: 3, run: (c) => { ran.push(id); if (c.st === undefined || !c.target || !c.dim) throw new Error("context"); hurt(c, c.target, base); } });
  const def = { key, name: "x", color: "", lv, grade: "elite", flying: fly, lines: {}, skills: [sk("a", 40, 60, 60), sk("b", 34, 100, 50), { ...sk("c", 40, 60, 60), phase: 2 }], ult: { anim: "slam", name: "끝", tip: "", dur: 60, run: (c) => { ran.push("ult"); hurt(c, c.target, 120); } } };
  const boss = (cur = new Entity("rpg:" + key, 0, 0, 8000)), p = new Entity("minecraft:player", 0, dist, 1000), st = { next: 0, cds: {}, enraged: false }, c = { boss, def, target: p, dim: boss.dimension, st }; got = []; parry = null; E.tick(c); const b = E.state(boss); b.next = 0; b.yaw = 0;
  return { boss, p, c, b, def, ran, st };
}
const run = (A, n, each) => tick(n, (t) => { if (t % 2 === 0) E.tick(A.c); A.p.health.currentValue = 1000; each?.(t); });
for (const [key, temper] of Object.entries(TEMPER)) {
  // a stander: skills and blows both come, in every phase; open spells
  for (const ph of [1, 2, 3]) {
    const A = set(key); A.b.phase = ph; A.boss.health.currentValue = [0, 8000, 4000, 2000][ph]; A.b.ultSeen = true; if (ph === 3) A.b.ultCd = 1e9; const use = {}; let n = -1, open = 0, run1 = 0, wins = 0, dry = 0, worst = 0;
    run(A, 1200, () => { const b = A.b; b.posture = b.postureMax; const d = A.p.location, o = A.boss.location; if (Math.hypot(d.x - o.x, d.z - o.z) > 14) A.p.location = { x: o.x, y: 0, z: o.z + 4 }; if (b.cur && b.cur.n !== n) { n = b.cur.n; use[b.cur.id] = (use[b.cur.id] ?? 0) + 1; }
      if (b.mode === "rec" || (b.mode === "idle" && !b.cur) || ["TRIP", "STUN", "REEL"].includes(b.cur?.id)) { open++; if (++run1 === 12) { wins++; dry = 0; } } else run1 = 0; if (run1 < 12) worst = Math.max(worst, ++dry); });
    ok(Object.keys(use).length >= 3 && A.ran.length >= 2 && wins >= 6 && worst < 260 && got.length >= 8, `${key} (${temper}) ${ph}: ${got.length} blows a minute, ${A.ran.length} of them skills · ${wins} chances, at worst ${(worst / 20).toFixed(1)} s without · ${Object.entries(use).map(([a, b]) => a + b).join(" ")}`);
    ok(got.every((g) => g.w <= 450), `${key} ${ph}: largest ${Math.max(0, ...got.map((g) => g.w / 10)).toFixed(0)}%`);
  }
  const one = (id, dist, act, seq) => { const A = set(key, dist); A.b.q = (seq ?? [id]).map((m) => ({ m })); let t0 = null; const ids = []; let least = 1e9, base = A.b.posture; run(A, 160, (t) => { const b = A.b; if (b.cur && t0 === null) t0 = t; if (b.cur && ids.at(-1)?.n !== b.cur.n) ids.push({ m: b.cur.id, n: b.cur.n }); if (t0 !== null && b.mode === "idle" && !b.cur && !b.q.length) b.next = 1e9; if (t0 !== null) act?.(t - t0, A); least = Math.min(least, b.posture); }); return { ...A, n: got.length, ids: ids.map((x) => x.m), cost: base - least }; };
  if (temper === "mage") { const a = one("B", 9), b = one("B", 9, () => { parry = () => true; }); ok(a.n === 1 && b.n === 0 && b.ids.includes("REEL") && b.cost >= 34, `${key}: its orb strikes a stander, and turned back makes it reel (stance -${b.cost})`); }
  if (temper === "beast") {
    const a = one("D", 8), b = one("D", 8, (t, A) => { if (t >= A.b.cur?.wuEnd - A.b.cur?.t0 - 4 && t < 60 && A.p.location.x < 5) A.p.location = { ...A.p.location, x: A.p.location.x + 0.9 }; }); ok(a.n === 1 && !a.ids.includes("TRIP") && b.n === 0 && b.ids.includes("TRIP"), `${key}: its charge strikes a stander, trips when it misses (${a.n}, ${b.n} ${b.ids})`);
    const ray = dim.getBlockFromRay; dim.getBlockFromRay = (f, d) => (d.y < 0 ? ray(f, d) : { block: { location: { x: 0, y: 1, z: 5 } } }); const w = one("D", 12); dim.getBlockFromRay = ray; ok(w.ids.includes("STUN") && w.cost >= 55, `${key}: and into a wall it knocks itself down (stance -${w.cost})`);
  }
  if (temper === "bulk") { const hit = (z) => { const A = set(key); A.b.next = 1e9; A.b.yaw = 0; const at = { x: 0, y: 0, z }; A.p.location = at; const p0 = A.b.posture; A.boss.addTag("bw_hit"); E.hurt(A.c, { cause: "entityAttack", damagingEntity: A.p }, 10); return p0 - A.b.posture; }; const f = hit(4), k = hit(-4); ok(k > f * 3, `${key}: its back gives way ${(k / f).toFixed(1)} times as fast as its front`); const A = set(key); A.b.next = 1e9; A.p.location = { x: 0, y: 0, z: -5 }; tick(5, () => {}); ok(Math.abs(A.b.yaw) < 60, `${key}: and it is slow to turn (${Math.round(A.b.yaw)} degrees in 5 ticks)`); }
  if (temper === "duel") { const a = one("J", 3.5, (t) => { parry = () => true; }, ["J", "L", "J"]); ok(a.n === 0 && a.ids.includes("REEL") && a.cost >= 60, `${key}: three of one string turned aside breaks its footing (stance -${a.cost})`); }
}
// the ultimate at 30%, and back to its first self when healed
{ const A = set("db_rift"); A.boss.health.currentValue = 4700; const h = () => { A.boss.addTag("bw_hit"); A.boss.health.currentValue -= 300; E.hurt(A.c, { cause: "entityAttack", damagingEntity: A.p }, 300); }; h(); run(A, 120, () => { A.b.posture = 99; }); ok(A.b.phase === 2 && A.st.enraged, "60%: second phase, the table's second skills open"); A.boss.health.currentValue = 2500; h(); run(A, 260, () => { A.b.posture = 99; }); ok(A.b.phase === 3 && A.ran.includes("ult"), "30%: its ultimate"); }
// the sky
for (const key of ["cheongryong", "jujak", "hwangryong", "heukryong"]) {
  const A = set(key, 6, 90, true); A.boss.location.y = 14; let low = 0, ticks = 0, downs = 0, was = false; run(A, 1600, () => { const on = !!A.b.land && system.currentTick >= A.b.land.down; if (on && !was) downs++; was = on; if (on) { ticks++; if (A.boss.location.y < 1) low++; } else if (!A.b.land) A.boss.location = { ...A.boss.location, y: 14 }; });
  ok(downs >= 2 && low > ticks * 0.9 && got.length >= 2, `${key}: comes down ${downs} times in 80 s, ${Math.round(low / Math.max(1, downs) / 20)} s each, striking ${got.length} times`);
  const B = set(key, 6, 90, true); B.boss.location.y = 14; B2.groggy(B.c, B.b); run(B, 30); ok(B.boss.location.y < 1, `${key}: its stance broken, it falls`);
}
// a potion drunk under its nose
ok(warns.length === 0, "no script errors" + (warns.length ? ": " + [...new Set(warns)].slice(0, 5).join(" | ") : "")); console.log(fails ? `\n${fails} FAILED` : "\nall passed"); process.exit(fails ? 1 : 0);
