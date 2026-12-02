// Elemental weapons. Each uses an ordinary move set (spear, dagger, sword, greatsword) but has its own colours, adds
// something to every hit, and adds a spectacle of its own to the weapon art:
//   tide  (Tide Spear)        - soaks and slows; the art sends a wave rolling ahead that lifts and carries foes
//   ember (Ember Dagger)      - sets alight; the art ends in a burst of flame all around
//   storm (Storm Blade)       - sparks jump to nearby foes; the art calls lightning down on everything in reach
//   frost (Frost Greatsword)  - chills, and every third hit freezes solid; the art freezes a wide ring of ground
import { alive, facing, rightOf, hurl, sfx, effect, shake, after, starburst, streak, ring, embers, sprite, wire, lick, directed } from "./util.js";

const T = (main, alt, deep) => ({ main, alt, deep });
const UP = { x: 0, y: 1, z: 0 };
export const ELEMENTS = {
  // palettes: [0] opening moves, [1] spins / thrusts, [2] finishers, [3] the weapon art
  tide:  { palette: [T([0.25, 0.75, 1], [0.7, 0.97, 1], [0.02, 0.2, 0.5]), T([0.15, 0.6, 1], [0.6, 1, 0.95], [0, 0.15, 0.5]), T([0.3, 0.9, 1], [1, 1, 1], [0.02, 0.25, 0.55]), T([0.2, 0.8, 1], [0.85, 1, 1], [0, 0.2, 0.6])] },
  ember: { palette: [T([1, 0.5, 0.1], [1, 0.85, 0.3], [0.5, 0.08, 0]), T([1, 0.35, 0.05], [1, 0.75, 0.2], [0.5, 0.05, 0]), T([1, 0.25, 0.05], [1, 0.9, 0.4], [0.55, 0.03, 0]), T([1, 0.4, 0.05], [1, 0.95, 0.5], [0.6, 0.05, 0])] },
  storm: { palette: [T([1, 0.95, 0.4], [0.75, 0.95, 1], [0.4, 0.35, 0.05]), T([0.9, 0.95, 1], [1, 1, 0.5], [0.2, 0.3, 0.5]), T([1, 1, 0.6], [1, 1, 1], [0.45, 0.4, 0.05]), T([1, 1, 0.55], [0.8, 0.97, 1], [0.4, 0.35, 0.1])] },
  frost: { palette: [T([0.7, 0.92, 1], [1, 1, 1], [0.15, 0.35, 0.6]), T([0.6, 0.88, 1], [0.95, 1, 1], [0.1, 0.3, 0.6]), T([0.85, 0.97, 1], [1, 1, 1], [0.2, 0.4, 0.65]), T([0.75, 0.95, 1], [1, 1, 1], [0.15, 0.35, 0.65])] },
};
const at = (l, y = 0) => ({ x: l.x, y: l.y + y, z: l.z });
const chill = new Map();        // target id -> { n, until }: Frost Greatsword hits in a row

/**
 * Called for every foe an elemental weapon's blow lands on. `h` gives what only attack.js can do:
 * h.deal(entity, amount) deals extra damage as the player, h.near(location, radius) lists the foes around a point.
 */
/** The sound each element adds to a swing of its weapon. */
export const SWING = { tide: "bw.el_swish", ember: "bw.el_flame", storm: "bw.el_zap", frost: "bw.el_chill" };

export function elementHit(player, cur, target, dmg, h) {
  const el = cur.w.el, th = ELEMENTS[el].palette[2], dim = target.dimension, l = target.location, t = h.t;
  if (el === "tide") {
    effect(target, "slowness", 40, 1);
    try { target.extinguishFire?.(true); } catch { /* not burning */ }
    ring(dim, at(l, 0.15), UP, 1.3, 0.35, th.main); sprite(dim, "bw:el_drop", at(l, 1)); sprite(dim, "bw:el_bubble", at(l, 0.6));
    sfx(target, "bw.el_splash", 0.55, 1 + Math.random() * 0.3);
  } else if (el === "ember") {
    try { target.setOnFire(4, true); } catch { /* fire immune */ }
    for (let i = 0; i < 3; i++) sprite(dim, "bw:el_flame", { x: l.x + (Math.random() - 0.5) * 0.7, y: l.y + 0.5 + i * 0.35, z: l.z + (Math.random() - 0.5) * 0.7 }, 0.9, 0.45);
    embers(dim, at(l, 1.1), th.main);
    sfx(target, "bw.el_flame", 0.55, 1.1 + Math.random() * 0.3);
  } else if (el === "storm") {
    if (cur.arced) return;                                        // one jump per blow, however many it hit
    cur.arced = true; after(1, () => { cur.arced = false; });
    let from = at(l, 1.1), n = 0;
    for (const e of h.near(l, 4.5)) {
      if (e.id === target.id || n >= 2) continue;
      const to = at(e.location, 1.1), d = { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
      streak(dim, { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2, z: (from.z + to.z) / 2 }, { x: d.x / len, y: d.y / len, z: d.z / len }, len, th.main);
      starburst(dim, to, 1.6, th.alt); sprite(dim, "bw:el_bolt", at(e.location, 1.2), 2.4);
      h.deal(e, dmg * 0.35); n++; from = to;                      // the spark runs on from foe to foe
    }
    if (n) sfx(target, "bw.el_zap", 0.6, 0.9 + Math.random() * 0.3);
  } else if (el === "frost") {
    const c = chill.get(target.id), k = c && c.until > t ? c.n + 1 : 1;
    effect(target, "slowness", 50, 2);
    sprite(dim, "bw:el_snow", at(l, 1.2)); sfx(target, "bw.el_chill", 0.5, 1 + Math.random() * 0.2);
    if (k >= 3) {                                                 // the third hit in a row: frozen solid for a moment
      chill.delete(target.id);
      effect(target, "slowness", 26, 255); effect(target, "weakness", 26, 255);
      starburst(dim, at(l, 1), 3, th.main); ring(dim, at(l, 0.15), UP, 1.6, 0.5, th.alt);
      for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.4; sprite(dim, "bw:el_shard", { x: l.x + Math.cos(a) * 0.55, y: l.y, z: l.z + Math.sin(a) * 0.55 }, 1.5 + (i % 2) * 0.5, 1.3); }   // encased
      sfx(target, "bw.el_ice", 0.9, 1);
    } else chill.set(target.id, { n: k, until: t + 80 });
    if (chill.size > 200) for (const [id, v] of chill) if (v.until < t) chill.delete(id);
  }
}

