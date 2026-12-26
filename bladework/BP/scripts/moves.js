// Move tables. Every move is data: an animation, a lock-out, and a list of timed hits.
//   h(tick, damageMultiplier, range, arcDegrees, staggerTicks, knockback, lift, extra)
const h = (t, mult, range, arc, stun = 0, kb = 0.3, lift = 0, extra = {}) =>
  ({ t, mult, range, arc, stun, kb, lift, ...extra });
const m = (anim, dur, hits, extra = {}) => ({ anim, dur, hits, ...extra });
// Visual strokes, in player-local blocks (x right, y up, z forward):
//   arc(tick, axis, from, centre, radius, sweepDegrees): the blade tip starts in direction `from` (seen from the
//   centre) and turns about `axis` by the right-hand rule, so the trail is drawn the way the blade really travels.
//   line(tick, from, to)
const RIGHT_TO_LEFT = [0.12, -1, 0], LEFT_TO_RIGHT = [0.12, 1, 0], OVERHEAD = [1, 0, 0];
const arc = (t, n, from, c, r, s = 200) => ({ t, n, from, c, r, s });
const line = (t, a, b) => ({ t, a, b });

export const CLASSES = {
  sword: {
    cool: 160, guard: true, strikes: 3, riposte: true,      // riposte: the blow after a parry hits harder
    // `side` throws the target the way the blade travels: -1 to the player's left, +1 to the right
    combo: [
      m("sword.c1", 13, [h(4, 1.0, 3.6, 130, 4, 0.45, 0, { side: -1 })], { lunge: { t: 2, f: 0.8 }, fx: 0, vfx: [arc(2, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.25, 0.3], 2.9)] }),       // cut from the right
      m("sword.c2", 13, [h(4, 1.0, 3.6, 130, 4, 0.45, 0, { side: 1 })], { lunge: { t: 2, f: 0.8 }, fx: 0, vfx: [arc(2, LEFT_TO_RIGHT, [-0.85, 0.15, -0.5], [0, 1.3, 0.3], 2.9)] }),      // cut from the left
      m("sword.c3", 16, [h(4, 0.7, 3.8, 360, 6, 0.15), h(7, 0.8, 3.8, 360, 8, 0.7)],
        { lunge: { t: 2, f: 1.15 }, fx: 1, vfx: [arc(2, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 3.2, 400), arc(5, [0.1, -1, 0], [-1, 0, 0], [0, 1.45, 0], 3.5, 400)] }),                         // spinning cut
      m("sword.c4", 15, [h(4, 1.4, 5.0, 36, 10, 1.3)], { lunge: { t: 2, f: 1.8 }, fx: 1, thrust: true, vfx: [line(3, [0.25, 1.25, 0.6], [0.25, 1.25, 5.2])] }),      // thrust
      m("sword.c5", 21, [h(7, 2.2, 4.2, 110, 22, 0.5, 0.4, { quake: true })],
        { lunge: { t: 3, f: 0.95 }, heavy: true, fx: 2, vfx: [arc(4, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.6], 3.3, 150)] }),                                                   // downward finisher
    ],
    // Thrust into the chest of a stunned target: a deliberate wind-up, then a straight, deep thrust.
    exec: m("sword.exec", 38, [h(20, 2.0, 5.5, 360, 0, 0.2)], { lunge: { t: 18, f: 1.5 }, fx: 2, thrust: true, vfx: [line(19, [0.25, 1.25, 0.6], [0.25, 1.25, 4.6])] }),
    // Blows rained on a target the thrust has opened up (no recovery between them).
    flurry: [
      m("sword.f1", 5, [h(1, 0.8, 4.2, 140, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(0, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.25, 0.3], 2.7)] }),
      m("sword.f2", 5, [h(1, 0.8, 4.2, 140, 0, 0.05, 0, { side: 1 })], { fx: 0, vfx: [arc(0, LEFT_TO_RIGHT, [-0.85, 0.15, -0.5], [0, 1.3, 0.3], 2.7)] }),
      m("sword.f3", 5, [h(1, 0.9, 4.2, 140, 0, 0.05)], { fx: 1, vfx: [arc(0, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.6], 3.0, 150)] }),
      m("sword.f4", 5, [h(1, 0.8, 4.2, 140, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(0, RIGHT_TO_LEFT, [0.85, 0.6, -0.5], [0, 1.1, 0.3], 2.8)] }),
      m("sword.f5", 5, [h(1, 1.0, 4.6, 40, 0, 0.1)], { fx: 1, thrust: true, vfx: [line(0, [0.25, 1.25, 0.6], [0.25, 1.25, 4.4])] }),
    ],
    dash: m("sword.dash", 14, [h(5, 1.6, 4.6, 50, 10, 0.9)], { lunge: { t: 1, f: 1.9 }, fx: 1, thrust: true, vfx: [line(4, [0.25, 1.2, 0.6], [0.25, 1.2, 5.4])] }),
    air: m("sword.air", 13, [h(4, 1.7, 3.4, 90, 12, 0.4)], { heavy: true, fx: 2, vfx: [arc(2, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.2, 0.6], 3.0, 150)] }),
    skill: m("sword.skill", 24, [h(6, 1.6, 3.8, 360, 12, 0.9), h(15, 2.2, 4.0, 360, 20, 1.2, 0.35)],
      { iframes: 6, heavy: true, vfx: [arc(3, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 3.6, 420), arc(7, [0.1, -1, 0.1], [-1, 0, 0], [0, 1.5, 0], 3.9, 420), arc(12, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.5, 0.7], 3.8, 150)] }),
  },
  axe: {
    cool: 160, guard: true, strikes: 2,
    combo: [
      m("axe.c1", 13, [h(6, 1.15, 3.0, 60, 10, 0.5)], { heavy: true }),
      m("axe.c2", 15, [h(7, 1.45, 3.2, 120, 14, 0.9)], { heavy: true }),
    ],
    dash: m("axe.dash", 16, [h(7, 1.7, 3.4, 60, 14, 0.8)], { lunge: { t: 1, f: 1.0, up: 0.25 }, heavy: true }),
    air: m("axe.air", 15, [h(5, 1.9, 3.2, 90, 16, 0.5)], { heavy: true }),
    skill: m("axe.skill", 26, [h(13, 2.6, 4.0, 360, 30, 0.8, 0.45, { quake: true })],
      { lunge: { t: 2, f: 0.9, up: 0.55 }, iframes: 10, heavy: true }),
  },
  longsword: {
    cool: 160, guard: true, strikes: 3,
    combo: [
      m("longsword.c1", 10, [h(4, 1.0, 3.6, 120, 5)]),
      m("longsword.c2", 10, [h(4, 1.1, 3.6, 120, 5)]),
      m("longsword.c3", 12, [h(5, 1.25, 4.2, 35, 8, 0.7)], { lunge: { t: 2, f: 0.6 } }),
      m("longsword.c4", 15, [h(7, 1.6, 3.8, 70, 14, 0.9)], { heavy: true }),
    ],
    dash: m("longsword.dash", 14, [h(5, 1.5, 3.8, 90, 10, 0.5, 0.45)], { lunge: { t: 1, f: 1.0 } }),
    air: m("longsword.air", 13, [h(4, 1.7, 3.6, 90, 12, 0.4)], { heavy: true }),
    skill: m("longsword.skill", 24, [h(5, 1.5, 3.8, 120, 16, 0.2, 0.7), h(14, 2.0, 4.0, 100, 20, 1.0)],
      { lunge: { t: 3, f: 0.7 }, iframes: 5, heavy: true }),
  },
  greatsword: {
    cool: 160, guard: true, strikes: 5, parryCut: 0.5,      // too heavy to turn aside easily: a foe parries it half as often
    combo: [
      m("greatsword.c1", 16, [h(8, 1.2, 4.0, 150, 12, 0.9, 0, { side: -1 })], { heavy: true, fx: 0, vfx: [arc(6, RIGHT_TO_LEFT, [0.85, 0.2, -0.5], [0, 1.3, 0.3], 3.7)] }),
      m("greatsword.c2", 19, [h(10, 1.6, 4.0, 70, 16, 1.0, 0, { quake: true })], { heavy: true, fx: 2, vfx: [arc(8, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.6, 0.6], 3.8, 150)] }),
    ],
    dash: m("greatsword.dash", 18, [h(8, 1.8, 4.2, 100, 16, 0.6, 0.5)], { lunge: { t: 2, f: 1.0 }, heavy: true, fx: 1, vfx: [arc(6, [-1, 0, 0], [0, -0.6, 0.8], [0.2, 1.2, 0.5], 3.8, 150)] }),
    air: m("greatsword.air", 18, [h(6, 2.0, 4.0, 100, 20, 0.6)], { heavy: true, fx: 2, vfx: [arc(4, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.6], 3.8, 150)] }),
    skill: m("greatsword.skill", 34,
      [h(7, 1.4, 4.4, 360, 10, 0.5), h(13, 1.4, 4.4, 360, 10, 0.5), h(22, 2.8, 4.5, 360, 30, 1.2, 0.4, { quake: true })],
      { iframes: 8, heavy: true, vfx: [arc(5, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 4.1, 400), arc(11, [0.1, -1, 0], [-1, 0, 0], [0, 1.5, 0], 4.3, 400), arc(20, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.7, 0.7], 4.3, 150)] }),
  },
  // Spear: reach. Narrow thrusts from far away; hits near the tip (the sweet spot) are stronger.
  spear: {
    cool: 160, guard: true, strikes: 4, sweet: { from: 3.4, mult: 1.3 }, lock: 34, chase: 1.0, far: true, parryCut: 0.4,     // parryCut: a foe's chance to parry this weapon is multiplied by it
        // chase: after a move connects, the wielder surges after the foe       // lock: ticks a struck foe cannot attack (1.7 s)
    combo: [
      m("spear.c1", 13, [h(5, 1.0, 5.4, 46, 5, 1.0)], { lunge: { t: 3, f: 0.9 }, fx: 0, thrust: true, vfx: [line(4, [0.25, 1.2, 0.8], [0.25, 1.2, 5.8])] }),
      m("spear.c2", 13, [h(5, 1.05, 5.4, 46, 5, 1.0)], { lunge: { t: 3, f: 0.9 }, fx: 0, thrust: true, vfx: [line(4, [0.2, 1.5, 0.8], [0.2, 1.5, 5.8])] }),
      m("spear.c3", 16, [h(5, 0.8, 4.4, 360, 6, 0.5), h(9, 0.9, 4.4, 360, 10, 1.3)],
        { lunge: { t: 2, f: 0.5 }, fx: 1, vfx: [arc(3, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 4.2, 400), arc(7, [0.1, -1, 0], [-1, 0, 0], [0, 1.4, 0], 4.5, 300)] }),      // full turn
      m("spear.c4", 22, [h(6, 1.1, 4.4, 190, 8, 0.7, 0, { side: -1 }), h(12, 1.9, 5.4, 46, 18, 2.3)],
        { lunge: { t: 2, f: 1.5 }, lunge2: { t: 10, f: 1.3 }, heavy: true, fx: 2, thrust: true,
          vfx: [arc(4, RIGHT_TO_LEFT, [0.85, 0.1, -0.5], [0, 1.2, 0.2], 4.4, 190), line(11, [0.25, 1.2, 0.8], [0.25, 1.2, 5.8])] }),          // charge: half sweep, then thrust
    ],
    exec: m("spear.exec", 38, [h(20, 2.0, 6.0, 360, 0, 0.2)], { lunge: { t: 18, f: 1.5 }, fx: 2, thrust: true, vfx: [line(19, [0.25, 1.25, 0.6], [0.25, 1.25, 5.6])] }),
    flurry: [
      m("spear.f5", 5, [h(1, 0.9, 5.4, 52, 0, 0.05)], { fx: 1, thrust: true, vfx: [line(0, [0.25, 1.2, 0.6], [0.25, 1.2, 4.6])] }),
      m("spear.f1", 5, [h(1, 0.8, 4.4, 150, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(0, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.25, 0.3], 3.9)] }),
      m("spear.f5", 5, [h(1, 0.9, 5.4, 52, 0, 0.05)], { fx: 1, thrust: true, vfx: [line(0, [0.2, 1.5, 0.6], [0.2, 1.5, 4.6])] }),
      m("spear.f3", 5, [h(1, 1.0, 4.4, 140, 0, 0.05)], { fx: 1, vfx: [arc(0, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.6], 4.0, 150)] }),
    ],
    dash: m("spear.dash", 16, [h(5, 1.7, 5.4, 46, 12, 1.9)], { lunge: { t: 1, f: 2.3 }, fx: 1, thrust: true, vfx: [line(4, [0.25, 1.2, 0.8], [0.25, 1.2, 5.8])] }),
    air: m("spear.air", 14, [h(4, 1.7, 3.8, 60, 12, 0.3)], { heavy: true, fx: 2, vfx: [arc(3, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.2, 0.6], 3.8, 150)] }),
    // Skewer Rush: a long charge that pierces everything in its path, three times, then drives the last thrust home.
    skill: m("spear.skill", 24,
      [h(4, 1.1, 5.0, 70, 8, 0.1), h(6, 1.1, 5.0, 70, 8, 0.1), h(8, 1.1, 5.0, 70, 8, 0.1), h(12, 2.0, 5.4, 70, 20, 2.1)],
      { lunge: { t: 3, f: 2.7 }, iframes: 10, heavy: true, thrust: true,
        // three parallel lances of light along the charge, a turning halo around the shaft, then one long final line
        vfx: [line(3, [0.25, 1.2, 0.5], [0.25, 1.2, 5.3]), line(4, [-0.2, 1.45, 0.5], [-0.2, 1.45, 6]), line(5, [0.55, 1.0, 0.5], [0.55, 1.0, 5.3]),
              arc(6, [0, 0, 1], [1, 0, 0], [0.2, 1.25, 2.2], 1.6, 400), arc(8, [0, 0, 1], [-1, 0, 0], [0.2, 1.25, 3.6], 2.2, 400),
              line(11, [0.25, 1.2, 0.5], [0.25, 1.2, 5.8])] }),
  },
  // Dagger: speed. A six-cut chain with almost no recovery, quick dodges, and a brutal bonus from behind.
  dagger: {
    cool: 128, guard: true, strikes: 2, back: 1.6, dodgeCd: 9,
    combo: [
      m("dagger.c1", 8, [h(3, 1.0, 1.8, 110, 3, 0.25, 0, { side: -1 })], { lunge: { t: 2, f: 0.7 }, fx: 0, vfx: [arc(2, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.2, 0.3], 2.1)] }),   // quick cut
      m("dagger.c2", 11, [h(4, 1.2, 1.9, 130, 5, 0.4, 0, { side: 1 })], { lunge: { t: 2, f: 0.6 }, fx: 0, vfx: [arc(3, LEFT_TO_RIGHT, [-0.85, 0.15, -0.5], [0, 1.2, 0.3], 2.4)] }),   // reverse-grip rip
      m("dagger.c3", 13, [h(4, 0.8, 1.9, 360, 4, 0.2), h(6, 0.9, 1.9, 360, 6, 0.6)],
        { lunge: { t: 2, f: 0.7 }, fx: 1, vfx: [arc(3, [0, -1, 0], [1, 0, 0], [0, 1.1, 0], 2.5, 400), arc(5, [0.15, -1, 0], [-1, 0, 0], [0, 1.35, 0], 2.7, 300)] }),          // spin, two cuts
      m("dagger.c4", 18, [h(8, 2.0, 1.9, 120, 14, 0.6, 0, { quake: true })],
        { lunge: { t: 4, f: 0.9, up: 0.42 }, heavy: true, fx: 2, vfx: [arc(6, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.5], 2.7, 150)] }),                                       // leaping stab
    ],
    exec: m("dagger.exec", 38, [h(20, 2.2, 5.0, 360, 0, 0.2)], { lunge: { t: 18, f: 1.6 }, fx: 2, thrust: true, vfx: [line(19, [0.25, 1.25, 0.5], [0.25, 1.25, 3.6])] }),
    flurry: [
      m("dagger.f1", 4, [h(1, 0.8, 2.0, 140, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(0, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.25, 0.3], 2.1)] }),
      m("dagger.f2", 4, [h(1, 0.8, 2.0, 140, 0, 0.05, 0, { side: 1 })], { fx: 0, vfx: [arc(0, LEFT_TO_RIGHT, [-0.85, 0.15, -0.5], [0, 1.3, 0.3], 2.1)] }),
      m("dagger.f5", 4, [h(1, 0.9, 2.1, 40, 0, 0.05)], { fx: 1, thrust: true, vfx: [line(0, [0.25, 1.25, 0.4], [0.25, 1.25, 3.2])] }),
      m("dagger.f4", 4, [h(1, 0.8, 2.0, 140, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(0, RIGHT_TO_LEFT, [0.85, 0.6, -0.5], [0, 1.1, 0.3], 2.2)] }),
      m("dagger.f3", 4, [h(1, 0.9, 2.0, 140, 0, 0.05)], { fx: 1, vfx: [arc(0, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.3, 0.5], 2.3, 150)] }),
    ],
    dash: m("dagger.dash", 11, [h(4, 1.6, 2.0, 130, 8, 0.4, 0, { side: 1 })], { lunge: { t: 2, f: 1.7 }, fx: 1, vfx: [arc(3, LEFT_TO_RIGHT, [-0.85, 0.1, -0.5], [0, 1.0, 0.3], 2.4)] }),
    air: m("dagger.air", 10, [h(3, 1.6, 1.7, 90, 8, 0.2)], { fx: 2, vfx: [arc(2, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.2, 0.5], 2.3, 150)] }),
    // Hundred Fangs: six stabs in a blur, then one deep thrust.
    skill: m("dagger.skill", 22,
      [2, 4, 6, 8, 10, 12].map(t => h(t, 0.7, 2.0, 70, 6, 0.02)).concat([h(16, 2.0, 2.2, 50, 20, 1.1)]),
      { iframes: 8, thrust: true,
        // a lattice of small crossing cuts, each on its own slant, closing in a single piercing line
        vfx: [arc(2, [0.6, -1, 0], [0.8, 0.5, -0.4], [0, 1.25, 0.6], 1.7, 170), arc(4, [-0.6, 1, 0], [-0.8, 0.5, -0.4], [0, 1.25, 0.6], 1.7, 170),
              arc(6, [0.9, -0.5, 0], [0.5, 0.9, -0.4], [0, 1.2, 0.7], 1.9, 170), arc(8, [-0.9, 0.5, 0], [-0.5, 0.9, -0.4], [0, 1.2, 0.7], 1.9, 170),
              arc(10, [0.3, -1, 0], [0.9, -0.2, -0.4], [0, 1.1, 0.8], 2.0, 170), arc(12, [-0.3, 1, 0], [-0.9, -0.2, -0.4], [0, 1.4, 0.8], 2.0, 170),
              line(15, [0.25, 1.25, 0.4], [0.25, 1.25, 5.0])] }),
  },
  // Bow: no melee moves. Its features (volley, stagger on arrow hits) live in bow.js.
  bow: { cool: 96, guard: false, noStance: true, combo: [] },
  saber: {
    cool: 160, guard: true, strikes: 3,
    combo: [
      m("saber.c1", 8, [h(3, 1.0, 3.4, 110, 4)]),
      m("saber.c2", 8, [h(3, 1.05, 3.4, 110, 4)]),
      m("saber.c3", 12, [h(5, 1.5, 3.6, 140, 10, 0.7)], { heavy: true }),
    ],
    dash: m("saber.dash", 12, [h(4, 1.6, 3.6, 120, 10, 0.5)], { lunge: { t: 1, f: 1.4 } }),
    air: m("saber.air", 12, [h(4, 1.7, 3.4, 90, 12, 0.3)], { heavy: true }),
    // Dash through enemies, marking them; the marked ones are all cut a moment later.
    skill: m("saber.skill", 22,
      [h(4, 0.4, 2.8, 360, 16, 0, 0, { mark: true }), h(5, 0.4, 2.8, 360, 16, 0, 0, { mark: true }),
       h(6, 0.4, 2.8, 360, 16, 0, 0, { mark: true }), h(7, 0.4, 2.8, 360, 16, 0, 0, { mark: true }),
       h(15, 2.4, 0, 0, 20, 0.4, 0.2, { detonate: true })],
      { lunge: { t: 4, f: 3.0 }, iframes: 12, heavy: true }),
  },
  mace: {
    cool: 160, guard: true, strikes: 2,
    combo: [
      m("axe.c1", 14, [h(6, 1.2, 3.0, 60, 12, 0.7)], { heavy: true }),
      m("axe.c2", 16, [h(7, 1.5, 3.2, 120, 16, 1.1)], { heavy: true }),
    ],
    dash: m("axe.dash", 16, [h(7, 1.7, 3.4, 60, 16, 1.0)], { lunge: { t: 1, f: 1.0, up: 0.25 }, heavy: true }),
    air: m("axe.air", 15, [h(5, 1.6, 3.2, 90, 16, 0.5)], { heavy: true }),
    skill: m("axe.skill", 26, [h(13, 2.4, 4.6, 360, 34, 1.0, 0.55, { quake: true })],
      { lunge: { t: 2, f: 0.7, up: 0.7 }, iframes: 10, heavy: true }),
  },
  fist: {
    cool: 96, guard: false, strikes: 1,
    combo: [
      m("fist.c1", 6, [h(2, 1.0, 2.4, 50, 3, 0.2)]),
      m("fist.c2", 6, [h(2, 1.0, 2.4, 50, 3, 0.2)]),
      m("fist.c3", 10, [h(4, 2.0, 2.8, 60, 10, 1.0)], { heavy: true }),
    ],
    dash: m("fist.dash", 12, [h(4, 2.5, 3.0, 60, 12, 1.2)], { lunge: { t: 1, f: 1.2, up: 0.2 } }),
    air: m("fist.air", 10, [h(3, 2.0, 2.6, 90, 10, 0.3)]),
    skill: m("fist.skill", 18, [h(5, 6.0, 3.0, 50, 24, 2.0, 0.3)], { lunge: { t: 3, f: 0.6 }, iframes: 4, heavy: true }),
  },
};

