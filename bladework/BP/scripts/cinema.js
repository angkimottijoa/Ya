// Showpieces: the over-the-shoulder camera and arm aura of the chest thrust, and the flickering white focus lines
// that frame the screen while a stunned target is being hammered.
import { MolangVariableMap } from "@minecraft/server";
import { alive, facing, rightOf, after, glow, embers, starburst } from "./util.js";

const norm = v => { const l = Math.hypot(v.x, v.y, v.z) || 1; return { x: v.x / l, y: v.y / l, z: v.z / l }; };
const crossv = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });

function line(player, at, dir, length, life) {
  try {
    const vars = new MolangVariableMap();
    vars.setFloat("variable.size", length); vars.setFloat("variable.life", life);
    vars.setFloat("variable.dx", dir.x); vars.setFloat("variable.dy", dir.y); vars.setFloat("variable.dz", dir.z);
    vars.setColorRGBA("variable.color", { red: 1, green: 1, blue: 1, alpha: 1 });
    player.spawnParticle("bw:focus", at, vars);                 // only this player sees them
  } catch { /* particle unavailable */ }
}

/** One burst of focus lines around a view point: thin white strokes pointing at the centre of the screen. */
function ringOfLines(player, eye, view, count) {
  const v = norm(view);
  let right = crossv(v, { x: 0, y: 1, z: 0 });
  if (Math.hypot(right.x, right.y, right.z) < 0.01) right = { x: 1, y: 0, z: 0 };
  right = norm(right);
  const up = crossv(right, v), ahead = 1.15;
  for (let i = 0; i < count; i++) {
    const a = Math.random() * Math.PI * 2, c = Math.cos(a), s = Math.sin(a);
    const dir = { x: right.x * c + up.x * s, y: right.y * c + up.y * s, z: right.z * c + up.z * s };
    const len = 0.35 + Math.random() * 0.75, r = 0.62 + Math.random() * 0.45 + len / 2;       // inner ends ragged, like drawn lines
    line(player, { x: eye.x + v.x * ahead + dir.x * r, y: eye.y + v.y * ahead + dir.y * r, z: eye.z + v.z * ahead + dir.z * r }, dir, len, 0.07 + Math.random() * 0.05);
  }
}

/**
 * Focus lines for `ticks` game ticks: a fresh random set every tick, so they flicker ("ta-da-da-da").
 * Drawn around the eye for first person and around where the third-person camera sits, so either view is framed.
 * `camera` overrides the view point while a scripted camera is active.
 */
export function focusLines(player, ticks, count = 16, camera = null) {
  for (let k = 0; k < ticks; k++) {
    const draw = () => {
      if (!alive(player)) return;
      if (camera) { ringOfLines(player, camera.eye, camera.view, count); return; }
      let eye, view;
      try { eye = player.getHeadLocation(); view = player.getViewDirection(); } catch { return; }
      ringOfLines(player, eye, view, count);
      ringOfLines(player, { x: eye.x - view.x * 4, y: eye.y - view.y * 4, z: eye.z - view.z * 4 }, view, count);
    };
    if (k === 0) draw(); else after(k, draw);
  }
}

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
  st.camOn = true;
  after(4, () => shot(player, target, 2.0, 0.95, 1.7, (hitTick - 6) / 20, "Linear"));     // slow creep through the wind-up
  after(Math.max(1, hitTick - 2), () => {                                                 // push in with the thrust
    const cam = shot(player, target, 0.9, 0.75, 1.5, 0.14, "InCubic");
    if (cam) after(2, () => focusLines(player, 6, 22, cam));
  });
  after(endTick, () => {
    if (st.fcam) return;                                          // the flurry has taken the camera over
    try { if (alive(player)) player.camera.clear(); } catch { /* camera API unavailable */ }
    st.camOn = false;                                             // the stance camera option re-applies itself if it is on
  });
}

/**
 * While a stunned target is being hammered the camera stays over the shoulder, so the focus lines can be drawn
 * exactly in front of it - on the screen, whatever view the player normally uses.
 */
export function flurryCamera(st, target, until) {
  st.fcam = { target, until };
  st.camOn = true;
}
export function tickCinema(player, st, t) {
  const c = st.fcam;
  if (!c) return;
  if (t >= c.until || !alive(c.target)) {
    st.fcam = null; st.camOn = false;
    try { player.camera.clear(); } catch { /* camera API unavailable */ }
    return;
  }
  const cam = shot(player, c.target, 2.5, 1.1, 1.8, 0.12, "Linear");       // re-aimed every tick: it follows the fight
  if (cam) ringOfLines(player, cam.eye, cam.view, 18);                      // a fresh set every tick: ta-da-da-da
}
