// Cameras and showpieces: the over-the-shoulder camera and arm aura of the chest thrust, and the dynamic third-person camera.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, facing, rightOf, after, glow, embers, starburst } from "./util.js";
import { showLines } from "./overlay.js";

const norm = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
const crossv = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });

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
// Dynamic third-person camera (Codex option): an orbit camera behind the right shoulder that the player steers by
// looking around, that pulls back when sprinting and closes in when fighting, leans its aim towards the nearest foe
// ahead so both stay in frame, and slides in front of walls instead of going through them.
const DYN = { DIST: 3.7, SPRINT: 0.9, FIGHT: -0.5, GUARD: -0.7, SIDE: 0.55, UP: 0.35, PIVOT: 1.55, LOCK_RANGE: 9, LOCK_PULL: 0.45 };

function foeAhead(player, st, t) {
  if (st.dynFoe && t < st.dynFoeUntil && alive(st.dynFoe)) return st.dynFoe;
  st.dynFoeUntil = t + 5; st.dynFoe = null;
  const o = player.location, f = facing(player);
  let best = null, bestD = DYN.LOCK_RANGE;
  try {
    for (const e of player.dimension.getEntities({ location: o, maxDistance: DYN.LOCK_RANGE, families: ["monster"] })) {
      const dx = e.location.x - o.x, dz = e.location.z - o.z, d = Math.hypot(dx, dz);
      if (d < 0.5 || d > bestD || (dx * f.x + dz * f.z) / d < 0.35) continue;
      best = e; bestD = d;
    }
  } catch { /* unloaded */ }
  return (st.dynFoe = best);
}

export function tickDynamicCamera(player, st, w, t) {
  let blocked = false;
  try { blocked = player.isSwimming || player.isGliding || player.isSleeping || !!player.getComponent("minecraft:riding"); } catch { /* keep false */ }
  if (st.cam !== 2 || !st.mode || !w || blocked) {
    if (st.dynOn) { st.dynOn = false; if (t >= (st.cineUntil ?? 0)) { try { player.camera.clear(); } catch { /* unavailable */ } } }
    return;
  }
  if (t < (st.cineUntil ?? 0)) return;                          // a showpiece camera is running
  let view;
  try { view = player.getViewDirection(); } catch { return; }
  view = norm({ x: view.x, y: Math.max(-0.8, Math.min(0.65, view.y)), z: view.z });
  const o = player.location, pivot = { x: o.x, y: o.y + DYN.PIVOT, z: o.z }, r = rightOf(facing(player));
  let look = { x: pivot.x + view.x * 8, y: pivot.y + view.y * 8, z: pivot.z + view.z * 8 };
  const foe = foeAhead(player, st, t);
  if (foe) {                                                    // lean the aim towards the foe: both stay in frame
    const fl = foe.location, k = DYN.LOCK_PULL;
    look = { x: look.x + (fl.x - look.x) * k, y: look.y + (fl.y + 1 - look.y) * k, z: look.z + (fl.z - look.z) * k };
  }
  const flurry = t < (st.frenzyUntil ?? 0);                    // held steady while blows rain down
  let dist = DYN.DIST + (player.isSprinting ? DYN.SPRINT : 0) + (flurry || t < st.busyUntil ? DYN.FIGHT : 0) + (st.guarding ? DYN.GUARD : 0);
  const back = norm({ x: pivot.x - look.x, y: pivot.y - look.y, z: pivot.z - look.z });
  let want = { x: back.x * dist + r.x * DYN.SIDE, y: back.y * dist + DYN.UP, z: back.z * dist + r.z * DYN.SIDE };
  const len = Math.hypot(want.x, want.y, want.z), dir = { x: want.x / len, y: want.y / len, z: want.z / len };
  let reach = len;
  try {                                                         // do not let walls come between the camera and the player
    const hit = player.dimension.getBlockFromRay(pivot, dir, { maxDistance: len + 0.3, includePassableBlocks: false, includeLiquidBlocks: false });
    if (hit?.block) {
      const b = hit.block.location, fl = hit.faceLocation ?? { x: 0.5, y: 0.5, z: 0.5 };
      reach = Math.max(0.7, Math.min(len, Math.hypot(b.x + fl.x - pivot.x, b.y + fl.y - pivot.y, b.z + fl.z - pivot.z) - 0.3));
    }
  } catch { /* ray unavailable */ }
  let eye = { x: pivot.x + dir.x * reach, y: pivot.y + dir.y * reach, z: pivot.z + dir.z * reach };
  // Smoothed: the camera glides towards where it should be instead of jumping there (slower still during a flurry).
  const k = flurry ? 0.16 : 0.45, mix = (a, b) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, z: a.z + (b.z - a.z) * k });
  const far = (a, b) => Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z) > 8;
  if (st.dynEye && st.dynOn && !far(st.dynEye, eye)) { eye = mix(st.dynEye, eye); look = mix(st.dynLook, look); }
  st.dynEye = eye; st.dynLook = look;
  try {
    player.camera.setCamera("minecraft:free", { location: eye, facingLocation: look, easeOptions: { easeTime: 0.1, easeType: "Linear" } });
    st.dynOn = true;
  } catch { /* camera API unavailable */ }
}
