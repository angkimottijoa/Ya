// The stones one may go by: first the chief places as cards, then, under each, all that belongs to it. (waystone.js opens it)
import { Screen } from "./ui.js";
const ICON = (n) => `textures/ui/rpg/icons/${n}`, KEY = "rpg:ws_sort", SORTS = [["num", "번호순"], ["dist", "거리순"], ["name", "이름순"]], TOP = "대표 장소", ALL = "모두 보기";
/** a chief place and the regions that lie about it */
export const CHIEFS = [
  ["왕도", "왕도 들녘"], ["개척 마을", "개척 마을 동부", "중부 숲", "붉은 고원"], ["설원 마을", "서쪽 설원"], ["세계수 숲", "달빛 섬", "저주 섬"], ["북쪽 농장", "북부 농경지"], ["북서 해안"], ["북쪽 항구", "북쪽 해안"],
  ["하이브즈", "하이브즈 강변"], ["사막 성곽", "사막 협곡"], ["해안 마을", "해안 산악"], ["분화구 호수", "진홍 요새"], ["동쪽 산악 도시", "동쪽 산악", "남동 섬"], ["섬 마을"], ["북부 사막", "별빛 분화구"],
];
const OF = new Map(CHIEFS.flatMap((g) => g.map((r) => [r, g[0]])));
/** the chief place a stone belongs to (one that a maker has put somewhere: that of the nearest of the others) */
export function chiefOf(w, all) {
  if (OF.has(w.region)) return OF.get(w.region); let best = null, d = Infinity;
  for (const o of all) if (OF.has(o.region)) { const q = Math.hypot(o.f[0] - w.pos.x, o.f[2] - w.pos.z); if (q < d) { d = q; best = o.region; } } return OF.get(best) ?? CHIEFS[0][0];
}
const sortOf = (p) => { try { const s = p.getDynamicProperty(KEY); return SORTS.some(([k]) => k === s) ? s : "num"; } catch { return "num"; } };
/** a card has two lines: the number goes if the name needs the room, and the distance too if it needs both */
const wide = (t) => [...t].reduce((n, c) => n + (c === " " ? 4 : c > "\u1100" ? 8 : 5.4), 0), card = (num, name, sub) => (wide(`${num}번 ${name}`) < 58 ? `${num}번 ${name}\n${sub}` : wide(name) < 58 ? `${name}\n${sub}` : name);
/** o: list (the stones the player has), fromId (the one they stand at), pick (the one chosen), tab, far (a distance in words), why (id -> why not), warp, nav */
export function openList(p, o) {
  const all = (globalThis.__rpgWaystone?.list?.() ?? []).filter((w) => w.st !== "removed" && w.f).map((w) => ({ ...w, pos: { x: w.f[0], z: w.f[2] } })), sort = sortOf(p), again = (tab, pick = null) => openList(p, { ...o, tab, pick });
  const name = (e) => e.name.replace(/ 비석$/, "").replace(`${e.region} `, ""), by = { num: (a, b) => a.num - b.num, dist: (a, b) => a.dist - b.dist || a.num - b.num, name: (a, b) => name(a).localeCompare(name(b), "ko") || a.num - b.num }[sort];
  const list = o.list.map((e) => ({ ...e, chief: chiefOf(e, all) })), total = {}; for (const w of all) { const c = chiefOf(w, all); total[c] = (total[c] ?? 0) + 1; }
  const own = (c) => list.filter((e) => e.chief === c), main = (c) => { const l = own(c).sort((a, b) => a.num - b.num); return l.find((e) => e.region === c && e.id !== o.fromId) ?? l.find((e) => e.id !== o.fromId) ?? l[0]; };
  let groups = CHIEFS.map(([c]) => ({ c, l: own(c) })).map((g) => ({ ...g, main: main(g.c), dist: Math.min(...g.l.map((e) => e.dist)), seen: g.l.some((e) => e.region === g.c || !OF.has(e.region)) }));      // (seen: a stone of the chief place itself is lit. Till then it has no name, and a lock)
  groups = [...groups].sort((a, b) => b.seen - a.seen); const inOrder = groups;
  if (sort !== "num") groups = [...groups].sort((a, b) => b.seen - a.seen || (sort === "dist" || !a.seen ? (a.dist < b.dist ? -1 : a.dist > b.dist ? 1 : 0) : a.c.localeCompare(b.c, "ko")));
  const at = list.find((e) => e.id === o.pick), tab = o.tab ?? (at ? at.chief : TOP), top = tab === TOP, dark = groups.find((g) => g.c === tab && !g.l.length);
  const scr = new Screen("H", "워프"); scr.back(null); scr.chip(ICON("nav"), `${list.length}/${all.length}`);
  scr.tab(TOP, ICON("map"), () => again(TOP), top); for (const g of inOrder) if (!g.seen) scr.tab(`???\n${g.l.length}/${total[g.c] ?? 0}`, ICON("lock"), () => again(g.c), tab === g.c); else scr.tab(`${wide(g.c) > 46 ? g.c.replaceAll(" ", "") : g.c}\n${g.l.length}/${total[g.c]}`, ICON("nav"), () => again(g.c), tab === g.c); scr.tab(ALL, ICON("all"), () => again(ALL), tab === ALL);
  const k = SORTS.findIndex(([s]) => s === sort), next = SORTS[(k + 1) % SORTS.length], order = (to) => scr.action(`정렬: ${SORTS[k][1]}`, () => { try { p.setDynamicProperty(KEY, next[0]); } catch {} return again(tab, to); });
  if (dark) {      // (nothing of it is lit: it can only be said that there is something)
    scr.select("???", ICON("lock")); scr.body("§7아직 가 보지 못한 곳입니다"); scr.reopen = () => again(tab); return scr.show(p);
  }
  let e;
  if (top) {
    e = at ?? (groups.find((g) => g.seen && g.main.id !== o.fromId) ?? groups.find((g) => g.main)).main;
    for (const g of groups) if (!g.seen) scr.item(`???\n${g.l.length ? `${g.l.length}곳 · ${o.far(g.dist)}` : "미발견"}`, ICON("lock"), () => again(g.c), { on: false }); else scr.item(`${g.c}\n${g.l.length}곳 · ${o.far(g.dist)}`, `textures/bwp/${g.main.id}`, () => again(g.c), { mark: "[PH]" });      // (a card opens what lies under it, its first stone chosen)
  } else {
    const l = (tab === ALL ? [...list] : own(tab)).sort((a, b) => (sort === "num" && tab !== ALL ? (a.region === tab ? 0 : 1) - (b.region === tab ? 0 : 1) : 0) || by(a, b)); e = l.find((x) => x.id === o.pick) ?? (tab === ALL || sort !== "num" ? null : main(tab)) ?? l.find((x) => x.id !== o.fromId) ?? l[0];
    for (const x of l) scr.item(card(x.num, name(x), x.id === o.fromId ? "지금 여기" : x.on ? o.far(x.dist) : "닫힘"), `textures/bwp/${x.id}`, () => again(tab, x.id), { on: x.id === e.id, mark: "[PH]" });
  }
  const why = e.id === o.fromId ? "지금 있는 곳" : o.why(e.id);
  scr.select(`[PH]${e.name.replace(/ 비석$/, "")}`, `textures/bwp/${e.id}`);
  scr.body(`§7지역 §f${e.region}\n§7거리 §f${o.far(e.dist)}\n§7비용 §f${e.cost ? `${e.cost}G` : "없음"}${e.minLv ? `\n§7필요 레벨 §f${e.minLv}` : ""}${why ? `\n\n§c${why}` : "\n\n§7움직이거나 피해를 받으면 취소됩니다"}`);
  if (e.id !== o.fromId) { scr.action("워프하기", () => { o.warp(e.id); }); scr.action("길찾기", () => { o.nav(e.id); }); }
  order(top ? null : e.id);
  scr.reopen = () => again(tab, top ? null : e.id); return scr.show(p);
}