const add = (p, v, k) => ({ x: p.x + v.x * k, y: p.y + (v.y ?? 0) * k, z: p.z + v.z * k });
// The dragon's picture (head and neck) is HEAD_LEN blocks long; its snout is SNOUT of that length ahead of its centre;
// NECK is how many path points (0.9 blocks each) lie between the snout and the end of the picture's own neck, which is
// where the body behind has to meet it; BODY_LEN makes a length of body exactly as thick as that neck.
// (These follow from the picture: tools/dragonart.py prints them.)
const HEAD_LEN = 14, SNOUT = 0.4994, NECK = 15, BODY_LEN = 3.5;
/** A smooth path through `pts` (Catmull-Rom), re-cut into points `step` blocks apart, each with the direction of travel. */
function pathThrough(pts, step) {
  const fine = [], P = i => pts[Math.max(0, Math.min(pts.length - 1, i))];
  for (let i = 0; i < pts.length - 1; i++) for (let k = 0; k < 8; k++) {
    const t = k / 8, a = P(i - 1), b = P(i), c = P(i + 1), d = P(i + 2), q = {};
    for (const ax of ["x", "y", "z"]) q[ax] = 0.5 * (2 * b[ax] + (c[ax] - a[ax]) * t + (2 * a[ax] - 5 * b[ax] + 4 * c[ax] - d[ax]) * t * t + (3 * b[ax] - a[ax] - 3 * c[ax] + d[ax]) * t * t * t);
    fine.push(q);
  }
  fine.push(pts[pts.length - 1]);
  const out = [fine[0]]; let carry = 0;
  for (let i = 1; i < fine.length; i++) {
    const a = fine[i - 1], b = fine[i], len = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
    for (let s = step - carry; s <= len; s += step) out.push({ x: a.x + (b.x - a.x) * s / len, y: a.y + (b.y - a.y) * s / len, z: a.z + (b.z - a.z) * s / len });
    carry = (carry + len) % step;
  }
  return out.map((p, i) => {
    const a = out[Math.max(0, i - 1)], b = out[Math.min(out.length - 1, i + 1)], l = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z) || 1;
    return { p, d: { x: (b.x - a.x) / l, y: (b.y - a.y) / l, z: (b.z - a.z) / l } };
  });
}

/**
 * The Tide Spear's art. As the spear is swung round, streams of water coil up about the wielder; they gather into a
 * dragon, which climbs out of the coil, arches high over the ground ahead, and comes down on the nearest foe in front
 * (or ten blocks out), jaws first. It strikes whatever it passes through on the way, and where it lands the water
 * bursts up in geysers and throws everything outward.
 */
