// 영지 · 플레이어 성 — 영주(1)부터 군주(7)까지 작위마다 성 한 채. 밭은 늘 같은 자리에 있고 단계마다 바깥으로만 넓어진다.
//   기준점 = 밭 앞줄 한가운데 (u 동쪽 · y 땅 위 · q 본성 반대쪽). 성은 이 점을 두고 바뀌므로 심어 둔 작물은 그대로 남는다.
//   키우기: 헐기(직접 놓은 블록 · 상자 속 물건은 밭 지하 창고로) → 쌓기(아래에서 위로) → 물 · 흙 · 등불. 64칸 타일마다 저장해서 중간에 꺼도 이어진다.
//   농사는 밭에서만. 예전 하늘 섬(castle.js)은 그대로 남고 관문에서 계속 갈 수 있다.
import { world, system, BlockPermutation, BlockVolume, BlockTypes, ItemStack } from "@minecraft/server";
import { ActionFormData } from "./forms.js";
import { CASTLE_SITES, GATES } from "./castle_data.js";
import { data as pdata, isAdmin, notify, msg } from "./player.js";
import { lineOf } from "./classlock.js";
import { MATS, TIERS } from "./fief_data.js";
import P1 from "./fief_plan_1.js"; import P2 from "./fief_plan_2.js"; import P3 from "./fief_plan_3.js"; import P4 from "./fief_plan_4.js"; import P5 from "./fief_plan_5.js"; import P6 from "./fief_plan_6.js"; import P7 from "./fief_plan_7.js";

const PLAN = [null, P1, P2, P3, P4, P5, P6, P7];
export const NAMES = ["빈 땅", "영주의 목책성", "남작의 돌성", "자작의 해자성", "백작의 쌍탑성", "후작의 이중성", "공작의 삼중성", "군주의 왕성"];
const TITLE = ["", "영주", "남작", "자작", "백작", "후작", "공작", "군주"];
const KEY = "rpg:fief", OVER = "minecraft:overworld", Y0 = 200, MS = 8, HOME_CD = 300, CAP = 12000, PER = 6000;
const ANCHOR = Object.fromEntries(Object.keys(CASTLE_SITES).map((k, i) => [k, [8064 + (i % 4) * 704, Y0, i < 4 ? -2048 : 2048]]));

// ───────── 영지마다 다른 돌 · 깃발 ─────────
const fam = (brick, cob, fine, bst, bsl, bw, fst = bst, fsl = bsl) => ({
  stone_bricks: brick, cracked_stone_bricks: brick, mossy_stone_bricks: brick, tuff_bricks: brick, cobblestone: cob, mossy_cobblestone: cob, andesite: cob, tuff: cob, stone: cob, granite: cob,
  polished_andesite: fine, smooth_stone: fine, polished_diorite: fine, calcite: fine, quartz_bricks: fine, stone_brick_stairs: bst, stone_stairs: bst, polished_andesite_stairs: fst, polished_diorite_stairs: fst,
  stone_brick_slab: bsl, cobblestone_slab: bsl, polished_andesite_slab: fsl, polished_diorite_slab: fsl, quartz_slab: fsl, stone_brick_wall: bw, andesite_wall: bw, diorite_wall: bw });
export const LOOK = {
  dom_knight: {}, dom_snow: { grass_block: "snow", moss_block: "snow", azalea_leaves: "spruce_leaves", dark_oak_leaves: "spruce_leaves" },
  dom_river: fam("tuff_bricks", "tuff", "polished_tuff", "tuff_brick_stairs", "tuff_brick_slab", "tuff_brick_wall", "polished_tuff_stairs", "polished_tuff_slab"),
  dom_port: { ...fam("polished_diorite", "diorite", "calcite", "polished_diorite_stairs", "polished_diorite_slab", "diorite_wall"), stone: "stone", tuff: "andesite", andesite: "andesite" },
  dom_desert: fam("cut_sandstone", "sandstone", "smooth_sandstone", "sandstone_stairs", "sandstone_slab", "sandstone_wall", "smooth_sandstone_stairs", "smooth_sandstone_slab"),
  dom_miner: fam("deepslate_bricks", "cobbled_deepslate", "polished_deepslate", "deepslate_brick_stairs", "deepslate_brick_slab", "deepslate_brick_wall", "polished_deepslate_stairs", "polished_deepslate_slab"),
  dom_island: { ...fam("end_bricks", "end_stone", "smooth_sandstone", "end_brick_stairs", "end_stone_brick_slab", "end_stone_brick_wall", "smooth_sandstone_stairs", "smooth_sandstone_slab"), stone: "stone", tuff: "sandstone", andesite: "sandstone" },
  dom_volcano: fam("polished_blackstone_bricks", "blackstone", "polished_blackstone", "polished_blackstone_brick_stairs", "polished_blackstone_brick_slab", "polished_blackstone_brick_wall", "polished_blackstone_stairs", "polished_blackstone_slab"),
};
const NEWER = { iron_chain: "chain" };          // 판올림으로 이름이 바뀐 블록
export const missing = new Set();
const perms = new Map();
function permsOf(site) {
  let a = perms.get(site); if (a) return a;
  const L = LOOK[site] ?? {}, wool = `${CASTLE_SITES[site].color}_wool`;
  a = MATS.map(([id, st]) => {
    const want = id === "red_wool" ? wool : L[id] ?? id;
    for (const [n, s] of [[want, st], [NEWER[want], st], [id, st], [want, {}], [id, {}], ["stone_bricks", {}]]) if (n) try { return BlockPermutation.resolve(`minecraft:${n}`, s); } catch { missing.add(n); }
    return BlockPermutation.resolve("minecraft:stone");
  });
  perms.set(site, a); return a;
}

