import { world, system, Player, Entity, tick, COUNT, TIME, ERR, ctl, ItemStack } from "@minecraft/server";
const [,, pack, np = "1", nm = "25", T = "600", where = "0,0"] = process.argv; const N = +T;
console.warn = () => {}; const L0 = console.log; console.log = () => {};
const a = performance.now(); await import(`./${pack}/main.js`); const load = performance.now() - a;
const d = world.getDimension("overworld"), [X, Z] = where.split(",").map(Number); await tick(5);
for (const s of ["worldInitialize", "startup"]) { try { world.beforeEvents[s].fire({ itemComponentRegistry: { registerCustomComponent() {} }, blockComponentRegistry: { registerCustomComponent() {} }, itemComponentRegistry_: 0, customCommandRegistry: { registerCommand() {}, registerEnum() {} } }); } catch {} }
const ps = []; for (let i = 0; i < +np; i++) { const p = new Player("p" + i, d, { x: X + i * 3, y: 0, z: Z }); p._inv.items[0] = new ItemStack("rpg:jt_warrior"); p._max = p._hp = 100; d._e.add(p); ps.push(p); world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); }
const kinds = ["m_goblin_grunt", "m_frost_wolf", "m_bandit", "m_bone_golem", "m_elf_archer", "m_drake"]; for (let i = 0; i < +nm; i++) { const e = new Entity("rpg:" + kinds[i % 6], d, { x: X + 6 * Math.cos(i), y: 0, z: Z + 6 * Math.sin(i * 1.7) + 4 }, ["rpg_mob", "monster", "mob"]); d._e.add(e); world.afterEvents.entitySpawn.fire({ entity: e, cause: "Spawned" }); }
await tick(400); ctl.on = true;
const Ts = await tick(N, t => { ps.forEach((p, i) => { p._l.x += 0.15 * Math.cos(t / 60 + i); p._l.z += 0.15 * Math.sin(t / 60 + i); p._yaw = (t * 2) % 360; }); });
ctl.on = false; console.log = L0;
const s = [...Ts].sort((a, b) => a - b); console.log(`== ${pack} players ${np} mobs ${nm}: load ${load.toFixed(0)} ms; per tick avg ${(Ts.reduce((a, b) => a + b, 0) / N).toFixed(3)} p95 ${s[N * .95 | 0].toFixed(3)} max ${s[N - 1].toFixed(3)} ms; heap ${(process.memoryUsage().heapUsed / 1e6).toFixed(0)} MB`);
let tot = 0; const by = new Map(), kind = new Map(); for (const [k, v] of COUNT) { tot += v; const m = k.split(" @ ")[1].replace(/:\d+$/, ""), w = k.split(" @ ")[0]; by.set(m, (by.get(m) ?? 0) + v); kind.set(w, (kind.get(w) ?? 0) + v); }
const top = (M, n) => [...M].sort((a, b) => b[1] - a[1]).slice(0, n).map(([k, v]) => `${(v / N).toFixed(2)}  ${k}`).join("\n");
console.log("engine calls per tick", (tot / N).toFixed(1)); console.log("-- modules\n" + top(by, 22)); console.log("-- calls\n" + top(kind, 24)); console.log("-- sites\n" + top(COUNT, 40));
console.log("-- time\n" + [...TIME].sort((a, b) => b[1].ms - a[1].ms).slice(0, 24).map(([k, v]) => `${(v.ms / N).toFixed(4)} ms/tick max ${v.max.toFixed(2)} n ${v.n}  ${k}`).join("\n"));
console.log("-- errors\n" + [...ERR].slice(0, 12).map(([k, v]) => v + " " + k.slice(0, 260)).join("\n")); process.exit(0);
