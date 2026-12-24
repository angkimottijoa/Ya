// Balance of the Arcania weapons: every weapon class, at its own reach, does about the same over a fight, and an art is worth its gauge.
// Measured and fitted by tools/sim/dps.mjs + tools/fit_balance.py (docs/balance.md); 1 = the numbers as written in moves.js / the arts' own files.
//   k: everything the class does; skill / art / fall: its three arts (modifier + attack, twice, modifier + jump) on top of that.
export const BALANCE = {
  sword: { k: 1.12, skill: 1.71 },
  longsword: { k: 1.0, skill: 1.38 },
  axe: { k: 1.2, skill: 1.78 },
  mace: { k: 1.22, skill: 2.08 },
  spear: { k: 0.8, skill: 1.32 },
  greatsword: { k: 1.24, skill: 1.03 },
  saber: { k: 0.77, skill: 2.33 },
  fist: { k: 0.77, skill: 1.24 },
  dagger: { k: 0.62, skill: 1.24 },
  tiger: { k: 1.4, skill: 0.81, art: 2.69, fall: 1.6 },
  azure: { k: 0.83, skill: 2.3, art: 1.95, fall: 1.4 },
  tortoise: { k: 1.13, skill: 0.9, art: 1.03, fall: 1.96 },
  ember: { k: 0.79, skill: 0.98, art: 0.5, fall: 1.05 },
  blackdragon: { k: 0.91, skill: 2.7, art: 2.96, fall: 2.58 },
  rex_balmung: { k: 1.11, skill: 1.13, art: 1.47, fall: 1.28 },
  rex_ice: { k: 0.69, skill: 3, art: 3, fall: 3 },
  rex_hammer: { k: 1.08, skill: 3, art: 1.93, fall: 1.58 },
  rex_staff: { k: 1.39, skill: 2.07, art: 1.03, fall: 1.23 },
  rex_levi: { k: 0.61, skill: 2.62, art: 3, fall: 3 },
  rex_night: { k: 0.68, skill: 2.02, art: 2.19, fall: 2.52 },
  rex_trident: { k: 0.84, skill: 3, art: 1.36, fall: 2.09 },
};
const ONE = { k: 1, skill: 1, art: 1, fall: 1 };
export const balanceOf = cls => BALANCE[cls] ?? ONE;
/** The weapon's damage per unit inside one of its arts. */
export const artPower = (w, kind) => w.dmg * (w.rpg ? balanceOf(w.cls)[kind] ?? 1 : 1);