// ───────── 저장 ─────────
let ST = null;
function load() { if (!ST) { try { ST = JSON.parse(world.getDynamicProperty(KEY) ?? "{}"); } catch { ST = {}; } ST.sites ??= {}; } return ST; }
const save = () => { try { world.setDynamicProperty(KEY, JSON.stringify(ST)); } catch {} };
function rec(k) { const s = load().sites; const r = s[k] ??= { owner: null, ownerName: null, tier: 0, allow: 0, job: null }; r.staff ??= {}; r.visitors ??= []; return r; }
const dim = () => world.getDimension(OVER);
const base = (k) => rec(k).at ?? ANCHOR[k];
const W = (k, l, mid = 0) => { const c = base(k); return { x: c[0] + l[0] + mid, y: c[1] + l[1], z: c[2] + l[2] + mid }; };
const cmd = (c) => { try { return (dim().runCommand(c)?.successCount ?? 1) > 0; } catch { return false; } };
const online = (id) => world.getAllPlayers().find((p) => p.id === id);

// 직접 놓은 블록 자리 (다섯 글자씩)
const A64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_", N64 = new Uint8Array(128); for (let i = 0; i < 64; i++) N64[A64.charCodeAt(i)] = i;
const made = new Map(), dirty = new Set();
const pack = (l) => { let n = ((l[0] + 512) * 512 + (l[1] + 128)) * 1024 + (l[2] + 512), s = ""; for (let i = 0; i < 5; i++) { s = A64[n % 64] + s; n = Math.floor(n / 64); } return s; };
const unpack = (s) => { let n = 0; for (let i = 0; i < 5; i++) n = n * 64 + N64[s.charCodeAt(i)]; const q = n % 1024; n = Math.floor(n / 1024); return [Math.floor(n / 512) - 512, (n % 512) - 128, q - 512]; };
function madeOf(k) {
  let m = made.get(k); if (m) return m; m = new Set();
  for (let i = 0; i < CAP / PER; i++) { let s = ""; try { s = world.getDynamicProperty(`${KEY}_b_${k}_${i}`) ?? ""; } catch {} for (let j = 0; j + 5 <= s.length; j += 5) m.add(s.slice(j, j + 5)); }
  made.set(k, m); return m;
}
function flush() { for (const k of dirty) { const a = [...madeOf(k)]; for (let i = 0; i < CAP / PER; i++) { const s = a.slice(i * PER, (i + 1) * PER).join(""); try { world.setDynamicProperty(`${KEY}_b_${k}_${i}`, s || undefined); } catch {} } } dirty.clear(); }
system.runInterval(flush, 60);

// ───────── 누구의 영지인가 ─────────
let OLD = null; export const setOld = (o) => { OLD = o; };
const siteOfClass = (cls) => Object.keys(CASTLE_SITES).find((k) => CASTLE_SITES[k].cls === cls) ?? null;
export function siteOfPlayer(p) {
  for (const [k, r] of Object.entries(load().sites)) if (r.owner === p.id) return k;
  const o = OLD?.siteOfPlayer?.(p); if (o) return o;
  try { const c = lineOf(pdata(p)); return c ? siteOfClass(c) : null; } catch { return null; }
}
const ownerOf = (k) => { const r = rec(k); if (r.owner) return [r.owner, r.ownerName]; const o = OLD?.rec?.(k); return o?.owner ? [o.owner, o.ownerName] : null; };
export function onRank(p, rankTier) {
  const t = Math.min(7, Math.round(rankTier) - 3); if (t < 1) return false;
  const k = siteOfPlayer(p); if (!k) { try { msg(p, "§7[영지] 직업(정체)을 고르면 고향 영지가 정해집니다."); } catch {} return false; }
  const o = ownerOf(k), r = rec(k);
  if (o && o[0] !== p.id) { try { msg(p, `§c[영지] ${CASTLE_SITES[k].name} 은(는) 이미 ${o[1]} 의 영지입니다.`); } catch {} return false; }
  r.owner = p.id; r.ownerName = p.name;
  if (t > r.allow) {
    r.allow = t;
    if (!r.tier && !r.job) { begin(k, t); try { notify(p, `§6§l[영지] §r§f${CASTLE_SITES[k].name} 에 §e${NAMES[t]}§f 을 짓기 시작했습니다. §7몇 분 뒤 다 지으면 알려 드립니다.`); } catch {} }
    else try { notify(p, `§6§l[영지] §r§f성을 §e${NAMES[t]}§f 으로 키울 수 있습니다. §7메뉴 › 내 영지`); } catch {}
  }
  save(); return true;
}

