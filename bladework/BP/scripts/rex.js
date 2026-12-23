// Rex's Masterworks (렉스의 명작): seven weapons, three arts each - the art modifier + attack, the key twice, the modifier + jump.
// In every one of them something great comes when it is called and does the work, while the wielder walks, turns and fights on.
//
//   the Sea's Trident      해일 질주: a breaker carries them on, foes borne along before it   심해의 사냥꾼: sharks swim about them and leap at what comes near   해신의 심판
//   the Ice Spear          빙창진: six lances at their back, let go one by one                 얼음 감옥: a gaol of crystal, three seconds, then it bursts           빙하 낙창
//   the Staff of Judgment  성스러운 사슬: as many as four bound where they stand                 별의 천구: the armillary goes with them and shoots                    일곱 별의 심판
//   the Hammer of Judgment 심판 투척: thrown from foe to foe and back, lightning at each       최후의 심판: the hammer of heaven comes over and down                 성광 진동
//   Nightmare              악몽의 문: through a gate, out behind the foe, three cuts            공포의 눈: an eye over them that lets wraiths go                       악몽의 손
//   Leviathan              바다뱀 물기: the head alone, twice                                   레비아탄 강림: the whole beast, breaching through them again and again  심연의 아가리
//   Balmung                환영검: five shades of the sword circle, then close on one foe       피의 계약: blood given for wings, strength, and life drawn from blows   용살검
//
// The models: tools/rexfx3d.py. `h` is attack.js's help: { t, deal(entity, amount), near(at, radius) }; `base` the damage of a blow.
import { stormCloud } from "./descent.js";
import { EquipmentSlot } from "@minecraft/server";
import { spawn3d, yawOf, crown } from "./spectacle.js";
import { motes, blaze, grand } from "./motes.js";
import { action } from "./living.js";
import { Stream, add, sub, len, nrm, cross, groundY, solidAt, Way } from "./flow.js";
import { stun, isStunned } from "./status.js";
import { UNSTOPPABLE } from "./config.js";
import { alive, facing, rightOf, after, now, sfx, shake, effect, hurl, knock, starburst, streak, wire, plant } from "./util.js";

const rnd = (a, b) => a + Math.random() * (b - a), TAU = Math.PI * 2, UP = { x: 0, y: 1, z: 0 }, clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const face3 = p => ({ ...facing(p), y: 0 }), chest = e => ({ x: e.location.x, y: e.location.y + 1, z: e.location.z });
const onGround = (dim, p, deep = 6) => ({ x: p.x, y: groundY(dim, { x: p.x, y: p.y + 1.2, z: p.z }, deep), z: p.z });
const away = (e, from) => { const o = sub(e.location, from), l = Math.hypot(o.x, o.z) || 1; return { x: o.x / l, z: o.z / l }; };
const fling1 = (e, dir, force, up) => after(1, () => { if (alive(e)) hurl(e, dir, force, up); });      // (a tick later: the blow's own knockback would undo it)
const kin = (e, ...fams) => { try { return fams.some(f => e.matches({ families: [f] })); } catch { return false; } };
const maxOf = p => { try { return p.getComponent("minecraft:health"); } catch { return null; } };
const heal = (p, share) => { const c = maxOf(p); try { if (c && c.currentValue > 0) c.setCurrentValue(Math.min(c.effectiveMax, c.currentValue + c.effectiveMax * share)); } catch { /* */ } };
const friends = (player, r) => { try { return player.dimension.getPlayers({ location: player.location, maxDistance: r }).filter(q => q.id !== player.id); } catch { return []; } };
const daze = (e, ticks) => { if (!UNSTOPPABLE.has(e.typeId) && !isStunned(e.id)) try { stun(e, ticks); } catch { /* gone */ } };
const lay = (player, sel) => { const dim = player.dimension, id = dim.id; return () => alive(player) && player.dimension.id === id && (!sel || sel.on); };
const HUE = {
  tide: [[0.35, 0.85, 1], [0.85, 0.98, 1]], ice: [[0.55, 0.85, 1], [0.92, 0.99, 1]], star: [[1, 0.88, 0.5], [0.78, 0.66, 1]], judge: [[1, 0.78, 0.25], [1, 0.97, 0.8]],
  night: [[0.95, 0.1, 0.2], [0.4, 0.25, 0.6]], levi: [[0.62, 0.98, 0.2], [0.2, 0.75, 0.6]], drake: [[1, 0.25, 0.25], [1, 0.82, 0.35]],
};
const SET = { tide: "rt", ice: "ri", star: "rs", judge: "rj", night: "rn", levi: "rl", drake: "rb" };                        // (each weapon's own pieces: tools/rexmotes.py)
const burst = (dim, at, hue, size = 2) => blaze(dim, SET[hue], at, size * 0.85), embers = (dim, at, hue, n = 3) => motes(dim, SET[hue], "burst", at, { n, r: 1.1, size: 0.24, life: 0.8, up: -1.5 });
/** Pieces running out over the ground (`n` straight up), or off something flying that way. */
const ring = (dim, p, n, r, life, hue) => n === UP ? motes(dim, SET[hue], "ring", p, { n: Math.round(10 + 3 * r), r0: r * 0.2, r1: r, size: 0.3 + 0.05 * r, life: life + 0.15, h: 0.6 }) : motes(dim, SET[hue], "spark", p, { n: 7, sp: 6, size: 0.3, life: 0.4 });
/** What it is made of comes apart where it hangs (bw:burn, tools/burnaway.py): nothing of theirs dwindles away. */
function melt(ent, hue, n = 14, then = null) {
  for (let i = 1; i <= n; i++) after(i, () => { try { if (ent && alive(ent)) { ent.setProperty("bw:burn", i / n); if (i % 3 === 1) motes(ent.dimension, SET[hue], i % 2 ? "burst" : "fall", ent.location, { n: 9, r: 1.6, h: 1.4, dur: 0.3, size: 0.32, life: 1.2, up: -2 }); if (i === n) ent.remove(); } } catch { /* gone */ } if (i === n) then?.(); });
}

/** One of each art at a time to a wielder: the new one sends the old one off. */
const out = new Map();
const claim = (player, name) => { const k = player.id + name, o = out.get(k); if (o) o.on = false; const r = { on: true, done: () => { r.on = false; if (out.get(k) === r) out.delete(k); } }; out.set(k, r); return r; };

/** Something of ours in the air: go(to, speed, turn) flies it on, its nose the way it goes; look(dir) only turns it. */
class Flyer {
  constructor(dim, name, at, size, { life = 10, way = { x: 0, y: 0, z: 1 }, tilt = 1, bank = 3 } = {}) { Object.assign(this, { dim, at: { ...at }, size, way: nrm(way), sp: 0, yaw: yawOf(way), roll: 0, tilt, bank, ent: spawn3d(dim, name, at, size, { yaw: yawOf(way), life }) }); }
  get up() { return !!this.ent && alive(this.ent); }
  set(k, v) { try { this.ent.setProperty(k, v); } catch { /* gone */ } }
  look(d) {
    const w = nrm(d), y = yawOf(w); let t = y - this.yaw; while (t > 180) t -= 360; while (t < -180) t += 360; this.yaw += t; this.way = w; this.roll += (clamp(t * this.bank, -46, 46) - this.roll) * 0.3;
    this.set("bw:yaw", ((this.yaw % 360) + 360) % 360); this.set("bw:pitch", clamp(-Math.asin(clamp(w.y, -1, 1)) * 57.3 * this.tilt, -89, 89)); this.set("bw:roll", this.roll);
  }
  put(p) { this.at = { ...p }; try { this.ent.teleport(p); } catch { /* gone */ } }
  go(to, speed, turn = 0.3) { const d = sub(to, this.at), l = len(d); this.sp += (Math.min(speed, l) - this.sp) * 0.35; this.look(add(this.way, sub(nrm(d), this.way), turn)); this.put(add(this.at, this.way, this.sp)); return l; }
  /** It comes apart as it goes. */
  fade(hue, n = 12) { if (this.gone) return; this.gone = true; melt(this.ent, hue, n); }
  remove() { try { if (this.up) this.ent.remove(); } catch { /* gone */ } }
}
/** Keeps a model with the wielder (`off` from their feet along the way they face: [right, up, ahead]) while `on` holds. */
function carry(player, ent, on, off = [0, 0, 0], ease = 0.75, turn = null) {
  let at = null;
  const step = () => {
    if (!on() || !ent || !alive(ent)) { try { if (ent && alive(ent)) ent.remove(); } catch { /* gone */ } return; }
    const f = facing(player), r = rightOf(f), l = player.location, to = { x: l.x + r.x * off[0] + f.x * off[2], y: l.y + off[1], z: l.z + r.z * off[0] + f.z * off[2] }; at = at ? add(at, sub(to, at), ease) : to;
    try { ent.teleport(at); ent.setProperty("bw:yaw", ((yawOf(turn ? turn(at) ?? f : f) % 360) + 360) % 360); } catch { return; }
    after(1, step);
  };
  step(); return () => at;
}
/** Where an art comes down: on the foe best placed ahead (and whoever crowds round it), or on the ground before the wielder. */
function aimAt(player, h, reach = 13, plain = 7) {
  const f = face3(player), o = player.location; let best = null, score = 1e9;
  for (const e of h.near(add({ ...o, y: o.y + 1 }, f, reach * 0.5), reach * 0.65)) { if (!alive(e)) continue; const d = sub(e.location, o), l = Math.hypot(d.x, d.z) || 0.1, c = (d.x * f.x + d.z * f.z) / l; if (l > reach || (c < 0.35 && l > 3)) continue; const s = l + (1 - c) * 9 - h.near(e.location, 3.5).length * 1.2; if (s < score) { score = s; best = e; } }
  let p = best ? { ...best.location } : add(o, f, plain); if (!best) for (let q = plain; q > 2 && solidAt(player.dimension, { ...add(o, f, q), y: o.y + 1 }); q--) p = add(o, f, q - 1);
  return { at: onGround(player.dimension, p, 8), foe: best };
}
const strikeAll = (h, at, r, amount, fn) => { const l = h.near({ ...at, y: at.y + 1 }, r).filter(alive); for (const e of l) { h.deal(e, typeof amount === "function" ? amount(e) : amount); fn?.(e); } return l; };
const boom = (dim, at, pitch = 0.7, volume = 0.8) => { try { dim.playSound("random.explode", at, { volume, pitch }); } catch { /* */ } };

/** The arts that call something down: the wielder stands and calls it, and is free again before it lands. */
function summonLeap(player, st, h, hang = 14) {
  const f = face3(player); action(player, st, "azure.loose", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + hang); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + hang + 4);
  effect(player, "resistance", 40, 3); plant(player, hang + 4); return f;
}

// ---------------------------------------------------------------- 바다의 창
const mermaid = p => { try { return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId === "rpg:rex_mermaid_ring"; } catch { return false; } };
const spray = (dim, p, n, d = UP, size = 0.6) => motes(dim, "rt", "burst", p, { n: 6 + 3 * n, r: 1.6 + 2 * size, size: 0.2 + 0.3 * size, life: 0.9, lo: 0.2, up: -5 });

