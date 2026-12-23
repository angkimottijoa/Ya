"""What the scripts of Line Age send to the new windows (tools/lineage_ui.py): patches for build_arcania.py. Their helpers: arcania/add/bp/scripts/uikit.js."""
U, R, F, M = "scripts/ui.js", "scripts/rpgform.js", "scripts/forms.js", "scripts/menu.js"
UI = [
    (U, 'import * as HUD from "./hud.js";\n', 'import * as HUD from "./hud.js";\nimport * as KIT from "./uikit.js";\n', 1),
    (U, "    if (!hasClose && !(this.mode === \"D\" && texts.some(isNav))) out.push({ text: `§l${NAV_CLOSE}`, fn: () => {} });", "    if (!hasClose && this.mode === \"D\" && !texts.some(isNav)) out.push({ text: \"이만 가 볼게요\", fn: () => {} });      // (closing is the X's work, on every window; a talk may also be ended with words)", 1),
    (U, "    return out.map((x) => ({ ...x, marker }));", "    return out.map((x) => ({ ...x, marker: x.fn && x.text.includes(NAV_BACK) ? \"[BACK]\" : marker }));", 1),
    (U, "      const lightSurface = new Set([\"G\", \"H\", \"J\", \"L\"]).has(this.mode);\n", "", 1),
    (U, '''      const bodyText = lightSurface ? { rawtext: bodyRaw.rawtext.map((part) => typeof part.text === "string" ? { ...part, text: part.text.replace(/§[f7]/g, "§8").replace(/§e/g, "§6").replace(/§b/g, "§3").replace(/§a/g, "§2") } : part) } : bodyRaw;''', "      const told = KIT.tidy(KIT.once(bodyRaw, this.sel?.text)), bodyText = this.mode === 'D' || this.mode === 'F' ? KIT.each(told, KIT.soft) : ``;", 1),
    (U, "${this.uiMarker}§l${this.crumb}`", "${this.uiMarker}${KIT.stage(player.id, this.mode + KIT.plain(this.crumb))}${(this.mode === \"D\" ? this.items : this.actions).length > 4 ? \"[LONG]\" : \"\"}${KIT.tally(KIT.plain(this.crumb))}`", 1),
    (U, "      for (const c of this.chips) add(", "      for (const c of this.mode === \"F\" ? this.chips : KIT.chips(this.chips)) add(", 1),
    (U, "      let res;\n", "      let res;\n      try {\n", 1), (U, "      if (!res || res.canceled || res.selection === closeIndex) {\n", "      } finally { KIT.leave(player.id); }\n      if (!res || res.canceled || res.selection === closeIndex) {\n", 1),
    (M, "  scr.action(`정렬: ${SORTS[sort]}`, () => {", "  scr.tab(`${SORTS[sort]}순`, ICON(\"repeat\"), () => {", 1),
    (U, '''        f.button(rt(marker, "§r§l", e.text), e.icon || undefined);''', '''        f.button(rt(marker, "§r", KIT.each(e.text ?? "", /^\\[(S|FA|FG)\\]/.test(marker) ? KIT.bare : marker.startsWith("[I]") && /[HJ]/.test(this.mode) ? KIT.calm : marker.startsWith("[I]") && this.mode === "G" ? KIT.ink : KIT.soft)), e.icon || undefined);''', 1),
    (U, "      const nav = this.navButtons(player);\n      for (const n of nav) if (n.marker === \"[T]\") add(n.marker, n, n.fn);   // 탭 줄 맨 앞\n", '''      const nav = this.navButtons(player).filter((n) => n.marker !== "[BACK]" || this.navDone);
      // back and close stand in the window's corners, never in its lists (and the list starts with its first thing, so no cell of a grid is lost)
      let backBtn = nav.find((n) => n.marker === "[BACK]") ?? null, closeFn = null; const talk = this.mode === "D";
      const keep = (x) => { if (KIT.isClose(x.text)) { closeFn ??= x.fn; return false; } if (KIT.isBack(x.text) && x.fn) { backBtn ??= x; return false; } return true; };
      const items = talk ? this.items : this.items.filter(keep), tabs = this.tabs.filter(keep), actions = this.actions.filter(keep), raws = this.raws.filter(keep), marks = KIT.ranks(actions.map((a) => a.text));
      // what is chosen already is tapped again = its first action (the bag: wear, hold, use)
      const main = actions[marks.indexOf("[PRI]")], again = this.mode === "G" && main && /^(?:장착|손에 들기|사용|먹기)/.test(KIT.plain(main.text)) ? main.fn : null;
''', 1),
    (U, "      for (const it of this.items) add(", "      for (const it of items) add(", 1), (U, "${it.mark ?? \"\"}`, it, it.fn);", "${it.mark ?? \"\"}`, it.on ? { ...it, text: KIT.each(it.text ?? \"\", KIT.bare) } : it, it.on && again ? again : it.fn);", 1),
    (U, "      for (const t of this.tabs) add(", "      for (const t of tabs) add(", 1), (U, "      for (const a of this.actions) add(\"[A]\", { text: a.text }, a.fn);", "      actions.forEach((a, k) => add(`[A]${marks[k]}`, { text: KIT.label(a.text) }, a.fn));", 1),
    (U, "      for (const r of this.raws) add(r.marker, r, r.fn);", "      for (const r of raws) add(r.marker === \"[FG]\" && /부족|없습니다|최대|불가/.test(KIT.plain(r.text)) ? \"[FG][NO]\" : r.marker, r, r.fn);", 1),
    (U, "if (n.marker !== \"[T]\" && n.marker !== \"[A]\") add(n.marker, n, n.fn);", "if (n.marker !== \"[T]\" && n.marker !== \"[A]\" && n.marker !== \"[BACK]\") add(n.marker, n, n.fn);", 1),
    (U, "      add(\"[CLOSE]\", { text: \"\" }, () => {});\n", "      add(\"[CLOSE]\", { text: \"\" }, () => {});\n      if (backBtn) add(\"[BACK]\", { text: \"\" }, backBtn.fn);\n      if (this.mode !== \"D\" && this.mode !== \"F\") KIT.say(f, told);\n", 1),
    (U, "res.selection === closeIndex) {\n", "res.selection === closeIndex) {\n        if (closeFn && res?.selection === closeIndex) await closeFn();\n", 1),
    # the talk and the quest windows
    (R, 'import { ActionFormData } from "@minecraft/server-ui";\n', 'import { ActionFormData } from "@minecraft/server-ui";\nimport * as KIT from "./uikit.js";\n', 1),
    (R, '''this.t = `[RPG:${this.mode}]§l${String(t ?? "").replace(/^(§.)*/, (m) => m.replace(/§l/g, ""))}`;''', "this.t = `[RPG:${this.mode}]${KIT.plain(t ?? \"\")}`;", 1),
    (R, '''    return { text: this.backFn ? "§l◀ 뒤로" : "§l× 닫기", mark: this.mode === "D" ? "[I]" : "[T]", i: this.backFn ? -2 : -3 };''', '''    if (this.backFn) return { text: "◀ 뒤로", mark: "[BACK]", i: -2 };
    return this.mode === "D" ? { text: "이만 가 볼게요", mark: "[I]", i: -3 } : null;''', 1),
    (R, "new ActionFormData().title(this.t)", "new ActionFormData().title(this.t.replace(/^(\\[RPG:.\\])/, (m) => m + KIT.stage(p.id, this.t) + (this.btns.filter((x) => x.mark === (this.mode === 'D' ? '[I]' : '[A]')).length > 4 ? '[LONG]' : '')))", 1), (R, "    const r = await f.show(p);\n", "    if (this.mode !== 'D') KIT.say(f, KIT.tidy(this.b));\n    const r = await f.show(p); KIT.leave(p.id);\n", 1),
    (R, ".body(this.b);", ".body(this.mode === 'D' ? KIT.each(KIT.tidy(this.b), KIT.soft) : \"\");", 1),
    (R, "    if (nav && nav.mark === \"[T]\") list.push(nav);\n    list.push(...this.btns);\n", "    const own = this.mode === \"D\" ? this.btns : this.btns.filter((x) => !(x.i >= 0 && KIT.isClose(x.text)));      // (a line that only closes: the X does that)\n    const marks = KIT.ranks(own.filter((x) => x.mark === \"[A]\").map((x) => x.text)); let k = 0;\n    list.push(...own.map((x) => x.mark === \"[A]\" ? { ...x, mark: `[A]${marks[k++]}`, text: KIT.label(x.text) } : x));\n", 1),
    (R, "if (nav && nav.mark !== \"[T]\") list.push(nav);", "if (nav) list.push(nav);", 1),
    (R, "f.button(`${x.mark}§r§l${x.text}`, x.icon || undefined);", "f.button(typeof x.text === \"string\" ? `${x.mark}§r${KIT.soft(x.text)}` : { rawtext: [{ text: `${x.mark}§r` }, KIT.each(x.text, KIT.soft)] }, x.icon || undefined);", 1),
    # every plain form of the add-on
    (F, 'import * as UI from "@minecraft/server-ui";\n', 'import * as UI from "@minecraft/server-ui";\nimport * as KIT from "./uikit.js";\n', 1),
    (F, '''    const need = !rpg && !this.btns.some(isNav);
    const first = need && this.btns.length > 5;
    if (first) f.button(CLOSE_LABEL);
    for (const [op, a] of this.ops) { try { f[op](...a); } catch {} }
    if (need && !first) f.button(CLOSE_LABEL);
    const r = await f.show(player);
    if (!need || !r || r.canceled) return r;
    const at = first ? 0 : this.btns.length;
    if (r.selection === at) return { canceled: true, cancelationReason: "UserClosed", selection: undefined };
    return first ? { canceled: false, selection: r.selection - 1 } : r;''', '''    // lines that only close are left out (the window's X does it), the first line that goes back becomes the arrow at the top left; what comes back is the number the caller gave
    const at = []; let n = 0, back = false, told = null; const sheet = !rpg || !["[RPG:D]", "[RPG:F]"].includes(this.t.slice(0, 7));
    for (const [op, a] of this.ops) {
      try {
        if (op === "body" && sheet) { told = a[0]; continue; }
        if (op !== "button") { f[op](...(rpg ? a : [op === "title" ? KIT.each(a[0], KIT.plain) : KIT.each(a[0], KIT.ink)])); continue; }
        const i = n++; let [text, ...rest] = a;
        if (!rpg) { if (KIT.isClose(text)) continue; if (!back && KIT.isBack(text)) { back = true; text = "[BACK]"; rest = []; } else text = KIT.each(text, KIT.ink); }
        f.button(text, ...rest); at.push(i);
      } catch {}
    }
    if (!at.length) { f.button("확인"); at.push(-1); }
    if (told) KIT.say(f.body(""), KIT.tidy(told));
    const r = await f.show(player);
    if (!r || r.canceled) return r;
    return at[r.selection] === -1 ? { canceled: true, cancelationReason: "UserClosed", selection: undefined } : { canceled: false, selection: at[r.selection] };''', 1),
    (M, "scr.chip(ICON(\"star\"), home && RK.rankChip", "scr.chip(ICON(\"star\"), false && RK.rankChip", 1),
    (M, "    scr.body(`${rkFull ? `${rkFull}§r\\n\\n` : \"\"}§8${(() =>", "    scr.body(scr.raws.find((r) => r.marker === \"[HOME_STATS]\")?.text ?? `${rkFull ? `${rkFull}§r\\n\\n` : \"\"}§8${(() =>", 1),
    (M, 'ICON(t <= curTier ? "star" : "close")', 'ICON(t <= curTier ? "star" : "lock")', 1), (M, 'scr.select(J.TIER_NAMES[tier], ICON("close"));', 'scr.select(J.TIER_NAMES[tier], ICON("lock"));', 1),
    ("scripts/enhance.js", "  SCROLLS.forEach((sc, i) => scr.chip(`textures/items", "  SCROLLS.forEach((sc, i) => countItem(p, sc.id) && scr.chip(`textures/items", 1), ("scripts/enhance.js", "  STONES.forEach((st, i) => scr.chip(`textures/items", "  STONES.forEach((st, i) => (countItem(p, st.id) || !i) && scr.chip(`textures/items", 1),
    ("scripts/rank.js", 'ICON(i <= t ? "star" : "close")', 'ICON(i <= t ? "star" : "lock")', 1),
]
from lineage_ui_words import WORDS
UI += [(M, 'import { world, system, EquipmentSlot } from "@minecraft/server";', 'import * as KIT from "./uikit.js";\n' + 'import { world, system, EquipmentSlot } from "@minecraft/server";', 1),
    # a window of the journal has much to tell: its buttons stand two by two (they come first in the form, so the grid that holds them has no holes)
    (U, "      const bodyRaw = rt(this.bodyText);\n", "      const bodyRaw = rt(this.bodyText);\n      const two = this.mode === \"Q\" ? KIT.pair(this.actions.filter((a) => !KIT.isClose(a.text) && !(KIT.isBack(a.text) && a.fn))) : null;\n", 1),
    (U, '${(this.mode === "D" ? this.items : this.actions).length > 4 ? "[LONG]" : ""}', '${two ? KIT.pairs(two.length) : (this.mode === "D" ? this.items : this.actions).length > 4 ? "[LONG]" : ""}', 1),
    (U, "      for (const it of items) add(", "      if (two) { const m = KIT.ranks(two.map((a) => a.text)); two.forEach((a, k) => add(`[A]${m[k]}`, a, a.fn)); }\n      for (const it of items) add(", 1),
    (U, "      actions.forEach((a, k) => add(", "      if (!two) actions.forEach((a, k) => add(", 1),
] + WORDS
