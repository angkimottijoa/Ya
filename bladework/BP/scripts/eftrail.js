// Epic Fight-style sword trails - a trial on one move (sword.c1), two ways (tools/trails.py builds the data).
//  A: fine streak lines laid each tick along the way the blade moved, at points from its base to its tip.
//  B: a baked model of the very surface the blade swept, set down at the player and drawn out with the swing.
import { TRAILS } from "./trails_data.js";
import { after, directed, facing, rightOf, alive } from "./util.js";

const at = (o, f, r, v) => ({ x: o.x + r.x * v[0] + f.x * v[2], y: o.y + v[1], z: o.z + r.z * v[0] + f.z * v[2] });
const lerp = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];

export function efTrail(player, st, cur) {
  const mode = st.eft ?? 0, T = TRAILS[cur.move.anim];
  if (!mode || !T) return;
  const dim = player.dimension, f = facing(player), r = rightOf(f), F = { x: f.x, y: 0, z: f.z };
  if (mode === 2) {                                                               // B: the swept surface, set down where the player stands, facing as they face
    let e = null; const o = player.location;
    try { e = dim.spawnEntity("bw:trail_c1", o); e.teleport(o, { rotation: { x: 0, y: player.getRotation().y } }); } catch { e = null; }
    if (e) after(20, () => { try { if (alive(e)) e.remove(); } catch { /* gone */ } });
    return;
  }
  // A: lines along the blade's way, from its base to its tip
  let last = 0; const S = T.s, end = T.t0 + (S.length - 1) / T.hz;
  for (let k = 1; k <= Math.ceil(end * 20) + 1; k++) after(k, () => {
    if (!alive(player)) return;
    const upto = Math.min(S.length - 1, Math.floor((k / 20 - T.t0) * T.hz)); const o = player.location;
    for (let i = Math.max(1, last + 1); i <= upto; i++) {
      const b0 = S[i - 1].slice(0, 3), t0 = S[i - 1].slice(3), b1 = S[i].slice(0, 3), t1 = S[i].slice(3);
      for (const q of [0.3, 0.5, 0.66, 0.8, 0.92, 1.0]) {
        const p0 = at(o, F, r, lerp(b0, t0, q)), p1 = at(o, F, r, lerp(b1, t1, q));
        const d = { x: p1.x - p0.x, y: p1.y - p0.y, z: p1.z - p0.z }, len = Math.hypot(d.x, d.y, d.z);
        if (len < 0.01) continue;
        directed(dim, "bw:trail_line", { x: (p0.x + p1.x) / 2, y: (p0.y + p1.y) / 2, z: (p0.z + p1.z) / 2 }, { x: d.x / len, y: d.y / len, z: d.z / len }, len * 2.2 + 0.15, 0.28 + 0.06 * q);
      }
    }
    last = Math.max(last, upto);
  });
}