function tideRide(player, st, cur, h, base) {
  const run = claim(player, "ride"), live = lay(player, run), dim = player.dimension, hit = new Set(), T = 26; let k = 0;
  const w = spawn3d(dim, "tide_crest", player.location, 0.72, { yaw: yawOf(facing(player)) }), at = carry(player, w, live, [0, 0, 0.2], 0.9);
  sfx(player, "bw.el_wave", 1, 0.9); sfx(player, "bw.el_swish", 0.8, 0.7); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 14);
  // sharks run beside it, two to either hand, cutting the water; and as it breaks they leap on over it
  const pack = [1, -1, 1, -1].map((s, i) => { const f = face3(player), r = rightOf(f), l = player.location; return new Flyer(dim, "tide_shark", { x: l.x + r.x * s * 2.4 - f.x * (1 + i), y: l.y - 0.4, z: l.z + r.z * s * 2.4 - f.z * (1 + i) }, 0.42, { life: 3, way: f, bank: 1.5 }); });
  const swim = (f, r, p) => pack.forEach((s, i) => {
    if (!s.up) return; const e = i % 2 ? -1 : 1, j = i >> 1, u = (k - T) / 13, to = u <= 0 ? add(add({ ...p, y: p.y + 0.35 + 0.5 * Math.sin(k * 0.34 + i * 1.7) }, r, e * (2.5 + 0.9 * j)), f, 1.1 - 2.1 * j) : add(add({ ...p, y: p.y + 0.4 + 9.5 * u * (1 - u) }, r, e * (2.5 + 0.9 * j) * (1 - 0.5 * u)), f, 1 + 6.5 * u);
    s.go(to, 1.5, 0.45); if (k % 4 === i) spray(dim, { ...s.at, y: p.y + 0.2 }, 1, UP, 0.4); if (u > 0.3) s.fade("tide", 11);
    for (const x of h.near(s.at, 1.7)) if (alive(x) && !torn.has(x.id)) { torn.add(x.id); h.deal(x, base * 0.6); burst(dim, chest(x), "tide", 1.6); fling1(x, f, 0.5, 0.35); }
  }); const torn = new Set();
  const step = () => {
    if (!live()) { for (const s of pack) s.remove(); return; } k++; const f = face3(player), r = { ...rightOf(f), y: 0 }, p = player.location; swim(f, r, p); let still = false; try { still = player.isSneaking; } catch { /* */ }
    if (k < T && !still && k % 3 === 1 && !solidAt(dim, { ...add(p, f, 1.3), y: p.y + 1.2 })) knock(player, f, 0.95, 0.02);      // (it carries them the way they look; sneaking lets it run on slowly)
    for (const e of h.near({ ...add(p, f, 1.4), y: p.y + 1 }, 3.2)) {
      if (!hit.has(e.id)) { hit.add(e.id); h.deal(e, base * 1.2); effect(e, "slowness", 50, 1); burst(dim, chest(e), "tide", 2.2, 3); spray(dim, chest(e), 3, f); sfx(e, "bw.el_bubble", 0.7, 1); }
      if (k % 3 === 2 && k < T) hurl(e, f, 1.1, 0.12);                   // (borne along on the front of it)
    }
    if (k % 2) motes(dim, "rt", "burst", add({ ...p, y: p.y + 0.3 }, f, -1.2), { n: 9, r: 2.6, size: 0.36, life: 0.8, lo: 0.3, up: -5 });
    if (k !== T) { if (k < T + 13) after(1, step); return; } after(1, step);
    const q = onGround(dim, add(p, f, 2.6)); grand(dim, "rt", q, 7); burst(dim, { ...q, y: q.y + 1 }, "tide", 4); crown(dim, "tide_crown", add(q, f, 1.6), 1.3, player); sfx(player, "bw.el_wave", 1, 0.7); shake(player, 0.6, 0.35); ring(dim, { ...q, y: q.y + 0.12 }, UP, 5.2, 0.5, "tide"); spray(dim, { ...q, y: q.y + 0.4 }, 8, UP, 0.9);      // and breaks
    strikeAll(h, q, 4.6, base * 1.5, e => fling1(e, f, 1.3, 0.55)); if (mermaid(player)) { heal(player, 0.06); for (const a of friends(player, 8)) effect(a, "regeneration", 80, 1); }
    after(18, run.done);
  };
  after(1, step);
}

function sharkPack(player, st, cur, h, base) {
  const run = claim(player, "sharks"), live = lay(player, run), dim = player.dimension, sea = mermaid(player), N = sea ? 4 : 3, T = 180, a0 = rnd(0, TAU), pack = [];
  sfx(player, "bw.el_wave", 1, 0.7); sfx(player, "bw.el_bubble", 1, 0.7); const g = onGround(dim, player.location); ring(dim, { ...g, y: g.y + 0.1 }, UP, 4, 0.6, "tide"); grand(dim, "rt", g, 6); greatShark(player, h, base, live);
  const song = t => { if (!live()) return; for (const q of [player, ...friends(player, 9)]) effect(q, "regeneration", 60, sea ? 1 : 0); if (t > 0) after(50, () => song(t - 50)); }; song(T);
  for (let i = 0; i < N; i++) after(1 + i * 5, () => {
    if (!live()) return; let k = 0, ang = a0 + i * TAU / N, prey = null, since = 0, next = 16 + i * 13; const R = 3.0 + 0.55 * (i % 2), H = 0.9 + 0.5 * i, l0 = player.location;
    const s = new Flyer(dim, "tide_shark", { x: l0.x + Math.cos(ang) * R, y: g.y - 0.6, z: l0.z + Math.sin(ang) * R }, 0.4, { life: 9.8, way: { x: -Math.sin(ang), y: 0.8, z: Math.cos(ang) }, tilt: 0.85, bank: 2.4 }); pack[i] = s; spray(dim, { ...s.at, y: g.y + 0.2 }, 5, UP, 0.8);
    const step = () => {
      if (!live() || !s.up) { s.remove(); pack[i] = null; return; } k++; const c = player.location;
      if (k > T) { s.go(add(s.at, { x: s.way.x, y: -0.5, z: s.way.z }, 2), 0.5, 0.3); s.fade("tide", 11); if (k > T + 11) { spray(dim, s.at, 4); s.remove(); pack[i] = null; if (!pack.some(Boolean)) run.done(); return; } after(1, step); return; }
      if (!prey && k >= next) { const near = h.near({ ...c, y: c.y + 1 }, 9).filter(alive), taken = pack.map(q => q?.prey); prey = near.find(e => !taken.includes(e.id)) ?? near[i % Math.max(1, near.length)] ?? null; s.prey = prey?.id; since = 0; next = k + 12; if (prey) sfx(player, "bw.el_swish", 0.6, 0.8); }
      if (prey && (!alive(prey) || ++since > 22)) { prey = s.prey = null; next = k + 14; }
      if (prey) {                                                      // (a leap: up out of its round, and down on it with its mouth open)
        const to = chest(prey); to.y += Math.max(0, 1.7 - since * 0.22); const l = s.go(to, 1.1, 0.5);
        if (l < 1.4 && since > 2) { h.deal(prey, base * 0.62); effect(prey, "slowness", 40, 1); const p = chest(prey), d = s.way, e = prey; burst(dim, p, "tide", 2.4, 3); spray(dim, p, 5, d, 0.8); streak(dim, p, d, 3, HUE.tide[1]); sfx(e, "bw.hit", 0.9, 0.9); fling1(e, d, 0.5, 0.35); prey = s.prey = null; next = k + 34 + 6 * i; }
      } else {
        ang += 0.115; const to = { x: c.x + Math.cos(ang) * R, y: c.y + H + 0.55 * Math.sin(k * 0.14 + i * 2.1), z: c.z + Math.sin(ang) * R }; let way = to;
        for (const q of pack) if (q && q !== s) { const o = sub(s.at, q.at), w = len(o); if (w < 2.2 && w > 0.01) way = add(way, nrm(o), 1.6 * (2.2 - w)); }          // (they keep clear of each other)
        s.go(way, 0.62, 0.35);
      }
      if (k % 5 === i) embers(dim, s.at, "tide", 2); after(1, step);
    };
    after(1, step);
  });
}
/** The sea stands up round whoever is before them, and out of the middle of it comes one as long as a ship, straight up, its mouth about them; over it goes, and down. */
function greatShark(player, h, base, live) {
  const dim = player.dimension, { at: g } = aimAt(player, h, 14, 8), f = face3(player), N = 34, bitten = new Set(); let k = 0;
  motes(dim, "rt", "vortex", g, { n: 26, dur: 0.8, r: 3.4, h: 3, w: 200, size: 0.4, life: 0.8 }); ring(dim, g, UP, 5, 0.6, "tide"); sfx(player, "bw.el_bubble", 1, 0.4); shake(player, 0.4, 0.8);
  after(10, () => { if (live()) { crown(dim, "tide_crown", g, 2.1, player); sfx(player, "bw.el_wave", 1, 0.5); } });
  after(17, () => {
    if (!live()) return; const way = u => ({ x: g.x + f.x * (-1.2 + 6 * u * u), y: g.y - 9 + 66 * u * (1 - u), z: g.z + f.z * (-1.2 + 6 * u * u) }), s = new Flyer(dim, "tide_shark", way(0), 2.3, { life: 2.4, way: { x: f.x * 0.05, y: 1, z: f.z * 0.05 }, bank: 0 });
    grand(dim, "rt", g, 9); burst(dim, { ...g, y: g.y + 1 }, "tide", 5); sfx(player, "bw.el_splash", 1, 0.5); sfx(player, "bw.el_roar", 1, 0.45); shake(player, 1.1, 0.6);
    const step = () => {
      if (!live() || !s.up) { s.remove(); return; } const u = ++k / N, p = way(u), n = way(u + 0.02); s.look(sub(n, p)); s.put(p);
      if (u < 0.6) for (const e of h.near({ ...p, y: Math.max(g.y + 1, p.y) }, 3.6)) if (!bitten.has(e.id)) { bitten.add(e.id); h.deal(e, base * 2.2); effect(e, "slowness", 60, 2); burst(dim, chest(e), "tide", 2.4); fling1(e, f, 0.25, 1.15); }
      if (k % 3 === 0) motes(dim, "rt", "fall", { ...p, y: Math.max(g.y, p.y - 2) }, { n: 12, dur: 0.2, r: 2, h: 2.4, size: 0.42, life: 1.4 });
      if (k === N - 6) { const q = onGround(dim, way(0.86), 10); grand(dim, "rt", q, 8); burst(dim, { ...q, y: q.y + 1 }, "tide", 4); shake(player, 0.7, 0.4); sfx(player, "bw.el_splash", 1, 0.6); strikeAll(h, q, 3.6, base * 0.8, e => fling1(e, away(e, q), 0.7, 0.4)); }
      if (k >= N) { s.remove(); return; } after(1, step);
    }; step();
  });
}

