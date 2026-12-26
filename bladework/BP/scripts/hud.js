import { CLASSES } from "./moves.js";
import { seedsOf } from "./feel.js";

export function drawHud(player, st, w, t) {
  if (st.hud === 0) return;
  const idleFist = w && w.cls === "fist" && t - (st.lastCombat ?? -999) > 200;
  if (!w || idleFist) {
    if (st.hudShown) { st.hudShown = false; st.hudKey = null; try { player.onScreenDisplay.setActionBar(" "); } catch { /* ignore */ } }
    return;
  }
  st.hudShown = true;
  const cls = CLASSES[w.cls];
  const parts = [], line = (...p) => { if (parts.length) parts.push({ text: "\n§r" }); parts.push(...p); };
  const seeds = cls.v5 ? seedsOf(st.target) : 0;
  if (seeds) line({ text: `${seeds >= 5 ? "§e§l" : "§6"}${"●".repeat(Math.min(seeds, 10))}§8${"○".repeat(Math.max(0, 5 - seeds))}§r` });      // the seeds of fire on the target
  if (st.hud === 1) {
    if (t < st.flashUntil && st.flash) line({ text: "§f§l" }, { translate: st.flash });
    else if (st.comboShown && t <= st.comboUntil) line({ text: "§6" }, { translate: "bw.hud.combo" }, { text: ` §f${st.comboShown}§7/${cls.combo.length}` });
  }
  if (st.notice && t < (st.noticeUntil ?? 0)) line({ text: st.notice });     // (Arcania notices would be overwritten by this HUD otherwise)
  if (!parts.length) { if (st.hudKey) { st.hudKey = null; try { player.onScreenDisplay.setActionBar(" "); } catch { /* not ready */ } } return; }      // (nothing to say: nothing on the screen)
  // lag: the bar is sent only when it changes (and again every 30 ticks, before the game fades it out)
  const key = JSON.stringify(parts);
  if (key === st.hudKey && t - (st.hudAt ?? -999) < 30) return;
  try { player.onScreenDisplay.setActionBar({ rawtext: parts }); st.hudKey = key; st.hudAt = t; } catch { /* player not ready */ }
}
