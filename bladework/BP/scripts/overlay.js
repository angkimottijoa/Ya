// Screen overlays (focus lines, the red stun veil). The resource pack's HUD shows full-screen images according to
// keyword "titles" it receives (see ui/hud_screen.json, written by tools/build.py); this module sends those keywords.
// Only one title can be delivered per tick, so changes are sent one at a time.
function send(player, text) {
  try { player.onScreenDisplay.setTitle(text, { fadeInDuration: 0, stayDuration: 4, fadeOutDuration: 0 }); return true; }
  catch { return false; }
}

/** Focus lines on this player's screen for the next `ticks` ticks (a different frame every tick). */
export function showLines(st, t, ticks) {
  st.linesUntil = Math.max(st.linesUntil ?? 0, t + ticks);
}
/** The red veil and "stunned" notice. */
export function setStunVeil(st, on) {
  st.veil = !!on;
}

export function tickOverlay(player, st, t) {
  const veil = st.veil ? "1" : "0";
  if (veil !== st.sentVeil) { if (send(player, "bwst:" + veil)) st.sentVeil = veil; return; }
  const lines = t < (st.linesUntil ?? 0) ? String(1 + (t % 3)) : "0";
  if (lines !== st.sentLines) { if (send(player, "bwfx:" + lines)) st.sentLines = lines; }
}