/** A great weapon falls on the spot aimed at: its mark on the ground and its pieces gathering overhead (with `pre`, whatever is there to be struck, `wait` ticks before); 5 ticks in the air, then `land(at)`. */
function greatFall(player, st, h, { model, size, hue, land, pitch = 0.6, pre = null, wait = 0 }) {
  const live = lay(player), dim = player.dimension, set = SET[hue]; summonLeap(player, st, h); const { at } = aimAt(player, h), f0 = face3(player), yaw = yawOf(f0);
  ring(dim, { ...at, y: at.y + 0.1 }, UP, 4.4, 0.55, hue); motes(dim, set, "vortex", at, { n: 30, dur: 0.6 + wait * 0.03, r: 3, h: 9, w: 300, size: 0.4, life: 0.8 }); sfx(player, "bw.draw", 1, 0.6); sfx(player, "bw.el_swish", 1, 0.5); if (pre) after(4, () => { if (live()) pre(at, f0, live); });
  after(6 + wait, () => { if (!live()) return; spawn3d(dim, model, at, size, { yaw }); sfx(player, "bw.swing_heavy", 1, 0.5); motes(dim, set, "fall", at, { n: 26, dur: 0.6, r: 3, h: 11, v: 9, size: 0.4, life: 1 });
    after(5, () => { if (!live()) return; shake(player, 1.3, 0.6); boom(dim, at, pitch); sfx(player, "bw.el_shatter", 1, 0.5); grand(dim, set, at, 9); burst(dim, { ...at, y: at.y + 1 }, hue, 4.6); motes(dim, set, "rubble", at, { n: 22, sp: 14, size: 0.5, life: 1.3, lo: 0.8 }); after(5, () => grand(dim, set, at, 12)); after(16, () => motes(dim, set, "smoulder", at, { n: 26, dur: 1.6, r: 5, h: 2.4, size: 0.3 })); land(at, f0, live); }); });
}
function tridentFall(player, st, h, base) {
  greatFall(player, st, h, { model: "tide_trident", size: 1.15, hue: "tide", pitch: 0.7, land: (g, f, live) => {
    const dim = player.dimension, sea = mermaid(player); sfx(player, "bw.el_wave", 1, 0.6); strikeAll(h, g, 3.8, base * 2.4, e => { effect(e, "slowness", 80, 2); fling1(e, away(e, g), 0.35, 1.0); }); after(2, () => { if (live()) crown(dim, "tide_crown", g, 2.0, player); });
    for (let i = 0; i < 3; i++) after(4 + i * 5, () => { if (!live()) return; const R = 3.4 + 2.1 * i, a0 = i * 0.7; for (let j = 0; j < 3; j++) { const a = a0 + j * TAU / 3; motes(dim, "rt", "burst", { x: g.x + Math.cos(a) * R, y: g.y + 0.2, z: g.z + Math.sin(a) * R }, { n: 13, r: 4, size: 0.48, life: 1, lo: 0.75, up: -6 }); } ring(dim, g, UP, R + 1.5, 0.5, "tide"); sfx(player, "bw.el_wave", 0.6, 0.9 + 0.1 * i); strikeAll(h, g, R, base * 0.6, e => fling1(e, away(e, g), 0.9, 0.3)); });
    if (sea) for (const q of [player, ...friends(player, 9)]) { heal(q, 0.08); effect(q, "regeneration", 100, 1); }
  } });
}

// ---------------------------------------------------------------- 얼음의 창
const rime = (dim, p, size) => { if (size > 0.4) spawn3d(dim, "ice_bloom", p, size, { yaw: rnd(0, 360) }); motes(dim, "ri", "ring", p, { n: 12, r0: 0.3, r1: 3.5 * size + 0.8, size: 0.32, life: 0.6 }); motes(dim, "ri", "fall", p, { n: 8, dur: 0.3, r: 1, h: 2.2, size: 0.24, life: 1.3 }); };
function lanceFan(player, st, cur, h, base) {
  const run = claim(player, "lances"), live = lay(player, run), dim = player.dimension, N = 6, chill = new Map(); let left = N;
  sfx(player, "bw.el_chill", 1, 0.9); sfx(player, "bw.draw", 0.8, 1.3);
  for (let i = 0; i < N; i++) after(1 + i, () => {
    if (!live()) return; const u = (i - (N - 1) / 2) / ((N - 1) / 2), go = 13 + i * 6; let k = 0, foe = null, dir = null, far = 0;
    const seat = () => { const f = facing(player), r = rightOf(f), l = player.location, x = u * 1.9, y = 2.75 - Math.abs(u) * 1.0 + 0.06 * Math.sin(k * 0.3 + i); return { x: l.x + r.x * x - f.x * 0.85, y: l.y + y, z: l.z + r.z * x - f.z * 0.85 }; };      // (a fan at their back, clear of the head)
    const s = new Flyer(dim, "ice_lance", seat(), 0.34, { life: 6, way: face3(player), bank: 0 });
    const end = () => { s.remove(); if (--left <= 0) run.done(); };
    const step = () => {
      if (!live() || !s.up) { s.remove(); return; } k++;
      if (k < go) {
        const near = h.near(chest(player), 13).filter(alive).sort((a, b) => (chill.get(a.id) ?? 0) - (chill.get(b.id) ?? 0) || len(sub(a.location, player.location)) - len(sub(b.location, player.location))); foe = near[0] ?? null;
        s.put(add(s.at, sub(seat(), s.at), 0.6)); let v; try { v = player.getViewDirection(); } catch { v = face3(player); } s.look(add(s.way, sub(foe ? nrm(sub(chest(foe), s.at)) : v, s.way), 0.4)); after(1, step); return;
      }
      if (k === go) { if (foe) chill.set(foe.id, (chill.get(foe.id) ?? 0) + 1); dir = s.way; sfx(player, "bw.el_swish", 0.7, 1.5); ring(dim, s.at, dir, 0.9, 0.3, "ice"); }
      if (foe && alive(foe)) dir = nrm(add(dir, sub(nrm(sub(chest(foe), s.at)), dir), 0.55)); s.look(dir);
      for (let q = 0; q < 2; q++) {                                    // (two short steps a tick: nothing is stepped over)
        s.put(add(s.at, dir, 0.85)); far += 0.85; const e = h.near(s.at, 1.35).find(alive);
        if (e) { const n = (chill.get(e.id + "*") ?? 0) + 1; chill.set(e.id + "*", n); h.deal(e, base * 0.62); effect(e, "slowness", 60, Math.min(4, n)); const p = chest(e); burst(dim, p, "ice", 2.0, 4); streak(dim, p, dir, 3, HUE.ice[1]); sfx(e, "bw.el_shatter", 0.8, 1.2); fling1(e, dir, 0.3, 0.08); rime(dim, onGround(dim, e.location), n >= 3 ? 0.5 : 0.24); if (n === 3) { daze(e, 30); sfx(e, "bw.el_chill", 1, 0.7); } end(); return; }
        if (far > 17 || solidAt(dim, s.at)) { burst(dim, s.at, "ice", 1.3, 3); sfx(player, "bw.el_shatter", 0.4, 1.4); end(); return; }
      }
      if (k % 2) embers(dim, s.at, "ice"); after(1, step);
    };
    after(1, step);
  });
}
function icePrison(player, st, cur, h, base) {
  const live = lay(player), dim = player.dimension, { at } = aimAt(player, h, 14, 6), R = 3.7, held = new Map();
  ring(dim, { ...at, y: at.y + 0.1 }, UP, R + 0.6, 0.5, "ice"); sfx(player, "bw.el_chill", 1, 0.6);
  after(3, () => {
    if (!live()) return; spawn3d(dim, "ice_prison", at, 1.8, { yaw: rnd(0, 360) }); shake(player, 0.6, 0.35); sfx(player, "bw.el_shatter", 1, 0.8);
    strikeAll(h, at, R + 0.4, base * 0.8, e => held.set(e.id, e)); let k = 0;
    const hold = () => {
      if (!live() || ++k > 60) return;
      if (k === 14 || k === 28 || k === 42) { const j = k / 14, a0 = rnd(0, 6.28); shake(player, 0.25 + 0.15 * j, 0.25); sfx(player, "bw.el_shatter", 0.8, 1.3 - 0.15 * j); motes(dim, "ri", "burst", { ...at, y: at.y + 1.2 * j }, { n: 12, r: 2 + j, size: 0.4, life: 0.9 }); for (let i = 0; i < 2; i++) { const t = a0 + i * Math.PI, g = onGround(dim, { x: at.x + Math.cos(t) * (R + 0.6), y: at.y, z: at.z + Math.sin(t) * (R + 0.6) }); spawn3d(dim, "ice_bloom", g, 0.5 + 0.16 * j, { yaw: rnd(0, 360) }); } }      // (the cold goes on growing round it)
      if (k % 5 === 1) for (const e of h.near({ ...at, y: at.y + 1 }, R)) held.set(e.id, e);
      for (const e of held.values()) { if (!alive(e)) continue; const o = sub(e.location, at), l = Math.hypot(o.x, o.z); if (l > R + 3) { held.delete(e.id); continue; } if (k % 8 === 1) effect(e, "slowness", 12, UNSTOPPABLE.has(e.typeId) ? 2 : 6); if (l > R * 0.62 && !UNSTOPPABLE.has(e.typeId)) hurl(e, { x: -o.x / l, z: -o.z / l }, 0.35, 0); if (k % 15 === 0) { h.deal(e, base * 0.15); embers(dim, chest(e), "ice"); } }
      after(1, hold);
    };
    after(1, hold);
    after(61, () => { if (!live()) return; shake(player, 0.9, 0.45); sfx(player, "bw.el_shatter", 1, 0.6); boom(dim, at, 1.2, 0.5); burst(dim, { ...at, y: at.y + 2 }, "ice", 5); grand(dim, "ri", at, 9); motes(dim, "ri", "rubble", { ...at, y: at.y + 1.5 }, { n: 34, sp: 14, size: 0.52, life: 1.4, lo: 0.2 }); motes(dim, "ri", "fall", at, { n: 40, dur: 1.4, r: 5, h: 6, size: 0.3, life: 2.4 }); ring(dim, { ...at, y: at.y + 0.15 }, UP, 5.5, 0.5, "ice"); strikeAll(h, at, R + 1.2, base * 2.3, e => fling1(e, away(e, at), 0.8, 0.6)); });
  });
}
function iceFall(player, st, h, base) {
  greatFall(player, st, h, { model: "ice_berg", size: 1.05, hue: "ice", pitch: 1.0, land: (g, f, live) => {
    const dim = player.dimension; sfx(player, "bw.el_chill", 1, 0.5); strikeAll(h, g, 4.6, base * 2.3, e => { effect(e, "slowness", 100, 4); daze(e, 26); fling1(e, away(e, g), 0.25, 0.5); });
    // it stands, cracking; then it flies apart, and where it stood a flower of ice opens
    after(4, () => { if (live()) sfx(player, "bw.el_ice", 1, 1.3); }); after(11, () => {
      if (!live()) return; shake(player, 1, 0.5); sfx(player, "bw.el_shatter", 1, 0.7); boom(dim, g, 1.3, 0.5); spawn3d(dim, "ice_bloom", g, 1.75, { yaw: rnd(0, 360) }); burst(dim, { ...g, y: g.y + 3 }, "ice", 5.5); grand(dim, "ri", g, 11);
      motes(dim, "ri", "rubble", { ...g, y: g.y + 3 }, { n: 40, sp: 17, size: 0.55, life: 1.5, lo: 0 }); motes(dim, "ri", "fall", g, { n: 60, dur: 2.2, r: 8, h: 8, v: 1.5, size: 0.3, life: 3 }); strikeAll(h, g, 5.6, base * 1.5, e => { effect(e, "slowness", 60, 3); fling1(e, away(e, g), 0.6, 0.6); });
    });
    after(38, () => { if (live()) { sfx(player, "bw.el_chill", 0.8, 1.3); strikeAll(h, g, 5, base * 0.5); } });
  } });
}

