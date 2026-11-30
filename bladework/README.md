# Bladework Combat (Minecraft Bedrock add-on)

An original melee-combat system for Minecraft Bedrock built around one weapon, the **Steel Blade**:
its own stance, combo chain, dash and aerial attacks, a weapon art, directional dodges, guard / parry,
crescent slash effects and a 3D held model. All code, art and animation here is original.

> **Status: work in progress, only partly confirmed in the game.** A first in-game run showed the HUD,
> hits and effects working but the body animations not applying; this version rewrites the animation
> files in the layout a working Bedrock add-on uses. That fix, the 3D model, the crescent effects and
> the first-person body have not been seen in the game yet.

## Packs in `dist/Bladework_v1.0.mcaddon`

| Pack | Needed | What it does |
| --- | --- | --- |
| `Bladework_BP` | yes | Combat scripts, the Steel Blade, recipes |
| `Bladework_RP` | yes | Animations, particles, 3D blade model, text |
| `Bladework_Joints_RP` ("Bladework Player Model") | for first person | Elbows and knees, and a see-through first-person body |

The player-model pack replaces the player's client definition and animation controllers (vanilla 1.26
files, patched). It is meant for classic 64x64 skins and conflicts with other packs that change the
player model. Put it above `Bladework_RP`; turn it off if anything looks broken.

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

There is no stamina. Attacks do not slow you; hits that land kick the camera (Bedrock offers no exact
camera roll, so this is a short rotational shake). Vanilla weapons are left alone for now
(`ALL_WEAPONS` in `BP/scripts/weapons.js`).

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
