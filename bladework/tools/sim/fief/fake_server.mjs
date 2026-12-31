// a pretend world: one big block of cells, chunks that load only inside a ticking area, forms and players
import fs from "node:fs";
export const shown = [], log = [], cmds = [];
const lib = (process.env.DTS ?? "").split(","); const known = lib[0] ? new Set(lib.flatMap((f) => [...fs.readFileSync(f, "utf8").matchAll(/= "(minecraft:[a-z_0-9]+)"/g)].map((m) => m[1]))) : null;
const PER = [], ids = new Map();
export class BlockPermutation { static resolve(id, st = {}) { if (known && !known.has(id)) throw new Error("unknown block " + id); const k = id + JSON.stringify(st); let p = ids.get(k); if (!p) { p = new BlockPermutation(); p.type = { id }; p.st = st; p.n = PER.length; PER.push(p); ids.set(k, p); } return p; } }
export const AIRP = BlockPermutation.resolve("minecraft:air");
export class BlockVolume { constructor(a, b) { this.from = a; this.to = b; } }
export const BlockTypes = { get: (id) => (known ? known.has(id) : /wool|chest|planks|torch|stone|dirt|cane|sapling/.test(id)) ? { id } : undefined };
export class ItemStack { constructor(id, n = 1) { this.typeId = id; this.amount = n; } }
export class Box { constructor(n) { this.a = Array(n); this.size = n; } getItem(i) { return this.a[i]; } setItem(i, v) { this.a[i] = v; } addItem(it) { let n = it.amount; for (let i = 0; i < this.size && n; i++) { const s = this.a[i]; if (s?.typeId === it.typeId && s.amount < 64) { const k = Math.min(64 - s.amount, n); s.amount += k; n -= k; } } for (let i = 0; i < this.size && n; i++) if (!this.a[i]) { this.a[i] = new ItemStack(it.typeId, n); n = 0; } return n ? new ItemStack(it.typeId, n) : undefined; } }
export const O = [8064 - 256, 100, -2048 - 320], D = [512, 220, 512]; export const V = new Uint16Array(D[0] * D[1] * D[2]); export const boxes = new Map();
const ix = (x, y, z) => { x -= O[0]; y -= O[1]; z -= O[2]; if (x < 0 || y < 0 || z < 0 || x >= D[0] || y >= D[1] || z >= D[2]) return -1; return (x * D[1] + y) * D[2] + z; };
export const areas = new Map(); let loadT = 0;
const loaded = (x, z) => { for (const a of areas.values()) if (x >= a[0] && x <= a[2] && z >= a[1] && z <= a[3] && system.currentTick >= a[4]) return true; return false; };
export const stats = { set: 0, fill: 0, air: 0, un: 0 };
class Block { constructor(x, y, z) { this.location = { x, y, z }; this.i = ix(x, y, z); } get permutation() { return PER[V[this.i]]; } get typeId() { return this.permutation.type.id; } get isLiquid() { return this.typeId === "minecraft:water"; }
  setType(id) { V[this.i] = BlockPermutation.resolve(id).n; boxes.delete(this.i); } setPermutation(p) { V[this.i] = p.n; boxes.delete(this.i); }
  getItemStack(n = 1) { return this.typeId === "minecraft:air" ? undefined : new ItemStack(this.typeId, n); }
  getComponent(c) { if (c !== "minecraft:inventory" || !/chest|barrel/.test(this.typeId)) return; let b = boxes.get(this.i); if (!b) boxes.set(this.i, b = new Box(27)); return { container: b }; } }