// ---------------------------------------------------------------- 심판의 지팡이
const holy = (e, k = 1) => k * (kin(e, "undead", "skeleton", "zombie") ? 1.4 : 1);
function starChains(player, st, cur, h, base) {
  const live = lay(player), dim = player.dimension, foes = h.near(chest(player), 11).filter(alive).sort((a, b) => len(sub(a.location, player.location)) - len(sub(b.location, player.location))).slice(0, 4);
  sfx(player, "bw.el_chill", 0.9, 1.4); sfx(player, "bw.draw", 0.8, 1.4); { const o = player.location, up = { ...o, y: o.y + 2.8 }; motes(dim, "rs", "vortex", o, { n: 20, dur: 0.4, r: 1.6, h: 3, w: 420, size: 0.32, life: 0.6 }); motes(dim, "rs", "ring", up, { n: 16, r0: 1.3, r1: 0.5, size: 0.32, life: 0.5, h: 0.1 }); motes(dim, "rs", "rose", up, { size: 1.6, life: 0.4 }); }      // (a ring of stars over their head: the chains come out of it)
  if (!foes.length) { const g = onGround(dim, add(player.location, face3(player), 4)); spawn3d(dim, "star_chain", g, 0.95, { yaw: rnd(0, 360) }); after(40, () => { if (live()) strikeAll(h, g, 2.6, e => base * holy(e, 1.6)); }); return; }
  let from = { ...player.location, y: player.location.y + 1.6 };
  foes.forEach((e, i) => { const p0 = from, p1 = chest(e); from = p1; after(1 + i * 3, () => {                                  // (light goes from one to the next as each is bound)
    if (!live() || !alive(e)) return; const d = sub(p1, p0), l = len(d); streak(dim, add(p0, d, 0.5), nrm(d), Math.min(9, l), HUE.star[0]); wire(dim, add(p0, d, 0.5), nrm(d), Math.min(8, l), 0.35);
    const hard = UNSTOPPABLE.has(e.typeId), c = spawn3d(dim, "star_chain", e.location, hard ? 1.6 : 0.95, { yaw: rnd(0, 360) }); let k = 0, at = { ...e.location }; sfx(e, "bw.clash", 0.8, 1.5);
    const hold = () => { if (!live() || ++k > 39) return; if (alive(e)) { if (!hard && !e.isFalling) { const o = sub(at, e.location); if (Math.hypot(o.x, o.z) > 0.7) hurl(e, nrm({ ...o, y: 0 }), 0.35, 0); } else at = { ...e.location }; if (k % 8 === 1) effect(e, "slowness", 12, hard ? 2 : 6); try { c?.teleport({ ...at, y: e.location.y }); } catch { /* */ } } after(1, hold); }; hold();
    after(11, () => { if (live() && alive(e)) { h.deal(e, base * holy(e, 0.7)); burst(dim, chest(e), "star", 2, 4); sfx(e, "bw.hit", 0.8, 1.3); } });
    after(40, () => { if (!live()) return; const q = alive(e) ? chest(e) : { ...at, y: at.y + 1 }; burst(dim, q, "star", 3.2, 6); sfx(player, "bw.el_shatter", 0.8, 1.4); strikeAll(h, at, 2.2, x => base * holy(x, 1.5), x => fling1(x, away(x, at), 0.4, 0.45)); });
  }); });
}
function starSphere(player, st, cur, h, base) {
  const run = claim(player, "sphere"), live = lay(player, run), dim = player.dimension, T = 200; let k = 0, shots = 0, back = 0;
  const e = spawn3d(dim, "star_sphere", { ...player.location, y: player.location.y + 3 }, 0.66, { life: 11.4 }), at = carry(player, e, live, [1.3, 3.2, -0.8], 0.3); sfx(player, "bw.el_chill", 1, 1.2); grand(dim, "rs", onGround(dim, player.location), 5.5);
  // a sign of the sky is drawn over the field, star by star; when the last is lit, one falls out of it on each foe beneath
  const sign = () => {
    const f = face3(player), g = onGround(dim, add(player.location, f, 8)), top = { ...g, y: g.y + 4.2 }; spawn3d(dim, "star_dipper", top, 1.9, { yaw: yawOf({ x: -f.x, z: -f.z }) });
    for (let i = 0; i < 7; i++) after(2 + Math.round(i * 3.4), () => { if (live()) sfx(player, "bw.clash", 0.35, 1.3 + i * 0.1); });
    after(28, () => { if (!live()) return; sfx(player, "bw.el_chill", 1, 1.7); motes(dim, "rs", "burst", { ...top, y: top.y + 5 }, { n: 30, r: 8, size: 0.42, life: 1, lo: -0.9, up: -2 }); const foes = h.near({ ...g, y: g.y + 1 }, 9).filter(alive).slice(0, 4);
      if (!foes.length) foes.push(null); foes.forEach((x, i) => after(i * 3, () => { if (live()) starFall(player, h, x && alive(x) ? x.location : g, 1.15, 2.6, base * 0.95, live); })); });
  };
  const step = () => {
    if (!live()) return; k++; if (k > T) { sfx(player, "bw.el_shatter", 0.6, 1.5); melt(e, "star", 18, run.done); return; }
    try { e?.setProperty("bw:size", 0.66 * (1 + 0.28 * back)); } catch { /* */ } back *= 0.7;                                    // (it swells as it shoots)
    if (k === 14 || k === 76 || k === 138) { back = 1; sign(); }
    if (k > 12 && k % 16 === 0) {
      const o = at(), foes = h.near(chest(player), 13).filter(alive).sort((a, b) => len(sub(a.location, o)) - len(sub(b.location, o))), foe = foes[shots % Math.min(3, foes.length || 1)];
      if (foe) { shots++; back = 1; const p = chest(foe), d = sub(p, o), l = len(d), w = nrm(d); for (let q = 0.5; q < l; q += 3.4) streak(dim, add(o, w, Math.min(q + 1.2, l)), w, 4.2, HUE.star[shots % 2]); wire(dim, add(o, d, 0.5), w, Math.min(9, l), 0.25); ring(dim, o, w, 1.1, 0.3, "star"); h.deal(foe, base * holy(foe, 0.42)); burst(dim, p, "star", 1.8); sfx(player, "bw.el_zap", 0.5, 1.7); }
    }
    if (k % 7 === 0) embers(dim, at(), "star"); after(1, step);
  };
  after(1, step);
}
/** A star falls slantwise on `p` (star_meteor, `size` of it): seven ticks, and it strikes all within `r`. */
function starFall(player, h, p, size, r, dmg, live, up = 0.45) {
  const dim = player.dimension, g = onGround(dim, p); spawn3d(dim, "star_meteor", g, size, { yaw: yawOf(facing(player)) + rnd(-35, 35) }); sfx(player, "bw.el_swish", 0.7, 1.5 - 0.3 * size);
  after(7, () => { if (!live()) return; blaze(dim, "rs", { ...g, y: g.y + 0.8 }, 2.2 * size); motes(dim, "rs", "ring", g, { n: 14, r0: 0.4, r1: r + 1, size: 0.4, life: 0.6 }); motes(dim, "rs", "rubble", g, { n: 9, sp: 10, size: 0.36 }); sfx(player, "bw.el_zap", 0.7, 1.1 - 0.15 * size); shake(player, Math.min(1.1, 0.35 * size), 0.25); strikeAll(h, g, r, x => dmg * holy(x), x => fling1(x, away(x, g), 0.2, up)); });
}
function sevenStars(player, st, h, base) {
  const live = lay(player), dim = player.dimension; summonLeap(player, st, h); const { at: g } = aimAt(player, h, 13, 6), R = 5.4;
  spawn3d(dim, "star_seal", g, 1.1, { yaw: yawOf(facing(player)) }); sfx(player, "bw.el_chill", 1, 0.8); for (let i = 0; i < 7; i++) after(5 + i * 3, () => { if (live()) sfx(player, "bw.clash", 0.35, 1.2 + i * 0.12); });
  after(27, () => { if (live()) strikeAll(h, g, R, 0.01, e => effect(e, "slowness", 60, 3)); });
  const a0 = rnd(0, TAU), used = [];
  for (let i = 0; i < 7; i++) after(29 + i * 4, () => {                 // seven stars, each a little greater: on foes while there are any, or about the wheel
    if (!live()) return; const foes = h.near({ ...g, y: g.y + 1 }, R).filter(alive), e = foes.length ? foes[i % foes.length] : null, a = a0 + i * TAU / 7 * 3; let p = e && i % 2 === 0 ? { ...e.location } : { x: g.x + Math.cos(a) * R * 0.62, y: g.y, z: g.z + Math.sin(a) * R * 0.62 };
    if (used.some(q => Math.hypot(q.x - p.x, q.z - p.z) < 1.2)) p = { x: p.x + Math.cos(a) * 1.5, y: p.y, z: p.z + Math.sin(a) * 1.5 }; used.push(p); starFall(player, h, p, 0.8 + 0.06 * i, 2.6, base * 0.62, live, 0.35);
  });
  after(62, () => { if (!live()) return; spawn3d(dim, "star_meteor", g, 2.7, { yaw: yawOf(facing(player)) }); sfx(player, "bw.el_roar", 0.6, 1.6); motes(dim, "rs", "vortex", g, { n: 30, dur: 0.4, r: 4, h: 8, w: 360, size: 0.44, life: 0.7 }); after(7, () => { if (!live()) return; shake(player, 1.1, 0.55); boom(dim, g, 0.9); sfx(player, "bw.el_fireblast", 1, 1.2); spawn3d(dim, "star_pillar", g, 1.9, { yaw: 0 }); burst(dim, { ...g, y: g.y + 1.5 }, "star", 6.5); grand(dim, "rs", g, 13); motes(dim, "rs", "rubble", g, { n: 30, sp: 17, size: 0.55, life: 1.5 }); motes(dim, "rs", "fall", g, { n: 60, dur: 2.6, r: 8, h: 9, v: 1.4, size: 0.3, life: 3 }); ring(dim, { ...g, y: g.y + 0.15 }, UP, R + 1, 0.6, "star"); strikeAll(h, g, R, x => base * holy(x, 1.9), x => fling1(x, away(x, g), 0.8, 0.8)); }); });
}

