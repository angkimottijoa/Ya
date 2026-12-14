// Stand-in for @minecraft/server, just enough for arcania/add/bp/scripts/boss2.js and boss2_defs.js (see ../boss2_engine.mjs).
export const EntityDamageCause = { entityAttack: "entityAttack", none: "none" };
const timers = []; let seq = 1;
export const system = {
  currentTick: 0,
  runInterval(fn, n = 1) { const id = seq++; timers.push({ id, fn, n, at: system.currentTick + n, loop: true }); return id; },
  runTimeout(fn, n = 1) { const id = seq++; timers.push({ id, fn, n, at: system.currentTick + Math.max(1, n) }); return id; },
  clearRun(id) { const i = timers.findIndex((t) => t.id === id); if (i >= 0) timers.splice(i, 1); },
};
export function tick(n = 1, each) {
  for (let k = 0; k < n; k++) {
    system.currentTick++;
    for (const t of [...timers]) if (t.at <= system.currentTick && timers.includes(t)) { if (t.loop) t.at = system.currentTick + t.n; else timers.splice(timers.indexOf(t), 1); t.fn(); }
    each?.(system.currentTick);
  }
}
export const all = new Map();
export const log = [];
const dieSubs = [];
export const hooks = { damage: null };          // (target, amount, opts) => false | number: the other pack's rules
export class Entity {
  constructor(typeId, x = 0, z = 0, hp = 100) {
    this.id = "e" + seq++; this.typeId = typeId; this.location = { x, y: 0, z }; this.tags = new Set(); this.props = { "rpg:attack_state": "idle" }; this.rot = { x: 0, y: 0 };
    this.health = { currentValue: hp, effectiveMax: hp, setCurrentValue: (v) => { this.health.currentValue = v; } }; this.dimension = dim; this.alive = true; this.effects = []; this.events = []; this.nameTag = "";
    this.onScreenDisplay = { setActionBar: (t) => log.push("bar " + t), setTitle: (t, o) => log.push("title " + t + " / " + (o?.subtitle ?? "")), updateSubtitle() {} };
    all.set(this.id, this);
  }
  isValid() { return this.alive; }
  getTags() { return [...this.tags]; } addTag(t) { this.tags.add(t); } removeTag(t) { this.tags.delete(t); } hasTag(t) { return this.tags.has(t); }
  getComponent(n) { return n === "minecraft:health" ? this.health : null; }
  getProperty(k) { return this.props[k]; } setProperty(k, v) { this.props[k] = v; }
  triggerEvent(e) { this.events.push(e); this.locked = e === "rpg:lock_for_attack" ? true : e === "rpg:unlock_after_attack" ? false : this.locked; }
  getRotation() { return this.rot; } setRotation(r) { this.rot = { ...r }; }
  getVelocity() { return { x: 0, y: 0, z: 0 }; }
  teleport(l, o) { this.location = { ...l }; if (o?.rotation) this.rot = { ...o.rotation }; }
  applyKnockback() { this.knocked = (this.knocked ?? 0) + 1; }
  addEffect(id, d, o) { this.effects.push(id); }
  runCommand(c) { log.push("cmd " + c); }
  playSound() {}
  remove() { this.alive = false; all.delete(this.id); }
  kill() { this.alive = false; this.health.currentValue = 0; all.delete(this.id); for (const f of dieSubs) f({ deadEntity: this }); }
  applyDamage(amount, opts = {}) {
    if (!this.alive) return false;
    const r = hooks.damage ? hooks.damage(this, amount, opts) : amount;
    if (r === false) return false;
    this.health.currentValue -= r; if (this.health.currentValue <= 0) this.kill();
    return true;
  }
}
const near = (o) => [...all.values()].filter((e) => e.alive && (!o?.location || Math.hypot(e.location.x - o.location.x, e.location.z - o.location.z) <= (o.maxDistance ?? 1e9)));
export const dim = {
  getPlayers: (o) => near(o).filter((e) => e.typeId === "minecraft:player"),
  getEntities: (o = {}) => near(o).filter((e) => (!o.type || e.typeId === o.type) && !(o.excludeTypes ?? []).includes(e.typeId) && !(o.excludeTags ?? []).some((t) => e.tags.has(t)) && (!o.tags || o.tags.every((t) => e.tags.has(t)))),
  spawnEntity: (id, at) => { const e = new Entity(id, at.x, at.z, 86); e.location.y = at.y; return e; },
  getBlockFromRay: (from, d) => (d.y < 0 ? { block: { location: { x: Math.floor(from.x), y: -1, z: Math.floor(from.z) } } } : null),
};
export const world = {
  getEntity: (id) => all.get(id), getDimension: () => dim,
  afterEvents: { entityDie: { subscribe: (f) => dieSubs.push(f) } },
};
