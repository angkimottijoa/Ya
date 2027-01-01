// Bladework Combat - entry point. Wires game events to the combat modules.
import { world, system, ItemStack, EntityDamageCause } from "@minecraft/server";
import { CFG } from "./config.js";
import { classify } from "./weapons.js";
import { getState, dropState } from "./state.js";
import { homeView, now, alive, shake, paceTick, paceDrop, unplant } from "./util.js";
import { onSwing, isInternal, HAS_BEFORE, startArt, clawHelp, mayStrike } from "./attack.js";
import { tickStatus, STUN, stun } from "./status.js";
import { interceptMobHit, startMobMove, isMobStrike, tickRpgMobs } from "./mobs.js";
import { tickDynamicCamera } from "./cinema.js";
import { tickOverlay, showLines, setStunVeil } from "./overlay.js";
import "./bow.js";
import { CLASSES } from "./moves.js";
import { tickMasters } from "./master.js";
import { tickBeasts } from "./beast.js";
import { tickTitans } from "./titan.js";
import { tickRivals } from "./rivals.js";                       // (after titan.js: it adds to what that one sets for parries)
import { tickElements } from "./elements.js";
import { tickFeel } from "./feel.js";
import { tickDefense, onJumpPress, onParryKey, judge, applyVerdict, hitReaction, onPlayerHurtLegacy } from "./defense.js";
import { tickLiving, tickPlainCamera, release } from "./living.js";
import { drawHud } from "./hud.js";
import { openMenu, toggleMode } from "./menu.js";
import { tigerClaw } from "./tiger.js";
import { QI_SWORDS } from "./qi.js";
import { rpgOn, isRpgBoss } from "./rpg.js";
import { vermilion } from "./jujak.js";
import { action } from "./living.js";
import { paceLoad } from "./load.js";

const CODEX = "bw:combat_codex";
const isPlayer = e => e?.typeId === "minecraft:player";
const HAS_BUTTONS = !!world.afterEvents.playerButtonInput;
const guarded = (label, fn) => (...args) => { try { fn(...args); } catch (err) { console.warn(`[Bladework] ${label}: ${err}`); } };

system.runInterval(() => {
  const t = now(); paceLoad();
  guarded("status", tickStatus)();
  guarded("masters", tickMasters)(t);
  guarded("beasts", tickBeasts)(t);
  guarded("titans", tickTitans)(t);
  guarded("rivals", tickRivals)(t);
  guarded("rpg-mobs", tickRpgMobs)(t);
  guarded("elements", tickElements)(t);
  guarded("feel", tickFeel)(t);
  for (const player of world.getAllPlayers()) {
    guarded("tick", () => {
      if (!alive(player)) return;
      const st = getState(player); paceTick(player);
      tickOverlay(player, st, t);
      if (!st.mode) { if (st.living || (st.animUntil && t >= (st.stunUntil ?? 0))) release(player, st); tickPlainCamera(player, st); tickDynamicCamera(player, st, null, t); return; }
      const w = classify(player);
      tickDefense(player, st, w, t, true);
      if (st.artAsked === t && w) startArt(player, st, w);
      tickLiving(player, st, w, t);
      tickPlainCamera(player, st);
      tickDynamicCamera(player, st, w, t);
      if (t % CFG.HUD_INTERVAL === 0) drawHud(player, st, w, t);
    })();
  }
}, 1);

// Before damage lands: dodges, guards and parries stop it, and normal melee clicks become combat moves.
world.beforeEvents?.entityHurt?.subscribe(guarded("before-hurt", ev => {
  const hurt = ev.hurtEntity, src = ev.damageSource, t = now();
  // a humanoid mob's instant melee hit becomes a wind-up and a strike (on anyone, so their fights have motions too)
  const mob = src.damagingEntity;
  if (mob && !isPlayer(mob) && src.cause === EntityDamageCause.entityAttack && !src.damagingProjectile && !isMobStrike()) {
    if (isRpgBoss(mob) && !mob.hasTag("b2_strike")) { ev.cancel = true; return; }      // an Arcania boss hurts only through its announced moves
    const what = interceptMobHit(mob);
    if (what) {
      ev.cancel = true;
      if (what === "start") { const damage = ev.damage; system.run(guarded("mob-move", () => startMobMove(mob, hurt, damage))); }
      return;
    }
  }
  if (isPlayer(hurt) && isPlayer(src.damagingEntity) && hurt.id !== src.damagingEntity.id && !mayStrike(src.damagingEntity, hurt)) { ev.cancel = true; return; }
  if (isPlayer(hurt)) {
    const st = getState(hurt), w = classify(hurt);
    const verdict = judge(hurt, st, w, src, ev.damage, t);
    if (verdict) ev.cancel = true;
    if (verdict) {
      const damage = ev.damage;
      system.run(guarded("guard", () => applyVerdict(hurt, st, w, verdict, src, damage, t)));
    }
    if (ev.cancel) return;
  }
  const by = src.damagingEntity;
  if (isPlayer(by) && src.cause === EntityDamageCause.entityAttack && !src.damagingProjectile && !isInternal(hurt.id)) {
    const st = getState(by);
    if (t < st.stunUntil || t < st.hitLockUntil) ev.cancel = true;   // stunned or just hit: cannot strike, whatever is held
    else if (st.mode && classify(by)) {
      ev.cancel = true;                                  // the move's own timed hits deal the damage instead
      system.run(guarded("attack", () => { if (alive(by)) onSwing(by); }));
    }
  }
}));