// ───────── 자리 ─────────
const inBox = (l, b) => l[0] >= b[0] && l[0] <= b[3] && l[1] >= b[1] && l[1] <= b[4] && l[2] >= b[2] && l[2] <= b[5];
const CELLAR = [-4, -10, -3, 4, -3, 7], SHAFT = [0, -8, -2, 0, -1, -2], STRIP = [-3, -2, -3, 3, 3, -1], STAND = [1, 0, -2];
const TOP = 119;
const fieldBox = (t, m = 0) => { const [w, D] = TIERS[t].field; return [-w - m, -2 - (m ? 1 : 0), -m, w + m, TOP, D - 1 + m]; };
export function isSoil(t, l) { if (!t) return false; const [w, D] = TIERS[t].field, [u, y, q] = l; if (y !== -1 || Math.abs(u) > w || q < 0 || q >= D) return false; const v = (((u + 5) % 10) + 10) % 10 - 5; return v !== -5 && v !== 0 && q % 14 !== 13; }
function span(k) { const r = rec(k), a = [r.tier, r.job?.to ?? 0].filter(Boolean); if (!a.length) return null; const lo = [0, 1, 2].map((i) => Math.min(...a.map((t) => TIERS[t].lo[i]))), hi = [0, 1, 2].map((i) => Math.max(...a.map((t) => TIERS[t].hi[i]))); return [lo, hi]; }
/** 이 자리가 어느 영지 안인가 → { k, r, l: 기준점에서 잰 칸 } */
export function at(L) {
  if (Math.abs(L.x) < 5000 && Math.abs(L.z) < 5000) return null;
  for (const k of Object.keys(load().sites)) {
    const s = span(k); if (!s) continue; const c = base(k), l = [Math.floor(L.x) - c[0], Math.floor(L.y) - c[1], Math.floor(L.z) - c[2]];
    if (l[0] >= s[0][0] - 4 && l[0] <= s[1][0] + 4 && l[2] >= s[0][2] - 4 && l[2] <= s[1][2] + 4) return { k, r: ST.sites[k], l };
  }
  return null;
}

