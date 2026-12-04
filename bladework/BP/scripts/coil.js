// The Azure Spear's sneak + attack: the spear's point draws water round the wielder as they fly, it turns, and then
// breaks like a wave (the model: bw:azure_coil, tools/coil3d.py). This throws its foam: glassy drops, white clumps, torn fans
// and spray, each where the coil is at that tick and as it is moving then - torn off its running head, flung off its
// turning rims and breaking off them as white crests, and crashing into white all along it as it breaks like a wave.
import { MolangVariableMap } from "@minecraft/server";
import { COIL } from "./coil_data.js";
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

  // 3b. the horizontal waves, all drawn, gather round the spear's blade (coil3d.GATH): ring on ring closing in on the
  //     point into one tight knot of water turning there (the model) - spray and foam churning round it, drops flung
  //     off its rims as it turns; then it bursts (coil3d.BURST), its strands flung out and unwinding on ahead, and out of
  //     it the dragon comes (bw:azure_dragon) and charges, the wielder with it, the water rushing on with them
  const G = COIL.h.gather, G0 = Math.round(G[0] * 20), GN = Math.round(G[1] * 20), B0 = Math.round(COIL.h.burst[0] * 20);
  after(G0, () => { if (alive(player) && st.cur === cur) { sfx(player, "bw.el_wave", 1, 0.6); sfx(player, "bw.el_swish", 1, 0.6); } });
  for (let i = 0; i < B0 - G0; i++) after(G0 + i, () => {
    if (!alive(player) || st.cur !== cur) return;
    const me = player.location, a = (COIL.h.psi0) * Math.PI / 180, tip = { x: me.x + (r.x * Math.cos(a) + f.x * Math.sin(a)) * 2.1, y: me.y + 1.25, z: me.z + (r.z * Math.cos(a) + f.z * Math.sin(a)) * 2.1 };
    // the mass on the blade: churning water and foam round the point, growing as it gathers
    const grow = Math.min(1, i / GN), n = Math.round(2 + 4 * grow);
    for (let j = 0; j < n; j++) {
      const q = Math.random() * 6.283, rr = rnd(0.2, 0.6 + 0.9 * grow), off = { x: Math.cos(q) * rr, y: rnd(-0.4, 0.4) * (0.5 + grow), z: Math.sin(q) * rr }, P = add(tip, off);
      const tg = { x: -Math.sin(q), y: 0, z: Math.cos(q) }, roll = Math.random();
      if (roll < 0.3) piece("dissolve", P, tg, rnd(1.2, 2.0) * (0.6 + 0.6 * grow), rnd(0.5, 1.5), rnd(0.3, 0.45));
      else if (roll < 0.55) piece("puff", P, jit(tg, 0.5), rnd(0.7, 1.3) * (0.6 + 0.6 * grow), rnd(0.5, 1.5), rnd(0.35, 0.5));
      else if (roll < 0.8) piece("scatter", P, jit(off, 0.6), rnd(0.9, 1.5), rnd(1, 2.5), rnd(0.35, 0.5));
      else piece("drop", P, jit(add(tg, off), 0.6), rnd(0.2, 0.36), rnd(2, 5), rnd(0.4, 0.6));
    }
    if (i % 3 === 0) sfx(player, "bw.el_bubble", 0.6, 0.7 + grow * 0.3);
  });
  // the burst: the knot flung apart all round in a great splash of white, and the dragon born out of it
  let dragon = null, dsize = 0.3, dprev = null, knotAt = null;
  const steer = (p, grow) => {
    const d = dprev ? { x: p.x - dprev.x, y: p.y - dprev.y, z: p.z - dprev.z } : { x: f.x, y: 0, z: f.z }, hl = Math.hypot(d.x, d.z) || 1; dprev = p;
    if (!dragon) return;
    try {
      dragon.teleport(p, { rotation: { x: 0, y: Math.atan2(-d.x / hl, d.z / hl) * 180 / Math.PI } });
      dragon.setProperty("bw:pitch", Math.max(-50, Math.min(50, -Math.atan2(d.y, hl) * 57))); dragon.setProperty("bw:size", grow);
    } catch { /* gone */ }
  };
  after(B0, () => {
    if (!alive(player) || st.cur !== cur) return;
    const me = player.location, a = (COIL.h.psi0) * Math.PI / 180; knotAt = { x: me.x + (r.x * Math.cos(a) + f.x * Math.sin(a)) * 2.1, y: me.y + 1.25, z: me.z + (r.z * Math.cos(a) + f.z * Math.sin(a)) * 2.1 };
    sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.el_wave", 1, 0.5); sfx(player, "bw.el_roar", 1, 0.9); shake(player, 0.8, 0.4);
    for (let j = 0; j < 26; j++) {
      const u = rnd(-1, 1), q = rnd(0, 6.283), d = { x: Math.sqrt(1 - u * u) * Math.cos(q), y: u * 0.7, z: Math.sqrt(1 - u * u) * Math.sin(q) }, roll = Math.random();
      if (roll < 0.3) piece("dissolve", add(knotAt, d, 0.6), { x: -d.z, y: 0, z: d.x }, rnd(1.6, 2.6), rnd(4, 8), rnd(0.4, 0.6));
      else if (roll < 0.55) piece("scatter", knotAt, d, rnd(1.3, 2.0), rnd(5, 9), rnd(0.4, 0.55));
      else if (roll < 0.75) piece("puff", add(knotAt, d, 0.4), d, rnd(1.0, 1.6), rnd(3, 6), rnd(0.5, 0.7));
      else piece("drop", knotAt, d, rnd(0.25, 0.45), rnd(7, 12), rnd(0.5, 0.8));
    }
    for (let j = 0; j < 3; j++) elementStroke(dim, "azure", knotAt, nrm({ x: rnd(-0.6, 0.6), y: 1, z: rnd(-0.6, 0.6) }), rnd(3.2, 4.4), 0.5, 360 * 0.45 / 0.5, j * 120, j ? "streak" : "great");
    try { dragon = dim.spawnEntity("bw:azure_dragon", knotAt); dragon.setProperty("bw:sway", 1.1); dragon.setProperty("bw:gape", 0.6); } catch { dragon = null; }
    dprev = null; steer(knotAt, dsize);
  });
  // out of the knot, before the charge: it rears up out of the unwinding water and turns on ahead, growing
  for (let i = 1; i < SW0 - B0; i++) after(B0 + i, () => {
    if (!dragon || !knotAt) return;
    const v = i / (SW0 - B0); dsize = 0.3 + 0.5 * v;
    steer({ x: knotAt.x + f.x * 2.5 * v + r.x * 1.2 * Math.sin(Math.PI * v), y: knotAt.y + 1.4 * Math.sin(Math.PI * v * 0.8), z: knotAt.z + f.z * 2.5 * v + r.z * 1.2 * Math.sin(Math.PI * v) }, dsize);
  });
  after(SW0 + SWN + 12, () => { try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ } dragon = null; });

  // 4. the horizontal waves (횡 물결): as the coil breaks behind, the wielder goes on spinning flat in the air where it
  //    ended, drifting on and down, the spear's point sweeping round level (coilpose.spin_angle), and lays wave after
  //    wave of water flat round them - each starting where the point is, tilted a little this way and that, wider and
  //    closer together as it goes on, with a second layer of them toward the end - each throwing its foam and spray and
  //    striking what it passes; at the last, one great wave all the way round, crashing into white
  const spinAt = x => (720 * x + 120 * x * x + COIL.h.psi0) * Math.PI / 180;     // (where the point is, from the wielder's right toward their front)
  const flat = a => ({ x: r.x * Math.cos(a) + f.x * Math.sin(a), y: 0, z: r.z * Math.cos(a) + f.z * Math.sin(a) });
  const yawR = yaw * Math.PI / 180;
  let from = null, nextWave = 0, wave = 0;
  for (let i = 0; i <= SWN; i++) after(SW0 + i, () => {
    if (!alive(player) || st.cur !== cur) return;
    const x = i / SWN, sx = i / 20 - 0.06;
    if (!from) from = { ...player.location };
    // the charge: on ahead at a tremendous speed alongside the dragon, coming down to the ground as it ends
    const D = 26 * (1 - Math.pow(1 - x, 1.7)), dn = Math.max(0, from.y - floorY - 0.2) * x * x;
    const feet = { x: from.x + f.x * D, y: from.y - dn, z: from.z + f.z * D };
    if (dragon) {                                                        // (its head out ahead, weaving a little and rising and falling as it swims, not jerking)
      dsize = Math.min(1.0, dsize + 0.02);
      steer({ x: feet.x + f.x * 3.2 + r.x * 1.3 * Math.sin(2 * Math.PI * 0.9 * x), y: feet.y + 1.2 + 0.9 * Math.sin(Math.PI * x) - 0.6 * x * x, z: feet.z + f.z * 3.2 + r.z * 1.3 * Math.sin(2 * Math.PI * 0.9 * x) }, dsize);
      if (dprev) {
        const hd = dprev, back = { x: -f.x, y: 0, z: -f.z };
        for (let q = 0; q < 2; q++) piece(q ? "scatter" : "puff", add(hd, { x: rnd(-0.8, 0.8), y: rnd(-0.6, 0.6), z: rnd(-0.8, 0.8) }), jit(add(back, { x: 0, y: 0.3, z: 0 }), 0.8), rnd(1.0, 1.6), rnd(2, 5), rnd(0.4, 0.6));
        piece("drop", hd, jit(add(back, { x: 0, y: 0.6, z: 0 }), 1.2), rnd(0.25, 0.4), rnd(5, 9), rnd(0.5, 0.8));
        if (i % 2 === 0) elementStroke(dim, "azure", add(hd, back, 1.5), { x: r.x, y: 0, z: r.z }, rnd(2.4, 3.2), 0.45, 300 * 0.45 / 0.45, rnd(0, 360), "streak");   // (the water rushing on with it)
        strike(hd, 2.6, base * 0.6, 6, e => { effect(e, "slowness", 40, 1); after(1, () => { if (alive(e)) hurl(e, { x: f.x, z: f.z }, 1.1, 0.45); }); });
        if (i % 4 === 0) sfx(player, "bw.el_wave", 0.8, 1.1);
      }
    }
    if (flying && !solid(feet) && !solid({ x: feet.x, y: feet.y + 1.8, z: feet.z })) { try { player.teleport(feet, { keepVelocity: false, rotation: { x: player.getRotation().x, y: yaw } }); } catch { /* */ } } else flying = false;
    const me = player.location, c = { x: me.x, y: me.y + 1.45, z: me.z }, a = spinAt(Math.max(0, sx)), tip = add(c, flat(a), 1.5);
    // all the while: drops and spray flung off the point as it whirls, foam torn off it
    const tg = flat(a + Math.PI / 2);
    for (let q = 0; q < 1 + (i % 2); q++) piece("drop", tip, jit(add(tg, flat(a), 0.5), 0.4), rnd(0.2, 0.36), rnd(4, 7), rnd(0.4, 0.65));
    if (Math.random() < 0.5) piece("scatter", tip, add(tg, flat(a), 0.4), rnd(0.9, 1.4), rnd(2, 3.5), rnd(0.4, 0.55));
    if (Math.random() < 0.25) piece("puff", tip, jit(add(flat(a), { x: 0, y: 0.3, z: 0 }), 0.4), rnd(0.6, 1.0), rnd(1, 2), rnd(0.5, 0.7));
    if (i % 2 === 0) strike(tip, 1.4, base * 0.25, 6);
    if (i < nextWave || i > SWN - 4) return;
    nextWave = i + Math.max(3, Math.round(6 - 3 * x)); wave++;
    // a wave: flat round the wielder, a little tilted, starting at the point
    const big = wave % 4 === 0, sweep = big ? 360 : 250, rad = 3.0 + 1.6 * x + (big ? 0.5 : 0) + rnd(-0.2, 0.2);
    const ta = rnd(-1, 1) * (0.12 + 0.18 * x), tb = rnd(0, 6.283);
    const n = nrm({ x: Math.cos(tb) * Math.sin(ta), y: 1, z: Math.sin(tb) * Math.sin(ta) });
    const S0 = flat(a), Sd = nrm(add(S0, n, -(S0.x * n.x + S0.z * n.z))), T = nrm({ x: n.y * Sd.z - n.z * Sd.y, y: n.z * Sd.x - n.x * Sd.z, z: n.x * Sd.y - n.y * Sd.x });
    const life = (sweep > 300 ? 6 : 3) / 20 + 0.2, rot = -(yawR + a) * 180 / Math.PI;
    elementStroke(dim, "azure", c, n, rad * 1.04 * 1.2, life, sweep * 0.45 / life, rot, big ? "twin" : ["cut", "mosaic", "streak"][wave % 3]);
    if (x > 0.45 && wave % 2 === 1) {                                   // (toward the end, a second wave laid with it, wider, tilted the other way)
      const n2 = nrm({ x: -n.x * 1.6, y: 1, z: -n.z * 1.6 }), c2 = { x: c.x, y: c.y - 0.3, z: c.z };
      after(1, () => elementStroke(dim, "azure", c2, n2, rad * 1.35 * 1.2, life * 1.1, sweep * 0.42 / life, rot + 40, "streak"));
    }
    sfx(player, "bw.el_swish", 0.9, 0.8 + x * 0.4); if (wave % 2 === 0) sfx(player, "bw.el_wave", 0.6, 1.0 + x * 0.2);
    // along it, as it is laid down: foam and spray off its outer edge, breaking crests, and it strikes all round
    const turn = sweep * Math.PI / 180, m = Math.round(8 + 6 * x);
    for (let j = 0; j < m; j++) {
      const u = (j + Math.random()) / m, ang = turn * u, o_ = add({ x: Sd.x * Math.cos(ang), y: Sd.y * Math.cos(ang), z: Sd.z * Math.cos(ang) }, T, Math.sin(ang));
      const p = add(c, o_, rad * 1.2), tq = add({ x: -Sd.x * Math.sin(ang), y: -Sd.y * Math.sin(ang), z: -Sd.z * Math.sin(ang) }, T, Math.cos(ang));
      after(Math.round(u * 4), () => {
        const roll = Math.random();
        if (roll < 0.3) piece("breaker", add(p, o_, 0.2), jit(add(o_, { x: 0, y: 0.3, z: 0 }), 0.3), rnd(1.1, 1.7), rnd(1, 2.2), rnd(0.4, 0.55));
        else if (roll < 0.55) piece("puff", add(p, o_, 0.2), jit(add(o_, tq, 0.5), 0.5), rnd(0.7, 1.2), rnd(1, 2.5), rnd(0.5, 0.8));
        else if (roll < 0.75) piece("fan", p, add(tq, o_, 0.5), rnd(1.0, 1.5), rnd(3, 5), rnd(0.3, 0.4));
        else piece("scatter", p, add(o_, tq, 0.4), rnd(1.0, 1.5), rnd(2, 4), rnd(0.4, 0.55));
        piece("drop", p, jit(add(o_, tq, 0.6), 0.6), rnd(0.2, 0.36), rnd(3, 6), rnd(0.45, 0.7));
        if (p.y - floorY < 1.4) { piece("crown", { x: p.x, y: floorY + 0.05, z: p.z }, { x: 0, y: 1, z: 0 }, rnd(0.8, 1.3), 0, rnd(0.3, 0.4)); if (Math.random() < 0.4) piece("lace", { x: p.x, y: floorY + 0.05, z: p.z }, o_, rnd(1.2, 2), 0, rnd(0.9, 1.3)); }
        strike(p, 1.7, base * 0.4, 5, e => { effect(e, "slowness", 30, 1); after(1, () => { if (alive(e)) hurl(e, nrm({ x: o_.x, y: 0, z: o_.z }), 0.35, 0.2); }); });
      });
    }
    if (i + Math.max(3, Math.round(6 - 3 * x)) > SWN - 4) after(5, () => { finale(dprev && dragon ? dprev : c, 5.2); try { if (alive(dragon)) dragon.remove(); } catch { /* gone */ } dragon = null; });   // (the last of them: the dragon crashes and is gone)
  });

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
