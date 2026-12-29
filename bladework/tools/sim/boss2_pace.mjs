// How a duel feels from the other side of it: a player who stays about and never answers, two minutes in each phase. How often is there time to strike back, how long at worst without, and how much of it is one move over and over?
// Run in the folder boss2_setup.sh makes: node boss2_pace.mjs <defs file> key …
import { tick, Entity, hooks, all } from "@minecraft/server";
await import("./scripts/boss2.js"); await import("./scripts/" + process.argv[2]); const E = globalThis.__boss2; hooks.damage = (t, a) => (t.typeId === "minecraft:player" ? 1 : a); let bad = 0;
const OPEN = new Set(["DIZZY", "LAUGH", "COOL", "STUN", "REEL", "PANT", "STUCK", "STUMBLE", "CHEW", "FETCH", "ANCHORED", "RUN", "CRACKED", "VOW", "TURN", "FACELESS", "HOLLOW", "BOW", "SPILL", "SNAP", "TRIP", "SHATTER", "DRAG", "DRAG2", "DUPED", "SPLIT", "STUCK", "BRACE", "SPRUNG", "OVER", "WIND", "REAR"]), STEP = new Set(["SIDE", "BACK", "NEAR"]);
for (const key of process.argv.slice(3)) for (const phase of [1, 2, 3]) {
  for (const e of [...all.values()]) e.remove(); const def = { key, name: "x", color: "", lv: 60, grade: "calamity", lines: {} }, boss = new Entity("rpg:" + key, 0, 0, 8000), p = new Entity("minecraft:player", 0, 5, 1000), c = { boss, def, target: p, dim: boss.dimension, st: { next: 0 } }; boss.health.currentValue = 2000;
  E.tick(c); const b = E.state(boss); b.phase = phase; const use = {}; let run = 0, dry = 0, worst = 0, free = 0, wins = 0, n = -1, total = 0; const T = 2400;
  tick(T, (t) => { if (t % 2 === 0) E.tick(c); p.health.currentValue = 1000; b.posture = b.postureMax;
    const o = boss.location, dx = p.location.x - o.x, dz = p.location.z - o.z, d = Math.hypot(dx, dz) || 1, want = 4 + 5 * Math.max(0, Math.sin(t / 130)), k = Math.max(-0.2, Math.min(0.2, want - d)); p.location = { x: p.location.x + dx / d * k + dz / d * 0.05, y: 0, z: p.location.z + dz / d * k - dx / d * 0.05 };
    if (b.cur && b.cur.n !== n) { n = b.cur.n; const id = b.cur.id; if (!STEP.has(id)) { use[id] = (use[id] ?? 0) + 1; total++; } }
    const open = b.vars.hide?.open || b.mode === "rec" || (b.mode === "idle" && !b.cur) || (b.cur && (OPEN.has(b.cur.id) || STEP.has(b.cur.id))); if (open) { free++; run++; if (run === 14) { wins++; dry = 0; } } else run = 0; if (run < 14) worst = Math.max(worst, ++dry); });
  const top = Object.entries(use).sort((x, y) => y[1] - x[1]), share = top[0][1] / total, line = `${key} ${phase}: open ${Math.round(100 * free / T)}% · ${(wins / (T / 1200)).toFixed(0)} chances a minute · at worst ${(worst / 20).toFixed(1)} s without · ${top.map(([a, x]) => a + " " + x).join(", ")}`, ok = free / T > 0.24 && worst < 260 && share < 0.4; if (!ok) bad++; console.log((ok ? "ok   " : "FAIL ") + line);
}
process.exit(bad ? 1 : 0);
