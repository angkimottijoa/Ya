# Bladework Combat (Minecraft Bedrock add-on)

An original melee-combat system for Minecraft Bedrock built around one weapon, the **Steel Blade**:
its own stance, combo chain, dash and aerial attacks, a weapon art, directional dodges, guard / parry,
crescent slash effects and a 3D held model. All code, art and animation here is original.

> **Status: work in progress, only partly confirmed in the game.** A first in-game run showed the HUD,
> hits and effects working but the body animations not applying; this version rewrites the animation
> files in the layout a working Bedrock add-on uses. That fix, the 3D model, the crescent effects and
> the first-person body have not been seen in the game yet.

## Packs in `dist/Bladework_<label>.mcaddon`

| Pack | What it does |
| --- | --- |
| `Bladework_BP` | Combat scripts, the Steel Blade, recipes |
| `Bladework_RP` | Animations, slash effects, 3D blade model, jointed player model (elbows / knees), see-through first-person body, text |

The resource pack replaces the player's client definition and animation controllers (vanilla 1.26
files, patched). It is meant for classic 64x64 skins and conflicts with other packs that change the
player model.

Requires a Bedrock version that provides `@minecraft/server` **2.7.0** (1.26.10 or newer).

## Controls (holding the Steel Blade)

| Action | Input |
| --- | --- |
| Combo (5 hits) | Attack repeatedly: right cut, left cut, spinning cut, thrust, downward finisher (each steps forward) |
| Dash attack / aerial attack | Attack while sprinting / while falling |
| Guard | Hold sneak: hits from the front are stopped |
| Parry | Start guarding just before a hit lands: staggers the attacker, fills the gauge |
| Dodge | Double-tap **jump**: roll forward, step left/right, or hop back (invulnerable briefly) |
| Weapon art | Sneak + attack when the gauge is full |
| Settings | Use the **Combat Codex** (given on first join; book + flint) |

There is no stamina. Hits that land kick the camera and freeze the target for an instant; using the
blade gives a smaller kick. Vanilla weapons are left alone for now (`ALL_WEAPONS` in `BP/scripts/weapons.js`).

## Combat rules

- **Knockback follows the blade**: side cuts throw targets sideways, the thrust straight back, the finisher down.
- **Aim assist**: lunges bend slightly towards the nearest foe ahead (`AIM_ASSIST` in `config.js`).
- **Dodge cancel**: a dodge interrupts any move.
- **Just dodge** (option in the Codex): evading a hit right as the dodge starts slows nearby foes and
  boosts the next move.
- **Hit lock**: a player who was just hit cannot attack for 0.5 s, and their move is interrupted.
- **Stun**: anyone who loses 40% of their max health within 2 s is stunned for 3 s - red screen, a red light in the chest,
  a notice, no attacking, dodging or guarding. Attacking a stunned target performs a chest thrust; if it
  lands the stun lasts 1 s longer and blows on that target have no recovery until it ends. A stun cannot
  follow a stun (5 s immunity). Sturdy mobs (30+ health) can be stunned the same way.

## Slash effects

Cuts are drawn with real meshes, not particles: `tools/ribbon.py` models each stroke as a flat pixel-art strip in the
player's own model space, split into sectors that an animation shows from tail to head and hides from the tail. A dummy
entity (`bw:slash_*`) carrying the mesh is summoned on the player with the same yaw. Thrusts, rings, sparks and hit
flashes are still particles.

## Known limits

- Mobs get no new animations or AI; they can be staggered and launched.
- Knockback / Sweeping-style enchantment effects do not apply to scripted hits (Sharpness, Fire Aspect,
  Unbreaking and durability are handled).

## Rebuild and preview

```
pip install pillow numpy
python3 bladework/tools/build.py                       # regenerates data + dist/Bladework_<label>.mcaddon
python3 bladework/tools/sheets.py out/ sword. onehand. # contact sheets of animations by name prefix
```
