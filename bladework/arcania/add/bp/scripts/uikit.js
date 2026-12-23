// What every window of the add-on does to its words before they are sent (the windows themselves: tools/lineage_ui.py).
//   - colours: the sixteen of the chat are far too loud -> the material colours of the same meaning; soft() for words on the dark picture, ink() for words on the paper; no bold (it smears Korean letters), no row of stars
//   - buttons: one plain colour, one line, what is in brackets only if it is a price or a number
//   - close and back are never lines of the list: close = the X (always there), back = the arrow at the top left
const SOFT = { 0: "f", 8: "7", 1: "s", 9: "s", 3: "s", b: "s", 2: "q", a: "q", 5: "u", d: "u", 6: "p", e: "p", g: "p", 4: "n", c: "n", l: "" };
const INK = { f: "j", 0: "j", i: "j", h: "j", 7: "j", 8: "8", 6: "n", e: "n", g: "n", p: "n", 2: "q", a: "q", 1: "t", 3: "t", 9: "t", b: "t", s: "t", 4: "m", c: "m", 5: "u", d: "u", l: "" };
const turn = (T) => (t) => t.replace(/[★☆]{2,}/g, "").replace(/[★☆✦]\s*(?=\D)/g, "").replace(/§([0-9a-z])/g, (m, k) => (k in T ? (T[k] ? "§" + T[k] : "") : m));
export const bare = (t) => turn({})(t).replace(/§./g, ""), soft = turn(SOFT), ink = turn(INK);
/** string or RawMessage, every written part of it through f */
export const each = (v, f) => typeof v === "string" ? f(v) : Array.isArray(v?.rawtext) ? { ...v, rawtext: v.rawtext.map((x) => each(x, f)) } : typeof v?.text === "string" ? { ...v, text: f(v.text) } : v;
export const plain = (t) => String(typeof t === "string" ? t : (t?.rawtext ?? []).map((x) => x.text ?? "").join("")).replace(/§./g, "").replace(/^(?:\[[A-Z0-9_]+\])+/, "").trim();
const wide = (s) => { let n = 0; for (const c of s) n += c > "ᄀ" ? 2 : 1; return n; };
/** a button's words */
export const label = (v) => {
  if (typeof v !== "string") return each(v, (t) => t.replace(/§./g, ""));
  let t = v.replace(/§./g, "").replace(/\s*\n\s*/g, " ").trim();
  if (wide(t) > 20) { const s = t.replace(/\s*[(（][^()（）0-9]*[)）]\s*$/, ""); if (s) t = s; }
  return t;
};
export const isClose = (t) => /^[×✕✖]?\s*닫기$/.test(plain(t));
export const isBack = (t) => /^(?:◀.*|(?:[←‹<]\s*)?(?:뒤로|돌아가기|메뉴|메뉴로|목록으로)(?:\s*가기)?)$/.test(plain(t));
const RISK = /버리기|삭제|탈퇴|추방|초기화|해산|포기|나가기$/, FIRST = /^(?:수락|완료 보고|보고|장착|손에 들기|사용|먹기|구매|판매|제작|강화|가입|승급)/, MINOR = /^(?:정렬|다음|이전|앞쪽|뒤쪽|새로고침|◀|▶|취소)/;
/** marks for a column of buttons: which one stands out, which ones are dangerous */
export const ranks = (texts) => { let first = texts.some((v) => FIRST.test(plain(v))), want = first; return texts.map((v) => { const t = plain(v); if (RISK.test(t)) return "[DNG]"; if (want && FIRST.test(t)) { want = false; return "[PRI]"; } if (first || MINOR.test(t)) return ""; first = true; return "[PRI]"; }); };