// With a shield in the off hand: sneak + attack drives the shield into the foe - little damage, a lot of stagger.
export const SHIELD_BASH = m("shield.bash", 14, [h(4, 0.6, 3.2, 80, 22, 1.5, 0, { stagger: 55 })], { lunge: { t: 2, f: 1.1 }, heavy: true, fx: 1, cool: 64,
  vfx: [line(3, [-0.3, 1.2, 0.4], [-0.3, 1.2, 2.6])] });

// The greatsword's own chest thrust on a stunned target, and the flurry that follows (slower and heavier than a sword's).
CLASSES.greatsword.exec = m("greatsword.exec", 38, [h(20, 2.2, 5.5, 360, 0, 0.3)], { lunge: { t: 18, f: 1.5 }, fx: 2, thrust: true, vfx: [line(19, [0.25, 1.25, 0.6], [0.25, 1.25, 5.0])] });
CLASSES.greatsword.flurry = [
  m("greatsword.f1", 6, [h(2, 0.9, 4.4, 150, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(1, RIGHT_TO_LEFT, [0.85, 0.15, -0.5], [0, 1.25, 0.3], 3.4)] }),
  m("greatsword.f2", 6, [h(2, 0.9, 4.4, 150, 0, 0.05, 0, { side: 1 })], { fx: 0, vfx: [arc(1, LEFT_TO_RIGHT, [-0.85, 0.15, -0.5], [0, 1.3, 0.3], 3.4)] }),
  m("greatsword.f3", 6, [h(2, 1.0, 4.4, 140, 0, 0.05)], { fx: 1, vfx: [arc(1, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.5, 0.6], 3.6, 150)] }),
  m("greatsword.f4", 6, [h(2, 0.9, 4.4, 150, 0, 0.05, 0, { side: -1 })], { fx: 0, vfx: [arc(1, RIGHT_TO_LEFT, [0.85, 0.6, -0.5], [0, 1.1, 0.3], 3.5)] }),
  m("greatsword.f5", 6, [h(2, 1.1, 4.8, 40, 0, 0.1)], { fx: 1, thrust: true, vfx: [line(1, [0.25, 1.25, 0.6], [0.25, 1.25, 4.8])] }),
];

