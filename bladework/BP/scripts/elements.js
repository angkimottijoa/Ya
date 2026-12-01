// Elemental weapons. Each uses an ordinary move set (spear, dagger, sword, greatsword) but has its own colours, adds
// something to every hit, and adds a spectacle of its own to the weapon art:
//   tide  (Tide Spear)        - soaks and slows; the art sends a wave rolling ahead that lifts and carries foes
//   ember (Ember Dagger)      - sets alight; the art ends in a burst of flame all around
//   storm (Storm Blade)       - sparks jump to nearby foes; the art calls lightning down on everything in reach
//   frost (Frost Greatsword)  - chills, and every third hit freezes solid; the art freezes a wide ring of ground
import { alive, facing, rightOf, hurl, sfx, effect, after, starburst, streak, ring, embers, sprite } from "./util.js";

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
export function elementHit(player, cur, target, dmg, h) {
  const el = cur.w.el, th = ELEMENTS[el].palette[2], dim = target.dimension, l = target.location, t = h.t;
  if (el === "tide") {
    effect(target, "slowness", 40, 1);
    try { target.extinguishFire?.(true); } catch { /* not burning */ }
    ring(dim, at(l, 0.15), UP, 1.3, 0.35, th.main); sprite(dim, "bw:el_drop", at(l, 1)); sprite(dim, "bw:el_bubble", at(l, 0.6));
    sfx(target, "random.splash", 0.35, 1.3);
  } else if (el === "ember") {
    try { target.setOnFire(4, true); } catch { /* fire immune */ }
    for (let i = 0; i < 3; i++) sprite(dim, "bw:el_flame", { x: l.x + (Math.random() - 0.5) * 0.7, y: l.y + 0.5 + i * 0.35, z: l.z + (Math.random() - 0.5) * 0.7 }, 0.9, 0.45);
    embers(dim, at(l, 1.1), th.main);
    sfx(target, "fire.ignite", 0.4, 1.2);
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
    if (n) sfx(target, "random.orb", 0.3, 0.5);
  } else if (el === "frost") {
    const c = chill.get(target.id), k = c && c.until > t ? c.n + 1 : 1;
    effect(target, "slowness", 50, 2);
    sprite(dim, "bw:el_snow", at(l, 1.2));
    if (k >= 3) {                                                 // the third hit in a row: frozen solid for a moment
      chill.delete(target.id);
      effect(target, "slowness", 26, 255); effect(target, "weakness", 26, 255);
      starburst(dim, at(l, 1), 3, th.main); ring(dim, at(l, 0.15), UP, 1.6, 0.5, th.alt);
      for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.4; sprite(dim, "bw:el_shard", { x: l.x + Math.cos(a) * 0.55, y: l.y, z: l.z + Math.sin(a) * 0.55 }, 1.5 + (i % 2) * 0.5, 1.3); }   // encased
      sfx(target, "random.glass", 0.7, 1.4);
    } else chill.set(target.id, { n: k, until: t + 80 });
    if (chill.size > 200) for (const [id, v] of chill) if (v.until < t) chill.delete(id);
  }
}