function waterDragon(player, cur, h, th, base) {
  const dim = player.dimension, f = facing(player), side = rightOf(f), o = at(player.location);
  // the target: the nearest foe ahead, a few blocks off at least; else the ground ten blocks out
  let T = add(o, f, 10), best = 99;
  for (const e of h.near(add(o, f, 7.5), 7.5)) {
    const dx = e.location.x - o.x, dz = e.location.z - o.z, d = Math.hypot(dx, dz);
    if (d < 3 || d > 14 || (dx * f.x + dz * f.z) / d < 0.5 || d >= best) continue;
    best = d; T = at(e.location);
  }
  const reach = Math.hypot(T.x - o.x, T.z - o.z);
  // the path: a rising coil round the wielder, a climb, an arch, and the dive
  const way = [];
  for (let k = 0; k <= 9; k++) { const a = -1.9 + k * 0.78, r = 2.3 + k * 0.07; way.push({ x: o.x + (f.x * Math.cos(a) + side.x * Math.sin(a)) * r, y: o.y + 0.5 + k * 0.3, z: o.z + (f.z * Math.cos(a) + side.z * Math.sin(a)) * r }); }
  const coilEnd = way.length - 1;
  way.push({ x: o.x + f.x * 2.2 + side.x * 1.2, y: o.y + 5.6, z: o.z + f.z * 2.2 + side.z * 1.2 });
  way.push({ x: o.x + f.x * reach * 0.55 - side.x * 0.8, y: o.y + 7.6, z: o.z + f.z * reach * 0.55 - side.z * 0.8 });
  way.push({ x: T.x - f.x * 1.6, y: T.y + 5.4, z: T.z - f.z * 1.6 });
  way.push({ x: T.x, y: T.y + 0.9, z: T.z });
  const path = pathThrough(way, 0.9), speed = 2;                                       // the head covers two points (1.8 blocks) a tick
  let formed = -1;                                                                    // the point at which the streams become a dragon
  { let bestD = 1e9; const c = way[coilEnd]; path.forEach((q, i) => { const dd = Math.hypot(q.p.x - c.x, q.p.y - c.y, q.p.z - c.z); if (dd < bestD) { bestD = dd; formed = i; } }); }
  const struck = new Set(), swept = new Set();
  // The dragon itself is an entity with a model (bw:water_dragon): summoned when the streams gather, carried along the
  // path snout-first, tilted to the path's slope, and removed after it lands. Should it fail to appear, the dragon is
  // drawn with sprites instead.
  let dragon = null;
  const steer = q => {
    try {
      dragon.teleport(q.p, { rotation: { x: 0, y: Math.atan2(-q.d.x, q.d.z) * 180 / Math.PI } });
      dragon.setProperty("bw:pitch", Math.max(-90, Math.min(90, -Math.asin(Math.max(-1, Math.min(1, q.d.y))) * 180 / Math.PI)));
    } catch { /* gone */ }
  };
  const dismiss = () => { try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ } dragon = null; };
  sfx(player, "bw.el_wave", 1, 0.85); sfx(player, "bw.el_swish", 0.9, 0.8);
  const ticks = Math.ceil(path.length / speed);
  for (let n = 0; n < ticks; n++) after(n + 1, () => {
    if (!alive(player)) { dismiss(); return; }
    const hi = Math.min(path.length - 1, (n + 1) * speed), head = path[hi], isDragon = hi >= formed;
    // the body is laid down behind the head, thinning as it ages. Before the dragon forms it is streams, slimmer and
    // short-lived; afterwards it starts a neck's length behind the snout, because the head's picture has its own neck.
    for (let i = n * speed + 1; i <= hi; i++) {
      if (i < formed && i % 2 === 0) directed(dim, "bw:el_surge", path[i].p, path[i].d, 3.4, 0.5);
      const j = i - NECK;
      if (!dragon && j >= 0 && i >= formed && j % 2 === 0) directed(dim, "bw:el_dragonbody", path[j].p, path[j].d, BODY_LEN, 0.62);
      if (i % 3 === 0) sprite(dim, "bw:el_drop", path[i].p);
    }
    if (hi >= formed && hi - speed < formed) {                                        // the moment it takes shape
      try { dragon = dim.spawnEntity("bw:water_dragon", head.p); } catch { dragon = null; }
      sfx(player, "bw.el_roar", 1, 1); sfx(player, "bw.el_geyser", 0.8, 0.8); shake(player, 0.7, 0.4);
      starburst(dim, head.p, 5, th.alt); ring(dim, head.p, head.d, 3, 0.4, th.main);
      for (let k = 0; k < 4; k++) sprite(dim, k % 2 ? "bw:el_drop" : "bw:el_bubble", add(head.p, { x: Math.cos(k * 1.6), y: 0.3, z: Math.sin(k * 1.6) }, 1.2));
    }
    if (isDragon) {
      if (dragon) steer(head);
      // (without the model:) the picture is laid along the stretch of path just behind the snout, with the snout itself a little past the head point
      const back = path[Math.max(0, hi - NECK)].p, dd = { x: head.p.x - back.x, y: head.p.y - back.y, z: head.p.z - back.z }, dl = Math.hypot(dd.x, dd.y, dd.z) || 1;
      const lie = dl > 0.5 ? { x: dd.x / dl, y: dd.y / dl, z: dd.z / dl } : head.d;
      if (!dragon) directed(dim, "bw:el_dragonhead", add(head.p, lie, 0.7 - HEAD_LEN * SNOUT), lie, HEAD_LEN, 0.13);
      if (n % 4 === 0) sfx(player, "bw.el_swish", 0.7, 0.7);
      for (const e of h.near(head.p, 2.8)) {                                          // what it passes through is struck and carried along
        if (struck.has(e.id)) continue;
        struck.add(e.id); h.deal(e, base * 0.8); effect(e, "slowness", 40, 2);
        sprite(dim, "bw:el_drop", at(e.location, 1.2)); sfx(e, "bw.el_splash", 0.8, 1);
        const fl = { x: head.d.x, z: head.d.z }, l = Math.hypot(fl.x, fl.z) || 1;
        after(1, () => { if (alive(e)) hurl(e, { x: fl.x / l, z: fl.z / l }, 0.8, 0.45); });
      }
    } else if (n % 2 === 0) for (const e of h.near(o, 3.6)) {                          // the coiling streams batter whoever stands close
      if (swept.has(e.id)) continue;
      swept.add(e.id); h.deal(e, base * 0.4); sprite(dim, "bw:el_drop", at(e.location, 1));
    }
  });
  after(ticks + 1, () => {                                                            // it comes down
    if (!alive(player)) { dismiss(); return; }
    const end = path[path.length - 1];
    if (dragon) { steer(end); after(7, dismiss); }                                    // it stays on the spot for a moment, then is gone into the spray
    else directed(dim, "bw:el_dragonhead", add(end.p, end.d, 0.9 - HEAD_LEN * SNOUT), end.d, HEAD_LEN, 0.45);
    sfx(player, "bw.el_geyser", 1, 0.7); sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.thud", 1, 0.6); sfx(player, "bw.el_roar", 0.7, 1.25); shake(player, 0.9, 0.4);
    starburst(dim, at(T, 1), 6, th.alt);
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(T, 0.12), UP, 2 + i * 1.5, 0.5, i % 2 ? th.alt : th.main));
    sprite(dim, "bw:el_geyser", at(T, 4.6), 9.2, 0.95);                                 // one great geyser where it struck, six round it
    for (let k = 0; k < 6; k++) after(2 + (k % 3), () => {
      const a = k * 1.047 + 0.4, g = { x: T.x + Math.cos(a) * 3, y: T.y, z: T.z + Math.sin(a) * 3 };
      sprite(dim, "bw:el_geyser", at(g, 2.6), 5.2 + (k % 2) * 1.2, 0.75); sprite(dim, "bw:el_wave", at(g, 0.9), 3); sprite(dim, "bw:el_drop", at(g, 3));
    });
    for (let k = 0; k < 5; k++) sprite(dim, k % 2 ? "bw:el_drop" : "bw:el_bubble", { x: T.x + Math.cos(k * 1.3) * 1.6, y: T.y + 1 + k * 0.4, z: T.z + Math.sin(k * 1.3) * 1.6 });
    for (const e of h.near(T, 4.3)) {
      h.deal(e, base * 1.4); effect(e, "slowness", 60, 2);
      const dx = e.location.x - T.x, dz = e.location.z - T.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 1.1, 0.6); });
    }
  });
}