// ---------------------------------------------------------------- 심판의 망치
/** How many of the seven they carry: the hammer's great art is the greater for each. */
const WORKS = ["trident", "ice_spear", "judgment_staff", "judgment_hammer", "nightmare", "leviathan", "balmung"].map(n => "rpg:rex_" + n);
function owned(p) { try { const c = p.getComponent("minecraft:inventory").container, s = new Set(); for (let i = 0; i < c.size; i++) { const id = c.getItem(i)?.typeId; if (id && WORKS.includes(id)) s.add(id); } return Math.max(1, s.size); } catch { return 1; } }
const goldBolt = (dim, g, size = 0.7) => { spawn3d(dim, "judge_bolt", g, size, { yaw: rnd(0, 360), life: 0.7 }); burst(dim, { ...g, y: g.y + 0.6 }, "judge", 2.4 * size + 0.4); };
function hammerThrow(player, st, cur, h, base) {
  const run = claim(player, "throw"), live = lay(player, run), dim = player.dimension, f = face3(player), o = add(chest(player), f, 1), struck = new Map(), far = add(o, f, 10); let k = 0, n = 0, foe = null, home = false, since = 0;
  const s = new Flyer(dim, "judge_throw", o, 0.42, { life: 5, way: f, bank: 0, tilt: 0.6 }); sfx(player, "bw.swing_heavy", 1, 0.8); s.sp = 1;
  const next = () => { since = 0; foe = n >= 5 ? null : h.near(s.at, n ? 8 : 12).filter(e => alive(e) && (struck.get(e.id) ?? -99) < k - 8).sort((a, b) => (struck.has(a.id) ? 20 : 0) - (struck.has(b.id) ? 20 : 0) + len(sub(a.location, s.at)) - len(sub(b.location, s.at)))[0] ?? null; if (!foe && (n || k > 1)) home = true; }; next();
  const step = () => {
    if (!live() || !s.up) { s.remove(); return; } k++; since++;
    if (foe && (!alive(foe) || since > 20)) next();
    const to = home ? chest(player) : foe ? chest(foe) : far, l = s.go(to, 1.35, home ? 0.7 : 0.6);
    if (foe && l < 1.5) { const e = foe, p = chest(e), w = s.way; struck.set(e.id, k); n++; h.deal(e, base * 0.85); burst(dim, p, "judge", 2.8, 4); ring(dim, p, w, 1.8, 0.3, "judge"); sfx(e, "bw.clash", 1, 0.7); shake(player, 0.3, 0.2); fling1(e, w, 0.6, 0.4); const g = onGround(dim, e.location); after(3, () => { if (live()) { goldBolt(dim, g, 0.6); sfx(player, "bw.el_zap", 0.8, 0.9); strikeAll(h, g, 2, base * 0.3); } }); next(); }
    else if (!foe && !home && l < 1.4) home = true;
    if (home && l < 1.3) { s.remove(); run.done(); burst(dim, chest(player), "judge", 2, 4); sfx(player, "bw.clash", 0.7, 1.2); effect(player, "strength", 60, 0); return; }
    if (k > 90) { s.remove(); run.done(); return; } if (k % 2) embers(dim, s.at, "judge"); after(1, step);
  };
  after(1, step);
}
function lastJudgment(player, st, cur, h, base) {
  // the hammer of heaven comes down three times, each time greater, wherever they look by then
  const live = lay(player), dim = player.dimension, n = owned(player), more = 1 + 0.07 * (n - 1); sfx(player, "bw.draw", 1, 0.5); sfx(player, "bw.el_zap", 0.8, 0.5); shake(player, 0.4, 0.5); stormCloud(dim, { ...player.location, y: player.location.y + 12 }, 9, 4.2);
  motes(dim, "rj", "vortex", player.location, { n: 36, dur: 1, r: 3, h: 7, w: 320, size: 0.4, life: 0.9 });
  const blow = i => {
    if (!live()) return; const S = [0.62, 0.86, 1.2][i] * more, reach = 7 * S; let set = 0, hung = null; if (i) action(player, st, "azure.loose", now());
    hung = spawn3d(dim, "judge_hammer", player.location, S, { yaw: yawOf(facing(player)) }); carry(player, hung, () => live() && set++ < 8, [0, 0, 0], 1); after(9, () => { if (live() && (!hung || !alive(hung))) spawn3d(dim, "judge_hammer", player.location, S, { yaw: yawOf(facing(player)) }); });      // (it hangs over them wherever they turn, till it is on its way down)
    after(12, () => {
      if (!live()) return; const f = face3(player), g = onGround(dim, add(player.location, f, reach)), R = 4.4 * S / 0.85; shake(player, 0.7 + 0.35 * i, 0.4 + 0.12 * i); boom(dim, g, 0.75 - 0.13 * i, 1); sfx(player, "bw.clash", 1, 0.6 - 0.1 * i); if (i === 2) sfx(player, "bw.el_fireblast", 1, 0.6);
      spawn3d(dim, "judge_quake", g, 1.25 * S, { yaw: rnd(0, 360) }); grand(dim, "rj", g, 8 * S); burst(dim, { ...g, y: g.y + 1 }, "judge", 4.4 * S); motes(dim, "rj", "rubble", g, { n: 12 + 8 * i, sp: 11 + 3 * i, size: 0.45, life: 1.3 });
      strikeAll(h, g, R, base * ([0.9, 1.15, 1.9][i] + 0.05 * (n - 1)), x => { effect(x, "slowness", 60, 2); daze(x, 22); fling1(x, away(x, g), i === 2 ? 0.8 : 0.25, 0.4 + 0.22 * i); });
      if (i < 2) return; const foes = h.near({ ...g, y: g.y + 1 }, 11).filter(alive).slice(0, 5); after(4, () => grand(dim, "rj", g, 14));                                                   // lightning for as many as five
      for (let j = 0; j < 5; j++) after(6 + j * 3, () => { if (!live()) return; const x = foes[j], a = j * 1.2566 + 0.4, p = onGround(dim, x && alive(x) ? x.location : { x: g.x + Math.cos(a) * 4.4, y: g.y, z: g.z + Math.sin(a) * 4.4 }); goldBolt(dim, p, 0.95); sfx(player, "bw.el_zap", 0.9, 0.7 + 0.08 * j); strikeAll(h, p, 2.2, base * 0.45); });
      effect(player, "strength", 120, 0);
    });
  };
  blow(0); after(23, () => blow(1)); after(46, () => blow(2));
}
function holyQuake(player, st, h, base) {
  const live = lay(player), dim = player.dimension, f = face3(player); action(player, st, "axe.skill", h.t); st.busyUntil = Math.max(st.busyUntil, h.t + 16); st.iframeUntil = Math.max(st.iframeUntil ?? 0, h.t + 20); effect(player, "resistance", 50, 4);
  knock(player, f, 0.7, 0.85); sfx(player, "bw.swing_heavy", 1, 0.7); let k = 0;
  const fall = () => {
    if (!live()) return; k++; let down = false; try { down = player.isOnGround; } catch { /* */ } if (k === 9) knock(player, face3(player), 0.25, -0.9); if (k % 2) embers(dim, chest(player), "judge");
    if ((k < 11 || !down) && k < 24) { after(1, fall); return; }
    const g = onGround(dim, add(player.location, face3(player), 0.6)); sfx(player, "bw.clash", 1, 0.4); boom(dim, g, 0.7); shake(player, 1, 0.5);
    for (const [i, t] of [1, 7, 13].entries()) after(t, () => { if (!live()) return; const S = 0.7 + 0.42 * i, R = 3.0 + 1.7 * i; spawn3d(dim, "judge_quake", g, S, { yaw: i * 50 + rnd(0, 30) }); grand(dim, "rj", g, R + 1.5); sfx(player, "bw.el_shatter", 0.9, 0.8 - 0.1 * i); shake(player, 0.5, 0.25); strikeAll(h, g, R, base * 1.05, e => { effect(e, "slowness", 50, 1); fling1(e, away(e, g), 0.45, 0.5); }); });
    // and out of the cracks, once they have run their length, lightning goes up all round at once
    after(22, () => { if (!live()) return; sfx(player, "bw.el_thunder", 1, 1); sfx(player, "bw.el_zap", 1, 0.6); shake(player, 1.1, 0.5); const a0 = rnd(0, TAU); for (let i = 0; i < 6; i++) { const a = a0 + i * TAU / 6, p = onGround(dim, { x: g.x + Math.cos(a) * 4.2, y: g.y, z: g.z + Math.sin(a) * 4.2 }); goldBolt(dim, p, i % 2 ? 1 : 0.75); motes(dim, "rj", "burst", p, { n: 12, r: 6, size: 0.46, life: 1.1, lo: 0.85, up: 2 }); } strikeAll(h, g, 6.6, base * 1.3, e => fling1(e, away(e, g), 0.3, 0.95)); });
    for (const q of [player, ...friends(player, 9)]) { effect(q, "regeneration", 100, 1); effect(q, "absorption", 160, 0); burst(dim, chest(q), "judge", 1.6, 3); }
  };
  after(1, fall);
}

