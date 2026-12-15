import { CLASSES } from "./moves.js";
import { seedsOf } from "./feel.js";

const SEG = 10;
function bar(ratio, on) {
  const n = Math.max(0, Math.min(SEG, Math.round(ratio * SEG)));
  return on + "▰".repeat(n) + "§8" + "▱".repeat(SEG - n);
}

export function drawHud(player, st, w, t) {
  if (st.hud === 0) return;
  const idleFist = w && w.cls === "fist" && t - (st.lastCombat ?? -999) > 200;
  if (!w || idleFist) {
    if (st.hudShown) { st.hudShown = false; st.hudKey = null; try { player.onScreenDisplay.setActionBar(" "); } catch { /* ignore */ } }
    return;
  }
  st.hudShown = true;
  const cls = CLASSES[w.cls];
  const ready = st.gauge >= cls.cost;
  const parts = [{ text: `${ready ? "§b§l" : "§3"}✦§r ${bar(st.gauge / cls.cost, "§b")}` }];
  const seeds = cls.v5 ? seedsOf(st.target) : 0;
  if (seeds) parts.push({ text: `  ${seeds >= 5 ? "§e§l" : "§6"}${"●".repeat(Math.min(seeds, 10))}§8${"○".repeat(Math.max(0, 5 - seeds))}§r` });      // the seeds of fire on the target
  if (st.hud === 1) {
    if (t < st.flashUntil && st.flash) parts.push({ text: "\n§f§l" }, { translate: st.flash });
    else if (ready) parts.push({ text: "\n§b" }, { translate: "bw.skill." + w.cls }, { text: " §f- " }, { translate: "bw.hud.ready" });
    else if (st.comboShown && t <= st.comboUntil) parts.push({ text: "\n§6" }, { translate: "bw.hud.combo" }, { text: ` §f${st.comboShown}§7/${cls.combo.length}` });
  }
  if (st.notice && t < (st.noticeUntil ?? 0)) parts.push({ text: "\n§r" + st.notice });     // (Arcania notices would be overwritten by this HUD otherwise)
  // lag: the bar is sent only when it changes (and again every 30 ticks, before the game fades it out)
  const key = JSON.stringify(parts);
  if (key === st.hudKey && t - (st.hudAt ?? -999) < 30) return;
  try { player.onScreenDisplay.setActionBar({ rawtext: parts }); st.hudKey = key; st.hudAt = t; } catch { /* player not ready */ }
}