/**
 * Called when an elemental weapon's art starts: that element's own spectacle, on top of the move.
 * Every art has three beats: the element gathers round the wielder while the move winds up, the climax as its
 * last blow lands, and something that lingers or follows afterwards.
 */
export function elementSkill(player, st, cur, h) {
  const el = cur.w.el, th = ELEMENTS[el].palette[3], dim = player.dimension, base = cur.w.dmg;
  const live = () => alive(player) && st.cur === cur;
  const climax = { tide: 2, ember: 16, storm: 15, frost: 22 }[el];          // (the tide's dragon starts at once and takes the whole move)
  const mote = { tide: "bw:el_bubble", ember: "bw:el_ash", storm: "bw:el_static", frost: "bw:el_snow" }[el];
  sfx(player, { tide: "bw.el_bubble", ember: "bw.el_burning", storm: "bw.el_zap", frost: "bw.el_chill" }[el], 0.8, 0.9);
  // 1. gathering: the element rises round the wielder, closer and thicker as the climax nears
  for (let k = 0; k * 3 < climax; k++) after(k * 3, () => {
    if (!live()) return;
    const l = player.location, a = k * 2.1, r = 1.8 - k * 0.18;
    sprite(dim, mote, { x: l.x + Math.cos(a) * r, y: l.y + 0.5 + k * 0.25, z: l.z + Math.sin(a) * r });
    sprite(dim, mote, { x: l.x - Math.cos(a) * r, y: l.y + 0.9 + k * 0.2, z: l.z - Math.sin(a) * r });
    ring(dim, at(l, 0.12), UP, 2.4 - k * 0.3, 0.25, k % 2 ? th.alt : th.main);
  });

  if (el === "tide") after(climax, () => { if (live()) waterDragon(player, cur, h, th, base); });
  else if (el === "ember") after(climax, () => {   // the last stab bursts into flame all around
    if (!live()) return;
    const l = at(player.location);
    sfx(player, "bw.el_fireblast", 1, 1); sfx(player, "bw.el_flame", 0.8, 0.8); shake(player, 0.7, 0.3);
    starburst(dim, at(l, 1), 5, th.main);
    sprite(dim, "bw:el_firepillar", at(l, 4), 8, 0.9); sprite(dim, "bw:el_ash", at(l, 1.5));                 // a pillar of fire where the wielder stands
    after(3, () => { for (let k = 0; k < 6; k++) { const a = k * 1.047 + 0.5; sprite(dim, "bw:el_firepillar", { x: l.x + Math.cos(a) * 2.7, y: l.y + 2.4, z: l.z + Math.sin(a) * 2.7 }, 4.8, 0.7); } });   // and six round it
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => {                                                      // rings of flame racing outward
      const r = 1.2 + i * 1.1, n = 8 + i * 4;
      ring(dim, at(l, 0.15), UP, r, 0.45, i % 2 ? th.alt : th.main);
      for (let k = 0; k < n; k++) { const a = k * 6.283 / n + i * 0.4; sprite(dim, "bw:el_flame", { x: l.x + Math.cos(a) * r, y: l.y + 0.7, z: l.z + Math.sin(a) * r }, 1.5 + i * 0.5, 0.55 + i * 0.3); }
    });
    for (const e of h.near(l, 3.4)) {
      h.deal(e, base * 0.9); try { e.setOnFire(6, true); } catch { /* fire immune */ }
      sprite(dim, "bw:el_firepillar", at(e.location, 1.8), 3.6, 0.7); sprite(dim, "bw:el_ash", at(e.location, 1.2));
    }
    // the ground burns on: for a second and a half flames flicker over it, and what stands in them keeps burning
    for (let k = 1; k <= 5; k++) after(4 + k * 6, () => {
      for (let j = 0; j < 5; j++) { const a = Math.random() * 6.283, r = Math.random() * 3.2; sprite(dim, "bw:el_flame", { x: l.x + Math.cos(a) * r, y: l.y + 0.6, z: l.z + Math.sin(a) * r }, 1.2 + Math.random() * 0.8, 0.5); }
      if (k % 2) { sprite(dim, "bw:el_ash", at(l, 0.8)); sfx(player, "bw.el_burning", 0.6, 0.9 + Math.random() * 0.3); }
      if (alive(player)) for (const e of h.near(l, 3.2)) { h.deal(e, base * 0.12); try { e.setOnFire(3, true); } catch { /* fire immune */ } }
    });
  });
  else if (el === "storm") after(climax, () => {   // the second turn calls lightning down on everything in reach
    if (!live()) return;
    const l0 = at(player.location);
    sfx(player, "bw.el_thunder", 1, 1); sfx(player, "bw.el_zap", 0.8, 0.8); shake(player, 0.8, 0.3);
    sprite(dim, "bw:el_greatbolt", at(l0, 5), 10); sprite(dim, "bw:el_static", at(l0, 1.4)); starburst(dim, at(l0, 1.2), 4.5, th.main);      // the first bolt takes the blade itself
    for (let k = 0; k < 5; k++) { const a = k * 1.257; after(k, () => sprite(dim, "bw:el_bolt", { x: l0.x + Math.cos(a) * 3, y: l0.y + 1.6, z: l0.z + Math.sin(a) * 3 }, 3.2)); }   // the air around crackles
    let n = 0, prev = null;
    for (const e of h.near(l0, 5.5)) {
      if (n++ >= 6) break;
      const before = prev; prev = e;
      after(n, () => {
        if (!alive(e)) return;
        const l = at(e.location);
        // a great bolt from the sky, a flash, a scorch ring, static thrown off - and a thread of light from the foe struck before
        sprite(dim, "bw:el_greatbolt", at(l, 4.2), 8.4); streak(dim, at(l, 3.5), { x: 0.05, y: -1, z: 0 }, 7, th.alt);
        starburst(dim, at(l, 1), 3.4, th.main); ring(dim, at(l, 0.15), UP, 1.6, 0.3, th.alt); sprite(dim, "bw:el_static", at(l, 1.1));
        if (alive(before)) { const b = at(before.location, 1.1), d = { x: l.x - b.x, y: l.y + 1.1 - b.y, z: l.z - b.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
          streak(dim, { x: (l.x + b.x) / 2, y: (l.y + 1.1 + b.y) / 2, z: (l.z + b.z) / 2 }, { x: d.x / len, y: d.y / len, z: d.z / len }, len, th.main); }
        sfx(e, "bw.el_thunder", 0.6, 1.25 + Math.random() * 0.2); sfx(e, "bw.el_zap", 0.7, 1);
        if (alive(player)) h.deal(e, base * 1.2);
        effect(e, "slowness", 14, 255);                                                                    // jolted
        after(7, () => {                                                                                   // and the echo: a second, thinner strike
          if (!alive(e) || !alive(player)) return;
          const l2 = at(e.location);
          sprite(dim, "bw:el_bolt", { x: l2.x + 0.3, y: l2.y + 3.4, z: l2.z - 0.2 }, 6.8); sprite(dim, "bw:el_static", at(l2, 1)); starburst(dim, at(l2, 1), 2.2, th.alt);
          sfx(e, "bw.el_zap", 0.8, 1.3);
          h.deal(e, base * 0.4);
        });
      });
    }
  });
  else if (el === "frost") after(climax, () => {   // the final blow freezes a wide ring of ground
    if (!live()) return;
    const l = at(player.location), f = facing(player), heart = { x: l.x + f.x * 2.2, y: l.y, z: l.z + f.z * 2.2 };
    sfx(player, "bw.el_ice", 1, 0.75); sfx(player, "bw.thud", 0.8, 0.6); shake(player, 0.7, 0.3);
    sprite(dim, "bw:el_glacier", heart, 5.6, 2.3); sprite(dim, "bw:el_snow", at(heart, 3));                  // a glacier bursts up where the blade came down
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(l, 0.12), UP, 2.4 + i * 1.6, 0.6, i % 2 ? th.alt : th.main));
    for (let j = 0; j < 2; j++) after(1 + j * 3, () => {                                                     // two rings of spikes, the outer ones taller
      const r = 2.4 + j * 2.4, n = 8 + j * 6;
      sfx(player, "bw.el_ice", 0.8, 1.1 - j * 0.2);
      for (let i = 0; i < n; i++) {
        const a = i * 6.283 / n + j * 0.3, p = { x: l.x + Math.cos(a) * r, y: l.y, z: l.z + Math.sin(a) * r };
        sprite(dim, "bw:el_shard", p, 1.6 + j * 1.1 + (i % 3) * 0.4, 1.9 + j * 0.3);
        if (i % 3 === 0) sprite(dim, "bw:el_snow", at(p, 1.6));
      }
    });
    sprite(dim, "bw:el_snow", at(l, 2.2)); starburst(dim, at(l, 1), 4.5, th.main);
    const frozen = [];
    for (const e of h.near(l, 5.6)) {
      h.deal(e, base * 0.6); effect(e, "slowness", 44, 255); effect(e, "weakness", 44, 255); frozen.push(e);
      const p = e.location;                                                                                  // each foe is locked in a cage of ice
      for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.4; sprite(dim, "bw:el_shard", { x: p.x + Math.cos(a) * 0.6, y: p.y, z: p.z + Math.sin(a) * 0.6 }, 2 + (i % 2) * 0.5, 1.9); }
      starburst(dim, at(p, 1), 2.4, th.main);
    }
    after(38, () => {                                                                                        // then it all shatters at once
      if (!alive(player)) return;
      sfx(player, "bw.el_shatter", 1, 1);
      sprite(dim, "bw:el_chip", at(heart, 1.5)); sprite(dim, "bw:el_chip", at(heart, 3)); starburst(dim, at(heart, 2), 4, th.main);
      for (const e of frozen) { if (!alive(e)) continue; sprite(dim, "bw:el_chip", at(e.location, 1)); starburst(dim, at(e.location, 1), 2.6, th.alt); h.deal(e, base * 0.35); }
    });
  });
}

