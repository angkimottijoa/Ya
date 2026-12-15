import { system, tick, rec, mkPlayer } from "@minecraft/server";
const [file, fn, T = "120"] = process.argv.slice(2);
const mod = await import("./scripts/" + file);
const p = mkPlayer({ x: 0, y: 0, z: 0 }, 0);
const ctx = { p, dmg: 10, power: 1, mulf: 1, mulx: 1, setCd() {}, onHit() {}, theme: undefined };
try { mod["__" + fn](ctx); } catch (e) { console.error("call:", e.message); }
const per = [];
tick(+T, (t) => {});
const byT = {}; for (const r of rec) { byT[r.t] = (byT[r.t] ?? 0) + (r.v.n ?? 1); }
const ids = {}; for (const r of rec) ids[r.id] = (ids[r.id] ?? 0) + (r.v.n ?? 1);
const tot = Object.values(byT).reduce((a, b) => a + b, 0), peak = Math.max(0, ...Object.values(byT));
console.log(JSON.stringify({ file, fn, calls: rec.length, particles: Math.round(tot), peakTick: Math.round(peak), ticks: Object.keys(byT).length, top: Object.entries(ids).sort((a, b) => b[1] - a[1]).slice(0, 8).map(([k, v]) => k.replace("rpg:", "") + ":" + Math.round(v)).join(" ") }));
import("fs").then((fs) => fs.writeFileSync(`out/${fn}.json`, JSON.stringify(rec)));
