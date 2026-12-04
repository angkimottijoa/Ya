// The Azure Spear's sneak + attack: the spear's point draws water round the wielder as they fly, it turns, and then
// breaks like a wave (the model: bw:azure_coil, tools/coil3d.py). This throws its foam: glassy drops, white clumps, torn fans
// and spray, each where the coil is at that tick and as it is moving then - torn off its running head, flung off its
// turning rims and breaking off them as white crests, and crashing into white all along it as it breaks like a wave.
import { MolangVariableMap } from "@minecraft/server";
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
  const W = v => ({ x: o.x + r.x * v[0] + f.x * v[2], y: o.y + v[1], z: o.z + r.z * v[0] + f.z * v[2] });      // (right, up, forward) -> the world
  const D = v => ({ x: r.x * v[0] + f.x * v[2], y: v[1], z: r.z * v[0] + f.z * v[2] });
  let coil = null;
  try { coil = dim.spawnEntity("bw:azure_coil", o); coil.teleport(o, { rotation: { x: 0, y: player.getRotation().y } }); coil.setProperty("bw:yaw", player.getRotation().y); } catch { /* (no coil, or an older pack) */ }
  after(Math.ceil(COIL.end * 20) + 2, () => { try { if (alive(coil)) coil.remove(); } catch { /* gone */ } });
  // the wielder flies it: carried on through the air at the middle of the rings, the spear's point wheeling round them and
  // the water left behind where it has been - stopping short if a wall is in the way, then coming down slowly
  const solid = q => { try { const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y), z: Math.floor(q.z) }); return !!b && !b.isAir && !b.isLiquid; } catch { return false; } };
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
  const KN = COIL.knot, KT0 = Math.round(KN.t0 * 20), Kw = W(KN.at), Hw = W(KN.hub), RK = KN.rk;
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
    // the ball: foam churning round it, drops flung off as it turns, a haze about it
    const n = Math.round(2 + 3 * grow);
    for (let j = 0; j < n; j++) {
      const u = rnd(-1, 1), q = rnd(0, 6.283), o_ = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u, z: Math.sqrt(1 - u * u) * Math.sin(q) }, P = add(Kw, o_, rnd(0.9, 1.3));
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
  let dragon = null, dprev = null, dhead = null, dway = null, dstep = 0, emerge = 0, dsz = 0.35, dpitch = 0, dgape = 0.7;     // (it comes out small and grows as it goes)
  const onRing = deg => { const a = deg * Math.PI / 180, c = Math.cos(a), sn = Math.sin(a); return { x: Hw.x + (f.x * c + r.x * sn) * RK, y: Hw.y - 0.2, z: Hw.z + (f.z * c + r.z * sn) * RK }; };
  // its path: where its head has been (arc length along, and heading, turning counter-clockwise seen from above as +)
  // - the body is bent to lie along it, joint by joint, so whatever is still coming out of the knot keeps to the way the
  //   head went round, and only straightens as the head's way does
  const hist = []; const SEGS = 46;
  const histAt = sAt => {                                                   // (heading and place at arc length sAt, between the records)
    if (!hist.length) return null;
    if (sAt <= hist[0].s) return hist[0];
    for (let j = hist.length - 1; j > 0; j--) if (hist[j - 1].s <= sAt) {
      const a = hist[j - 1], b = hist[j], q = (sAt - a.s) / Math.max(1e-6, b.s - a.s);
      return { s: sAt, th: a.th + (b.th - a.th) * q, p: { x: a.p.x + (b.p.x - a.p.x) * q, y: a.p.y + (b.p.y - a.p.y) * q, z: a.p.z + (b.p.z - a.p.z) * q } };
    }
    return hist[hist.length - 1];
  };
  const bendAt = back => {                                                  // (degrees a joint, `back` blocks behind the head)
    const L = hist[hist.length - 1].s, h = 0.7, span = L - hist[0].s;
    if (span < 0.3) return 0;
    const at = Math.min(back, Math.max(0, span - h)), sA = Math.max(hist[0].s, L - at - h), sB = Math.min(L, L - at + h);   // (beyond where it has been: still inside the knot, bent as it first came)
    const k = (histAt(sB).th - histAt(sA).th) / (sB - sA);                  // (radians a block)
    return Math.max(-30, Math.min(30, k * 0.5625 * dsz * 57.3));
  };
  const steer = (p, coil, sway) => {
    const d = dprev ? { x: p.x - dprev.x, y: p.y - dprev.y, z: p.z - dprev.z } : { x: -f.x - r.x * 0.5, y: 0, z: -f.z - r.z * 0.5 }, hl = Math.hypot(d.x, d.z) || 1;
    if (dprev && hl < 0.02) return;
    if (dprev && emerge < 99) { emerge += Math.hypot(d.x, d.y, d.z) / (0.5625 * dsz); if (emerge > 48) emerge = 99; }   // (its body through the gate as far as its head has gone: no more, no less)
    if (dprev) {
      const rr = d.x * r.x + d.z * r.z, ff = d.x * f.x + d.z * f.z; let th = Math.atan2(ff, rr), ds = Math.hypot(d.x, d.y, d.z);
      if (hist.length) { const t0 = hist[hist.length - 1].th; while (th - t0 > Math.PI) th -= 2 * Math.PI; while (th - t0 < -Math.PI) th += 2 * Math.PI; }
      if (!hist.length) hist.push({ s: 0, th, p: dprev });
      hist.push({ s: hist[hist.length - 1].s + ds, th, p });
    }
    if (dprev) dstep = Math.hypot(d.x, d.y, d.z);
    dprev = p; dhead = p; dway = { x: d.x / (Math.hypot(d.x, d.y, d.z) || 1), y: d.y / (Math.hypot(d.x, d.y, d.z) || 1), z: d.z / (Math.hypot(d.x, d.y, d.z) || 1) };
    if (!dragon) return;
    try {
      dragon.teleport(p, { rotation: { x: 0, y: Math.atan2(-d.x / hl, d.z / hl) * 180 / Math.PI } });
      dpitch += (Math.max(-14, Math.min(14, -Math.atan2(d.y, hl) * 57)) - dpitch) * 0.3;      // (a gentle tilt, eased: never a plunge)
      dragon.setProperty("bw:pitch", dpitch); dragon.setProperty("bw:gape", dgape); dragon.setProperty("bw:coil", 0); dragon.setProperty("bw:flat", 1);
      if (hist.length > 1) for (let j = 0; j < 7; j++) dragon.setProperty(`bw:k${j}`, bendAt(j * SEGS / 6 * 0.5625 * dsz) * CFG.DRAGON_COIL);
      else for (let j = 0; j < 7; j++) dragon.setProperty(`bw:k${j}`, coil * CFG.DRAGON_COIL);
      dragon.setProperty("bw:emerge", Math.min(99, emerge)); dragon.setProperty("bw:sway", sway); dragon.setProperty("bw:size", dsz);
    } catch { /* gone */ }
  };
  const gone = () => { try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ } dragon = null; };
  after(E0, () => {
    if (!live()) return;
    const p = onRing(300); emerge = 0.3;
    dsz = 0.35;
    try { dragon = dim.spawnEntity("bw:azure_dragon", p); dragon.setProperty("bw:size", dsz); dragon.setProperty("bw:gape", dgape); } catch { dragon = null; }
    dprev = null; steer(p, 10 * dsz, 0.15);
    sfx(player, "bw.el_roar", 1, 0.9); sfx(player, "bw.el_geyser", 0.8, 0.8); shake(player, 0.6, 0.4);
    for (let j = 0; j < 10; j++) { const u = rnd(-1, 1), q = rnd(0, 6.283), d = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u, z: Math.sqrt(1 - u * u) * Math.sin(q) }; piece(j % 2 ? "scatter" : "drop", add(Kw, d, 0.9), d, j % 2 ? rnd(1.0, 1.6) : rnd(0.25, 0.4), rnd(4, 7), rnd(0.4, 0.6)); }
  });
  after(SW0 + SWN + 30, gone);
  // round behind the wielder: its body pours out of the knot after its head, along the ring - so far through as its head has gone
  for (let k = 1; k <= EC; k++) after(E0 + k, () => {
    if (!dragon) return;
    const deg = 300 - 210 * Math.pow(k / EC, 1.3); dsz = 0.35 + 0.16 * k / EC;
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

  // 4. the charge: the wielder and the dragon on ahead together at a tremendous speed - the dragon out in front, weaving
  //    a little and rising and falling as it swims - and the water rushing on with them: waves curling up off both sides
  //    of their way, rings of it wheeling round them, a wave running along the ground beneath; at the end of it the
  //    dragon crashes down ahead into one great wave, and is gone
  const sm = x => x * x * (3 - 2 * x);
  // where its tail is still coming through: water turning there, out of which its body pours
  const gate = g => {
    for (let j = 0; j < 3; j++) {
      const q = rnd(0, 6.283), o_ = { x: Math.cos(q) * r.x + Math.sin(q) * 0, y: Math.sin(q), z: Math.cos(q) * r.z }, P = add(g, o_, rnd(0.6, 1.0));
      const tg = { x: -Math.sin(q) * r.x, y: Math.cos(q), z: -Math.sin(q) * r.z };
      piece(["dissolve", "puff", "mist"][j], P, tg, rnd(1.0, 1.6), rnd(0.5, 1.5), rnd(0.3, 0.45));
    }
    piece("drop", g, jit({ x: 0, y: 0.7, z: 0 }, 1.2), rnd(0.2, 0.35), rnd(3, 6), rnd(0.4, 0.6));
  };
  let from = null, last = null;
  for (let i = 0; i <= SWN; i++) after(SW0 + i, () => {
    if (!alive(player) || st.cur !== cur) return;
    const x = i / SWN;
    if (!from) from = { ...player.location };
    const D = 40 * (0.3 * x + 0.7 * (1 - Math.pow(1 - x, 1.6))), dn = Math.max(0, from.y - floorY - 0.2) * sm(x);   // (on at speed to the end; down to the ground at a shallow slant)
    const feet = { x: from.x + f.x * D, y: from.y - dn, z: from.z + f.z * D };
    if (flying && !solid(feet) && !solid({ x: feet.x, y: feet.y + 1.8, z: feet.z })) { try { player.teleport(feet, { keepVelocity: false, rotation: { x: player.getRotation().x, y: yaw } }); } catch { /* */ } } else flying = false;
    const me = player.location, c = { x: me.x, y: me.y + 1.1, z: me.z };
    if (dragon) {
      dsz = 0.55 + 0.5 * sm(Math.min(1, x * 1.15)); dgape = x < 0.3 ? 0.7 * (1 - x / 0.3) : x > 0.7 ? Math.min(1, (x - 0.7) / 0.25) : 0;   // (jaws shut as it runs; wide open as it comes down on the end)
      // (straight on from where it came round on the ring, at the wielder's right and heading on ahead: one long easy
      //  curve in toward the line of the charge, out in front - the way it was turning round them, only opening out)
      const lead = 3.7 * sm(Math.min(1, x * 2.2)), lat = RK * (1 - sm(Math.min(1, x * 1.6))) + 0.3 * Math.sin(Math.PI * x);
      const goal = { x: me.x + f.x * lead + r.x * lat, y: me.y + 1.05 + 0.4 * Math.sin(Math.PI * x), z: me.z + f.z * lead + r.z * lat };
      // (it keeps its way: each step carries on as the last went and only bends partway toward where it is going, so the
      //  turn from the ring opens out smoothly, with no corner in it)
      if (dprev && dway && dstep > 0) { const pr = add(dprev, dway, dstep); steer(add(pr, { x: goal.x - pr.x, y: goal.y - pr.y, z: goal.z - pr.z }, 0.35), 0, 0.25); }
      else steer(goal, 0, 0.25);
    }
    const hd = dhead ?? add(c, f, 3), back = { x: -f.x, y: 0, z: -f.z };
    if (dragon && emerge < 99 && hist.length) { const g = histAt(hist[hist.length - 1].s - emerge * 0.5625 * dsz); if (g) gate(g.p); }   // (where its tail still comes out: back along its way, at the knot)
    last = hd;
    // off the dragon's head: spray and drops streaming back, and it strikes
    for (let q = 0; q < 2; q++) piece(q ? "scatter" : "puff", add(hd, { x: rnd(-0.7, 0.7), y: rnd(-0.5, 0.5), z: rnd(-0.7, 0.7) }), jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(1.0, 1.6), rnd(2, 5), rnd(0.4, 0.6));
    piece("drop", hd, jit(add(back, { x: 0, y: 0.6, z: 0 }), 1.2), rnd(0.25, 0.4), rnd(5, 9), rnd(0.5, 0.8));
    strike(hd, 2.6, base * 0.6, 6, e => { effect(e, "slowness", 40, 1); after(1, () => { if (alive(e)) hurl(e, { x: f.x, z: f.z }, 1.1, 0.45); }); });
    strike(c, 2.2, base * 0.35, 6, e => effect(e, "slowness", 30, 1));
    const rot = () => rnd(0, 360);
    // waves curling up off both sides of the way, rolling on with them
    if (i % 2 === 0) for (const sd of [1, -1]) {
      const n = nrm({ x: r.x * sd + f.x * rnd(-0.15, 0.15), y: rnd(-0.25, 0.1), z: r.z * sd + f.z * rnd(-0.15, 0.15) }), cc = { x: c.x + r.x * sd * rnd(1.4, 2.0) + f.x * rnd(0.5, 2.5), y: c.y + rnd(-0.6, 0.2), z: c.z + r.z * sd * rnd(1.4, 2.0) + f.z * rnd(0.5, 2.5) };
      elementStroke(dim, "azure", cc, n, rnd(1.7, 2.5), 0.35, 230 * 0.45 / 0.35 * sd, rot(), ["cut", "streak", "mosaic"][(i / 2 + (sd > 0 ? 0 : 1)) % 3]);
      piece("scatter", add(cc, { x: 0, y: 1.2, z: 0 }), add(back, { x: r.x * sd, y: 0.8, z: r.z * sd }, 0.6), rnd(1.0, 1.5), rnd(2, 4), rnd(0.4, 0.55));
    }
    // rings of water wheeling round the two of them
    if (i % 4 === 1) elementStroke(dim, "azure", add(c, f, rnd(0.5, 1.5)), nrm({ x: f.x + rnd(-0.2, 0.2), y: rnd(-0.2, 0.2), z: f.z + rnd(-0.2, 0.2) }), rnd(2.3, 2.9), 0.4, 300 * 0.45 / 0.4, rot(), i % 8 === 1 ? "twin" : "streak");
    // and a wave running along the ground beneath them
    if (i % 2 === 1 && me.y - floorY < 6) {
      const g = { x: me.x + f.x * 1.5, y: floorY + 0.25, z: me.z + f.z * 1.5 };
      elementStroke(dim, "azure", g, { x: 0, y: 1, z: 0 }, rnd(1.8, 2.4), 0.4, 200 * 0.45 / 0.4, rot(), "streak");
      for (const sd of [1, -1]) {
        const gp = { x: g.x + r.x * sd * rnd(1.0, 2.2), y: floorY + 0.05, z: g.z + r.z * sd * rnd(1.0, 2.2) };
        piece("crown", gp, { x: 0, y: 1, z: 0 }, rnd(0.8, 1.3), 0, rnd(0.3, 0.4));
        if (Math.random() < 0.5) piece("lace", gp, { x: r.x * sd, y: 0, z: r.z * sd }, rnd(1.2, 2), 0, rnd(0.9, 1.3));
        piece("drop", gp, { x: r.x * sd - f.x * 0.5, y: 1.2, z: r.z * sd - f.z * 0.5 }, rnd(0.25, 0.4), rnd(4, 7), rnd(0.5, 0.7));
      }
    }
    if (i % 3 === 0) sfx(player, "bw.el_swish", 0.8, 0.8 + x * 0.4);
    if (i % 5 === 0) sfx(player, "bw.el_wave", 0.8, 1.0 + x * 0.2);
  });
  after(SW0 + SWN + 1, () => { if (!alive(player)) return; finale(last ?? { x: player.location.x, y: player.location.y + 1.1, z: player.location.z }, 4.6); gone(); });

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