// ───────── 공사 ─────────
function minus(b, keeps, i = 0) {                 // 상자에서 남겨 둘 상자들을 뺀 나머지
  for (; i < keeps.length; i++) {
    const k = keeps[i]; if (b[0] > k[3] || b[3] < k[0] || b[1] > k[4] || b[4] < k[1] || b[2] > k[5] || b[5] < k[2]) continue;
    const out = [], c = [...b];
    for (const a of [1, 0, 2]) { if (c[a] < k[a]) { const n = [...c]; n[a + 3] = k[a] - 1; out.push(...minus(n, keeps, i + 1)); c[a] = k[a]; } if (c[a + 3] > k[a + 3]) { const n = [...c]; n[a] = k[a + 3] + 1; out.push(...minus(n, keeps, i + 1)); c[a + 3] = k[a + 3]; } }
    return out;
  }
  return [b];
}
export function begin(k, to) { const r = rec(k); if (r.job) return false; r.job = { to, from: r.tier, ph: 0, i: 0 }; delete r.err; save(); return true; }
const tilesOf = (lo, hi) => { const out = []; for (let a = Math.floor(lo[0] / 64); a <= Math.floor(hi[0] / 64); a++) for (let b = Math.floor(lo[2] / 64); b <= Math.floor(hi[2] / 64); b++) out.push([a, b]); return out; };
const nearFirst = (a) => a.map((v, i) => [Math.hypot(v[0] + .5, v[1] + .5), i, v]).sort((x, y) => x[0] - y[0] || x[1] - y[1]).map((v) => v[2]);
const plans = new Map();
export const planOf = (t) => { let p = plans.get(t); if (!p) plans.set(t, p = nearFirst(PLAN[t])); return p; };
let area = "";
function openArea(k, a, b) {
  const c = base(k), id = `${k}:${a}:${b}`; if (area === id) return; area = id;
  cmd("tickingarea remove rpgfief"); cmd(`tickingarea add ${c[0] + a * 64} 0 ${c[2] + b * 64} ${c[0] + a * 64 + 63} 0 ${c[2] + b * 64 + 63} rpgfief true`);
}
function closeAreas() { cmd("tickingarea remove rpgfief"); cmd("tickingarea remove rpgfief_field"); area = ""; }
function* ready(k, a, b) {
  openArea(k, a, b); const c = base(k), r = rec(k);
  for (let n = 0; ; n++) {
    let ok = true; for (const [x, z] of [[0, 0], [63, 0], [0, 63], [63, 63], [32, 32]]) { try { if (!dim().getBlock({ x: c[0] + a * 64 + x, y: c[1], z: c[2] + b * 64 + z })) ok = false; } catch { ok = false; } }
    if (ok) { if (r.err) { delete r.err; save(); } return; }
    if (n === 1200) { r.err = "땅을 불러오지 못하고 있습니다"; save(); }
    if (n % 600 === 599) { area = ""; openArea(k, a, b); }
    yield "tick";
  }
}
/** 지하 창고 통들에 넣기. 남으면 false */
function stash(k, stack) {
  let left = stack;
  for (const u of [-3, 3]) for (const y of [-8, -7]) for (let q = 0; q < 7; q++) { let c = null; try { c = dim().getBlock(W(k, [u, y, q]))?.getComponent("minecraft:inventory")?.container; } catch {} if (!c) continue; left = c.addItem(left); if (!left) return null; }
  return left;
}
const AIR = "minecraft:air";
function* pickUp(k, code) {                       // 직접 놓은 블록 하나를 창고로
  const m = madeOf(k), l = unpack(code); let b; try { b = dim().getBlock(W(k, l)); } catch {} if (!b) return;
  if (b.typeId !== AIR && !b.isLiquid) {
    const box = b.getComponent("minecraft:inventory")?.container;
    if (box) for (let i = 0; i < box.size; i++) { let it = box.getItem(i); while (it) { const left = stash(k, it); box.setItem(i, left ?? undefined); it = left; if (left) { yield* full(k); } } }
    let it; try { it = b.getItemStack(1, true); } catch {} if (!it) try { it = new ItemStack(b.typeId, 1); } catch {}
    while (it) { it = stash(k, it); if (it) yield* full(k); }
    b.setType(AIR);
  }
  m.delete(code); dirty.add(k);
}
function* full(k) { const r = rec(k); r.err = "지하 창고가 가득 찼습니다. 비우면 공사가 이어집니다"; save(); for (let i = 0; i < 60; i++) yield "tick"; delete r.err; }
function* clearTile(k, a, b, job) {
  yield* ready(k, a, b); const r = rec(k), c = base(k), s = span(k), t = job.from; const x0 = Math.max(a * 64, s[0][0]), x1 = Math.min(a * 64 + 63, s[1][0]), z0 = Math.max(b * 64, s[0][2]), z1 = Math.min(b * 64 + 63, s[1][2]);
  const keeps = t ? [fieldBox(t, 1), STRIP, CELLAR, SHAFT] : [];
  if (t) {
    const own = [fieldBox(t), CELLAR, SHAFT];
    for (const code of [...madeOf(k)]) { const l = unpack(code); if (l[0] < x0 || l[0] > x1 || l[2] < z0 || l[2] > z1 || own.some((q) => inBox(l, q))) continue; yield* pickUp(k, code); yield; }
    try { for (const e of dim().getEntities({ location: { x: c[0] + x0, y: c[1] - 60, z: c[2] + z0 }, volume: { x: x1 - x0, y: 178, z: z1 - z0 }, excludeTypes: ["minecraft:player", "rpg:npc"] })) { const L = e.location, l = [Math.floor(L.x) - c[0], Math.floor(L.y) - c[1], Math.floor(L.z) - c[2]]; if (!keeps.some((q) => inBox(l, q))) e.teleport(W(k, STAND, .5)); } } catch {}
  }
  for (let y = TOP; y >= s[0][1] - 1; y -= 8) for (const q of minus([x0, Math.max(y - 7, s[0][1] - 1), z0, x1, y, z1], keeps)) {
    const v = new BlockVolume(W(k, q), W(k, q.slice(3))); let any = true; try { any = dim().containsBlock(v, { excludeTypes: [AIR] }); } catch {}
    if (any) dim().fillBlocks(v, AIR); yield;
  }
}
const two = (s, i) => N64[s.charCodeAt(i)] * 64 + N64[s.charCodeAt(i + 1)];
function* lay(k, tile, part, job) {
  const s = tile[part + 2]; if (!s) return; const [a, b] = tile; yield* ready(k, a, b);
  const P = permsOf(k), c = base(k), d = dim(), low = TIERS[job.to].lo[1], ox = c[0] + a * 64, oz = c[2] + b * 64, keeps = job.from ? [fieldBox(job.from), CELLAR, SHAFT] : [];
  const reach = keeps.length && keeps.some((q) => q[0] <= a * 64 + 63 && q[3] >= a * 64 && q[2] <= b * 64 + 63 && q[5] >= b * 64);
  let y = 0, i = 0;
  while (i < s.length) {
    if (s[i] === "!") { y = low + two(s, i + 1); i += 3; continue; }
    const p = P[two(s, i + 1)]; let n = two(s, i + 3); i += 5;
    for (; n > 0; n--, i += 2) {
      const x = N64[s.charCodeAt(i)], z = N64[s.charCodeAt(i + 1)];
      if (reach) { const l = [a * 64 + x, y, b * 64 + z]; if (keeps.some((q) => inBox(l, q))) continue; }
      d.setBlockPermutation({ x: ox + x, y: c[1] + y, z: oz + z }, p); yield;
    }
    n = two(s, i); i += 2;
    for (; n > 0; n--, i += 5) {
      const x = N64[s.charCodeAt(i)], z = N64[s.charCodeAt(i + 1)], e = N64[s.charCodeAt(i + 2)], f = N64[s.charCodeAt(i + 3)], h = N64[s.charCodeAt(i + 4)], q = [a * 64 + x, y, b * 64 + z, a * 64 + x + e - 1, y + h - 1, b * 64 + z + f - 1];
      for (const v of reach ? minus(q, keeps) : [q]) { d.fillBlocks(new BlockVolume(W(k, v), W(k, v.slice(3))), p); yield; }
    }
  }
}
const stages = (k, job) => { const s = span(k), p = planOf(job.to); return [nearFirst(tilesOf(s[0], s[1])), p, p.filter((t) => t[3])]; };
export function progress(k) { const j = rec(k).job; if (!j) return 1; const s = stages(k, j), n = s.map((v) => v.length); return (n.slice(0, j.ph).reduce((x, y) => x + y, 0) + j.i) / (n[0] + n[1] + n[2]); }
function* build(k) {
  const r = rec(k), job = r.job; let bad = 0;
  if (job.from) { const c = base(k); cmd("tickingarea remove rpgfief_field"); cmd(`tickingarea add ${c[0] - 64} 0 ${c[2] - 64} ${c[0] + 63} 0 ${c[2] + 63} rpgfief_field true`); }      // 밭과 지하 창고는 내내 열어 둔다
  const s = stages(k, job);
  while (job.ph < 3) {
    const list = s[job.ph];
    while (job.i < list.length) {
      try { const t = list[job.i]; if (job.ph === 0) yield* clearTile(k, t[0], t[1], job); else yield* lay(k, t, job.ph - 1, job); bad = 0; }
      catch (e) { if (++bad < 6) { for (let i = 0; i < 40; i++) yield "tick"; continue; } r.err = `공사 오류: ${String(e?.message ?? e).slice(0, 80)}`; bad = 0; }
      job.i++; save();
    }
    job.ph++; job.i = 0; save();
  }
  r.tier = job.to; r.job = null; save();
  settle(k); closeAreas();
  const o = r.owner && online(r.owner);
  if (o) { try { o.onScreenDisplay.setTitle(`§6§l${NAMES[r.tier]}`, { subtitle: `§f${CASTLE_SITES[k].name} §7· 밭 ${TIERS[r.tier].soil.toLocaleString("en-US")}칸`, fadeInDuration: 10, stayDuration: 80, fadeOutDuration: 20 }); o.playSound("ui.toast.challenge_complete"); msg(o, "§6[영지] §f성을 다 지었습니다. §7메뉴 › 내 영지 › 성으로 귀환"); } catch {} }
}
const STAFF = {
  steward: ["capital_scribe", "성 집사", "steward"], guard_a: ["capital_guard_1", "성문 경비병", null], guard_b: ["capital_guard_2", "성문 경비병", null], guard_c: ["capital_guard_3", "본성 경비병", null], guard_d: ["capital_guard_4", "본성 경비병", null],
  merchant: ["castle_village_shop", "성 상인", null], smith: ["coast_town_smith_f", "성 대장장이", null], artifact_smith: ["east_city_smith_monk", "유물 대장장이", null], herald: ["capital_knight_1", "전령관", null],
};
function settle(k) {                              // 사람 · 비석을 새 자리로
  const r = rec(k), T = TIERS[r.tier], Wn = globalThis.__rpgWorldNpc, WS = globalThis.__rpgWaystone;
  if (Wn) for (const [role, l] of Object.entries(T.staff)) {
    const [src, name, skin] = STAFF[role], L = W(k, l, .5);
    try {
      const id = r.staff[role], old = id && Wn.rec?.(id);
      if (old) { let b = null, p = null; try { b = dim().getBlock({ x: old.f[0], y: old.f[1] - 3, z: old.f[2] }); p = b?.permutation; } catch {} Wn.move(id, L, 0); try { if (p && b.typeId === "minecraft:stone") b.setPermutation(p); } catch {} }
      else { const nid = Wn.duplicate?.(src, L, 0); if (nid) { r.staff[role] = nid; const patch = { name: `${r.ownerName ? r.ownerName + " 영지의 " : ""}${name}`, castle: k, castleRole: role }; if (skin) patch.skin = skin; if (role === "artifact_smith") patch.artifactSmith = true; Wn.update?.(nid, patch); } }
    } catch {}
  }
  if (WS?.createAt) { const id = `ws_fief_${k.slice(4)}`, a = (l) => { const v = W(k, l); return [v.x, v.y, v.z]; }; try { if (r.ws && WS.get?.(id)) WS.move(id, a(T.ws), a(T.wsLand)); else { WS.createAt(id, a(T.ws), a(T.wsLand), { name: `${CASTLE_SITES[k].name} 성 비석`, region: "영지", color: [255, 200, 90] }); r.ws = id; } const o = r.owner && online(r.owner); if (o) WS.attune?.(o, id); } catch {} }
  save();
}
let run = null, on = null, tick = 0;
const paused = () => !!load().paused;
export function step() {
  tick++;
  if (!run) {
    if (tick % 20 || paused()) return;
    const k = Object.keys(load().sites).find((v) => ST.sites[v].job); if (!k) return; on = k; run = build(k);
  }
  if (paused()) return;
  if (tick % 10 === 0) watch(on);
  const t0 = Date.now();
  try { for (let n = 0; ; n++) { const v = run.next(); if (v.done) { run = null; on = null; return; } if (v.value === "tick" || ((n & 15) === 15 && Date.now() - t0 >= MS)) return; } }
  catch (e) { const r = rec(on); r.err = String(e?.message ?? e).slice(0, 80); save(); run = null; on = null; }
}
function watch(k) {                               // 공사 중: 영지 안 사람은 밭에서 구경
  const r = rec(k), j = r.job; if (!j) return; const pc = Math.floor(progress(k) * 100);
  for (const p of world.getAllPlayers()) {
    let h; try { if (p.dimension.id !== OVER) continue; h = at(p.location); } catch { continue; } if (h?.k !== k) continue;
    try { p.onScreenDisplay.setActionBar(r.err ? `§c${r.err}` : `§6${NAMES[j.to]} §f짓는 중 §e${pc}%`); } catch {}
    if (!j.from || isCreative(p)) continue;
    if (![[fieldBox(j.from, 1), 0], [STRIP, 0], [CELLAR, 0], [SHAFT, 0]].some(([b]) => inBox([h.l[0], Math.max(h.l[1], -9), h.l[2]], [b[0], b[1], b[2], b[3], TOP, b[5]]))) try { p.teleport(W(k, STAND, .5), { dimension: dim() }); } catch {}
  }
}
const isCreative = (p) => { try { return /creative|spectator/i.test(String(p.getGameMode())); } catch { return false; } };
system.runInterval(step, 1);

