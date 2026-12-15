// Evaluate recorded particle emits into world points at tick T, using the RP particle json (molang → JS).
import fs from "fs";
const RP = process.env.RP;
const [fn, ...Ts] = process.argv.slice(2);
const rec = JSON.parse(fs.readFileSync(`out/${fn}.json`));
const cache = {};
const tr = (s) => typeof s === "number" ? String(s) : String(s)
  .replace(/\bvariable\./g, "V.").replace(/(?<![\w.])v\./g, "V.").replace(/\bquery\./g, "Q.").replace(/(?<![\w.])q\./g, "Q.")
  .replace(/\bmath\./g, "MM.").replace(/\btemp\./g, "T.").replace(/(?<![\w.])t\./g, "T.");
const MM = { sin: (d) => Math.sin(d * Math.PI / 180), cos: (d) => Math.cos(d * Math.PI / 180), floor: Math.floor, ceil: Math.ceil, round: Math.round, abs: Math.abs, sqrt: Math.sqrt, pow: Math.pow, min: Math.min, max: Math.max, clamp: (x, a, b) => Math.max(a, Math.min(b, x)), lerp: (a, b, t) => a + (b - a) * t, mod: (a, b) => a % b, pi: Math.PI, exp: Math.exp, ln: Math.log, trunc: Math.trunc, random: (a, b) => a + Math.random() * (b - a), random_integer: (a, b) => Math.floor(a + Math.random() * (b - a + 1)), atan2: (y, x) => Math.atan2(y, x) * 180 / Math.PI, asin: (x) => Math.asin(x) * 180 / Math.PI, acos: (x) => Math.acos(x) * 180 / Math.PI, atan: (x) => Math.atan(x) * 180 / Math.PI, hermite_blend: (t) => 3 * t * t - 2 * t * t * t, die_roll: (n, a, b) => n * (a + b) / 2, sign: Math.sign };
const comp = (e) => {
  if (e === undefined) return null;
  const s = tr(e);
  if (s.includes(";")) { const body = s.replace(/\breturn\b/, "return").split(";").map((x) => x.trim()).filter(Boolean).map((x) => x.startsWith("return") ? x : x).join(";"); return new Function("V", "Q", "MM", "T", body.includes("return") ? body : "return " + body); }
  return new Function("V", "Q", "MM", "T", "return (" + s + ");");
};
function def(id) {
  if (cache[id]) return cache[id];
  const name = id.replace(":", "_");
  let f = `${RP}/particles/${name}.json`;
  if (!fs.existsSync(f)) { cache[id] = null; return null; }
  const d = JSON.parse(fs.readFileSync(f)).particle_effect, c = d.components;
  const sh = c["minecraft:emitter_shape_point"] ?? c["minecraft:emitter_shape_sphere"] ?? c["minecraft:emitter_shape_box"] ?? c["minecraft:emitter_shape_disc"] ?? {};
  const kind = Object.keys(c).find((k) => k.startsWith("minecraft:emitter_shape_")) ?? "";
  const bb = c["minecraft:particle_appearance_billboard"] ?? {}, tint = c["minecraft:particle_appearance_tinting"]?.color;
  const life = c["minecraft:particle_lifetime_expression"]?.max_lifetime ?? 1;
  const dyn = c["minecraft:particle_motion_dynamic"] ?? {}; const par = c["minecraft:particle_motion_parametric"]?.relative_position;
  const arr = (a) => Array.isArray(a) ? a.map(comp) : null;
  const o = {
    rel: Array.isArray(par) ? par.map(comp) : null, kind, tex: d.description.basic_render_parameters?.texture, off: arr(sh.offset), dir: arr(sh.direction), radius: comp(sh.radius ?? 0), hs: arr(sh.half_dimensions),
    speed: comp(c["minecraft:particle_initial_speed"] ?? 0), acc: arr(dyn.linear_acceleration), drag: comp(dyn.linear_drag_coefficient ?? 0),
    life: comp(life), size: arr(bb.size), uv: bb.uv ? { tw: bb.uv.texture_width ?? 1, th: bb.uv.texture_height ?? 1, uv: arr(bb.uv.uv), sz: bb.uv.uv_size ?? [1, 1], fb: bb.uv.flipbook } : null,
    tint: tint ? (Array.isArray(tint) ? { arr: tint.map(comp) } : typeof tint === "string" ? { hex: tint } : { ip: comp(tint.interpolant), g: Object.entries(tint.gradient).map(([k, v]) => [+k, Array.isArray(v) ? v : hex(v)]).sort((a, b) => a[0] - b[0]) }) : null,
    vars: c["minecraft:emitter_initialization"]?.creation_expression ? comp(c["minecraft:emitter_initialization"].creation_expression) : null,
    pvars: c["minecraft:particle_initialization"]?.per_render_expression ?? null,
    pupd: c["minecraft:particle_initialization"]?.per_update_expression ? comp(c["minecraft:particle_initialization"].per_update_expression) : null,
  };
  return (cache[id] = o);
}
function hex(h) { h = h.replace("#", ""); if (h.length === 8) return [parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, parseInt(h.slice(6, 8), 16) / 255, parseInt(h.slice(0, 2), 16) / 255]; return [parseInt(h.slice(0, 2), 16) / 255, parseInt(h.slice(2, 4), 16) / 255, parseInt(h.slice(4, 6), 16) / 255, 1]; }
const ev = (f, V, T, dflt = 0) => { if (!f) return dflt; try { const r = f(V, {}, MM, T); return typeof r === "number" && isFinite(r) ? r : (typeof r === "boolean" ? +r : dflt); } catch (e) { return dflt; } };
const errs = {};
for (const T of Ts.map(Number)) {
  const pts = [];
  for (const r of rec) {
    if (r.t > T) continue;
    const D = def(r.id); if (!D) { errs[r.id] = "nojson"; continue; }
    const base = { ...r.v, emitter_age: 0, emitter_lifetime: 1 };
    for (let k = 1; k <= 4; k++) base["emitter_random_" + k] = Math.random();
    const Tm = {};
    if (D.vars) ev(D.vars, base, Tm);
    let n = Math.round(r.v.n ?? 1); if (!(n > 0)) n = 1; n = Math.min(n, 20000);
    const age = (T - r.t) / 20 + 0.025;
    for (let i = 0; i < n; i++) {
      const V = Object.create(base);
      for (let k = 1; k <= 4; k++) V["particle_random_" + k] = Math.random();
      V.particle_age = 0; V.particle_lifetime = 1; const Tp = {};
      const lt = ev(D.life, V, Tp, 1); V.particle_lifetime = lt;
      if (age > lt) continue;
      V.particle_age = age;
      let ox = 0, oy = 0, oz = 0;
      if (D.off) { ox = ev(D.off[0], V, Tp); oy = ev(D.off[1], V, Tp); oz = ev(D.off[2], V, Tp); }
      if (D.kind.endsWith("sphere") || D.kind.endsWith("disc")) { const rr = ev(D.radius, V, Tp) * Math.cbrt(Math.random()); const a = Math.random() * 6.283, b = Math.acos(2 * Math.random() - 1); ox += rr * Math.sin(b) * Math.cos(a); oy += D.kind.endsWith("disc") ? 0 : rr * Math.cos(b); oz += rr * Math.sin(b) * Math.sin(a); }
      if (D.kind.endsWith("box") && D.hs) { ox += (Math.random() * 2 - 1) * ev(D.hs[0], V, Tp); oy += (Math.random() * 2 - 1) * ev(D.hs[1], V, Tp); oz += (Math.random() * 2 - 1) * ev(D.hs[2], V, Tp); }
      let dx = 0, dy = 0, dz = 0;
      if (D.dir) { dx = ev(D.dir[0], V, Tp); dy = ev(D.dir[1], V, Tp); dz = ev(D.dir[2], V, Tp); } else { dx = ox; dy = oy; dz = oz; }
      const dl = Math.hypot(dx, dy, dz) || 1, sp = ev(D.speed, V, Tp), dr = ev(D.drag, V, Tp);
      const a = Math.min(age, 0.6), m = dr > 0 ? (1 - Math.exp(-dr * a)) / dr : a;
      let ax = 0, ay = 0, az = 0; if (D.acc) { ax = ev(D.acc[0], V, Tp); ay = ev(D.acc[1], V, Tp); az = ev(D.acc[2], V, Tp); }
      var x = r.loc.x + ox + dx / dl * sp * m + 0.5 * ax * a * a, y = r.loc.y + oy + dy / dl * sp * m + 0.5 * ay * a * a, z = r.loc.z + oz + dz / dl * sp * m + 0.5 * az * a * a;
      let [X2, Y2, Z2] = [x, y, z]; if (D.rel) { X2 = r.loc.x + ox + ev(D.rel[0], V, Tp); Y2 = r.loc.y + oy + ev(D.rel[1], V, Tp); Z2 = r.loc.z + oz + ev(D.rel[2], V, Tp); }
      let col = [1, 1, 1, 1];
      if (D.tint?.arr) col = D.tint.arr.map((f) => ev(f, V, Tp, 1));
      else if (D.tint?.hex) col = hex(D.tint.hex);
      else if (D.tint?.g) { const t = ev(D.tint.ip, V, Tp); const g = D.tint.g; let j = 0; while (j < g.length - 1 && g[j + 1][0] <= t) j++; const A = g[j], B = g[Math.min(j + 1, g.length - 1)], f = B[0] > A[0] ? Math.max(0, Math.min(1, (t - A[0]) / (B[0] - A[0]))) : 0; col = A[1].map((c, k) => c + (B[1][k] - c) * f); }
      let uv = null;
      if (D.uv?.uv) uv = [ev(D.uv.uv[0], V, Tp) / D.uv.tw, ev(D.uv.uv[1], V, Tp) / D.uv.th, (Array.isArray(D.uv.sz) ? (typeof D.uv.sz[0] === "number" ? D.uv.sz[0] : ev(comp(D.uv.sz[0]), V, Tp)) : 1) / D.uv.tw, (Array.isArray(D.uv.sz) ? (typeof D.uv.sz[1] === "number" ? D.uv.sz[1] : ev(comp(D.uv.sz[1]), V, Tp)) : 1) / D.uv.th];
      const s = D.size ? ev(D.size[0], V, Tp, 0.1) : 0.1;
      if (![X2, Y2, Z2].every(isFinite)) { errs[r.id] = "nan"; continue; }
      pts.push([+X2.toFixed(3), +Y2.toFixed(3), +Z2.toFixed(3), +s.toFixed(3), col.map((c) => +(+c).toFixed(3)), D.tex ?? "", uv ? uv.map((c) => +c.toFixed(5)) : null, r.id.replace("rpg:", "")]);
    }
  }
  fs.writeFileSync(`out/${fn}_${T}.pts.json`, JSON.stringify(pts));
  console.log(fn, T, pts.length);
}
if (Object.keys(errs).length) console.log("errs", JSON.stringify(errs));