world.afterEvents.entityHurt.subscribe(guarded("hurt", ev => {
  const hurt = ev.hurtEntity, src = ev.damageSource, t = now();
  if (!alive(hurt) || !isPlayer(hurt)) return;
  const st = getState(hurt), w = classify(hurt);
  if (!HAS_BEFORE) { onPlayerHurtLegacy(hurt, st, w, ev, t); return; }
  if ((src.damagingEntity || src.damagingProjectile) && t >= (st.armorUntil ?? 0)) st.hitLockUntil = Math.max(st.hitLockUntil, t + STUN.HIT_LOCK);   // struck: no attacking for a moment
  hitReaction(hurt, st, w, ev.damage, t);
}));

// Arm swings start moves even when nothing is hit. Older engines lack the event; hits still start moves there.
world.afterEvents.playerSwingStart?.subscribe(guarded("swing", ev => {
  const source = ev.swingSource === undefined ? "attack" : String(ev.swingSource).toLowerCase();
  if (!alive(ev.player)) return;
  if (rpgOn() && !source.includes("drop") && ev.heldItemStack?.typeId.startsWith("rpg:cheque_")) { ev.player.runCommand("scriptevent rpg:cheque"); return; }      // (a cheque in the hand is cashed by any touch: Arcania's trade.js)
  if (source === "attack" || source === "mine") onSwing(ev.player);
  else if (!farAttack(ev.player)) lightKick(ev.player);
}));

world.afterEvents.playerButtonInput?.subscribe(guarded("button", ev => {
  if (String(ev.button).toLowerCase() !== "jump" || String(ev.newButtonState).toLowerCase() !== "pressed") return;
  const player = ev.player;
  if (!alive(player)) return;
  const st = getState(player);
  if (st.mode) onJumpPress(player, st, classify(player), now());
}));

// Using / interacting while holding the blade gives the view a small kick (weaker than a landed hit).
const lastKick = new Map();
/**
 * A long weapon (the spear) also attacks on "use": on touch screens a tap only swings the arm when it lands on something
 * within the game's own short reach, so a foe six blocks away could never be struck - the tap arrives as a "use" instead.
 * Returns true when it started (or queued) an attack.
 */
function farAttack(player) {
  const st = getState(player), w = classify(player);
  if (!st.mode || !w || !CLASSES[w.cls]?.far) return false;
  onSwing(player);
  return true;
}

function lightKick(player) {
  const st = getState(player), t = now();
  if (!st.mode || !classify(player) || t - (lastKick.get(player.id) ?? -99) < 4) return;
  lastKick.set(player.id, t);
  shake(player, 0.22, 0.1, "rotational");
}

world.afterEvents.itemUse.subscribe(guarded("use", ev => {
  if (ev.itemStack?.typeId !== CODEX) { if (!farAttack(ev.source)) lightKick(ev.source); return; }
  if (ev.source.isSneaking) toggleMode(ev.source); else openMenu(ev.source);
}));

/** The four elemental weapons, once per player (also to players who joined before they existed). */
function giveElemental(player, box) {
  if (player.getDynamicProperty("bw:init5")) return;
  player.setDynamicProperty("bw:init5", true);
  for (const id of ["bw:azure_spear", "bw:tide_spear", "bw:ember_dagger", "bw:storm_blade", "bw:frost_greatsword"]) box?.addItem(new ItemStack(id, 1));
}

world.afterEvents.playerSpawn.subscribe(guarded("spawn", ev => {
  const player = ev.player;
  try { player.playAnimation("animation.bw.none", { blendOutTime: 0 }); } catch { /* not ready */ }      // (no clip of the last life plays on)
  unplant(player);                         // (an art's hold on their feet never outlives them)
  dropState(player.id);                    // fresh combat state on (re)spawn
  homeView(player, getState(player));      // (a showpiece camera must never outlive a death; the view they chose does)
  if (ev.initialSpawn && rpgOn()) {        // with the Arcania RPG pack: its own weapons are the weapons; only the Codex (settings, move list)
    if (!player.getDynamicProperty("bw:init")) {
      player.setDynamicProperty("bw:init", true);
      player.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(CODEX, 1));
      player.sendMessage({ translate: "bw.msg.welcome" });
    }
    return;
  }
  if (ev.initialSpawn) giveElemental(player, player.getComponent("minecraft:inventory")?.container);
  if (!ev.initialSpawn || player.getDynamicProperty("bw:init4")) return;
  player.setDynamicProperty("bw:init4", true);
  const box = player.getComponent("minecraft:inventory")?.container;
  if (!player.getDynamicProperty("bw:init")) box?.addItem(new ItemStack(CODEX, 1));
  if (!player.getDynamicProperty("bw:init3")) box?.addItem(new ItemStack("bw:iron_blade", 1));
  box?.addItem(new ItemStack("bw:iron_spear", 1)); box?.addItem(new ItemStack("bw:iron_dagger", 1));
  player.setDynamicProperty("bw:init", true);
  giveElemental(player, box);
  player.sendMessage({ translate: "bw.msg.welcome" });
}));

