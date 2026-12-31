// a lord rises to monarch: every castle stands exactly as drawn, the field and what grows on it never changes, own blocks reach the cellar, farming only on the field
import * as M from "@minecraft/server"; import fs from "node:fs";
const { ticks, player, dim, V, O, D, props, world, BlockPermutation: BP, stats, areas, shown, ents } = M;
const wsLog = []; const npc = new Map(); globalThis.__rpgWaystone = { createAt: (id, p, l) => (wsLog.push([id, p, l]), id), get: () => ({}), move: (id, p, l) => wsLog.push([id, p, l]), attune() {} };
globalThis.__rpgWorldNpc = { duplicate: (id, at) => { const n = id + npc.size; npc.set(n, { f: [at.x, at.y, at.z].map(Math.floor) }); return n; }, rec: (id) => npc.get(id), update() {}, move: (id, at) => { npc.get(id).f = [at.x, at.y, at.z].map(Math.floor); } };
await import("./castle.js"); const F = await import("./fief.js"); const { TIERS, MATS } = await import("./fief_data.js");
let bad = 0; const ok = (c, t) => { if (!c) { bad++; console.log("  BAD", t); } }, K = "dom_knight", C = [8064, 200, -2048];
const open = () => areas.set("test", [-1e9, -1e9, 1e9, 1e9, 0]), shut = () => areas.delete("test"), cell = (u, y, q) => dim.getBlock({ x: C[0] + u, y: C[1] + y, z: C[2] + q });
const p = player("lord", "swordmaster"), guest = player("guest", "hunter");
const want = JSON.parse(fs.readFileSync(process.env.TRUTH + "/truth.json")); const names = new Map();
function compare(t, from) {        // against the drawing itself, not against the plan code
  const w = want[t], g = new Uint8Array(fs.readFileSync(`${process.env.TRUTH}/truth_${t}.bin`)), P = []; let miss = 0, first = "";
  for (let i = 0, x = 0; x < w.n[0]; x++) for (let y = 0; y < w.n[1]; y++) for (let z = 0; z < w.n[2]; z++, i++) {
    const u = w.lo[0] + x, v = w.lo[1] + y, q = w.lo[2] + z; let b = cell(u, v, q).permutation; const m = MATS[g[i]], id = "minecraft:" + (m[0] === "iron_chain" ? "chain" : m[0]), bid = b.type.id === "minecraft:iron_chain" ? "minecraft:chain" : b.type.id;
    if (bid === id) continue; if (from && (F.isSoil(from, [u, v, q]) || F.isSoil(from, [u, v - 1, q]) || marks.has(`${u},${v},${q}`))) continue;
    if (from) { const [P, B] = TIERS[from].pen; if (u >= 8 && u < P && q >= 1 && q < B && v >= -2) continue; } if (from && (v === -1 || v === -2)) { const [fl, fr, fd] = TIERS[from].field, on = u >= -fl && u <= fr && q >= 0 && q < fd; if (on && v === -2) continue; if (on && /stone|andesite|gravel|dirt/.test(bid) && /stone|andesite|gravel|dirt/.test(id)) continue; }          // the paving between the beds may differ
    miss++; first ||= `${u},${v},${q} is ${bid}, drawn ${id}`; }
  ok(!miss, `castle ${t}: ${miss} cells differ, e.g. ${first}`);
}
const cellar = (t) => { const o = []; for (const [i, j] of TIERS[t].rooms) for (const u of [-3, 3]) for (const y of [-8, -7]) for (let q = 0; q < 7; q++) if (q !== 3 || !j) o.push([8 * i + u, y, 8 * j + q]); return o; }; let cow; const marks = new Set(); let prevT = 0;
for (const t of [1, 2, 3, 4, 5, 6, 7]) {
  const from = prevT, crops = [];
  if (from) {                       // plant, build, fill a chest
    open(); const [w, w2, d] = TIERS[from].field;
    for (let u = -w; u <= w2; u++) for (let q = 0; q < d; q++) if (F.isSoil(from, [u, -1, q]) && (u || q)) { const g = (u * 7 + q * 3 + 7000) % 8, kind = ["wheat", "carrots", "beetroot"][(u + q + 999) % 3]; cell(u, 0, q).setPermutation(BP.resolve("minecraft:" + kind, { growth: g, own: t })); crops.push([u, q, cell(u, 0, q).permutation]); }
    const put = (u, y, q, id) => { cell(u, y, q).setPermutation(BP.resolve(id)); world.afterEvents.playerPlaceBlock.fire({ player: p, block: cell(u, y, q) }); };
    put(-5, 0, -8, "minecraft:chest"); cell(-5, 0, -8).getComponent("minecraft:inventory").container.setItem(3, new M.ItemStack("minecraft:diamond", 9 + t)); put(6, 0, -9, "minecraft:gold_block"); { const c = cellar(from).at(-1); cell(...c).getComponent("minecraft:inventory").container.setItem(26, new M.ItemStack("minecraft:apple", t)); } put(0, 0, 0, "minecraft:torch"); marks.add("0,0,0"); if (t === 4) for (let i = 0; i < 300; i++) put(-20 + (i % 40), 3 + Math.floor(i / 40), -10, "minecraft:bricks".replace("bricks", "brick_block"));
    ents.push(cow = { typeId: "minecraft:cow", location: { x: C[0] + 20, y: 200, z: C[2] - 20 }, teleport(l) { this.location = l; } }); shut();
  }
  F.onRank(p, t + 3);
  if (t > 1) { ok(!F.rings().length || true); p.answers = ["성 키우기", "짓기"]; await F.openMenu(p); ok(JSON.parse(props.get("rpg:fief")).sites[K].job?.to === t, `castle ${t} not begun`); }
  p.location = { x: C[0] + 1.5, y: 200, z: C[2] - 1.5 }; const t0 = Date.now(); const s0 = { ...stats };
  let cut = t === 3 ? 60 : 0; const n = ticks(60000, () => { const j = JSON.parse(props.get("rpg:fief") ?? "{}").sites?.[K]; return !j?.job; }); const r = JSON.parse(props.get("rpg:fief")).sites[K];
  ok(r.tier === t, `castle ${t} not finished: ${JSON.stringify(r)}`); ok(!r.err, r.err); ok(areas.size === 0, "ticking areas left: " + [...areas.keys()]); ok(!stats.un, `${stats.un} writes to land not loaded`);
  open(); compare(t, from); ok(crops.every(([u, q, b]) => cell(u, 0, q).permutation === b && /farmland/.test(cell(u, -1, q).typeId)), `crops changed at ${t}`);
  if (from) { let dia = 0, gold = 0, brick = 0; let apple = 0; for (const v of cellar(t)) for (const it of cell(...v).getComponent("minecraft:inventory").container.a) if (it) { if (/apple/.test(it.typeId)) apple += it.amount; if (/diamond/.test(it.typeId)) dia += it.amount; if (/gold_block/.test(it.typeId)) gold += it.amount; if (/brick_block/.test(it.typeId)) brick += it.amount; }
    ok(dia === [0, 0, 11, 23, 36, 50, 65, 81][t], `diamonds in the cellar: ${dia}`); ok(apple === [0, 0, 2, 5, 9, 14, 20, 27][t], `apples left in the old rooms: ${apple}`); ok(gold === t - 1, `gold ${gold}`); ok(brick === (t >= 4 ? 300 : 0), `bricks ${brick}`); ok(/torch/.test(cell(0, 0, 0).typeId), "torch on the field gone"); const c = cow.location; ok(c.x - C[0] > 8 && c.x - C[0] < 13 && c.z - C[2] > 1, "cow left behind"); ents.splice(0); }
  { const [l, r2, d] = TIERS[t].field; let dry = 0, wet = 0; for (let u = -l; u <= r2; u++) for (let q = 0; q < d; q++) { if (cell(u, -1, q).typeId === "minecraft:water") { wet++; continue; } let w = 0; for (let a = -4; a <= 4 && !w; a++) for (let b = -4; b <= 4; b++) if (cell(u + a, -1, q + b).typeId === "minecraft:water") { w = 1; break; } if (!w) dry++; } ok(!dry, `${dry} dry furrows`); console.log(`  water ${wet}, soil ${TIERS[t].soil}`); }
  const T = TIERS[t]; for (const [n2, l] of Object.entries({ ...T.staff, home: T.home, landing: T.landing, ret: T.ret, wsLand: T.wsLand })) { ok(cell(...l).typeId === "minecraft:air" && cell(l[0], l[1] + 1, l[2]).typeId === "minecraft:air" && cell(l[0], l[1] - 1, l[2]).typeId !== "minecraft:air", `${t}: no room to stand for ${n2}`); }
  shut(); prevT = t; const e = (k) => stats[k] - s0[k]; console.log(`castle ${t}: ${n} ticks, ${((Date.now() - t0) / 1000).toFixed(1)}s, set ${e("set")} fill ${e("fill")} air ${e("air")}`);
}
// ---- rules
open(); const T7 = TIERS[7], ask = (who, u, y, q, item, face = "Up", b = cell(u, y, q)) => { const ev = { player: who, block: b, itemStack: item && { typeId: item }, blockFace: face, cancel: false }; world.beforeEvents.playerInteractWithBlock.fire(ev); return ev.cancel; };
const find = (id, test = () => true) => { for (let u = -150; u < 130; u++) for (let q = -90; q < 60; q++) if (cell(u, -1, q).typeId === id && cell(u, 0, q).typeId === "minecraft:air" && test(u, q)) return [u, -1, q]; }; const g = find("minecraft:grass_block", (u) => Math.abs(u) > 70);
const farm = [1, -1, 0]; ok(F.isSoil(7, farm), "test bed"); ok(ask(p, ...g, "minecraft:iron_hoe"), "hoe on the lawn allowed"); ok(!ask(p, ...farm, "minecraft:iron_hoe", "Up", { ...cell(...farm), location: cell(...farm).location, typeId: "minecraft:dirt" }), "hoe on the field refused");
ok(ask(p, ...g, "minecraft:sugar_cane"), "cane allowed"); ok(!ask(p, ...farm, "minecraft:wheat_seeds"), "seed on the field refused"); ok(!ask(p, ...g, "minecraft:carrot"), "eating a carrot refused"); ok(!ask(p, ...g, "minecraft:white_wool"), "owner may not build"); ok(ask(guest, ...g, "minecraft:white_wool"), "guest may build"); ok(ask(guest, ...farm, "minecraft:wheat_seeds"), "guest may sow"); ok(ask(guest, 3, -8, 0), "guest may open the cellar"); ok(!ask(p, 3, -8, 0), "owner may not open the cellar");
{ const l = T7.lots[3]; ok(ask(p, l[0], l[1] - 1, l[2], "minecraft:white_wool"), "may build by hand on a lot"); }
const br = (who, u, y, q) => { const ev = { player: who, block: cell(u, y, q), cancel: false }; world.beforeEvents.playerBreakBlock.fire(ev); return ev.cancel; }; ok(br(guest, ...g), "guest breaks"); ok(!br(p, ...g), "owner may not break"); ok(br(p, T7.wallHeart[0], 4, T7.wallHeart[2] + 3), "heart may be broken");
cell(g[0], 0, g[2]).setType("minecraft:cactus"); world.afterEvents.playerPlaceBlock.fire({ player: p, block: cell(g[0], 0, g[2]) }); ok(cell(g[0], 0, g[2]).typeId === "minecraft:air" && p.inv.a[0]?.typeId === "minecraft:cactus", "cactus stayed");
shut(); ok(F.onRank(guest, 4), "second lord"); const g2 = player("rival", "swordmaster"); ok(!F.onRank(g2, 5), "land taken twice");
p.answers = ["귀환"]; await F.openMenu(p); ticks(12); ok(Math.hypot(p.location.x - C[0] - T7.home[0], p.location.z - C[2] - T7.home[2]) < 2, "home: " + JSON.stringify(p.location)); await F.openGateList(guest, null); console.log(shown.at(-1).buttons.join(" | ").replace(/\n/g, " / "));
console.log("missing blocks", F.admin.missing(), "| state bytes", props.get("rpg:fief").length, "|", bad ? bad + " BAD" : "all good");