// ───────── 밭과 보호 ─────────
const bar = (p, t) => system.run(() => { try { p.onScreenDisplay.setActionBar(t); } catch {} });
const isOwner = (p, h) => h.r.owner === p.id || isAdmin(p);
const SEED = /^minecraft:(wheat_seeds|beetroot_seeds|melon_seeds|pumpkin_seeds|torchflower_seeds|pitcher_pod|carrot|potato|nether_wart|sugar_cane|bamboo|cactus|cocoa_beans|sweet_berries|glow_berries|kelp|chorus_flower|brown_mushroom|red_mushroom)$/;
const CROP = /^minecraft:(wheat|beetroot|melon_stem|pumpkin_stem|torchflower_crop|pitcher_crop|carrots|potatoes|nether_wart|reeds|bamboo|bamboo_sapling|cactus|cocoa|sweet_berry_bush|cave_vines|kelp|chorus_flower|chorus_plant|brown_mushroom|red_mushroom|farmland)$/;
const LAND = /(dirt|grass|sand|gravel|mycelium|podzol|moss|mud|farmland|soul|log|clay|end_stone|cactus|reeds|bamboo)/, TILL = /(dirt|grass|podzol|mycelium)/;
const BOXY = /(chest|barrel|shulker|furnace|smoker|hopper|dropper|dispenser|brewing_stand|crafter)/;
const heartNear = (t, l) => t && [TIERS[t].heart, TIERS[t].wallHeart].some((h) => Math.abs(l[0] - h[0]) <= 7 && Math.abs(l[2] - h[2]) <= 9 && l[1] >= h[1] && l[1] <= h[1] + 14);
export function mayFarm(h, l) { return isSoil(h.r.tier, l) && !h.r.job || (h.r.job?.from ? isSoil(h.r.job.from, l) : false); }
function denied(p, L) {                           // 부수기 · 놓기를 막을 까닭 (없으면 null)
  const h = at(L); if (!h) return null;
  if (!isOwner(p, h)) return `§c${h.r.ownerName ?? "영주"} 의 영지입니다`;
  if (h.r.job && !(h.r.job.from && inBox(h.l, fieldBox(h.r.job.from)))) return "§7공사가 끝나면 손댈 수 있습니다";
  if (heartNear(h.r.tier, h.l)) return "§7성의 심장 둘레는 손댈 수 없습니다";
  return null;
}
const sub = (o, e, f) => { try { o[e]?.subscribe(f); } catch {} };
sub(world.beforeEvents, "playerBreakBlock", (ev) => { const w = denied(ev.player, ev.block.location); if (w) { ev.cancel = true; bar(ev.player, w); } });
sub(world.beforeEvents, "explosion", (ev) => { const b = ev.getImpactedBlocks?.() ?? []; const keep = b.filter((v) => !at(v.location)); if (keep.length !== b.length) ev.setImpactedBlocks(keep); });
const OFF = { Up: [0, 1, 0], Down: [0, -1, 0], North: [0, 0, -1], South: [0, 0, 1], East: [1, 0, 0], West: [-1, 0, 0] };
sub(world.beforeEvents, "playerInteractWithBlock", (ev) => {
  const p = ev.player, L = ev.block.location, h = at(L); if (!h) return;
  const id = ev.itemStack?.typeId ?? "", b = ev.block.typeId, no = (t) => { ev.cancel = true; bar(p, t); };
  const box = b.startsWith("minecraft:") && BOXY.test(b), o = OFF[ev.blockFace] ?? OFF.Up;
  if (!isOwner(p, h)) { if (box || /(_hoe|_shovel|_axe|bucket|bone_meal|flint_and_steel|fire_charge|shears)$/.test(id) || SEED.test(id) && LAND.test(b)) no(`§c${h.r.ownerName ?? "영주"} 의 영지입니다`); else if (id && isBlock(id)) no(`§c${h.r.ownerName ?? "영주"} 의 영지입니다`); return; }
  if (/_hoe$/.test(id) && TILL.test(b) && !mayFarm(h, h.l)) return no("§e농사는 밭에서만 지을 수 있습니다");
  if (SEED.test(id) && LAND.test(b) && !mayFarm(h, h.l)) { if (/(carrot|potato|berries)$/.test(id) && b !== "minecraft:farmland" && !/berries$/.test(id)) return; return no("§e농사는 밭에서만 지을 수 있습니다"); }
  if (id && isBlock(id) && !(box && !p.isSneaking)) {
    const w = denied(p, { x: L.x + o[0], y: L.y + o[1], z: L.z + o[2] }); if (w) return no(w);
    if (madeOf(h.k).size >= CAP) no(`§7직접 놓을 수 있는 블록은 ${CAP.toLocaleString("en-US")}개까지입니다`);
  }
});
const blk = new Map(); const isBlock = (id) => { let v = blk.get(id); if (v === undefined) { try { v = !!BlockTypes.get(id); } catch { v = false; } blk.set(id, v); } return v; };
sub(world.afterEvents, "playerPlaceBlock", (ev) => {
  const h = at(ev.block.location), p = ev.player; if (!h) return; const id = ev.block.typeId;
  if (CROP.test(id)) {
    if (mayFarm(h, [h.l[0], h.l[1] - 1, h.l[2]])) return;                 // 밭 위의 작물
    try { const it = ev.block.getItemStack(1); ev.block.setType(AIR); if (it && !isCreative(p)) { const left = p.getComponent("minecraft:inventory")?.container?.addItem(it); if (left) p.dimension.spawnItem(left, p.location); } } catch {}
    return bar(p, "§e농사는 밭에서만 지을 수 있습니다");
  }
  madeOf(h.k).add(pack(h.l)); dirty.add(h.k);
});
sub(world.afterEvents, "playerBreakBlock", (ev) => { const h = at(ev.block.location); if (h && madeOf(h.k).delete(pack(h.l))) dirty.add(h.k); });

