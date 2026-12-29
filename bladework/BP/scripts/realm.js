// A place apart: a floor set in the empty air high over where somebody stands, whoever is to be taken there set down on it as they stood, and all of them brought back.
// What must never happen is that anyone stays there: every way out of it (its end, a death, a leaving, the world shut in the middle of it) goes through home(), or, after a
// restart, through mend(); and what is dropped there comes back with them.
import { world } from "@minecraft/server";
import { solidAt } from "./flow.js";
import { after, alive } from "./util.js";

const WIDE = 24, LEVELS = { "minecraft:overworld": [292, 252, 212], "minecraft:the_end": [218, 178] }, KEY = "bw:realms", TAG = "bw_away", HOME = "bw:home", FLOOR = "minecraft:barrier";
const open = new Map();                                                // (id: { d, x, y, z })
const read = () => { try { return JSON.parse(world.getDynamicProperty(KEY) ?? "[]"); } catch { return []; } }, note = () => { try { world.setDynamicProperty(KEY, JSON.stringify([...open.values()])); } catch { /* */ } };
const lay = (dim, q, on) => dim.runCommand(`fill ${q.x - WIDE} ${q.y} ${q.z - WIDE} ${q.x + WIDE} ${q.y} ${q.z + WIDE} ${on ? FLOOR : "air"} replace ${on ? "air" : FLOOR}`);
const put = (e, p, o) => { try { e.teleport(p, { keepVelocity: false, checkForBlocks: false, ...o }); return true; } catch { return false; } };
/** On their feet: a player who has fallen is still there, in name, until they rise elsewhere. */
export const living = e => { if (!alive(e)) return false; try { return (e.getComponent("minecraft:health")?.currentValue ?? 1) > 0; } catch { return false; } };
const mark = (e, p) => { try { e.setDynamicProperty(HOME, p ? JSON.stringify({ d: e.dimension.id, x: p.x, y: p.y, z: p.z }) : undefined); if (p) e.addTag(TAG); else e.removeTag(TAG); } catch { /* */ } };

/** The place over `at`, or null where there is no room for one (the Nether; a mountain, a tower in the way). Its middle is `.mid`. */
export function realm(dim, at) {
  const x = Math.floor(at.x), z = Math.floor(at.z);
  for (const y of LEVELS[dim.id] ?? []) {
    if (at.y > y - 34) continue; let free = true;
    for (const [a, b] of [[0, 0], [12, 0], [-12, 0], [0, 12], [0, -12], [20, 20], [-20, 20], [20, -20], [-20, -20]]) for (const h of [0, 3, 9, 18]) if (solidAt(dim, { x: x + a, y: y + h + 0.5, z: z + b })) free = false;
    if (!free || [...open.values()].some(o => o.d === dim.id && o.y === y && Math.hypot(o.x - x, o.z - z) < 70)) continue;
    const q = { d: dim.id, x, y, z }, id = `${x},${y},${z}`; open.set(id, q); note();
    try { lay(dim, q, true); } catch { open.delete(id); note(); continue; }
    if (!solidAt(dim, { x: x + 0.5, y: y + 0.5, z: z + 0.5 })) { try { lay(dim, q, false); } catch { /* */ } open.delete(id); note(); continue; }      // (nothing to stand on: nobody goes)
    return new Realm(dim, id, q);
  }
  return null;
}
class Realm {
  constructor(dim, id, q) { this.dim = dim; this.id = id; this.q = q; this.mid = { x: q.x + 0.5, y: q.y + 1, z: q.z + 0.5 }; this.away = new Map(); this.shut = false; }
  /** `e` is set down at `p`; `back` is where it returns to. */
  take(e, p, back, o) { mark(e, back); if (!put(e, p, o)) { mark(e, null); return false; } this.away.set(e.id, { e, back }); return true; }
  /** Whoever has strayed off the floor of it is set back upon it. */
  keep() { for (const { e } of this.away.values()) if (living(e)) { const l = e.location, d = Math.hypot(l.x - this.mid.x, l.z - this.mid.z); if (l.y < this.mid.y - 1.5 || l.y > this.mid.y + 30 || d > WIDE - 2) { const k = Math.min(1, 12 / (d || 1)); put(e, { x: this.mid.x + (l.x - this.mid.x) * k, y: this.mid.y, z: this.mid.z + (l.z - this.mid.z) * k }); } } }
  /** What lies about up there (what was slain in it let it fall), set down at `to` - where whoever slew it can take it up. */
  gather(to) {
    for (const type of ["minecraft:item", "minecraft:xp_orb"]) try {
      for (const e of this.dim.getEntities({ type, location: this.mid, maxDistance: 60 })) {
        const l = e.location; if (l.y < this.q.y - 40 || Math.hypot(l.x - to.x, l.y - to.y, l.z - to.z) < 1.6) continue;
        const p = { x: to.x, y: to.y + 0.4, z: to.z }; put(e, p); if (type !== "minecraft:item") continue;
        let at = null; try { at = e.location; } catch { continue; }
        if (Math.hypot(at.x - p.x, at.y - p.y, at.z - p.z) > 3) try { const it = e.getComponent("minecraft:item").itemStack; this.dim.spawnItem(it, p); e.remove(); } catch { /* it stays as it is */ }      // (one that would not be moved: another just like it, there)
      }
    } catch { /* */ }
  }
  /** All of them back, and what they dropped (to `spill`, a place or whoever is to have it); then there is nothing there. Once only, whoever asks. */
  home(spill, facing) {
    if (this.shut) return; this.shut = true;
    for (const { e, back } of this.away.values()) try { if (living(e)) put(e, back, facing && e.typeId === "minecraft:player" ? { facingLocation: facing } : undefined); mark(e, null); } catch { /* gone */ }
    const where = () => { try { if (spill.location) return living(spill) && spill.dimension.id === this.dim.id ? { ...spill.location } : null; } catch { return null; } return spill; }, last = where() ?? [...this.away.values()].find(o => { try { return o.e.typeId === "minecraft:player"; } catch { return false; } })?.back ?? { ...this.mid };
    this.gather(last); for (const n of [1, 6, 14, 26, 44]) after(n, () => this.gather(where() ?? last));      // (what the last of them lets fall comes a little after: the floor is kept till then)
    const lift = n => { try { lay(this.dim, this.q, false); open.delete(this.id); note(); } catch { if (n < 8) after(20, () => lift(n + 1)); } }; after(48, () => lift(0));
  }
}
/** What a world shut in the middle of it left behind: its floor, and anybody on it. */
function mend() {
  const left = read().filter(q => !open.has(`${q.x},${q.y},${q.z}`)); if (!left.length) return; const still = [];
  for (const q of left) try { const dim = world.getDimension(q.d); for (const e of dim.getEntities({ tags: [TAG], location: { x: q.x, y: q.y, z: q.z }, maxDistance: 60 })) back(e); lay(dim, q, false); } catch { still.push(q); }
  try { world.setDynamicProperty(KEY, JSON.stringify([...open.values(), ...still])); } catch { /* */ }
}
function back(e) { try { const h = JSON.parse(e.getDynamicProperty(HOME) ?? "null"); if (h) put(e, h, { dimension: world.getDimension(h.d) }); mark(e, null); } catch { /* */ } }
world.afterEvents.playerSpawn.subscribe(ev => { const p = ev.player; let tagged = false; try { tagged = p.hasTag(TAG); } catch { /* */ } if (tagged) { if (ev.initialSpawn) back(p); else mark(p, null); } if (ev.initialSpawn) for (const t of [5, 60, 200]) after(t, mend); });