export const ents = [];
export const dim = { id: "minecraft:overworld", getBlock({ x, y, z }) { if (!loaded(x, z)) return undefined; const b = new Block(x, y, z); return b.i < 0 ? undefined : b; },
  setBlockPermutation(l, p) { if (!loaded(l.x, l.z)) { stats.un++; throw new Error("unloaded"); } const i = ix(l.x, l.y, l.z); if (i < 0) throw new Error("outside " + JSON.stringify(l)); V[i] = p.n; stats.set++; },
  fillBlocks(v, p) { if (typeof p === "string") p = BlockPermutation.resolve(p); const a = v.from, b = v.to; if ((b.x - a.x + 1) * (b.y - a.y + 1) * (b.z - a.z + 1) > 32768) throw new Error("too big"); if (b.x < a.x || b.y < a.y || b.z < a.z) throw new Error("inside out"); if (![[a.x, a.z], [b.x, b.z], [a.x, b.z], [b.x, a.z]].every((q) => loaded(...q))) { stats.un++; throw new Error("unloaded"); } stats[p === AIRP ? "air" : "fill"]++; for (let x = a.x; x <= b.x; x++) for (let y = a.y; y <= b.y; y++) { const i = ix(x, y, a.z); if (i < 0) throw new Error("outside " + [x, y, a.z]); V.fill(p.n, i, i + b.z - a.z + 1); } },
  containsBlock(v) { const a = v.from, b = v.to; for (let x = a.x; x <= b.x; x++) for (let y = a.y; y <= b.y; y++) { const i = ix(x, y, a.z); for (let k = i; k <= i + b.z - a.z; k++) if (V[k]) return true; } return false; },
  runCommand(c) { cmds.push(c); const w = c.split(" "); if (w[0] === "tickingarea") { if (w[1] === "remove") { const h = areas.delete(w[2]); return { successCount: h ? 1 : 0 }; } if (areas.size >= 10) return { successCount: 0 }; const n = w.slice(2, 8).map(Number); if (((n[3] - n[0] + 1) / 16) * ((n[5] - n[2] + 1) / 16) > 100) throw new Error("area too big"); areas.set(w[8], [n[0], n[2], n[3], n[5], system.currentTick + 5]); } return { successCount: 1 }; },
  getEntities(q) { const L = q.location, v = q.volume; return ents.filter((e) => !q.excludeTypes.includes(e.typeId) && e.location.x >= L.x && e.location.x <= L.x + v.x + 1 && e.location.z >= L.z && e.location.z <= L.z + v.z + 1); }, spawnItem() {} };
const signal = () => { const f = []; return { subscribe: (g) => (f.push(g), g), fire: (e) => { for (const g of f) g(e); return e; } }; };
const sigs = () => new Proxy({}, { get: (t, k) => (t[k] ??= signal()) });
export const props = new Map(); export const players = [];
export const world = { getDimension: () => dim, getAllPlayers: () => players, getPlayers: () => players, beforeEvents: sigs(), afterEvents: sigs(), getDynamicProperty: (k) => props.get(k), setDynamicProperty: (k, v) => { if (typeof v === "string" && Buffer.byteLength(v) > 32767) throw new Error("property too long"); v === undefined ? props.delete(k) : props.set(k, v); } };
const every = [], later = []; export const system = { currentTick: 0, afterEvents: sigs(), run: (f) => later.push([system.currentTick + 1, f]), runTimeout: (f, n = 1) => later.push([system.currentTick + n, f]), runInterval: (f, n = 1) => every.push([f, n]) };
export function ticks(n, until) { for (let i = 0; i < n; i++) { system.currentTick++; for (const [f, k] of every) if (system.currentTick % k === 0) f(); for (let j = later.length - 1; j >= 0; j--) if (later[j][0] <= system.currentTick) later.splice(j, 1)[0][1](); if (until?.()) return i; } return n; }
export function player(id, cls, x = 0) { const p = { id, name: id, d: { cls }, typeId: "minecraft:player", isValid: true, location: { x, y: 70, z: 0 }, dimension: dim, said: [], bars: [], answers: [], pr: {}, mode: "Survival", sendMessage(t) { this.said.push(t); }, playSound() {}, addEffect() {}, runCommand() {}, teleport(l) { this.location = { ...l }; }, getGameMode() { return this.mode; }, getDynamicProperty(k) { return this.pr[k]; }, setDynamicProperty(k, v) { this.pr[k] = v; }, inv: new Box(36), getComponent() { return { container: this.inv }; } }; p.onScreenDisplay = { setActionBar: (t) => p.bars.push(t), setTitle: (t) => p.said.push(t) }; players.push(p); return p; }
