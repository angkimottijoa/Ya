// Bow (the vanilla bow, while battle mode is on): arrows feed the art gauge and the target's stagger meter, an arrow
// loosed right after a dodge hits harder, and with enough gauge a sneaking shot looses a volley.
import { world } from "@minecraft/server";
import { CFG } from "./config.js";
import { CLASSES } from "./moves.js";
import { getState, flash } from "./state.js";
import { noteDamage } from "./status.js";
import { now, alive, sfx, starburst, streak, embers } from "./util.js";
import { rpgOn } from "./rpg.js";

const VOLLEY = [-9, -4.5, 4.5, 9];     // extra arrows, degrees to either side
const fresh = new Map();               // arrow id -> { boosted }

function loose(player, dir, speed) {
  const head = player.getHeadLocation();
  const at = { x: head.x + dir.x * 1.2, y: head.y - 0.1 + dir.y * 1.2, z: head.z + dir.z * 1.2 };
  const arrow = player.dimension.spawnEntity("minecraft:arrow", at);
  const pc = arrow.getComponent("minecraft:projectile");
  pc.owner = player;
  pc.shoot({ x: dir.x * speed, y: dir.y * speed, z: dir.z * speed });
  return arrow;
}

world.afterEvents.itemReleaseUse.subscribe(ev => {
  try {
    const player = ev.source;
    if (ev.itemStack?.typeId !== "minecraft:bow" || !alive(player)) return;
    const st = getState(player), t = now();
    if (!st.mode) return;
    st.lastCombat = t;
    const boosted = t < st.buffUntil;                      // loosed right after a just dodge
    st.bowShot = { t, boosted };
    const drawn = ev.useDuration === undefined ? true : Math.abs(ev.useDuration) > 8;
    const armed = rpgOn() ? t - st.keyAt <= CFG.KEY_VOLLEY : player.isSneaking;
    if (!armed || (!st.free && st.gauge < CLASSES.bow.cost) || !drawn) return;
    st.keyAt = -999;
    if (!st.free) st.gauge -= CLASSES.bow.cost;
    flash(st, "bw.skill.bow", t, 30);
    const v = player.getViewDirection(), dim = player.dimension, head = player.getHeadLocation();
    for (const deg of VOLLEY) {
      const a = deg * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
      const dir = { x: v.x * c - v.z * s, y: v.y, z: v.x * s + v.z * c };
      try { fresh.set(loose(player, dir, 3).id, { boosted }); } catch { /* arrows unavailable */ }
      streak(dim, { x: head.x + dir.x * 3, y: head.y + dir.y * 3, z: head.z + dir.z * 3 }, dir, 5, [1, 0.2, 0.25]);
    }
    starburst(dim, { x: head.x + v.x, y: head.y + v.y, z: head.z + v.z }, 1.8, [1, 0.3, 0.3]);
    sfx(player, "bw.swing_heavy", 1, 1.3); sfx(player, "bw.draw", 0.8, 1.2);
  } catch (err) { console.warn(`[Bladework] bow: ${err}`); }
});

world.afterEvents.projectileHitEntity.subscribe(ev => {
  try {
    const player = ev.source, target = ev.getEntityHit()?.entity;
    if (!alive(player) || player.typeId !== "minecraft:player" || !alive(target) || ev.projectile?.typeId !== "minecraft:arrow") return;
    const st = getState(player), t = now();
    if (!st.mode) return;
    const info = fresh.get(ev.projectile.id) ?? st.bowShot;
    fresh.delete(ev.projectile.id);
    st.gauge = Math.min(CFG.GAUGE_MAX, st.gauge + CLASSES.bow.gain);
    st.lastCombat = t;
    noteDamage(target, 6);                                  // arrows wear a target down towards a stun too
    const l = target.location, at = { x: l.x, y: l.y + 1, z: l.z };
    starburst(target.dimension, at, 1.4, [1, 1, 1]); embers(target.dimension, at, [1, 0.2, 0.2]);
    if (info?.boosted && t - (st.bowShot?.t ?? -99) < 60) {
      try { target.applyDamage(4, { cause: "projectile", damagingEntity: player }); } catch { /* gone */ }
      starburst(target.dimension, at, 2.4, [1, 0.85, 0.3]);
      st.buffUntil = 0;
    }
  } catch (err) { console.warn(`[Bladework] arrow: ${err}`); }
});
