// 영지 건물 — 빈 터마다 상점 · 은행 · 식료품점 · 가축상 가운데 하나를 짓는다. 수입은 접속 중 10분마다, 쉬는 동안은 정해진 시간까지 모여서 자동으로 들어온다.
//   상점: 그냥 두어도 번다.  식료품점: 밭 작물을 맡기면 비싸게 판다.  가축상: 목장 동물 수만큼 번다.  은행: 맡긴 골드에 이자가 붙고, 쉬는 동안 모이는 시간을 늘린다.
//   건물은 '몇 번 터' 에 묶인다. 성을 키우면 새 성의 같은 번호 터에 저절로 다시 선다.
import { world, system, BlockPermutation } from "@minecraft/server";
import { ActionFormData, ModalFormData } from "./forms.js";
import { data as pdata, addGold, msg } from "./player.js";
import { TIERS } from "./fief_data.js";
import PLANS from "./fief_build.js";

let F = null; export const bind = (api) => { F = api; };
export const KINDS = {
  shop:   { name: "상점",     max: 99, rate: [120, 200, 300, 420, 560],   say: "아무것도 안 해도 꾸준히 법니다" },
  grocer: { name: "식료품점", max: 2,  rate: [300, 500, 800, 1200, 1700], say: "밭 작물을 맡기면 팔아 줍니다" },
  drover: { name: "가축상",   max: 1,  rate: [150, 300, 500, 750, 1000],  say: "목장 동물이 많을수록 법니다" },
  bank:   { name: "은행",     max: 1,  rate: [0, 0, 0, 0, 0],             say: "맡긴 골드에 이자가 붙습니다" },
};
const COST = [1500, 3000, 6000, 12000, 25000], HEAD = 25, REST = 8, SAVE = [20000, 50000, 100000, 200000, 400000], PCT = .0025, HOUR = 3600000, EVERY = 600000;
const CROPS = { wheat: 3, carrot: 2, potato: 2, beetroot: 3, melon_slice: 1, pumpkin: 6, sugar_cane: 2, cocoa_beans: 2, nether_wart: 4, sweet_berries: 1 };
const BEASTS = [["chicken", "닭", 200], ["pig", "돼지", 400], ["sheep", "양", 500], ["cow", "소", 600], ["horse", "말", 3000]], BEAST = /^minecraft:(cow|sheep|pig|chicken|horse|donkey|mule|goat|rabbit|mooshroom|llama)$/;
const WAY = [[0, -1], [0, 1], [1, 0], [-1, 0]], FACE = ["north", "south", "east", "west"];
const comma = (n) => String(Math.floor(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","), G = (n) => `${comma(n)}골드`;
const cropOf = (id) => CROPS[String(id).replace("minecraft:", "")] ?? 0;
export const topLv = (r) => Math.min(5, Math.max(1, r.tier));
export const roomFor = (e) => KINDS.grocer.rate[e.lv - 1] * 12;
/** 오늘 붐비는 가게 (날마다 하나, 두 배) */
export const busy = (t = Date.now()) => ["shop", "grocer", "drover", "bank"][Math.floor((t + 9 * HOUR) / (24 * HOUR)) % 4];
const biz = (r) => (r.biz ??= []);
const herdOf = (r) => HEAD * Math.min(r.herd ?? 0, KINDS.drover.rate[4] / HEAD);

// ───────── 수입 ─────────
/** 건물마다 시간당 버는 골드. 같은 상점이 많을수록 뒤의 것은 조금 덜 번다 */
export function rates(r) {
  let n = 0; const b = busy();
  return biz(r).map((e) => {
    if (!e) return 0; let v = KINDS[e.k].rate[e.lv - 1];
    if (e.k === "shop") v *= Math.max(.5, 1 - .1 * n++); else if (e.k === "drover") v = Math.min(v, herdOf(r)); else if (e.k === "grocer") v = e.s > 0 ? v : 0; else v = Math.min(r.bank?.[r.owner] ?? 0, SAVE[e.lv - 1]) * PCT;
    return Math.round(v * (e.k === b ? 2 : 1));
  });
}
const rest = (r) => REST + (biz(r).find((e) => e?.k === "bank")?.lv ?? 0);
/** 지금까지 번 것을 준다 → 받은 골드 */
export function pay(k, p) {
  const r = F.rec(k), now = Date.now(); if (!biz(r).some(Boolean)) { r.t = now; return 0; }
  const h = Math.min(Math.max(0, now - (r.t ?? now)) / HOUR, rest(r)), v = rates(r), b = busy(); let sum = r.frac ?? 0;
  r.biz.forEach((e, i) => { if (!e) return; if (e.k !== "grocer") { sum += v[i] * h; return; } const x = e.k === b ? 2 : 1, sold = Math.min(e.s ?? 0, v[i] / x * h); e.s = (e.s ?? 0) - sold; if (e.s < 1) e.s = 0; sum += sold * x; });
  const n = Math.floor(sum + 1e-6); r.frac = sum - n; r.t = now; if (n > 0) addGold(p, n); F.save(); return n;
}
function count(k) {                               // 목장 동물 세기 (목장이 불려 와 있을 때만)
  const r = F.rec(k); if (!r.tier || r.job) return; const [P, B] = TIERS[r.tier].pen; for (const l of [[8, 0, 1], [P - 1, 0, B - 1], [8, 0, B - 1], [P - 1, 0, 1]]) { let b; try { b = F.dim().getBlock(F.W(k, l)); } catch {} if (!b) return; }
  try { const n = F.dim().getEntities({ location: F.W(k, [8, -1, 1]), volume: { x: P - 9, y: 12, z: B - 2 }, excludeTypes: ["minecraft:player", "rpg:npc"] }).filter((e) => BEAST.test(e.typeId)).length; if (n !== r.herd) { r.herd = n; F.save(); } } catch {}
}
system.runInterval(() => {
  for (const p of world.getAllPlayers()) try {
    const k = F.siteOfPlayer(p), r = k && F.rec(k); if (!r || r.owner !== p.id || !r.biz?.some(Boolean)) continue; count(k);
    const gone = Date.now() - (r.t ?? 0); if (gone < EVERY) continue; const n = pay(k, p); if (n > 0) msg(p, `§6[영지] §f${gone > 3 * EVERY ? "쉬는 동안 모인 수입" : "수입"} §6+${G(n)}`);
  } catch {}
}, 200);

// ───────── 터 ─────────
const around = (l, u, w) => { const n = WAY[l[3]]; return [l[0] - n[1] * u - n[0] * w, l[2] + n[0] * u - n[1] * w]; };
export function boxOf(l, lo = 0) { const a = around(l, -4, -1), b = around(l, 4, 8); return [Math.min(a[0], b[0]), l[1] + lo, Math.min(a[1], b[1]), Math.max(a[0], b[0]), l[1] + 14, Math.max(a[1], b[1])]; }
export function lotAt(t, l) { return t ? TIERS[t].lots.findIndex((v) => { const b = boxOf(v, -2); return l[0] >= b[0] && l[0] <= b[3] && l[1] >= b[1] && l[1] <= b[4] && l[2] >= b[2] && l[2] <= b[5]; }) : -1; }
export function again(r) { r.todo = [...(r.todo ?? []).filter((v) => v[0] !== "raise"), ...biz(r).flatMap((e, i) => (e ? [["raise", i]] : []))]; }          // 새 성에 건물 다시 세우기
const order = (k, ...v) => { const r = F.rec(k); (r.todo ??= []).push(v); F.save(); };
const tell = (r, t) => { const p = world.getAllPlayers().find((v) => v.id === r.owner); if (p) msg(p, t); };
/** 할 일 하나: 끝나면 부르는 쪽이 목록에서 지운다. 중간에 꺼지면 처음부터 다시 해도 같은 모양이 된다 */
export function* work(k, [op, a]) {
  const r = F.rec(k), T = TIERS[r.tier];
  if (op === "raise") {
    const l = T.lots[a]; if (!l) return; const b = boxOf(l), e = biz(r)[a], [ox, oz] = around(l, 0, 0); yield* F.readyBox(k, b);
    const out = around(l, 0, -3); for (const p of world.getAllPlayers()) { const h = F.at(p.location); if (h?.k === k && h.l[0] >= b[0] && h.l[0] <= b[3] && h.l[2] >= b[2] && h.l[2] <= b[5] && h.l[1] >= b[1] - 1 && h.l[1] <= b[4]) try { p.teleport(F.W(k, [out[0], l[1], out[1]], .5)); } catch {} }
    yield* F.salvage(k, b); F.fill(k, b, "minecraft:air"); yield;
    for (const s of PLANS[e?.k ?? "empty"][l[3]]) yield* F.draw(k, s, ox - 32, l[1] - 2, oz - 32, []);
    const d = around(l, 3, -1); F.dim().setBlockPermutation(F.W(k, [d[0], l[1], d[1]]), BlockPermutation.resolve("minecraft:lectern", { "minecraft:cardinal_direction": FACE[l[3]], powered_bit: false }));
  } else if (op === "haul") {
    const e = biz(r)[a]; if (e?.k !== "grocer") return; let got = 0; const cells = F.barrels(k); yield* F.readyBox(k, F.cellarBox(k));
    for (const c of cells) { let box; try { box = F.dim().getBlock(F.W(k, c))?.getComponent("minecraft:inventory")?.container; } catch {} if (box) got += take(box, e); yield; if ((e.s ?? 0) >= roomFor(e)) break; }
    tell(r, got ? `§6[영지] §f창고의 작물을 ${G(got)}어치 맡겼습니다` : "§7[영지] 창고에 맡길 작물이 없습니다");
  } else if (op === "beast") {
    yield* F.readyBox(k, [8, 0, 1, 12, 2, 5]); F.dim().spawnEntity(`minecraft:${a}`, F.W(k, [11, 0, 3], .5)); r.herd = (r.herd ?? 0) + 1;
  }
}
function take(box, e) {                           // 상자의 작물을 가게로 → 맡긴 값
  let got = 0;
  for (let i = 0; i < box.size; i++) { const it = box.getItem(i), v = it && cropOf(it.typeId); if (!v) continue; const n = Math.min(it.amount, Math.floor((roomFor(e) - (e.s ?? 0)) / v)); if (n < 1) continue; if (n === it.amount) box.setItem(i, undefined); else { it.amount -= n; box.setItem(i, it); } e.s = (e.s ?? 0) + n * v; got += n * v; }
  return got;
}

// ───────── 창 ─────────
const label = (r, e, v) => `§f${KINDS[e.k].name} §7Lv.${e.lv}${busy() === e.k ? " §e붐빔" : ""}\n§6시간당 ${comma(v)}골드`;
export const summary = (r) => { const n = biz(r).filter(Boolean).length, v = rates(r).reduce((a, b) => a + b, 0); return `§f건물 ${n}/${TIERS[r.tier].lots.length} §7· 시간당 §6${comma(v)}골드`; };
const ok = (p, k) => { const r = F.rec(k); if (r.owner !== p.id || !r.tier) return null; if (r.job) { msg(p, "§7[영지] 성을 다 지으면 할 수 있습니다."); return null; } return r; };
export async function openAll(p, k) {
  const r = ok(p, k); if (!r) return; const v = rates(r), f = new ActionFormData().title("§6건물"), n = TIERS[r.tier].lots.length;
  f.body(`${summary(r)}\n§e오늘은 ${KINDS[busy()].name}이 붐벼 두 배로 법니다\n§7접속하지 않아도 ${rest(r)}시간까지 모입니다`);
  for (let i = 0; i < n; i++) { const e = r.biz[i]; f.button(e ? label(r, e, v[i]) : `§7${i + 1}번 터\n§a비어 있음`); }
  f.button("뒤로"); const a = await f.show(p); if (a.canceled) return; return a.selection < n ? openLot(p, k, a.selection, true) : F.openMenu(p);
}
export async function openLot(p, k, i, all = false) {
  const r = ok(p, k); if (!r || i >= TIERS[r.tier].lots.length) return; const e = biz(r)[i], f = new ActionFormData().title(e ? `§6${KINDS[e.k].name} Lv.${e.lv}` : `§6${i + 1}번 터`), acts = [], add = (t, fn) => { f.button(t); acts.push(fn); }, gold = pdata(p).gold;
  if (!e) {
    f.body(`§f가진 골드 §6${comma(gold)}`);
    for (const [id, K] of Object.entries(KINDS)) { const n = r.biz.filter((v) => v?.k === id).length; if (n < K.max) add(`§f${K.name} §6${G(COST[0])}\n§7${K.say}`, () => sure(p, k, i, id)); }
  } else {
    const v = rates(r)[i], up = COST[e.lv], lines = [`§f시간당 §6${G(v)}`];
    if (e.k === "grocer") lines.push(`§f맡긴 작물 §e${comma(e.s ?? 0)} §7/ ${G(roomFor(e))}어치`); if (e.k === "drover") lines.push(`§f목장 동물 §e${r.herd ?? 0} §7/ ${KINDS.drover.rate[e.lv - 1] / HEAD}마리`);
    const mine = r.bank?.[p.id] ?? 0; if (e.k === "bank") lines.push(`§f맡긴 골드 §e${comma(mine)} §7/ ${comma(SAVE[e.lv - 1])}`, `§7이자 시간당 ${PCT * 100}%`); lines.push(`§f가진 골드 §6${comma(gold)}`); f.body(lines.join("\n"));
    if (e.k === "grocer") { add("§a가방의 작물 맡기기", () => { const n = settled(p, k, () => take(p.getComponent("minecraft:inventory").container, e)); msg(p, n ? `§6[영지] §f작물을 ${G(n)}어치 맡겼습니다` : "§7[영지] 가방에 맡길 작물이 없거나 가게가 가득 찼습니다"); }); add("§a창고의 작물 맡기기", () => { pay(k, p); order(k, "haul", i); }); }
    if (e.k === "drover") add("§a가축 들이기", () => beasts(p, k, i, all));
    if (e.k === "bank") { add("§a맡기기", () => move(p, k, i, 1)); if (mine) add("§a찾기", () => move(p, k, i, -1)); }
    if (e.lv < 5) add(e.lv < topLv(r) ? `§e키우기 §6${G(up)}\n§7Lv.${e.lv} → Lv.${e.lv + 1}` : "§8키우기\n§7성을 먼저 키워야 합니다", () => { if (e.lv >= topLv(r) || r.biz[i] !== e) return; if (pdata(p).gold < up) return msg(p, "§c[영지] 골드가 부족합니다"); settled(p, k, () => { addGold(p, -up); e.lv++; }); p.playSound("random.levelup"); msg(p, `§6[영지] §f${KINDS[e.k].name} Lv.${e.lv}`); return openLot(p, k, i, all); });
    add("§c허물기", () => raze(p, k, i));
  }
  add("뒤로", () => (all ? openAll(p, k) : null)); const a = await f.show(p); if (!a.canceled && ok(p, k)) return acts[a.selection]?.();
}
const settled = (p, k, fn) => { pay(k, p); const v = fn(); F.save(); return v; };
async function sure(p, k, i, id) {
  const r = F.rec(k), K = KINDS[id]; if (r.biz[i] || r.biz.filter((v) => v?.k === id).length >= K.max) return; if (pdata(p).gold < COST[0]) return msg(p, "§c[영지] 골드가 부족합니다");
  settled(p, k, () => { addGold(p, -COST[0]); while (r.biz.length < i) r.biz.push(null); r.biz[i] = { k: id, lv: 1 }; r.t = Date.now(); }); order(k, "raise", i); p.playSound("random.anvil_use"); msg(p, `§6[영지] §f${i + 1}번 터에 ${K.name}을 짓습니다`);
}
async function raze(p, k, i) {
  const r = F.rec(k), e = r.biz[i], back = Math.floor(COST.slice(0, e.lv).reduce((a, b) => a + b, 0) / 2);
  const a = await new ActionFormData().title("허물기").body(`§f${KINDS[e.k].name} Lv.${e.lv}\n§7들인 골드의 절반인 §6${G(back)}§7를 돌려받습니다.${e.k === "bank" && r.bank?.[p.id] ? "\n§7맡긴 골드도 모두 돌려받습니다." : ""}${e.s ? "\n§c맡긴 작물은 사라집니다." : ""}`).button("§c허물기").button("뒤로").show(p);
  if (a.canceled || a.selection !== 0 || !ok(p, k) || r.biz[i] !== e) return;
  settled(p, k, () => { let n = Math.floor(COST.slice(0, e.lv).reduce((x, y) => x + y, 0) / 2); if (e.k === "bank") { n += r.bank?.[p.id] ?? 0; if (r.bank) delete r.bank[p.id]; } addGold(p, n); r.biz[i] = null; }); order(k, "raise", i);
}
async function beasts(p, k, i, all) {
  const r = F.rec(k), e = r.biz[i], most = KINDS.drover.rate[e.lv - 1] / HEAD, f = new ActionFormData().title("가축 들이기").body(`§f목장 동물 §e${r.herd ?? 0} §7/ ${most}마리\n§f가진 골드 §6${comma(pdata(p).gold)}`); for (const b of BEASTS) f.button(`§f${b[1]}\n§6${G(b[2])}`);
  f.button("뒤로"); const a = await f.show(p); if (a.canceled || !ok(p, k) || r.biz[i] !== e) return; const b = BEASTS[a.selection]; if (!b) return openLot(p, k, i, all);
  const wait = (r.todo ?? []).filter((v) => v[0] === "beast").length; if ((r.herd ?? 0) + wait >= most) return msg(p, "§c[영지] 목장이 꽉 찼습니다"); if (pdata(p).gold < b[2]) return msg(p, "§c[영지] 골드가 부족합니다");
  settled(p, k, () => addGold(p, -b[2])); order(k, "beast", b[0]); msg(p, `§6[영지] §f목장에 ${b[1]} 한 마리가 들어옵니다`); return beasts(p, k, i, all);
}
async function move(p, k, i, way) {
  const r = F.rec(k), e = r.biz[i], a = await new ModalFormData().title(way > 0 ? "맡기기" : "찾기").textField(way > 0 ? `가진 골드 ${comma(pdata(p).gold)}` : `맡긴 골드 ${comma(r.bank?.[p.id] ?? 0)}`, "금액", "").show(p); if (!a || a.canceled || !ok(p, k) || r.biz[i] !== e) return;
  const have = r.bank?.[p.id] ?? 0, n = Math.min(Number(String(a.formValues[0]).replace(/[,\s]/g, "")), way > 0 ? Math.min(pdata(p).gold, SAVE[e.lv - 1] - have) : have); if (!Number.isInteger(n) || n < 1) return msg(p, "§7[영지] 옮길 금액이 없습니다");
  settled(p, k, () => { (r.bank ??= {})[p.id] = have + way * n; addGold(p, -way * n); }); msg(p, `§6[영지] §f은행에 ${way > 0 ? "맡겼습니다" : "맡긴 골드를 찾았습니다"} §6${G(n)}`); return openLot(p, k, i);
}
