import { CFG } from "./config.js";

const states = new Map();

export function getState(player) {
  let st = states.get(player.id);
  if (!st) {
    st = {
      stamina: CFG.STAMINA_MAX, artAt: 0, lastUse: -999,
      combo: 0, comboUntil: 0, busyUntil: 0, attackTick: -1, buffered: false, cur: null,
      sneaking: false, lastTap: -999, guarding: false, guardStart: 0, guardHeld: 0, keyAt: -999, keyEdge: false, keyUntil: 0, brokenUntil: 0, iframeUntil: 0,
      lastHp: undefined, flash: null, flashUntil: 0, hudWasShown: false,
      mode: readProp(player, "bw:mode", true), hud: readProp(player, "bw:hud", 1),
      dodge: Number(readProp(player, "bw:dodgeInput", 1)), cam: Number(readProp(player, "bw:cam", 0)),
      just: readProp(player, "bw:just", true), free: readProp(player, "bw:free", false), fx: Number(readProp(player, "bw:fx", 2)), cine: Number(readProp(player, "bw:cine", 0)), late: readProp(player, "bw:late", true), ember: Number(readProp(player, "bw:ember", 0)), shk: Number(readProp(player, "bw:shk", 0)), stroke: Number(readProp(player, "bw:stroke", 0)), eft: Number(readProp(player, "bw:eft", 0)),
      stunUntil: 0, hitLockUntil: 0, buffUntil: 0, buffMul: 1.5, dodgeAt: -999, justDone: true, dodgeUntil: 0,
      veil: false, sentVeil: null, sentLines: null, linesUntil: 0,
      living: null, animUntil: 0, livingAt: 0, camOn: false, lastJump: -999, jumping: false,
    };
    states.set(player.id, st);
  }
  return st;
}
export const dropState = id => states.delete(id);

function readProp(player, key, fallback) {
  try { const v = player.getDynamicProperty(key); return v === undefined ? fallback : v; } catch { return fallback; }
}
export function saveSetting(player, st, key, value) {
  st[key] = value;
  try { player.setDynamicProperty("bw:" + (key === "dodge" ? "dodgeInput" : key), value); } catch { /* property storage unavailable */ }
}
export function spend(st, amount, tick) {
  st.stamina = Math.max(0, st.stamina - amount);
  st.lastUse = tick;
}
export function flash(st, key, tick, ticks = 24) {
  st.flash = key; st.flashUntil = tick + ticks;
}

/** The arts ask for no energy: they are only a while apart (moves.js cool, ticks). free: the Codex option that lets every art be used at once. */
export const artReady = (st, t) => !!st.free || t >= (st.artAt ?? 0);
/** A blow answered in time brings the next art nearer. */
export const refundArt = (st, t, ticks) => { if ((st.artAt ?? 0) > t) st.artAt = Math.max(t, st.artAt - ticks); };
export const spendArt = (st, cls, t) => { if (!st.free) st.artAt = t + (cls.cool ?? 160); };
