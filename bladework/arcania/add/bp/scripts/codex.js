// The boss book: every boss as a picture on a card. One not met yet is a shadow; one met shows what it is like and how it is beaten; one put down is stamped, with how often and how fast.
import { world, system } from "@minecraft/server";
import { Screen } from "./ui.js";
import { BOSSES } from "./mat_table.js";
import { P as PLACES } from "./quest_layout.js";
import { WORLD_ANCHORS } from "./mob_table.js";
import { SAID, PLACE, PAGES, FAR } from "./codex_data.js";
const LOG = "rpg:bcodex_log", ICON = (n) => `textures/ui/rpg/icons/${n}`, FACE = (k, seen) => `textures/bwc/${k}${seen ? "" : "_x"}`, GODS = new Set([...Object.keys(PLACE), ...FAR]);
const slain = (p) => { try { return globalThis.__rpgCodex.list(p) ?? {}; } catch { return {}; } }, cache = new Map();
/** {boss: {m: met, b: the best time in seconds}} */
export function log(p) { let r = cache.get(p.id); if (!r) { try { r = JSON.parse(p.getDynamicProperty(LOG) ?? "{}"); } catch {} cache.set(p.id, r = r && typeof r === "object" ? r : {}); } return r; }
const keep = (p) => { try { p.setDynamicProperty(LOG, JSON.stringify(log(p))); } catch {} };
export const keyOf = (id) => { const k = String(id).startsWith("rpg:") ? id.slice(4) : ""; return BOSSES[k] && SAID[k] ? k : null; };
const lairs = {}; for (const [a, v] of Object.entries(WORLD_ANCHORS)) if (v.bossType) (lairs[v.bossType] ??= []).push({ x: v.entrance?.[0] ?? v.x, y: v.entrance?.[1] ?? v.y, z: v.entrance?.[2] ?? v.z, label: v.name ?? a });
/** where it is: the nearest of its places */
export function whereIs(p, k) {
  if (PLACE[k]) return PLACE[k]; const d = BOSSES[k].dungeon, all = [PLACES[`dg_${d}_ent`] ?? PLACES[`dg_${d}`], ...(lairs[k] ?? [])].filter(Boolean), o = p.location;
  const it = all.sort((a, b) => Math.hypot(a.x - o.x, a.z - o.z) - Math.hypot(b.x - o.x, b.z - o.z))[0]; return it ? { ...it, label: it.label.replace(/ 입구$/, "") } : null;
}
const pageOf = (k) => GODS.has(k) ? "god" : PAGES.find(([, , a, b]) => BOSSES[k].lv >= a && BOSSES[k].lv <= b)?.[0];
const listOf = (page) => Object.keys(BOSSES).filter((k) => SAID[k] && pageOf(k) === page).sort((a, b) => BOSSES[a].lv - BOSSES[b].lv);
/** a card has two lines: a long name takes both, and its last two words are enough */
const card = (k, seen) => { const n = seen ? BOSSES[k].name : "???", w = n.split(" "); return n.length <= 6 ? `${n}\n§7Lv.${BOSSES[k].lv}` : n.length > 9 && w.length > 2 ? w.slice(-2).join(" ") : n; };
const clock = (s) => s >= 60 ? `${Math.floor(s / 60)}분 ${Math.round(s % 60)}초` : `${Math.round(s)}초`;
export function openCodex(p, back = null, page = null, sel = null) {
  const won = slain(p), met = log(p), total = Object.keys(BOSSES).filter((k) => SAID[k] && !FAR.includes(k)).length, n = Object.keys(won).filter((k) => SAID[k] && !FAR.includes(k)).length;
  page ??= sel ? pageOf(sel) : PAGES.find(([id]) => listOf(id).some((k) => !won[k]))?.[0] ?? "1";
  const list = listOf(page), again = (pg, k) => openCodex(p, back, pg, k); sel = list.includes(sel) ? sel : list.find((k) => won[k] || met[k]?.m) ?? list[0];
  const scr = new Screen("H", "보스도감"); if (back) scr.back(back);
  for (const [id, name] of PAGES) { const l = listOf(id), c = l.filter((k) => won[k]).length; scr.tab(`${name}\n${c}/${l.length}`, ICON(c === l.length ? "check" : id === "god" ? "nstar" : "misc"), () => again(id, null), id === page); }
  scr.tab("지도", ICON("map"), () => globalThis.__rpgMap.open(p, { boss: true, back: () => again(page, sel), home: back }));
  scr.chip(ICON("quest"), `토벌 ${n}/${total}`);
  for (const k of list) { const seen = won[k] || met[k]?.m; scr.item(card(k, seen), FACE(k, seen), () => again(page, k), { on: k === sel, mark: won[k] ? "[PT][WON]" : "[PT]" }); }
  const b = BOSSES[sel], seen = won[sel] || met[sel]?.m, [what, blows, answer] = SAID[sel], at = FAR.includes(sel) ? null : whereIs(p, sel), far = at ? Math.round(Math.hypot(at.x - p.location.x, at.z - p.location.z)) : 0;
  scr.select(`[PT]${seen ? b.name : "???"}`, FACE(sel, seen));
  const spot = at ? `§7장소 §f${at.label}\n§7거리 §f${far >= 1000 ? `${(far / 1000).toFixed(1)}km` : `${far}m`}` : "§7장소 §f알 수 없음";
  if (!seen) scr.body(`§f아직 만나지 못한 보스입니다\n\n§7레벨 §f${b.lv}\n${spot}\n\n§7한 번이라도 맞서면 모습과 상대하는 법이 적힙니다`);
  else scr.body(`§f${what}\n\n§e§l이렇게 이깁니다§r\n§f${answer}\n\n§e§l알려진 기술§r\n§f${blows}\n\n§e§l기록§r\n§7토벌 §f${won[sel] ? `${won[sel]}번` : "아직 없음"}${met[sel]?.b ? `\n§7가장 빠른 토벌 §f${clock(met[sel].b)}` : ""}\n\n§e§l정보§r\n§7레벨 §f${b.lv}\n${spot}`);
  if (at && globalThis.__rpgNav?.set) scr.action("§a길찾기", () => { try { globalThis.__rpgNav.set(p, { pos: { x: at.x, y: at.y, z: at.z }, label: at.label, kind: "custom", id: `boss:${sel}` }); p.sendMessage(`§a길찾기 §f${at.label}`); } catch {} });
  if (at) scr.action("지도에서 보기", () => globalThis.__rpgMap.open(p, { boss: true, sel, back: () => again(page, sel), home: back }));
  scr.reopen = () => again(page, sel); return scr.show(p);
}
/** every boss that has a place, for their map */
export function places(p) { const won = slain(p), met = log(p); return Object.keys(BOSSES).filter((k) => SAID[k] && !FAR.includes(k)).map((k) => ({ key: k, name: BOSSES[k].name, lv: BOSSES[k].lv, won: Number(won[k]) || (won[k] ? 1 : 0), seen: !!(won[k] || met[k]?.m), at: whereIs(p, k) })).filter((k) => k.at); }
globalThis.__rpgBossBook = { open: openCodex, log, whereIs, places };
// ── who has met whom: everybody who struck it, or was struck by it, has a part in it
const fights = new Map();      // the boss's id → {key, players: Map(player id → the tick they began)}
function meet(p, e, k) {
  let f = fights.get(e.id); if (!f) { fights.set(e.id, f = { k, who: new Map(), t: 0 }); if (fights.size > 40) fights.delete(fights.keys().next().value); }
  const now = system.currentTick; if (now - f.t > 1200) f.who.clear(); f.t = now;      // (a minute of peace: a new fight)
  if (f.who.has(p.id)) return; f.who.set(p.id, now); const r = log(p); if (r[k]?.m) return; (r[k] ??= {}).m = 1; keep(p);
  if (!slain(p)[k]) try { p.sendMessage(`§6[보스도감] §f${BOSSES[k].name}§7의 모습과 상대하는 법이 적혔습니다`); } catch {}
}
world.afterEvents.entityHurt.subscribe(({ hurtEntity: e, damageSource: s }) => {
  try { const a = s?.damagingEntity; if (!a) return; if (a.typeId === "minecraft:player") { const k = keyOf(e.typeId); if (k) meet(a, e, k); } else if (e.typeId === "minecraft:player") { const k = keyOf(a.typeId); if (k) meet(e, a, k); } } catch {}
});
world.afterEvents.entityDie.subscribe(({ deadEntity: e }) => {
  let f; try { f = fights.get(e.id); fights.delete(e.id); } catch {} if (!f) return; const now = system.currentTick;
  for (const p of world.getAllPlayers()) {
    const from = f.who.get(p.id); if (from === undefined) continue; const before = slain(p)[f.k] ?? 0, r = log(p)[f.k] ??= { m: 1 }, s = Math.max(1, (now - from) / 20);
    if (!r.b || s < r.b) { r.b = Math.round(s * 10) / 10; keep(p); }
    system.runTimeout(() => { try { if ((slain(p)[f.k] ?? 0) === before) globalThis.__rpgCodex.add(p, f.k); } catch {} }, 8);      // (the last blow's owner is written down by drops.js)
  }
});
world.afterEvents.playerLeave.subscribe(({ playerId }) => cache.delete(playerId));
