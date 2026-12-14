// Smoke test for every v2 boss definition: node boss2_smoke.mjs [key …]   (set-up: tools/sim/boss2_setup.sh, which also runs it)
// For each boss: static checks (every combo / reaction step names a move), then three fights against the stand-in server:
// a passive player at 3 blocks, one at 13 blocks, and one who keeps hitting until the boss dies. No script errors, no hit above 45% of
// max HP, all three phases reached, strike tags never left on the boss.
import fs from "node:fs";
import { system, tick, Entity, hooks, all } from "@minecraft/server";
const B2 = await import("./scripts/boss2.js");
for (const f of fs.readdirSync("./scripts").filter((f) => /^boss2_defs.*\.js$/.test(f)).sort()) await import("./scripts/" + f);
const E = globalThis.__boss2;
const table = fs.readFileSync("./dboss_table.js", "utf8"), rows = JSON.parse(table.slice(table.indexOf("["), table.lastIndexOf("]") + 1));
const specs = B2.b2Specs();
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const warns = []; console.warn = (...a) => warns.push(a.join(" "));
const hits = [];
hooks.damage = (target, amount, opts) => {
  const src = opts.damagingEntity;
  if (target.typeId !== "minecraft:player") return amount;
  if (src && src.hasTag("rpg_b2") && !src.hasTag("b2_strike")) return false;
  const want = E.cap(src, target, amount * 1.1, target.health.effectiveMax);
  hits.push({ move: E.state(src)?.cur?.id ?? "?", pct: want / target.health.effectiveMax * 100 });
  return want;
};
const keys = process.argv.slice(2).length ? process.argv.slice(2) : [...specs.keys()];
for (const key of keys) {
  const spec = specs.get(key), row = rows.find((r) => r.key === key);
  if (!spec) { ok(false, key + ": no v2 definition"); continue; }
  const def = row ? { key, name: row.name, color: row.color, lv: row.lv, grade: row.grade, lines: row.lines } : { key, name: key, color: "§f", lv: 60, grade: "legendary", lines: {} };
  // static
  const bad = [];
  const steps = (seq) => (typeof seq === "function" ? [] : seq).map((x) => (typeof x === "string" ? x : x.m));
  for (const ph of [1, 2, 3]) for (const cb of spec.combos[ph] ?? []) for (const m of steps(cb.seq)) if (!spec.moves[m]) bad.push(`combo ${ph}: ${m}`);
  for (const [k, r] of Object.entries(spec.reactions ?? {})) for (const m of steps(r.seq)) if (!spec.moves[m]) bad.push(`reaction ${k}: ${m}`);
  for (const ph of [1, 2, 3]) { const L = spec.combos[ph] ?? spec.combos[1]; for (const d of [1, 3, 6, 9, 14, 20]) if (!L.some((x) => d >= (x.min ?? 0) && d <= (x.max ?? 99) && !x.when)) bad.push(`phase ${ph}: nothing to do at ${d} blocks`); }
  ok(bad.length === 0, `${key}: combos and reactions name real moves, every distance has an answer` + (bad.length ? " — " + bad.slice(0, 4).join("; ") : ""));
  const fight = (px, n, attack) => {
    for (const e of [...all.values()]) e.remove();
    const boss = new Entity("rpg:" + key, 0, 0, 8000), p = new Entity("minecraft:player", px, 0, 1000);
    const c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } };
    const used = new Set(); hits.length = 0; let phase = 1, stuck = 0, left = false;
    tick(n, (t) => {
      if (!boss.alive) return;
      if (t % 2 === 0) E.tick(c);
      const b = E.state(boss); if (!b) return;
      if (b.cur) used.add(b.cur.id); phase = Math.max(phase, b.phase);
      p.health.currentValue = 1000;
      if (attack && t % 9 === 0) { boss.addTag("bw_hit"); if (t % 27 === 0) boss.addTag("bw_h3"); boss.health.currentValue -= 150; if (boss.health.currentValue <= 0) boss.kill(); else E.hurt(c, { cause: "entityAttack", damagingEntity: p }, 150); boss.removeTag("bw_hit"); boss.removeTag("bw_h3"); }
      if (boss.alive && (boss.hasTag("b2_strike") || boss.hasTag("bw_red") || boss.hasTag("bw_green"))) left = true;
      if (boss.alive && !Number.isFinite(boss.location.x + boss.location.y + boss.location.z)) stuck++;
    });
    return { used, phase, dead: !boss.alive, max: hits.reduce((a, h) => Math.max(a, h.pct), 0), n: hits.length, left, stuck };
  };
  const a = fight(3, 1200), f = fight(13, 900), k = fight(3, 4000, true);
  ok(a.used.size >= 3 && a.n > 0, `${key}: close, passive 60 s — moves ${[...a.used].join(" ")} · ${a.n} hits · largest ${a.max.toFixed(1)}%`);
  ok(f.used.size >= 1, `${key}: at 13 blocks it still acts — ${[...f.used].join(" ")} · ${f.n} hits`);
  ok(k.phase === 3 && k.dead && k.used.has("U"), `${key}: a fight to the death passes all three phases and the ultimate (phase ${k.phase}, dead ${k.dead}, moves ${[...k.used].join(" ")})`);
  ok(Math.max(a.max, f.max, k.max) <= 45.01, `${key}: no hit above 45% of max HP`);
  ok(!a.left && !f.left && !k.left && !a.stuck && !k.stuck, `${key}: strike tags are never left on, positions stay finite`);
}
ok(warns.length === 0, "no script errors" + (warns.length ? ": " + [...new Set(warns)].slice(0, 6).join(" | ") : ""));
console.log(fails ? `\n${fails} FAILED` : "\nall passed");
process.exit(fails ? 1 : 0);
