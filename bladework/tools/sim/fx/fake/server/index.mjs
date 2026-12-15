// Stand-in that records particles; everything unknown is a harmless deep proxy.
const deep = () => { const f = function () { return deep(); }; return new Proxy(f, { get: (t, k) => k === Symbol.toPrimitive ? () => 0 : k === "then" ? undefined : k === Symbol.iterator ? function* () {} : deep(), apply: () => deep(), construct: () => deep() }); };
const timers = []; let seq = 1;
export const system = {
  currentTick: 0,
  runInterval(fn, n = 1) { const id = seq++; timers.push({ id, fn, n, at: system.currentTick + n, loop: true }); return id; },
  runTimeout(fn, n = 1) { const id = seq++; timers.push({ id, fn, n, at: system.currentTick + Math.max(1, n) }); return id; },
  runJob() {}, run(fn) { return system.runTimeout(fn, 1); },
  clearRun(id) { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
  afterEvents: deep(), beforeEvents: deep(),
};
export function tick(n = 1, each) {
  for (let k = 0; k < n; k++) {
    system.currentTick++;
    for (const t of [...timers]) if (t.at <= system.currentTick && timers.includes(t)) { if (t.loop) t.at = system.currentTick + t.n; else timers.splice(timers.indexOf(t), 1); try { t.fn(); } catch (e) { if (process.env.DBG) console.error(e); } }
    each?.(system.currentTick);
  }
}
export const rec = [];
export class MolangVariableMap {
  constructor() { this.v = {}; }
  setFloat(k, x) { this.v[k.replace(/^variable\./, "")] = x; }
  setVector3(k, x) { this.v[k.replace(/^variable\./, "")] = { ...x }; }
  setColorRGB(k, c) { const n = k.replace(/^variable\./, ""); this.v[n] = { r: c.red, g: c.green, b: c.blue, a: 1 }; }
  setColorRGBA(k, c) { const n = k.replace(/^variable\./, ""); this.v[n] = { r: c.red, g: c.green, b: c.blue, a: c.alpha }; }
  setSpeedAndDirection(k, s, d) { const n = k.replace(/^variable\./, ""); this.v[n + "_speed"] = s; this.v[n + "_direction_x"] = d.x; this.v[n + "_direction_y"] = d.y; this.v[n + "_direction_z"] = d.z; }
}
const P = (id, at, yaw = 0) => {
  const e = deep();
  const o = {
    id, typeId: "minecraft:player", name: "p", location: { ...at }, rot: { x: 0, y: yaw }, isValid: true, isOnGround: true, isSneaking: false, selectedSlotIndex: 0,
    getRotation() { return this.rot; }, setRotation(r) { this.rot = r; },
    getHeadLocation() { return { x: this.location.x, y: this.location.y + 1.62, z: this.location.z }; },
    getViewDirection() { const r = (this.rot.y * Math.PI) / 180, pr = (this.rot.x * Math.PI) / 180; return { x: -Math.sin(r) * Math.cos(pr), y: -Math.sin(pr), z: Math.cos(r) * Math.cos(pr) }; },
    getVelocity() { return { x: 0, y: 0, z: 0 }; }, teleport(l, o2) { this.location = { ...l }; if (o2?.rotation) this.rot = o2.rotation; },
    applyKnockback() {}, addEffect() {}, removeEffect() {}, runCommand() { return { successCount: 1 }; }, playSound() {}, hasTag() { return false; }, getTags() { return []; }, addTag() {}, removeTag() {},
    getDynamicProperty() { return undefined; }, setDynamicProperty() {}, getProperty() { return undefined; }, setProperty() {},
    getComponent() { return deep(); }, getEffect() { return undefined; }, applyDamage() { return true; }, kill() {}, remove() {},
    dimension: null,
  };
  return new Proxy(o, { get: (t, k) => (k in t ? t[k] : e[k]) });
};
export const dim = {
  id: "minecraft:overworld",
  spawnParticle(id, loc, m) { rec.push({ t: system.currentTick, id, loc: { ...loc }, v: { ...(m?.v ?? {}) } }); },
  getPlayers() { return [...players]; }, getEntities() { return []; }, getEntitiesAtBlockLocation() { return []; },
  getBlock(l) { return { isAir: l.y >= 0, isLiquid: false, typeId: l.y >= 0 ? "minecraft:air" : "minecraft:stone", location: l, permutation: deep(), above: () => null, below: () => null }; },
  getBlockFromRay(from, d, o) { if (d.y < -0.1) { const t = from.y / -d.y; if (t <= (o?.maxDistance ?? 1e9)) return { block: { location: { x: Math.floor(from.x), y: -1, z: Math.floor(from.z) }, isAir: false, typeId: "minecraft:stone" }, faceLocation: { x: 0.5, y: 1, z: 0.5 } }; } return undefined; },
  getEntitiesFromRay() { return []; }, spawnEntity() { return deep(); }, playSound() {}, runCommand() { return { successCount: 0 }; }, setBlockType() {}, setBlockPermutation() {}, getTopmostBlock(l) { return { location: { x: l.x, y: -1, z: l.z } }; },
  heightRange: { min: -64, max: 320 },
};
const players = [];
export const mkPlayer = (at, yaw) => { const p = P("p" + seq++, at, yaw); p.dimension = dim; players.push(p); return p; };
const W = { getDimension: () => dim, getAllPlayers: () => [...players], getPlayers: () => [...players], getEntity: (id) => players.find((p) => p.id === id), afterEvents: deep(), beforeEvents: deep(), scoreboard: deep(), getDynamicProperty: () => undefined, setDynamicProperty() {} };
export const world = new Proxy(W, { get: (t, k) => (k in t ? t[k] : deep()) });
export const EntityDamageCause = new Proxy({}, { get: (t, k) => String(k) });
export const EquipmentSlot = new Proxy({}, { get: (t, k) => String(k) });
export const ItemLockMode = new Proxy({}, { get: (t, k) => String(k) });
export const StructureSaveMode = new Proxy({}, { get: (t, k) => String(k) });
export class ItemStack { constructor(t, n = 1) { this.typeId = t; this.amount = n; } getComponent() { return deep(); } setLore() {} getLore() { return []; } }
export const Block = deep(), BlockPermutation = deep(), Dimension = deep(), Entity = function () {}, Player = function () {}, ScreenDisplay = deep();
