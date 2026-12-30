// The way was asked for: is there a stone nearer to it? Then the player is asked whether to be taken there first. (ui.js calls it after a button that sets the way; plain windows call it themselves)
import { system } from "@minecraft/server";
import { ActionFormData } from "./forms.js";
import { notify } from "./player.js";
const last = new Map(), far = (d) => d >= 1000 ? `${(d / 1000).toFixed(1)}km` : `${Math.round(d)}m`, OVER = "minecraft:overworld";
const N = globalThis.__rpgNav;      // (nav.js has been read before this)
if (N?.set && !N.__asked) { const set = N.set; N.__asked = true; N.set = (p, goal) => { const r = set(p, goal); if (/^ws:/.test(goal?.id ?? "")) last.delete(p.id);      // (the way to a stone itself: one is at the stones already, nothing is asked)
  else if (r && goal?.pos && (goal.dim ?? OVER) === OVER) last.set(p.id, { pos: goal.pos, t: system.currentTick }); return r; }; }
/** the stone to go by: the nearest to the place among those the player has, if it spares a good part of the walk */
export function stoneFor(p, to) {
  const W = globalThis.__rpgWaystone; if (!W?.entries || p.dimension.id !== OVER) return null;
  const walk = Math.hypot(p.location.x - to.x, p.location.z - to.z); if (walk < 120) return null;
  const list = W.entries(p).filter((e) => e.on).map((e) => ({ e, left: Math.hypot(e.pos.x - to.x, e.pos.z - to.z) })).filter((x) => x.left + 60 < walk * .8).sort((a, b) => a.left - b.left);
  let why = null; for (const x of list) { const no = W.canWarp(p, x.e.id); if (!no) return { ...x, walk }; why ??= { ...x, walk, why: no }; if (/쿨타임|전투/.test(no)) break; }
  return why;
}
export async function ask(p, to = null) {
  const l = last.get(p.id); last.delete(p.id); if (!to) { if (!l || system.currentTick - l.t > 10) return; to = l.pos; }
  const s = stoneFor(p, to); if (!s) return; const name = `${s.e.num}번 ${s.e.name.replace(/ 비석$/, "")}`;
  if (s.why) { notify(p, `§7가장 가까운 워프 §f${name} §7· ${s.why}`); return; }
  const f = new ActionFormData().title("길찾기").body(`\u0002가장 가까운 워프로 이동하시겠습니까?\n\n§7워프 §f${name}\n§7남은 거리 §f${far(s.walk)}에서 ${s.left < 25 ? "바로 앞으로" : `${far(s.left)}로`}\n§7비용 §f${s.e.cost ? `${s.e.cost}G` : "없음"}`);
  f.button("워프로 이동", "textures/ui/rpg/icons/nav"); f.button("걸어서 가기", "textures/ui/rpg/icons/map");
  const r = await f.show(p); if (!r || r.canceled || r.selection !== 0) return; globalThis.__rpgWaystone.warp(p, s.e.id);
}
globalThis.__rpgWarpAsk = (p, to) => ask(p, to).catch(() => {});
