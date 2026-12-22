// The Azure Spear's sneak + attack: the spear's point draws water round the wielder as they fly, it turns, and then
// breaks like a wave (the model: bw:azure_coil, tools/coil3d.py). This throws its foam: glassy drops, white clumps, torn fans
// and spray, each where the coil is at that tick and as it is moving then - torn off its running head, flung off its
// turning rims and breaking off them as white crests, and crashing into white all along it as it breaks like a wave.
import { beastShock } from "./spectacle.js";
import { MolangVariableMap, system } from "@minecraft/server";
import { showLines } from "./overlay.js";
import { COIL } from "./coil_data.js";
import { CFG } from "./config.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl, elementStroke } from "./util.js";

const V = { crown: 3, fan: 3, chunk: 3, beads: 3, mist: 2, lace: 2, drop: 6, puff: 6, scatter: 4, dissolve: 3 };
const W8 = { main: 1, second: 0.7, thread: 0.4, hmain: 1, hsecond: 0.7, hthread: 0.4 };            // (how much each strand throws)
const rnd = (a, b) => a + Math.random() * (b - a);
const pick = a => a[Math.floor(Math.random() * a.length)];
const nrm = d => { const l = Math.hypot(d.x, d.y, d.z) || 1; return { x: d.x / l, y: d.y / l, z: d.z / l }; };
const add = (a, b, k = 1) => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });

