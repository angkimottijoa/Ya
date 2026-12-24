// What the sky does for the Azure Dragon and others: the thunderhead, lightning in it, a bolt out of it.
import { foam } from "./flow.js";
import { after, wire, sprite, starburst, directed, skyStroke, fx } from "./util.js";
import { motes } from "./motes.js";
import { MolangVariableMap } from "@minecraft/server";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2;
const jit = (d, j) => ({ x: d.x + (Math.random() - 0.5) * j, y: d.y + (Math.random() - 0.5) * j, z: d.z + (Math.random() - 0.5) * j });
const play = (dim, id, at, volume, pitch) => { try { dim.playSound(id, at, { volume, pitch }); } catch { /* */ } };

/** The thunderhead (bw:storm_puff, the old soft cloud): lumps of it round `at`, `r` blocks across the whole, gathering for `life` seconds and thinning out by itself. */
export function stormCloud(dim, at, r, life) {
  const puff = (p, k, rate, l) => { const v = new MolangVariableMap(); v.setFloat("variable.r", k); v.setFloat("variable.rate", rate); v.setFloat("variable.life", l); fx(dim, "bw:storm_puff", p, v); };
  puff(at, r * 0.62, 3.4, life); after(6, () => puff({ ...at, y: at.y + 1.9 }, r * 0.45, 3, life - 0.3));
  const a0 = rnd(0, TAU); for (let i = 0; i < 6; i++) after(2 + i * 2, () => { const a = a0 + i * TAU / 6; puff({ x: at.x + Math.cos(a) * r * 0.68, y: at.y + (i % 2 ? 1.6 : 0.4), z: at.z + Math.sin(a) * r * 0.68 }, r * 0.34, 3.6, life - 0.1 * i); });
}
/** Lightning inside it: the puffs lit from within, and a stroke running along under it. */
export function cloudFlash(dim, at, r, crawl = true) {
  const a = rnd(0, TAU), q = r * rnd(0.15, 0.6), p = { x: at.x + Math.cos(a) * q, y: at.y, z: at.z + Math.sin(a) * q }, v = new MolangVariableMap();
  v.setFloat("variable.r", r * 0.25); v.setFloat("variable.life", 0.28); fx(dim, "bw:storm_flash", p, v);
  if (crawl) { const b = rnd(0, TAU); directed(dim, "bw:sky_crawl" + Math.floor(Math.random() * 3), { ...p, y: at.y - 1.6 }, { x: Math.cos(b), y: rnd(-0.1, 0.1), z: Math.sin(b) }, r * rnd(0.7, 1.1), 0.42); }
}

/** A bolt out of the sky onto `g` (painted: tools/azureart.py bolt): a thin leader, the stroke, the same way struck again; what it does to the ground; the crack and the roll of it. `size` 1.5: some 15 blocks tall. */
export function skyBolt(dim, g, size = 1.5, near = null) {
  const y1 = g.y + 10 * size, big = size >= 1.4;
  skyStroke(dim, g, y1, 0.55, 0.2);
  after(2, () => {
    skyStroke(dim, g, y1, 1.15, 0.45); starburst(dim, { x: g.x, y: g.y + 0.6, z: g.z }, 4.2 * size / 1.5, [0.8, 0.92, 1]); sprite(dim, "bw:el_static", { x: g.x, y: g.y + 0.5, z: g.z }, 2.4);
    for (let i = 0; i < 5; i++) { const a = i * TAU / 5 + rnd(0, 1); wire(dim, { x: g.x + Math.cos(a) * 1.6, y: g.y + 0.15, z: g.z + Math.sin(a) * 1.6 }, { x: Math.cos(a), y: 0.05, z: Math.sin(a) }, rnd(2.2, 3.8), 0.32); }
    motes(dim, "jw", "spark", { x: g.x, y: g.y + 0.5, z: g.z }, { n: 9, sp: 13, size: 0.6, life: 0.5, lo: 0.1 });
    foam(dim, "crown", { x: g.x, y: g.y + 0.5, z: g.z }, { x: 0, y: 1, z: 0 }, 2.0, 0, 0.5);
    play(dim, "ambient.weather.lightning.impact", g, 1.2, rnd(0.8, 1.05)); play(dim, "bw.el_zap", g, 1.1, rnd(0.6, 0.8));
  });
  if (big) after(6, () => skyStroke(dim, { x: g.x + rnd(-0.4, 0.4), y: g.y, z: g.z + rnd(-0.4, 0.4) }, y1, 0.9, 0.35));
  after(7, () => play(dim, "ambient.weather.thunder", g, 0.8, rnd(0.7, 0.95)));
  near?.();
}