/**
 * What an elemental blade leaves along a cut, besides its coloured stroke. The cut is an arc about `centre` in the plane
 * spanned by the unit vectors S (where the blade starts) and T (a quarter turn on), `sweep` degrees long.
 *   tide  - a ribbon of water: spray thrown off the edge, little crests riding the arc, bubbles where it ends
 *   ember - the cut burns: a row of flames that stands for a moment along the whole arc, sparks rising off it
 *   storm - a broken, jagged arc: short bolts and threads of light jumping from point to point, static at both ends
 *   frost - the air freezes behind the blade: chips of ice and snow along the arc, crystals at its end
 */
export function elementArc(dim, el, centre, S, T, radius, sweep, big) {
  const th = ELEMENTS[el].palette[1], turn = Math.min(sweep, 360) * Math.PI / 180, n = Math.max(5, Math.round(turn * radius * (el === "ember" ? 2.0 : 1.1)));      // fire stands closer together
  const pt = (a, r = radius) => ({ x: centre.x + (S.x * Math.cos(a) + T.x * Math.sin(a)) * r, y: centre.y + (S.y * Math.cos(a) + T.y * Math.sin(a)) * r, z: centre.z + (S.z * Math.cos(a) + T.z * Math.sin(a)) * r });
  const tan = a => ({ x: -S.x * Math.sin(a) + T.x * Math.cos(a), y: -S.y * Math.sin(a) + T.y * Math.cos(a), z: -S.z * Math.sin(a) + T.z * Math.cos(a) });
  const size = big ? 1.3 : 1;
  for (let k = 0; k <= n; k++) {
    const a = turn * k / n, p = pt(a, radius * 0.95);
    after(Math.floor(k * 3 / (n + 1)), () => {                // laid down as the blade passes, not all at once
      if (el === "tide") {
        if (k % 2 === 0) sprite(dim, "bw:el_drop", p);
        streak(dim, p, tan(a), 1.3, k % 2 ? th.alt : [1, 1, 1]);
        if (k === n) sprite(dim, "bw:el_bubble", p);
      } else if (el === "ember") {
        sprite(dim, "bw:el_flame", { x: p.x, y: p.y + 0.25, z: p.z }, (0.9 + (k % 3) * 0.25) * size, 0.3 + (k % 2) * 0.15);
        if (k % 2 === 0) lick(dim, pt(a, radius * 1.02), tan(a), (1.7 + (k % 3) * 0.4) * size, 0.32);                  // tongues of fire streaming off the edge, the way it travels
        if (k % 6 === 3) sprite(dim, "bw:el_ash", p);
        // and the cut goes on burning: for most of a second flames flare up again along it, smaller each time, then only sparks
        for (const [wait, tall] of [[5, 0.8], [9, 0.6], [13, 0.4]]) if ((k + wait) % 3 === 0) after(wait, () => {
          const q = pt(a + (Math.random() - 0.5) * 0.2, radius * (0.9 + Math.random() * 0.12));
          sprite(dim, "bw:el_flame", { x: q.x, y: q.y + 0.2, z: q.z }, tall * size * (0.8 + Math.random() * 0.5), 0.4);
          if (wait === 13 && k % 2) embers(dim, q, th.main);
        });
        if (k === n) after(6, () => sprite(dim, "bw:el_ash", pt(turn * 0.5, radius * 0.9)));
      } else if (el === "storm") {
        const q = pt(turn * Math.min(n, k + 1) / n, radius * (0.82 + Math.random() * 0.3)), d = { x: q.x - p.x, y: q.y - p.y + (Math.random() - 0.5) * 0.5, z: q.z - p.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
        streak(dim, { x: (p.x + q.x) / 2, y: (p.y + q.y) / 2, z: (p.z + q.z) / 2 }, { x: d.x / len, y: d.y / len, z: d.z / len }, len * 1.3, k % 2 ? th.main : [1, 1, 1]);   // a jagged thread
        if (k % 3 === 0) sprite(dim, "bw:el_bolt", p, 1.5 * size);
        if (k === 0 || k === n) sprite(dim, "bw:el_static", p);
        if (k % 2 === 0) wire(dim, p, tan(a), 1.6 * size, 0.3);                                   // wires of lightning lying along the cut
      } else if (el === "frost") {
        if (k % 2 === 0) sprite(dim, "bw:el_snow", p);
        if (k % 3 === 0) sprite(dim, "bw:el_chip", p);
        streak(dim, pt(a, radius * 0.8), tan(a), 1.2, [1, 1, 1]);                                 // a pale inner edge: rime
        if (k === n) sprite(dim, "bw:el_shard", { x: p.x, y: p.y - 0.6, z: p.z }, 1.2 * size, 0.6);
      }
    });
  }
}

/**
 * Lightning does not stop when the blade does: for half a second after a storm cut, thin wires of it keep crawling
 * and snapping over the place it passed - around `centre`, out to `radius` - with a crackle now and then.
 */
export function crackle(dim, centre, radius, ticks = 10, sound = null) {
  for (let k = 1; k <= ticks; k++) after(k, () => {
    for (let j = 0; j < (k < 4 ? 2 : 1); j++) {
      const a = Math.random() * 6.283, r = radius * (0.35 + Math.random() * 0.75), b = Math.random() * 6.283;
      wire(dim, { x: centre.x + Math.cos(a) * r, y: centre.y + (Math.random() - 0.5) * 1.2, z: centre.z + Math.sin(a) * r },
        { x: Math.cos(b), y: (Math.random() - 0.5) * 0.9, z: Math.sin(b) }, 1.1 + Math.random() * 1.6, 0.22 + Math.random() * 0.15);
    }
    if (sound && (k === 3 || k === 7)) sfx(sound, "bw.el_zap", 0.35, 1.3 + Math.random() * 0.4);
  });
}

/**
 * A lunge with an elemental weapon leaves its element along the ground it crosses. `player` is about to be thrown
 * along `dir` with force `f`. The storm's is the loudest: wires of lightning racing ahead and crawling over the floor
 * for the whole dash, a white line of speed, dust kicked up, and a crack of static at both ends.
 */
export function elementDash(player, el, dir, f) {
  const dim = player.dimension, th = ELEMENTS[el].palette[1], side = rightOf(dir), reach = 1.5 + f * 2.2;
  const o = { x: player.location.x, y: player.location.y, z: player.location.z };
  if (el === "storm") {
    sfx(player, "bw.el_zap", 0.8, 0.85); if (f > 2) sfx(player, "bw.el_thunder", 0.5, 1.5);
    sprite(dim, "bw:el_static", at(o, 0.9)); starburst(dim, at(o, 0.8), 2.4, th.alt);
    streak(dim, { x: o.x + dir.x * reach * 0.5, y: o.y + 0.9, z: o.z + dir.z * reach * 0.5 }, { x: dir.x, y: 0, z: dir.z }, reach * 1.6, [1, 1, 1]);     // the line of the dash itself
    for (let k = 0; k <= 5; k++) after(k, () => {
      if (!alive(player)) return;
      const p = player.location, back = { x: p.x - dir.x * 0.6, y: p.y, z: p.z - dir.z * 0.6 };
      for (const s of [-1, 1]) {                              // wires crawling over the ground on both sides, leaning along the dash
        const w = (0.5 + Math.random() * 0.9) * s, lean = (Math.random() - 0.5) * 0.7;
        wire(dim, { x: back.x + side.x * w, y: back.y + 0.15 + Math.random() * 0.5, z: back.z + side.z * w },
          { x: dir.x + side.x * lean, y: Math.random() * 0.35, z: dir.z + side.z * lean }, 1.8 + Math.random() * 1.8, 0.28 + Math.random() * 0.15);
      }
      wire(dim, at(p, 1 + Math.random() * 0.5), { x: dir.x, y: (Math.random() - 0.5) * 0.5, z: dir.z }, 2.6, 0.2);      // and one along the body
      embers(dim, at(back, 0.25), [0.85, 0.85, 0.9]);         // dust torn up behind
      if (k === 5) { sprite(dim, "bw:el_static", at(p, 0.9)); crackle(dim, at(p, 0.8), 1.6, 6, player); }
    });
    crackle(dim, { x: o.x + dir.x * reach * 0.5, y: o.y + 0.5, z: o.z + dir.z * reach * 0.5 }, reach * 0.5, 9);                  // the path keeps sparking after
    return;
  }
  for (let k = 0; k <= 4; k++) after(k, () => {               // the others: a lighter trail of their own
    if (!alive(player)) return;
    const p = player.location, b = { x: p.x - dir.x * 0.6, y: p.y, z: p.z - dir.z * 0.6 };
    if (el === "tide") { sprite(dim, "bw:el_drop", at(b, 0.5)); if (k % 2 === 0) sprite(dim, "bw:el_wave", at(b, 0.45), 1.5); }
    else if (el === "ember") {                              // fire blown back off the runner, and a burning track left on the ground
      lick(dim, at(p, 0.9 + Math.random() * 0.4), dir, 2.4 + f * 0.5, 0.3);
      for (const s2 of [-1, 1]) lick(dim, { x: b.x + side.x * 0.45 * s2, y: b.y + 0.3, z: b.z + side.z * 0.45 * s2 }, { x: dir.x + side.x * 0.25 * s2, y: 0.15, z: dir.z + side.z * 0.25 * s2 }, 1.8, 0.35);
      const spot = { x: b.x, y: b.y, z: b.z };
      for (const [wait, tall] of [[0, 1.3], [4, 1.0], [8, 0.8], [12, 0.5]]) after(wait, () => sprite(dim, "bw:el_flame", { x: spot.x + (Math.random() - 0.5) * 0.5, y: spot.y + 0.55, z: spot.z + (Math.random() - 0.5) * 0.5 }, tall + Math.random() * 0.4, 0.45));
      if (k === 0) { sfx(player, "bw.el_flame", 0.8, 0.8); starburst(dim, at(o, 0.8), 2.6, th.main); sprite(dim, "bw:el_ash", at(o, 0.8)); }
      if (k === 4) { sprite(dim, "bw:el_ash", at(p, 0.8)); sfx(player, "bw.el_burning", 0.5, 1.1); }
    }
    else if (el === "frost") { sprite(dim, "bw:el_snow", at(b, 0.8)); if (k % 2) sprite(dim, "bw:el_shard", b, 1 + Math.random() * 0.6, 0.6); }
  });
}

/**
 * A thrust, from `from` along the unit direction n for `len` blocks. Each element has a picture of its own for it:
 *   tide  - the striped stream of the cut, driven straight: a wave on its side, foam breaking at the point, a second
 *           smaller wave riding just above it, spray, and a geyser where it lands
 *   frost - a spear of ice that shoots out to full length at once, crystals on its flanks, stands a moment in a drift
 *           of snow, and then breaks up into chips along its whole length
 *   ember - a lance of fire: one great tongue with smaller ones streaming along it and flames down its length
 *   storm - jagged threads and wires of lightning laid over the ordinary thrust
 * Returns true when it has drawn the whole thrust itself (the caller then leaves out the ordinary streaks and rings).
 */
export function elementLine(dim, el, from, n, len, big) {
  const th = ELEMENTS[el].palette[1], steps = Math.max(3, Math.round(len * 1.2)), size = big ? 1.3 : 1;
  const pt = k => ({ x: from.x + n.x * len * k, y: from.y + n.y * len * k, z: from.z + n.z * len * k });
  const mid = pt(0.5), tip = pt(1);
  if (el === "tide") {
    directed(dim, "bw:el_surge", pt(0.55), n, len * 1.3 * size, 0.42);
    after(1, () => directed(dim, "bw:el_surge", { x: pt(0.5).x, y: mid.y + 0.3 * size, z: pt(0.5).z }, { x: n.x, y: n.y + 0.06, z: n.z }, len * 0.95 * size, 0.36));
    sprite(dim, "bw:el_bubble", pt(0.1));
    for (const k of [0.45, 0.75, 1]) sprite(dim, "bw:el_drop", pt(k));
    after(2, () => { sprite(dim, "bw:el_geyser", { x: tip.x, y: tip.y + 0.4, z: tip.z }, 2.6 * size, 0.45); sprite(dim, "bw:el_drop", tip); });
    return true;
  }
  if (el === "frost") {
    directed(dim, "bw:el_lance", pt(0.55), n, len * 1.3 * size, 0.6);
    for (let i = 0; i <= steps; i += 2) sprite(dim, "bw:el_snow", pt(i / steps));
    starburst(dim, tip, 2.4 * size, th.main); ring(dim, tip, n, 1.4 * size, 0.3, th.alt);
    after(11, () => { for (const k of [0.2, 0.5, 0.8, 1]) sprite(dim, "bw:el_chip", pt(k)); starburst(dim, mid, 2 * size, [1, 1, 1]); });      // and it breaks up
    return true;
  }
  if (el === "ember") {
    directed(dim, "bw:el_lick", pt(0.55), n, len * 1.35 * size, 0.38);
    for (let i = 0; i <= steps; i++) {
      const k = i / steps, p = pt(k);
      sprite(dim, "bw:el_flame", { x: p.x, y: p.y + 0.2, z: p.z }, (0.7 + k * 0.6) * size, 0.3 + k * 0.2);                    // hottest at the point
      if (i % 2 === 0) lick(dim, p, n, (1.4 + k) * size, 0.3);
    }
    sprite(dim, "bw:el_flame", { x: tip.x, y: tip.y + 0.3, z: tip.z }, 1.8 * size, 0.5); sprite(dim, "bw:el_ash", tip);
    starburst(dim, tip, 2.4 * size, th.main);
    return true;
  }
  for (let i = 0; i <= steps; i++) {                         // storm
    const k = i / steps, p = pt(k), j = { x: (Math.random() - 0.5) * 0.5, y: (Math.random() - 0.5) * 0.5, z: (Math.random() - 0.5) * 0.5 };
    streak(dim, { x: p.x + j.x, y: p.y + j.y, z: p.z + j.z }, { x: n.x + j.x, y: n.y + j.y * 2, z: n.z + j.z }, len / steps * 1.8, i % 2 ? th.main : [1, 1, 1]);
    if (i % 2 === 0) sprite(dim, "bw:el_static", p);
    if (i % 2) wire(dim, p, { x: n.x + j.x * 0.6, y: n.y + j.y, z: n.z + j.z * 0.6 }, 1.8 * size, 0.28);
  }
  sprite(dim, "bw:el_bolt", tip, 2.4 * size);
  return false;
}
