// What every window of the add-on does to its words before they are sent (the windows themselves: tools/lineage_ui.py).
//   - colours: the sixteen of the chat are far too loud -> three greys and one warning; no bold (it smears Korean letters), no row of stars
//   - buttons: one plain colour, one line, what is in brackets only if it is a price or a number
//   - close and back are never lines of the list: close = the X (always there), back = the arrow at the top left
// (black windows: running words grey, what was coloured to be noticed is white, only what is bad keeps a colour)
const SOFT = { f: "i", j: "i", h: "i", 7: "7", 8: "7", 0: "i", 1: "f", 9: "f", 3: "f", b: "f", s: "f", t: "f", 2: "f", a: "f", q: "f", 5: "f", d: "f", u: "f", 6: "f", e: "f", g: "f", p: "f", 4: "n", c: "n", m: "n", l: "" };
const turn = (T) => (t) => t.replace(/[★☆]{2,}/g, "").replace(/[★☆✦]\s*(?=\D)/g, "").replace(/§8(?=[|▏▎▍▌▋▊▉█░▒▓■□]{2})/g, "§\u0001").replace(/§([0-9a-z])/g, (m, k) => (k in T ? (T[k] ? "§" + T[k] : "") : m)).replace(/§\u0001/g, "§8");
export const bare = (t) => turn({})(t).replace(/§./g, ""), soft = turn(SOFT), ink = soft, calm = (t) => soft(t).replace(/§n/g, "§f");
/** string or RawMessage, every written part of it through f */
export const each = (v, f) => typeof v === "string" ? f(v) : Array.isArray(v?.rawtext) ? { ...v, rawtext: v.rawtext.map((x) => each(x, f)) } : typeof v?.text === "string" ? { ...v, text: f(v.text) } : v;
export const plain = (t) => String(typeof t === "string" ? t : (t?.rawtext ?? []).map((x) => x.text ?? "").join("")).replace(/§./g, "").replace(/^(?:\[[A-Z0-9_]+\])+/, "").trim();
/** a button's words */
export const label = (v) => {
  if (typeof v !== "string") return each(v, (t) => t.replace(/§./g, ""));
  let t = v.replace(/§./g, "").replace(/\s*\n\s*/g, " ").trim();
  const s = t.replace(/\s*[(（](?![^()（）]*(?:없음|부족|불가|잠김|대기|전부|처음부터|초기화))[^()（）0-9]*[)）]\s*$/, ""); if (s) t = s;      // (a price, a number or what will be lost stays)
  return t;
};
export const isClose = (t) => /^[×✕✖]?\s*닫기$/.test(plain(t));
export const isBack = (t) => /^(?:◀.*|(?:[←‹<]\s*)?(?:뒤로|돌아가기|메뉴|메뉴로|목록으로)(?:\s*가기)?)$/.test(plain(t));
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
/** the line of chips: on a narrow screen its end is lost, so what belongs to this window stands before what is always the same */
export const chips = (list) => { const w = (c) => /\/star$/.test(c.icon ?? "") ? 3 : /\/nstar$/.test(c.icon ?? "") ? 2 : /\/(?:level|gold)$/.test(c.icon ?? "") ? 0 : 1; return list.length < 4 ? list : [...list].sort((a, b) => w(a) - w(b)); };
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
