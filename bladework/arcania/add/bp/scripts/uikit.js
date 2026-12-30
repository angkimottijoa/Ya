// What every window of the add-on does to its words before they are sent (the windows themselves: tools/lineage_ui.py).
//   - colours: the sixteen of the chat are far too loud -> three greys and one warning; no bold (it smears Korean letters), no row of stars
//   - buttons: one plain colour, one line, what is in brackets only if it is a price or a number
//   - close and back are never lines of the list: close = the X (always there), back = the arrow at the top left
// (on paper: brown-black ink, a softer grey, and red ink for what is bad)
import { system } from "@minecraft/server";
import { ActionFormData as Sheet, ModalFormData as Fields } from "@minecraft/server-ui";
const SOFT = { ...Object.fromEntries([..."fjhi019 3bst2aq5du6egp".replace(" ", "")].map((k) => [k, "j"])), 7: "8", 8: "8", 4: "m", c: "m", m: "m", n: "m", l: "" };
const C = "(?:§.)*", COUNT = new RegExp(`(^|[가-힣A-Za-z」』)\\]])(${C}) *(?:· *)?(${C})(남은 *)?(${C})(\\d[\\d,]*) ?${C}/ ?${C}(\\d[\\d,]*)(곳|마리|번|쪽)?( *(?:모으기|처치|때리기))?(?![\\d/%.,:])`, "gm");
const comma = (n) => n.includes(",") ? n : n.replace(/\B(?=(\d{3})+$)/g, ",");
/** how far one is, everywhere written the same way: name (now/needed) */
export const tally = (t) => !t.includes("/") ? t : t.replace(COUNT, (m, a, c1, c2, left, c3, x, y, u, verb, i) => {
  const line = t.slice(t.lastIndexOf("\n", i) + 1, i + a.length).replace(/§./g, ""); if (!line.trim() || (line.match(/[(（\[]/g)?.length ?? 0) > (line.match(/[)）\]]/g)?.length ?? 0) || /(?:MP|HP|Lv)$/.test(line)) return m;
  return `${a}${verb ? ` ${verb.trim()}` : ""} ${c1}${c2}${c3}(${comma(x)}/${comma(y)})`;
});
/** no brackets around a word, no arrow, box or bullet before a line: a dot between two things is enough */
const bald = (t) => t.replace(/§./g, "").trim();
export const neat = (t) => !/[\[▶▷▲▼◆◇◉●○□☞✎✔└!·-]/.test(t) ? t : t.split("\n").map((line) => {
  let s = line.replace(/\[([^\[\]]{1,16})\]/g, (m, x) => /[가-힣]/.test(x) ? `\u0003${x}\u0003` : m);
  s = s.replace(/^((?:§.|\s)*)(?:[▶▷▲▼◆◇◉●○□☞✎!·-]\s+|└\s*)+((?:§.)*)/, "$1$2").replace(/^((?:§.|\s)*)└\s*/, "$1").replace(/[◆◇◉☞✎□]\s*/g, "").replace(/\s*[▶✔]((?:§.|\s)*)$/, "$1");
  for (let i; (i = s.indexOf("\u0003")) >= 0;) {
    const a = s.slice(0, i), b = s.slice(i + 1), A = bald(a), B = bald(b.replace(/\u0003/g, ""));
    s = !A || (!B && !/\s$/.test(b)) ? a + (A ? b : b.trimStart()) : `${a.replace(/\s+((?:§.|\s)*)$/, (m) => m.replace(/\s/g, ""))}${/·$/.test(A) ? " " : " · "}${b.trimStart()}`;
  }
  return s;
}).join("\n");
const turn = (T) => (v) => neat(tally(v)).replace(/\u0002/g, "").replace(/[★☆]{2,}/g, "").replace(/[★☆✦]\s*(?=\D)/g, "").replace(/§8(?=[|▏▎▍▌▋▊▉█░▒▓■□]{2})/g, "§\u0001").replace(/§([0-9a-z])/g, (m, k) => (k in T ? (T[k] ? "§" + T[k] : "") : m)).replace(/§\u0001/g, "§8");
export const bare = (t) => turn({})(t).replace(/§./g, ""), soft = turn(SOFT), ink = soft, calm = (t) => soft(t).replace(/§m/g, "§j");
/** string or RawMessage, every written part of it through f */
export const each = (v, f) => typeof v === "string" ? f(v) : Array.isArray(v?.rawtext) ? { ...v, rawtext: v.rawtext.map((x) => each(x, f)) } : typeof v?.text === "string" ? { ...v, text: f(v.text) } : v;
export const plain = (t) => String(typeof t === "string" ? t : (t?.rawtext ?? []).map((x) => x.text ?? "").join("")).replace(/§./g, "").replace(/^(?:\[[A-Z0-9_]+\])+/, "").trim();
/** a button's words */
export const label = (v) => {
  if (typeof v !== "string") return each(v, (t) => t.replace(/§./g, ""));
  let t = v.replace(/§./g, "").replace(/\s*\n\s*/g, " ").trim();
  const s = t.replace(/\s*[(（](?![^()（）]*(?:없음|부족|불가|잠김|대기|전부|처음부터|초기화))[^()（）0-9]*[)）]\s*$/, ""); if (s) t = s;      // (a price, a number or what will be lost stays)
  return neat(tally(t));
};
export const isClose = (t) => /^[×✕✖]?\s*닫기$/.test(plain(t));
export const isBack = (t) => /^(?:◀.*|(?:[←‹<]\s*)?(?:뒤로|돌아가기|메뉴|메뉴로|목록으로)(?:\s*가기)?|.{1,8}로 돌아가기)$/.test(plain(t));
const RISK = /버리기|삭제|탈퇴|추방|초기화|해산|포기|나가기$/, FIRST = /^(?:수락|완료 보고|보고|장착|손에 들기|사용|먹기|구매|판매|제작|강화|가입|승급)/, MINOR = /^(?:정렬|다음|이전|앞쪽|뒤쪽|새로고침|◀|▶|취소)/;
/** marks for a column of buttons: which one stands out, which ones are dangerous */
export const ranks = (texts) => { let first = texts.some((v) => FIRST.test(plain(v))), want = first; return texts.map((v) => { const t = plain(v); if (RISK.test(t)) return "[DNG]"; if (want && FIRST.test(t)) { want = false; return "[PRI]"; } if (first || MINOR.test(t)) return ""; first = true; return "[PRI]"; }); };
/** a sheet's words without a first line that only says its title again (the line may come in several parts) */
export const once = (v, head) => {
  const h = plain(head ?? ""), parts = typeof v === "string" ? [{ text: v }] : v?.rawtext; if (!h || !Array.isArray(parts)) return v;
  let line = "";
  for (let k = 0; k < parts.length; k++) {
    const t = parts[k]?.text; if (typeof t !== "string") return v;      // (a translated name: not known here)
    const i = t.replace(/^\n+/, (m) => (line ? m : " ".repeat(m.length))).indexOf("\n");
    if (i < 0) { line += t; continue; }
    if (plain(line + t.slice(0, i)) !== h) return v;
    const rest = [{ text: t.slice(i + 1).replace(/^\n+/, "") }, ...parts.slice(k + 1)]; return typeof v === "string" ? rest[0].text : { ...v, rawtext: rest };
  }
  return v;
};
/** which part of a window has changed since this player's last one: [NEW] = opened from the game, [SWP] = another list, "" = only another thing chosen (each has its own short animation) */
const LAST = new Map();
export const stage = (id, key) => { const l = LAST.get(id), now = Date.now(); const m = !l || (l.end && now - l.end > 700) ? "[NEW]" : l.key !== key ? "[SWP]" : ""; LAST.set(id, { key, end: 0 }); return m; };
export const leave = (id) => { const l = LAST.get(id); if (l) l.end = Date.now(); if (LAST.size > 60) for (const [k, v] of LAST) if (v.end && Date.now() - v.end > 60000) LAST.delete(k); };
/** the purses in the bar: what belongs to this window, then what is owned. (level and calling stand in the bag's window; here they only pushed the purses out of it) */
export const chips = (list) => { const w = (c) => /\/(?:gold|nstar)$/.test(c.icon ?? "") ? 1 : 0; return list.filter((c) => !/\/(?:level|star)$/.test(c.icon ?? "")).sort((a, b) => w(a) - w(b)); };
/** only the first sentence */
export const first = (t) => { const m = /^[^\n]*?[.!?。](?=\s|$)/.exec(String(t ?? "")); return (m ? m[0] : String(t ?? "")).replace(/\.$/, ""); };
/** never more than one empty line, none at the end */
export const tidy = (v) => {
  if (typeof v === "string") return v.replace(/\n{3,}/g, "\n\n").trimEnd();
  if (!Array.isArray(v?.rawtext)) return v;
  let run = 9; const out = v.rawtext.map((x) => { if (typeof x?.text !== "string") { run = 0; return x; } let t = ""; const seen = x.text.split(/(§.)/); for (const s of seen) { if (/^§.$/.test(s)) { t += s; continue; } for (const c of s) { if (c === "\n") { if (++run <= 2) t += c; } else { if (c !== " ") run = 0; t += c; } } } return { ...x, text: t }; });
  const l = out[out.length - 1]; if (typeof l?.text === "string") out[out.length - 1] = { ...l, text: l.text.trimEnd() };
  return { ...v, rawtext: out };
};
/** \u0002 before a line: the one thing this window is about */
export const KEY = "\u0002";
const flat = (v) => typeof v === "string" ? [{ text: v }] : Array.isArray(v?.rawtext) ? v.rawtext.flatMap(flat) : v ? [v] : [];
/** a window's words by weight, each a line of the form after its buttons: [W1] what counts (large), [W2] the name of a part (a line written bold), [W3] the rest. One label has one size, so they are labels one under the other */
export const words = (v) => {
  const lines = [[]]; let col = "", bold = false;
  const now = () => lines[lines.length - 1];
  for (const x of flat(v)) {
    if (typeof x.text !== "string") { now().push({ x, bold }); continue; }
    x.text.split("\n").forEach((t, k) => {
      if (k) lines.push([]);
      if (!t) return; const from = col; let b = null;
      for (const q of t.split(/(§.)/)) { if (/^§.$/.test(q)) { if (q[1] === "r") { col = ""; bold = false; } else if (q[1] === "l") bold = true; else if (!/[ko]/.test(q[1])) col = q; } else if (q.trim()) b = (b ?? true) && bold; }
      now().push({ x: { text: from + t }, bold: b });
    });
  }
  const out = []; let gap = false, first = null; const bars = [];
  const put = (m, parts, icon) => out.push({ mark: m, parts, icon });
  for (const l of lines) {
    const tail = l[l.length - 1], cut = tail?.x.text?.match(/(?:§.|\s)*(?:[|■□](?:§.)*){5,}\s*$/);      // a row of strokes was a gauge: the window draws one
    let gauge = -1;
    if (cut) { const row = l.map((s) => s.x.text ?? "").join("").match(/(?:§.|\s)*(?:[|■□](?:§.)*){5,}\s*$/)[0]; let on = true, n = 0, all = 0; for (const q of row.split(/(§.)/)) { if (/^§.$/.test(q)) on = q[1] !== "8"; else for (const c of q) if (/[|■□]/.test(c)) { all++; if (on && c !== "□") n++; } } gauge = Math.round((n / all) * 20); if (n && !gauge) gauge = 1;
      let left = row.length; while (left > 0 && l.length) { const e = l[l.length - 1], t = e.x.text; if (t.length <= left) { left -= t.length; l.pop(); } else { l[l.length - 1] = { ...e, x: { text: t.slice(0, -left) } }; left = 0; } } }
    const str = l.map((s) => s.x.text ?? "").join(""), said = l.filter((s) => s.bold !== null), empty = !said.length;
    if (empty) { if (gauge >= 0) { put("[WB]", [], gauge); gap = false; } else gap = true; continue; }
    const key = !first && (str.includes(KEY) || /^(?:● *)?(?:공격력|방어력|가격)[ :]/.test(plain(str))), head = !key && said.every((s) => s.bold) && plain(str).length < 26, mark = key ? "[W1]" : head ? "[W2]" : "[W3]", last = out[out.length - 1];
    const parts = l.map((s) => each(s.x, head ? bare : soft));
    if (key) { if (typeof parts[0].text === "string") parts[0] = { text: parts[0].text.replace(/● */, "").replace(/(공격력|방어력):/, "$1") }; first = { mark, parts }; if (gauge >= 0) { bars.unshift(gauge); } continue; }      // (whatever stood before it comes after it)
    if (mark === "[W3]" && last?.mark === mark) last.parts.push({ text: gap ? "\n\n" : "\n" }, ...parts); else out.push({ mark, parts });
    if (gauge >= 0) put("[WB]", [], gauge);
    gap = false;
  }
  if (first) out.unshift(first, ...bars.map((g) => ({ mark: "[WB]", parts: [], icon: g })));
  return out.map((o) => ({ mark: o.mark, icon: o.icon, text: o.parts.every((x) => typeof x.text === "string") ? o.parts.map((x) => x.text).join("") : { rawtext: o.parts } }));
};
/** the words put into a form: after all its buttons, so no button's number changes */
export const say = (f, v) => { for (const w of words(v)) if (w.mark === "[WB]") f.button("[WB]", `textures/ui/bwl/meter_${w.icon}`); else f.button(typeof w.text === "string" ? `${w.mark}§r${w.text}` : { rawtext: [{ text: `${w.mark}§r` }, ...w.text.rawtext] }); };
/** a long name at the head of a sheet stands in smaller letters, so that it stays in its place on a narrow screen too */
export const long = (t) => wide(plain(t)) > 112 ? "[SM]" : "";
/** lines that were broken by hand to fit a small box, whole again (the window breaks them where it ends) */
export const unwrap = (lines) => lines.reduce((o, l) => { const q = o[o.length - 1]; if (q && (/^§.  \S/.test(l) || (l.startsWith("§f") && q.startsWith("§f")))) o[o.length - 1] = `${q} ${l.replace(/^§. */, "")}`; else o.push(l); return o; }, []);
/** the buttons of a window that has much to tell: short names, two side by side, what is used most first (null: a name is too long for that, or there are too many) */
const SHORT = [[/^(?:이 대상으로 )?길찾기.*$/, "길찾기"], [/^주 추적으로.*$/, "추적하기"], [/^일지에 고정$/, "고정하기"], [/^(?:가장 )?가까운 비석으로 이동$/, "비석 이동"], [/^작위 · 공적 보기$/, "작위 보기"], [/^내 성으로 가기$/, "내 성 가기"], [/^포기.*$/, "포기하기"], [/^이야기 책장.*$/, "이야기 책장"], [/^의뢰인 길찾기$/, "의뢰인 찾기"], [/^워프 —.*$/, "워프 불가"], [/^(가까운|번호) 순으로 보기$/, "$1 순"], [/^다음 장 시작.*$/, "다음 장 시작"]];
const USED = [/^수락/, /^워프/, /^다음 장/, /^(?:길찾기|의뢰인)/, /^추적/, /^자세히/, /^비석 이동/, /^내 성 가기/, /보기$|기록$|메뉴$|책장$|일지$/, /^고정/, /순$/, /^앞쪽/, /^뒤쪽/, /^포기/];
export const pair = (list) => {
  const out = list.map((a) => { let t = label(a.text); t = typeof t === "string" ? t : plain(t); for (const [r, w] of SHORT) if (r.test(t)) { t = t.replace(r, w); break; } const k = USED.findIndex((r) => r.test(t)); return { ...a, text: t, k: k < 0 ? 8.5 : k }; });
  if (!out.length || out.length > 10 || out.some((a) => [...a.text].reduce((n, c) => n + (c > "\u1100" ? 1 : .5), 0) > 6.6)) return null;
  return out.sort((a, b) => a.k - b.k);
};
const wide = (t) => [...t].reduce((n, c) => n + (c > "\u1100" ? 8 : 5.4), 0);
/** a sheet's buttons in their places: two side by side while their names are short, what is to be pressed first at the end (alone in its row if there is an odd one). -> the list in its new order, each with its mark; `.long`: more than stand still */
export const acts = (list) => {
  const m = ranks(list.map((a) => a.text)), all = list.map((a, k) => { const t = label(a.text); return { ...a, text: t, rank: m[k], w: wide(typeof t === "string" ? t : plain(t)) }; }), n = all.length;
  const two = n > 1 && n < 7 && all.every((a) => a.w <= 62), out = [...all.filter((a) => a.rank !== "[PRI]"), ...all.filter((a) => a.rank === "[PRI]")];
  if (two && n % 2) out.unshift(out.pop());
  out.forEach((a, k) => { a.mark = `${!two || (n % 2 && !k) ? "[AW]" : (k - (n % 2)) % 2 ? "[AR]" : "[AL]"}${a.rank}`; }); out.long = !two && n > 3; return out;
};
/** what a window has not got (its place is given to what it has) */
export const lacks = (tabs, items) => `${tabs ? "" : "[NT]"}${items ? "" : "[NI]"}`;
/** a line of a list: three rows of words at the most. If its name takes two, what stands under it gives up its last parts (all of it is on the sheet beside, once chosen) */
export const row = (t) => {
  const [a, ...b] = soft(t).split("\n"); let sub = b.join(" "); if (!sub) return a;
  const free = wide(plain(a)) > 112 ? 118 : 236, dot = " · ";
  while (wide(plain(sub)) > free && sub.includes(dot)) sub = sub.slice(0, sub.lastIndexOf(dot));
  return `${a}§r\n${sub}`;
};

// ───────── the places ─────────
// A form is sent with every line in a place that is always the same (PLACE; tools/lineage_ui.py reads this very table), and the window draws each place once, as the one thing that can stand there.
// (before, each list of the window went through all lines and built all of them, seen or not: some thirty thousand things for the bag, and a touch was answered after seconds)
export const PLACE = { "[CLOSE]": [0, 1], "[BACK]": [1, 1], "[HOME_SETTINGS]": [2, 1], "[S]": [3, 1], "[C]": [4, 3], "[T]": [7, 16], "[AW]": [23, 12], "[AL]": [43, 3], "[AR]": [48, 3], "[W]": [53, 12], "[I]": [73, 36],
  "[HG1]": [109, 3], "[HG2]": [112, 3], "[HJ]": [115, 1], "[HN]": [116, 1], "[HL]": [117, 1], "[HX]": [118, 1], "[HS1]": [119, 1], "[HS2]": [120, 1], "[HS3]": [121, 1], "[HK]": [122, 8], "[HW]": [130, 8],
  "[RAW]": [1, 20], "[RAWW]": [60, 8],
  "[FL]": [73, 1], "[FR]": [74, 1], "[FC]": [75, 1], "[FV]": [76, 1], "[FP]": [77, 1], "[FK]": [78, 4], "[FW]": [82, 4], "[FB]": [86, 1], "[FM]": [87, 4], "[FA]": [91, 1], "[FG]": [92, 1], "[FT]": [93, 1] };
export const PLACES = 145, PAGE = { G: 30, L: 24, Q: 24, K: 24, H: 15, J: 15, D: 12 };
const mark = (t) => /^(?:\[[A-Z_]+\d?\])+/.exec(typeof t === "string" ? t : t?.rawtext?.[0]?.text ?? "")?.[0] ?? "";
/** lines -> { at: place -> number of the line (or -1, -2: the page before, after), out: [text, picture] by place } */
export function lay(title, lines, page = null) {
  const own = title.includes("[RPG:"), out = Array.from({ length: own ? PLACES : 80 }, () => ["[-]"]), at = new Map(), used = {}, mode = /\[RPG:(\w)\]/.exec(title)?.[1] ?? "L", things = [], said = [];
  const put = (k, line, i) => { out[k] = line; at.set(k, i); };
  lines.forEach((l, i) => {
    const m = mark(l[0]); if (m.startsWith("[W")) { said.push(l); return; } if (own ? m.startsWith("[I]") : !m) { things.push([l, i, m]); return; }
    const key = m.startsWith("[A]") ? "[AW]" : /^\[[A-Z_]+\d?\]/.exec(m)?.[0], p = !own && key === "[BACK]" ? [0, 1] : PLACE[key]; if (!p) return;
    const n = used[key] ?? 0; if (n >= p[1]) { console.warn(`[Arcania] window: no place for ${key} ${plain(l[0])}`); return; } used[key] = n + 1; put(p[0] + n, l, i);
  });
  const [w0, wn] = PLACE[own ? "[W]" : "[RAWW]"], bits = (v) => typeof v === "string" ? [{ text: v }] : v.rawtext;
  while (said.length > wn) {      // (more words than places: two that stand together and weigh the same become one)
    let k = -1; for (let i = said.length - 1; i > 0; i--) if (mark(said[i][0]) === mark(said[i - 1][0]) && !/^\[WB/.test(mark(said[i][0]))) { k = i; break; } if (k < 0) break;
    const m = mark(said[k][0]), b = bits(said[k][0]); said.splice(k - 1, 2, [{ rawtext: [...bits(said[k - 1][0]), { text: "\n" }, { ...b[0], text: b[0].text.slice(m.length) }, ...b.slice(1)] }]);
  }
  said.forEach((l, k) => { if (k < wn) out[w0 + k] = [...l]; else if (!mark(l[0]).startsWith("[WB]")) { const last = out[w0 + wn - 1], t = (v) => typeof v === "string" ? [{ text: v }] : v.rawtext, more = t(l[0]).map((x, j) => (j ? x : { text: String(x.text).replace(/^\[W\d\]/, "") })); last[0] = { rawtext: [...t(/^\[WB\]/.test(mark(last[0])) ? "[W3]" : last[0]), { text: "\n" }, ...more] }; last.length = 1; } });
  // more things than places: page by page (the page with what is chosen first)
  const i0 = PLACE[own ? "[I]" : "[RAW]"][0], pre = own ? "[I][R0]§r" : "", cap = !own ? PLACE["[RAW]"][1] : title.includes("[HOME]") ? PLACE["[I]"][1] : PAGE[mode] ?? 40; let pages = 1, now = 0;
  if (things.length <= cap) things.forEach(([l, i], k) => put(i0 + k, l, i));
  else {
    const n = cap - 2, on = things.findIndex((x) => x[2].includes("[ON]")); pages = Math.ceil(things.length / n); now = Math.max(0, Math.min(pages - 1, page ?? Math.floor(Math.max(0, on) / n)));
    const part = things.slice(now * n, now * n + n); let k = i0; if (now) put(k++, [`${pre}이전 (${now}/${pages})`, "textures/ui/rpg/icons/back"], -1); for (const [l, i] of part) put(k++, l, i); if (now < pages - 1) put(k, [`${pre}다음 (${now + 2}/${pages})`, "textures/ui/rpg/icons/nav"], -2);
  }
  return { out, at, page: now };
}
// -- what lies under a window (tools/lineage_ui.py: ghost). Between two windows the game shows the world for a moment, and a window takes a while to be built: so the empty page is already on the screen, behind it
const COVER = new Map(), page = (t) => /\[RPG:D\]/.test(t) ? "0" : !/\[RPG:[GHLQKJ]\]/.test(t) ? "3" : t.includes("[HOME]") && !t.includes("[HUB]") ? "2" : "1", tell = (p, k) => { try { p.onScreenDisplay.setTitle(`!gh${k}`); } catch {} };
export const covered = (id) => COVER.has(id); globalThis.__rpgCovered = covered;
export function cover(p, title) { const k = page(title), c = COVER.get(p.id); if (c?.k !== k) tell(p, k); COVER.set(p.id, { k, n: (c?.n ?? 0) + 1 }); }
/** now: nothing comes after it; else, unless another window has come by then. (one title a tick reaches the screen, and others are sent too: so it is said more than once) */
export function uncover(p, now) {
  const id = p.id, n = COVER.get(id)?.n; if (!n) return;
  const off = () => { if (COVER.get(id)?.n !== n) return; COVER.delete(id); for (const t of [0, 2, 5, 12, 40]) { const f = () => { if (!COVER.has(id)) tell(p, "0"); }; t ? system.runTimeout(f, t) : f(); } };
  now ? off() : system.runTimeout(off, 5);
}
/** a form's own `show`, with the page under it. shut(answer): was it closed for good? */
export async function shown(f, p, title, shut) { cover(p, title); let r, now = true; try { r = await f.show(p); now = !r || r.canceled || !!shut?.(r); return r; } finally { uncover(p, now); } }
/** a form of the add-on's own windows: used as the game's ActionFormData is, the answer is the number of the line as it was given */
// (words that begin with a figure, "2번 · 왕성 앞": the game's window counts with them instead of reading them, and draws nothing at all. A mark that is not seen goes before them)
const word = (v) => typeof v === "string" ? v.replace(/^((?:\[[A-Z_:]+\d?\])*)(?=[\d+.\-])/, "$1§r") : v?.rawtext && typeof v.rawtext[0]?.text === "string" ? { ...v, rawtext: [{ ...v.rawtext[0], text: word(v.rawtext[0].text) }, ...v.rawtext.slice(1)] } : v;
export class Laid {
  constructor() { this.t = ""; this.b = ""; this.l = []; }
  title(t) { this.t = word(t); return this; } body(b) { this.b = b ?? ""; return this; } header() { return this; } label() { return this; } divider() { return this; }
  button(text, icon) { text = word(text); this.l.push(icon ? [text, icon] : [text]); return this; }
  async show(player) {
    for (let page = null, t = this.t; ;) {
      const q = lay(t, this.l, page), f = new Sheet().title(t).body(this.b); for (const l of q.out) f.button(...l);
      const r = await shown(f, player, t, (x) => /^\[CLOSE\]/.test(mark(q.out[x.selection]?.[0]))); if (!r || r.canceled) return r;
      const i = q.at.get(r.selection); if (i === -1 || i === -2) { page = q.page + (i === -1 ? -1 : 1); t = t.replace("[NEW]", ""); continue; }
      return i === undefined ? { canceled: true, cancelationReason: "UserClosed", selection: undefined } : { canceled: false, selection: i };
    }
  }
}
/** How many? A bar from one to `max`. -> the number, or 0 if they went back */
export async function amount(p, title, words, max, now = 1) {
  max = Math.floor(max); if (max < 1) return 0; if (max === 1) return 1;
  const r = await new Fields().title(title).slider(words, 1, max, 1, Math.max(1, Math.min(max, Math.floor(now)))).show(p);
  return !r || r.canceled ? 0 : Math.max(1, Math.min(max, Math.round(r.formValues?.[0]) || 1));
}
