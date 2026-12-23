// The adventure journal's words. What is to be done now stands first and large; after it, part by part: what to do, where, the story, how far, what it is tied to, what it gives.
// (Lines are parted by uikit.js words(): \u0002 = large, a bold line = the name of a part, the rest = the text.)
import * as M from "./qmenu.js";
const KEY = "\u0002", strip = (t) => String(t ?? "").replace(/§./g, "").trim(), num = (n) => Number(n ?? 0).toLocaleString("en-US");
const metre = (d) => (d >= 1000 ? `${(d / 1000).toFixed(1)}km` : `${Math.round(d)}m`), part = (name, lines) => (lines.length ? `\n§e§l${name}§r\n${lines.join("\n")}\n` : "");
const NAMES = { "rpg:training_sword": "훈련용 검", "rpg:key_rusty": "녹슨 열쇠", "rpg:key_silver": "은 열쇠", "rpg:key_gold": "금 열쇠", "minecraft:arrow": "화살", "minecraft:honey_bottle": "꿀이 든 병", "minecraft:prismarine_shard": "프리즈머린 조각", "minecraft:spyglass": "망원경",
  "minecraft:white_wool": "하얀색 양털", "minecraft:oak_boat": "참나무 보트", "minecraft:iron_sword": "철 검", "minecraft:cookie": "쿠키", "minecraft:blaze_powder": "블레이즈 가루", "minecraft:experience_bottle": "경험치 병", "minecraft:iron_axe": "철 도끼", "minecraft:lantern": "랜턴",
  "minecraft:mushroom_stew": "버섯 스튜", "minecraft:book": "책", "minecraft:compass": "나침반", "minecraft:shield": "방패", "minecraft:oak_sapling": "참나무 묘목", "minecraft:glowstone_dust": "발광석 가루", "minecraft:fishing_rod": "낚싯대", "minecraft:snowball": "눈덩이",
  "minecraft:cooked_cod": "구운 대구", "minecraft:cooked_beef": "스테이크", "minecraft:amethyst_shard": "자수정 조각", "minecraft:golden_carrot": "황금 당근", "minecraft:torch": "횃불", "minecraft:netherite_scrap": "네더라이트 파편" };
const Q = () => globalThis.__rpgQuest, attempt = (f, other) => { try { return f() ?? other; } catch { return other; } };
const itemName = (id) => NAMES[id] ?? attempt(() => Q().OBJ().itemKo(id), String(id).replace(/^.*:/, "").replace(/_/g, " "));
const spoken = (l) => (Array.isArray(l) ? `${strip(l[0])}: “${strip(l[1])}”` : typeof l === "string" ? strip(l) : "");
const linesOf = (st) => (Array.isArray(st?.lines) ? st.lines : []).map(spoken).filter(Boolean);
/** the steps as the player sees them (no scenes played by themselves, none that hang on a choice) */
const seen = (q) => (q.steps ?? []).map((st, i) => ({ st, i, text: strip(st.label).split("\n")[0].replace(/\s*\[소지: [^\]]+\]/, "") })).filter((x) => x.st.t !== "cutscene" && !x.st.if && x.text);
const stepAt = (p, id) => attempt(() => Q().stepIndex(p, id), 0);

