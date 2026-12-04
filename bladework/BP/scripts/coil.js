// The Azure Spear's sneak + attack: water coils round the dash, turns, lifts, draws in on itself and is driven into
// the ground (the model: bw:azure_coil, tools/coil3d.py). This throws its foam: glassy drops, white clumps, torn fans
// and spray, each where the coil is at that tick and as it is moving then - torn off its running head, flung off its
// turning rims, falling as it lifts, and bursting up where it strikes the ground.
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
  try { coil = dim.spawnEntity("bw:azure_coil", o); coil.teleport(o, { rotation: { x: 0, y: player.getRotation().y } }); } catch { coil = null; }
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

  const PH = COIL.ph, hitAt = new Map(), entered = {}, impact = { at: null }; let tick = 0;
  const strike = (p, rad, dmg, gap, then) => {
    for (const e of h.near(p, rad)) {
      if ((hitAt.get(e.id) ?? -99) > tick - gap) continue;
      hitAt.set(e.id, tick); h.deal(e, dmg); if (then) then(e);
    }
  };

  const END = Math.round(COIL.end * 20);
  for (let k = 1; k <= END; k++) after(k, () => {
    if (!alive(player)) return;
    tick = k; const t = k / 20, run = t < PH.th + 0.08, hold = !run && t < PH.rise[0], rise = t >= PH.rise[0] && t < PH.plunge[0],
      gather = false, plunge = t >= PH.plunge[0];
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
      const n = Math.round((run ? 1.5 : hold ? 2.5 : rise ? 2.5 : gather ? 3 : 1.5) * w + Math.random());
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
        } else if (rise) {                                                    // lifting: water running off it and falling, clumps left hanging under it
          if (roll < 0.6) piece("drop", add(P, out, rnd(-0.1, 0.2)), jit(add(add(vn, out, 0.3), { x: 0, y: -1.2, z: 0 }), 0.5), rnd(0.22, 0.42), rnd(1, 3), rnd(0.55, 0.9));
          else if (roll < 0.8) piece("puff", add(P, { x: 0, y: -0.2, z: 0 }), jit({ x: 0, y: -0.3, z: 0 }, 0.6), rnd(0.5, 0.9), rnd(0.3, 0.8), rnd(0.6, 0.9));
          else piece("mist", P, jit(out, 0.6), rnd(0.9, 1.4), rnd(0.2, 0.6), rnd(0.7, 0.9));
        } else if (gather) {                                                  // drawing in: spray pulled in toward its axis, drops spun off fast
          if (roll < 0.15) piece("scatter", rim, jit(add(vn, out, 0.4), 0.3), rnd(1.0, 1.6), Math.min(6, 1 + sp * 0.4), rnd(0.35, 0.5));
          else if (roll < 0.4) piece("mist", add(P, out, rnd(0.5, 1.0)), jit(add(out, vn, -1.2), 0.3), rnd(0.8, 1.2), rnd(1.2, 2.2), rnd(0.4, 0.6));
          else if (roll < 0.8) piece("drop", rim, jit(add(vn, out, rnd(0.1, 0.5)), 0.3), rnd(0.2, 0.38), Math.min(9, 2 + sp * rnd(0.5, 0.8)), rnd(0.4, 0.65));
          else piece("chunk", rim, jit(add(vn, out, 0.4), 0.4), rnd(0.3, 0.5), rnd(2, 3.5), rnd(0.4, 0.55));
        } else if (roll < 0.7) piece("drop", rim, jit(add(vn, out, 0.6), 0.6), rnd(0.2, 0.36), Math.min(7, 1 + sp * 0.4), rnd(0.4, 0.6));   // (driven down: a little torn off as it goes)
      }
      // spinning, the coils batter whoever stands in them
      if ((hold || rise || gather) && name === "main" && k % 4 === 0) for (let j = 0; j < 4; j++) {
        const Q = sample(S, k, lo + (hi - lo) * (j + 0.5) / 4), P = W(Q.p);
        strike(P, 1.6, base * 0.35, 8, e => effect(e, "slowness", 30, 1));
      }
      // 3. driven into the ground: where each stretch of it goes in, the water bursts up - the first time hugely
      if (plunge) {
        entered[name] ??= new Set(); const gone = entered[name], NS = T.p.length - 1;
        let fresh = null;
        for (let i = Math.ceil(lo * NS); i <= Math.floor(hi * NS); i++) if (!gone.has(i) && T.p[i][1] < 0.1) { gone.add(i); fresh = i; }
        if (fresh === null) continue;
        const q = T.p[fresh], g = W([q[0], 0, q[2]]), tg = D(tangent(S, k, fresh / NS)), flat = nrm({ x: tg.x, y: 0, z: tg.z });
        if (!impact.at && name === "main") { impact.at = g; slam(g, flat); }
        else {
          piece("crown", { x: g.x, y: floorY + 0.35, z: g.z }, { x: 0, y: 1, z: 0 }, rnd(0.8, 1.3) * (0.6 + 0.4 * w), 0, 0.4);
          for (const sd of [-1, 1]) if (Math.random() < 0.6 * w) piece("fan", { x: g.x, y: floorY + 0.15, z: g.z }, { x: flat.x * 0.5 + sd * flat.z, y: 0.08, z: flat.z * 0.5 - sd * flat.x }, rnd(0.9, 1.4), rnd(3.5, 5.5), 0.32);
          for (let j = 0, m = Math.round(rnd(2, 4) * w); j < m; j++) piece("drop", { x: g.x, y: floorY + 0.2, z: g.z }, jit({ x: 0, y: 1.4, z: 0 }, 1.6), rnd(0.2, 0.4), rnd(3, 6), rnd(0.45, 0.7));
          if (Math.random() < 0.4 * w) piece("puff", { x: g.x, y: floorY + 0.4, z: g.z }, jit({ x: 0, y: 0.6, z: 0 }, 0.8), rnd(0.7, 1.1), rnd(0.5, 1.2), rnd(0.55, 0.8));
        }
      }
    }
  });

  // the head striking the ground: a great crown, breaking waves and spray skidding out all round, foam left lying, and
  // then the water it carried coming down as rain
  function slam(g, flat) {
    const G = (y = 0) => ({ x: g.x, y: floorY + y, z: g.z });
    sfx(player, "bw.el_splash", 1, 0.6); sfx(player, "bw.el_wave", 1, 0.7); sfx(player, "bw.thud", 1, 0.6); shake(player, 0.9, 0.4);
    piece("crown", G(1.0), { x: 0, y: 1, z: 0 }, rnd(2.6, 3.2), 0, 0.6);
    after(2, () => piece("crown", G(0.6), { x: 0, y: 1, z: 0 }, rnd(1.6, 2.0), 0, 0.5));
    for (let j = 0; j < 6; j++) {
      const a = j * 1.047 + rnd(-0.3, 0.3), d = { x: Math.cos(a), y: 0.07, z: Math.sin(a) };
      piece("fan", G(0.15), add(d, flat, 0.4), rnd(1.2, 1.8), rnd(4.5, 7), rnd(0.32, 0.42));
      if (j % 2 === 0) piece("breaker", add(G(0.6), d, 0.8), { x: d.x, y: 0.25, z: d.z }, rnd(1.6, 2.2), rnd(2, 3.5), rnd(0.45, 0.6));
    }
    for (let j = 0; j < 5; j++) { const a = rnd(0, 6.283); piece("puff", add(G(0.5), { x: Math.cos(a), y: 0, z: Math.sin(a) }, rnd(0.3, 1.2)), jit({ x: Math.cos(a), y: 1.2, z: Math.sin(a) }, 0.6), rnd(0.9, 1.5), rnd(1, 2.5), rnd(0.65, 0.9)); }
    for (let j = 0; j < 16; j++) { const a = rnd(0, 6.283), e = rnd(0.6, 2.2); piece("drop", G(0.4), { x: Math.cos(a), y: e, z: Math.sin(a) }, rnd(0.22, 0.45), rnd(5, 9), rnd(0.6, 0.95)); }
    for (let j = 0; j < 6; j++) { const a = j * 1.047 + rnd(-0.4, 0.4); piece("scatter", G(rnd(0.6, 1.6)), { x: Math.cos(a), y: rnd(0.5, 1.3), z: Math.sin(a) }, rnd(1.4, 2.2), rnd(2.5, 4.5), rnd(0.45, 0.6)); }   // (spray scattering every way)
    for (let j = 0; j < 3; j++) piece("beads", G(0.3), jit({ x: Math.cos(j * 2.1), y: 0.9, z: Math.sin(j * 2.1) }, 0.4), rnd(1.0, 1.3), rnd(6, 8), 0.28);
    after(2, () => { for (let j = 0; j < 2; j++) piece("lace", add(G(0.04), flat, rnd(-0.8, 1.2)), { x: 1, y: 0, z: 0 }, rnd(1.3, 1.9), 0, 0.95); });
    for (let j = 0; j < 12; j++) after(4 + j, () => {                         // the rain of what it threw up
      for (let q = 0, m = j < 6 ? 3 : 2; q < m; q++) { const a = rnd(0, 6.283), d = rnd(0.3, 3.2); piece("drop", { x: g.x + Math.cos(a) * d, y: floorY + rnd(2.0, 3.8), z: g.z + Math.sin(a) * d }, jit({ x: 0, y: -1, z: 0 }, 0.3), rnd(0.2, 0.36), rnd(1, 2.5), rnd(0.35, 0.55)); }
      if (j % 4 === 0) piece("mist", G(rnd(0.8, 1.6)), jit({ x: 0, y: 0.2, z: 0 }, 0.8), rnd(1.2, 1.8), rnd(0.2, 0.5), 0.8);
    });
    strike(G(0.5), 3.6, base * 1.8, 20, e => {
      effect(e, "slowness", 60, 2);
      const dx = e.location.x - g.x, dz = e.location.z - g.z, l = Math.hypot(dx, dz);
      after(1, () => { if (alive(e)) hurl(e, l > 0.3 ? { x: dx / l, z: dz / l } : { x: f.x, z: f.z }, 0.9, 0.45); });
    });
  }
}