// ───────── 오가기 ─────────
const arrive = (k, where) => { const r = rec(k), T = TIERS[r.tier]; return r.job && r.job.from ? STAND : T[where]; };
export function goTo(p, k, where = "landing") {
  const r = rec(k); if (!r.tier) return false; const l = arrive(k, where);
  try { p.runCommand?.("camera @s fade time 0.3 0.4 0.4 color 20 10 30"); } catch {}
  system.runTimeout(() => {
    try { p.addEffect?.("slow_falling", 100, { amplifier: 0, showParticles: false }); } catch {}
    try { p.teleport(W(k, l, .5), { dimension: dim(), facingLocation: W(k, [TIERS[r.tier].heart[0], l[1] + 6, TIERS[r.tier].heart[2]], .5) }); p.playSound("mob.endermen.portal", { pitch: 0.8 }); } catch {}
    if (r.owner !== p.id && !r.visitors.includes(p.name)) { r.visitors = [...r.visitors.slice(-19), p.name]; save(); }
  }, 8);
  return true;
}
const built = () => Object.keys(load().sites).filter((k) => ST.sites[k].tier > 0);
export const rings = () => built().filter((k) => !ST.sites[k].job).map((k) => ({ kind: "ret", id: `f:${k}`, pos: W(k, TIERS[ST.sites[k].tier].ret) }));
export async function openGateList(p, from = null) {
  const f = new ActionFormData().title("§6영지 관문"), acts = [], own = siteOfPlayer(p); const add = (t, fn) => { f.button(t); acts.push(fn); };
  if (own && rec(own).owner === p.id && rec(own).tier) add(`§a내 성 · ${CASTLE_SITES[own].name}\n§7${NAMES[rec(own).tier]}`, () => goTo(p, own, "landing"));
  for (const k of built()) if (!(k === own && rec(k).owner === p.id)) add(`§f${CASTLE_SITES[k].name}\n§7${rec(k).ownerName ?? "주인 없음"} · ${NAMES[rec(k).tier]}`, () => goTo(p, k));
  for (const k of OLD?.builtSites?.() ?? []) add(`§f옛 섬 · ${CASTLE_SITES[k].name}\n§7${OLD.rec(k).ownerName ?? "주인 없음"}`, () => OLD.goTo(p, k, "landing"));
  if (from) for (const g of GATES) add(`§b${g.name}(으)로 돌아가기`, () => { const L = g.land ?? g.pos; try { p.teleport({ x: L[0] + .5, y: L[1], z: L[2] + .5 }, { dimension: dim(), facingLocation: { x: g.pos[0] + .5, y: g.pos[1] + 1, z: g.pos[2] + .5 } }); } catch {} });
  if (!acts.length) f.body("§7아직 세워진 성이 없습니다.\n§f영주 작위에 오르면 첫 성이 생깁니다.");
  add("닫기", () => {}); const r = await f.show(p); if (!r.canceled) return acts[r.selection]?.();
}
const homeLeft = (p) => Math.max(0, Math.ceil((Number(p.getDynamicProperty("rpg:castle_home") ?? 0) - Date.now()) / 1000));
export function goHome(p) {
  const k = siteOfPlayer(p), r = k && rec(k); if (!r?.tier || r.owner !== p.id) { msg(p, r?.job ? "§7[영지] 성을 짓는 중입니다." : "§c[영지] 아직 다스리는 성이 없습니다."); return false; }
  const left = homeLeft(p); if (left && !isAdmin(p)) { msg(p, `§7[영지] ${left}초 뒤에 다시 귀환할 수 있습니다.`); return false; }
  try { p.setDynamicProperty("rpg:castle_home", Date.now() + HOME_CD * 1000); } catch {} return goTo(p, k, "home");
}

