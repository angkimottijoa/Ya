// Elemental weapons. Each uses an ordinary move set (spear, dagger, sword, greatsword) but has its own colours, adds
// something to every hit, and adds a spectacle of its own to the weapon art:
//   tide  (Tide Spear)        - soaks and slows; its cuts leave currents turning round the wielder, and the art gathers them into a dragon that charges at the wielder's side
//   ember (Ember Dagger)      - sets alight; the art ends in a burst of flame all around
//   storm (Storm Blade)       - sparks jump to nearby foes; the art calls lightning down on everything in reach
//   azure (Azure Dragon Spear) - the tide's water and the storm's lightning together; sneaking twice calls the Azure Dragon
//   frost (Frost Greatsword)  - chills, and every third hit freezes solid; the art freezes a wide ring of ground
import { beastShock } from "./spectacle.js";
import { MolangVariableMap } from "@minecraft/server";
import { azureCoil } from "./coil.js";
import { azureFlow } from "./flow.js";
import { vermilion } from "./jujak.js";
import { action } from "./living.js";
import { now, alive, facing, rightOf, hurl, knock, sfx, effect, shake, after, starburst, streak, ring, embers, sprite, wire, lick, directed, ribbon, elementStroke } from "./util.js";
import { CFG } from "./config.js";

const T = (main, alt, deep) => ({ main, alt, deep });
const UP = { x: 0, y: 1, z: 0 };
export const ELEMENTS = {
  // palettes: [0] opening moves, [1] spins / thrusts, [2] finishers, [3] the weapon art
  tide:  { palette: [T([0.25, 0.75, 1], [0.7, 0.97, 1], [0.02, 0.2, 0.5]), T([0.15, 0.6, 1], [0.6, 1, 0.95], [0, 0.15, 0.5]), T([0.3, 0.9, 1], [1, 1, 1], [0.02, 0.25, 0.55]), T([0.2, 0.8, 1], [0.85, 1, 1], [0, 0.2, 0.6])] },
  ember: { palette: [T([1, 0.5, 0.1], [1, 0.85, 0.3], [0.5, 0.08, 0]), T([1, 0.35, 0.05], [1, 0.75, 0.2], [0.5, 0.05, 0]), T([1, 0.25, 0.05], [1, 0.9, 0.4], [0.55, 0.03, 0]), T([1, 0.4, 0.05], [1, 0.95, 0.5], [0.6, 0.05, 0])] },
  storm: { palette: [T([1, 0.95, 0.4], [0.75, 0.95, 1], [0.4, 0.35, 0.05]), T([0.9, 0.95, 1], [1, 1, 0.5], [0.2, 0.3, 0.5]), T([1, 1, 0.6], [1, 1, 1], [0.45, 0.4, 0.05]), T([1, 1, 0.55], [0.8, 0.97, 1], [0.4, 0.35, 0.1])] },
  azure: { palette: [T([0.2, 0.8, 1], [0.85, 1, 1], [0.02, 0.25, 0.6]), T([0.3, 0.9, 1], [1, 1, 1], [0, 0.2, 0.55]), T([0.45, 0.95, 1], [1, 1, 1], [0.05, 0.3, 0.6]), T([0.3, 0.85, 1], [0.9, 1, 1], [0, 0.25, 0.65])] },
  frost: { palette: [T([0.7, 0.92, 1], [1, 1, 1], [0.15, 0.35, 0.6]), T([0.6, 0.88, 1], [0.95, 1, 1], [0.1, 0.3, 0.6]), T([0.85, 0.97, 1], [1, 1, 1], [0.2, 0.4, 0.65]), T([0.75, 0.95, 1], [1, 1, 1], [0.15, 0.35, 0.65])] },
};
const at = (l, y = 0) => ({ x: l.x, y: l.y + y, z: l.z });
const chill = new Map();        // target id -> { n, until }: Frost Greatsword hits in a row

/**
 * Called for every foe an elemental weapon's blow lands on. `h` gives what only attack.js can do:
 * h.deal(entity, amount) deals extra damage as the player, h.near(location, radius) lists the foes around a point.
 */
/** The sound each element adds to a swing of its weapon. */
export const SWING = { azure: "bw.el_swish", tide: "bw.el_swish", ember: "bw.el_flame", storm: "bw.el_zap", frost: "bw.el_chill" };

