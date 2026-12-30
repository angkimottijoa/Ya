// The storage in the menu (rpg:vchest behind it): the chest's 27 places over the bag's 36, and a touch carries a thing across at once, as in a chest.
// It is the bag's own window (tools/lineage_ui.py: chest), its lines in the bag's places (uikit.js PLACE), the chest's where what is worn stands otherwise. Nothing here holds a thing: every touch is one move between the chest's own container and the bag's, and only if what was touched still lies there.
import { system } from "@minecraft/server";
import { ActionFormData as Sheet } from "@minecraft/server-ui";
import * as KIT from "./uikit.js";
import * as HUD from "./hud.js";
const at_ = (k) => KIT.PLACE[k][0], AT = { close: at_("[CLOSE]"), back: at_("[BACK]"), face: at_("[S]"), pages: at_("[T]"), how: at_("[T]") + 5, left: at_("[AL]"), right: at_("[AR]"), note: at_("[W]"), bag: at_("[I]"), chest: at_("[HG1]"), all: KIT.PLACES };
const ICO = "textures/ui/rpg/icons/", HOW = [["", (n) => n], ["절반 옮기기", (n) => Math.ceil(n / 2)], ["하나 옮기기", () => 1]], WAY = new Map();
const BAG = [...Array(27).keys()].map((k) => k + 9).concat([0, 1, 2, 3, 4, 5, 6]);      // (a thing that comes out lies in the bag first, then in the seven slots at hand; the last two are the menu's and the parry's)
const bagOf = (p) => p.getComponent("minecraft:inventory").container, same = (a, b) => !!a && !!b && a.typeId === b.typeId && a.amount === b.amount && a.nameTag === b.nameTag;
const slotOf = (k) => k < 27 ? k + 9 : k - 27;
/** n pieces of a stack into another container: onto stacks of its own kind, then into an empty place -> how many went */
export function carry(from, i, to, order, n) {
  const it = from.getItem(i); if (!it) return 0; n = Math.min(n, it.amount); let left = n, room = -1;
  for (const k of order) {
    const o = to.getItem(k); if (!o) { if (room < 0) room = k; continue; } if (!left || o.amount >= o.maxAmount || !o.isStackableWith(it)) continue;
    const m = Math.min(o.maxAmount - o.amount, left); o.amount += m; to.setItem(k, o); left -= m;
  }
  if (left && room >= 0) { if (left === it.amount) { from.moveItem(i, room, to); return n; } const c = it.clone(); c.amount = left; to.setItem(room, c); left = 0; }
  const gone = n - left; if (gone >= it.amount) from.setItem(i, undefined); else if (gone) { it.amount -= gone; from.setItem(i, it); } return gone;
}
/** kit: what menu.js knows of things (fixed, iconOf, rarity, name) */
export async function openBox(p, kit, back) {
  const V = globalThis.__rpgVChest; if (!V) return back?.();
  let page = 1, note = null, end = null; try { page = p.getDynamicProperty("rpg:vc_page") || 1; } catch {}
  const box = () => { const s = V.sessionOf(p.id); try { return s?.ent?.isValid && s.ownerId === p.id && s.page === page ? s.ent.getComponent("minecraft:inventory").container : null; } catch { return null; } };
  const enter = () => { if (box()) { V.sessionOf(p.id).form = true; return true; } if (p.dimension.id !== "minecraft:overworld") { p.sendMessage("§c가상 상자는 오버월드에서만 열 수 있습니다."); return false; } page = Math.max(1, Math.min(V.pagesOf(p), page)); if (!V.openPage(p, page, null, true)) return false; const s = V.sessionOf(p.id); if (s) s.form = true; return !!box(); };
  HUD.holdForScreen(p);
  try {
    for (let first = true; ; first = false) {
      if (!enter()) return; const c = box(), bag = bagOf(p), l = Array.from({ length: AT.all }, () => ["[-]"]), acts = new Map(), put = (at, text, pic, fn) => { l[at] = pic ? [text, pic] : [text]; if (fn) acts.set(at, fn); };
      const how = WAY.get(p.id) ?? 0, have = V.pagesOf(p), max = Math.min(5, V.cfg().max); let used = 0;
      const cell = (at, it, fn) => put(at, `[I][R${it ? kit.rarity(it) || 0 : 0}][HI]${it && it.amount > 1 ? `§r${it.amount}` : ""}`, it ? kit.iconOf(it.typeId) : null, fn);
      const move = (it, go) => () => { const n = go(); note = { it, text: typeof n === "string" ? n : !n ? "빈 칸이 없습니다" : `${n}개 ${note?.out ? "꺼냈습니다" : "넣었습니다"}` }; if (typeof n === "number" && n) p.playSound("random.pop", { volume: .5 }); };
      for (let k = 0; k < 27; k++) { const it = c.getItem(k); if (it) used++; cell(AT.chest + k, it, it && (() => { const b = box(); if (!b || !same(b.getItem(k), it)) return; note = { out: true }; move(it, () => carry(b, k, bagOf(p), BAG, HOW[how][1](it.amount)))(); })); }
      for (let k = 0; k < 36; k++) { const i = slotOf(k), it = bag.getItem(i); cell(AT.bag + k, it, it && (() => { const b = box(), g = bagOf(p); if (!b || !same(g.getItem(i), it)) return; note = null; move(it, () => kit.fixed(it) || !V.canStore(it) ? "보관할 수 없는 물건" : carry(g, i, b, [...Array(27).keys()], HOW[how][1](it.amount)))(); })); }
      put(AT.close, "[CLOSE]", null, () => false); if (back) put(AT.back, "[BACK]", null, () => { end = back; return false; });
      for (let k = 1; k <= max; k++) put(AT.pages + k - 1, `[T]${k === page ? "[ON]" : ""}§r${k}번 상자`, `${ICO}${k > have ? "lock" : "bag"}`, () => { if (k > have) { end = () => V.buyPage(p, back); return false; } if (k !== page) { V.closeOf(p); page = k; note = null; } });
      HOW.forEach(([t], k) => k && put(AT.how + k - 1, `[T]${k === how ? "[ON]" : ""}${t}`, `${ICO}repeat`, () => { WAY.set(p.id, k === how ? 0 : k); if (WAY.size > 200) WAY.delete(WAY.keys().next().value); }));
      put(AT.left, "[AL]재료 넣기", null, () => { const n = V.depositMats(p); note = { text: n ? `재료 ${n}개를 넣었습니다` : "넣을 재료가 없습니다" }; });
      put(AT.right, "[AR]모두 꺼내기", null, () => { const b = box(), g = bagOf(p); let n = 0; if (b) for (let k = 0; k < 27; k++) { const it = b.getItem(k); if (it) n += carry(b, k, g, BAG, it.amount); } note = { text: n ? `${n}개 꺼냈습니다` : used ? "빈 칸이 없습니다" : "비어 있습니다" }; });
      put(AT.left + 1, "[AL]상자 정리", null, () => { V.sortOpen(p); note = { text: "정리했습니다" }; });
      put(AT.right + 1, "[AR]끌어 옮기기", null, () => { end = () => { V.closeOf(p); V.openPage(p, page); }; return false; });      // (the game's own chest: a script can not open it, so it stands before them and is touched once)
      put(AT.face, note?.it ? { rawtext: [{ text: "[S]§r" }, ...[kit.name(note.it)].flat().map((x) => typeof x === "string" ? { text: x } : x)] } : `[S]§r${page}번 상자`, note?.it ? kit.iconOf(note.it.typeId) : `${ICO}bag`);
      put(AT.note, `[W1]§r${note?.text ?? `(${used}/27)`}`); put(AT.note + 1, "[W3]§r누르면 반대쪽으로 옮겨집니다");
      const title = `[RPG:L]${first ? "[NEW]" : ""}[HOME][BT][VC][PICK]가상 상자 ${page}번 (${used}/27)`, f = new Sheet().title(title).body(""); for (const [t, i] of l) i ? f.button(t, i) : f.button(t);
      let r; for (let k = 0; k < 4; k++) { r = await KIT.shown(f, p, title, (x) => x.selection === AT.close); if (!r?.canceled || r.cancelationReason !== "UserBusy") break; await new Promise((ok) => system.runTimeout(ok, 2)); }
      if (!r || r.canceled) return; if (acts.get(r.selection)?.() === false) return;
    }
  } catch (e) { console.warn(`[Arcania] storage: ${e}`); } finally { try { V.closeOf(p); } catch {} HUD.releaseScreen(p); if (end) await end(); }
}