// ---- Elemental weapons: move sets of their own, built on a base class (`kind`) whose traits, stance, parry rate and
//      finishing moves they keep. Their weapon art is the base art; the element adds its spectacle to it (elements.js).
const RISING = [0.75, 0.66, 0];           // the plane of an upward cut, low on the left to high on the right
/** The base class of a weapon class (itself for the ordinary ones). */
export const kindOf = cls => CLASSES[cls]?.kind ?? cls;

// Tide Spear - flowing: a low sweep, a rising cut that lifts, two quick thrusts, and a leaping overhead crash.
CLASSES.tide = {
  ...CLASSES.spear, kind: "spear",
  combo: [
    m("tide.c1", 13, [h(4, 1.0, 4.6, 150, 5, 0.6, 0, { side: -1 })], { lunge: { t: 2, f: 0.8 }, fx: 0, vfx: [arc(2, RIGHT_TO_LEFT, [0.85, -0.1, -0.5], [0, 0.9, 0.3], 4.0)] }),
    m("tide.c2", 14, [h(4, 1.1, 4.4, 120, 6, 0.3, 0.45)], { lunge: { t: 2, f: 0.6 }, fx: 1, vfx: [arc(2, RISING, [-0.6, -0.65, -0.45], [0, 1.3, 0.4], 3.8, 190)] }),
    m("tide.c3", 17, [h(3, 0.7, 5.2, 46, 4, 0.3), h(7, 0.9, 5.4, 46, 6, 1.2)],
      { lunge: { t: 1, f: 0.7 }, lunge2: { t: 5, f: 0.8 }, fx: 1, thrust: true, vfx: [line(2, [0.25, 1.15, 0.8], [0.25, 1.15, 5.6]), line(6, [0.2, 1.5, 0.8], [0.2, 1.5, 5.8])] }),
    m("tide.c4", 22, [h(8, 2.0, 4.6, 110, 20, 0.6, 0.35, { quake: true })],
      { lunge: { t: 3, f: 1.0, up: 0.4 }, heavy: true, fx: 2, vfx: [arc(6, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.5, 0.6], 4.2, 150)] }),
  ],
  // Tidal Surge: the spear is swung right round, gathering the water, then driven forward - and the wave follows.
  skill: m("tide.skill", 25, [h(5, 0.9, 4.8, 360, 8, 0.4), h(8, 0.9, 4.8, 360, 8, 0.4), h(12, 2.0, 5.4, 70, 20, 2.1)],
    { lunge: { t: 10, f: 2.2 }, iframes: 10, heavy: true, thrust: true,
      vfx: [arc(3, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 4.2, 400), arc(6, [0.1, -1, 0], [-1, 0, 0], [0, 1.45, 0], 4.5, 400), line(11, [0.25, 1.2, 0.8], [0.25, 1.2, 6.4])] }),
};
// Azure Dragon Spear - the Tide Spear's flowing cuts, charged with lightning; its three arts are azure.js: 해일참 (the sea swept
// to one side and the other, and then let go round the field), 유룡 (the water that runs from the spear, and is a dragon), 천해 (the sea in the sky, and down out of it with the Dragon).
CLASSES.azure = {
  descent: true,                                          // art modifier + jump: 천해
  artKey: "azure_art",
  ...CLASSES.tide, kind: "spear",
  skill: m("azure.tide", 42, [h(2, 0.05, 1.5, 60, 0, 0)], { iframes: 40, heavy: true, azure: "tide" }),
  art: m("azure.flow", 57, [h(2, 0.05, 1.5, 60, 0, 0)], { iframes: 55, heavy: true, azure: "flow" }),
};
// Ember Dagger (docs/combat_redesign.md 2.1) - it sows seeds of fire on a foe and sets them off from behind its back.
//   seed: seeds a hit leaves; tier: how hard it is shown (1 light, 2 heavy; opened backs and ignitions raise it);
//   late / back: the move a late press / a press with the stick pulled back turns into after this one.
const EMBER = {
  // slips through the foe and stops behind it, facing it: no seed, but its back is the wielder's afterwards
  graze: m("ember.graze", 14, [h(5, 1.1, 2.6, 360, 4, 0.1, 0, { only: true, tier: 2 })],
    { pass: { t: 4, beyond: 1.5, open: true }, fx: 1, after: "graze", vfx: [arc(4, LEFT_TO_RIGHT, [-0.85, 0.1, -0.5], [0, 1.15, 0.3], 2.3)] }),
  // a hop back and a burning dagger thrown down the line
  back: m("ember.back", 12, [h(6, 0.7, 6.0, 24, 3, 0.2, 0, { seed: 1, tier: 1, lane: true })],
    { lunge: { t: 1, f: -1.0, up: 0.12 }, fx: 0, thrust: true, vfx: [line(5, [0.25, 1.3, 0.5], [0.25, 1.2, 6.0])] }),
  // straight out of a dodge: the stab that answers what was dodged
  counter: m("ember.counter", 9, [h(3, 1.2, 2.3, 70, 4, 0.3, 0, { seed: 2, tier: 2 })],
    { lunge: { t: 1, f: 0.9 }, fx: 1, thrust: true, vfx: [line(2, [0.25, 1.2, 0.4], [0.25, 1.2, 2.7])] }),
};
CLASSES.ember = {
  artKey: "ember_art",
  ...CLASSES.dagger, kind: "dagger", v5: true, descent: "ember",
  combo: [
    m("ember.c1", 8, [h(3, 0.9, 1.9, 60, 3, 0.15, 0, { seed: 1, tier: 1 })],                                  // a low stab, stepping in
      { lunge: { t: 2, f: 0.5 }, fx: 0, thrust: true, back: "back", vfx: [line(2, [0.25, 1.0, 0.4], [0.25, 1.05, 2.3])] }),
    m("ember.c2", 9, [h(3, 1.0, 1.9, 130, 3, 0.2, 0.12, { seed: 1, tier: 1, side: 1 })],                      // the grip reversed: a rising cut, off to the left
      { lunge: { t: 2, f: 0.6, side: -0.45 }, fx: 0, back: "back", vfx: [arc(2, RISING, [-0.6, -0.65, -0.45], [0, 1.2, 0.3], 2.1, 170)] }),
    m("ember.c3", 13, [h(3, 0.6, 2.0, 200, 2, 0.05, 0, { tier: 1, side: -1 }), h(7, 0.9, 2.0, 200, 5, 0.35, 0, { seed: 1, tier: 2, side: 1 })],
      { circle: { from: 2, to: 7, f: 0.34 }, fx: 1, late: "graze", vfx: [arc(2, RIGHT_TO_LEFT, [0.85, 0.2, -0.5], [0, 1.2, 0.2], 2.2, 230), arc(6, LEFT_TO_RIGHT, [-0.85, 0.05, -0.5], [0, 1.1, 0.2], 2.3, 230)] }),   // two cuts, turning like a top round the foe
    m("ember.c4", 20, [h(3, 0.15, 2.0, 60, 2, 0.05, 0, { tier: 1 }), h(6, 0.15, 2.0, 60, 2, 0.05, 0, { tier: 1 }), h(10, 1.6, 2.2, 120, 12, 0.5, 0, { ignite: true, tier: 2 })],   // two quick stabs, the grip flipped, and the blade plunged in (no leap: a dagger finishes close and low)
      { lunge: { t: 1, f: 0.5 }, lunge2: { t: 8, f: 0.45 }, heavy: true, fx: 2, thrust: true,
        vfx: [line(2, [0.25, 1.15, 0.4], [0.25, 1.2, 2.3]), line(5, [0.2, 1.3, 0.4], [0.2, 1.35, 2.4]), arc(8, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.25, 0.5], 2.2, 120)] }),
  ],
  graze: EMBER.graze, back2: EMBER.back, counter: EMBER.counter,
  // sprinting: the short graze (a block past the foe, a seed, its back for a moment)
  dash: m("ember.dash", 11, [h(4, 1.3, 2.4, 360, 4, 0.1, 0, { only: true, seed: 1, tier: 2 })],
    { pass: { t: 3, beyond: 1.0, open: 8, reach: 4.5 }, fx: 1, vfx: [arc(3, LEFT_TO_RIGHT, [-0.85, 0.1, -0.5], [0, 1.0, 0.3], 2.4)] }),
  // falling: the dagger driven down; three seeds or more go off (never the full blaze)
  air: m("ember.air", 10, [h(3, 1.3, 1.9, 120, 8, 0.2, 0, { ignite: "air", tier: 2 })], { fx: 2, vfx: [arc(2, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.2, 0.5], 2.3, 150)] }),
  // Sneaking twice, 염익난무 (jujak.js): wings of fire; while they burn every attack is a blow of them (the ticks here are of the red wings; gold and white are quicker)
  art: m("ember.unfurl", 9, [h(2, 0.05, 1.5, 60, 0, 0)], { iframes: 10, jujak: true }),
  wings: [
    m("ember.w1", 11, [h(4, 1.25, 8.5, 150, 4, 0.35, 0.05, { tier: 2 })], { lunge: { t: 2, f: 0.7 }, fx: 1 }),      // the left, over and across
    m("ember.w2", 11, [h(4, 1.25, 8.5, 150, 4, 0.35, 0.05, { tier: 2 })], { lunge: { t: 2, f: 0.7 }, fx: 1 }),      // the right
    m("ember.w3", 13, [h(5, 1.7, 10, 90, 8, 0.2, 0.25, { tier: 2 })], { lunge: { t: 2, f: 0.5 }, heavy: true, fx: 2 }),      // both, down from over the head
    m("ember.w4", 14, [h(5, 2.05, 9.5, 130, 8, 0.6, 0.15, { tier: 3 })], { lunge: { t: 3, f: 0.9 }, heavy: true, fx: 2 }),      // both, shut on what is ahead
  ],
};
// White Tiger's Axe (백호의 도끼) - the axe's weight, raked like a tiger's paw. No sword-qi: every blow tears three 3D
// claw marks through the air (tiger.js tigerClaw: one picture, tools/tigermark.py). claws: [{ t, ang, size, dist, y }] -
// ang: the way the claws travel as the player sees it (0 to the right, 90 up, -90 straight down, 180 to the left).
//   combo: 할퀴기 - a rake from the upper right, one from the upper left (an X between them), then a pounce and one
//   giant level rake. dash: 질풍조 - a rush of claws, left and right, ending in a giant X. air: a rake straight down.
//   sneak + attack: ③ 습격 - leap, slam, then out behind each foe in turn. sneak twice: ④ 산군 강림 - the White Tiger itself.
CLASSES.tiger = {
  ...CLASSES.axe, kind: "axe", artKey: "tiger_art", descent: "tiger",
  combo: [
    m("tiger.c1", 12, [h(3, 0.95, 3.4, 120, 6, 0.4, 0, { side: -1 })], { lunge: { t: 1, f: 0.6 }, claws: [{ t: 2, ang: -140, size: 1.1, dist: 2.6 }] }),
    m("tiger.c2", 12, [h(3, 1.0, 3.4, 120, 6, 0.4, 0, { side: 1 })], { lunge: { t: 1, f: 0.6 }, claws: [{ t: 2, ang: -40, size: 1.1, dist: 2.6 }] }),
    m("tiger.c3", 22, [h(8, 1.9, 4.6, 160, 18, 1.4, 0.35, { quake: true })],
      { lunge: { t: 3, f: 1.7, up: 0.3 }, heavy: true, claws: [{ t: 7, ang: 186, size: 1.5, dist: 3.2 }, { t: 8, ang: 186, size: 1.8, dist: 3.8, y: 1.5 }] }),
  ],
  dash: m("tiger.dash", 24, [h(3, 0.5, 3.6, 140, 4, 0.2, 0, { side: -1 }), h(7, 0.5, 3.6, 140, 4, 0.2, 0, { side: 1 }), h(11, 0.5, 3.6, 140, 4, 0.2, 0, { side: -1 }),
    h(17, 1.8, 4.4, 160, 18, 1.4, 0.3)],
    { lunge: { t: 1, f: 2.0 }, lunge2: { t: 9, f: 1.0 }, heavy: true,
      claws: [{ t: 2, ang: -140, size: 1.3 }, { t: 6, ang: -40, size: 1.3 }, { t: 10, ang: -140, size: 1.3 }, { t: 16, ang: -135, size: 1.8, dist: 3.2 }, { t: 16, ang: -45, size: 1.8, dist: 3.2 }] }),
  air: m("tiger.air", 15, [h(5, 1.9, 3.4, 100, 16, 0.5)], { heavy: true, claws: [{ t: 4, ang: -90, size: 1.4, dist: 2.2, y: 0.8 }] }),
  // ③ 습격: the axe's leap and slam, then the ambush (tiger.js) carries on from the landing
  // sneak + jump: ⑤ 일격 - the One Blow (tiger.js oneBlow)
  skill: m("axe.skill", 28, [h(13, 2.4, 4.6, 360, 26, 0.8, 0.45, { quake: true })], { lunge: { t: 2, f: 0.6, up: 0.6 }, iframes: 40, heavy: true, ambush: true }),
  // ④ 산군 강림: the White Tiger (tiger.js apex) - the move only holds the wielder while it plays out
  art: m("tiger.art", 52, [], { iframes: 60, heavy: true, apex: true }),
};
// The Tortoise's Shield (현무의 방패) - it guards like a wall and strikes like one: every blow throws up plates of the Tortoise's
// shell. shells: [{ t, size, dist, y, tilt }] (hyeonmu.js shellBash; tilt 90 stands them up, 0 lays them on the ground).
//   art modifier + attack: 사신독굴, the serpent; twice: 천수진, the shell raised over them; modifier + jump: 현무붕지, the beast itself.
//   All three leave the wielder free to move (and, with the serpent and the shell out, to fight on).
CLASSES.tortoise = {
  ...CLASSES.mace, kind: "mace", artKey: "tortoise_art", descent: "tortoise",
  combo: [
    m("axe.c1", 13, [h(5, 1.1, 3.0, 90, 10, 0.8)], { heavy: true, lunge: { t: 2, f: 0.5 }, shells: [{ t: 5, size: 0.3 }] }),
    m("axe.c2", 14, [h(6, 1.2, 3.2, 130, 12, 0.9)], { heavy: true, lunge: { t: 2, f: 0.5 }, shells: [{ t: 6, size: 0.36, dist: 2.1 }] }),
    m("tiger.c3", 22, [h(8, 2.0, 4.4, 360, 20, 1.0, 0.45, { quake: true })], { heavy: true, lunge: { t: 3, f: 1.0, up: 0.3 } }),
  ],
  dash: m("axe.dash", 16, [h(7, 1.8, 3.6, 100, 18, 1.5)], { lunge: { t: 1, f: 1.6, up: 0.15 }, heavy: true, shells: [{ t: 4, size: 0.34 }, { t: 7, size: 0.5, dist: 2.4 }] }),
  air: m("axe.air", 15, [h(5, 1.8, 3.6, 360, 18, 0.7, 0.3)], { heavy: true }),
  skill: m("azure.loose", 18, [], { iframes: 14, heavy: true, hunt: true }),
  art: m("axe.skill", 26, [h(13, 1.6, 4.6, 360, 24, 0.9, 0.4, { quake: true })], { lunge: { t: 2, f: 0.2, up: 0.5 }, iframes: 24, heavy: true, dome: true }),
};
// The Black Dragon's Sword (흑룡의 검) - a saber, and quiet: its three arts are in heukryong.js.
//   art modifier + attack: 묵참, the rush and the air splitting after it; twice: 흑룡 포식, the dragon; modifier + jump: 공간붕괴, space torn.
CLASSES.blackdragon = {
  ...CLASSES.saber, kind: "saber", artKey: "blackdragon_art", descent: "blackdragon",
  combo: [...CLASSES.saber.combo, m("saber.thrust", 17, [h(6, 1.9, 6.2, 44, 16, 1.4)], { lunge: { t: 4, f: 2.3 }, heavy: true, fx: 2, thrust: true, iframes: 4, vfx: [line(5, [0.25, 1.3, 0.6], [0.25, 1.3, 6.4])] })],      // (the last of the four goes straight through)
  skill: m("saber.dash", 20, [], { iframes: 14, heavy: true, black: "sever" }),
  art: m("azure.loose", 24, [], { iframes: 20, heavy: true, black: "hunt" }),
};
// Storm Blade - straight lines and sudden turns: a lunging thrust, a rising cut, a chop, two full turns, and a flashing dash.
CLASSES.storm = {
  ...CLASSES.sword, kind: "sword",
  combo: [
    m("storm.c1", 13, [h(4, 1.0, 4.6, 40, 5, 0.9)], { lunge: { t: 2, f: 1.4 }, fx: 1, thrust: true, vfx: [line(3, [0.25, 1.25, 0.6], [0.25, 1.25, 4.8])] }),
    m("storm.c2", 13, [h(4, 1.1, 3.6, 130, 5, 0.3, 0.4)], { lunge: { t: 2, f: 0.7 }, fx: 0, vfx: [arc(2, RISING, [-0.6, -0.65, -0.45], [0, 1.3, 0.3], 3.0, 190)] }),
    m("storm.c3", 15, [h(5, 1.3, 3.8, 110, 8, 0.5)], { lunge: { t: 2, f: 0.8 }, fx: 2, vfx: [arc(3, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.4, 0.6], 3.1, 150)] }),
    m("storm.c4", 18, [h(3, 0.6, 3.8, 360, 5, 0.15), h(6, 0.6, 3.8, 360, 5, 0.15), h(9, 0.8, 3.8, 360, 8, 0.8)],
      { lunge: { t: 2, f: 1.0 }, fx: 1, vfx: [arc(2, [0, -1, 0], [1, 0, 0], [0, 1.2, 0], 3.2, 400), arc(5, [0.12, -1, 0], [-1, 0, 0], [0, 1.4, 0], 3.4, 400), arc(8, [-0.12, -1, 0], [1, 0, 0], [0, 1.1, 0], 3.5, 400)] }),
    m("storm.c5", 20, [h(6, 2.2, 5.6, 44, 22, 1.6)], { lunge: { t: 4, f: 2.6 }, heavy: true, fx: 2, thrust: true, iframes: 5, vfx: [line(5, [0.25, 1.25, 0.6], [0.25, 1.25, 6.2])] }),
  ],
};
// Frost Greatsword - three slow, enormous blows: a wide cut, the backswing, and a leaping overhead.
CLASSES.frost = {
  ...CLASSES.greatsword, kind: "greatsword",
  combo: [
    m("frost.c1", 23, [h(8, 1.2, 4.2, 170, 12, 0.9, 0, { side: -1 })], { lunge: { t: 4, f: 0.7 }, heavy: true, fx: 0, vfx: [arc(6, RIGHT_TO_LEFT, [0.85, 0.2, -0.5], [0, 1.3, 0.3], 3.9)] }),
    m("frost.c2", 22, [h(7, 1.3, 4.2, 170, 12, 0.9, 0, { side: 1 })], { lunge: { t: 3, f: 0.7 }, heavy: true, fx: 1, vfx: [arc(5, LEFT_TO_RIGHT, [-0.85, 0.2, -0.5], [0, 1.35, 0.3], 3.9)] }),
    m("frost.c3", 29, [h(11, 2.4, 4.4, 110, 26, 0.8, 0.4, { quake: true })],
      { lunge: { t: 5, f: 1.2, up: 0.42 }, heavy: true, fx: 2, vfx: [arc(9, OVERHEAD, [0, 0.8, -0.6], [0.2, 1.7, 0.7], 4.2, 150)] }),
  ],
};
// Rex's Masterworks (렉스의 명작): each strikes like the weapon it is, in its own element or qi; the three arts of each are in rex.js
// (skill: the art modifier + attack; art: twice; fall: modifier + jump) and every one leaves the wielder free to move.
const REX = { rex_trident: ["tide", "spear", "tide.c4", 22], rex_ice: ["spear", "spear", "azure.loose", 20], rex_staff: ["spear", "spear", "azure.loose", 20], rex_hammer: ["mace", "mace", "axe.c2", 16],
  rex_night: ["saber", "saber", "saber.c3", 12], rex_levi: ["dagger", "dagger", "dagger.c4", 14], rex_balmung: ["greatsword", "greatsword", "greatsword.c2", 18] };