export function elementHit(player, cur, target, dmg, h) {
  if (cur.w.el === "azure") {                                     // water and lightning: it soaks, and a spark jumps on to the next foe
    cur.asTide ??= { ...cur, w: { ...cur.w, el: "tide" } }; cur.asStorm ??= { ...cur, w: { ...cur.w, el: "storm" } };
    elementHit(player, cur.asTide, target, dmg, h); elementHit(player, cur.asStorm, target, dmg * 0.8, h);
    return;
  }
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
// (Only if the dragon's model cannot be summoned:) its picture, head and neck, is HEAD_LEN blocks long at full size,
// its snout SNOUT of that length ahead of the picture's centre; a length of body BODY_LEN long is as thick as its neck.
const HEAD_LEN = 14, SNOUT = 0.4994, BODY_LEN = 3.5;

// ---- the Tide Spear's currents
// Every cut of the Tide Spear leaves its water behind: a current, a flat stroke of water that goes on turning round
// the wielder; nothing is drawn for it (it shows only when the art gathers them). Up to six are kept, for twelve seconds after the last cut. The spear's art
// gathers them into the dragon.
const currents = new Map();      // player id -> { n, until, player }
export const CURRENT_MAX = 6;
export function tideCurrent(player, t) {
  const c = currents.get(player.id) ?? { n: 0 };
  c.n = Math.min(CURRENT_MAX, c.n + 1); c.until = t + 240; c.player = player; currents.set(player.id, c);
}
export const currentsOf = player => currents.get(player.id)?.n ?? 0;
const lean = (k, t) => { const a = k * 2.4 + t * 0.06, tilt = 0.4 + (k % 3) * 0.32; return { x: Math.sin(a) * Math.sin(tilt), y: Math.cos(tilt), z: Math.cos(a) * Math.sin(tilt) }; };
// (drawn as bw:el_current: water in the dragon's own colours, so that stroke and dragon are plainly one thing)
const current = (dim, centre, n, radius, life, rot = 0) => ribbon(dim, "bw:el_stroke_tide", centre, n, radius, life, 190, rot);
/** Stored currents run out; nothing is drawn while the spear is merely held (the currents show only when the art gathers them). */
export function tickElements(t) {
  for (const [id, c] of currents) if (t > c.until || !alive(c.player)) currents.delete(id);
}

/**
 * The Tide Spear's art, Dragon Tide.
 *  1. The currents the spear has left turning round the wielder (and the cuts of the art itself) are drawn in: they
 *     level out, tighten and stack into one rising whirl of water about the wielder - flat ribbons still.
 *  2. Out of the head of that whirl a dragon comes, a model in the round (bw:water_dragon): its body swells out along
 *     the whirl, segment after segment, as it runs once round the wielder, wound in a ring about them.
 *  3. As the wielder lunges the dragon unwinds - the ring opens out into a line - and the two charge side by side, the
 *     dragon drawing ahead and striking whatever its jaws meet.
 *  4. At the end of the run it breaks over what is ahead, and is gone into spray.
 * The more currents were stored, the larger and stronger the dragon.
 */
const SEG_BLOCKS = 9 / 16, COIL = 10, RING_Y = 0.6, GROW = 25;         // (from tools/dragon3d.py: the length of a body segment, and the bend at each joint that winds the body into a ring)
function waterDragon(player, st, cur, h, th, base) {
  const dim = player.dimension, stored = currentsOf(player), power = stored / CURRENT_MAX, size = 0.5 + 0.35 * power;
  currents.delete(player.id);
  const GATHER = 6, TURN = 8, UNWIND = 5, RUN = 60, DIVE = 16, STEP = 250 / TURN, live = () => alive(player) && st.cur === cur;
  let anchor = null;                                                                  // should the wielder be stopped, the dragon runs on from where they were
  // The wielder is given over to the art: no other move until it ends, and they fall slowly while they ride the leap
  st.busyUntil = Math.max(st.busyUntil, h.t + GATHER + TURN + UNWIND + RUN + 2);
  const r = SEG_BLOCKS * size / (COIL * Math.PI / 180), off = 1.3 + 0.9 * size;        // the ring the wound dragon makes; how far to the side it runs
  let f = facing(player), side = rightOf(f), dragon = null, done = false, last = null, way = { x: f.x, y: 0, z: f.z };
  const F3 = () => ({ x: f.x, y: 0, z: f.z });
  // a point on the ring round the wielder, and the way the dragon's head runs there (it comes round behind them, from their left to their right)
  const onRing = deg => {
    const a = deg * Math.PI / 180, l = player.location, c = Math.cos(a), s = Math.sin(a);
    return { p: { x: l.x + (f.x * c + side.x * s) * r, y: l.y + RING_Y, z: l.z + (f.z * c + side.z * s) * r }, d: { x: f.x * s - side.x * c, y: 0, z: f.z * s - side.z * c } };
  };
  const beside = (lead, lat = off, y = 1.0) => { const l = anchor ?? player.location; return { x: l.x + f.x * lead + side.x * lat, y: l.y + y, z: l.z + f.z * lead + side.z * lat }; };
  const picture = (p, d, life = 0.13) => {                                              // (without the model: the dragon's picture, laid along its course)
    const L = HEAD_LEN * (0.3 + 0.2 * size);
    directed(dim, "bw:el_dragonhead", add(p, d, 1.5 - L * SNOUT), d, L, life);
    for (let j = 0; j < 3; j++) directed(dim, "bw:el_dragonbody", add(p, d, 1.5 - L * 1.06 - j * L * 0.2), d, BODY_LEN * L / HEAD_LEN, life + 0.1);
  };
  const steer = (p, d, coil, pitch = 0) => {
    last = p; way = d;
    if (!dragon) { picture(p, d); return; }
    try {
      dragon.teleport(p, { rotation: { x: 0, y: Math.atan2(-d.x, d.z) * 180 / Math.PI } });
      dragon.setProperty("bw:pitch", pitch); dragon.setProperty("bw:coil", coil * CFG.DRAGON_COIL);
    } catch { /* gone */ }
  };
  const dismiss = () => {                                                               // it falls apart into water, all along its length
    if (done) return; done = true;
    try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ }
    if (last) for (let j = 0; j < 7; j++) sprite(dim, j % 3 ? "bw:el_drop" : "bw:el_bubble", add(last, way, -j * 2 * size));
    dragon = null;
  };
  sfx(player, "bw.el_wave", 1, 0.85);
  // The rope of water round the wielder, from one angle round to another: short lengths of stream laid close together,
  // running the way the dragon will. It is alive: it rides up and down and in and out as it goes round (`n` moves the
  // swells along it), it is thicker here and thinner there, and its leading end tapers away.
  const stream = (from, to, life, n = 0, thick = 1) => {
    for (let deg = from; deg <= to; deg += 20) {
      const a = deg * Math.PI / 180, l = player.location, c = Math.cos(a), sn = Math.sin(a), rr = r * (1 + 0.1 * Math.sin(2 * a + n * 0.9));
      const taper = deg > to - 20 ? 0.5 : deg > to - 40 ? 0.78 : 1;
      directed(dim, "bw:el_rope", { x: l.x + (f.x * c + side.x * sn) * rr, y: l.y + RING_Y + 0.16 * Math.sin(3 * a - n * 0.8), z: l.z + (f.z * c + side.z * sn) * rr },
        { x: f.x * sn - side.x * c, y: 0, z: f.z * sn - side.z * c }, (1.3 + 1.5 * size) * thick * taper * (1 + 0.15 * Math.sin(2 * a + n)), life);
    }
  };
  // 1. the currents are laid down, one after another, into a rope of water round the wielder. Those still waiting turn
  // about the wielder, levelling and swinging outward; each in its turn lies down flat on the ring at the rope's leading
  // end and becomes its next length. The rope starts as thin as a stroke and swells as they pile in.
  const rings = stored + 3;                                                             // (the art's own three cuts join them)
  for (let n = 0; n < GATHER; n++) after(n + 1, () => {
    if (!live()) return;
    const e = Math.min(1, Math.pow((n + 1) / GATHER, 1.3)), l = player.location, laid = Math.floor(rings * n / (GATHER - 1)), lead = Math.min(340, n * 38);
    for (let k = laid; k < rings; k++) {                                                // the strokes not yet in the rope
      const tl = lean(k, n * 3), nn = { x: tl.x * (1 - e), y: tl.y + (1 - tl.y) * e, z: tl.z * (1 - e) }, nl = Math.hypot(nn.x, nn.y, nn.z) || 1;
      current(dim, at(l, (0.45 + (k / rings) * 1.3) * (1 - e) + RING_Y * e), { x: nn.x / nl, y: nn.y / nl, z: nn.z / nl }, 1.5 + (r - 1.5) * e * 0.8, 0.3, k * 360 / rings - n * 45);
    }
    if (n >= 1) {
      current(dim, at(l, RING_Y), UP, r * 1.05, 0.3, -lead - 30);                       // the one being laid down now: flat on the ring, at the rope's end
      stream(0, lead, 0.3, n, 0.45 + 0.55 * n / (GATHER - 1));
    }
    if (n % 3 === 0) sprite(dim, "bw:el_bubble", at(l, 0.4 + n * 0.2));
    if (n === 3) sfx(player, "bw.el_swish", 0.9, 0.8);
  });
  // 2. the dragon comes out of the head of the whirl and runs once round the wielder, its body swelling out behind it
  const swept = new Set();
  after(GATHER, () => {
    if (!live()) return;
    f = facing(player); side = rightOf(f);
    const q = onRing(90 + 250);
    try { dragon = dim.spawnEntity("bw:water_dragon", q.p); } catch { dragon = null; }
    if (dragon) { try { dragon.setProperty("bw:size", size); } catch { /* an older definition */ } }
    steer(q.p, q.d, COIL);
    sfx(player, "bw.el_roar", 1, 1); sfx(player, "bw.el_geyser", 0.8, 0.8); shake(player, 0.7, 0.4);
    stream(90 + 250 + 30, 90 + 250 + 330, 0.25, GATHER);
    starburst(dim, q.p, 2 + size, th.alt); ring(dim, at(player.location, 0.2), UP, r + 0.6, 0.4, th.main);
  });
  for (let k = 1; k <= TURN; k++) after(GATHER + k, () => {
    if (done) return;
    if (!live()) { dismiss(); return; }
    const deg = 90 + (TURN - k) * STEP, q = onRing(deg); steer(q.p, q.d, COIL);
    const grown = Math.max(0, Math.min(30, (GROW * k / 20 - 1.5) / 0.3)) * COIL;        // how far round the ring its body has swelled out (as its animation grows it)
    if (grown < 300) stream(deg + grown + 20, deg + 340, 0.2, GATHER + k);                          // the rest of the ring is still the rope of water, running into it
    if (k % 2) sprite(dim, "bw:el_drop", q.p);
    for (const e of h.near(player.location, r + 1.2)) {                                 // the turning coils batter whoever stands close
      if (swept.has(e.id)) continue;
      swept.add(e.id); h.deal(e, base * 0.5); sprite(dim, "bw:el_drop", at(e.location, 1));
    }
  });
  // 3. it unwinds as the wielder lunges, and the two charge side by side
  for (let j = 1; j <= UNWIND; j++) after(GATHER + TURN + j, () => {
    if (done) return;
    if (!live()) { dismiss(); return; }
    const u = (1 - Math.cos(Math.PI * j / UNWIND)) / 2;
    if (j === 1) { knock(player, f, 0.5, 0.75); effect(player, "slow_falling", RUN + UNWIND + 10, 0); }      // the wielder leaps up out of the coil
    steer(beside(0.9 * u, r + (off - r) * u, RING_Y + 0.35 * u), F3(), COIL * (1 - u));
    if (j === 2) sfx(player, "bw.el_swish", 0.9, 0.7);
    leap(j + 2);
  });
  // cuts of water thrown off beside the charge: low arcs leaning forward into it, large and small, now nearer and now farther out
  const leap = k => {
    const lat = (k % 4 === 1 ? 0.5 : 1.7) * off, back = 1.5 + (k % 3) * 1.6 + 2 * size, out = k % 4 === 1 ? -0.35 : 0.35, n = { x: side.x * out - f.x * 0.35, y: 0.87, z: side.z * out - f.z * 0.35 }, nl = Math.hypot(n.x, n.y, n.z);      // (each stands aslant: seen from behind, from the side and from above)
    const base = last ?? player.location;
    current(dim, { x: base.x - f.x * back + side.x * (lat - off), y: base.y - 0.5, z: base.z - f.z * back + side.z * (lat - off) }, { x: n.x / nl, y: n.y / nl, z: n.z / nl }, 1.2 + (k % 3) * 0.4 + 0.6 * size, 0.45, k * 70);
  };
  const struck = new Set(), T0 = GATHER + TURN + UNWIND;
  for (let k = 1; k <= RUN; k++) after(T0 + k, () => {
    if (done) return;
    if (!alive(player)) { dismiss(); return; }
    if (!anchor && !live()) anchor = { x: player.location.x, y: player.location.y, z: player.location.z };
    const diving = k > RUN - DIVE;
    if (!anchor && k % 2 === 1) knock(player, f, diving ? 1.15 : 0.95, diving ? -0.45 : 0.08);    // carried along through the air beside it - and at the end, down
    const lead = 1.4 + Math.min(1, k / 10) * 1.2;
    const p = beside(lead, off + Math.sin(k * 0.45) * 0.35, (diving ? 0.6 : 1.0) + Math.sin(k * 0.5) * 0.35);       // it keeps level with the wielder, weaving and riding up and down
    steer(p, F3(), 0, diving ? 24 : -Math.cos(k * 0.5) * 11);
    leap(k);
    if (k % 2) for (const sgn of [-1, 1]) {                                             // and waves thrown up on either side of it
      const back = (1.5 + (k % 4) * 1.4) * size, wide = sgn * (0.7 + 0.6 * size);
      sprite(dim, "bw:el_wave", { x: p.x - f.x * back + side.x * wide, y: p.y - 0.4, z: p.z - f.z * back + side.z * wide }, 1.8 + 1.4 * size, 0.5);
    }
    for (const e of h.near(add(p, F3(), 1.2 * size), 1.5 + 1.3 * size)) {               // what its jaws meet is struck and carried along
      if (struck.has(e.id)) continue;
      struck.add(e.id); h.deal(e, base * (0.8 + 0.6 * power)); effect(e, "slowness", 40, 2);
      sprite(dim, "bw:el_drop", at(e.location, 1.2)); sfx(e, "bw.el_splash", 0.8, 1);
      after(1, () => { if (alive(e)) hurl(e, f, 0.6, 0); });            // carried along the ground, not thrown up
    }
  });
  // 4. the end of the run: it breaks over whatever is ahead
  after(T0 + RUN + 1, () => {
    if (done) return;
    if (!alive(player)) { dismiss(); return; }
    const end = beside(3.0, off, 0.5), T = { x: end.x - side.x * off * 0.5, y: (anchor ?? player.location).y, z: end.z - side.z * off * 0.5 };      // where the two come down
    steer(end, F3(), 0);
    sfx(player, "bw.el_geyser", 1, 0.7); sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.thud", 1, 0.6); sfx(player, "bw.el_roar", 0.7, 1.25); shake(player, 0.9, 0.4);
    starburst(dim, at(T, 1), 6, th.alt);
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(T, 0.12), UP, 2 + i * 1.5, 0.5, i % 2 ? th.alt : th.main));
    sprite(dim, "bw:el_geyser", at(T, 2.4 + 2 * size), 4.8 + 4 * size, 0.95);
    for (let k = 0; k < 5; k++) after(2 + (k % 3), () => {
      const a = k * 1.257 + 0.4, g = { x: T.x + Math.cos(a) * 2.6, y: T.y, z: T.z + Math.sin(a) * 2.6 };
      sprite(dim, "bw:el_geyser", at(g, 2.2), 4.4, 0.75); sprite(dim, "bw:el_wave", at(g, 0.9), 3); sprite(dim, "bw:el_drop", at(g, 3));
    });
    for (const e of h.near(T, 2.6 + 1.6 * size)) {
      h.deal(e, base * (1.0 + 0.6 * power)); effect(e, "slowness", 60, 2);
      const dx = e.location.x - T.x, dz = e.location.z - T.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 0.9, 0.25); });
    }
    for (let j = 1; j <= 4; j++) after(j, () => { if (dragon && !done) steer(beside(3.0 + j * 1.1, off, 0.4), F3(), 0, 10); });     // it runs on a little way, and is gone into spray
    after(5, dismiss);
  });
}


