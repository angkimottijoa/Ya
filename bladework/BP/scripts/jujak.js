// The Vermilion Bird's art (주작). The wielder is a blur of fire: blinking from side to side of the foe, always to
// the far side of where they just were, a blow at every blink, and every blink leaves a burning afterimage of the
// blow behind (bw:jujak_ghost, tools/jujak.py) - so the foe is ringed by flaring copies of the one striking them.
// Then the air goes red: haze thick round the foe, a red flash over the eyes, and the bird is gone - only lines of red
// light cut through the haze, one after another, too fast to follow (the wielder racing along each of them). The
// lines flare white together and burst into fire and feathers.
import { system, MolangVariableMap } from "@minecraft/server";
import { alive, sfx, shake, effect, hurl, sprite, streak, starburst, embers } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a);
const POSES = 8;                                        // (tools/jujak.py POSES)
const FIRE = [1, 0.45, 0.1], RED = [1, 0.12, 0.08], HOT = [1, 0.85, 0.55];
// one afterimage's blow for each pose: the dagger animation the wielder plays for it
const BLOW = ["ember.c1", "ember.c3", "ember.c4", "ember.c5", "dagger.f1", "dagger.f2", "dagger.f3", "ember.c2"];
const GAPS = [4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2];       // (ticks between the blinks: faster and faster)

function spawn(dim, id, at, f) {
  try { dim.spawnParticle(id, at, f()); } catch { /* unloaded, or an older pack */ }
}

const mvm = () => new MolangVariableMap();

function haze(dim, at, size, life, a = 0.8) {
  spawn(dim, "bw:jj_haze", at, () => { const v = mvm(); v.setFloat("variable.size", size); v.setFloat("variable.life", life);
    v.setColorRGBA("variable.color", { red: rnd(0.45, 0.7), green: rnd(0.02, 0.07), blue: rnd(0.02, 0.05), alpha: a }); return v; });
}
function line(dim, a, b, width, life, color) {
  const d = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
  spawn(dim, "bw:jj_line", { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, z: (a.z + b.z) / 2 }, () => { const v = mvm();
    v.setFloat("variable.size", len); v.setFloat("variable.width", width); v.setFloat("variable.life", life);
    v.setFloat("variable.dx", d.x / len); v.setFloat("variable.dy", d.y / len); v.setFloat("variable.dz", d.z / len);
    v.setColorRGBA("variable.color", { red: color[0], green: color[1], blue: color[2], alpha: 1 }); return v; });
}
function feather(dim, at, dir, speed) {
  spawn(dim, "bw:jj_feather", at, () => { const v = mvm(); v.setFloat("variable.size", rnd(0.25, 0.45)); v.setFloat("variable.life", rnd(0.7, 1.3));
    v.setFloat("variable.speed", speed); v.setFloat("variable.dx", dir.x); v.setFloat("variable.dy", dir.y); v.setFloat("variable.dz", dir.z); return v; });
}

/** Fire on the body: flames licking up off it, a spark or two. */
function burning(dim, p, n = 2) {
  for (let k = 0; k < n; k++) sprite(dim, "bw:el_flame", { x: p.x + rnd(-0.3, 0.3), y: p.y + rnd(0.2, 1.7), z: p.z + rnd(-0.3, 0.3) }, rnd(0.35, 0.6), rnd(0.18, 0.3));
  if (Math.random() < 0.6) embers(dim, { x: p.x, y: p.y + rnd(0.6, 1.5), z: p.z }, FIRE);
}

const yawTo = (from, to) => Math.atan2(-(to.x - from.x), to.z - from.z) * 180 / Math.PI;

/**
 * The art. `help` is { deal(entity, amount), near(location, radius) } (attack.js), `base` the weapon's damage, `play`
 * (name) plays the wielder's body animation, `live` () says whether the art is still going (the wielder not stopped).
 * Returns at once; it runs for about three seconds.
 */
