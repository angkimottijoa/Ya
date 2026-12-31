// 제작자 도구 › 영지의 성 (새 성 일곱 단계)
import { ActionFormData, ModalFormData } from "./forms.js";
import { admin as A, NAMES } from "./fief.js";
const say = (p, t) => { try { p.sendMessage(t); } catch {} };
export async function openFiefAdmin(p, back, old) {
  const f = new ActionFormData().title("영지 · 성 관리"), list = A.sites(), acts = [], add = (t, fn) => { f.button(t); acts.push(fn); };
  if (A.missing().length) f.body(`§7이 버전에 없는 블록: ${A.missing().join(", ")}`);
  for (const s of list) add(`§f${s.name} §8(${s.cls})\n§7${s.ownerName ?? "주인 없음"} · ${s.job ? `§b${NAMES[s.job.to]} ${s.pct}%` : NAMES[s.tier]}${s.err ? " §c!" : ""}`, () => one(p, s.site, () => openFiefAdmin(p, back, old)));
  add(`공사 ${A.paused() ? "다시 켜기" : "멈추기"}`, () => { A.pause(!A.paused()); return openFiefAdmin(p, back, old); });
  add("옛 하늘 섬 관리", () => old?.()); add("뒤로", () => back?.());
  const r = await f.show(p); if (!r.canceled) return acts[r.selection]?.();
}
async function one(p, k, back) {
  const s = A.sites().find((v) => v.site === k), f = new ActionFormData().title(s.name).body(`§7주인 §f${s.ownerName ?? "없음"}\n§7성 §f${NAMES[s.tier]}\n§7자리 §f${s.center.join(", ")}${s.err ? `\n§c${s.err}` : ""}`), acts = [], add = (t, fn) => { f.button(t); acts.push(fn); };
  if (s.tier) add("§b성으로 이동", () => A.tp(p, k));
  add("§6성 짓기", async () => { const v = await new ModalFormData().title("어느 성을 지을까요").slider("단계", 1, 7, 1, Math.max(1, s.tier)).show(p); if (!v.canceled) say(p, A.build(k, Number(v.formValues[0])) ? "§a짓기 시작했습니다." : "§7이미 공사 중입니다."); });
  add("§f나를 주인으로", () => { A.setOwner(k, p); say(p, "§a주인을 바꿨습니다."); }); add("§7주인 풀기", () => { A.release(k); say(p, "§a주인을 풀었습니다."); }); add("뒤로", () => back());
  const r = await f.show(p); if (!r.canceled) return acts[r.selection]?.();
}
