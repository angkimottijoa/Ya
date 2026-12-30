// A trade between two players, and the cheques: gold made into a thing that can be handed over.
// The trade's window is the bag's (tools/lineage_ui.py: chest, [TR]): above, on the left what I give and on the right what they give; below, my bag. Whatever one of them changes stands on the other's screen at once (their window is shut and opened anew).
//   Nothing leaves a bag before both have said yes. What is offered is only noted (which place, how many of it), and the note is looked at again against what really lies there every time.
//   A yes is a yes to what stood on the screen: if anything has changed since, it does not count, and any change takes both back. Then all of it moves within one tick, or none of it.
//   A cheque's worth stands in the world's record under its number, never on the thing: a copy is worth nothing once one of them was cashed.
import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData as Sheet, ModalFormData, uiManager } from "@minecraft/server-ui";
import { Screen, rt } from "./ui.js";
import * as KIT from "./uikit.js";
import * as HUD from "./hud.js";
import { data, addGold, notify, msg } from "./player.js";
import { readJSON, writeJSON, canStore } from "./vchest.js";
import { ICON, rarity, weaponInfo, iconOf, itemName, inv } from "./itemdb.js";
import { ownerTail } from "./lorefmt.js";
import { getEnh } from "./enhance.js";

export const RULE = { least: 1000, most: 1e9, cheques: 100, side: 12, wait: 600 };
const comma = (n) => String(Math.floor(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ","), gold = (n) => `${comma(n)}G`, online = (id) => world.getAllPlayers().find((p) => p.id === id) ?? null, later = (n) => new Promise((ok) => system.runTimeout(ok, n));
const sound = (p, id, o) => { try { p.playSound(id, o); } catch {} }, raw = (v) => (typeof v === "string" ? { text: v } : v), cheque = (it) => !!it?.typeId.startsWith("rpg:cheque_");
/** "1만 5천", "1.5만", "30,000" -> a number (NaN: not one) */
export function money(s) { s = String(s ?? "").replace(/[,\s]|골드|[Gg]$/g, ""); if (/^\d+$/.test(s)) return Number(s); if (!/^(?:\d+(?:\.\d+)?[억만천])+\d*$/.test(s)) return NaN; let t = 0; for (const m of s.matchAll(/(\d+(?:\.\d+)?)([억만천])?/g)) t += Number(m[1]) * ({ 억: 1e8, 만: 1e4, 천: 1e3 }[m[2]] ?? 1); return Math.floor(t + 1e-6); }
async function ask(p, title, words, hint, now = "") { const f = new ModalFormData().title(title).textField(words, hint, now); let r; for (let k = 0; k < 4; k++) { r = await f.show(p); if (!r?.canceled || r.cancelationReason !== "UserBusy") break; await later(2); } return !r || r.canceled ? null : r.formValues[0]; }

// ───────── cheques ─────────
export const tierOf = (n) => n < 1e4 ? 1 : n < 1e5 ? 2 : n < 1e6 ? 3 : 4; const CHQ = "rpg:chq", HOLD = new Map();
export function draw(p, n) {
  if (!Number.isFinite(n) || n < RULE.least) return `${gold(RULE.least)}부터 만들 수 있습니다`; if (n > RULE.most) return `${gold(RULE.most)}까지 만들 수 있습니다`; if (data(p).gold < n) return "골드가 부족합니다"; if (inv(p).emptySlotsCount < 1) return "가방에 빈 칸이 없습니다"; if (OF.has(p.id)) return "거래 중에는 만들 수 없습니다";
  const r = readJSON(CHQ, { n: 0, l: {} }); if (Object.values(r.l).filter((c) => c[1] === p.id).length >= RULE.cheques) return "아직 쓰지 않은 수표가 너무 많습니다";
  const no = `${++r.n}-${Math.floor(Math.random() * 1e6).toString(36)}`, it = new ItemStack(`rpg:cheque_${tierOf(n)}`, 1); it.nameTag = `§r§f수표 ${gold(n)}`; it.setLore([`§7발행 §f${p.name}`, `§8번호 ${r.n}`, "§7들고 화면을 누르면 골드로 바뀝니다"]); it.setDynamicProperty("rpg:chq", no);
  r.l[no] = [n, p.id, p.name]; writeJSON(CHQ, r); addGold(p, -n); inv(p).addItem(it); HOLD.set(p.id, system.currentTick + 30); return `!${gold(n)} 수표를 만들었습니다`;
}
/** what a cheque is worth now (0: it was cashed already) */
const worth = (it) => { try { return readJSON(CHQ, { l: {} }).l[it.getDynamicProperty("rpg:chq")]?.[0] ?? 0; } catch { return 0; } };
/** the cheque in the hand becomes gold */
export function cash(p) {
  if (!p?.isValid || system.currentTick < (HOLD.get(p.id) ?? 0) || OF.has(p.id) || KIT.covered(p.id)) return false; const bag = inv(p), i = p.selectedSlotIndex, it = bag.getItem(i); if (!cheque(it)) return false;
  const no = it.getDynamicProperty("rpg:chq"), r = readJSON(CHQ, { n: 0, l: {} }), c = r.l[no]; HOLD.set(p.id, system.currentTick + 10); bag.setItem(i, undefined);
  if (!c) { notify(p, "§c이미 쓴 수표입니다"); sound(p, "note.bass"); return false; }
  delete r.l[no]; writeJSON(CHQ, r); addGold(p, c[0]); notify(p, `§6+${gold(c[0])}`); msg(p, `§f수표를 골드로 바꿨습니다 §6+${gold(c[0])}${c[1] === p.id ? "" : ` §7(${c[2]}님의 수표)`}`); sound(p, "random.levelup", { volume: .6, pitch: 1.4 }); return true;
}
// (a light touch may only swing the arm, and only the other pack hears that: it says so with rpg:cheque)
world.afterEvents.itemUse.subscribe(({ itemStack, source: p }) => { if (cheque(itemStack)) system.run(() => cash(p)); });
system.afterEvents.scriptEventReceive.subscribe(({ id, sourceEntity: p }) => { if (id === "rpg:cheque" && p?.typeId === "minecraft:player") cash(p); });

// ───────── what lies on the table ─────────
const OF = new Map(), CALL = new Map();      // OF: player -> the trade they are in; CALL: who was asked -> { from, until }
const BAG = [...Array(27).keys()].map((k) => k + 9).concat([0, 1, 2, 3, 4, 5, 6]), slotOf = (k) => (k < 27 ? k + 9 : k - 27);
const ench = (it) => { try { return (it.getComponent("minecraft:enchantable")?.getEnchantments() ?? []).map((x) => [String(x.type?.id ?? x.type).replace("minecraft:", ""), x.level]); } catch { return []; } }, worn = (it) => { try { const d = it.getComponent("minecraft:durability"); return d?.damage ? Math.round((1 - d.damage / d.maxDurability) * 100) : 100; } catch { return 100; } };
/** what makes this very thing what it is (not how many of it, nor its words, which are brought up to date now and then) */
const mark = (it) => { let no = ""; if (cheque(it)) try { no = it.getDynamicProperty("rpg:chq"); } catch {} return [it.typeId, it.nameTag ?? "", getEnh(it), worn(it), ench(it).join(), no].join("|"); };
export function barred(it, fixed) {
  if (fixed(it) || /^rpg:(?:menu$|quest_|skill|memory_book|rex_clue)/.test(it.typeId) || !canStore(it)) return "건넬 수 없는 물건"; let bound = false; try { bound = !!it.keepOnDeath || ownerTail(it.getLore()).length > 0; } catch {} return bound ? "귀속된 물건" : cheque(it) && !worth(it) ? "이미 쓴 수표" : "";
}
const other = (T, id) => (T.a === id ? T.b : T.a);
/** something has changed: no yes stands any longer */
function changed(T, by) { T.v++; for (const id of [T.a, T.b]) if (T.of[id].ok) { T.of[id].ok = false; if (id !== by) T.note[id] = { text: "상대가 바꿔서 확정이 풀렸습니다" }; } fresh(T); }
/** the notes held against the bags: what is no longer there is no longer offered -> was all of it there? */
function sound_(T) { let good = true; for (const id of [T.a, T.b]) { const p = online(id), s = T.of[id]; if (!p) return false; const bag = inv(p), l = s.items.filter((e) => { const it = bag.getItem(e.slot); return it && it.amount >= e.n && mark(it) === e.mark; }); if (l.length !== s.items.length || s.gold > data(p).gold) { s.items = l; s.gold = Math.min(s.gold, data(p).gold); good = false; } } if (!good) changed(T); return good; }
/** the windows that show something old are shut; their players' own loops open them again */
function fresh(T) { if (T.soon) return; T.soon = true; T.r++; system.runTimeout(() => { T.soon = false; if (T.over) return; for (const id of [T.a, T.b]) if (T.at[id] !== undefined && T.at[id] !== T.r) { const p = online(id); if (!p) continue; T.push.add(id); try { uiManager.closeAllForms(p); } catch { T.push.delete(id); } } }, 6); }
function finish(T, words, tell = true) {
  if (T.over) return; T.over = true; OF.delete(T.a); OF.delete(T.b);
  for (const id of [T.a, T.b]) { const p = online(id); if (!p) continue; if (tell && words) { msg(p, words); sound(p, "note.bass"); } if (T.at[id] !== undefined) try { uiManager.closeAllForms(p); } catch {} }
}
const free = (p, s) => { const bag = inv(p); return BAG.filter((i) => { const it = bag.getItem(i), e = s.items.find((x) => x.slot === i); return !it || (e && e.n >= it.amount); }).length; };
function putIn(p, it) {
  const bag = inv(p); let room = -1; for (const i of BAG) { const o = bag.getItem(i); if (!o) { if (room < 0) room = i; continue; } if (o.amount < o.maxAmount && o.isStackableWith(it)) { const m = Math.min(o.maxAmount - o.amount, it.amount); o.amount += m; bag.setItem(i, o); if (m >= it.amount) return; it.amount -= m; } }
  if (room >= 0) bag.setItem(room, it); else p.dimension.spawnItem(it, p.location);
}
/** both have said yes -> "" (done), or why not */
function settle(T) {
  const A = online(T.a), B = online(T.b); if (!A || !B) return "상대가 없습니다"; if (!sound_(T)) return "물건이 바뀌었습니다"; const a = T.of[T.a], b = T.of[T.b];
  for (const [p, s, o] of [[A, a, b], [B, b, a]]) if (free(p, s) < o.items.length) { changed(T); return `${p.name}님의 가방에 빈 칸이 부족합니다`; }
  const take = (p, s) => { const bag = inv(p); return s.items.map((e) => { const it = bag.getItem(e.slot), c = it.clone(); c.amount = e.n; if (it.amount > e.n) { it.amount -= e.n; bag.setItem(e.slot, it); } else bag.setItem(e.slot, undefined); return c; }); };
  const fromA = take(A, a), fromB = take(B, b), said = (p, q, l, g) => { const w = l.flatMap((it, k) => [{ text: k ? ", " : "" }, raw(itemName(it)), { text: it.amount > 1 ? ` ×${it.amount}` : "" }]); if (g) w.push({ text: `${w.length ? ", " : ""}§6${gold(g)}§f` }); p.sendMessage({ rawtext: [{ text: `§6[Line Age]§r §f${q.name}님과 거래했습니다${w.length ? "\n§7받은 것 §f" : ""}` }, ...w] }); sound(p, "random.levelup", { volume: .6, pitch: 1.3 }); };
  const toA = [...fromB], toB = [...fromA], wa = toA.map((x) => x.clone()), wb = toB.map((x) => x.clone()); if (b.gold !== a.gold) { addGold(A, b.gold - a.gold); addGold(B, a.gold - b.gold); }
  for (const it of toA) putIn(A, it); for (const it of toB) putIn(B, it); for (const p of [A, B]) HOLD.set(p.id, system.currentTick + 30); said(A, B, wa, b.gold); said(B, A, wb, a.gold); finish(T, "", false); return "";
}

// ───────── the window of the trade ─────────
const at_ = (k) => KIT.PLACE[k][0], AT = { close: at_("[CLOSE]"), face: at_("[S]"), tabs: at_("[T]"), left: at_("[AL]"), right: at_("[AR]"), note: at_("[W]"), bag: at_("[I]"), table: at_("[HG1]") }, HOW = ["전부 올리기", "절반 올리기", "하나 올리기"], TAKE = [(n) => n, (n) => Math.ceil(n / 2), () => 1], WAY = new Map();
const ENCH = { sharpness: "날카로움", protection: "보호", unbreaking: "내구성", efficiency: "효율", mending: "수선", power: "힘", infinity: "무한", fire_aspect: "발화", looting: "약탈", fortune: "행운", silk_touch: "섬세한 손길", knockback: "밀치기", feather_falling: "가벼운 착지", thorns: "가시", flame: "화염", punch: "밀어내기", smite: "강타", respiration: "호흡", depth_strider: "물갈퀴" };
function facts(it) { const w = weaponInfo(it.typeId), o = [], e = getEnh(it); if (cheque(it)) return [worth(it) ? `${gold(worth(it))}로 바꿀 수 있습니다` : "이미 쓴 수표입니다"]; if (e) o.push(`강화 +${e}`); if (w?.atk) o.push(`기초 공격력 ${w.atk}`); if (w?.def) o.push(`방어력 ${w.def}`); if (worn(it) < 100) o.push(`내구도 ${worn(it)}%`); for (const [k, v] of ench(it)) o.push(`${ENCH[k] ?? k} ${v}`); try { o.push(...it.getLore().map((s) => KIT.plain(s)).filter(Boolean).slice(0, 8)); } catch {} return o; }
async function view(p, T, kit) {
  const me = T.of[p.id], oid = other(T, p.id), they = T.of[oid]; let busy = 0; HUD.holdForScreen(p);
  try {
    for (let first = true; !T.over; first = false) {
      const q = online(oid); if (!q) { finish(T, "§7상대가 나가 거래가 취소되었습니다"); break; } sound_(T); T.push.delete(p.id);
      const bag = inv(p), v = T.v, l = Array.from({ length: KIT.PLACES }, () => ["[-]"]), acts = new Map(), put = (at, text, pic, fn) => { l[at] = pic ? [text, pic] : [text]; if (fn) acts.set(at, fn); }, how = WAY.get(p.id) ?? 0, note = T.note[p.id];
      const cell = (at, it, n, on, fn) => put(at, `[I][R${it ? rarity(it) || 0 : 0}][HI]${on ? "[ON]" : ""}${n > 1 ? `§r${n}` : ""}`, it ? iconOf(it.typeId) : null, fn), say = (it, text = "", facts_ = null) => { T.note[p.id] = { it, text, facts: facts_ }; };
      const locked = () => { if (!me.ok) return false; say(null, "확정을 먼저 취소하세요"); return true; };
      for (let k = 0; k < RULE.side; k++) {
        const row = Math.floor(k / 4) * 9, e = me.items[k], o = they.items[k], it = e && bag.getItem(e.slot), ot = o && inv(q).getItem(o.slot);
        cell(AT.table + row + (k % 4), it, e?.n, it && me.ok, it && (() => { if (locked() || me.items[k] !== e) return; me.items.splice(k, 1); say(it, "내렸습니다"); changed(T, p.id); sound(p, "random.pop", { volume: .5, pitch: .8 }); }));
        cell(AT.table + row + 5 + (k % 4), ot, o?.n, ot && they.ok, ot && (() => say(ot, "", facts(ot))));
      }
      for (let k = 0; k < 36; k++) {
        const i = slotOf(k), it = bag.getItem(i), e = me.items.find((x) => x.slot === i), n = it ? it.amount - (e?.n ?? 0) : 0;
        cell(AT.bag + k, n > 0 ? it : null, n, false, n > 0 && (() => {
          if (locked()) return; const now = inv(p).getItem(i), no = !now || mark(now) !== mark(it) ? "물건이 바뀌었습니다" : barred(now, kit.fixed) || (!e && me.items.length >= RULE.side ? `${RULE.side}칸까지 올릴 수 있습니다` : ""); if (no) { say(it, no); return sound(p, "note.bass"); }
          const m = Math.min(TAKE[how](n), now.amount - (e?.n ?? 0)); if (m < 1) return; if (e) e.n += m; else me.items.push({ slot: i, n: m, mark: mark(now) }); say(it, `${m}개 올렸습니다`); changed(T, p.id); sound(p, "random.pop", { volume: .5 });
        }));
      }
      const stop = () => finish(T, `§7${p.name}님이 거래를 취소했습니다`); put(AT.close, "[CLOSE]", null, stop);
      put(AT.tabs, "[T]골드 올리기", ICON("gold"), async () => { if (locked()) return; const r = await ask(p, "골드 올리기", `금액 (가진 골드 ${gold(data(p).gold)})`, "예: 30000, 3만", me.gold ? String(me.gold) : ""); if (r === null || T.over || me.ok) return; const n = String(r).trim() ? money(r) : 0; if (!Number.isFinite(n) || n < 0) return say(null, "금액을 다시 적어 주세요"); if (n > data(p).gold) return say(null, "골드가 부족합니다"); if (n === me.gold) return; me.gold = n; say(null, `${gold(n)} 올렸습니다`); changed(T, p.id); });
      HOW.forEach((t, k) => put(AT.tabs + 1 + k, `[T]${k === how ? "[ON]" : ""}${t}`, ICON("repeat"), () => { WAY.set(p.id, k); }));
      put(AT.right, me.ok ? "[AR]확정 취소" : "[AR][PRI]거래 확정", null, () => {
        if (me.ok) { me.ok = false; say(null, ""); return fresh(T); } if (T.v !== v || !sound_(T)) return say(null, "그 사이에 물건이 바뀌었습니다"); if (!me.items.length && !me.gold && !they.items.length && !they.gold) return say(null, "올린 물건이 없습니다");
        me.ok = true; say(null, ""); if (!they.ok) { sound(p, "random.click"); sound(q, "random.orb", { volume: .5 }); return fresh(T); } const no = settle(T); if (no) for (const id of [T.a, T.b]) T.note[id] = { text: no };
      });
      put(AT.left, "[AL][DNG]거래 취소", null, stop);
      put(AT.face, note?.it ? { rawtext: [{ text: "[S]§r" }, KIT.each(raw(itemName(note.it)), KIT.bare), { text: getEnh(note.it) ? ` +${getEnh(note.it)}` : "" }] } : `[S]§r${q.name}`, note?.it ? iconOf(note.it.typeId) : ICON("party")); let w = AT.note; const tell = (m, s) => { if (s) put(w++, `${m}§r${s}`); };
      tell("[W1]", note?.text || (they.ok && !note?.facts ? "상대가 확정했습니다" : "")); if (note?.facts) tell("[W3]", note.facts.join("\n")); tell("[W2]", they.ok && (note?.text || note?.facts) ? "상대가 확정했습니다" : me.ok ? "상대를 기다리는 중" : ""); tell("[W2]", `받을 골드 ${gold(they.gold)}\n줄 골드 ${gold(me.gold)}`);
      const title = `[RPG:L]${first ? "[NEW]" : ""}[HOME][BT][VC][TR][PICK]${q.name}님과 거래`, f = new Sheet().title(title).body(""); for (const [t, i] of l) i ? f.button(t, i) : f.button(t);
      T.at[p.id] = T.r; const r = await KIT.shown(f, p, title, () => T.over); delete T.at[p.id]; if (T.over) break;
      if (!r || r.canceled) { if (T.push.has(p.id)) continue; if (r?.cancelationReason === "UserBusy" && ++busy < 60) { try { if (busy === 1) uiManager.closeAllForms(p); } catch {} await later(5); continue; } finish(T, `§7${p.name}님이 거래를 취소했습니다`); break; }
      busy = 0; await acts.get(r.selection)?.();
    }
  } catch (e) { console.warn(`[Arcania] trade: ${e}`); finish(T, "§7거래가 취소되었습니다"); } finally { delete T.at[p.id]; HUD.releaseScreen(p); }
}
function begin(p, q, kit) { const T = { a: p.id, b: q.id, v: 0, r: 0, of: { [p.id]: { items: [], gold: 0, ok: false }, [q.id]: { items: [], gold: 0, ok: false } }, note: {}, at: {}, push: new Set() }; for (const x of [p, q]) { OF.set(x.id, T); CALL.delete(x.id); try { globalThis.__rpgVChest?.closeOf?.(x); } catch {} } for (const x of [p, q]) view(x, T, kit); return T; }

// ───────── asking for one ─────────
const call = (id) => { const c = CALL.get(id); if (c && c.until > system.currentTick && online(c.from)) return c; CALL.delete(id); return null; };
function accept(q, kit) { const c = call(q.id); if (!c) return "신청이 끝났습니다"; const p = online(c.from); if (OF.has(p.id) || OF.has(q.id)) return "이미 거래 중입니다"; CALL.delete(q.id); try { uiManager.closeAllForms(p); } catch {} begin(p, q, kit); return ""; }
export function invite(p, id, kit) {
  const q = online(id); if (!q || q.id === p.id) return "상대가 없습니다"; if (OF.has(p.id) || OF.has(q.id)) return "이미 거래 중입니다"; if (call(p.id)?.from === q.id) return accept(p, kit) || "!"; if (call(q.id)) return call(q.id).from === p.id ? "이미 신청했습니다" : "다른 신청을 받는 중입니다";
  const c = { from: p.id, until: system.currentTick + RULE.wait }; CALL.set(q.id, c); sound(q, "random.orb"); msg(q, `§f${p.name}님이 1:1 거래를 신청했습니다 §7(메뉴 → 거래)`);
  if (data(q).set.invite !== false && !KIT.covered(q.id)) { const s = new Screen("D", p.name); s.body("1:1 거래를 신청했습니다."); s.item("거래하기", ICON("party"), () => { const no = accept(q, kit); if (no) msg(q, `§c${no}`); }); s.item("거절하기", ICON("close"), () => { if (call(q.id) !== c) return; CALL.delete(q.id); const o = online(c.from); if (o) { msg(o, `§7${q.name}님이 거래를 거절했습니다`); sound(o, "note.bass"); } }); s.show(q); }
  return `!${q.name}님에게 신청했습니다`;
}
/** kit: fixed (menu.js), home: where the arrow goes */
export function openTrade(p, kit, home, st = {}) {
  const { tab = "trade", note = "" } = st, again = (o = {}) => openTrade(p, kit, home, { tab, ...o }), told = (s) => { sound(p, s.startsWith("!") ? "random.orb" : "note.bass"); return s.replace(/^!/, ""); }, scr = new Screen("L", "거래"), say = (...a) => scr.body(rt(note ? `\u0002${note}\n\n` : "", ...a)), c = call(p.id), from = c && online(c.from);
  scr.tab("1:1 거래", ICON("party"), () => again({ tab: "trade" }), tab === "trade"); scr.tab("수표", ICON("gold"), () => again({ tab: "cheque" }), tab === "cheque"); scr.chip(ICON("gold"), gold(data(p).gold)); scr.back(home);
  if (tab === "trade") {
    const go = (id) => { const r = invite(p, id, kit); return r === "!" ? undefined : again({ note: told(r) }); }, l = world.getAllPlayers().filter((q) => q.id !== p.id);
    if (from) scr.item(rt(from.name, "\n§7신청이 왔습니다"), ICON("chat"), () => go(from.id), { on: true }); for (const q of l) if (q.id !== from?.id) scr.item(rt(q.name, `\n§7${OF.has(q.id) ? "거래 중" : `Lv.${data(q).lv}`}`), ICON("profile"), () => go(q.id));
    if (!l.length) scr.item("접속한 사람이 없습니다", ICON("profile"), () => again()); scr.select("1:1 거래", ICON("party")); say(from ? `${from.name}님을 누르면 거래가 시작됩니다` : l.length ? "거래할 사람을 누르세요" : "");
  } else {
    scr.select("수표", "textures/items/rpg/cheque_3"); say("§7들고 화면을 누르면 골드로 바뀝니다"); const have = data(p).gold;
    for (const n of [1e3, 5e3, 1e4, 5e4, 1e5, 5e5, 1e6, 1e7]) if (n <= have) scr.item(rt("수표 ", gold(n)), `textures/items/rpg/cheque_${tierOf(n)}`, () => again({ note: told(draw(p, n)) }));
    if (have >= RULE.least) scr.action("금액 적기", async () => { const r = await ask(p, "수표 만들기", `금액 (가진 골드 ${gold(data(p).gold)})`, "예: 30000, 3만"); return again(r === null ? {} : { note: told(draw(p, money(r))) }); }); else scr.item(rt("골드가 부족합니다", `\n§7${gold(RULE.least)}부터`), ICON("gold"), () => again());
  }
  scr.reopen = () => again(); return scr.show(p);
}
world.afterEvents.playerLeave.subscribe(({ playerId: id }) => { const T = OF.get(id); if (T) finish(T, "§7상대가 나가 거래가 취소되었습니다"); CALL.delete(id); HOLD.delete(id); WAY.delete(id); });
globalThis.__rpgTrade = { open: openTrade, invite, draw, cash, of: OF, call: CALL };
