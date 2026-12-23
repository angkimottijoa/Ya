import { world, system, Entity, Player, ItemStack, tick, dimension } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword"]; dimension.spawnParticle = () => {};
await import("./scripts/main.js"); const { clawHelp } = await import("./scripts/attack.js"); world.scoreboard.addObjective("bw_rpg_pow"); Math.random = () => .9;
const real = Entity.prototype.applyDamage; let block = false; Entity.prototype.applyDamage = function (a, o) { if (block) return false; const t = system.currentTick, h = this.hurtAt; if (h && t - h.t < 10) { if (a <= h.a) return false; const d = a - h.a; h.a = a; return real.call(this, d, o); } this.hurtAt = { t, a }; return real.call(this, a, o); };
const p = new Player(0, 0); p.held = new ItemStack("rpg:jt_warrior", 1); tick(3); const h = clawHelp(p), e = new Entity("minecraft:zombie", 0, 3, 1e5);
const go = n => { for (let i = 0; i < n; i++) { h.deal(e, 100); tick(2); } tick(60); };
go(8); console.log(e.hp === 1e5 - 800 ? "ok   eight quick blows of 100 all count" : "FAIL " + (1e5 - e.hp));
block = true; let calls = 0; const b = e.hp; go(5); block = false; tick(80); console.log(e.hp === b ? "ok   a foe that cannot be hurt owes nothing afterwards" : "FAIL " + (b - e.hp));
const q = new Player(0, 3); q.getComponent = Player.prototype.getComponent; const hq = q.hp; h.deal(q, 1e6); console.log("player lost", hq - q.hp, "of", hq);