export function vermilion(player, help, base = 6, play = null, live = () => alive(player)) {
  const dim = player.dimension, start = { ...player.location }, yaw0 = player.getRotation().y * Math.PI / 180;
  const ahead = { x: -Math.sin(yaw0), z: Math.cos(yaw0) };
  const free = p => { try { const a = dim.getBlock(p), b = dim.getBlock({ x: p.x, y: p.y + 1, z: p.z }); return (!a || a.isAir || a.isLiquid) && (!b || b.isAir || b.isLiquid); } catch { return true; } };
  // the foe: the nearest in front; with none, a point ahead stands in for them
  let foe = null, best = 99;
  for (const e of help?.near({ x: start.x + ahead.x * 3, y: start.y + 1, z: start.z + ahead.z * 3 }, 7) ?? []) {
    const d = Math.hypot(e.location.x - start.x, e.location.z - start.z); if (d < best) { best = d; foe = e; }
  }
  const spot = { x: start.x + ahead.x * 3.5, y: start.y, z: start.z + ahead.z * 3.5 };
  const centre = () => (alive(foe) ? { ...foe.location } : spot);
  if (alive(foe)) effect(foe, "slowness", 80, 255);                         // (held where they stand while it lasts)
  effect(player, "resistance", 80, 4); effect(player, "slow_falling", 90, 0);
  sfx(player, "bw.el_flame", 1, 0.7); sfx(player, "bw.draw", 0.9, 1.3); sfx(player, "bw.el_burning", 0.8, 1.2);

  // the blur of blinks
  let t = 3, ang = Math.atan2(start.z - centre().z, start.x - centre().x);
  GAPS.forEach((gap, k) => {
    t += gap;
    const at = t;
    system.runTimeout(() => {
      if (!live()) return;
      const c = centre(), from = { ...player.location }, fromYaw = player.getRotation().y;
      // to the far side of the foe, a little round from straight across; now and then from above
      ang += Math.PI + rnd(-0.9, 0.9);
      const high = k % 4 === 3, r = high ? 1.1 : rnd(1.3, 1.8);
      let to = { x: c.x + Math.cos(ang) * r, y: c.y + (high ? 1.8 : 0), z: c.z + Math.sin(ang) * r };
      if (!free(to)) to = { x: c.x + Math.cos(ang) * 0.9, y: c.y + 2.2, z: c.z + Math.sin(ang) * 0.9 };
      // the afterimage of the blow just struck, where they were
      try { const g = dim.spawnEntity("bw:jujak_ghost", from); g.teleport(from, { rotation: { x: 0, y: fromYaw } }); g.setProperty("bw:pose", (k + POSES - 1) % POSES); g.setProperty("bw:yaw", fromYaw); } catch { /* older pack */ }
      burning(dim, from, 3);
      // the blink: a streak of fire from there to here
      const mid = { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 + 1, z: (from.z + to.z) / 2 };
      const d = { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
      streak(dim, mid, { x: d.x / len, y: d.y / len, z: d.z / len }, len, FIRE);
      line(dim, { x: from.x, y: from.y + 1, z: from.z }, { x: to.x, y: to.y + 1, z: to.z }, 0.12, 0.25, FIRE);
      try { player.teleport(to, { keepVelocity: false, rotation: { x: high ? 30 : 0, y: yawTo(to, c) } }); } catch { /* blocked */ }
      play?.(BLOW[k % POSES]);
      // the blow
      const hit = { x: c.x, y: c.y + 1.1, z: c.z };
      starburst(dim, hit, rnd(1.2, 1.8), HOT); sprite(dim, "bw:el_flame", hit, 0.9, 0.25);
      for (let q = 0; q < 2; q++) feather(dim, hit, { x: rnd(-1, 1), y: rnd(0.2, 1), z: rnd(-1, 1) }, rnd(2, 4));
      for (const e of help?.near(hit, 2.2) ?? []) {
        help.deal(e, base * 0.35);
        try { e.setOnFire(3, true); } catch { /* fire immune */ }
      }
      if (alive(foe)) hurl(foe, { x: 0, z: 0 }, 0, 0.06);
      sfx(player, k % 2 ? "bw.swing" : "bw.el_swish", 0.9, 1.2 + k * 0.04); sfx(player, "bw.hit", 0.7, 1.1 + Math.random() * 0.3);
      if (k % 3 === 2) shake(player, 0.15, 0.1);
    }, at);
    // fire on the body in between, every tick
    for (let q = 1; q < gap; q++) system.runTimeout(() => { if (live()) burning(dim, player.location, 1); }, at + q);
  });
  t += 4;

  // the air goes red
  const red = t;
  system.runTimeout(() => {
    if (!live()) return;
    const c = centre();
    try { player.camera.fade({ fadeColor: { red: 0.55, green: 0.02, blue: 0.02 }, fadeTime: { fadeInTime: 0.08, holdTime: 0.05, fadeOutTime: 0.7 } }); } catch { /* no camera API */ }
    sfx(player, "bw.el_fireblast", 0.8, 0.6); sfx(player, "bw.el_roar", 0.5, 1.4); shake(player, 0.35, 0.3);
    for (let q = 0; q < 34; q++) {
      const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random()) * 5.5;
      haze(dim, { x: c.x + Math.cos(a) * r, y: c.y + rnd(0.2, 3.2), z: c.z + Math.sin(a) * r }, rnd(2.5, 4.2), rnd(1.6, 2.4), rnd(0.55, 0.8));
    }
    const p = player.location;                                              // (and round the one watching, so the whole view is in it)
    for (let q = 0; q < 10; q++) haze(dim, { x: p.x + rnd(-2, 2), y: p.y + rnd(0.5, 2.5), z: p.z + rnd(-2, 2) }, rnd(2, 3), rnd(1.4, 2.0), 0.45);
    effect(player, "invisibility", 26, 0);
  }, red);
  for (let q = 1; q <= 3; q++) system.runTimeout(() => {                    // (it keeps thickening a moment)
    if (!live()) return; const c = centre();
    for (let j = 0; j < 8; j++) { const a = Math.random() * 6.283, r = rnd(1, 5); haze(dim, { x: c.x + Math.cos(a) * r, y: c.y + rnd(0.3, 2.8), z: c.z + Math.sin(a) * r }, rnd(2.5, 4), rnd(1.4, 2), 0.6); }
  }, red + q * 2);

  // lines through the haze: the bird racing through it, one line after another
  const cuts = [];
  t = red + 5;
  for (let k = 0; k < 11; k++) {
    const at = t; t += k < 4 ? 2 : 1;
    system.runTimeout(() => {
      if (!live()) return;
      const c = centre(), a = Math.random() * Math.PI, tilt = rnd(-0.55, 0.55) * (k % 3 === 0 ? 1.8 : 1);
      const dir = { x: Math.cos(a) * Math.cos(tilt), y: Math.sin(tilt), z: Math.sin(a) * Math.cos(tilt) }, half = rnd(5, 7);
      const mid = { x: c.x + rnd(-0.4, 0.4), y: c.y + 1.1 + rnd(-0.5, 0.6), z: c.z + rnd(-0.4, 0.4) };
      const A = { x: mid.x - dir.x * half, y: mid.y - dir.y * half, z: mid.z - dir.z * half }, B = { x: mid.x + dir.x * half, y: mid.y + dir.y * half, z: mid.z + dir.z * half };
      line(dim, A, B, 0.16, 0.9, RED); line(dim, A, B, 0.05, 0.5, HOT);
      cuts.push([A, B]);
      const end = { x: B.x, y: Math.max(c.y, B.y - 1), z: B.z };
      if (free(end)) try { player.teleport(end, { keepVelocity: false, rotation: { x: 0, y: yawTo(end, c) } }); } catch { /* */ }
      for (const e of help?.near(mid, 2.0) ?? []) help.deal(e, base * 0.3);
      starburst(dim, { x: c.x, y: c.y + 1.1, z: c.z }, 1.1, RED);
      sfx(player, "bw.el_swish", 1, 1.6 + Math.random() * 0.3); if (k % 2) sfx(player, "bw.swing", 0.8, 1.9);
    }, at);
  }

  // they all flare white together, and burst
  system.runTimeout(() => {
    if (!live()) return;
    const c = centre();
    for (const [A, B] of cuts) line(dim, A, B, 0.3, 0.35, [1, 1, 1]);
    // back where it all began, facing them, the last afterimage burning off
    const back = { x: c.x - ahead.x * 3, y: c.y, z: c.z - ahead.z * 3 }, land = free(back) ? back : start;
    try { player.teleport(land, { keepVelocity: false, rotation: { x: 0, y: yawTo(land, c) } }); } catch { /* */ }
    try { player.removeEffect("invisibility"); } catch { /* */ }
    play?.("ember.c5");
  }, t + 3);
  system.runTimeout(() => {
    if (!live()) return;
    const c = centre(), hit = { x: c.x, y: c.y + 1.1, z: c.z };
    sfx(player, "bw.el_fireblast", 1, 0.9); sfx(player, "bw.clash", 1, 0.6); shake(player, 0.8, 0.4);
    try { player.camera.fade({ fadeColor: { red: 1, green: 0.85, blue: 0.6 }, fadeTime: { fadeInTime: 0.02, holdTime: 0.02, fadeOutTime: 0.35 } }); } catch { /* */ }
    starburst(dim, hit, 5, HOT); starburst(dim, hit, 3, RED);
    sprite(dim, "bw:el_firepillar", { x: c.x, y: c.y + 2.4, z: c.z }, 4.8, 0.7);
    for (let q = 0; q < 10; q++) { const a = q * 0.628; sprite(dim, "bw:el_flame", { x: c.x + Math.cos(a) * 1.4, y: c.y + 0.6, z: c.z + Math.sin(a) * 1.4 }, 1.3, 0.5); }
    for (let q = 0; q < 18; q++) feather(dim, hit, { x: rnd(-1, 1), y: rnd(0.1, 1.2), z: rnd(-1, 1) }, rnd(3, 7));
    for (const e of help?.near(hit, 3.5) ?? []) {
      help.deal(e, base * 1.5);
      try { e.setOnFire(6, true); } catch { /* fire immune */ }
      try { e.removeEffect("slowness"); } catch { /* */ }
      const d = { x: e.location.x - player.location.x, z: e.location.z - player.location.z }, n = Math.hypot(d.x, d.z) || 1;
      hurl(e, { x: d.x / n, z: d.z / n }, 1.4, 0.55);
    }
  }, t + 6);
  return t + 6;
}
