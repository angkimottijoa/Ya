// What is written for the game's own inventory: 19 lines of at most 50, in the order tools/lineage_inv.py reads, written once and not again until a number changes; the tool stays locked where it is.   node sheetcheck.mjs <pack>   (beside the stand-in game of forms.mjs)
import { world, Player, tick, ItemStack } from "@minecraft/server";
const L = console.log; let bad = 0; const ok = (c, t) => { L(c ? "ok  " : "FAIL", t); if (!c) bad++; }; console.log = () => {}; console.warn = () => {};
await import(`./${process.argv[2]}/main.js`); const m = await import(`./${process.argv[2]}/invsheet.js`), pl = await import(`./${process.argv[2]}/player.js`), it = await import(`./${process.argv[2]}/itemlore.js`);
const d = world.getDimension("overworld"), p = new Player("a", d, { x: 0, y: 0, z: 0 }); d._e.add(p); p._max = p._hp = 100; world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); await tick(60);
const c = p._inv, get = () => c.getItem(8); p.selectedSlotIndex = 0; await tick(120);
const a = get(); ok(a?.typeId === "rpg:menu" && a.lockMode === "slot", "the tool is in its slot, locked"); const S = a.getLore(); L(S);
ok(S.length === 19 && S.every(l => l.length <= 50 && l.length), "19 lines, none too long, none empty"); ok(S.slice(1, 14).filter((_, i) => i % 2 === 0).every(l => l === "§r "), "an empty line between");
ok(m.write(p) === false, "not written again"); it.applyLore?.(a); ok(a.getLore().join() === S.join(), "not rewritten as other things are");
pl.data(p).xp = Math.floor(pl.xpNeed(pl.data(p).lv) / 2); p.selectedSlotIndex = 8; ok(m.write(p) === false, "left alone while in the hand"); p.selectedSlotIndex = 0; ok(m.write(p) && get().getLore()[4].startsWith("§r§a" + "|".repeat(20) + "§8"), "half way: half the bar");
// a full bag with other things where the tool belongs: the menu still opens; in survival nothing is moved out, in creative the tool comes back and what lay there falls at their feet
const UI = await import("@minecraft/server-ui"); let shown = 0; const show = UI.ActionFormData.prototype.show; UI.ActionFormData.prototype.show = function (...q) { shown++; return Promise.resolve({ canceled: true, cancelationReason: "UserClosed" }); };
const fallen = []; d.spawnItem = (v) => { fallen.push(v); return { applyImpulse() {} }; }; for (let i = 0; i < c.size; i++) c.setItem(i, new ItemStack("minecraft:zombie_spawn_egg", 1));
p.getGameMode = () => "Survival"; await tick(45); ok(get().typeId === "minecraft:zombie_spawn_egg" && !fallen.length, "survival, full: nothing of theirs is moved out"); p.selectedSlotIndex = 8; await tick(8); ok(shown > 0 && p.selectedSlotIndex !== 8, "and the menu opens all the same");
p.getGameMode = () => "Creative"; await tick(45); ok(get().typeId === "rpg:menu" && fallen.length === 1, "creative, full: the tool is back, one thing at their feet"); await tick(110); ok(get().getLore().length === 19, "with its numbers");
L(bad ? bad + " failed" : "all passed"); process.exit(bad ? 1 : 0);