// Another world: the game lets go of the camera on the way there
world.afterEvents.playerDimensionChange?.subscribe(ev => { for (const k of [2, 20]) after(k, () => { const p = ev.player; if (!alive(p)) return; const st = getState(p); if (now() >= (st.cineUntil ?? 0) && st.mode && st.cam) homeView(p, st); }); });

// How much is left of a duelist: over its own head, once it has been struck (there is no bar at the top of the screen)
const BAR = 12;
world.afterEvents.entityHurt.subscribe(ev => { const e = ev.hurtEntity; try { if (!e?.typeId.startsWith("bw:") || !e.matches({ families: ["bw_duelist"] })) return; const h = e.getComponent("minecraft:health"), k = Math.max(0, Math.min(BAR, Math.ceil(h.currentValue / h.effectiveMax * BAR))); e.nameTag = `§c${"▌".repeat(k)}§8${"▌".repeat(BAR - k)}`; } catch { /* gone */ } });

world.afterEvents.playerLeave.subscribe(ev => { dropState(ev.playerId); paceDrop(ev.playerId); lastKick.delete(ev.playerId); });

system.afterEvents.scriptEventReceive.subscribe(guarded("scriptevent", ev => {
  const player = ev.sourceEntity;
  if (ev.id === "bw:groggy" && player && !isPlayer(player) && alive(player)) { stun(player, Math.max(20, Math.min(200, parseInt(ev.message) || 80)), true); return; }   // an Arcania boss's stance broke: open to an execution
  if (!isPlayer(player)) return;
  if (ev.id === "bw:menu") openMenu(player);
  else if (ev.id === "bw:parry") onParryKey(player, getState(player), now());                       // the parry button (Line Age hands on hotbar slot 8)
  else if (ev.id === "bw:view") { const st = getState(player); if (now() >= (st.cineUntil ?? 0)) homeView(player, st); }      // Line Age hands the view back after a scene or a talk: straight to the one they chose
  else if (ev.id === "bw:toggle") toggleMode(player);
  else if (ev.id === "bw:gauge") getState(player).artAt = 0;
  else if (ev.id === "bw:lines") showLines(getState(player), now(), 60);            // overlay checks: 3 s of focus lines
  else if (ev.id === "bw:claw") {                                                                      // the White Tiger's claw marks, on their own (a test): /scriptevent bw:claw <ang> <size>
    const [ang, size] = (ev.message ?? "").trim() ? ev.message.trim().split(/\s+/).map(Number) : [];
    tigerClaw(player, clawHelp(player), 3, { ang: Number.isFinite(ang) ? ang : -45, size: Number.isFinite(size) && size > 0 ? size : 1 });
  }
  else if (ev.id === "bw:qikit") giveQiKit(player, parseInt(ev.message) || 1);                    // the qi test swords, a page at a time
  else if (ev.id === "bw:jujak") vermilion(player, clawHelp(player), 7, name => action(player, getState(player), name, now()), getState(player));   // the Vermilion Bird's art, on its own (a test)
  else if (ev.id === "bw:ntf") { const st = getState(player); st.notice = ev.message; st.noticeUntil = now() + 50; }   // an Arcania action-bar notice, shown inside the HUD
  else if (ev.id === "bw:veil") { const st = getState(player); setStunVeil(st, true); system.runTimeout(() => setStunVeil(st, false), 60); }
}));

/** The qi test swords (docs/sword_qi_design.md), 18 to a page: /scriptevent bw:qikit 1, 2, 3 ... */
function giveQiKit(player, page) {
  const list = QI_SWORDS.slice((page - 1) * 18, page * 18);
  const inv = player.getComponent("minecraft:inventory")?.container;
  for (const id of list) { try { inv?.addItem(new ItemStack(id, 1)); } catch { /* full, or not in this pack */ } }
  try { player.sendMessage(`§b[Bladework]§r qi swords ${(page - 1) * 18 + 1}-${(page - 1) * 18 + list.length} of ${QI_SWORDS.length}` + (page * 18 < QI_SWORDS.length ? ` - /scriptevent bw:qikit ${page + 1} for more` : "")); } catch { /* */ }
}
