// The great map: the whole land painted (tools/maptiles.py), under clouds where one has not been. A tap on a mark shows what it is, with the ways to go there.
// Each of its lines stands in a fixed place of the form (AT; tools/lineage_ui.py draws them): the ground is one sheet of 10 x 10 tiles of 128 that a finger draws about by itself, and a mark finds its spot on it by the figures in its text (1000 and how far right, 1000 and how far down).
import { world, system } from "@minecraft/server";
import { ActionFormData as Sheet } from "@minecraft/server-ui";
import { TILES } from "./worldmap_data.js";
import * as HUD from "./hud.js";
import * as KIT from "./uikit.js";
import * as Q from "./quests.js";
import { data } from "./player.js";
const O = -3840, SIZE = [768, 384, 192], N = [10, 20, 40], NX = 10, NZ = 10, U1 = 128, PINS = 22, OVER = "minecraft:overworld", T = "textures/bwm/", PHOTO = "textures/bwp/";
export const AT = { close: 0, back: 1, tabs: 3, plus: 8, minus: 9, me: 10, face: 15, name: 16, sub: 17, act: 18, you: 20, pins: 21, tiles: 49, clouds: 149, ends: 249, all: 269 };
const far = (d) => d >= 1000 ? `${(d / 1000).toFixed(1)}km` : `${Math.round(d)}m`, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
// ── where one has been: 80 x 80 squares of 96 blocks, six to a letter
const CELL = 96, W = 80, KEY = "rpg:clouds", A = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_", been = new Map();
function read(p) {
  let b = been.get(p.id); if (b) return b; b = { g: new Uint8Array(W * W), dirty: false, at: -1, known: new Set() };
  try { const s = p.getDynamicProperty(KEY); if (typeof s === "string") for (let i = 0; i < s.length; i++) { const v = A.indexOf(s[i]); for (let k = 0; k < 6; k++) if (v >> k & 1 && i * 6 + k < b.g.length) b.g[i * 6 + k] = 1; } } catch {}
  been.set(p.id, b); return b;
}
function keep(p) { const b = been.get(p.id); if (!b?.dirty) return; let s = ""; for (let i = 0; i < b.g.length; i += 6) { let v = 0; for (let k = 0; k < 6; k++) if (b.g[i + k]) v |= 1 << k; s += A[v]; } try { p.setDynamicProperty(KEY, s); b.dirty = false; } catch {} }
/** the clouds part around a place */
export function part(p, x, z, r) {
  const b = read(p), i0 = Math.floor((x - r - O) / CELL), i1 = Math.floor((x + r - O) / CELL), j0 = Math.floor((z - r - O) / CELL), j1 = Math.floor((z + r - O) / CELL);
  for (let j = Math.max(0, j0); j <= Math.min(W - 1, j1); j++) for (let i = Math.max(0, i0); i <= Math.min(W - 1, i1); i++) if (!b.g[j * W + i] && Math.hypot(O + (i + .5) * CELL - x, O + (j + .5) * CELL - z) <= r) { b.g[j * W + i] = 1; b.dirty = true; }
}
function known(p) {      // what was found before there were clouds, and the stones and places found since
  const b = read(p), see = (id, pos, r) => { if (b.known.has(id)) return; b.known.add(id); part(p, pos.x, pos.z, r); };
  try { for (const w of globalThis.__rpgWaystone?.entries?.(p) ?? []) see(w.id, w.pos, 340); } catch {}
  try { const d = new Set(globalThis.__rpgExplore?.discovered?.(p) ?? []); if (d.size) for (const x of globalThis.__rpgExplore.places()) if (d.has(x.id)) see(x.id, x.pos, 220); } catch {}
}
system.runInterval(() => { for (const p of world.getAllPlayers()) try { if (p.dimension.id !== OVER) continue; const { x, z } = p.location, b = read(p), c = Math.floor(z / 48) * 4096 + Math.floor(x / 48); if (c !== b.at) { b.at = c; part(p, x, z, 210); } } catch {} }, 40);
system.runInterval(() => { for (const p of world.getAllPlayers()) keep(p); }, 600);
world.beforeEvents.playerLeave.subscribe(({ player: p }) => { try { keep(p); } catch {} been.delete(p.id); LAST.delete(p.id); });
const clear = (b, x, z) => { const i = Math.floor((x - O) / CELL), j = Math.floor((z - O) / CELL); return i >= 0 && j >= 0 && i < W && j < W && b.g[j * W + i] === 1; };
/** is the corner of a tile seen: something near it is */
function seen(b, lv, cx, cz) { const x = O + cx * SIZE[lv], z = O + cz * SIZE[lv], r = Math.max(SIZE[lv] * .5, 100), n = Math.ceil(r / CELL), i0 = Math.round((x - O) / CELL), j0 = Math.round((z - O) / CELL); for (let j = j0 - n; j < j0 + n; j++) for (let i = i0 - n; i < i0 + n; i++) if (i >= 0 && j >= 0 && i < W && j < W && b.g[j * W + i] && Math.hypot(i + .5 - i0, j + .5 - j0) * CELL <= r) return true; return false; }
// ── what is marked
const LAST = new Map(), TABS = [["ws", "비석"], ["quest", "퀘스트"], ["npc", "NPC"], ["place", "명소"]], BTABS = [["todo", "남은 보스"], ["won", "토벌"]];
const nav = (p, m) => { try { globalThis.__rpgNav.set(p, { pos: { x: m.x, y: m.y, z: m.z }, label: m.name, kind: m.kind === "quest" ? "quest" : "custom", id: `map:${m.id}` }); p.sendMessage(`§a길찾기 §f${m.name}`); } catch {} return globalThis.__rpgWarpAsk?.(p, null); };
function marksOf(p, s) {
  const out = [], b = read(p), on = s.on, put = (kind, id, name, sub, pic, pos, more = {}) => { if (pos && Number.isFinite(pos.x) && Number.isFinite(pos.z)) out.push({ kind, id: `${kind}:${id}`, name, sub, pic, x: pos.x, y: pos.y ?? 70, z: pos.z, rank: 5, go: true, ...more }); };
  if (s.boss) {
    const B = globalThis.__rpgBossBook; for (const k of B.places(p)) { if (!(k.won ? on.has("won") : on.has("todo"))) continue; put("boss", k.key, k.seen ? k.name : "???", `Lv.${k.lv}${k.won ? ` · 토벌 ${k.won}번` : k.seen ? "" : " · 아직 만나지 못함"}`, `${T}b_${k.key}${k.seen ? "" : "_x"}`, k.at, { face: `textures/bwc/${k.key}${k.seen ? "" : "_x"}`, square: true, rank: 3, more: ["도감", () => B.open(p, s.home, null, k.key)] }); }
  } else {
    if (on.has("ws")) { const mine = new Map((globalThis.__rpgWaystone?.entries?.(p) ?? []).map((e) => [e.id, e]));
      for (const w of globalThis.__rpgWaystone?.list?.() ?? []) { if (w.st === "removed" || !w.f) continue; const pos = { x: w.f[0] + .5, y: w.f[1], z: w.f[2] + .5 }, e = mine.get(w.id); if (!e && !clear(b, pos.x, pos.z)) continue; const name = w.name.replace(/ 비석$/, ""); put("ws", w.id, name, e ? `비석 ${w.num}번${e.cost ? ` · ${e.cost}G` : ""}${e.on ? "" : " · 닫힘"}` : "아직 등록하지 않은 비석", T + (e ? "p_ws" : "p_ws0"), pos, { face: PHOTO + w.id, rank: e ? 2 : 4, more: e?.on ? ["워프", () => globalThis.__rpgWaystone.warp(p, w.id)] : null, nav: e ? () => globalThis.__rpgWaystone.navTo(p, w.id) : null }); } }
    if (on.has("quest")) try { const all = Q.allQuests(), had = new Set(); for (const id of Object.keys(data(p).q?.a ?? {})) { const q = all[id], t = q && Q.navTarget(p, q); if (!t || (t.dim ?? OVER) !== OVER) continue; const at = `${Math.round(t.x)},${Math.round(t.z)}`; if (had.has(at)) continue; had.add(at); put("quest", id, q.title ?? t.label, t.label, `${T}p_quest`, t, { rank: 1 }); }
      for (const e of globalThis.__rpgNavEntries?.(p, "quest") ?? []) if (e.t && (e.t.dim ?? OVER) === OVER && !had.has(`${Math.round(e.t.x)},${Math.round(e.t.z)}`) && clear(b, e.t.x, e.t.z)) put("quest", e.id, e.name, String(e.sub ?? "").replace(/§./g, ""), `${T}p_quest`, e.t, { rank: 1 }); } catch (e) { console.warn(`[map] quests: ${e}`); }
    if (on.has("npc")) for (const tab of ["world", "npc"]) try { for (const e of globalThis.__rpgNavEntries?.(p, tab) ?? []) if (e.t && (e.t.dim ?? OVER) === OVER && clear(b, e.t.x, e.t.z)) put("npc", e.id, e.name, String(e.sub ?? "NPC").replace(/§./g, ""), T + (e.shop ? "p_shop" : "p_npc"), e.t, { rank: e.shop ? 5 : 6 }); } catch {}
    if (on.has("place")) try { const d = new Set(globalThis.__rpgExplore.discovered(p)); for (const x of globalThis.__rpgExplore.places()) { const f = d.has(x.id); if (!f && !clear(b, x.pos.x, x.pos.z)) continue; put("place", x.id, f ? x.name : "알 수 없는 명소", f ? `명소 · ${x.regionName ?? ""}` : "표석을 찾아 눌러 보세요", `${T}p_place`, x.pos, { rank: 6 }); } } catch {}
  }
  const g = globalThis.__rpgNav?.get?.(p)?.goal; if (g?.pos && (g.dim ?? OVER) === OVER && !out.some((m) => Math.hypot(m.x - g.pos.x, m.z - g.pos.z) < 6 && m.rank <= 3)) put("goal", "now", g.label ?? "목적지", "길찾기 중", `${T}p_goal`, g.pos, { rank: 0, go: false });
  return out;
}
const two = (n) => String(n).padStart(2, "0"), spot = (x, y) => { let t = ""; x = Math.round(clamp(x, 0, 1270) / 10); y = Math.round(clamp(y, 0, 1270) / 10); for (let k = 0; k < 7; k++) { if (x >> k & 1) t += `<${"abcdefg"[k]}>`; if (y >> k & 1) t += `<${"ijklmno"[k]}>`; } return t; };      // (tens to the right and down, each power of two a sign of its own: the window knows only whether a sign is there. It can not multiply by a fraction: v6.59 did, and on a tablet no mark was seen)
/** the form for what is looked at now -> { lines: [text, picture] by place, acts: place -> what a tap does (true: look again) } */
export function draw(p, s) {
  const B = SIZE[s.lv], b = read(p), lo = 2, hi = N[s.lv] - 2, cx = clamp(s.sel ? Math.floor((s.x - O) / B + .23) : Math.round((s.x - O) / B), lo, hi), cz = clamp(s.sel ? Math.ceil((s.z - O) / B - .23) : Math.round((s.z - O) / B), lo, hi), x0 = cx - NX / 2, z0 = cz - NZ / 2, U = U1 / B, px = (x) => (x - O) * U - x0 * U1, pz = (z) => (z - O) * U - z0 * U1, EDGE = U1 * NX - 14;      // (what is chosen: a little up and to the right, clear of its card)
  const l = Array.from({ length: AT.all }, () => ["[-]"]), acts = new Map(), put = (at, text, pic, fn) => { l[at] = pic ? [text, pic] : [text]; if (fn) acts.set(at, fn); };
  const eye = new Map(), corner = (i, j) => { const k = i * 64 + j; let v = eye.get(k); if (v === undefined) eye.set(k, v = seen(b, s.lv, i, j)); return v; };
  for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) {
    const X = x0 + i, Z = z0 + j, n = j * NX + i, m = (corner(X, Z) ? 0 : 1) | (corner(X + 1, Z) ? 0 : 2) | (corner(X, Z + 1) ? 0 : 4) | (corner(X + 1, Z + 1) ? 0 : 8);
    const at = `${two(X)}_${two(Z)}`; put(AT.tiles + n, "[T]", m !== 15 && TILES[s.lv].has(at) ? `${T}${s.lv}_${at}` : `${T}9_00_00`); put(AT.clouds + n, "[T]", m ? `${T}f${m}_${(X + 10) % 10}_${(Z + 8) % 8}` : `${T}f0`);
  }
  // the marks: those too near one another stand as one
  const list = marksOf(p, s), pick = list.find((m) => m.id === s.sel) ?? null; if (!pick) s.sel = null; let groups = [];
  list.sort((a, c) => (a === pick ? -1 : 0) - (c === pick ? -1 : 0) || a.rank - c.rank);
  for (let near0 = s.boss ? 25 : 20; ; near0 *= 1.25) { groups = []; for (const m of list) {      // (never more than there are places for)
    const u = px(m.x), v = pz(m.z); if (u < 14 || v < 14 || u > EDGE || v > EDGE - 6) continue;
    const near = m === pick || m.kind === "goal" ? null : groups.find((g) => g.all[0].kind !== "goal" && Math.hypot(g.u - u, g.v - v) < near0); if (near) near.all.push(m); else groups.push({ u, v, all: [m] });
  } if (groups.length <= PINS || near0 > 90) break; }
  const mid = (g) => g.all[0] === pick || g.all[0].kind === "goal" ? -1 : Math.hypot(g.u - 640, g.v - 640);
  groups.sort((a, c) => mid(a) - mid(c)).slice(0, PINS).forEach((g, k) => {
    const m = g.all[0], many = g.all.length > 1 && s.lv < 2 && m !== pick; put(AT.pins + k, `[P]${m === pick ? "[ON]" : ""}${spot(g.u - 12, g.v - 12)}`, many ? `${T}p_n${Math.min(10, g.all.length)}` : m.pic, () => {
      if (many) { s.x = g.all.reduce((a, q) => a + q.x, 0) / g.all.length; s.z = g.all.reduce((a, q) => a + q.z, 0) / g.all.length; s.lv++; s.sel = null; return true; }
      const i = g.all.findIndex((q) => q.id === s.sel), t = g.all[(i + 1) % g.all.length]; s.sel = t.id; s.x = t.x; s.z = t.z; return true;      // (several on one spot: a tap goes on to the next)
    });
  });
  if (p.dimension.id === OVER) { const u = px(p.location.x), v = pz(p.location.z); if (u > 14 && v > 14 && u < EDGE && v < EDGE) put(AT.you, `[P]${spot(u - 12, v - 12)}`, `${T}p_me${Math.round((((p.getRotation().y + 180) % 360 + 360) % 360) / 22.5) % 16}`); }
  // what stands around it
  put(AT.close, "[CLOSE]", null, () => false); if (s.back) put(AT.back, "[BACK]", null, () => { s.back(); return false; });
  (s.boss ? BTABS : TABS).forEach(([id, name], k) => put(AT.tabs + k, `[M]${s.on.has(id) ? "[ON]" : ""}${name}`, T + (s.boss ? (id === "won" ? "p_flag" : "p_quest") : `p_${id}`), () => { s.on.has(id) ? s.on.delete(id) : s.on.add(id); return true; }));
  const zoom = (d) => () => { if (!pick) { s.x = O + cx * B; s.z = O + cz * B; } else { s.x = pick.x; s.z = pick.z; } s.lv += d; return true; };
  if (s.lv < 2) put(AT.plus, "[M]", `${T}i_plus`, zoom(1)); if (s.lv > 0) put(AT.minus, "[M]", `${T}i_minus`, zoom(-1)); if (p.dimension.id === OVER) put(AT.me, "[M]", `${T}i_me`, () => { s.x = p.location.x; s.z = p.location.z; s.sel = null; return true; });
  // the ends of the sheet, reached by drawing it: a tap there goes on from that very spot
  for (let k = 0; k < 5; k++) for (const [i, on, dx, dz] of [[0, cx > lo, 0, k * 2 + 1], [1, cx < hi, NX, k * 2 + 1], [2, cz > lo, k * 2 + 1, 0], [3, cz < hi, k * 2 + 1, NZ]]) if (on) put(AT.ends + i * 5 + k, "[M]", `${T}i_${["left", "right", "up", "down"][i]}`, () => { s.x = O + (x0 + dx) * B; s.z = O + (z0 + dz) * B; s.sel = null; return true; });
  if (pick) {
    const d = p.dimension.id === OVER ? Math.hypot(pick.x - p.location.x, pick.z - p.location.z) : null; put(AT.face, pick.face ? (pick.square ? "[Q]" : "[H]") : "[N]", pick.face ?? pick.pic); put(AT.name, `[M]§r${pick.name}`); put(AT.sub, `[M]§r${pick.sub ?? ""}${d === null ? "" : `\n${far(d)}`}`);
    const go = pick.go ? ["길찾기", () => (pick.nav ? pick.nav() : nav(p, pick))] : ["길찾기 끄기", () => { for (const k of ["shop", "npc", "custom", "quest"]) globalThis.__rpgNav?.clear?.(p, k); s.sel = null; return true; }];
    [pick.more, go].filter(Boolean).forEach(([t, f], k) => put(AT.act + k, `[M]${k === 0 ? "[PRI]" : ""}${t}`, null, () => f() === true));
  }
  return { l, acts };
}
/** opt: back (what the arrow goes to), boss (the bosses' map, from their book), sel (a boss) */
export async function openMap(p, opt = {}) {
  known(p); part(p, p.location.x, p.location.z, 210);
  const kind = opt.boss ? "b" : "m", old = LAST.get(p.id)?.[kind], over = p.dimension.id === OVER, s = { lv: opt.boss ? 0 : 1, x: over ? p.location.x : -1200, z: over ? p.location.z : 1100, on: old ?? new Set(opt.boss ? ["todo", "won"] : ["ws", "quest"]), sel: opt.sel ? `boss:${opt.sel}` : null, back: opt.back ?? null, boss: !!opt.boss, home: opt.home ?? null };
  if (opt.sel) { const at = globalThis.__rpgBossBook?.places(p).find((k) => k.key === opt.sel)?.at; if (at) { s.x = at.x; s.z = at.z; s.lv = 1; } }
  LAST.set(p.id, { ...LAST.get(p.id), [kind]: s.on }); HUD.holdForScreen(p); let end = null;
  try {
    for (let first = true; ; first = false) {
      const { l, acts } = draw(p, s), f = new Sheet().title(`[RPG:M]${first ? "[NEW]" : ""}${opt.boss ? "보스 지도" : "지도"}`).body(""); for (const [t, i] of l) i ? f.button(t, i) : f.button(t);
      let r; for (let k = 0; k < 4; k++) { r = await KIT.shown(f, p, "[RPG:M]", (x) => x.selection === AT.close); if (!r?.canceled || r.cancelationReason !== "UserBusy") break; await new Promise((ok) => system.runTimeout(ok, 2)); }
      if (!r || r.canceled) return; const fn = acts.get(r.selection); if (!fn) continue;
      if (r.selection >= AT.act && r.selection < AT.you) { if (fn() === true) continue; return; }
      if (r.selection === AT.back) { end = s.back; return; } if (fn() !== true) return;
    }
  } catch (e) { console.warn(`[Arcania] map: ${e}`); } finally { HUD.releaseScreen(p); if (end) end(); }
}
globalThis.__rpgMap = { open: openMap };