// ---------------------------------------------------------------- 악몽
const dread = (e, ticks = 70) => { effect(e, "weakness", ticks, 1); effect(e, "slowness", ticks, 1); effect(e, "darkness", ticks, 0); };
function nightGate(player, st, cur, h, base) {
  const live = lay(player), dim = player.dimension, { foe, at } = aimAt(player, h, 14, 7), f = face3(player), g0 = onGround(dim, add(player.location, f, 1.5)); sfx(player, "bw.el_swish", 1, 0.5); sfx(player, "bw.el_chill", 0.9, 0.5);
  spawn3d(dim, "night_gate", g0, 0.62, { yaw: yawOf({ x: -f.x, z: -f.z }) }); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 24);
  after(7, () => {
    if (!live()) return; const c = foe && alive(foe) ? foe.location : at, d = nrm({ ...sub(c, player.location), y: 0 }), free = p => !solidAt(dim, { ...p, y: p.y + 0.5 }) && !solidAt(dim, { ...p, y: p.y + 1.5 });
    let to = foe ? add(c, d, 2.4) : { ...c }; if (!free(to)) to = add(c, d, foe ? 1.4 : -1); if (!free(to)) to = { ...player.location }; const face = foe ? { x: -d.x, y: 0, z: -d.z } : d; to = { ...to, y: free(to) ? to.y : player.location.y };
    motes(dim, "rn", "burst", chest(player), { n: 24, r: 3, size: 0.45, life: 0.8 }); motes(dim, "rn", "smoke", player.location, { n: 5, r: 1, h: 2, size: 0.7 }); try { player.teleport(to, { keepVelocity: false, rotation: { x: 12, y: yawOf(face) } }); } catch { /* */ }
    spawn3d(dim, "night_gate", onGround(dim, add(to, face, -1.3)), 0.62, { yaw: yawOf(face) }); sfx(player, "bw.el_swish", 1, 0.8); if (foe && alive(foe)) { dread(foe); daze(foe, 22); }
    for (const [i, [t, a]] of [[2, "saber.c1"], [6, "saber.c2"], [11, "saber.c3"]].entries()) after(t, () => {
      if (!live()) return; action(player, st, a, now()); const w = face3(player), p = add(chest(player), w, 1.9), big = i === 2; sfx(player, "bw.swing", 1, 0.8 + 0.1 * i); if (big) grand(dim, "rn", onGround(dim, add(player.location, w, 1.8)), 6);
      const r = { ...rightOf(w), y: 0 }; for (const s of big ? [1, -1] : [i ? 1 : -1]) streak(dim, p, nrm({ x: r.x * s, y: 0.6, z: r.z * s }), big ? 5 : 4, HUE.night[0]); burst(dim, p, "night", big ? 3 : 1.8, 3);
      strikeAll(h, add(player.location, w, 1.9), big ? 3.2 : 2.7, base * (big ? 1.5 : 0.75), e => { effect(e, "weakness", 60, 0); if (big) fling1(e, w, 0.6, 0.35); });
    });
  });
}
function dreadEye(player, st, cur, h, base) {
  const run = claim(player, "eye"), live = lay(player, run), dim = player.dimension, T = 200; let k = 0, prey = null, look = null, flying = 0;
  const e = spawn3d(dim, "night_eye", { ...player.location, y: player.location.y + 3 }, 0.95, { life: 11 }), at = carry(player, e, live, [-1.1, 3.7, -0.8], 0.3, p => { const to = prey && alive(prey) ? nrm(sub(prey.location, p)) : face3(player); look = look ? nrm(add(look, sub(to, look), 0.35)) : to; return look; });
  sfx(player, "bw.el_roar", 0.7, 0.6); sfx(player, "bw.el_chill", 1, 0.4); grand(dim, "rn", onGround(dim, player.location), 6);
  const wraith = foe => {
    flying++; const s = new Flyer(dim, "night_wraith", at(), 0.62, { life: 4, way: add(look ?? face3(player), UP, 0.7) }); let q = 0; sfx(player, "bw.el_swish", 0.8, 0.5); ring(dim, at(), look ?? UP, 1.2, 0.35, "night");
    const fly = () => { if (!alive(player) || !s.up || ++q > 60) { s.fade("night"); flying--; return; } if (!alive(foe)) { foe = h.near(s.at, 8).find(alive); if (!foe) { s.fade("night"); flying--; return; } }
      const to = chest(foe); if (q < 26) { const o = nrm(cross(sub(to, s.at), UP)); to.x += o.x * Math.sin(q * 0.45) * 1.6; to.z += o.z * Math.sin(q * 0.45) * 1.6; to.y += 0.5; }                          // (it weaves on its way)
      const l = s.go(to, 0.78, 0.4); if (q % 3 === 0) embers(dim, s.at, "night");
      if (l < 1.3 || len(sub(chest(foe), s.at)) < 1.4) { const p = chest(foe); h.deal(foe, base * 0.72); dread(foe, 60); effect(foe, "blindness", 40, 0); burst(dim, p, "night", 2.6, 5); sfx(foe, "bw.hit", 1, 0.6); fling1(foe, away(foe, player.location), 0.9, 0.3); s.fade("night", 9); flying--; return; } after(1, fly); }; after(1, fly);      // (it runs from them)
  };
  // whoever it looks upon goes stiff; and a hand comes up out of the ground and closes on them
  const seize = foe => {
    const g = onGround(dim, foe.location), o = away(foe, player.location), p = at(), c = chest(foe), d = sub(c, p); wire(dim, add(p, d, 0.5), nrm(d), Math.min(9, len(d)), 0.4); daze(foe, 26); dread(foe, 60); effect(foe, "slowness", 26, 6); sfx(foe, "bw.el_chill", 1, 0.5); motes(dim, "rn", "vortex", g, { n: 16, dur: 0.4, r: 1.6, h: 2.6, w: 300, size: 0.32, life: 0.6 });
    spawn3d(dim, "night_claw", g, 1.15, { yaw: yawOf({ x: -o.x, z: -o.z }) }); spawn3d(dim, "night_claw", g, 0.85, { yaw: yawOf(o) }); after(9, () => { if (!live() || !alive(foe)) return; h.deal(foe, base * 1.0); burst(dim, chest(foe), "night", 2.4); sfx(foe, "bw.clash", 0.9, 0.5); shake(player, 0.3, 0.2); });
  };
  const step = () => {
    if (!live()) return; k++; if (k > T) { sfx(player, "bw.el_shatter", 0.6, 0.6); melt(e, "night", 18, run.done); return; }
    if (k % 10 === 5) { const foes = h.near(chest(player), 12).filter(alive); prey = foes[Math.floor(rnd(0, foes.length))] ?? null; for (const x of foes.slice(0, 6)) effect(x, "weakness", 30, 0); }
    if (k > 14 && k % 44 === 0 && prey && alive(prey) && flying < 3) wraith(prey);
    if (k > 14 && k < T - 40 && k % 44 === 22 && prey && alive(prey)) seize(prey);
    if (k === T - 26) {                                                  // the last of the night: one hand for all of them
      const foes = h.near(chest(player), 13).filter(alive), foe = foes.sort((x, y) => h.near(y.location, 4).length - h.near(x.location, 4).length)[0], g = onGround(dim, foe ? foe.location : add(player.location, face3(player), 6)), o = away({ location: g }, player.location);
      sfx(player, "bw.el_roar", 1, 0.45); shake(player, 0.5, 0.5); motes(dim, "rn", "vortex", g, { n: 30, dur: 0.5, r: 4.5, h: 4, w: 260, size: 0.44, life: 0.7 }); spawn3d(dim, "night_claw", g, 2.5, { yaw: yawOf({ x: -o.x, z: -o.z }) });
      after(9, () => { if (!live()) return; blaze(dim, "rn", { ...g, y: g.y + 2 }, 5); grand(dim, "rn", g, 7); shake(player, 1.1, 0.45); boom(dim, g, 0.6, 0.6); sfx(player, "bw.clash", 1, 0.4); strikeAll(h, g, 4.6, base * 1.9, x => { dread(x, 60); fling1(x, away(x, g), 0.3, 0.7); }); });
    }
    after(1, step);
  };
  after(1, step);
}
function nightHands(player, st, h, base) {
  const live = lay(player), dim = player.dimension; summonLeap(player, st, h); const { at: g } = aimAt(player, h, 13, 6); sfx(player, "bw.el_roar", 0.9, 0.45); sfx(player, "bw.el_chill", 1, 0.4); shake(player, 0.6, 0.7);
  spawn3d(dim, "night_hands", g, 1.35, { yaw: yawOf(facing(player)) }); motes(dim, "rn", "vortex", g, { n: 36, dur: 0.8, r: 5, h: 3, w: -260, size: 0.42, life: 0.8 }); motes(dim, "rn", "smoke", g, { n: 7, r: 4, h: 1.6, size: 0.8 }); let k = 0;
  const pull = () => { if (!live() || ++k > 14) return; if (k % 2) for (const e of h.near({ ...g, y: g.y + 1 }, 6)) { const o = away(e, g); if (Math.hypot(e.location.x - g.x, e.location.z - g.z) > 0.9) hurl(e, { x: -o.x, z: -o.z }, 0.42, 0.04); if (k < 3) dread(e, 90); } after(1, pull); }; after(2, pull);
  after(15, () => { if (!live()) return; shake(player, 1.1, 0.5); boom(dim, g, 0.5); sfx(player, "bw.clash", 1, 0.4); grand(dim, "rn", g, 9); burst(dim, { ...g, y: g.y + 1.5 }, "night", 4.5); motes(dim, "rn", "rubble", g, { n: 20, sp: 12, size: 0.45 }); const got = strikeAll(h, g, 4.2, base * 2.6, e => { effect(e, "slowness", 30, 6); daze(e, 24); });
    for (let i = 1; i < 4; i++) after(i * 5, () => { if (live()) for (const e of got) if (alive(e)) { h.deal(e, base * 0.25); embers(dim, chest(e), "night"); } });      // (held, and wrung)
    after(21, () => { if (!live()) return; sfx(player, "bw.el_roar", 0.8, 0.7); for (const e of got) if (alive(e)) { h.deal(e, base * 0.6); fling1(e, away(e, g), 0.7, 0.7); } }); });
}