// ───────── 메뉴 ─────────
const soil = (t) => TIERS[t].soil.toLocaleString("en-US");
export async function openMenu(p) {
  const k = siteOfPlayer(p), f = new ActionFormData().title("§6내 영지"), acts = [], add = (t, fn) => { f.button(t); acts.push(fn); }, r = k && rec(k), mine = r?.owner === p.id;
  if (!k) f.body("§7직업(정체)을 고르면 고향 영지가 정해집니다.");
  else if (!mine) f.body(`§e${CASTLE_SITES[k].name}\n${ownerOf(k) && ownerOf(k)[0] !== p.id ? `§7지금 영주: §f${ownerOf(k)[1]}` : "§7영주 작위에 오르면 첫 성이 생깁니다."}`);
  else f.body([`§e${CASTLE_SITES[k].name}`, r.tier ? `§f${NAMES[r.tier]} §7· 밭 ${soil(r.tier)}칸` : "", r.job ? `§b${NAMES[r.job.to]} 짓는 중 ${Math.floor(progress(k) * 100)}%` : "", r.err ? `§c${r.err}` : ""].filter(Boolean).join("\n"));
  if (mine && r.tier) add(`§a성으로 귀환\n§7${homeLeft(p) ? `${homeLeft(p)}초 뒤` : "바로 이동"}`, () => goHome(p));
  if (mine && r.tier && !r.job && r.allow > r.tier) add(`§6성 키우기\n§7${NAMES[r.allow]} · 밭 ${soil(r.allow)}칸`, () => grow(p, k));
  add("§e작위별 성", async () => { await new ActionFormData().title("작위별 성").body(NAMES.slice(1).map((n, i) => `${mine && i + 1 <= r.tier ? "§a■" : "§8□"} §f${n} §7· 밭 ${soil(i + 1)}칸`).join("\n")).button("뒤로").show(p); return openMenu(p); });
  add("§b영지 관문", () => openGateList(p, null)); add("닫기", () => {});
  const v = await f.show(p); if (!v.canceled) return acts[v.selection]?.();
}
async function grow(p, k) {
  const r = rec(k), n = r.allow;
  const v = await new ActionFormData().title("성 키우기").body(`§e${NAMES[r.tier]} §7→ §e${NAMES[n]}\n§f밭 ${soil(r.tier)}칸 §7→ §a${soil(n)}칸\n\n§f밭과 심은 작물은 그대로 남습니다.\n§f직접 놓은 블록과 상자 속 물건은 밭 지하 창고로 옮깁니다.\n§7다 짓는 데 몇 분 걸립니다.`).button("§a짓기").button("나중에").show(p);
  if (v.canceled || v.selection !== 0 || r.job || r.allow !== n || r.tier >= n) return;
  begin(k, n); msg(p, `§6[영지] §f${NAMES[n]} 을 짓기 시작했습니다. §7밭에서 구경할 수 있습니다.`);
}