/** Called when an elemental weapon's art starts: schedules that element's own spectacle on top of the move. */
export function elementSkill(player, st, cur, h) {
  const el = cur.w.el, th = ELEMENTS[el].palette[3], dim = player.dimension, base = cur.w.dmg;
  const live = () => alive(player) && st.cur === cur;
  if (el === "tide") after(12, () => {             // as the last thrust lands, a wave rolls on ahead
    if (!live()) return;
    const f = facing(player), side = rightOf(f), o = at(player.location), swept = new Set();
    sfx(player, "random.splash", 1, 0.7); sfx(player, "bw.swing_heavy", 0.8, 0.7);
    for (let i = 1; i <= 9; i++) after(i, () => {
      const c = { x: o.x + f.x * (1.5 + i), y: o.y, z: o.z + f.z * (1.5 + i) }, w = 2.2 + i * 0.12;
      // the wave itself: a wall of curling crests across its whole width, growing as it runs, throwing spray and leaving bubbles
      const tall = 2.6 + i * 0.22;
      for (let k = -2; k <= 2; k++) sprite(dim, "bw:el_wave", { x: c.x + side.x * k * w * 0.42, y: c.y + tall * 0.3, z: c.z + side.z * k * w * 0.42 }, tall);
      for (const k of [-1, 1]) sprite(dim, "bw:el_drop", { x: c.x + side.x * k * w * 0.6, y: c.y + tall * 0.55, z: c.z + side.z * k * w * 0.6 });
      if (i % 2) sprite(dim, "bw:el_bubble", { x: c.x - f.x * 1.2, y: c.y + 0.4, z: c.z - f.z * 1.2 });
      streak(dim, at(c, 0.25), side, w * 2, th.alt); ring(dim, at(c, 0.12), UP, w, 0.3, th.main);
      if (!alive(player)) return;
      for (const e of h.near(c, w)) {
        if (swept.has(e.id)) continue;
        swept.add(e.id);
        h.deal(e, base * 0.8); effect(e, "slowness", 60, 2);
        after(1, () => { if (alive(e)) hurl(e, f, 1.3, 0.5); });                                           // lifted and carried along
      }
    });
  });
  else if (el === "ember") after(16, () => {       // the last stab bursts into flame all around
    if (!live()) return;
    const l = player.location;
    sfx(player, "mob.blaze.shoot", 0.9, 0.8); sfx(player, "fire.ignite", 1, 0.7);
    starburst(dim, at(l, 1), 5, th.main);
    // three rings of flame, each wider and later than the last; the outer one burns on for a while
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => {
      const r = 1.2 + i * 1.1, n = 8 + i * 4;
      ring(dim, at(l, 0.15), UP, r, 0.45, i % 2 ? th.alt : th.main);
      for (let k = 0; k < n; k++) { const a = k * 6.283 / n + i * 0.4; sprite(dim, "bw:el_flame", { x: l.x + Math.cos(a) * r, y: l.y + 0.7, z: l.z + Math.sin(a) * r }, 1.5 + i * 0.5, 0.55 + i * 0.3); }
    });
    for (let i = 0; i < 6; i++) { const a = i * 1.047; embers(dim, { x: l.x + Math.cos(a) * 2.4, y: l.y + 0.6, z: l.z + Math.sin(a) * 2.4 }, i % 2 ? th.main : th.alt); }
    sprite(dim, "bw:el_flame", at(l, 1.6), 3.2, 0.7);                                                        // and one great flame over the wielder
    for (const e of h.near(l, 3.4)) {
      h.deal(e, base * 0.9); try { e.setOnFire(6, true); } catch { /* fire immune */ }
      sprite(dim, "bw:el_flame", at(e.location, 1.1), 2.2, 0.8);
    }
  });
  else if (el === "storm") after(15, () => {       // the second turn calls lightning down on everything in reach
    if (!live()) return;
    sfx(player, "ambient.weather.thunder", 0.7, 1.5);
    for (let k = 0; k < 5; k++) { const a = k * 1.257, l0 = player.location; after(k, () => sprite(dim, "bw:el_bolt", { x: l0.x + Math.cos(a) * 3, y: l0.y + 1.6, z: l0.z + Math.sin(a) * 3 }, 3.2)); }   // the air around crackles
    let n = 0;
    for (const e of h.near(player.location, 5.5)) {
      if (n++ >= 6) break;
      after(n, () => {
        if (!alive(e)) return;
        const l = e.location;
        // the bolt: seven blocks of jagged light from the sky, struck twice so it flickers, with a flash and a scorch ring
        sprite(dim, "bw:el_bolt", at(l, 3.6), 7.2);
        after(2, () => sprite(dim, "bw:el_bolt", { x: l.x + 0.25, y: l.y + 3.6, z: l.z - 0.2 }, 7.2));
        streak(dim, at(l, 3.5), { x: 0.05, y: -1, z: 0 }, 7, th.alt);
        starburst(dim, at(l, 1), 3.2, th.main); ring(dim, at(l, 0.15), UP, 1.5, 0.3, th.alt); embers(dim, at(l, 0.6), th.main);
        if (alive(player)) h.deal(e, base * 1.2);
        effect(e, "slowness", 12, 255);                                                                    // jolted
      });
    }
  });
  else if (el === "frost") after(22, () => {       // the final blow freezes a wide ring of ground
    if (!live()) return;
    const l = player.location;
    sfx(player, "random.glass", 1, 0.6); sfx(player, "bw.thud", 0.8, 0.6);
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(l, 0.12), UP, 2.4 + i * 1.6, 0.6, i % 2 ? th.alt : th.main));
    // two rings of ice spikes burst out of the ground one after the other, the outer ones taller; snow hangs over it all
    for (let j = 0; j < 2; j++) after(1 + j * 3, () => {
      const r = 2.4 + j * 2.4, n = 8 + j * 6;
      for (let i = 0; i < n; i++) {
        const a = i * 6.283 / n + j * 0.3, p = { x: l.x + Math.cos(a) * r, y: l.y, z: l.z + Math.sin(a) * r };
        sprite(dim, "bw:el_shard", p, 1.6 + j * 1.1 + (i % 3) * 0.4, 1.6 + j * 0.4);
        if (i % 3 === 0) sprite(dim, "bw:el_snow", at(p, 1.6));
      }
    });
    sprite(dim, "bw:el_snow", at(l, 2.2)); starburst(dim, at(l, 1), 4.5, th.main);
    for (const e of h.near(l, 5.6)) {
      h.deal(e, base * 0.6); effect(e, "slowness", 44, 255); effect(e, "weakness", 44, 255);
      const el2 = e.location;                                                                                // each foe is locked in a cage of ice
      for (let i = 0; i < 4; i++) { const a = i * 1.571 + 0.4; sprite(dim, "bw:el_shard", { x: el2.x + Math.cos(a) * 0.6, y: el2.y, z: el2.z + Math.sin(a) * 0.6 }, 2 + (i % 2) * 0.5, 2.2); }
      starburst(dim, at(el2, 1), 2.4, th.main);
    }
  });
}