// ---------------------------------------------------------------- 레비아탄
const venom = (e, k = 1) => { effect(e, "poison", 80 * k, 1); effect(e, "wither", 50 * k, 0); };
const brine = (dim, g, size) => { grand(dim, "rl", g, 4.6 * size); motes(dim, "rl", "burst", { ...g, y: g.y + 0.4 }, { n: Math.round(14 * size), r: 3 * size, size: 0.42, life: 1.1, lo: 0.6, up: -6 }); };
function leviBite(player, st, cur, h, base) {
  const live = lay(player), dim = player.dimension; st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 10);
  const bite = (S, dmg, pitch, side) => {
    const f = face3(player), g = onGround(dim, add(player.location, f, 2.3 * S)); spawn3d(dim, "levi_jaws", add(g, f, 0.6), S, { yaw: yawOf(f) + side * 52 });      // (its neck stands to one hand of them, out of their own way)
    sfx(player, "bw.el_roar", 0.8, pitch); sfx(player, "bw.el_wave", 0.8, 0.7); brine(dim, g, 0.6 * S, f);
    after(7, () => { if (!live()) return; const p = add(g, f, 0.7); sfx(player, "bw.clash", 1, 0.6); shake(player, 0.6, 0.3); burst(dim, { ...p, y: p.y + 1.2 }, "levi", 3 * S, 5); ring(dim, p, UP, 4 * S, 0.5, "levi"); strikeAll(h, p, 2.7 * S, base * dmg, e => { venom(e, S > 1 ? 1.6 : 1); fling1(e, f, 0.5, 0.45); }); });
  };
  knock(player, facing(player), 1.0, 0.1); bite(0.85, 1.35, 1.1, 1);
  after(13, () => { if (!live()) return; action(player, st, "dagger.c4", now()); knock(player, facing(player), 0.8, 0.15); bite(1.25, 2.0, 0.8, -1); });
}
function leviathanRises(player, st, cur, h, base) {
  const run = claim(player, "beast"), live = lay(player, run), dim = player.dimension, LEAPS = 2, size = 0.8, hits = new Map(); let k = 0, n = 0, a, b, top, span, u = 0, under = 9, dirN, D = null;
  sfx(player, "bw.el_roar", 1, 0.6); sfx(player, "bw.el_wave", 1, 0.5); shake(player, 0.6, 0.6); brine(dim, onGround(dim, add(player.location, face3(player), 2)), 1); const order = new Map();
  const plan = () => {                                                  // the next leap: up on one side of a foe, over and through it, down on the other
    const p = player.location, foe = h.near(chest(player), 13).filter(alive).sort((x, y) => (order.get(x.id) ?? 0) - (order.get(y.id) ?? 0) || len(sub(x.location, p)) - len(sub(y.location, p)))[0]; if (foe) order.set(foe.id, (order.get(foe.id) ?? 0) + 1);
    const c = foe ? foe.location : add(p, face3(player), 5), t = D ? Math.atan2(c.z - D.head.z, c.x - D.head.x) + rnd(-0.5, 0.5) : Math.atan2(facing(player).x, -facing(player).z) + rnd(-0.4, 0.4); dirN = { x: Math.cos(t), y: 0, z: Math.sin(t) }; span = 6.4; a = onGround(dim, add(c, dirN, -span), 8); b = onGround(dim, add(c, dirN, span), 8); if (Math.abs(a.y - c.y) > 4) a.y = c.y; if (Math.abs(b.y - c.y) > 4) b.y = c.y; top = 4.4 + n; u = 0;
  };
  // the last of it: up out of the ground beside a foe, round and round it, tighter, holding all within; up over them, and straight down
  let coil = null, s = 0, held = null;
  const wind = () => {
    const foe = h.near(chest(player), 13).filter(alive).sort((x, y) => h.near(y.location, 4).length - h.near(x.location, 4).length)[0], c = onGround(dim, foe ? foe.location : add(player.location, face3(player), 6), 8), a0 = Math.atan2(D.head.z - c.z, D.head.x - c.x), pts = [{ ...D.head }], on = (t, R, y) => ({ x: c.x + Math.cos(t) * R, y: c.y + y, z: c.z + Math.sin(t) * R });
    pts.push(on(a0 + 0.3, 5.6, -2.6)); for (let i = 0; i <= 22; i++) { const v = i / 22; pts.push(on(a0 + 0.8 + v * 14.2, 4.7 - 1.3 * Math.min(1, v * 1.6), -0.6 + 7.4 * v)); }
    const t = a0 + 15; pts.push(on(t + 0.7, 3.4, 9.0), on(t + 1.6, 3.0, 11.4), on(t + 2.8, 1.7, 12.2), on(t, 0, 9.2), on(t, 0, 3.5), on(t, 0, 0), on(t, 0, -4), on(t, 0, -9), on(t, 0, -16), on(t, 0, -26)); coil = new Way(pts); held = c; s = 0;
  };
  const squeeze = () => {
    s += 1.5 + 0.6 * Math.max(0, (s - coil.length * 0.82) / 10); const p = coil.at(s), down = s > coil.length - 34, L = 16; D.gape = down ? 1 : 0.25 + 0.2 * Math.sin(k * 0.3); D.go(p);
    if (!down && k % 2) for (const e of h.near({ ...held, y: held.y + 1 }, 4)) { const o = away(e, held), d = Math.hypot(e.location.x - held.x, e.location.z - held.z); if (d > 0.8 && !UNSTOPPABLE.has(e.typeId)) hurl(e, { x: -o.x, z: -o.z }, 0.3, 0.02); if (k % 10 === 1) { h.deal(e, base * 0.32); venom(e, 0.6); effect(e, "slowness", 20, 5); burst(dim, chest(e), "levi", 1.6); } }
    if (k % 4 === 0) motes(dim, "rl", "burst", D.body(rnd(0, 0.7)), { n: 6, r: 1.6, size: 0.34, life: 0.9, up: -3 }); if (k % 9 === 0) sfx(player, "bw.el_swish", 0.7, 0.5);
    if (down && !squeeze.hit && p.y < held.y + 0.6) { squeeze.hit = true; brine(dim, held, 2.2); burst(dim, { ...held, y: held.y + 1 }, "levi", 5); crown(dim, "levi_crown", held, 2.1, player); motes(dim, "rl", "smoulder", held, { n: 34, dur: 2.4, r: 6, h: 2, size: 0.34 }); shake(player, 1.3, 0.6); boom(dim, held, 0.5, 1); sfx(player, "bw.el_splash", 1, 0.5); sfx(player, "bw.el_roar", 1, 0.5); strikeAll(h, held, 5, base * 2.2, e => { venom(e, 1.8); fling1(e, away(e, held), 0.7, 0.8); }); }
    if (s > coil.length + L * 0.2 || !squeeze.hit && s > coil.length) { D.remove(); run.done(); return false; } return true;
  };
  plan(); D = new Stream(dim, "bw:leviathan", { ...a, y: a.y - 4 }, { size, joints: 36, joint: 0.77, dragon: true });
  const step = () => {
    if (!live()) { D.remove(); return; } k++;
    if (n >= LEAPS) { if (!coil) { D.gape = 0; D.go(add(D.head, nrm({ x: D.way.x * 0.5, y: -0.8, z: D.way.z * 0.5 }), 0.9)); if (++u > 5) wind(); after(1, step); return; } if (squeeze()) after(1, step); return; }
    if (under > 0) {                                                    // (below the ground, on its way to where it comes up)
      const to = { ...a, y: a.y - 1.8 }, d = sub(to, D.head), l = len(d); D.gape = 0; D.go(l > 0.05 ? add(D.head, nrm(d), Math.min(l, 2.4)) : D.head); if (l < 1.2 && --under > 0) under = Math.min(under, 1); if (l < 1.2 || --under <= -30) { under = 0; brine(dim, a, 1.0); sfx(player, "bw.el_wave", 0.9, 0.7); shake(player, 0.5, 0.3); }
      after(1, step); return;
    }
    u += 1 / 17; const q = Math.min(1, u), p = add(add(a, sub(b, a), q), UP, -1.6 + (top + 1.6) * Math.sin(Math.PI * q)); D.gape = q < 0.62 ? Math.min(1, D.gape + 0.2) : Math.max(0, D.gape - 0.25); D.go(p);
    for (const w of [0, 0.12, 0.25]) for (const e of h.near(D.body(w), w ? 1.9 : 2.6)) if ((hits.get(e.id) ?? -99) < k - 13) { hits.set(e.id, k); const last = false; h.deal(e, base * (last ? 1.5 : 0.8)); venom(e); burst(dim, chest(e), "levi", 2.6, 4); sfx(e, "bw.hit", 1, 0.7); fling1(e, dirN, 0.35, last ? 0.9 : 0.55); }
    if (k % 3 === 0) embers(dim, D.body(rnd(0, 0.6)), "levi");
    if (u >= 1) { brine(dim, b, 1.1); sfx(player, "bw.el_wave", 1, 0.6); shake(player, 0.4, 0.3); strikeAll(h, b, 2.6, base * 0.4, e => fling1(e, away(e, b), 0.5, 0.4)); n++; under = 9; u = 0; if (n < LEAPS) plan(); }
    after(1, step);
  };
  after(1, step);
}
function abyssMaw(player, st, h, base) {
  const live = lay(player), dim = player.dimension; summonLeap(player, st, h); const { at: g } = aimAt(player, h, 13, 6.5), R = 5.6; sfx(player, "bw.el_wave", 1, 0.45); sfx(player, "bw.el_roar", 0.6, 0.5); shake(player, 0.5, 1);
  spawn3d(dim, "abyss_maw", g, 1.05, { yaw: rnd(0, 360) }); let k = 0;
  const whirl = () => {
    if (!live() || ++k > 41) return;
    if (k % 2 === 0) for (const e of h.near({ ...g, y: g.y + 1 }, R + 0.8)) { const o = away(e, g), l = Math.hypot(e.location.x - g.x, e.location.z - g.z), s = Math.min(1, l / 2.5); hurl(e, { x: -o.x * s, z: -o.z * s }, 0.42, 0.02); }      // (it draws its breath, and they go in)
    if (k % 12 === 0) { strikeAll(h, g, R, base * 0.16, e => venom(e, 0.6)); sfx(player, "bw.el_bubble", 0.7, 0.6); } if (k % 4 === 0) motes(dim, "rl", "ring", { ...g, y: g.y + 0.8 }, { n: 9, r0: 7, r1: 1.4, size: 0.36, life: 0.6, h: 0.3 });
    after(1, whirl);
  };
  after(2, whirl); after(28, () => { if (live()) sfx(player, "bw.el_roar", 1, 0.5); });
  after(44, () => { if (!live()) return; shake(player, 1.3, 0.6); boom(dim, g, 0.45, 1); sfx(player, "bw.clash", 1, 0.35); sfx(player, "bw.el_shatter", 1, 0.5); brine(dim, g, 2.2); burst(dim, { ...g, y: g.y + 1.5 }, "levi", 5.5); motes(dim, "rl", "burst", { ...g, y: g.y + 1 }, { n: 34, r: 11, size: 0.55, life: 1.4, lo: 0.85, up: -7 }); after(8, () => { if (live()) motes(dim, "rl", "smoulder", g, { n: 40, dur: 2.6, r: 7, h: 2, size: 0.36 }); }); strikeAll(h, g, R, base * 2.6, e => { venom(e, 1.8); fling1(e, away(e, g), 0.3, 1.0); }); });
}