function story(q, at, started) {
  const out = []; const ch = q.type === "main" ? attempt(() => Q().CHAPTERS.find((c) => c.n === q.chapter), null) : null;
  if (ch?.line) out.push(`§f${ch.line}`);
  const why = strip(q.why || q.desc || (!started ? q.offer : ""));
  if (why) out.push(`§f${why}`);
  if (started) {
    const talks = (q.steps ?? []).slice(0, at).filter((st) => linesOf(st).length), last = talks.at(-1);
    if (last) out.push(...linesOf(last).slice(-2).map((t) => `§7${t}`));      // what was said last, for one who comes back after a while
    else if (!why && !ch?.line) { const l = linesOf((q.steps ?? []).find((st) => linesOf(st).length)); if (l.length) out.push(`§7${l[0]}`); }
  }
  return out;
}
/** what there is to do in this step: each thing with its count, and where. `told` = the step's own words (its first line is the large one, the rest carry the counts) */
function tasks(p, id, told) {
  const more = told.split("\n").slice(1).map((t) => strip(t).replace(/^[✔□▶·]\s*/, "")).filter((t) => t && !/^(위치|지금)\s*:/.test(t)), out = [], used = new Set();
  const rows = attempt(() => Q().details(p, id), []).filter((r) => !/^지금 할 일:/.test(strip(r.text))), some = rows.some((r) => !strip(r.text).startsWith("▶"));
  for (const r of rows) {
    if (some && strip(r.text).startsWith("▶")) continue;
    const t = strip(r.text).replace(/^[✔□▶]\s*/, ""), sub = strip(r.sub), k = more.findIndex((m, i) => !used.has(i) && m.startsWith(t)), m = k < 0 ? t : more[k]; if (k >= 0) used.add(k);
    out.push(r.done ? `§8✔ ${t}` : `${/^[①-⑩]/.test(m) ? "" : "• "}§f${m}${sub && !m.includes(sub) ? ` §7· ${sub}` : ""}`);
  }
  more.forEach((m, i) => { if (!used.has(i) && !out.some((o) => strip(o).includes(m))) out.push(`§f• ${m}`); });
  return out.length > 12 ? [...out.slice(0, 12), `§7외 ${out.length - 12}개는 자세히 보기에서`] : out;
}
function place(p, at, q) {
  if (!at) return q?.regionName ? [`§7지역 §f${q.regionName}`] : [];
  const lm = attempt(() => M.landmarkOf(p, at), null), d = Math.hypot(at.x - p.location.x, at.z - p.location.z);
  return [q?.regionName ? `§7지역 §f${q.regionName}` : "", lm ? `§7위치 §f${lm}` : "", `§7방향 §f${d < 4 ? "바로 여기" : `${M.dirOf(p.location, at)}쪽 ${metre(d)}`}`, `§7좌표 §f${Math.round(at.x)}, ${Math.round(at.y ?? 0)}, ${Math.round(at.z)}`].filter(Boolean);
}
function gives(q) {
  const rw = q.rw ?? {}, out = [];
  if (rw.xp) out.push(`§7경험치 §f${num(rw.xp)}`); if (rw.gold) out.push(`§7골드 §f${num(rw.gold)}`);
  for (const [id, n] of rw.items ?? []) out.push(`§7아이템 §f${itemName(id)} ${n ?? 1}개`);
  if (rw.title) out.push(`§7칭호 §f${strip(rw.title)}`);
  return out;
}
const level = (p, q) => { const rec = q.recLv ?? q.minLv ?? 1, lv = attempt(() => globalThis.__rpgPlayerData(p).lv, null); return `§7권장 레벨 §f${rec}${lv ? ` §7(현재 ${lv})` : ""}`; };
const tied = (p, id) => attempt(() => M.linkText(p, id), "").replace(/[◀▶] 여기로 이끈 이야기/g, "앞 이야기").replace(/[◀▶] 이어지는 이야기/g, "다음 이야기").split("\n").filter((l, i, all) => l && !/연결된 이야기/.test(l) && all.indexOf(l) === i);
const gauge = (n, m) => { const f = Math.max(0, Math.min(20, Math.round(20 * n / m))); return `§a${"|".repeat(f)}§8${"|".repeat(20 - f)}`; };