/**
 * Azure Dragon Palace (청룡궁) - the Azure Dragon Spear's art, called by sneaking twice. Four stages, each flowing into the next:
 *  1. the wielder crouches and draws the spear far back; water wells from the blade's point and lightning crackles on
 *     it; then the crescent cut, and a fast dash forward with the water flowing after it in bends.
 *  2. turning, the wielder drives on: water winds round their waist and over their head in a spiral, and at its leading
 *     end the dragon's head forms.
 *  3. spin after spin, still advancing: the dragon follows the spear's path, swinging wide left and right and up and
 *     down; with every turn its body thickens and the spray grows wilder.
 *  4. it rears, opens its jaws wide and shoots forward; with the last cut its head falls on the foe ahead and the water
 *     bursts in a great explosion of spray and lightning.
 */
function azureDragon(player, st, cur, h, th, base) {
  const dim = player.dimension, live = () => alive(player) && st.cur === cur;
  const f = facing(player), side = rightOf(f), F3 = { x: f.x, y: 0, z: f.z };
  const S1 = 20, S2 = 36, S3 = 92, LUNGE = 101, HIT = 109;                 // (ticks: summoned and whipped; to its side; the charge; the leap's peak; the swallow)
  st.busyUntil = Math.max(st.busyUntil, h.t + 118);
  let dragon = null, done = false, prev = null, size = 0.2, rel = [0, 0, 1];
  const P = (lead, lat, y) => { const l = player.location; return { x: l.x + f.x * lead + side.x * lat, y: l.y + y, z: l.z + f.z * lead + side.z * lat }; };
  const at = (lead, lat, y, pitch = 0) => { rel = [lead, lat, y]; steer(P(lead, lat, y), pitch); };
  const toRel = q => { const l = player.location, d = { x: q.x - l.x, z: q.z - l.z }; return [d.x * f.x + d.z * f.z, d.x * side.x + d.z * side.z, q.y - l.y]; };
  const ease = v => v * v * (3 - 2 * v), lerp3 = (a, b, e) => [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e, a[2] + (b[2] - a[2]) * e];
  const path = [];                                                                            // where the wielder has been, tick by tick
  const steer = (p, pitch = 0) => {
    const d = prev ? { x: p.x - prev.x, y: p.y - prev.y, z: p.z - prev.z } : F3, hl = Math.hypot(d.x, d.z) || 1;
    prev = p;
    if (!dragon) return;
    try {
      dragon.teleport(p, { rotation: { x: 0, y: Math.atan2(-d.x / hl, d.z / hl) * 180 / Math.PI } });
      dragon.setProperty("bw:pitch", Math.max(-60, Math.min(60, pitch - Math.atan2(d.y, hl) * 57))); dragon.setProperty("bw:size", size);
    } catch { /* gone */ }
  };
  const prop = (k, v) => { try { dragon?.setProperty(k, v); } catch { /* an older definition */ } };
  const dismiss = () => {
    if (done) return; done = true; streamAway();
    try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ }
    if (prev) for (let j = 0; j < 8; j++) sprite(dim, j % 3 ? "bw:el_drop" : "bw:el_bubble", add(prev, F3, -j * 1.8 * size));
    dragon = null;
  };
  const cutAt = (c, n, r, life, rate, kind) => elementStroke(dim, "azure", c, n, r, life, rate, 0, kind);
  const tilt = (k, a) => { const v = { x: side.x * a, y: 1, z: side.z * a }, l = Math.hypot(v.x, v.y, v.z); return { x: v.x / l, y: v.y / l, z: v.z / l }; };
  // 1. drawn back and low: water wells from the blade's point, lightning crackles on it
  effect(player, "slowness", 10, 3);
  sfx(player, "bw.el_bubble", 0.9, 0.7); sfx(player, "bw.el_zap", 0.6, 0.8);
  for (let k = 1; k <= 10; k++) after(k, () => {
    if (!live()) return;
    const tip = P(-1.6, 0.6, 0.7 + k * 0.03);                                               // (the point of the spear, drawn back behind the hip)
    sprite(dim, k % 3 ? "bw:el_drop" : "bw:el_bubble", tip, 0.8 + k * 0.08, 0.4);
    if (k % 3 === 0) { sprite(dim, "bw:el_static", tip, 1.2, 0.3); sprite(dim, "bw:el_bolt", tip, 0.9 + k * 0.08, 0.2); }
  });
  // the cut: the dragon is born small at the blade's point and whipped across the front with the swing, a short lunge
  const WHIP = 10, SP = k => k < S1 ? 0 : k < S2 ? 0.44 + 0.78 * (k - S1) / (S2 - S1) : 1.22;   // (the knock each tick: building up to a full charge)
  after(WHIP, () => {
    if (!live()) return;
    sfx(player, "bw.el_wave", 1, 0.9); sfx(player, "bw.el_zap", 0.9, 1.1); sfx(player, "bw.el_roar", 0.7, 1.5); shake(player, 0.5, 0.2);
    cutAt(P(0.6, 0, 1.0), tilt(0, -0.25), 4.2, 0.55, 520, "great");
    const p = P(1.3, -1.5, 1.0); rel = [1.3, -1.5, 1.0];
    try { dragon = dim.spawnEntity("bw:azure_dragon", p); } catch { dragon = null; }
    size = 0.15; prop("bw:size", size); prop("bw:sway", 1.5); prop("bw:gape", 0.25); prev = null; steer(p);
  });
  for (let k = WHIP + 1; k < S1; k++) after(k, () => {                                       // whipped across the front: five blocks in six ticks, rising, overshooting - then easing to the side
    if (!live()) return;
    if (k < WHIP + 5) knock(player, f, 0.55, 0.02);                                          // (a one-block lunge with the cut)
    if (k % 2) cutAt(P(-0.3, (k % 4 === 1 ? 1 : -1) * 0.4, 1.0), tilt(k, (k % 4 === 1 ? 1 : -1) * 0.5), 2.6, 0.45, 420, "cut");   // (the water flowing on after the cut)
    const v = (k - WHIP) / (S1 - WHIP), e = 1 - Math.pow(1 - v, 1.6), a = -0.85 + 1.75 * e;       // (along the slash from the left to the right, fast then easing)
    size = 0.15 + 0.2 * v; at(2.0 * Math.cos(a), 2.0 * Math.sin(a), 1.0 + 0.6 * Math.sin(v * Math.PI), -15 * Math.sin(a));
  });
  let r2 = null;
  const trailAt = k => { const b = path[Math.max(0, path.length - 5)] ?? player.location, o = -0.6 * bendAt(k - 4) / 0.3;
    return toRel({ x: b.x + side.x * o, y: b.y + 1.4 + 0.4 * Math.sin((k - 4 - S1) / 30 * Math.PI * 2 + Math.PI / 2), z: b.z + side.z * o }); };
  // 2. it swings round to the wielder's side, growing, as they gather speed
  for (let k = S1; k < S2; k++) after(k, () => {
    if (!alive(player)) { dismiss(); return; }
    const v = (k - S1) / (S2 - S1);
    knock(player, sway(k), SP(k), 0.02); river(k);
    size = 0.35 + 0.45 * v; prop("bw:sway", 1.2); prop("bw:gape", 0.2);
    if (k === S1) r2 = rel.slice();
    path.push({ ...player.location });
    const side2 = lerp3(r2 ?? rel, [0.3 + 0.5 * v, 1.3, 1.2 + 0.3 * v], ease(Math.min(1, v * 1.4)));
    at(...(k >= 32 ? lerp3(side2, trailAt(k), ease((k - 32) / 8)) : side2), 5 * Math.sin(v * 5));          // (from tick 32 it eases on to the trail)
    if (k % 4 === 0) { sfx(player, "bw.el_swish", 0.8, 0.9 + v * 0.2); cutAt(P(0.8, 0.3, 1.0), tilt(k, 0.4 * (k % 8 ? 1 : -1)), 3.0, 0.4, (k % 8 ? 1 : -1) * 900, k % 8 ? "streak" : "mosaic"); }
  });
  // 3. the charge: wielder and dragon race forward together for two seconds, the dragon weaving beside them in one long
  //    smooth swell; it grows on as it goes
  const struck = new Map();
  const bendAt = k => 0.42 * Math.sin((k - S1) / 24 * Math.PI * 2),           // (the charge bends left and right like a river, a bend every 0.6 s)
         sway = k => { const a = bendAt(k), c = Math.cos(a), s2 = Math.sin(a); return { x: f.x * c + side.x * s2, y: 0, z: f.z * c + side.z * s2 }; };
  let trail = null, run = 0;
  // the stream (river-bend dance, 2.5D): a band of water that grows behind the wielder as they run - each tick one more
  // link (bw:azure_river) is laid from where the last one ended to a point winding round the path they have just run,
  // so the band is drawn out along their real path, turning over and over itself; the newest links unfurl, the oldest
  // narrow away; the painting runs on unbroken from link to link
  const links = []; let lastH = null, head = 0, heading = null;
  const river = k => {
    const l = player.location;
    if (!trail) { trail = { x: l.x, y: l.y, z: l.z }; return; }
    const d = { x: l.x - trail.x, z: l.z - trail.z }, len = Math.hypot(d.x, d.z);
    if (len < 0.08) return;
    const u = { x: d.x / len, z: d.z / len }, n = { x: -u.z, z: u.x };
    let turn = heading === null ? 0 : Math.atan2(u.x, u.z) - heading; heading = Math.atan2(u.x, u.z); turn = Math.atan2(Math.sin(turn), Math.cos(turn));
    run += len; trail = { x: l.x, y: l.y, z: l.z };
    const phi = run / 10 * Math.PI * 2, R0 = 0.6 + 0.2 * Math.sin(run * 0.4);                  // (round the path once every ten blocks, about half a block out)
    const H = { x: l.x - u.x * 0.4, y: l.y + 0.55 + 0.25 * Math.sin(phi * 2), z: l.z - u.z * 0.4 };       // (right on the track they ran, seen from above; it only rises and falls a little as it rolls)
    if (lastH) {
      const dx = H.x - lastH.x, dy = H.y - lastH.y, dz = H.z - lastH.z, hl = Math.hypot(dx, dz), sl = Math.hypot(hl, dy);
      if (sl > 0.05) {
        const mid = { x: (H.x + lastH.x) / 2, y: (H.y + lastH.y) / 2, z: (H.z + lastH.z) / 2 };
        let seg = null;
        try {
          seg = dim.spawnEntity("bw:azure_river", mid); seg.teleport(mid, { rotation: { x: 0, y: Math.atan2(-dx, dz) * 180 / Math.PI } });
          seg.setProperty("bw:len", Math.min(8, sl * 1.12)); seg.setProperty("bw:pitch", Math.max(-80, Math.min(80, -Math.atan2(dy, hl) * 180 / Math.PI)));
          seg.setProperty("bw:phase", (phi * 180 / Math.PI) % 360 - 90); seg.setProperty("bw:v", (run / 20) % 1); seg.setProperty("bw:wid", 0.35);
        } catch { seg = null; }
        if (seg) {
          links.push(seg); head++;
          for (let q = 1; q <= 26; q++) after(q, () => {                                    // unfurling, then narrowing away
            try { if (!alive(seg)) return; if (q === 26) { seg.remove(); return; } seg.setProperty("bw:wid", Math.min(1, 0.35 + q * 0.16) * Math.min(1, (26 - q) / 10)); } catch { /* gone */ }
          });
        }
      }
    }
    lastH = H;
    if (Math.abs(turn) > 0.05 && k % 2 === 0) {                                                  // spray off the outside of the bends
      const side_ = turn > 0 ? 1 : -1;
      sprite(dim, k % 4 ? "bw:el_drop" : "bw:el_bubble", { x: H.x + n.x * side_ * 0.9, y: H.y + 0.3, z: H.z + n.z * side_ * 0.9 }, 0.7 + Math.random() * 0.5, 0.4);
    }
    if (k % 3 === 0) elementStroke(dim, "azure", { x: l.x, y: l.y + 0.08, z: l.z }, UP, 1.6, 0.6, 50, k * 41, "flood");     // (splashes on the ground where it runs)
  };
  const streamAway = () => {};
  for (let k = S2; k < S3; k++) after(k, () => {
    if (done) return;
    if (!alive(player)) { dismiss(); return; }
    const v = (k - S2) / (S3 - S2), turn = Math.floor((k - S2) / 8), w = (k - S2) / 20 * Math.PI * 2;
    knock(player, sway(k), SP(k), 0.02); river(k);
    size = 0.8 + 0.05 * Math.min(1, (k - S2) / 44) + 0.15 * ease(Math.max(0, Math.min(1, (k - 80) / 16))); prop("bw:sway", 1.3 + v * 0.7); prop("bw:gape", 0.25);
    path.push({ ...player.location });
    const mix = ease(Math.min(1, (k - 32) / 8));                                                    // (still easing on to the trail until tick 40)
    at(...lerp3([0.8, 1.3, 1.5], trailAt(k), mix), 10 * Math.cos(w + 0.8));
    if (k % 4 === 0) cutAt(P(1.0, 0, 1.0), tilt(k, 0.35 * Math.sin(w)), 3.2 + v, 0.42, (k % 8 ? 1 : -1) * 960, ["cut", "streak", "mosaic"][turn % 3]);
    if (k % 10 === 0) {
      sfx(player, "bw.el_swish", 0.9, 0.85 + v * 0.3); sfx(player, "bw.el_zap", 0.5, 1.2);
      const g = P(6, (turn % 2 ? 1 : -1) * 2, 0);                                              // lightning strikes the way ahead, splashing the ground
      elementStroke(dim, "azure", { x: g.x, y: g.y + 0.1, z: g.z }, UP, 2.4 + v * 2, 0.6, 30, 0, "flood");
    }
    if (prev) for (const e of h.near(prev, 1.6 + size)) {                                    // what its head and the spear meet is struck, once every turn
      if (struck.get(e.id) === turn) continue;
      struck.set(e.id, turn); h.deal(e, base * (0.35 + 0.05 * turn)); effect(e, "slowness", 30, 2);
      sfx(e, "bw.el_splash", 0.7, 1);
    }
  });
  // 4. a short leap: from where the charge left it, rising over nine ticks to about three blocks, three ahead, jaws
  //    opening; a breath at the top; then down on the foe ahead, five and a half blocks on, swallowing it
  let r0 = null;
  for (let k = S3; k < LUNGE; k++) after(k, () => {
    if (done) return;
    if (!alive(player)) { dismiss(); return; }
    if (!r0) r0 = rel.slice();
    const v = Math.min(1, (k - S3) / 7), e = v * v * (3 - 2 * v); prop("bw:gape", 0.3 + 0.6 * e); prop("bw:sway", 1.6); size = 0.95 + 0.1 * e;
    knock(player, f, 0.9, 0.02); river(k);
    at(r0[0] + (3.0 - r0[0]) * e, r0[1] * (1 - e), r0[2] + (2.8 - r0[2]) * Math.sin(e * Math.PI * 0.5), -35 * (1 - v));
    if (k === S3) { sfx(player, "bw.el_roar", 1, 0.85); shake(player, 0.6, 0.3); }
    if (prev) { ring(dim, prev, UP, 2.6 - e * 1.8, 0.3, k % 2 ? th.alt : th.main); sprite(dim, "bw:el_static", prev, 2 + e * 2, 0.25); }
  });
  for (let k = LUNGE; k <= HIT; k++) after(k, () => {
    if (done) return;
    if (!alive(player)) { dismiss(); return; }
    const v = (k - LUNGE) / (HIT - LUNGE); prop("bw:gape", 1);
    if (k < HIT - 2) knock(player, f, 0.7, 0.0);
    river(k);
    at(3.0 + 4.5 * v, 0, 2.8 * (1 - v * v) + 0.2, 45 + 10 * v);                                // the dive: on and down, through the foe
    if (k === LUNGE) { sfx(player, "bw.el_wave", 1, 0.7); cutAt(P(1.2, 0, 1.1), tilt(0, 0.2), 4.6, 0.5, 640, "great"); }
  });
  after(HIT + 1, () => {
    if (done) return;
    streamAway();
    if (!alive(player)) { dismiss(); return; }
    const T = P(5.5, 0, 0), up = (q, y) => ({ x: q.x, y: q.y + y, z: q.z });
    sfx(player, "bw.el_wave", 1, 0.55); sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.el_thunder", 1, 0.9); sfx(player, "bw.thud", 1, 0.55); shake(player, 1.0, 0.6);
    starburst(dim, up(T, 1), 7, th.alt); sprite(dim, "bw:el_greatbolt", up(T, 4), 8, 0.35);
    cutAt(up(T, 1.2), UP, 5.5, 0.6, 700, "great");
    beastShock(dim, "azure", T, 8);
    // the water floods out from where the head struck: a ring of breaking waves racing outward over the ground, wave after
    // wave, sheets of water spreading flat beneath them, spray thrown up off their crests - the shock carried by the water
    const FLOOD = 16, REACH = 11, swept = new Set();
    // the flood itself: a ring of torn white foam racing out over the ground, pale water just inside it - and a second,
    // smaller one after it as the water slops back and out again
    let flood = null;                                                                          // the flood: a model that stands up in the world - a ring of foam on the ground walled round by breaking water
    try { flood = dim.spawnEntity("bw:azure_flood", up(T, 0.02)); } catch { flood = null; }
    const grow = (r, hh) => { try { flood?.setProperty("bw:r", Math.max(0.05, r)); flood?.setProperty("bw:h", Math.max(0, hh)); } catch { /* gone */ } };
    grow(0.6, 0.4);
    after(FLOOD + 5, () => { try { if (alive(flood)) flood.remove(); } catch { /* gone */ } });
    elementStroke(dim, "azure", up(T, 0.08), UP, REACH * 1.12, FLOOD / 20 + 0.1, 25, 0, "flood");
    after(7, () => elementStroke(dim, "azure", up(T, 0.1), UP, REACH * 0.7, 0.75, -30, 90, "flood"));
    for (let k2 = 0; k2 <= FLOOD; k2++) after(k2, () => {
      if (!alive(player)) return;
      const rr = Math.max(0.8, (k2 / FLOOD) ** 0.75 * REACH * 0.92), hgt = 1 - rr / REACH;
      const rise = Math.min(1, k2 / 4), fall = 1 - Math.max(0, (k2 - FLOOD * 0.55) / (FLOOD * 0.45));
      grow(rr + 0.5, 3.2 * rise * fall * (1 - 0.35 * k2 / FLOOD));                              // the walls rear up as it spreads, then crash down
      if (k2 % 3 === 0) for (let q = 0; q < 8; q++) { const a = q * 0.785 + k2, g = { x: T.x + Math.cos(a) * rr, y: T.y, z: T.z + Math.sin(a) * rr }; sprite(dim, k2 % 2 ? "bw:el_drop" : "bw:el_bubble", up(g, 1 + 2 * hgt), 1 + hgt, 0.5); }
      // the Azure Dragon's own touch: lightning runs round the front of the flood as it spreads, and the ground it has
      // passed over flickers with static, like scales of light on the water
      if (k2 % 2 === 0) for (let q = 0; q < 4; q++) {
        const a = k2 * 0.9 + q * 1.571, g = { x: T.x + Math.cos(a) * rr, y: T.y, z: T.z + Math.sin(a) * rr };
        sprite(dim, "bw:el_bolt", up(g, 0.7), 1.6 + hgt, 0.15);
      }
      if (k2 % 3 === 1) for (let q = 0; q < 5; q++) { const a = Math.random() * 6.283, d = Math.random() * rr; sprite(dim, "bw:el_static", { x: T.x + Math.cos(a) * d, y: T.y + 0.2, z: T.z + Math.sin(a) * d }, 0.8, 0.25); }
      if (k2 % 4 === 0) { sfx(player, "bw.el_wave", 0.8, 0.7 + k2 * 0.02); sfx(player, "bw.el_zap", 0.4, 1.3); shake(player, 0.5 * (1 - k2 / FLOOD) + 0.1, 0.15); }
      // what the flood reaches is swept outward
      const rr0 = k2 / FLOOD * REACH;
      for (const e of h.near(T, rr0 + 1)) {
        const dx = e.location.x - T.x, dz = e.location.z - T.z, l = Math.hypot(dx, dz);
        if (l < rr0 - 1.5 || l < 4.5 || swept.has(e.id)) continue;
        swept.add(e.id); h.deal(e, base * 0.6); effect(e, "slowness", 40, 1);
        if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 0.8, 0.25);
      }
    });
    for (let k2 = 0; k2 < 10; k2++) after(6 + k2 * 3, () => {                                  // spray raining down after it
      for (let j = 0; j < 6; j++) { const a = Math.random() * 6.283, rr = Math.random() * 8; sprite(dim, j % 3 ? "bw:el_drop" : "bw:el_bubble", { x: T.x + Math.cos(a) * rr, y: T.y + 1.5 + Math.random() * 2.5, z: T.z + Math.sin(a) * rr }, 0.8 + Math.random() * 0.6, 0.6); }
      if (k2 % 3 === 0) sprite(dim, "bw:el_static", up(T, 1.5), 3, 0.3);
    });
    for (const e of h.near(T, 4.5)) {
      h.deal(e, base * 1.6); effect(e, "slowness", 60, 2);
      const dx = e.location.x - T.x, dz = e.location.z - T.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 0.95, 0.3); });
    }
    after(3, dismiss);
  });
}