export function azureCoil(player, st, cur, h, base) {
  const dim = player.dimension, o = { ...player.location }, f = facing(player), r = rightOf(f), floorY = o.y;
  let FIT = 1;                                                                        // (the whole of it drawn in to fit the room there is: below)
  const W = v => ({ x: o.x + (r.x * v[0] + f.x * v[2]) * FIT, y: o.y + v[1] * FIT, z: o.z + (r.z * v[0] + f.z * v[2]) * FIT });      // (right, up, forward) -> the world
  const D = v => ({ x: r.x * v[0] + f.x * v[2], y: v[1], z: r.z * v[0] + f.z * v[2] });
  let coil = null;
  try { coil = dim.spawnEntity("bw:azure_coil", o); coil.teleport(o, { rotation: { x: 0, y: player.getRotation().y } }); coil.setProperty("bw:yaw", player.getRotation().y); } catch { /* (no coil, or an older pack) */ }
  after(Math.ceil(COIL.end * 20) + 2, () => { try { if (alive(coil)) coil.remove(); } catch { /* gone */ } });
  // the wielder flies it: carried on through the air at the middle of the rings, the spear's point wheeling round them and
  // the water left behind where it has been - stopping short if a wall is in the way, then coming down slowly
  const solid = q => { try { const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) }); return !!b && !b.isAir && !b.isLiquid; } catch { return false; } };
  const clearRun = (p0, d, max) => {                                                 // (how far on from p0 along d is open, body-high)
    for (let t = 0.5; t <= max; t += 0.5) { const q = { x: p0.x + d.x * t, y: p0.y + 0.2, z: p0.z + d.z * t }; if (solid(q) || solid({ x: q.x, y: q.y + 1.5, z: q.z })) return t - 0.5; }
    return max;
  };
  // walls: if the way it flies (and the knot beside it) is not open, the whole move is drawn in, all in proportion,
  // until it is - indoors, in a cave, it stays where there is room instead of running on through the rock
  for (const fit of [1, 0.85, 0.7, 0.55, 0.4, 0.3]) {
    FIT = fit; let ok = true;
    for (let k = 1; k < COIL.rider.length && ok; k += 3) { const c = W(COIL.rider[k]); if (solid({ x: c.x, y: c.y - 1.0, z: c.z }) || solid({ x: c.x, y: c.y + 0.8, z: c.z })) ok = false; }
    if (ok && solid(W(COIL.knot.at))) ok = false;
    if (ok) { const H = W(COIL.knot.hub), R = COIL.knot.rk * fit;                       // (and the ring the dragon comes round them on: left, behind, right)
      for (let deg = 300; deg >= 90 && ok; deg -= 30) { const a = deg * Math.PI / 180, q = { x: H.x + (f.x * Math.cos(a) + r.x * Math.sin(a)) * R, y: H.y, z: H.z + (f.z * Math.cos(a) + r.z * Math.sin(a)) * R };
        if (solid(q) || solid({ x: q.x, y: q.y + 1, z: q.z })) ok = false; } }
    if (ok) break;
  }
  try { if (coil) coil.setProperty("bw:fit", FIT); } catch { /* an older pack */ }
  let flying = true; const yaw = player.getRotation().y;      // (facing held as it was cast: the body is posed to the coil, tools/coilpose.py)
  const SW = COIL.ph.sweep, SW0 = Math.round(SW[0] * 20), SWN = Math.round(SW[1] * 20);
  effect(player, "slow_falling", SW0 + SWN + 40, 0); effect(player, "resistance", SW0 + SWN + 40, 4);
  for (let k = 1; k < COIL.rider.length; k++) after(k, () => {
    if (!flying || !alive(player) || st.cur !== cur) { flying = false; return; }
    const c = W(COIL.rider[k]), feet = { x: c.x, y: c.y - 1.0, z: c.z };
    if (solid(feet) || solid({ x: feet.x, y: feet.y + 1.8, z: feet.z })) { flying = false; return; }
    try { player.teleport(feet, { keepVelocity: false, rotation: { x: player.getRotation().x, y: yaw } }); } catch { flying = false; }
  });

  const THIN = { drop: 0.45, mist: 0.3, scatter: 0.25, puff: 0.15 };       // (a budget: so many pieces fly that some of the commonest are let go, for the frame rate)
  const piece = (kind, p, d, size, speed, life) => {
    if (Math.random() < (THIN[kind] ?? 0)) return;
    if (kind === "breaker") {              // (no white hooked crests: where water would break off, it scatters as spray and drops)
      piece("scatter", p, d, size * 0.9, speed, life);
      if (Math.random() < 0.6) piece("drop", p, jit(d, 0.5), rnd(0.2, 0.36), speed * 1.8 + 1, life + 0.15);
      return;
    }
    if (p.y < floorY + 0.05) p = { x: p.x, y: floorY + 0.05, z: p.z };
    const n = nrm(d);
    try {
      const v = new MolangVariableMap();
      v.setFloat("variable.dx", n.x); v.setFloat("variable.dy", n.y); v.setFloat("variable.dz", n.z);
      v.setFloat("variable.speed", speed); v.setFloat("variable.size", size); v.setFloat("variable.life", life);
      dim.spawnParticle(kind === "breaker" ? (Math.random() < 0.5 ? "bw:azure_breaker" : "bw:azure_breaker_l") : `bw:azure_${kind}${Math.floor(Math.random() * V[kind])}`, p, v);
    } catch { /* particle unavailable */ }
  };
  // a strand at tick k, at s: where it is, the way out from its rings, and how it moves (blocks/s)
  const sample = (S, k, s) => {
    const T = S.static ?? S.ticks[k].p, n = T.length - 1, x = Math.min(Math.max(s, 0), 1) * n, i = Math.min(n - 1, Math.floor(x)), q = x - i;
    const L = j => { const Q = S.static ?? S.ticks[j].p, a = Q[i], b = Q[i + 1]; return a.map((c, m) => c + (b[m] - c) * q); };
    const now = L(k), was = L(Math.max(0, k - 1));
    return { p: now.slice(0, 3), out: now.slice(3), v: [0, 1, 2].map(m => (now[m] - was[m]) * 20) };
  };
  const tangent = (S, k, s) => { const a = sample(S, k, Math.max(0, s - 0.03)).p, b = sample(S, k, Math.min(1, s + 0.01)).p; return [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; };

  const PH = COIL.ph, hitAt = new Map(); let tick = 0;
  // (it strikes what stands under it as well as in it: the coil rides high, so a foe on the ground below a ring is
  //  reached too - tested at the ring itself and on the ground beneath it)
  const strike = (p, rad, dmg, gap, then) => {
    const low = { x: p.x, y: Math.min(p.y, floorY + 1.0), z: p.z }, seen = new Set();
    for (const e of [...h.near(p, rad), ...h.near(low, rad + 0.4)]) {
      if (seen.has(e.id)) continue; seen.add(e.id);
      if ((hitAt.get(e.id) ?? -99) > tick - gap) continue;
      hitAt.set(e.id, tick); h.deal(e, dmg); if (then) then(e);
    }
  };

  const END = Math.round(COIL.end * 20);
  for (let k = 1; k <= END; k++) after(k, () => {
    if (!alive(player)) return;
    tick = k;
    for (const [name, S] of Object.entries(COIL.strands)) {
      const T = S.ticks[k]; if (!T) continue;
      const w = W8[name], lo = T.lo, hi = Math.min(T.hi, 1), big = name === "main" || name === "hmain";
      if (hi - lo < 0.02) continue;
      // what it is doing now: being drawn (its head running), breaking (from where it began), or held between
      const run = hi < 0.995, brk = lo > 0.0005 || (!S.static && k / 20 >= PH.drain[0]), hold = !run && !brk;
      // 1. the running head: torn white fans and strings of drops thrown on ahead of it, and when it arrives, it bursts
      if (hi < 0.995 && hi > 0.04) {
        const H = sample(S, k, hi), tg = D(tangent(S, k, hi)), out = D(H.out), P = W(H.p);
        if (P.y > floorY + 0.15) {
          if (Math.random() < 0.55 * w) piece("fan", P, add(nrm(tg), out, rnd(0.2, 0.6)), rnd(0.8, 1.4) * (0.6 + 0.4 * w), rnd(3, 5), rnd(0.3, 0.42));
          for (let j = 0, m = Math.round(rnd(1, 3) * w); j < m; j++) piece("drop", add(P, out, rnd(0, 0.25)), jit(add(add(nrm(tg), out, rnd(0.2, 0.9)), { x: 0, y: 0.25, z: 0 }), 0.5), rnd(0.22, 0.42), rnd(4, 7.5), rnd(0.45, 0.75));
          if (Math.random() < 0.35 * w) piece("scatter", add(P, out, 0.2), add(nrm(tg), out, 0.5), rnd(0.9, 1.5), rnd(1.5, 3), rnd(0.4, 0.55));   // (spray scattering off its head)
          if (Math.random() < 0.18 * w) piece("beads", P, add(nrm(tg), out, rnd(0.3, 0.7)), rnd(0.8, 1.2), rnd(5, 7), rnd(0.22, 0.28));
        }
        const prevHi = S.ticks[k - 1].hi;
        if (prevHi < 0.97 && T.hi >= 0.97) {                                  // (the head reaching the end of its run: it breaks)
          for (let j = 0; j < 4; j++) piece("chunk", P, jit(add(nrm(tg), out, rnd(0.3, 1.0)), 0.8), rnd(0.45, 0.75) * (0.6 + 0.4 * w), rnd(1.8, 3.5), rnd(0.45, 0.65));
          for (let j = 0; j < 2; j++) piece("puff", add(P, out, 0.2), jit(add(out, { x: 0, y: 0.4, z: 0 }), 0.6), rnd(0.8, 1.3) * (0.6 + 0.4 * w), rnd(0.6, 1.5), rnd(0.6, 0.85));
          for (let j = 0; j < 7; j++) piece("drop", P, jit(add(nrm(tg), out, rnd(0, 1.2)), 1.0), rnd(0.2, 0.4), rnd(3, 7), rnd(0.5, 0.8));
        }
        if (big) strike(P, 1.8, base * 0.5, 6, e => effect(e, "slowness", 30, 1));
      }
      // 2. along it: what comes off the turning water now - how much, and what, depends on what it is doing
      const n = Math.round((run ? 2 : hold ? 3 : 1.5) * w + Math.random());
      for (let j = 0; j < n; j++) {
        const s = rnd(lo, hi), Q = sample(S, k, s), P = W(Q.p);
        if (P.y < floorY + 0.2) continue;
        const out = D(Q.out), vel = D(Q.v), sp = Math.hypot(vel.x, vel.y, vel.z), vn = nrm(vel), rim = add(P, out, 0.18), roll = Math.random();
        if (run || hold) {                                                    // flung off the rims as it turns: drops, shards of foam, a clump, spray hanging behind
          if (roll < 0.14) piece("scatter", rim, jit(add(vn, out, 0.6), 0.4), rnd(0.9, 1.6), Math.min(5, 0.8 + sp * 0.3), rnd(0.4, 0.6));
          else if (roll < 0.5) piece("drop", rim, jit(add(vn, out, rnd(0.3, 0.8)), 0.4), rnd(0.2, 0.4), Math.min(8, 1 + sp * rnd(0.4, 0.7)), rnd(0.45, 0.8));
          else if (roll < 0.66) piece("chunk", rim, jit(add(out, vn, 0.5), 0.5), rnd(0.35, 0.55), rnd(1.5, 3), rnd(0.45, 0.6));
          else if (roll < 0.8) piece("puff", rim, jit(add(out, { x: 0, y: 0.3, z: 0 }), 0.5), rnd(0.55, 1.0), rnd(0.4, 1.2), rnd(0.55, 0.85));
          else piece("mist", P, jit(add(vn, out, -0.2), 0.6), rnd(0.8, 1.3), rnd(0.3, 0.8), rnd(0.6, 0.85));
        } else if (roll < 0.6) piece("drop", rim, jit(add(vn, out, 0.6), 0.6), rnd(0.2, 0.36), Math.min(7, 1 + sp * 0.4), rnd(0.4, 0.6));   // (breaking: a little torn off it all along)
        else if (roll < 0.75) piece("puff", rim, jit(add(out, { x: 0, y: 0.4, z: 0 }), 0.5), rnd(0.6, 1.0), rnd(0.4, 1.0), rnd(0.5, 0.8));
      }
      // and all round it, as in the cut's picture: a haze of fine water hanging and drifting about the rings - specks and
      // splinters of spray, flecks of foam, glassy drops - scattered wide off them, thicker where it is freshly drawn
      for (let j = 0, c = Math.round((run ? 3 : 2) * w + Math.random()); j < c; j++) {
        const s = run && Math.random() < 0.5 ? rnd(Math.max(lo, hi - 0.12), hi) : rnd(lo, hi), Q = sample(S, k, s), out = D(Q.out);
        const P = add(add(W(Q.p), out, rnd(-0.6, 1.4)), { x: rnd(-0.5, 0.5), y: rnd(-0.5, 0.5), z: rnd(-0.5, 0.5) });
        if (P.y < floorY + 0.2) continue;
        const roll = Math.random();
        if (roll < 0.4) piece("mist", P, jit(out, 0.8), rnd(0.7, 1.4), rnd(0.2, 0.6), rnd(0.7, 1.1));
        else if (roll < 0.7) piece("scatter", P, jit(out, 0.6), rnd(0.7, 1.3), rnd(0.5, 1.5), rnd(0.45, 0.65));
        else if (roll < 0.85) piece("puff", P, jit(out, 0.6), rnd(0.35, 0.7), rnd(0.3, 1.0), rnd(0.5, 0.8));
        else piece("drop", P, jit(add(out, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(0.18, 0.3), rnd(1, 3), rnd(0.5, 0.8));
      }
      // waves breaking off it as it turns: now and then a white crest curls over off the outside of a ring
      if ((run || hold) && Math.random() < (hold ? 0.45 : 0.25) * w) {
        const Q = sample(S, k, rnd(lo, hi)), P = W(Q.p), out = D(Q.out);
        if (P.y > floorY + 0.3) piece("breaker", add(P, out, 0.3), jit(add(out, { x: 0, y: 0.3, z: 0 }), 0.3), rnd(1.0, 1.6) * (0.6 + 0.4 * w), rnd(0.8, 1.8), rnd(0.4, 0.55));
      }
      // spinning, the coils batter whoever stands in them
      if (hold && big && k % 4 === 0) for (let j = 0; j < 4; j++) {
        const Q = sample(S, k, lo + (hi - lo) * (j + 0.5) / 4), P = W(Q.p);
        strike(P, 1.6, base * 0.35, 8, e => effect(e, "slowness", 30, 1));
      }
      // 3. breaking: it goes from where it began on to its end like a wave - at the break, the water crashes over into
      //    white: breaking crests, clumps of foam, spray scattering, drops, mist hanging after; it strikes as it breaks
      if (brk && T.lo < 0.999) {
        const prevLo = S.ticks[k - 1].lo, m = Math.max(1, Math.round((T.lo - prevLo) * 14 * w + Math.random() * w));
        for (let j = 0; j < m; j++) {
          const s = rnd(prevLo, T.lo + 0.02), Q = sample(S, k, Math.min(s, 1)), P = W(Q.p), out = D(Q.out), tg = nrm(D(tangent(S, k, Math.min(s, 1)))), roll = Math.random();
          if (P.y < floorY + 0.1) continue;
          if (roll < 0.3) piece("breaker", add(P, out, 0.2), jit(add(add(out, tg, 0.4), { x: 0, y: 0.35, z: 0 }), 0.3), rnd(1.4, 2.2) * (0.6 + 0.4 * w), rnd(1, 2.2), rnd(0.45, 0.6));
          else if (roll < 0.55) piece("puff", add(P, out, rnd(0, 0.4)), jit(add(out, { x: 0, y: 0.5, z: 0 }), 0.7), rnd(0.8, 1.5) * (0.6 + 0.4 * w), rnd(0.6, 1.6), rnd(0.6, 0.9));
          else if (roll < 0.7) piece("scatter", P, jit(add(out, tg, 0.5), 0.6), rnd(1.1, 1.8), rnd(1.5, 3.5), rnd(0.4, 0.55));
          else if (roll < 0.82) piece("fan", P, jit(add(tg, out, 0.7), 0.4), rnd(1.0, 1.6), rnd(3, 5), rnd(0.3, 0.4));
          else piece("mist", P, jit(out, 0.6), rnd(1.0, 1.6), rnd(0.3, 0.7), rnd(0.7, 0.95));
          for (let q = 0, c = Math.round(rnd(1, 3) * w); q < c; q++) piece("drop", P, jit(add(out, { x: 0, y: 0.6, z: 0 }), 1.2), rnd(0.2, 0.4), rnd(2.5, 6), rnd(0.5, 0.8));
          // the length of water itself coming apart there: torn along cracks, its pieces falling away into beads and drops
          if (Math.random() < 0.7 * w) piece("dissolve", add(P, out, rnd(-0.1, 0.2)), jit(add(tg, { x: 0, y: -0.25, z: 0 }), 0.25), rnd(1.6, 2.6) * (0.6 + 0.4 * w), rnd(0.3, 0.9), rnd(0.5, 0.75));
          // and what it does depends on where it is: high up, it rains down and splashes where it lands; low, it crashes
          // on the ground in a crown of white and leaves foam lying; in between, a veil of spray hangs
          const up = P.y - floorY;
          if (up > 2.6 && Math.random() < 0.6 * w) {
            const fall = Math.min(20, Math.round(Math.sqrt(up / 7) * 20) + 2), gp = { x: P.x + out.x * 0.4, y: floorY + 0.05, z: P.z + out.z * 0.4 };
            for (let q = 0; q < 3; q++) piece("drop", add(P, out, rnd(0, 0.3)), jit({ x: 0, y: -1, z: 0 }, 0.35), rnd(0.2, 0.34), rnd(0.5, 2), rnd(0.7, 1.0));
            after(fall, () => { piece("crown", gp, { x: 0, y: 1, z: 0 }, rnd(0.6, 1.0), 0, rnd(0.3, 0.4)); if (Math.random() < 0.5) piece("lace", gp, out, rnd(1.0, 1.6), 0, rnd(0.8, 1.2)); });
          } else if (up < 1.6) {
            const gp = { x: P.x, y: floorY + 0.05, z: P.z };
            if (Math.random() < 0.7) piece("crown", gp, { x: 0, y: 1, z: 0 }, rnd(0.9, 1.5) * (0.6 + 0.4 * w), 0, rnd(0.3, 0.42));
            if (Math.random() < 0.6) piece("lace", gp, out, rnd(1.4, 2.2), 0, rnd(1.0, 1.5));
            if (Math.random() < 0.5) piece("puff", { x: gp.x, y: gp.y + 0.3, z: gp.z }, jit({ x: out.x, y: 0.6, z: out.z }, 0.5), rnd(0.9, 1.4), rnd(0.8, 1.8), rnd(0.6, 0.9));
          } else if (Math.random() < 0.35 * w) piece("mist", add(P, out, -0.3), jit({ x: 0, y: -0.3, z: 0 }, 0.4), rnd(1.4, 2.2), rnd(0.2, 0.5), rnd(0.9, 1.2));
          if (big) strike(P, 1.9, base * 0.7, 10, e => { effect(e, "slowness", 40, 1); const d = nrm({ x: out.x, y: 0, z: out.z }); after(1, () => { if (alive(e)) hurl(e, d, 0.6, 0.35); }); });
        }
        if (big && k % 3 === 0) sfx(player, "bw.el_wave", 0.7, 0.8 + Math.random() * 0.3);
        if (big && S.ticks[k - 1].lo < 0.97 && T.lo >= 0.97) burst(W(sample(S, k, 1).p));
      }
    }
  });

  // 3b. the knot (coil3d.KNOT): new water drawn in at the wielder's left, threads of it winding in from all round and
  //     tangling into one ball by the spear's point, turning (the model) - spray flung off each thread's end as it winds
  //     in, foam churning round the ball. Out of it, as from a gate, the Azure Dragon comes head first (its body only so
  //     far through, bw:emerge), wraps round behind the wielder and comes up on their right (coil3d.EMERGE); as its tail
  //     comes clear the knot bursts (coil3d.KNOT burst), the dragon straightens, and the two charge on ahead together
  const KN = COIL.knot, KT0 = Math.round(KN.t0 * 20), Kw = W(KN.at), Hw = W(KN.hub), RK = KN.rk * FIT;
  const [E0s, ECs, EUs] = KN.emerge, E0 = Math.round(E0s * 20), EC = Math.round(ECs * 20), EU = Math.round(EUs * 20), KB = Math.round(KN.burst[0] * 20);
  const live = () => alive(player) && st.cur === cur;
  const along = (row, u) => { const n = row.p.length - 1, x = Math.min(Math.max(u, 0), 1) * n, i = Math.min(n - 1, Math.floor(x)), q = x - i, a = row.p[i], b = row.p[i + 1]; return W([0, 1, 2].map(m => a[m] + (b[m] - a[m]) * q)); };
  after(KT0, () => { if (live()) { sfx(player, "bw.el_swish", 1, 0.5); sfx(player, "bw.el_wave", 0.9, 0.7); } });
  for (let k = 0; k < KN.ticks.length; k++) after(KT0 + k, () => {
    if (!live()) return;
    const T = KN.ticks[k].s, was = KN.ticks[Math.max(0, k - 1)].s, Kw = W(KN.ticks[k].c), grow = Math.min(1, k / (KN.dur * 20));
    for (const name in T) {
      const R = T[name], R0 = was[name];
      if (R.hi > 0.01 && R.hi < 0.999) {                                             // (the end winding in: spray flung off it, along it and out)
        const P = along(R, R.hi), Q = along(R0, Math.max(0, R0.hi - 0.02)), tg = nrm({ x: P.x - Q.x, y: P.y - Q.y, z: P.z - Q.z }), out = nrm({ x: P.x - Kw.x, y: P.y - Kw.y, z: P.z - Kw.z });
        piece("drop", P, jit(add(tg, out, 0.5), 0.5), rnd(0.2, 0.34), rnd(3, 6), rnd(0.35, 0.55));
        if (Math.random() < 0.6) piece("scatter", P, add(tg, out, 0.3), rnd(0.8, 1.3), rnd(1.5, 3), rnd(0.3, 0.45));
        if (Math.random() < 0.3) piece("puff", P, jit(out, 0.6), rnd(0.6, 1.0), rnd(0.5, 1.5), rnd(0.35, 0.5));
        if (Math.random() < 0.35) piece("mist", along(R, Math.max(0, R.hi - 0.08)), tg, rnd(0.8, 1.4), rnd(0.3, 1.0), rnd(0.4, 0.6));
      }
    }
    // drawn in to it: the water off the ends of the waves and the spray hanging round them, all of it streaming in
    if (k < 24) {
      const fall = 1 - k / 24, m = Math.round(3 + 5 * fall);
      for (let j = 0; j < m; j++) {
        const sp = KN.src[Math.floor(Math.random() * KN.src.length)], S = W(sp), off = { x: rnd(-1.4, 1.4), y: rnd(-0.6, 0.9), z: rnd(-1.4, 1.4) };
        const P = Math.random() < 0.6 ? S : add(S, off, 1), to = { x: Kw.x - P.x, y: Kw.y - P.y, z: Kw.z - P.z }, dist = Math.hypot(to.x, to.y, to.z), dir = nrm(to);
        const sw = nrm({ x: -dir.z, y: 0.15, z: dir.x }), d = add(dir, sw, rnd(0.2, 0.6)), life = rnd(0.35, 0.6), v = dist / life * 0.9, roll = Math.random();
        if (roll < 0.3) piece("mist", P, d, rnd(1.0, 1.6), v, life);
        else if (roll < 0.55) piece("dissolve", P, d, rnd(0.9, 1.5), v, life);
        else if (roll < 0.75) piece("puff", P, d, rnd(0.6, 1.0), v, life);
        else piece("drop", P, d, rnd(0.2, 0.32), v, life);
      }
    }
    // the ball: foam churning round it, drops flung off as it turns, a haze about it
    const n = Math.round(2 + 3 * grow);
    for (let j = 0; j < n; j++) {
      const u = rnd(-1, 1), q = rnd(0, 6.283), o_ = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u, z: Math.sqrt(1 - u * u) * Math.sin(q) }, P = add(Kw, o_, rnd(0.75, 1.05));
      const tg = nrm({ x: -o_.z, y: 0, z: o_.x }), roll = Math.random();
      if (roll < 0.3) piece("dissolve", P, tg, rnd(1.0, 1.7), rnd(0.5, 1.2), rnd(0.3, 0.45));
      else if (roll < 0.55) piece("puff", P, jit(tg, 0.4), rnd(0.6, 1.1), rnd(0.5, 1.2), rnd(0.35, 0.5));
      else if (roll < 0.8) piece("drop", P, jit(add(tg, o_, 0.6), 0.4), rnd(0.2, 0.34), rnd(2.5, 5), rnd(0.4, 0.6));
      else piece("mist", P, tg, rnd(1.0, 1.6), rnd(0.2, 0.8), rnd(0.5, 0.7));
    }
    if (k % 3 === 0) sfx(player, "bw.el_bubble", 0.6, 0.7 + grow * 0.4);
    if (k % 6 === 0 && k < KN.dur * 20) sfx(player, "bw.el_swish", 0.6, 0.7 + grow * 0.5);
  });

  // the dragon: on the ring round the wielder (the one its body makes wound 10 degrees a joint, the knot sat on it),
  // `deg` from their front toward their right - it comes out at 300 (left, a little ahead) and runs round behind to 90
  let dragon = null, dprev = null, dhead = null, dway = null, dstep = 0, emerge = 0, dsz = 0.2, dpitch = 0, dgape = 0.7;     // (it comes out small and grows as it goes)
  const onRing = deg => { const a = deg * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return { x: Hw.x + (f.x * c + r.x * sn) * RK, y: Hw.y - 0.2 * FIT, z: Hw.z + (f.z * c + r.z * sn) * RK }; };
  // its path: where its head has been (arc length along, and heading, turning counter-clockwise seen from above as +)
  // - the body is bent to lie along it, joint by joint, so whatever is still coming out of the knot keeps to the way the
  //   head went round, and only straightens as the head's way does
  const hist = []; const SEGS = 40;
  const histAt = sAt => {                                                   // (heading and place at arc length sAt, between the records)
    if (!hist.length) return null;
    if (sAt <= hist[0].s) return hist[0];
    for (let j = hist.length - 1; j > 0; j--) if (hist[j - 1].s <= sAt) {
      const a = hist[j - 1], b = hist[j], q = (sAt - a.s) / Math.max(1e-6, b.s - a.s);
      return { s: sAt, th: a.th + (b.th - a.th) * q, el: a.el + (b.el - a.el) * q, p: { x: a.p.x + (b.p.x - a.p.x) * q, y: a.p.y + (b.p.y - a.p.y) * q, z: a.p.z + (b.p.z - a.p.z) * q } };
    }
    return hist[hist.length - 1];
  };
  const bendAt = (back, key = "th") => {                                                  // (degrees a joint, `back` blocks behind the head)
    const L = hist[hist.length - 1].s, h = 0.7, span = L - hist[0].s;
    if (span < 0.3) return 0;
    const at = Math.min(back, Math.max(0, span - h)), sA = Math.max(hist[0].s, L - at - h), sB = Math.min(L, L - at + h);   // (beyond where it has been: still inside the knot, bent as it first came)
    const k = (histAt(sB)[key] - histAt(sA)[key]) / (sB - sA);                  // (radians a block)
    return Math.max(-30, Math.min(30, k * 0.5625 * dsz * 57.3));
  };
  const steer = (p, coil, sway) => {
    const d = dprev ? { x: p.x - dprev.x, y: p.y - dprev.y, z: p.z - dprev.z } : { x: -f.x - r.x * 0.5, y: 0, z: -f.z - r.z * 0.5 }, hl = Math.hypot(d.x, d.z) || 1;
    if (dprev && hl < 0.02) return;
    if (dprev && emerge < 99) { emerge += Math.hypot(d.x, d.y, d.z) / (0.5625 * dsz); if (emerge > 42) emerge = 99; }   // (its body through the gate as far as its head has gone: no more, no less)
    if (dprev) {
      const rr = d.x * r.x + d.z * r.z, ff = d.x * f.x + d.z * f.z; let th = Math.atan2(ff, rr), ds = Math.hypot(d.x, d.y, d.z), el = Math.atan2(d.y, Math.hypot(d.x, d.z));
      if (hist.length) { const t0 = hist[hist.length - 1].th; while (th - t0 > Math.PI) th -= 2 * Math.PI; while (th - t0 < -Math.PI) th += 2 * Math.PI; }
      if (!hist.length) hist.push({ s: 0, th, el, p: dprev });
      hist.push({ s: hist[hist.length - 1].s + ds, th, el, p });
    }
    if (dprev) dstep = Math.hypot(d.x, d.y, d.z);
    dprev = p; dhead = p; dway = { x: d.x / (Math.hypot(d.x, d.y, d.z) || 1), y: d.y / (Math.hypot(d.x, d.y, d.z) || 1), z: d.z / (Math.hypot(d.x, d.y, d.z) || 1) };
    if (!dragon) return;
    try {
      dragon.teleport(p, { rotation: { x: 0, y: Math.atan2(-d.x / hl, d.z / hl) * 180 / Math.PI } });
      dpitch += (Math.max(-70, Math.min(70, -Math.atan2(d.y, hl) * 57)) - dpitch) * 0.6;      // (its head's own tilt; the body behind follows the way it went)
      dragon.setProperty("bw:pitch", dpitch); dragon.setProperty("bw:gape", dgape); dragon.setProperty("bw:coil", 0); dragon.setProperty("bw:flat", 1);
      if (hist.length > 1) for (let j = 0; j < 7; j++) { dragon.setProperty(`bw:k${j}`, bendAt(j * SEGS / 6 * 0.5625 * dsz) * CFG.DRAGON_COIL); dragon.setProperty(`bw:q${j}`, bendAt(j * SEGS / 6 * 0.5625 * dsz, "el")); }
      else for (let j = 0; j < 7; j++) dragon.setProperty(`bw:k${j}`, coil * CFG.DRAGON_COIL);
      dragon.setProperty("bw:emerge", Math.min(99, emerge)); dragon.setProperty("bw:sway", sway); dragon.setProperty("bw:size", dsz);
    } catch { /* gone */ }
  };
  const gone = () => { try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ } dragon = null; };
  after(E0, () => {
    if (!live()) return;
    const p = onRing(300); emerge = 0.3;
    dsz = 0.2;
    try { dragon = dim.spawnEntity("bw:azure_dragon", p); dragon.setProperty("bw:size", dsz); dragon.setProperty("bw:gape", dgape); } catch { dragon = null; }
    dprev = null; steer(p, 10 * dsz, 0.15);
    sfx(player, "bw.el_roar", 0.8, 0.9); sfx(player, "bw.el_wave", 0.7, 0.7);       // (not thrown out: it slides out of the turning water)
    for (let j = 0; j < 8; j++) { const u = rnd(-1, 1), q = rnd(0, 6.283), d = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u, z: Math.sqrt(1 - u * u) * Math.sin(q) }; piece(j % 2 ? "mist" : "dissolve", add(Kw, d, 0.9), { x: -d.z, y: 0, z: d.x }, rnd(1.0, 1.5), rnd(0.8, 1.6), rnd(0.4, 0.6)); }
  });
  after(SW0 + SWN + 30, gone);
  // round behind the wielder: its body pours out of the knot after its head, along the ring - so far through as its head has gone
  for (let k = 1; k <= EC; k++) after(E0 + k, () => {
    if (!dragon) return;
    const deg = 300 - 210 * Math.pow(k / EC, 1.5); dsz = 0.2 + 0.2 * Math.pow(k / EC, 1.4);
    steer(onRing(deg), 10 * dsz, 0.15);
    const p = dhead, out = nrm({ x: p.x - Hw.x, y: 0, z: p.z - Hw.z });
    piece("scatter", p, jit(add(out, { x: 0, y: 0.5, z: 0 }), 0.5), rnd(1.0, 1.6), rnd(2, 4), rnd(0.35, 0.5));
    piece("drop", p, jit(add(out, { x: 0, y: 0.8, z: 0 }), 0.8), rnd(0.25, 0.4), rnd(4, 7), rnd(0.5, 0.7));
    if (k % 2) piece("puff", add(Kw, nrm({ x: p.x - Kw.x, y: 0, z: p.z - Kw.z }), 0.9), jit(out, 0.6), rnd(1.0, 1.5), rnd(1, 2), rnd(0.4, 0.55));    // (spray off the gate it comes through)
    if (k % 2 === 0) elementStroke(dim, "azure", { x: Hw.x, y: Hw.y - 0.3, z: Hw.z }, { x: rnd(-0.08, 0.08), y: 1, z: rnd(-0.08, 0.08) }, RK * 1.25, 0.35, -240, -(yaw * Math.PI / 180 + (deg + 90) * Math.PI / 180) * 180 / Math.PI, "streak");   // (water swept round with it)
    strike(p, 2.2, base * 0.5, 8, e => effect(e, "slowness", 40, 1));
    if (k % 4 === 1) sfx(player, "bw.el_wave", 0.8, 0.9 + k / EC * 0.3);
  });
  // the knot bursts as its tail comes clear; the dragon straightens and comes up beside the wielder, on ahead
  after(KB, () => {
    if (!live()) return;
    sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.el_wave", 1, 0.5); shake(player, 0.7, 0.35);
    for (let j = 0; j < 24; j++) {
      const u = rnd(-1, 1), q = rnd(0, 6.283), d = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u * 0.7, z: Math.sqrt(1 - u * u) * Math.sin(q) }, roll = Math.random();
      if (roll < 0.3) piece("dissolve", add(Kw, d, 0.8), { x: -d.z, y: 0, z: d.x }, rnd(1.6, 2.4), rnd(3, 6), rnd(0.4, 0.6));
      else if (roll < 0.55) piece("scatter", Kw, d, rnd(1.3, 2.0), rnd(4, 8), rnd(0.4, 0.55));
      else if (roll < 0.75) piece("puff", add(Kw, d, 0.5), d, rnd(1.0, 1.6), rnd(2, 5), rnd(0.5, 0.7));
      else piece("drop", Kw, d, rnd(0.25, 0.45), rnd(6, 11), rnd(0.5, 0.8));
    }
    for (let j = 0; j < 2; j++) elementStroke(dim, "azure", Kw, nrm({ x: rnd(-0.5, 0.5), y: 1, z: rnd(-0.5, 0.5) }), rnd(2.4, 3.2), 0.45, 360 * 0.45 / 0.45, j * 150, j ? "streak" : "great");
  });
  for (let k = 1; k <= EU; k++) after(E0 + EC + k, () => {
    if (!dragon) return;
    const u = (1 - Math.cos(Math.PI * k / EU)) / 2; dsz = 0.51 + 0.04 * u;
    const from_ = onRing(90), to = { x: Hw.x + r.x * 2.4 + f.x * 1.5, y: Hw.y - 0.1, z: Hw.z + r.z * 2.4 + f.z * 1.5 };
    steer({ x: from_.x + (to.x - from_.x) * u + f.x * 0.6 * Math.sin(Math.PI * u), y: from_.y + (to.y - from_.y) * u, z: from_.z + (to.z - from_.z) * u + f.z * 0.6 * Math.sin(Math.PI * u) }, 10 * dsz * (1 - u), 0.15 + 0.1 * u);
  });

  // 4. the charge (coilpose the same). The dragon goes on ahead first, straight on from the ring and curving in to the
  //    line ahead of the wielder; then the wielder goes after it, spinning flat and fast and laying horizontal wave on
  //    wave round them as they go (SPIN2), weaving a little; they come up with it and the two go on together, the dragon
  //    rising over their head - then it dives on ahead to the ground, and the wielder rises and drives the cut down into
  //    the ground with it. Its body follows the way its head has gone, joint by joint, in both directions: no jerking.
  const sm = x => x * x * (3 - 2 * x), cl = x => Math.min(1, Math.max(0, x));
  const SPIN2 = x => 2160 * (0.75 * x / 1.55 + 0.25 * (x / 1.55) ** 2);                                      // (coilpose.SPIN2)
  const C0 = 5, C1 = 36, WU = 38, HIT = 43, MEET = 30, DM = 40;                                       // (ticks into it: the spin starts, ends; up; down)
  // where its tail is still coming through: water turning there, out of which its body pours
  const gate = g => {
    for (let j = 0; j < 3; j++) {
      const q = rnd(0, 6.283), o_ = { x: Math.cos(q) * r.x, y: Math.sin(q), z: Math.cos(q) * r.z }, P = add(g, o_, rnd(0.6, 1.0));
      piece(["dissolve", "puff", "mist"][j], P, { x: -Math.sin(q) * r.x, y: Math.cos(q), z: -Math.sin(q) * r.z }, rnd(1.0, 1.6), rnd(0.5, 1.5), rnd(0.3, 0.45));
    }
    piece("drop", g, jit({ x: 0, y: 0.7, z: 0 }, 1.2), rnd(0.2, 0.35), rnd(3, 6), rnd(0.4, 0.6));
  };
  const flat = a => ({ x: r.x * Math.cos(a) + f.x * Math.sin(a), y: 0, z: r.z * Math.cos(a) + f.z * Math.sin(a) });
  const yawR = yaw * Math.PI / 180;
  let room = 99, rise = 3.4, beside = 0, dm = DM, latK = 1, wallAt = null, from = null, off0 = null, last = null, Dp = 0, vp = 0, nextWave = 0, wave = 0, dove = null;
  for (let i = 0; i <= SWN + 3; i++) after(SW0 + i, () => {
    if (!alive(player) || st.cur !== cur) return;
    if (!from) {
      from = { ...player.location };
      // walls: how far on the way is open (body-high, a little either side), and how far out to the right - the charge is
      // drawn in to fit (the dragon's arc narrowed, the meeting brought nearer), and if it ends short at a wall, the
      // dragon dives into its foot and the wave crashes up its face instead of on open ground
      const ahead = clearRun({ x: from.x, y: floorY, z: from.z }, f, DM + 10);
      room = ahead; dm = Math.max(4, Math.min(DM, ahead - 3.5));
      let side = 9; for (const q of [0.25, 0.5, 0.75]) side = Math.min(side, clearRun({ x: from.x + f.x * dm * q, y: floorY, z: from.z + f.z * dm * q }, r, 9));
      latK = Math.max(0.2, Math.min(1, (side - 1.0) / 4.2));
      wallAt = ahead < DM + 9 ? ahead : null;
      // a roof: how high it is open over the way (the least, along it) - the dragon rises only so high, and under a low
      // one it goes on past them at their side instead of over their head
      let roof = 6;
      for (const q of [0.3, 0.6, 0.9, 1.0]) { const b = { x: from.x + f.x * dm * q, y: floorY, z: from.z + f.z * dm * q }; let h = 1.5; while (h < 6 && !solid({ x: b.x, y: b.y + h, z: b.z })) h += 0.5; roof = Math.min(roof, h); }
      rise = Math.max(0.3, Math.min(3.4, floorY + roof - 1.3 - (from.y + 1.05)));
      beside = rise < 2.2 ? 1.6 : 0;
    }
    // how far each has gone on, to where they meet (MEET ticks in, DM blocks on): the dragon away fast round a wide arc
    // and getting there well first, slowing all the way; the wielder slow at first, then all at once fast, arriving with it
    if (i <= MEET) { const x = i / MEET; Dp = (dm - 1.2) * (0.3 * x + 0.7 * x * x * x); vp = (dm - 1.2) * (0.3 + 2.1 * x * x) / MEET; }
    else if (i < HIT) { Dp += vp * (1 - 0.75 * sm(cl((i - MEET) / (HIT - MEET)))); }
    Dp = Math.min(Dp, room - 1.6);                                                     // (never on into a wall)
    const lp = i >= C0 && i < C1 ? 0.9 * Math.sin(2 * Math.PI * (i - C0) / (C1 - C0)) * Math.sin(Math.PI * (i - C0) / (C1 - C0)) : 0;     // (weaving a little: an S)
    const feet = { x: from.x + f.x * Dp + r.x * lp, y: from.y - Math.max(0, from.y - floorY) * sm(cl(i / HIT)), z: from.z + f.z * Dp + r.z * lp };
    if (solid(feet) && !solid({ x: feet.x, y: feet.y + 1, z: feet.z }) && !solid({ x: feet.x, y: feet.y + 2.8, z: feet.z })) feet.y = Math.floor(feet.y) + 1;     // (a step up: over it)
    if (!solid(feet) && !solid({ x: feet.x, y: feet.y + 1.8, z: feet.z })) { try { player.teleport(feet, { keepVelocity: false, rotation: { x: player.getRotation().x, y: yaw } }); } catch { /* */ } }   // (blocked: held where they are this tick, the spin going on)
    const me = player.location, c = { x: me.x, y: me.y + 1.1, z: me.z };
    // the dragon
    if (dragon) {
      dsz = 0.4 + 0.6 * sm(cl(i / 34)); dgape = i < 8 ? 0.7 * (1 - i / 8) : i > HIT - 9 ? cl((i - HIT + 9) / 6) : 0;     // (jaws shut as it runs; wide as it comes down)
      let lat, y, fd;
      const top = from.y + 1.05 + rise;
      if (i <= MEET) {                                                              // (round a wide arc out to the right and in again ahead)
        const x = i / MEET, u = 0.9 * (x * x * x - 2 * x * x + x) + 3 * x * x - 2 * x * x * x;     // (going on at the pace it came round the ring, then away, and slowing to meet them)
        fd = dm * u; lat = (RK * (1 - u) + 0.5 * u + 2.3 * Math.sin(Math.PI * u) * (1 - 0.35 * u)) * latK; y = from.y + 1.05 + 0.6 * Math.sin(Math.PI * u);
      } else {                                                                      // (then together: drawing in over the wielder's head, rising)
        const u = cl((i - MEET) / (WU - MEET));
        fd = Dp + 1.2 - 0.9 * sm(u); lat = 0.5 * (1 - sm(u)) + beside * sm(u); y = from.y + 1.05 + rise * sm(u);
        if (i >= WU) fd = Dp + 0.3 + 7 * Math.pow(cl((i - WU) / (HIT - WU)), 1.3);
      }
      if (i >= WU) {                                                                // (then the dive: a little more, and down, fast, to the ground ahead)
        const u = cl((i - WU) / (HIT - WU));
        y = top + 0.6 * Math.min(1, rise / 3.4) * Math.sin(Math.PI * Math.min(1, u * 2.5)) * (1 - u) - (top - floorY - 0.2) * Math.pow(u, 1.8) - (i > HIT ? (i - HIT) * 0.8 : 0);
      }
      fd = Math.min(fd, room - 0.4);                                                  // (into the wall's foot at most)
      const goal = { x: from.x + f.x * fd + r.x * lat, y, z: from.z + f.z * fd + r.z * lat };
      if (!off0 && dhead) off0 = { x: dhead.x - goal.x, y: dhead.y - goal.y, z: dhead.z - goal.z };      // (from just where it came round the ring to: no jump)
      if (off0 && i <= HIT) { const w = 1 - sm(cl(i / 12)); goal.x += off0.x * w; goal.y += off0.y * w; goal.z += off0.z * w; }
      if (i > HIT) { goal.x = dhead.x + f.x * 0.6; goal.z = dhead.z + f.z * 0.6; }     // (and on into it, nose first)
      if (dprev && dway && dstep > 0) { const pr = add(dprev, dway, dstep); steer(add(pr, { x: goal.x - pr.x, y: goal.y - pr.y, z: goal.z - pr.z }, i >= WU ? 0.55 : 0.35), 0, 0.25); }
      else steer(goal, 0, 0.25);
      const hd = dhead, back = nrm({ x: -dway.x, y: -dway.y, z: -dway.z });
      if (emerge < 99 && hist.length) { const g = histAt(hist[hist.length - 1].s - emerge * 0.5625 * dsz); if (g) gate(g.p); }
      last = hd;
      for (let q = 0; q < 2; q++) piece(q ? "scatter" : "puff", add(hd, { x: rnd(-0.6, 0.6), y: rnd(-0.4, 0.4), z: rnd(-0.6, 0.6) }), jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(1.0, 1.6), rnd(2, 5), rnd(0.4, 0.6));
      piece("drop", hd, jit(add(back, { x: 0, y: 0.6, z: 0 }), 1.2), rnd(0.25, 0.4), rnd(5, 9), rnd(0.5, 0.8));
      if (i % 3 === 0 && i < WU) elementStroke(dim, "azure", add(hd, back, 1.2), nrm({ x: r.x, y: rnd(-0.2, 0.2), z: r.z }), rnd(1.6, 2.2), 0.35, 260 * 0.45 / 0.35, rnd(0, 360), "streak");   // (the water rushing on with it)
      strike(hd, 2.6, base * 0.6, 6, e => { effect(e, "slowness", 40, 1); after(1, () => { if (alive(e)) hurl(e, { x: f.x, z: f.z }, 1.1, 0.45); }); });
      if (i === HIT) dove = { x: hd.x, y: floorY, z: hd.z };
      if (i === HIT + 3) gone();
    }
    // the wielder spinning after it, laying horizontal waves flat round them as they go
    if (i >= C0 && i <= C1) {
      const sx = (i - C0) / 20, a = (COIL.h.psi0 + SPIN2(sx)) * Math.PI / 180, tip = add(c, flat(a), 1.6), tg = flat(a + Math.PI / 2);
      for (let q = 0; q < 2; q++) piece("drop", tip, jit(add(tg, flat(a), 0.5), 0.4), rnd(0.2, 0.36), rnd(4, 7), rnd(0.4, 0.65));
      if (Math.random() < 0.6) piece("scatter", tip, add(tg, flat(a), 0.4), rnd(0.9, 1.4), rnd(2, 3.5), rnd(0.4, 0.55));
      if (Math.random() < 0.3) piece("puff", tip, jit(add(flat(a), { x: 0, y: 0.3, z: 0 }), 0.4), rnd(0.6, 1.0), rnd(1, 2), rnd(0.5, 0.7));
      strike(tip, 1.6, base * 0.3, 6);
      if (i >= nextWave) {
        const x = (i - C0) / (C1 - C0); nextWave = i + (x < 0.5 ? 2 : 1) + (wave % 3 === 2 ? 1 : 0); wave++;
        const big = wave % 4 === 0, sweep = big ? 360 : 260, rad = 2.8 + 1.4 * x + (big ? 0.5 : 0) + rnd(-0.2, 0.2);
        const ta = rnd(-1, 1) * (0.1 + 0.16 * x), tb = rnd(0, 6.283), n = nrm({ x: Math.cos(tb) * Math.sin(ta), y: 1, z: Math.sin(tb) * Math.sin(ta) });
        const S0 = flat(a), Sd = nrm(add(S0, n, -(S0.x * n.x + S0.z * n.z))), T = nrm({ x: n.y * Sd.z - n.z * Sd.y, y: n.z * Sd.x - n.x * Sd.z, z: n.x * Sd.y - n.y * Sd.x });
        const life = (big ? 6 : 3) / 20 + 0.2, rot = -(yawR + a) * 180 / Math.PI;
        elementStroke(dim, "azure", c, n, rad * 1.25, life, sweep * 0.45 / life, rot, big ? "twin" : ["cut", "mosaic", "streak"][wave % 3]);
        if (wave % 2 === 1) { const n2 = nrm({ x: -n.x * 1.6, y: 1, z: -n.z * 1.6 }), c2 = { x: c.x, y: c.y - 0.3, z: c.z }; after(1, () => elementStroke(dim, "azure", c2, n2, rad * 1.6, life * 1.1, sweep * 0.42 / life, rot + 40, "streak")); }
        sfx(player, "bw.el_swish", 0.9, 0.9 + x * 0.4); if (wave % 2 === 0) sfx(player, "bw.el_wave", 0.6, 1.0 + x * 0.2);
        const turn = sweep * Math.PI / 180, m = Math.round(6 + 5 * x);
        for (let j = 0; j < m; j++) {
          const u = (j + Math.random()) / m, ang = turn * u, o_ = add({ x: Sd.x * Math.cos(ang), y: Sd.y * Math.cos(ang), z: Sd.z * Math.cos(ang) }, T, Math.sin(ang));
          const p = add(c, o_, rad * 1.25), tq = add({ x: -Sd.x * Math.sin(ang), y: -Sd.y * Math.sin(ang), z: -Sd.z * Math.sin(ang) }, T, Math.cos(ang));
          after(Math.round(u * 3), () => {
            const roll = Math.random();
            if (roll < 0.35) piece("puff", add(p, o_, 0.2), jit(add(o_, tq, 0.5), 0.5), rnd(0.7, 1.2), rnd(1, 2.5), rnd(0.5, 0.8));
            else if (roll < 0.6) piece("fan", p, add(tq, o_, 0.5), rnd(1.0, 1.5), rnd(3, 5), rnd(0.3, 0.4));
            else piece("scatter", p, add(o_, tq, 0.4), rnd(1.0, 1.5), rnd(2, 4), rnd(0.4, 0.55));
            piece("drop", p, jit(add(o_, tq, 0.6), 0.6), rnd(0.2, 0.36), rnd(3, 6), rnd(0.45, 0.7));
            if (p.y - floorY < 1.4) { piece("crown", { x: p.x, y: floorY + 0.05, z: p.z }, { x: 0, y: 1, z: 0 }, rnd(0.8, 1.3), 0, rnd(0.3, 0.4)); if (Math.random() < 0.4) piece("lace", { x: p.x, y: floorY + 0.05, z: p.z }, o_, rnd(1.2, 2), 0, rnd(0.9, 1.3)); }
            strike(p, 1.7, base * 0.4, 5, e => { effect(e, "slowness", 30, 1); after(1, () => { if (alive(e)) hurl(e, nrm({ x: o_.x, y: 0, z: o_.z }), 0.35, 0.2); }); });
          });
        }
      }
    }
    // up: water gathering on the spear held high
    if (i >= WU && i < HIT) { const tp = { x: me.x, y: me.y + 3.2, z: me.z }; piece("puff", tp, jit({ x: 0, y: 0.4, z: 0 }, 1), rnd(0.8, 1.3), rnd(0.5, 1.5), rnd(0.3, 0.45)); piece("drop", tp, jit({ x: 0, y: 1, z: 0 }, 1.4), rnd(0.2, 0.35), rnd(2, 4), rnd(0.4, 0.6)); if (i === WU) sfx(player, "bw.el_swish", 1, 0.6); }
    // down: the cut driven into the ground before them, the water bursting up and running out along it
    if (i === HIT && wallAt !== null) {                                                // (a wall ahead: the water thrown up its face, and pouring back down)
      const wf = { x: from.x + f.x * (wallAt + 0.2), y: floorY, z: from.z + f.z * (wallAt + 0.2) }, back = { x: -f.x, y: 0, z: -f.z };
      sfx(player, "bw.el_geyser", 1, 0.8);
      for (let j = 0; j < 6; j++) after(j, () => {
        for (const sd of [-1, 1]) {
          const p = { x: wf.x + r.x * sd * rnd(0, 2.5), y: floorY + 0.3 + j * 0.7, z: wf.z + r.z * sd * rnd(0, 2.5) };
          piece("scatter", p, { x: back.x * 0.4, y: 1.4, z: back.z * 0.4 }, rnd(1.4, 2.2), rnd(3, 5), rnd(0.45, 0.6));
          piece("drop", p, jit({ x: back.x * 0.6, y: 1, z: back.z * 0.6 }, 0.8), rnd(0.25, 0.42), rnd(4, 8), rnd(0.6, 0.9));
          if (j % 2 === 0) piece("puff", p, { x: back.x, y: 0.5, z: back.z }, rnd(1.0, 1.6), rnd(1, 2.5), rnd(0.55, 0.8));
        }
        if (j % 2 === 0) elementStroke(dim, "azure", { x: wf.x + back.x * 0.6, y: floorY + 1 + j * 0.6, z: wf.z + back.z * 0.6 }, back, 1.8 + j * 0.3, 0.4, 260 * 0.45 / 0.4, rnd(0, 360), j ? "streak" : "great");
      });
      for (let j = 0; j < 10; j++) after(7 + j, () => { for (let q = 0; q < 3; q++) piece("drop", { x: wf.x + back.x * rnd(0.3, 1.5) + r.x * rnd(-2.5, 2.5), y: floorY + rnd(2, 4.5), z: wf.z + back.z * rnd(0.3, 1.5) + r.z * rnd(-2.5, 2.5) }, jit({ x: back.x * 0.3, y: -1, z: back.z * 0.3 }, 0.3), rnd(0.2, 0.36), rnd(1.5, 3), rnd(0.4, 0.6)); });
    }
    if (i === HIT) {
      if (dove) beastShock(dim, "azure", { x: dove.x, y: floorY, z: dove.z }, 6);
      sfx(player, "bw.el_splash", 1, 0.7); shake(player, 0.9, 0.4);
      const g = { x: me.x + f.x * 1.8, y: floorY + 0.1, z: me.z + f.z * 1.8 };
      elementStroke(dim, "azure", { x: me.x + f.x * 0.6, y: me.y + 1.6, z: me.z + f.z * 0.6 }, nrm({ x: r.x, y: 0, z: r.z }), 2.6, 0.35, -300 * 0.45 / 0.35, 180 + yaw, "great");
      for (let j = 0; j < 4; j++) after(j, () => {
        const p = add(g, f, j * 1.6);
        piece("crown", p, { x: 0, y: 1, z: 0 }, rnd(1.2, 1.8), 0, rnd(0.32, 0.45)); piece("lace", p, f, rnd(1.6, 2.4), 0, rnd(1.1, 1.5));
        for (const sd of [1, -1]) piece("scatter", p, { x: r.x * sd, y: 1.1, z: r.z * sd }, rnd(1.3, 2.0), rnd(3, 6), rnd(0.45, 0.6));
        for (let q = 0; q < 3; q++) piece("drop", p, jit({ x: f.x * 0.4, y: 1.2, z: f.z * 0.4 }, 1.2), rnd(0.25, 0.45), rnd(5, 9), rnd(0.6, 0.9));
        elementStroke(dim, "azure", { x: p.x, y: floorY + 0.25, z: p.z }, { x: 0, y: 1, z: 0 }, 1.4 + j * 0.4, 0.4, 260 * 0.45 / 0.4, rnd(0, 360), "streak");
        strike(p, 2.0, base * 0.8, 10, e => { effect(e, "slowness", 50, 2); after(1, () => { if (alive(e)) hurl(e, { x: f.x, z: f.z }, 0.9, 0.5); }); });
      });
    }
  });
  after(SW0 + HIT, () => { if (!alive(player)) return; const d_ = dove ?? last; finale(d_ ? { x: d_.x, y: floorY + 1.0, z: d_.z } : { x: player.location.x, y: player.location.y + 1.1, z: player.location.z }, 4.6); });   // (where the dragon comes down)

  // 5. the camera (CFG.COIL_CAMERA): the whole of it staged shot by shot as an anime sequence would be - hard cuts on
  //    the beats, tracking and orbiting between them, the lens pushed in on the impacts. Each shot gives where the eye is
  //    and what it looks at, from where things are this tick; a cut snaps there, otherwise it glides (a spring) on from
  //    where it was. Handed back at the end, or at once if the move is cut short.
  if (CFG.COIL_CAMERA !== false) {
    const KT = k => W(KN.ticks[Math.max(0, Math.min(KN.ticks.length - 1, k - KT0))].c);
    const up = (p, h) => ({ x: p.x, y: p.y + h, z: p.z });
    const at = (p, fr, rt, u) => ({ x: p.x + f.x * fr + r.x * rt, y: p.y + u, z: p.z + f.z * fr + r.z * rt });
    const mix = (a, b, w) => ({ x: a.x + (b.x - a.x) * w, y: a.y + (b.y - a.y) * w, z: a.z + (b.z - a.z) * w });
    const ez = x => { x = cl(x); return x * x * (3 - 2 * x); };
    const S = SW0;                                                                       // (the charge, in ticks from the cast)
    const shots = [
      // [from tick, cut?, spring, (k, pl, x) => [eye, look]]  - pl: the wielder's feet now; x: 0..1 through the shot
      [0, true, 0.5, (k, pl, x) => [at(pl, 2.6 - 0.6 * x, 1.5, 0.35), up(pl, 1.55)]],                                     // the stance: low, close, before them
      [7, false, 0.22, (k, pl, x) => [at(pl, -1.0 + 1.5 * x, 7.0, 2.0 + 0.6 * x), at(pl, 2.0, 0, 1.2)]],               // drawing the coil: alongside, flying with them
      [20, true, 0.5, (k, pl, x) => [W([9.5 - 1.5 * x, 6.5 - 1.0 * x, 1.0 + 2.0 * x]), W([0, 1.4, 6.5])]],            // the coil breaks: high and wide, the whole of it crashing
      [38, true, 0.3, (k, pl, x) => { const a = (-60 + 160 * x) * Math.PI / 180; return [at(pl, 6.2 * Math.sin(a), 6.2 * Math.cos(a), 1.2 + 0.8 * Math.sin(Math.PI * x)), up(pl, 1.1)]; }],     // the horizontal waves: wheeling round them
      [78, true, 0.25, (k, pl, x) => { const K = KT(k), d = nrm({ x: K.x - pl.x, y: 0, z: K.z - pl.z }), s_ = { x: -d.z, y: 0, z: d.x }, b = 3.4 - 1.0 * x;
        return [{ x: pl.x - d.x * b - s_.x * 1.1, y: pl.y + 2.1 - 0.3 * x, z: pl.z - d.z * b - s_.z * 1.1 }, up(K, 0.1)]; }],                            // the knot: over their shoulder, creeping in
      [104, true, 0.3, (k, pl, x) => [at(pl, 8.0 + 1.5 * x, 1.5, 0.6 + 0.6 * x), dhead ? mix(up(pl, 1.4), dhead, 0.45) : up(pl, 1.4)]],     // out of it: low before them, the dragon coming round behind
      [S, true, 0.35, (k, pl, x) => [at(pl, -5.0, 1.6, 2.6), dhead ? mix(at(pl, 6, 0, 1), dhead, 0.55) : at(pl, 6, 0, 1)]],                // away ahead: from behind, after it
      [S + C0 + 2, true, 0.28, (k, pl, x) => [at(pl, 3.0 + 1.0 * x, -3.6, 0.5), up(pl, 1.2)]],                                               // the spin: low and alongside, ahead of them
      [S + Math.round((C0 + C1) / 2), true, 0.3, (k, pl, x) => [at(pl, 7.5 - 2.5 * x, 0.6, 0.35), up(pl, 1.3 + 0.8 * x)]],                     // coming on: low before them, they run at the lens
      [S + MEET + 2, true, 0.35, (k, pl, x) => [at(pl, 2.4, 1.2, 0.15), dhead ? mix(up(pl, 2.6), dhead, 0.6) : up(pl, 4)]],                 // together: from the ground, up past them at it overhead
      [S + WU, true, 0.4, (k, pl, x) => [at(pl, 2.5 + 1.0 * x, 7.0, 1.6 - 0.4 * x), at(pl, 3.0, 0, 1.4 - 0.6 * x)]],                       // the dive and the cut: side on, both coming down
      [S + HIT, true, 0.6, (k, pl, x) => { const c = dove ?? at(pl, 3, 0, 0), push = 1 - 0.55 * Math.exp(-x * 9);
        return [{ x: c.x + (r.x * 6.0 - f.x * 4.5) * push, y: floorY + 1.0 + 4.0 * ez(x), z: c.z + (r.z * 6.0 - f.z * 4.5) * push }, { x: (c.x + pl.x) / 2, y: floorY + 0.8, z: (c.z + pl.z) / 2 }]; }],     // impact: pushed in hard, then away and up over it all
      [S + HIT + 34, true, 0, null],
    ];
    const free = (eye, look, ease) => { try { player.camera.setCamera("minecraft:free", ease ? { location: eye, facingLocation: look, easeOptions: { easeTime: ease, easeType: "Linear" } } : { location: eye, facingLocation: look }); } catch { /* camera API unavailable */ } };
    const release = () => { try { player.camera.clear(); } catch { /* unavailable */ } st.camOn = false; st.cineUntil = 0; };
    // walls: never inside one, never looking through one - the eye is drawn in along its line to what it looks at, to
    // just short of the first wall in the way (at once), and let back out only gently once it is clear (no popping);
    // if that leaves it all but on top of them, it goes up over their head and looks down instead
    let reach = 1;
    const clearOf = (eye, look) => {
      if (solid(look)) { const h = { x: player.location.x, y: player.location.y + 1.4, z: player.location.z }; for (let q = 0; q < 10 && solid(look); q++) look = mix(look, h, 0.2); }    // (what it looks at, itself in a wall: drawn back out toward them)
      const d = { x: eye.x - look.x, y: eye.y - look.y, z: eye.z - look.z }, L = Math.hypot(d.x, d.y, d.z) || 1;
      let free_ = 1;
      for (let t = 0.6; t <= L; t += 0.3) if (solid({ x: look.x + d.x * t / L, y: look.y + d.y * t / L, z: look.z + d.z * t / L })) { free_ = Math.max(0, (t - 0.45) / L); break; }
      reach = free_ < reach ? free_ : Math.min(free_, reach + 0.08);
      if (reach * L < 1.4) {
        const pl = player.location, over = { x: pl.x - f.x * 0.8, y: pl.y + 3.2, z: pl.z - f.z * 0.8 };
        if (!solid(over) && !solid({ x: pl.x, y: pl.y + 2.4, z: pl.z })) return [over, look];
      }
      return [mix(look, eye, reach), look];
    };
    const endK = shots[shots.length - 1][0];
    st.cineUntil = system.currentTick + endK + 2;
    let eye = null, look = null, done = false;
    for (let k = 0; k <= endK; k++) after(Math.max(1, k), () => {
      if (done) return;
      if (!alive(player) || st.cur !== cur) { done = true; release(); return; }
      let n = 0; while (n + 1 < shots.length && shots[n + 1][0] <= k) n++;
      const [k0, cut, spring, fn] = shots[n];
      if (!fn) { done = true; release(); return; }
      const x = cl((k - k0) / Math.max(1, shots[n + 1][0] - k0)), [e1, l1] = fn(k, player.location, x);
      if (k === k0 && cut) { eye = e1; look = l1; }
      else { eye = mix(eye ?? e1, e1, spring); look = mix(look ?? l1, l1, spring); }
      const [e2, l2] = clearOf(eye, look);
      free(e2, l2, k === k0 && cut ? 0 : 0.05);
      if (k === k0 && cut && (n === 2 || n === 5 || n === shots.length - 2)) { try { player.camera.fade({ fadeColor: { red: 1, green: 1, blue: 1 }, fadeTime: { fadeInTime: 0, holdTime: 0, fadeOutTime: n === shots.length - 2 ? 0.35 : 0.12 } }); } catch { /* unavailable */ } }
      if (k === S + HIT) showLines(st, system.currentTick, 10);
      if (k === S + MEET + 2 || k === S + WU) showLines(st, system.currentTick, 5);
    });
  }

  // the end of the horizontal waves: one great wave all the way round, flat, and it crashes into white all round
  function finale(c, rad) {
    if (!alive(player)) return;
    sfx(player, "bw.el_splash", 1, 0.8); sfx(player, "bw.el_wave", 1, 0.7); shake(player, 0.6, 0.35);
    const n = { x: 0, y: 1, z: 0 };
    elementStroke(dim, "azure", c, n, rad * 1.25, 0.5, 360 * 0.45 / 0.5, 0, "twin");
    elementStroke(dim, "azure", { x: c.x, y: c.y - 0.4, z: c.z }, n, rad * 1.5, 0.6, 360 * 0.4 / 0.6, 60, "great");
    for (let j = 0; j < 16; j++) {
      const a = j * Math.PI / 8 + rnd(-0.1, 0.1), o_ = { x: Math.cos(a), y: 0, z: Math.sin(a) }, p = add(c, o_, rad * 1.2), g = { x: p.x, y: floorY + 0.05, z: p.z };
      after(Math.floor(j / 3), () => {
        piece("breaker", add(p, o_, 0.3), add(o_, { x: 0, y: 0.4, z: 0 }), rnd(1.6, 2.4), rnd(1.5, 3), rnd(0.5, 0.65));
        piece("dissolve", p, { x: -o_.z, y: -0.2, z: o_.x }, rnd(2.0, 2.8), rnd(0.4, 1.0), rnd(0.55, 0.8));
        piece("scatter", p, add(o_, { x: 0, y: 0.6, z: 0 }), rnd(1.3, 2.0), rnd(2.5, 4.5), rnd(0.45, 0.6));
        piece("puff", g, jit(add(o_, { x: 0, y: 0.8, z: 0 }), 0.5), rnd(1.0, 1.6), rnd(1, 2.5), rnd(0.65, 0.9));
        piece("crown", g, { x: 0, y: 1, z: 0 }, rnd(1.1, 1.7), 0, rnd(0.32, 0.45));
        piece("lace", g, o_, rnd(1.8, 2.6), 0, rnd(1.2, 1.6));
        for (let q = 0; q < 3; q++) piece("drop", p, jit(add(o_, { x: 0, y: 1, z: 0 }), 1), rnd(0.22, 0.4), rnd(4, 8), rnd(0.6, 0.9));
      });
    }
    // beneath it: a wave running out along the ground, ring on ring, and a wall of water rearing up ahead and breaking over
    const g0 = { x: c.x, y: floorY + 0.25, z: c.z };
    for (let j = 0; j < 4; j++) after(j * 2, () => {
      elementStroke(dim, "azure", g0, { x: 0, y: 1, z: 0 }, rad * (0.7 + 0.35 * j), 0.5, 300 * 0.45 / 0.5, rnd(0, 360), j % 2 ? "great" : "twin");
      for (let q = 0; q < 10; q++) { const a = rnd(0, 6.283), o_ = { x: Math.cos(a), y: 0, z: Math.sin(a) }, gp = add(g0, o_, rad * (0.7 + 0.35 * j) * 1.2); gp.y = floorY + 0.05;
        piece("crown", gp, { x: 0, y: 1, z: 0 }, rnd(1.0, 1.6), 0, rnd(0.32, 0.45)); if (q % 2) piece("lace", gp, o_, rnd(1.6, 2.4), 0, rnd(1.1, 1.5)); if (q % 3 === 0) piece("puff", gp, add(o_, { x: 0, y: 0.7, z: 0 }), rnd(1.0, 1.6), rnd(1, 2.5), rnd(0.6, 0.8)); }
    });
    for (let j = 0; j < 3; j++) after(1 + j * 2, () => {
      const w = { x: c.x + f.x * (1.5 + j * 1.2), y: floorY + 0.3, z: c.z + f.z * (1.5 + j * 1.2) };
      elementStroke(dim, "azure", w, nrm({ x: r.x, y: 0.15, z: r.z }), rad * (0.6 + 0.15 * j), 0.45, -220 * 0.45 / 0.45, rnd(150, 210), j ? "streak" : "great");
      for (let q = 0; q < 6; q++) piece(q % 2 ? "scatter" : "drop", add(w, { x: r.x * rnd(-2, 2), y: rad * 0.7, z: r.z * rnd(-2, 2) }), { x: f.x, y: 0.6, z: f.z }, q % 2 ? rnd(1.3, 2.0) : rnd(0.25, 0.45), rnd(3, 6), rnd(0.5, 0.8));
    });
    for (let j = 0; j < 8; j++) after(4 + j, () => { for (let q = 0; q < 3; q++) { const a = rnd(0, 6.283), d = rnd(1, rad * 1.3); piece("drop", { x: c.x + Math.cos(a) * d, y: c.y + rnd(1, 2.5), z: c.z + Math.sin(a) * d }, jit({ x: 0, y: -1, z: 0 }, 0.3), rnd(0.2, 0.34), rnd(1, 2.5), rnd(0.4, 0.6)); } });
    strike(c, rad * 1.2 + 0.5, base * 1.2, 20, e => {
      effect(e, "slowness", 60, 2);
      const dx = e.location.x - c.x, dz = e.location.z - c.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 1.0, 0.45); });
    });
  }

  // the last of it breaking: one great crash of white where it ended, spray and drops thrown all round, then a rain of them
  function burst(g) {
    sfx(player, "bw.el_splash", 1, 0.7); sfx(player, "bw.el_wave", 1, 0.6); shake(player, 0.5, 0.3);
    for (let j = 0; j < 6; j++) {
      const a = j * 1.047 + rnd(-0.3, 0.3), d = { x: Math.cos(a), y: 0.3, z: Math.sin(a) };
      piece("breaker", add(g, d, 0.5), d, rnd(1.8, 2.6), rnd(2, 3.5), rnd(0.5, 0.65));
      piece("scatter", g, { x: d.x, y: rnd(0.5, 1.3), z: d.z }, rnd(1.4, 2.2), rnd(2.5, 4.5), rnd(0.45, 0.6));
    }
    for (let j = 0; j < 5; j++) { const a = rnd(0, 6.283); piece("puff", add(g, { x: Math.cos(a), y: 0, z: Math.sin(a) }, rnd(0.3, 1.2)), jit({ x: Math.cos(a), y: 0.8, z: Math.sin(a) }, 0.6), rnd(1.0, 1.7), rnd(1, 2.5), rnd(0.65, 0.9)); }
    for (let j = 0; j < 14; j++) { const a = rnd(0, 6.283); piece("drop", g, { x: Math.cos(a), y: rnd(0.4, 1.8), z: Math.sin(a) }, rnd(0.22, 0.45), rnd(4, 8), rnd(0.6, 0.95)); }
    for (let j = 0; j < 10; j++) after(3 + j, () => {
      for (let q = 0; q < 2; q++) { const a = rnd(0, 6.283), d = rnd(0.3, 3.0); piece("drop", { x: g.x + Math.cos(a) * d, y: g.y + rnd(1.0, 2.5), z: g.z + Math.sin(a) * d }, jit({ x: 0, y: -1, z: 0 }, 0.3), rnd(0.2, 0.36), rnd(1, 2.5), rnd(0.35, 0.55)); }
    });
    strike(g, 3.2, base * 1.4, 20, e => {
      effect(e, "slowness", 60, 2);
      const dx = e.location.x - g.x, dz = e.location.z - g.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 0.9, 0.4); });
    });
  }
}