/** all there is to say of a quest */
export function questWords(p, id, o = {}) {
  const q = Q().QUESTS[id]; if (!q) return "";
  const act = Q().active(p).includes(id), done = Q().has(p, id), at = act ? stepAt(p, id) : done ? (q.steps ?? []).length : 0, st = seen(q), past = st.filter((x) => x.i < at);
  const told = act ? strip(o.line ?? Q().stepLabel(p, id)) : "", line = act ? told.split("\n")[0] : done ? "끝낸 이야기" : o.line ? strip(o.line) : "아직 시작하지 않은 이야기", spot = o.at ?? (act ? attempt(() => Q().stepTarget(p, id), null) : null);
  const kind = o.label ?? (q.type === "main" ? `제${q.chapter}장` : q.type === "general" ? "일반 퀘스트" : q.type === "chain" ? `이어지는 이야기 · ${q.chainName ?? ""}` : `서브 · 제${q.chapter ?? "?"}장`);
  const branch = q.branchOf && Q().QUESTS[q.branchOf]?.title;
  const L = [`${KEY}§f${line}\n`, `§7${strip(kind)}${branch ? ` · ${strip(branch)}에 달린 가지` : ""}\n${level(p, q)}\n`];
  if (act) L.push(part("할 일", tasks(p, id, told)));
  else if (!done && q.giver) { const c = attempt(() => Q().npcPos(q.giver), null); L.push(part("시작하는 법", [`§f${attempt(() => Q().OBJ().npcLabel(q.giver), "의뢰인")}에게 말을 걸면 시작합니다`, ...(c ? place(p, c, null) : [])])); }
  if (!done) L.push(part("장소", place(p, spot, q)));
  L.push(part("이야기", story(q, at, act || done)));
  const n = o.n ?? Math.min(past.length + 1, st.length), m = o.m ?? st.length;
  if (act && m) L.push(part("진행", [`§7단계 §f(${n}/${m}) ${gauge(n, m)}`, ...past.slice(-6).map((x) => `§8✔ ${x.text}`), `§f• ${line}`, ...(m > n ? [`§7앞으로 ${m - n}단계`] : [])]));
  else if (done) L.push(part("지나온 일", st.slice(0, 14).map((x) => `§7✔ ${x.text}`)));
  L.push(part("연결된 이야기", tied(p, id)), part(done ? "받은 보상" : "보상", gives(q)));
  return L.join("");
}
/** the words of a card of the journal: a quest, a place to find, or something to grow */
export function cardWords(p, c) {
  if (c.quest) return questWords(p, c.quest, c);
  if (c.offer) return questWords(p, c.offer, { ...c, line: "받을 수 있는 임무" });
  const need = (c.m ?? 0) - (c.n ?? 0), L = [`${KEY}§f${c.id === "g:rank" && need > 0 ? `다음 작위까지 공적 ${num(need)}` : strip(c.line) || strip(c.title)}\n`, `§7${strip(c.label)}\n`];
  if (c.m) L.push(part("진행", [`§7${strip(c.title)} §f(${num(c.n)}/${num(c.m)}) ${gauge(c.n ?? 0, c.m)}`]));
  if (c.id === "gate") {
    const n = Number(/제(\d+)장/.exec(strip(c.title))?.[1]), ch = attempt(() => Q().CHAPTERS.find((x) => x.n === n), null);
    if (ch) L.push(part("다음 장", [`§f${ch.line}`, `§7권장 레벨 §f${ch.rec[0]}–${ch.rec[1]}`]));
    const g = strip(attempt(() => Q().gateLine(p), "")); if (g) L.push(part("조건", [`§f${g}`]));
    if (c.sug) L.push(part("추천", [`§f${strip(c.sug)}`]));
    L.push(part("알아 둘 것", ["§7장 사이에는 자유롭게 움직일 수 있습니다. 월드 임무 · 탐험 · 던전으로 공적을 쌓으세요."]));
  }
  if (c.id === "g:rank") {
    const g = attempt(() => globalThis.__rpgRank.goal(p), null), ps = g?.parts ?? [];
    L.push(part("공적을 얻는 길", ps.filter((x) => x.source !== "story_flag").map((x) => `§f• ${strip(x.label)} §7(${num(x.have)}) ${strip(x.suggest)}`)));
    const s = ps.find((x) => x.source === "story_flag"); if (s) L.push(part("서임 조건", [`${s.have ? "§8✔" : "§f•"} ${strip(s.label).replace(/^서임: /, "")}`]));
  }
  if (c.ext === "artifact") L.push(part("만드는 법", ["§f유물 조각을 모아 왕도의 유물 대장장이에게 가져갑니다", "§7보스와 금고에서 조각이 나옵니다"]));
  if (c.ext === "castle") { const g = attempt(() => globalThis.__rpgCastle.goal(p), null); if (g?.nextName) L.push(part("다음 단계", [`§f${strip(g.nextName)}`, ...(strip(g.text) && strip(g.text) !== strip(c.line) ? [`§7${strip(g.text)}`] : [])])); }
  L.push(part("장소", place(p, c.at, null)));
  if (c.ext === "explore") L.push(part("찾으면", [/명소/.test(c.label) ? "§f명소가 기록되고, 둘레의 보물 자리가 지도에 표시됩니다" : /금고/.test(c.label) ? "§f맞는 열쇠로 열어 큰 보상을 얻습니다" : "§f특별한 보물을 얻고 탐험 기록에 남습니다"]));
  return L.join("");
}