// ───────── 다른 모듈이 쓰는 것 ─────────
export function goal(p) {
  const k = siteOfPlayer(p), r = k && rec(k), cur = r?.owner === p.id ? r.tier : 0, nx = Math.min(7, cur + 1); let rank = null; try { rank = globalThis.__rpgRank?.goal?.(p) ?? null; } catch {}
  return { site: k, tier: cur, next: cur >= 7 ? null : nx, nextName: cur >= 7 ? null : NAMES[nx], needRank: cur >= 7 ? null : TITLE[nx], rank, text: cur >= 7 ? "성이 다 자랐습니다" : r?.job ? "성을 짓는 중입니다" : r?.owner === p.id && r.allow > cur ? "내 영지에서 성을 키울 수 있습니다" : `${TITLE[nx]} 작위에 오르면 → ${NAMES[nx]}` };
}
export function preview(p, tier) { const t = Math.max(1, Math.min(7, Math.round(tier))), k = p ? siteOfPlayer(p) : null; return { tier: t, name: NAMES[t], desc: `밭 ${soil(t)}칸`, site: k, siteName: k ? CASTLE_SITES[k].name : null }; }
export const tierOf = (p) => { const k = siteOfPlayer(p), r = k && rec(k); return r?.owner === p.id ? r.tier : 0; };
export function of(p) {
  const k = siteOfPlayer(p); if (!k) return null; const r = rec(k), T = TIERS[r.tier || 1];
  return { site: k, name: CASTLE_SITES[k].name, owned: r.owner === p.id, owner: r.ownerName, tier: r.tier, placed: r.tier > 0, target: r.job?.to ?? r.tier, building: !!r.job, center: W(k, T.heart), home: W(k, T.home, .5), landing: W(k, T.landing, .5), protect: T.hi[0] };
}
export const admin = {
  sites: () => Object.keys(CASTLE_SITES).map((k) => ({ site: k, name: CASTLE_SITES[k].name, cls: CASTLE_SITES[k].cls, center: base(k), pct: Math.floor(progress(k) * 100), ...rec(k) })),
  build(k, t) { const r = rec(k); if (r.job) return false; r.allow = Math.max(r.allow, t); return begin(k, t); },
  setOwner(k, p) { const r = rec(k); r.owner = p.id; r.ownerName = p.name; r.allow = Math.max(r.allow, r.tier); save(); }, release(k) { const r = rec(k); r.owner = r.ownerName = null; save(); },
  pause(v) { load().paused = !!v; save(); }, paused, tp: (p, k) => goTo(p, k, "home"), missing: () => [...missing],
};
globalThis.__rpgFief = { onRank, of, tierOf, preview, goal, openMenu, goHome, openGateList, rings, at, admin };
const WILD = /^minecraft:(zombie|husk|zombie_villager_v2|skeleton|stray|bogged|creeper|spider|cave_spider|enderman|witch|slime|phantom|drowned|pillager)$/;
sub(world.afterEvents, "entitySpawn", ({ entity: e, cause }) => { try { if (cause === "Spawned" && WILD.test(e.typeId) && at(e.location)) e.remove(); } catch {} });      // 성 안에는 들짐승 같은 몬스터가 저절로 생기지 않는다
