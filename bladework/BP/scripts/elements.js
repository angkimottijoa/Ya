// Elemental weapons. Each uses an ordinary move set (spear, dagger, sword, greatsword) but has its own colours, adds
// something to every hit, and adds a spectacle of its own to the weapon art:
//   tide  (Tide Spear)        - soaks and slows; the art sends a wave rolling ahead that lifts and carries foes
//   ember (Ember Dagger)      - sets alight; the art ends in a burst of flame all around
//   storm (Storm Blade)       - sparks jump to nearby foes; the art calls lightning down on everything in reach
//   frost (Frost Greatsword)  - chills, and every third hit freezes solid; the art freezes a wide ring of ground
import { alive, facing, rightOf, hurl, sfx, effect, after, starburst, streak, ring, embers } from "./util.js";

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
    ring(dim, at(l, 0.15), UP, 1.3, 0.35, th.main); embers(dim, at(l, 1), th.alt);
    sfx(target, "random.splash", 0.35, 1.3);
  } else if (el === "ember") {
    try { target.setOnFire(4, true); } catch { /* fire immune */ }
    embers(dim, at(l, 1.1), th.main); embers(dim, at(l, 0.6), th.alt);
    sfx(target, "fire.ignite", 0.4, 1.2);
  } else if (el === "storm") {
    if (cur.arced) return;                                        // one jump per blow, however many it hit
    cur.arced = true; after(1, () => { cur.arced = false; });
    let from = at(l, 1.1), n = 0;
    for (const e of h.near(l, 4.5)) {
      if (e.id === target.id || n >= 2) continue;
      const to = at(e.location, 1.1), d = { x: to.x - from.x, y: to.y - from.y, z: to.z - from.z }, len = Math.hypot(d.x, d.y, d.z) || 1;
      streak(dim, { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2, z: (from.z + to.z) / 2 }, { x: d.x / len, y: d.y / len, z: d.z / len }, len, th.main);
      starburst(dim, to, 1.6, th.alt);
      h.deal(e, dmg * 0.35); n++; from = to;                      // the spark runs on from foe to foe
    }
    if (n) sfx(target, "random.orb", 0.3, 0.5);
  } else if (el === "frost") {
    const c = chill.get(target.id), k = c && c.until > t ? c.n + 1 : 1;
    effect(target, "slowness", 50, 2);
    embers(dim, at(l, 1), th.alt);
    if (k >= 3) {                                                 // the third hit in a row: frozen solid for a moment
      chill.delete(target.id);
      effect(target, "slowness", 26, 255); effect(target, "weakness", 26, 255);
      starburst(dim, at(l, 1), 3, th.main); ring(dim, at(l, 0.15), UP, 1.6, 0.5, th.alt);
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
      for (const y of [0.3, 0.9, 1.5]) streak(dim, at(c, y), side, w * 2, y > 1 ? th.alt : th.main);      // the crest, three bands high
      ring(dim, at(c, 0.12), UP, w, 0.3, th.alt); embers(dim, at(c, 1), th.alt);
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
    for (let i = 0; i < 3; i++) after(1 + i * 2, () => ring(dim, at(l, 0.2 + i * 0.5), UP, 1.4 + i * 0.9, 0.45, i % 2 ? th.alt : th.main));
    starburst(dim, at(l, 1), 5, th.main);
    for (let i = 0; i < 12; i++) { const a = i * 0.524; embers(dim, { x: l.x + Math.cos(a) * 2.2, y: l.y + 0.4 + (i % 3) * 0.5, z: l.z + Math.sin(a) * 2.2 }, i % 2 ? th.main : th.alt); }
    for (const e of h.near(l, 3.4)) { h.deal(e, base * 0.9); try { e.setOnFire(6, true); } catch { /* fire immune */ } }
  });
  else if (el === "storm") after(15, () => {       // the second turn calls lightning down on everything in reach
    if (!live()) return;
    sfx(player, "ambient.weather.thunder", 0.7, 1.5);
    let n = 0;
    for (const e of h.near(player.location, 5.5)) {
      if (n++ >= 6) break;
      after(n, () => {
        if (!alive(e)) return;
        const l = e.location;
        // a jagged bolt: three leaning strokes stacked on top of each other
        for (let k = 0; k < 3; k++) {
          const lean = (k % 2 ? 0.35 : -0.35) + (Math.random() - 0.5) * 0.2;
          streak(dim, { x: l.x + lean * 0.5, y: l.y + 1 + k * 1.8, z: l.z }, { x: lean, y: -1, z: (Math.random() - 0.5) * 0.3 }, 2.2, k === 1 ? th.alt : th.main);
        }
        starburst(dim, at(l, 1), 3.2, th.main); ring(dim, at(l, 0.15), UP, 1.5, 0.3, th.alt);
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
    for (let i = 0; i < 10; i++) {                                                                         // spikes of ice in a circle
      const a = i * 0.628, p = { x: l.x + Math.cos(a) * 4, y: l.y, z: l.z + Math.sin(a) * 4 };
      streak(dim, at(p, 0.9), { x: Math.cos(a) * 0.25, y: 1, z: Math.sin(a) * 0.25 }, 1.8, th.alt); starburst(dim, at(p, 1.8), 1.6, th.main);
    }
    for (const e of h.near(l, 5.6)) { h.deal(e, base * 0.6); effect(e, "slowness", 44, 255); effect(e, "weakness", 44, 255); starburst(dim, at(e.location, 1), 2.4, th.main); }
  });
}
