// The Azure Spear's sneak + attack: the spear's point draws water round the wielder as they fly, it turns, and then
// breaks like a wave (the model: bw:azure_coil, tools/coil3d.py). This throws its foam: glassy drops, white clumps, torn fans
// and spray, each where the coil is at that tick and as it is moving then - torn off its running head, flung off its
// turning rims and breaking off them as white crests, and crashing into white all along it as it breaks like a wave.
import { MolangVariableMap } from "@minecraft/server";
import { COIL } from "./coil_data.js";
import { alive, facing, rightOf, after, sfx, shake, effect, hurl } from "./util.js";

const V = { crown: 3, fan: 3, chunk: 3, beads: 3, mist: 2, lace: 2, drop: 6, puff: 6, scatter: 4 };
const W8 = { main: 1, second: 0.7, thread: 0.4 };            // (how much each strand throws)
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
  effect(player, "slow_falling", COIL.rider.length + 50, 0); effect(player, "resistance", COIL.rider.length + 50, 4);
  for (let k = 1; k < COIL.rider.length; k++) after(k, () => {
    if (!flying || !alive(player) || st.cur !== cur) { flying = false; return; }
    const c = W(COIL.rider[k]), feet = { x: c.x, y: c.y - 1.0, z: c.z };
    if (solid(feet) || solid({ x: feet.x, y: feet.y + 1.8, z: feet.z })) { flying = false; return; }
    try { player.teleport(feet, { keepVelocity: false, rotation: { x: player.getRotation().x, y: yaw } }); } catch { flying = false; }
  });

  const piece = (kind, p, d, size, speed, life) => {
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
    const T = S.ticks[k].p, n = T.length - 1, x = Math.min(Math.max(s, 0), 1) * n, i = Math.min(n - 1, Math.floor(x)), q = x - i;
    const L = j => { const a = S.ticks[j].p[i], b = S.ticks[j].p[i + 1]; return a.map((c, m) => c + (b[m] - c) * q); };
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
    tick = k; const t = k / 20, run = t < PH.th + 0.04, brk = t >= PH.drain[0], hold = !run && !brk;
    for (const [name, S] of Object.entries(COIL.strands)) {
      const T = S.ticks[k], w = W8[name], lo = T.lo, hi = Math.min(T.hi, 1);
      if (hi - lo < 0.02) continue;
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
        if (name === "main") strike(P, 1.8, base * 0.5, 6, e => effect(e, "slowness", 30, 1));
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
      // waves breaking off it as it turns: now and then a white crest curls over off the outside of a ring
      if ((run || hold) && Math.random() < (hold ? 0.45 : 0.25) * w) {
        const Q = sample(S, k, rnd(lo, hi)), P = W(Q.p), out = D(Q.out);
        if (P.y > floorY + 0.3) piece("breaker", add(P, out, 0.3), jit(add(out, { x: 0, y: 0.3, z: 0 }), 0.3), rnd(1.0, 1.6) * (0.6 + 0.4 * w), rnd(0.8, 1.8), rnd(0.4, 0.55));
      }
      // spinning, the coils batter whoever stands in them
      if (hold && name === "main" && k % 4 === 0) for (let j = 0; j < 4; j++) {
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
          if (name === "main") strike(P, 1.9, base * 0.7, 10, e => { effect(e, "slowness", 40, 1); const d = nrm({ x: out.x, y: 0, z: out.z }); after(1, () => { if (alive(e)) hurl(e, d, 0.6, 0.35); }); });
        }
        if (name === "main" && k % 3 === 0) sfx(player, "bw.el_wave", 0.7, 0.8 + Math.random() * 0.3);
        if (name === "main" && S.ticks[k - 1].lo < 0.97 && T.lo >= 0.97) burst(W(sample(S, k, 1).p));
      }
    }
  });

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