/**
 * Called when an elemental weapon's art starts: that element's own spectacle, on top of the move.
 * Every art has three beats: the element gathers round the wielder while the move winds up, the climax as its
 * last blow lands, and something that lingers or follows afterwards.
 */
export function elementSkill(player, st, cur, h) {
  const el = cur.w.el, th = ELEMENTS[el].palette[3], dim = player.dimension, base = cur.w.dmg;
  if (cur.move.jujak) { vermilion(player, h, base, name => action(player, st, name, now())); return; }   // (the Ember Dagger's sneak-twice art: ten seconds of jump-blinks, jujak.js)
  if (cur.move.coil) { sfx(player, "bw.el_wave", 0.9, 0.8); sfx(player, "bw.el_swish", 1, 0.7); (CFG.COIL_STAGED ? azureCoil : azureFlow)(player, st, cur, h, base); return; }   // (the Azure Spear's art modifier + attack: water that goes where they go, flow.js)
  const live = () => alive(player) && st.cur === cur;
  const climax = { tide: 6, azure: 6, ember: 16, storm: 15, frost: 22 }[el];          // (the tide's dragon takes shape as its currents have gathered)
  const mote = { azure: "bw:el_static", tide: "bw:el_bubble", ember: "bw:el_ash", storm: "bw:el_static", frost: "bw:el_snow" }[el];
  sfx(player, { azure: "bw.el_zap", tide: "bw.el_bubble", ember: "bw.el_burning", storm: "bw.el_zap", frost: "bw.el_chill" }[el], 0.8, 0.9);
  // 1. gathering: the element rises round the wielder, closer and thicker as the climax nears
  for (let k = 0; k * 3 < climax; k++) after(k * 3, () => {
    if (!live()) return;
    const l = player.location, a = k * 2.1, r = 1.8 - k * 0.18;
    sprite(dim, mote, { x: l.x + Math.cos(a) * r, y: l.y + 0.5 + k * 0.25, z: l.z + Math.sin(a) * r });
    sprite(dim, mote, { x: l.x - Math.cos(a) * r, y: l.y + 0.9 + k * 0.2, z: l.z - Math.sin(a) * r });
    ring(dim, at(l, 0.12), UP, 2.4 - k * 0.3, 0.25, k % 2 ? th.alt : th.main);
  });

  if (el === "tide") waterDragon(player, st, cur, h, th, base);
  else if (el === "azure") azureDragon(player, st, cur, h, th, base);
  else if (el === "ember") after(climax, () => {   // the last stab bursts into flame all around
    if (!live()) return;
    const l = at(player.location);
    sfx(player, "bw.el_fireblast", 1, 1); sfx(player, "bw.el_flame", 0.8, 0.8); shake(player, 0.7, 0.3);
    starburst(dim, at(l, 1), 5, th.main); beastShock(dim, "ember", l, 5, null, player);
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
export function elementArc(dim, el, centre, S, T, radius, sweep, big, floorY = centre.y - 1.2, chain = 0) {
  if (el === "ember") emberDebris(dim, centre, S, T, radius, sweep, big, floorY, chain);
  let dry = false;
  if (el === "azure") { azureDebris(dim, centre, S, T, radius, sweep, big, floorY); el = "tide"; dry = true; }      // (its white water is the debris: no blue drops of the Tide Spear's)      // (its spray flies on its own; its lightning crackles on the cut separately)
  const th = ELEMENTS[el].palette[1], turn = Math.min(sweep, 360) * Math.PI / 180, n = Math.max(5, Math.round(turn * radius * (el === "ember" ? 2.0 : 1.1)));      // fire stands closer together
  const pt = (a, r = radius) => ({ x: centre.x + (S.x * Math.cos(a) + T.x * Math.sin(a)) * r, y: centre.y + (S.y * Math.cos(a) + T.y * Math.sin(a)) * r, z: centre.z + (S.z * Math.cos(a) + T.z * Math.sin(a)) * r });
  const tan = a => ({ x: -S.x * Math.sin(a) + T.x * Math.cos(a), y: -S.y * Math.sin(a) + T.y * Math.cos(a), z: -S.z * Math.sin(a) + T.z * Math.cos(a) });
  const size = big ? 1.3 : 1;
  for (let k = 0; k <= n; k++) {
    const a = turn * k / n, p = pt(a, radius * 0.95);
    after(Math.floor(k * 3 / (n + 1)), () => {                // laid down as the blade passes, not all at once
      if (el === "tide") {
        if (k % 2 === 0 && !dry) sprite(dim, "bw:el_drop", p);
        streak(dim, p, tan(a), 1.3, k % 2 ? th.alt : [1, 1, 1]);
        if (k === n && !dry) sprite(dim, "bw:el_bubble", p);
      } else if (el === "ember") {
        // the old Ember Dagger's fire, at full strength, just behind the picture's reveal: a row of flames standing along the
        // whole cut, tongues streaming off its edge, the old flame varied in shape among them, and flares again and again
        const lag = Math.max(0, Math.round(k / n * Math.round(((sweep > 300 ? 6 : 3) / 20 + 0.2) * 17.5)) - Math.floor(k * 3 / (n + 1))) + 1;   // once the picture has got there
        after(lag, () => sprite(dim, "bw:el_flame", { x: p.x, y: p.y + 0.25, z: p.z }, (0.9 + (k % 3) * 0.25) * size, 0.3 + (k % 2) * 0.15));
        if (k % 2 === 0) after(lag, () => lick(dim, pt(a, radius * 1.02), tan(a), (1.7 + (k % 3) * 0.4) * size, 0.32));                  // tongues of fire streaming off the edge, the way it travels
        if (k % 2 === 1 && Math.random() < 0.8) after(lag + Math.floor(Math.random() * 2), () => { const f = pt(a + (Math.random() - 0.5) * turn / n, radius * (0.9 + Math.random() * 0.14)); sprite(dim, ["bw:el_flamev0", "bw:el_flamev1", "bw:el_flamev2", "bw:el_flamev3"][Math.floor(Math.random() * 4)], { x: f.x, y: f.y + 0.15, z: f.z }, (0.7 + Math.random() * 0.4) * size, 0.35 + Math.random() * 0.2); });   // the old flame, varied in shape, among them
        if (k % 6 === 3) after(lag, () => sprite(dim, "bw:el_ash", p));
        // and the cut goes on burning: for most of a second flames flare up again along it, smaller each time, then only sparks
        for (const [wait, tall] of [[5, 0.8], [9, 0.6], [13, 0.4]]) if ((k + wait) % 3 === 0) after(wait + lag, () => {
          const q = pt(a + (Math.random() - 0.5) * 0.2, radius * (0.9 + Math.random() * 0.12));
          sprite(dim, "bw:el_flame", { x: q.x, y: q.y + 0.2, z: q.z }, tall * size * (0.8 + Math.random() * 0.5), 0.4);
          if (wait === 13 && k % 2) embers(dim, q, th.main);
        });
        if (k === n) after(lag + 6, () => sprite(dim, "bw:el_ash", pt(turn * 0.5, radius * 0.9)));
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
 * The Azure Dragon's spray, apart from its painted cut: bursts of water (bw:azure_spray) thrown off the arc as the blade
 * passes - outward from the cut and up, a little the way it travels - each flying and falling on its own; and a second,
 * smaller round a few ticks later as the water the cut threw comes down again. `S`, `T` as for elementArc.
 */
export function azureSpray(dim, centre, S, T, radius, sweep, big) {
  const turn = Math.min(sweep, 360) * Math.PI / 180, n = Math.max(4, Math.round(turn * radius * 0.9)), k_ = big ? 1.3 : 1;
  const burst = (a, r, size, speed, life) => {
    const c = Math.cos(a), s = Math.sin(a);
    const p = { x: centre.x + (S.x * c + T.x * s) * r, y: centre.y + (S.y * c + T.y * s) * r, z: centre.z + (S.z * c + T.z * s) * r };
    const out = { x: S.x * c + T.x * s, y: S.y * c + T.y * s, z: S.z * c + T.z * s }, tan = { x: -S.x * s + T.x * c, y: -S.y * s + T.y * c, z: -S.z * s + T.z * c };
    const d = { x: out.x * 0.75 + tan.x * 0.45 + (Math.random() - 0.5) * 0.4, y: out.y * 0.75 + tan.y * 0.45 + 0.55 + Math.random() * 0.3, z: out.z * 0.75 + tan.z * 0.45 + (Math.random() - 0.5) * 0.4 };
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    try {
      const v = new MolangVariableMap();
      v.setFloat("variable.dx", d.x / l); v.setFloat("variable.dy", d.y / l); v.setFloat("variable.dz", d.z / l);
      v.setFloat("variable.speed", speed); v.setFloat("variable.size", size); v.setFloat("variable.life", life);
      dim.spawnParticle("bw:azure_spray", p, v);
    } catch { /* particle unavailable */ }
  };
  for (let k = 0; k <= n; k++) {
    const a = turn * k / n;
    after(Math.floor(k * 3 / (n + 1)), () => burst(a + (Math.random() - 0.5) * 0.15, radius * (1.0 + Math.random() * 0.15), (0.7 + Math.random() * 0.5) * k_, 3 + Math.random() * 3, 0.55 + Math.random() * 0.3));
    if (k % 2 === 0) after(4 + Math.floor(Math.random() * 4), () => burst(a, radius * (0.85 + Math.random() * 0.3), (0.45 + Math.random() * 0.3) * k_, 1.5 + Math.random() * 2, 0.5 + Math.random() * 0.25));
  }
}

/**
 * The white water the Azure Dragon's cut throws off, apart from its painted picture: pieces of different shapes
 * (waterstyle.DEBRIS: crown, fan, chunk, beads, mist, lace), each put where that kind of water would come off the cut
 * and when, as the blade passes along the arc in its three ticks:
 *  - at the leading edge, as it passes each point: a fan of spray torn forward and out, and now and then a string of beads;
 *  - off the wave's outer edge, a little behind: clumps of foam peeling away and tumbling;
 *  - on the inner side, after it: fine mist left hanging;
 *  - wherever the cut runs along the ground: a crown of white thrown up there, and foam lace left lying;
 *  - where the cut ends: the water it carried flung on ahead - fans, beads, a clump, a breaking wave;
 *  - and a few ticks later, under the parts of the cut that were in the air: that water landing, small crowns and lace.
 */
export function azureDebris(dim, centre, S, T, radius, sweep, big, floorY) {
  const turn = Math.min(sweep, 360) * Math.PI / 180, k_ = big ? 1.25 : 1, rnd = (a, b) => a + Math.random() * (b - a);
  const span = Math.round(((sweep > 300 ? 6 : 3) / 20 + 0.2) * 1.25 * 20 * 0.7);          // the ticks the picture takes to sweep the arc (elementStroke's life, to its peak)
  const tickAt = a => Math.min(span, Math.round(span * a / turn));                           // when the blade's edge reaches angle `a`: nothing comes off before it
  const V = { crown: 3, fan: 3, chunk: 3, beads: 3, mist: 2, lace: 2, drop: 6, puff: 6, scatter: 4, dissolve: 3 };
  const THIN = big ? { drop: 0.2, scatter: 0.15, puff: 0.1 } : { drop: 0.35, scatter: 0.3, puff: 0.25, chunk: 0.3, fan: 0.25 };   // (the skill's spray, at a basic cut's budget)
  const at = (a, r) => ({ x: centre.x + (S.x * Math.cos(a) + T.x * Math.sin(a)) * r, y: centre.y + (S.y * Math.cos(a) + T.y * Math.sin(a)) * r, z: centre.z + (S.z * Math.cos(a) + T.z * Math.sin(a)) * r });
  const dirs = a => { const c = Math.cos(a), s = Math.sin(a); return [{ x: S.x * c + T.x * s, y: S.y * c + T.y * s, z: S.z * c + T.z * s }, { x: -S.x * s + T.x * c, y: -S.y * s + T.y * c, z: -S.z * s + T.z * c }]; };
  const mix = (o, t, wo, wt, up = 0, j = 0.3) => ({ x: o.x * wo + t.x * wt + (Math.random() - 0.5) * j, y: o.y * wo + t.y * wt + up + (Math.random() - 0.5) * j, z: o.z * wo + t.z * wt + (Math.random() - 0.5) * j });
  const piece = (kind, p, d, size, speed, life) => {
    if (Math.random() < (THIN[kind] ?? 0)) return;
    if (p.y < floorY + 0.8 && d.y < 0.05) d = { x: d.x, y: 0.05, z: d.z };          // (nothing is thrown down into the floor)
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    try {
      const v = new MolangVariableMap();
      v.setFloat("variable.dx", d.x / l); v.setFloat("variable.dy", d.y / l); v.setFloat("variable.dz", d.z / l);
      v.setFloat("variable.speed", speed); v.setFloat("variable.size", size * k_); v.setFloat("variable.life", life);
      dim.spawnParticle(`bw:azure_${kind}${Math.floor(Math.random() * V[kind])}`, p, v);
    } catch { /* particle unavailable */ }
  };
  // The water breaks off in clusters - at the two tips and at one or two places along the way - and only thinly between.
  const knots = [turn, turn * rnd(0.04, 0.14), turn * rnd(0.35, 0.65)]; if (turn > 4) knots.push(turn * rnd(0.7, 0.85));
  const heat = a => 0.12 + Math.max(...knots.map(q => Math.exp(-(((a - q) / (turn * 0.07)) ** 2))));
  const strike = (a, p, d, main) => {                        // the water striking the floor: one big crown leaning the way the cut goes, spray skidding off both sides
    piece("crown", { x: p.x + d.x * 0.2, y: floorY + (main ? 2.6 : 0.9) * k_ * 0.4, z: p.z + d.z * 0.2 }, { x: 0, y: 1, z: 0 }, main ? rnd(1.5, 1.9) : rnd(0.75, 1.0), 0, main ? 0.6 : 0.4);
    for (let j = 0, m = main ? 4 : 2; j < m; j++) piece("drop", { x: p.x, y: floorY + 0.3, z: p.z }, mix(d, { x: 0, y: 1, z: 0 }, rnd(0.2, 0.7), 1, 0, 1.0), rnd(0.2, 0.36), rnd(2.5, 5.5), rnd(0.45, 0.7));   // beads thrown up off the splash
    if (!main) return;
    piece("puff", { x: p.x, y: floorY + 0.35, z: p.z }, { x: d.x * 0.3, y: 0.6, z: d.z * 0.3 }, rnd(0.7, 1.0), rnd(0.6, 1.4), rnd(0.6, 0.85));   // and the spray hanging over it
    for (const sd of [-1, 1]) piece("fan", { x: p.x, y: floorY + 0.2, z: p.z }, { x: d.x * 0.6 + sd * d.z * 0.9, y: 0.06, z: d.z * 0.6 - sd * d.x * 0.9 }, rnd(0.9, 1.2), rnd(4, 6), 0.35);   // skidding along the floor
    after(1, () => piece("lace", { x: p.x + d.x * 0.4, y: floorY + 0.04, z: p.z + d.z * 0.4 }, { x: 1, y: 0, z: 0 }, rnd(1.0, 1.4), 0, 0.9));
  };
  const steps = Math.max(10, Math.round(turn * radius * 2.2)); let lastHit = -9, chunks = 0;
  for (let k = 0; k <= steps; k++) {
    const a = Math.min(turn, Math.max(0, turn * (k + (Math.random() - 0.5) * 0.8) / steps)), h = heat(a), [out, tan] = dirs(a), p = at(a, radius * 0.75), tk = tickAt(a);
    after(Math.max(0, tk - (at(a, radius * 0.9).y < floorY + 0.3 ? 2 : 0)), () => {
      if (Math.random() < 0.26 * h) piece("fan", at(a, radius * rnd(0.86, 0.98)), mix(tan, out, 0.85, 0.45, 0.12), rnd(0.7, 1.1), rnd(3, 5.5), rnd(0.3, 0.45));   // torn off the leading edge as it passes
      if (Math.random() < 0.12 * h) piece("beads", at(a, radius * rnd(0.88, 0.98)), mix(tan, out, 1, rnd(0.35, 0.7), 0.05, 0.1), rnd(0.8, 1.2), rnd(5, 7), rnd(0.22, 0.27));   // a string flung along the cut, a little out
      const roll = Math.random();                          // the leading edge breaking as it goes, as the coil's crest does: spray, drops, a little haze
      if (roll < 0.16 * h) piece("scatter", at(a, radius * rnd(0.9, 1.02)), mix(tan, out, 0.6, 0.6, 0.15, 0.4), rnd(0.7, 1.05), rnd(1.5, 3), rnd(0.4, 0.55));
      else if (roll < 0.5 * h) piece("drop", at(a, radius * rnd(0.88, 1.02)), mix(tan, out, rnd(0.6, 1), rnd(0.3, 0.9), 0.2, 0.5), rnd(0.2, 0.36), rnd(3.5, 7), rnd(0.45, 0.7));
      else if (roll < 0.58 * h) piece("puff", at(a, radius * rnd(0.85, 0.98)), mix(out, tan, 0.5, 0.2, 0.35, 0.5), rnd(0.55, 0.95), rnd(0.4, 1.0), rnd(0.55, 0.8));
      const g = at(a, radius * 0.9);
      if (g.y < floorY + 0.3 && k - lastHit >= 4) { lastHit = k; strike(a, { x: g.x, z: g.z }, tan, true); }   // the ribbon running into the floor
    });
    if (Math.random() < 0.3 * h && chunks < 6) { chunks++; after(tk + 1, () => piece("chunk", at(a - 0.06, radius * rnd(0.85, 1.0)), mix(out, tan, 1, 0.3, 0.3), rnd(0.35, 0.55), rnd(1.6, 3), rnd(0.5, 0.7))); }   // foam peeling off its outer edge, just behind the blade
    if (Math.random() < 0.28 * h) after(tk + 1 + Math.floor(Math.random() * 2), () => piece("mist", at(a - 0.1, radius * rnd(0.5, 0.7)), mix(out, tan, -0.3, -0.3, 0.1, 0.5), rnd(0.8, 1.3), rnd(0.3, 0.8), rnd(0.6, 0.85)));   // hanging behind it
    if (k % 3 === 1 && Math.random() < 0.45) after(tk + 4 + Math.floor(Math.random() * 2), () => {   // the ribbon's body, once the edge has gone on, coming apart and raining out of the air
      piece("dissolve", at(a - 0.05, radius * rnd(0.82, 0.88)), mix(dirs(a - 0.05)[1], { x: 0, y: -1, z: 0 }, 1, 0.06, 0, 0.04), rnd(0.6, 0.85), rnd(0.2, 0.5), rnd(0.32, 0.42));   // (lying along the ribbon's own line, its width)
      for (let j = 0, m = 1 + Math.floor(Math.random() * 2); j < m; j++) piece("drop", at(a, radius * rnd(0.72, 0.9)), mix(tan, { x: 0, y: -1, z: 0 }, 0.2, 1, 0, 0.35), rnd(0.18, 0.3), rnd(0.6, 2), rnd(0.7, 1.0));
    });
    const q = at(a, radius * rnd(0.72, 0.92));
    if (q.y >= floorY + 0.45 && Math.random() < 0.2 * h) {    // what it carried through the air comes down under it, a little later
      const fall = Math.sqrt(2 * (q.y - floorY) / 9) * 20;
      after(Math.min(12, tk + 3 + Math.round(fall * 0.45 + Math.random() * 2)), () => strike(a, { x: q.x, z: q.z }, tan, false));
    }
  }
  for (const q of knots) if (q < turn && at(q, radius * 0.9).y >= floorY + 0.3) after(tickAt(q) + 1, () => {      // (the end has its own, below)        // at the tips and knots, the water bursts apart: a handful of shards as wide as the ribbon, and a fan
    const [o, t] = dirs(q);
    for (let j = 0, m = 2 + Math.floor(Math.random() * 2); j < m; j++) piece("chunk", at(q + rnd(-0.12, 0.05), radius * rnd(0.82, 1.02)), mix(o, t, 1, rnd(-0.2, 0.7), 0.25, 0.5), rnd(0.4, 0.6), rnd(1.5, 3.5), rnd(0.45, 0.65));
    piece("fan", at(q, radius * 0.95), mix(t, o, 0.8, 0.6, 0.1), rnd(1.0, 1.3), rnd(4, 6), 0.4);
    piece("scatter", at(q, radius), mix(o, t, 0.8, 0.5, 0.3, 0.3), rnd(0.8, 1.1), rnd(1.5, 3), rnd(0.42, 0.55));   // breaking like the crest: a burst of spray and its drops
    for (let j = 0; j < 3; j++) piece("drop", at(q, radius * rnd(0.9, 1.02)), mix(o, t, 1, rnd(-0.3, 0.8), 0.35, 0.9), rnd(0.2, 0.38), rnd(3, 6.5), rnd(0.5, 0.75));
    piece("puff", at(q, radius * 0.95), mix(o, t, 0.5, 0, 0.4, 0.4), rnd(0.6, 0.85), rnd(0.5, 1.2), rnd(0.6, 0.85));
  });
  const [oE, tE] = dirs(turn), e = at(turn, radius * 0.8);  // where it ends: the water it carried, flung on ahead
  after(span, () => {
    for (const w of [-0.3, 0.5]) piece("fan", e, mix(tE, oE, 1, w, 0.15), rnd(1.0, 1.3), rnd(4, 6), rnd(0.4, 0.5));
    piece("beads", e, mix(tE, oE, 1, 0.45, 0.05, 0.1), 1.2, 7, 0.26);
    piece("chunk", e, mix(tE, oE, 0.7, 0.6, 0.3), 0.5, 3, 0.6);
    piece("scatter", e, mix(tE, oE, 0.8, 0.4, 0.2, 0.3), 1.0, 2.5, 0.5);
    for (let j = 0; j < 4; j++) piece("drop", e, mix(tE, oE, 1, rnd(-0.6, 0.9), 0.3, 1.0), rnd(0.2, 0.4), rnd(3, 7), rnd(0.5, 0.8));
    piece("mist", e, mix(tE, oE, 0.4, 0, 0.1), 1.4, 1, 0.8);
    if (e.y < floorY + 0.3) strike(turn, e, tE, true);
  });
}

/**
 * The Vermilion Bird's embers, apart from its painted cut: pieces of fire of different shapes (firebits.EMBERS: spark,
 * ember, cinder, afterflame, flare, curl, smoke), each put where that kind would come off the cut and when, as the blade
 * passes along the arc:
 *  - at the leading edge as it passes: sparks shot on ahead, embers thrown out and up, tongues of flame torn off and
 *    curling away behind;
 *  - behind it: cinders drifting up off the inner side, and a wisp of smoke or two;
 *  - wherever it runs along the ground: fire left burning there, and a flare as it catches;
 *  - in clusters at the tips and one or two places along the way: a flare, tongues and sparks bursting out together;
 *  - where it ends: a flare, sparks and tongues flung on ahead;
 *  - and a few ticks later, under the parts that were in the air: embers landing and catching as small fires.
 * `chain` is how far into a run of cuts this one is: each cut in a row burns hotter (more of everything, bigger, faster,
 * longer), and from the second on the fire the last cut left flares up again where this one begins.
 */
export function emberDebris(dim, centre, S, T, radius, sweep, big, floorY, chain = 0) {
  const turn = Math.min(sweep, 360) * Math.PI / 180, g = 1 + 0.12 * Math.min(chain, 3), k_ = (big ? 1.25 : 1) * (1 + 0.06 * Math.min(chain, 3)), rnd = (a, b) => a + Math.random() * (b - a);
  const span = Math.round(((sweep > 300 ? 6 : 3) / 20 + 0.2) * 1.25 * 20 * 0.7), tickAt = a => Math.min(span, Math.round(span * a / turn));
  const V = { spark: 3, ember: 3, cinder: 2, afterflame: 3, flare: 2, curl: 3, smoke: 2 };
  const at = (a, r) => ({ x: centre.x + (S.x * Math.cos(a) + T.x * Math.sin(a)) * r, y: centre.y + (S.y * Math.cos(a) + T.y * Math.sin(a)) * r, z: centre.z + (S.z * Math.cos(a) + T.z * Math.sin(a)) * r });
  const dirs = a => { const c = Math.cos(a), s = Math.sin(a); return [{ x: S.x * c + T.x * s, y: S.y * c + T.y * s, z: S.z * c + T.z * s }, { x: -S.x * s + T.x * c, y: -S.y * s + T.y * c, z: -S.z * s + T.z * c }]; };
  const mix = (o, t, wo, wt, up = 0, j = 0.3) => ({ x: o.x * wo + t.x * wt + (Math.random() - 0.5) * j, y: o.y * wo + t.y * wt + up + (Math.random() - 0.5) * j, z: o.z * wo + t.z * wt + (Math.random() - 0.5) * j });
  const piece = (kind, p, d, size, speed, life) => {
    if (p.y < floorY + 0.6 && d.y < 0.05) d = { x: d.x, y: 0.05, z: d.z };
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    try {
      const v = new MolangVariableMap();
      v.setFloat("variable.dx", d.x / l); v.setFloat("variable.dy", d.y / l); v.setFloat("variable.dz", d.z / l);
      v.setFloat("variable.speed", speed * (1 + 0.12 * Math.min(chain, 3))); v.setFloat("variable.size", size * k_); v.setFloat("variable.life", life * (1 + 0.1 * Math.min(chain, 3)));
      dim.spawnParticle(`bw:vermilion_${kind}${Math.floor(Math.random() * V[kind])}`, p, v);
    } catch { /* particle unavailable */ }
  };
  const burning = (x, z, size, life) => {                     // fire left burning on the ground (the picture's foot is low in it), a flare as it catches
    piece("afterflame", { x, y: floorY + size * k_ * 0.5, z }, { x: 0, y: 1, z: 0 }, size, 0, life);
    if (Math.random() < 0.5) piece("flare", { x, y: floorY + 0.3, z }, { x: 0, y: 1, z: 0 }, size * 0.8, 0.3, 0.3);
    if (Math.random() < 0.35) after(Math.round(life * 12), () => piece("smoke", { x, y: floorY + 0.5, z }, { x: 0, y: 1, z: 0 }, rnd(0.8, 1.2), 0.6, rnd(0.8, 1.1)));
  };
  const knots = [turn, turn * rnd(0.05, 0.15), turn * rnd(0.35, 0.65)]; if (turn > 4) knots.push(turn * rnd(0.7, 0.85));
  const heat = a => 0.15 + Math.max(...knots.map(q => Math.exp(-(((a - q) / (turn * 0.07)) ** 2))));
  const steps = Math.max(10, Math.round(turn * radius * 2.2)); let lastFire = -9;
  for (let k = 0; k <= steps; k++) {
    const a = Math.min(turn, Math.max(0, turn * (k + (Math.random() - 0.5) * 0.8) / steps)), h = heat(a) * g, [out, tan] = dirs(a), tk = tickAt(a);
    after(tk, () => {
      if (Math.random() < 0.5 * h) piece("spark", at(a, radius * rnd(0.9, 1.05)), mix(tan, out, 1, 0.45, 0.2), rnd(0.45, 0.75), rnd(6, 9), rnd(0.22, 0.32));    // shot on ahead
      if (Math.random() < 0.4 * h) piece("ember", at(a, radius * rnd(0.85, 1.0)), mix(out, tan, 0.8, 0.4, 0.6, 0.5), rnd(0.3, 0.5), rnd(2, 4.5), rnd(0.9, 1.4));   // thrown out and up, drifting long after
      if (Math.random() < 0.16 * h + (a < turn * 0.5 ? 0.06 * Math.min(chain, 3) : 0)) piece("curl", at(a, radius * rnd(0.88, 1.0)), mix(out, tan, 1, -0.45, 0.25), rnd(0.7, 1.0), rnd(2, 3.2), rnd(0.32, 0.42) * (1 + 0.15 * Math.min(chain, 3)));   // torn off, curling back (in a run: more, longer, along the back half)
      const gp = at(a, radius * 0.9);
      if (gp.y < floorY + 0.3 && k - lastFire >= 3) { lastFire = k; burning(gp.x, gp.z, rnd(0.9, 1.3), rnd(0.9, 1.4)); }
    });
    if (Math.random() < 0.25 * h) after(tk + 1 + Math.floor(Math.random() * 2), () => piece("cinder", at(a - 0.08, radius * rnd(0.6, 0.8)), mix(out, tan, -0.2, -0.2, 0.8, 0.4), rnd(0.42, 0.62), rnd(0.3, 0.7), rnd(1.0, 1.5)));
    if (a > turn * 0.2 && Math.random() < 0.06 * h) after(tk + 3, () => piece("smoke", (q_ => ({ x: q_.x, y: q_.y + 0.5, z: q_.z }))(at(a - 0.1, radius * 0.8)), { x: 0, y: 1, z: 0 }, rnd(0.7, 1.0), 0.8, rnd(0.8, 1.1)));
    const q = at(a, radius * rnd(0.75, 0.95));
    if (q.y >= floorY + 0.3 && Math.random() < 0.12 * h) {     // embers it threw come down and catch
      const fall = Math.sqrt(2 * (q.y - floorY) / 9) * 20;
      after(Math.min(14, tk + 3 + Math.round(fall * 0.5 + Math.random() * 3)), () => burning(q.x, q.z, rnd(0.6, 0.9), rnd(0.6, 1.0)));
    }
  }
  for (const q of knots) if (q < turn) after(tickAt(q) + 1, () => {      // (the end has its own, below)        // at the tips and knots, the fire bursts: a flare, tongues and sparks together
    const [o, t] = dirs(q), p = at(q, radius * 0.95);
    piece("flare", p, mix(o, t, 0.3, 0, 0.2), rnd(0.8, 1.05), 0.5, 0.35);
    piece("curl", p, mix(o, t, 1, rnd(-0.6, 0.3), 0.3, 0.4), rnd(0.75, 1.0), rnd(2.5, 4), 0.4);
    for (let j = 0; j < (chain > 0 ? 2 : 1); j++) piece("spark", p, mix(t, o, 1, rnd(0.1, 0.4), 0.25, 0.25), 0.6, rnd(4.5, 6.5), 0.3);
  });
  const [oE, tE] = dirs(turn), e = at(turn, radius * 0.9);   // where it ends: the fire carries on the way the blade went - a narrow fan forward, not a burst
  after(span, () => {
    piece("flare", e, mix(tE, oE, 1, 0.1, 0.3, 0.1), 0.95, 0.8, 0.36);
    piece("curl", e, mix(tE, oE, 1, rnd(-0.15, 0.25), 0.25, 0.2), 1.0, 3.2, 0.42 * (1 + 0.15 * Math.min(chain, 3)));
    piece("spark", e, mix(tE, oE, 1, rnd(-0.1, 0.3), 0.2, 0.2), 0.7, rnd(5, 7), 0.3);
    for (let j = 0; j < (chain > 0 ? 2 : 1); j++) piece("ember", e, mix(tE, oE, 1, rnd(0, 0.35), 0.5, 0.3), rnd(0.3, 0.45), rnd(2, 3.5), rnd(0.7, 1.0));
  });
  if (chain > 0) after(0, () => {                            // the fire the last cut left flares up where this one begins
    const [o0, t0] = dirs(0), p0 = at(0, radius * 0.9);
    piece("flare", p0, { x: 0, y: 1, z: 0 }, 1.0 + 0.1 * Math.min(chain, 3), 0.4, 0.4);
    for (let j = 0; j < 1 + Math.min(chain, 2); j++) piece("curl", p0, mix(t0, o0, 0.6, 0.7, 0.5, 0.6), rnd(0.75, 1.0), rnd(3, 4.5), 0.42);
  });
}

/**
 * White waves breaking, apart from the painted cut (bw:azure_breaker, and _l breaking the other way): a lot of them,
 * thrown every way from the arc as the blade passes - out from the cut, up off it, to both sides of its plane, and
 * ahead along it - then a ring of them low around the swing as the water lands, and a big one off each end.
 */
export function azureBreakers(dim, centre, S, T, radius, sweep, big) {
  const turn = Math.min(sweep, 360) * Math.PI / 180, n = Math.max(5, Math.round(turn * radius * 1.1)), k_ = big ? 1.35 : 1;
  const N = { x: S.y * T.z - S.z * T.y, y: S.z * T.x - S.x * T.z, z: S.x * T.y - S.y * T.x };
  const at = (a, r) => ({ x: centre.x + (S.x * Math.cos(a) + T.x * Math.sin(a)) * r, y: centre.y + (S.y * Math.cos(a) + T.y * Math.sin(a)) * r, z: centre.z + (S.z * Math.cos(a) + T.z * Math.sin(a)) * r });
  const one = (p, d, size, speed, life) => {
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    try {
      const v = new MolangVariableMap();
      v.setFloat("variable.dx", d.x / l); v.setFloat("variable.dy", d.y / l); v.setFloat("variable.dz", d.z / l);
      v.setFloat("variable.speed", speed); v.setFloat("variable.size", size * k_); v.setFloat("variable.life", life);
      dim.spawnParticle(Math.random() < 0.5 ? "bw:azure_breaker" : "bw:azure_breaker_l", p, v);
    } catch { /* particle unavailable */ }
  };
  const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });
  for (let k = 0; k <= n; k++) {
    const a = turn * k / n, c = Math.cos(a), s = Math.sin(a);
    const out = { x: S.x * c + T.x * s, y: S.y * c + T.y * s, z: S.z * c + T.z * s }, tan = { x: -S.x * s + T.x * c, y: -S.y * s + T.y * c, z: -S.z * s + T.z * c };
    after(Math.floor(k * 3 / (n + 1)), () => {
      const p = at(a, radius * (0.95 + Math.random() * 0.15));
      one(p, jit({ x: out.x, y: out.y + 0.4, z: out.z }, 0.4), 1.4 + Math.random() * 0.8, 2.5 + Math.random() * 2, 0.5 + Math.random() * 0.25);   // out from the cut
      const side = k % 2 ? 1 : -1;                                                                                                                 // to one side of its plane, alternating
      one(p, jit({ x: N.x * side + out.x * 0.4, y: N.y * side + out.y * 0.4 + 0.3, z: N.z * side + out.z * 0.4 }, 0.5), 1.1 + Math.random() * 0.7, 2 + Math.random() * 2, 0.45 + Math.random() * 0.25);
      if (k % 2 === 0) one(p, jit({ x: tan.x, y: tan.y + 0.2, z: tan.z }, 0.5), 1.0 + Math.random() * 0.6, 3 + Math.random() * 2, 0.4 + Math.random() * 0.2);  // ahead along it
      if (k % 3 === 1) one(p, jit({ x: 0, y: 1, z: 0 }, 0.6), 0.9 + Math.random() * 0.6, 2.5 + Math.random() * 1.5, 0.5 + Math.random() * 0.2);              // up off it
    });
  }
  after(0, () => one(at(0, radius), jit({ x: -T.x, y: -T.y + 0.3, z: -T.z }, 0.3), 2.4, 2, 0.7));                                                  // a big one off each end
  after(3, () => one(at(turn, radius), jit({ x: -S.x * Math.sin(turn) + T.x * Math.cos(turn), y: 0.3, z: -S.z * Math.sin(turn) + T.z * Math.cos(turn) }, 0.3), 2.6, 2.5, 0.75));
  const ring = big ? 10 : 7;                                                                                                                         // and a ring of them low as the water lands
  for (let k = 0; k < ring; k++) after(5 + Math.floor(Math.random() * 4), () => {
    const b = k / ring * 6.283 + Math.random() * 0.4, r = radius * (0.7 + Math.random() * 0.4);
    one({ x: centre.x + Math.cos(b) * r, y: centre.y - 0.9, z: centre.z + Math.sin(b) * r }, { x: Math.cos(b), y: 0.25, z: Math.sin(b) }, 1.2 + Math.random() * 0.7, 1.5 + Math.random() * 1.5, 0.5 + Math.random() * 0.25);
  });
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
  if (el === "azure") { elementDash(player, "tide", dir, f); elementDash(player, "storm", dir, f * 0.6); return; }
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
  if (el === "azure") {                                             // a thrust of water with the storm's lightning running down it
    const done = elementLine(dim, "tide", from, n, len, big);
    streak(dim, { x: from.x + n.x * len * 0.55, y: from.y + n.y * len * 0.55, z: from.z + n.z * len * 0.55 }, n, len * 1.05, [0.8, 0.97, 1]);
    sprite(dim, "bw:el_bolt", { x: from.x + n.x * len, y: from.y + n.y * len, z: from.z + n.z * len }, big ? 2.6 : 1.8, 0.3);
    return done;
  }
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

