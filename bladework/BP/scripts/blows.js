// What the last blow of a chain throws up where it lands, with the weapons of the four beasts and the Black Dragon's Sword: one small thing in the round (tools/blow3d.py), low, a little
// way before the wielder, about a second and gone. Only the finishing blow and the one out of the air, as with the Hammer of Judgment: the common ones keep to their cuts.
import { spawn3d, yawOf } from "./spectacle.js";
import { motes } from "./motes.js";
import { groundY } from "./flow.js";
import { alive, facing, sfx, shake } from "./util.js";

// class: the model, its size, how far on (blocks), the pieces that go with it, the sound and its pitch
const BLOW = { azure: ["azure_break", 0.55, 2.2, "jw", "bw.el_splash", 0.9], tiger: ["tiger_rend", 0.62, 2.6, "jt", "bw.el_shatter", 0.8], ember: ["ember_fan", 0.48, 2.0, "jf", "bw.el_flame", 1.0], tortoise: ["jade_bite", 0.58, 1.4, "jt", "bw.clash", 0.7], blackdragon: ["black_shatter", 0.6, 2.6, "jb", "bw.el_shatter", 0.6] };
/** Whether `move` of class `cls` is one that ends something. */
export const ends = (cls, name, move) => !!BLOW[name] && (move === cls.combo?.at(-1) || move === cls.air);
export function finishing(player, name) {
  const b = BLOW[name]; if (!b || !alive(player)) return; const [model, size, on, set, sound, pitch] = b, dim = player.dimension, f = facing(player), n = Math.hypot(f.x, f.z) || 1, l = player.location;
  const at = { x: l.x + f.x / n * on, y: l.y, z: l.z + f.z / n * on }; at.y = groundY(dim, { ...at, y: l.y + 1.2 }, 5); if (l.y - at.y > 3) return;      // (over a drop: nothing for it to come out of)
  spawn3d(dim, model, at, size, { yaw: yawOf({ x: f.x / n, z: f.z / n }) }); motes(dim, set, "burst", { x: at.x + f.x / n, y: at.y + 0.4, z: at.z + f.z / n }, { n: 5, r: 1.4, size: 0.24, life: 0.6, lo: 0.3 }); sfx(player, sound, 0.45, pitch); shake(player, 0.18, 0.12);
}
