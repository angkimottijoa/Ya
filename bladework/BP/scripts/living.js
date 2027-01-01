// Decides which body animation a player shows: one-shot actions (attacks, dodges, reactions) or the
// looping stance / walk / run / guard of the weapon style they hold. Everything plays in one controller
// so a new animation always replaces the previous one.
import { system } from "@minecraft/server";
import { ANIM_TICKS } from "./generated_anims.js";
import { CLASSES } from "./moves.js";

export const STYLE = {
  sword: "onehand", axe: "onehand", mace: "onehand", longsword: "twohand", greatsword: "heavy",
  spear: "spear", dagger: "dagger", saber: "saber", fist: "fist", bow: "onehand",
  tide: "spear", azure: "spear", ember: "dagger", storm: "onehand", frost: "heavy", tiger: "onehand", tortoise: "onehand", blackdragon: "saber", rex_trident: "spear", rex_ice: "spear", rex_staff: "spear", rex_hammer: "onehand", rex_night: "saber", rex_levi: "dagger", rex_balmung: "heavy",          // the elemental weapons stand like their base class
};

function run(player, name, opts) {
  try { player.playAnimation("animation.bw." + name, { blendOutTime: 0.15, ...opts }); }
  catch { /* animation missing */ }
}

/** Plays a one-shot animation and keeps the stance loop away until it is over. */
export function action(player, st, name, t) {
  run(player, name);
  st.living = null;
  st.animUntil = t + (ANIM_TICKS[name] ?? 10);
}

/** The game's plain third person (Codex camera 1), for as long as it is chosen: whatever is in the hand, guarding or not. (2, the dynamic one, is driven from cinema.js.) */
export function tickPlainCamera(player, st) {
  if (system.currentTick < (st.cineUntil ?? 0)) return;        // (a showpiece camera is running: leave it be)
  const on = !!st.mode && st.cam === 1;
  if (!!st.camOn === on) return;
  st.camOn = on;
  try { if (on) player.camera.setCamera("minecraft:third_person"); else if (!(st.mode && st.cam === 2)) player.camera.clear(); } catch { /* camera API unavailable */ }
}

export function release(player, st) {
  if (st.living || st.animUntil) run(player, "none");
  st.living = null; st.animUntil = 0;
}

export function tickLiving(player, st, w, t) {
  let busy = st.posing ?? false;                                          // (lag: looked at every third tick: a pose let go a tenth of a second later)
  if (st.posing === undefined || t % 3 === 0) try { busy = st.posing = player.isSwimming || player.isGliding || player.isSleeping || !!player.getComponent("minecraft:riding"); } catch { /* keep false */ }
  const idleFist = w?.cls === "fist" && t - (st.lastCombat ?? -999) > 200;
  const plain = !!w && CLASSES[w.cls].noStance && t >= st.animUntil;      // the bow keeps the game's own poses (dodges still animate)
  if (!w || busy || idleFist || plain) { if (st.living || (st.animUntil && (t >= st.animUntil || (!w && t >= (st.stunUntil ?? 0))))) release(player, st); return; }
  if (t < st.animUntil) return;
  let state = "idle";
  if (st.guarding) state = "guard";
  else {
    let v = { x: 0, z: 0 };
    if (t % 2 && st.living) return;                                         // (standing, walking, running: every other tick)
    try { v = player.getVelocity(); } catch { /* keep zero */ }
    if (Math.hypot(v.x, v.z) > 0.04) state = player.isSprinting ? "run" : "walk";
  }
  const name = STYLE[w.cls] + "." + state;
  if (name !== st.living || (state === "idle" && t - st.livingAt > 216)) {   // idle is re-sent so late joiners see it
    run(player, name);
    st.living = name; st.livingAt = t;
  }
}
