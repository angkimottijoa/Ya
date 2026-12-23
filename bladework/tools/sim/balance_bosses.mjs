// What the blows of bosses still on the old skill table cost, in % of max health (boss2.js old + cap). Run in the folder boss2_setup.sh makes: node balance_bosses.mjs
import { system, tick, Entity } from "@minecraft/server"; import { readFileSync } from "fs";
const B2 = await import("./scripts/boss2.js"); const E = globalThis.__boss2; let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const s = readFileSync("dboss_table.js", "utf8"), D = JSON.parse(s.slice(s.indexOf("["), s.lastIndexOf("]") + 1));
const blow = (def, base, enraged = false) => { const boss = new Entity("rpg:" + def.key, 0, 0, 1e5), p = new Entity("minecraft:player", 3, 0, 5000); boss.addTag("rpg_b2"); B2.b2Init(boss, def);
  const raw = E.old({ boss, def, st: { enraged } }, p, base), out = E.cap(boss, p, raw * 1.1, 5000) / 50; boss.remove(); p.remove(); return out; };
for (const d of D) { const def = { key: d.key, lv: d.lv, grade: d.grade, name: d.name, color: "" }, b = d.skills.map(x => x.dmg).filter(Boolean).map(x => blow(def, x)), u = d.ult.dmg ? blow(def, d.ult.dmg, true) : 0, m = b.reduce((a, x) => a + x, 0) / b.length;
  ok(m > 6 && m < 18 && Math.max(...b) < 24 && u < 45.1, `${d.lv} ${d.key}: ${b.map(x => x.toFixed(1)).join(" ")} | ultimate ${u.toFixed(1)}${d.ult.waves ? " x " + d.ult.waves : ""}`); }
for (const [k, g, lv] of [["bandit_chief", "normal", 13], ["cheongryong", "divine", 99], ["heukryong", "calamity", 120]]) ok(true, `${k}: 8 -> ${blow({ key: k, lv, grade: g }, 8).toFixed(1)}, 60 -> ${blow({ key: k, lv, grade: g }, 60).toFixed(1)}, 150 -> ${blow({ key: k, lv, grade: g }, 150).toFixed(1)}`);
ok(E.old({ boss: new Entity("rpg:m_x", 0, 0, 100), def: { key: "mob_x" } }, null, 50) === null, "a common monster's skill keeps its own number");
console.log(fails ? fails + " failed" : "all passed");