// ---------------------------------------------------------------- 발뭉
const slayer = (e, k) => k * (kin(e, "rpg_boss", "dragon", "boss") || UNSTOPPABLE.has(e.typeId) ? 1.25 : 1);
const pact = new Map();                                                 // (who has given blood, and until when)
const drunk = new Map();
/** Called by attack.js for every blow of theirs that lands: while the pact holds, some of it comes back to them. */
export function bloodDrink(player) { const t = now(); if ((pact.get(player.id) ?? 0) < t || t - (drunk.get(player.id) ?? -99) < 4) return; drunk.set(player.id, t); heal(player, 0.018); }
function shades(player, st, cur, h, base) {
  const run = claim(player, "shades"), live = lay(player, run), dim = player.dimension, N = 5, blades = []; let k = 0, foe = null, c = null; const cutAt = new Map(), a0 = rnd(0, TAU), GO = 34;
  sfx(player, "bw.draw", 1, 0.7); sfx(player, "bw.el_flame", 0.7, 0.8);
  for (let i = 0; i < N; i++) blades.push(new Flyer(dim, "drake_blade", { ...player.location, y: player.location.y + 1.2 }, 0.62, { life: 5, way: face3(player), bank: 0 }));
  const gone = () => { for (const b of blades) b.remove(); };
  const step = () => {
    if (!live()) { gone(); return; } k++; const l = player.location;
    if (k < GO) {                                                       // about them like the spokes of a wheel, points outward, cutting what comes near
      const R = Math.min(2.0, 0.5 + k * 0.16); blades.forEach((b, i) => { const a = a0 + i * TAU / N + k * 0.24, o = { x: Math.cos(a), y: 0, z: Math.sin(a) }; b.put({ x: l.x + o.x * R, y: l.y + 1.15 + 0.12 * Math.sin(k * 0.25 + i), z: l.z + o.z * R }); b.look({ x: o.x * 0.85 - o.z * 0.5, y: 0.06, z: o.z * 0.85 + o.x * 0.5 }); });
      for (const e of h.near(chest(player), 3.3)) if ((cutAt.get(e.id) ?? -99) < k - 7) { cutAt.set(e.id, k); h.deal(e, base * slayer(e, 0.24)); burst(dim, chest(e), "drake", 1.6, 2); sfx(e, "bw.hit", 0.7, 1.2); }
      after(1, step); return;
    }
    if (k === GO) { const q = aimAt(player, h, 14, 6); foe = q.foe; c = foe ? chest(foe) : { ...q.at, y: q.at.y + 1 }; sfx(player, "bw.el_swish", 1, 0.7); }
    if (foe && alive(foe)) c = chest(foe);
    const t = k - GO;
    if (t < 14) blades.forEach((b, i) => { const a = a0 + i * TAU / N + t * 0.05, p = { x: c.x + Math.cos(a) * 2.7, y: c.y + 2.4, z: c.z + Math.sin(a) * 2.7 }; b.put(add(b.at, sub(p, b.at), 0.34)); b.look(add(b.way, sub(nrm(sub(c, b.at)), b.way), 0.45)); });      // over the one chosen, every point on it
    else if (t < 17) blades.forEach(b => b.put(add(b.at, sub(c, b.at), t === 14 ? 0.35 : 0.6)));
    if (t === 16) { shake(player, 0.9, 0.4); sfx(player, "bw.clash", 1, 0.6); sfx(player, "bw.el_fireblast", 0.8, 1); burst(dim, c, "drake", 5); const g = onGround(dim, c); ring(dim, { ...g, y: g.y + 0.12 }, UP, 3.6, 0.5, "drake"); grand(dim, "rb", g, 8); for (const b of blades) streak(dim, c, b.way, 4.5, HUE.drake[0]);
      const got = strikeAll(h, { ...c, y: c.y - 1 }, 2.6, e => base * slayer(e, e === foe ? 2.6 : 1.5), e => { effect(e, "weakness", 60, 0); fling1(e, away(e, player.location), 0.4, 0.5); }); if (got.length) heal(player, 0.05); }
    if (t > 20) { for (const b of blades) b.fade("drake", 13); if (t > 34) { gone(); run.done(); return; } } after(1, step);
  };
  after(1, step);
}
const PACT = 170;
function bloodPact(player, st, cur, h, base) {
  const run = claim(player, "wings"), live = lay(player, run), dim = player.dimension, f = face3(player), c = maxOf(player); let k = 0;
  try { if (c && c.currentValue > 4) c.setCurrentValue(Math.max(4, c.currentValue - c.effectiveMax * 0.15)); } catch { /* */ }              // (the price: blood)
  sfx(player, "bw.el_flame", 1, 0.5); sfx(player, "bw.draw", 1, 0.4); shake(player, 0.7, 0.5); st.iframeUntil = Math.max(st.iframeUntil ?? 0, now() + 20); { const o = onGround(dim, player.location); spawn3d(dim, "drake_sigil", o, 0.95, { yaw: yawOf(f) }); motes(dim, "rb", "vortex", o, { n: 40, dur: 1.6, r: 3.6, h: 4, w: 200, size: 0.36, life: 1 }); grand(dim, "rb", o, 6); }      // (the blood runs out into a sign)
  // it stands up out of the sign in columns, thorns with them, and goes into them
  for (let i = 0; i < 6; i++) after(6 + i, () => { const a = i * TAU / 6, p = { x: player.location.x + Math.cos(a) * 3.4, y: player.location.y, z: player.location.z + Math.sin(a) * 3.4 }; motes(dim, "rb", "burst", onGround(dim, p), { n: 9, r: 5, size: 0.44, life: 1, lo: 0.85, up: 1 }); });
  after(12, () => { if (!live()) return; sfx(player, "bw.el_fireblast", 1, 0.5); shake(player, 1, 0.5); burst(dim, chest(player), "drake", 4.5); grand(dim, "rb", onGround(dim, player.location), 9); for (const e of h.near({ ...add(player.location, f, 3.6), y: player.location.y + 1 }, 4.6)) { h.deal(e, base * slayer(e, 1.3)); effect(e, "weakness", 100, 0); fling1(e, f, 1.4, 0.45); } });
  pact.set(player.id, now() + PACT); effect(player, "strength", PACT, 1); effect(player, "resistance", PACT, 0); effect(player, "speed", PACT, 0);
  after(6, () => { if (live()) carry(player, wings = spawn3d(dim, "drake_wings", player.location, 0.52, { yaw: yawOf(f), life: 10 }), () => live() && k < PACT + 16, [0, 0.35, -0.22], 0.95); });
  // the sword itself, grown as long as a house, hangs point up at their shoulder; again and again it goes over and down on a foe
  let sword = null, blow = 0, mark = null, top = null, next = 34, wings = null; const spot = () => { const v = face3(player), q = rightOf(v), l = player.location; return { x: l.x + q.x * 2.3 - v.x * 0.6, y: l.y + 2.3 + 0.12 * Math.sin(k * 0.1), z: l.z + q.z * 2.3 - v.z * 0.6 }; };
  const wield = () => {
    if (k === 12) { sword = new Flyer(dim, "drake_blade", spot(), 1.7, { life: 10, way: { x: f.x * 0.12, y: 1, z: f.z * 0.12 }, bank: 0 }); burst(dim, sword.at, "drake", 3); sfx(player, "bw.draw", 1, 0.45); } if (!sword?.up) return; const v = face3(player);
    if (!blow && k >= next && k < PACT - 14) { const foe = h.near(add(chest(player), v, 3), 8).filter(alive).sort((a, b) => len(sub(a.location, player.location)) - len(sub(b.location, player.location)))[0]; if (foe) { mark = foe; blow = 1; sfx(player, "bw.swing_heavy", 1, 0.5); } else next = k + 6; }
    if (!blow) { sword.put(add(sword.at, sub(spot(), sword.at), 0.35)); sword.look(add(sword.way, sub({ x: v.x * 0.16, y: 1, z: v.z * 0.16 }, sword.way), 0.3)); return; }
    if (blow === 1) { const c = onGround(dim, alive(mark) ? mark.location : add(player.location, v, 5)), d = nrm({ ...sub(c, player.location), y: 0 }); top = { c, d }; } const { c, d } = top, t = blow++, seat = add({ ...c, y: c.y + 1.4 }, d, -4.6);          // (its grip on their side of the foe: it goes over like an axe)
    if (t <= 8) { sword.put(add(sword.at, sub(seat, sword.at), 0.4)); sword.look(add(sword.way, sub(nrm({ x: -d.x * 0.35, y: 1, z: -d.z * 0.35 }), sword.way), 0.4)); return; }
    if (t <= 12) { const a = [0.35, 0.95, 1.5, 1.72][t - 9]; sword.put(seat); sword.look({ x: d.x * Math.sin(a), y: Math.cos(a), z: d.z * Math.sin(a) }); if (t < 12) return; const g = { ...c }; shake(player, 0.9, 0.4); boom(dim, g, 0.7); sfx(player, "bw.clash", 1, 0.45); grand(dim, "rb", g, 7); burst(dim, { ...g, y: g.y + 0.8 }, "drake", 3.4); motes(dim, "rb", "rubble", g, { n: 14, sp: 11, size: 0.42 }); const seen = new Set(); for (const q of [-2, 0, 2]) for (const e of h.near({ ...add(g, d, q), y: g.y + 1 }, 2.4)) if (!seen.has(e.id)) { seen.add(e.id); h.deal(e, base * slayer(e, 1.15)); fling1(e, d, 0.3, 0.55); } return; }
    if (t > 19) { blow = 0; next = k + 20; }
  };
  const step = () => { if (!live()) { sword?.remove(); if (!run.on && !out.has(player.id + "wings")) pact.delete(player.id); return; } if (++k >= PACT) { sword?.fade("drake", 15); melt(wings, "drake", 15, run.done); sfx(player, "bw.el_shatter", 0.6, 0.8); return; } wield(); if (k % 6 === 0) embers(dim, chest(player), "drake", 2); after(1, step); }; after(1, step);
}
function dragonslayer(player, st, h, base) {
  // a sign of blood fills under the foe and holds it; and the sword comes down through the middle of the sign
  greatFall(player, st, h, { model: "drake_fall", size: 1.35, hue: "drake", pitch: 0.55, wait: 12, pre: g => { const dim = player.dimension; spawn3d(dim, "drake_sigil", g, 1.25, { yaw: rnd(0, 360) }); sfx(player, "bw.el_flame", 1, 0.5); shake(player, 0.4, 0.6); motes(dim, "rb", "vortex", g, { n: 40, dur: 0.8, r: 4.6, h: 6, w: 260, size: 0.42, life: 0.8 }); for (const e of h.near({ ...g, y: g.y + 1 }, 4.6)) { effect(e, "slowness", 40, 4); h.deal(e, base * 0.4); } }, land: (g, f, live) => {
    const dim = player.dimension; sfx(player, "bw.el_fireblast", 0.9, 0.5); sfx(player, "bw.clash", 1, 0.4); motes(dim, "rb", "burst", { ...g, y: g.y + 4.5 }, { n: 34, r: 11, size: 0.55, life: 1.3, lo: -0.4, up: -5 }); const got = strikeAll(h, g, 3.6, e => base * slayer(e, 2.7), e => { effect(e, "weakness", 80, 1); fling1(e, away(e, g), 0.3, 0.9); }); if (got.length) heal(player, 0.06);
    for (let i = 0; i < 2; i++) after(4 + i * 4, () => { if (!live()) return; grand(dim, "rb", g, 5.5 + i * 2); sfx(player, "bw.el_shatter", 0.8, 0.7 + 0.1 * i); strikeAll(h, g, 4.2 + i, e => base * slayer(e, 0.55), e => fling1(e, away(e, g), 0.6, 0.35)); });
  } });
}

const SKILLS = { rex_trident: tideRide, rex_ice: lanceFan, rex_staff: starChains, rex_hammer: hammerThrow, rex_night: nightGate, rex_levi: leviBite, rex_balmung: shades };
const ARTS = { rex_trident: sharkPack, rex_ice: icePrison, rex_staff: starSphere, rex_hammer: lastJudgment, rex_night: dreadEye, rex_levi: leviathanRises, rex_balmung: bloodPact };
const FALLS = { rex_trident: tridentFall, rex_ice: iceFall, rex_staff: sevenStars, rex_hammer: holyQuake, rex_night: nightHands, rex_levi: abyssMaw, rex_balmung: dragonslayer };
/** attack.js: a move with `rex` ("skill" or "art") has begun; and the modifier + jump. */
export const rexArt = (player, st, cur, h, base) => (cur.move.rex === "art" ? ARTS : SKILLS)[cur.w.cls]?.(player, st, cur, h, base);
export const rexFall = (player, st, cls, h, base) => FALLS[cls]?.(player, st, h, base);