for (const [k, [from, kind, anim, dur]] of Object.entries(REX)) CLASSES[k] = { ...CLASSES[from], kind, artKey: k + "_art", descent: "rex", rex: true,
  skill: m(anim, dur, [], { iframes: 10, heavy: true, rex: "skill" }), art: m("azure.loose", 18, [], { iframes: 14, heavy: true, rex: "art", rexAt: 5 }) };
// the Staff of Judgment is no spear: it strikes nothing with the wood. Each blow of it points it, and looses its beam (the "beam" of its qi, qi.js): three slim ones, then the great one, that goes through everything
const cast = (anim, dur, t, extra) => m(anim, dur, [h(t + 1, 0, 0, 1)], { fx: 0, vfx: [line(t, [0.25, 1.4, 0.8], [0.25, 1.4, 5.8])], ...extra });
Object.assign(CLASSES.rex_staff, { chase: 0, sweet: undefined, combo: [cast("staff.c1", 12, 4), cast("staff.c2", 12, 4), cast("staff.c3", 14, 5), cast("staff.c4", 24, 7, { heavy: true, fx: 2 })],
  dash: cast("staff.c3", 14, 5), air: cast("staff.air", 15, 3, { heavy: true, fx: 2 }) });
CLASSES.rex_hammer.art = m("axe.skill", 24, [], { iframes: 22, heavy: true, rex: "art", rexAt: 2 });

// How long the arts of each class are apart, where it is not the usual 160 ticks: measured (tools/sim/dps.mjs), so that a fight comes out as it did when they were paid for with blows.
for (const [c, cool] of Object.entries({ sword: 200, spear: 180, dagger: 180, azure: 200, ember: 300, blackdragon: 180, rex_ice: 180, rex_staff: 210, rex_levi: 170, rex_trident: 200 })) if (CLASSES[c]) CLASSES[c].cool = cool;
