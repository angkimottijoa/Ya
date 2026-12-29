// Minimal stand-in for the game API, enough to drive the combat scripts.
const sig = () => { const subs = []; return { subscribe: f => subs.push(f), fire: e => subs.forEach(f => f(e)) }; };
export class MolangVariableMap { _f = {}; setFloat(k, v) { this._f[k] = v; } setColorRGB(k, c) { this._f[k] = c; } setColorRGBA(k, c) { this._f[k] = c; } setVector3(k, v) { this._f[k] = v; } }
export const EquipmentSlot = { Mainhand: "Mainhand", Offhand: "Offhand" };
export const InputPermissionCategory = { Camera: 1, Movement: 2, Jump: 6 };
export const EntityDamageCause = new Proxy({}, { get: (_, k) => k });
export class ItemStack { constructor(typeId, amount) { this.typeId = typeId; this.amount = amount; } getComponent() { return undefined; } }
const timers = []; const intervals = [];
export const system = {
  currentTick: 0,
  runTimeout(fn, d) { timers.push({ at: system.currentTick + d, fn }); },
  run(fn) { timers.push({ at: system.currentTick + 1, fn }); },
  runInterval(fn) { intervals.push(fn); },
  afterEvents: { scriptEventReceive: sig() },
};
export const log = [];
const board = new Map();
export const ItemTypes = { get: id => (globalThis.__items ?? []).includes(id) || id.startsWith("bw:") ? { id } : undefined };
export const ScreenDisplay = class {};
export class Entity {
  constructor(typeId, x, z, hp = 20) { this.id = String(Entity.n = (Entity.n ?? 0) + 1); this.typeId = typeId; this.location = { x, y: 0, z }; this.hp = hp; this.max = hp; this.isValid = true; this.effects = {}; this.dimension = dimension; dimension.entities.push(this); }
  getComponent(n) {
    const self = this;
    if (n === "minecraft:health") return { get currentValue() { return self.hp; }, effectiveMax: self.max, setCurrentValue(v) { self.hp = v; if (v <= 0) self.die(); }, resetToMaxValue() { self.hp = self.max; } };
    if (n === "minecraft:equippable") return { getEquipment: slot => slot === "Offhand" ? self.off : self.held };
    if (n === "minecraft:projectile") return { set owner(v) { self.owner = v; }, shoot(v) { self.shot = v; } };
    if (n === "minecraft:inventory") return { container: { addItem: i => log.push("give " + i.typeId), getItem: () => self.held, setItem() {} } };
    return undefined;
  }
  die() { this.isValid = false; log.push(`dead ${this.typeId}#${this.id}`); }
  applyDamage(a, opt) {
    if (!this.isValid) return false;
    const pre = { hurtEntity: this, damage: a, damageSource: { cause: opt?.cause, damagingEntity: opt?.damagingEntity }, cancel: false };
    world.beforeEvents.entityHurt.fire(pre);
    if (pre.cancel) { log.push(`cancel ${this.typeId}#${this.id}`); return false; }
    const res = this.effects.resistance?.amplifier ?? -1;
    const dmg = a * Math.max(0, 1 - 0.2 * (res + 1));
    if (dmg <= 0) return false;
    this.hp -= dmg; log.push(`dmg ${this.typeId}#${this.id} ${dmg.toFixed(2)}`);
    world.afterEvents.entityHurt.fire({ hurtEntity: this, damage: dmg, damageSource: { cause: opt?.cause, damagingEntity: opt?.damagingEntity } });
    if (this.hp <= 0) this.die();
    return true;
  }
  getTags() { return [...(this.tags ?? [])]; } addTag(t) { (this.tags ??= new Set()).add(t); return true; } removeTag(t) { return this.tags?.delete(t) ?? false; } hasTag(t) { return this.tags?.has(t) ?? false; }
  kill() { this.hp = 0; this.die(); }
  playAnimation(a) { if (!(this instanceof Player)) log.push(`mobanim #${this.id} ${a}`); else log.push('anim ' + a); } /* mobanim */
  clearVelocity() {} applyImpulse(v) { if (this instanceof Player) throw new Error('no impulse on players'); log.push(`kb #${this.id} ${Math.hypot(v.x, v.z).toFixed(2)} ${v.y}`); }
  applyKnockback(v, up) { if (typeof v !== "object") throw new Error("old signature"); log.push(`kb #${this.id} ${Math.hypot(v.x, v.z).toFixed(2)} ${up}`); }
  addEffect(id, dur, o) { this.effects[id] = { until: system.currentTick + dur, amplifier: o.amplifier }; }
  removeEffect(id) { delete this.effects[id]; }
  getViewDirection() { return { x: 0, y: 0, z: 1 }; }
  teleport(to, o) { this.location = { x: to.x, y: to.y, z: to.z }; this.rot = o?.rotation; log.push(`move #${this.id}`); }
  setProperty(k, v) { (this.properties ??= {})[k] = v; } getProperty(k) { return this.properties?.[k]; } getRotation() { return this.rot ?? { x: 0, y: 0 }; }
  remove() { this.isValid = false; log.push(`remove ${this.typeId}#${this.id}`); }
  tryTeleport(to) { this.location = { x: to.x, y: to.y, z: to.z }; log.push(`tp #${this.id}`); return true; }
  getVelocity() { return this.vel ?? { x: 0, y: 0, z: 0 }; }
}
export class Player extends Entity {
  constructor(x, z) { super("minecraft:player", x, z); this.props = {}; this.isSneaking = false; this.isSprinting = false; this.isOnGround = true; this.isFalling = false; this.selectedSlotIndex = 0; this.bar = "";
    this.camera = { setCamera: (p, o) => { this.cam = o; log.push('camera ' + p + (o?.easeOptions ? ' ease ' + o.easeOptions.easeTime : '')); }, clear: () => log.push('camera clear'), fade: o => log.push('fade ' + o.fadeTime.fadeOutTime.toFixed(1)) }; this.inputInfo = { getMovementVector: () => this.move ?? { x: 0, y: 0 } };
    this.onScreenDisplay = { setActionBar: m => { this.bar = JSON.stringify(m); }, setTitle: m => log.push('title ' + JSON.stringify(m)) }; }
  getDynamicProperty(k) { return this.props[k]; } setDynamicProperty(k, v) { this.props[k] = v; }
  setOnFire() {} runCommand(c) { log.push('cmd ' + c); } sendMessage(m) { log.push("msg " + JSON.stringify(m)); }
  getGameMode() { return "Survival"; } spawnParticle(id) { this.seen = (this.seen ?? 0) + (id === 'bw:focus' ? 1 : 0); } getHeadLocation() { return { x: this.location.x, y: 1.62, z: this.location.z }; } getRotation() { return { x: 0, y: 37 }; }
}
export const dimension = { entities: [], playSound() {}, spawnParticle() {}, wall: null,
  getBlockFromRay(o, d, opt) { return this.wall && this.wall <= opt.maxDistance ? { block: { location: { x: Math.floor(o.x + d.x * this.wall), y: Math.floor(o.y + d.y * this.wall), z: Math.floor(o.z + d.z * this.wall) } }, faceLocation: { x: 0.5, y: 0.5, z: 0.5 } } : undefined; },
  spawnEntity(id, loc, o) { if (this.noSpawn) throw new Error('cannot spawn'); log.push(`summon ${id}`); const e = new Entity(id, loc.x, loc.z, 1); e.hp = 1; this.lastSpawn = e; (this.spawns ??= []).push(e); return e; },
  getPlayers(q) { return this.entities.filter(e => e.isValid && e instanceof Player && Math.hypot(e.location.x - q.location.x, e.location.z - q.location.z) <= q.maxDistance); },
  getEntities(q) { return this.entities.filter(e => e.isValid && (!q.type || e.typeId === q.type) && (!q.families || (q.families.includes('bw_titan') ? /bw:(thorn_king|coil_sovereign)/ : q.families.includes('bw_duelist') ? /bw:(duelist|blademaster|ravener|serion|mirelle|garrod)/ : q.families.includes("bw_rival") ? /bw:(serion|mirelle|garrod)/ : q.families.includes('rpg_mob') ? /^rpg:m_/ : /zombie|skeleton|enderman|husk|warden|spider/).test(e.typeId)) && Math.hypot(e.location.x - q.location.x, e.location.z - q.location.z) <= q.maxDistance); } };
export const world = {
  gameRules: { pvp: true },
  scoreboard: { getObjective: id => board.get(id), addObjective: id => { const m = new Map(); const o = { id, isValid: true, getScore: e => m.get(e.id), setScore: (e, v) => m.set(e.id, v) }; board.set(id, o); return o; } },
  getAllPlayers: () => dimension.entities.filter(e => e instanceof Player && e.isValid),
  afterEvents: { entityHurt: sig(), playerSwingStart: sig(), itemUse: sig(), playerSpawn: sig(), playerLeave: sig(), playerButtonInput: sig(), itemReleaseUse: sig(), projectileHitEntity: sig(), entityDie: sig() },
  beforeEvents: { entityHurt: sig() },
};
export function tick(n = 1) {
  for (let i = 0; i < n; i++) {
    system.currentTick++;
    for (const e of dimension.entities) for (const k in e.effects) if (e.effects[k].until <= system.currentTick) delete e.effects[k];
    for (const t of timers.filter(t => t.at <= system.currentTick)) { timers.splice(timers.indexOf(t), 1); t.fn(); }
    intervals.forEach(f => f());
  }
}
