// Cameras and showpieces: the over-the-shoulder camera and arm aura of the chest thrust, and the dynamic third-person camera.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, facing, rightOf, after, glow, embers, starburst } from "./util.js";
import { showLines } from "./overlay.js";

const norm = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };

/** Power gathering on the sword arm while the thrust is drawn back: a red-white blaze with motes streaming off it. */
export function armAura(player, ticks) {
  for (let k = 0; k < ticks; k += 2) {
    after(k, () => {
      if (!alive(player)) return;
      const f = facing(player), r = rightOf(f), o = player.location, dim = player.dimension;
      const grow = 0.5 + 0.5 * k / ticks;
      const hand = { x: o.x + r.x * 0.45 - f.x * 0.35, y: o.y + 1.2, z: o.z + r.z * 0.45 - f.z * 0.35 };     // the drawn-back fist
      const tip = { x: hand.x - f.x * 1.0, y: hand.y + 0.15, z: hand.z - f.z * 1.0 };                         // along the blade behind it
      glow(dim, hand, 0.75 * grow, 0.18, [1, 0.05, 0.08]);
      glow(dim, hand, 0.32 * grow, 0.18, [1, 0.8, 0.7]);
      glow(dim, tip, 0.45 * grow, 0.18, [1, 0.1, 0.12]);
      embers(dim, hand, [1, 0.15, 0.15]); embers(dim, tip, [1, 0.6, 0.5]);
      if (k % 4 === 0) starburst(dim, hand, 1.0 * grow, [1, 0.3, 0.3]);
    });
  }
}

/** Points the player's camera from behind their shoulder at the target's chest. Returns the camera pose, or null. */
function shot(player, target, back, side, up, ease, type) {
  if (!alive(player) || !alive(target)) return null;
  const f = facing(player), r = rightOf(f), o = player.location, tl = target.location;
  const eye = { x: o.x - f.x * back + r.x * side, y: o.y + up, z: o.z - f.z * back + r.z * side };
  const look = { x: tl.x, y: tl.y + 1.1, z: tl.z };
  try { player.camera.setCamera("minecraft:free", { location: eye, facingLocation: look, easeOptions: { easeTime: ease, easeType: type } }); }
  catch { return null; }
  return { eye, view: { x: look.x - eye.x, y: look.y - eye.y, z: look.z - eye.z } };
}

/**
 * The thrust is shown from over the attacker's shoulder, from the first moment of the wind-up: the camera snaps in
 * behind the sword arm looking at the victim's chest, creeps closer while the blade is drawn back, pushes in as it
 * goes home, and is handed back afterwards.
 */
export function execCamera(player, st, target, hitTick, endTick) {
  if (!shot(player, target, 2.6, 1.05, 1.8, 0.15, "OutCubic")) return;
  st.camOn = true; st.cineUntil = system.currentTick + endTick;      // the dynamic camera stands aside meanwhile
  after(4, () => shot(player, target, 2.0, 0.95, 1.7, (hitTick - 6) / 20, "Linear"));     // slow creep through the wind-up
  after(Math.max(1, hitTick - 2), () => {                                                 // push in with the thrust
    shot(player, target, 0.9, 0.75, 1.5, 0.14, "InCubic");
    after(2, () => showLines(st, system.currentTick, 7));          // focus lines burst over the screen as it lands
  });
  after(endTick, () => {
    try { if (alive(player)) player.camera.clear(); } catch { /* camera API unavailable */ }
    st.camOn = false;                                             // the stance camera option re-applies itself if it is on
  });
}


// ---------------------------------------------------------------------------------------------------------------
// Dynamic third-person camera (Codex option): the "bw:orbit" camera preset (BP/cameras/presets), an over-the-shoulder
// orbit camera that the game itself turns with the player's look input - so it responds every frame, with no lag from
// the script. The script only switches it on while the blade is held and off again afterwards.
export function tickDynamicCamera(player, st, w, t) {
  let blocked = false;
  try { blocked = player.isSwimming || player.isGliding || player.isSleeping || !!player.getComponent("minecraft:riding"); } catch { /* keep false */ }
  const cine = t < (st.cineUntil ?? 0);                       // a showpiece camera is running
  if (cine) { st.dynOn = false; return; }
  if (st.cam !== 2 || !st.mode || !w || blocked) {
    if (st.dynOn) { st.dynOn = false; try { player.camera.clear(); } catch { /* unavailable */ } }
    return;
  }
  // Which framing suits the moment: far when sprinting, close when guarding or stunned. A change has to last a
  // moment before the camera follows it, and the switch is eased, so the view moves on purpose instead of twitching.
  const want = player.isSprinting ? "bw:orbit_far" : (st.guarding || t < st.stunUntil) ? "bw:orbit_near" : "bw:orbit";
  if (want !== st.dynWant) { st.dynWant = want; st.dynSince = t; }
  if (t < (st.nearUntil ?? 0)) return;                        // (leaning in on a heavy blow: feel.js)
  if (st.dynOn && (want === st.dynPreset || t - st.dynSince < 6)) return;
  const preset = st.dynOn ? want : (st.dynPreset = want);
  try { player.camera.setCamera(preset, { easeOptions: { easeTime: 0.45, easeType: "OutCubic" } }); }
  catch { try { player.camera.setCamera(preset); } catch { return; } }      // engines that will not ease this preset: switch plainly
  st.dynPreset = preset; st.dynOn = true;
}
