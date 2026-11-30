# Bladework Combat (Minecraft Bedrock add-on)

An original melee-combat overhaul for Minecraft Bedrock: weapon stances and locomotion, combos, stamina,
directional dodges, guard / parry, weapon arts, blade trails and 25 new weapons. All code, textures,
animations and effects here are original and generated from source in this repository.

> **Status: not yet tested in the game.** The scripts pass a simulated test against a mock of the
> scripting API, poses were checked with the offline renderer in `tools/`, and all JSON parses - but
> nothing has been loaded in a real Bedrock client yet. Expect to tune numbers and poses.

## Packs in `dist/Bladework.mcaddon`

| Pack | Needed | What it does |
| --- | --- | --- |
| `Bladework_BP` | yes | Combat scripts, weapons, recipes |
| `Bladework_RP` | yes | Animations, particles, textures, text |
| `Bladework_Joints_RP` | optional | Elbows and knees for the player model, and a see-through body in first person while in a combat stance |

The joints pack replaces the player's client definition (based on the vanilla 1.26 file). It is meant for
classic 64x64 skins; slim-arm and Character Creator skins may look wrong, and worn armour does not bend
with the limbs. Turn the pack off if anything looks broken - everything else keeps working.

Requires a Bedrock version that provides `@minecraft/server` **2.7.0** (1.26.10 or newer).

## Controls

| Action | Input |
| --- | --- |
| Combo | Attack repeatedly (each weapon class has its own chain) |
| Dash attack / aerial attack | Attack while sprinting / while falling |
| Guard | Hold sneak with a weapon: frontal hits are stopped and cost stamina |
| Parry | Start guarding just before a hit lands: free, staggers the attacker |
| Dodge | Double-tap **jump**: roll forward, step left/right, or hop back (invulnerable briefly) |
| Weapon art | Sneak + attack when the blue gauge is full |
| Settings / move list | Use the **Combat Codex** (given on first join; book + flint) |
| Toggle battle mode | Sneak + use the Codex, or `/scriptevent bw:toggle` |

Codex options: battle mode, HUD style, dodge input (jump x2 / sneak x2 / off), third-person camera in combat.

## How it works

- While battle mode is on and a weapon is held, normal melee damage is cancelled and replaced by the
  move's own timed hits (arc, reach, number of foes cleaved, stagger, knockback).
- Body animation is driven from script: one-shot actions (attacks, dodges, reactions) or the looping
  stance / walk / run / guard of the weapon style. They replace the vanilla pose, so in first person
  without the joints pack the vanilla hand view is affected - use the joints pack or the camera option.
- Blade trails follow the real blade path of each animation (computed at build time from the same poses).

## Known limits

- Mobs get no new animations or AI; they can be staggered and launched.
- Sweeping Edge, Knockback and similar enchantment effects of vanilla melee do not apply to scripted
  hits (Sharpness, Fire Aspect, Unbreaking and durability are handled).
- On engines without cancellable damage events the add-on falls back to an approximate mode
  (Resistance-based guard, bonus damage on top of vanilla hits).

## Rebuild and preview

```
pip install pillow numpy
python3 bladework/tools/build.py                       # regenerates data + dist/Bladework.mcaddon
python3 bladework/tools/sheets.py out/ sword. onehand. # contact sheets of animations by name prefix
```
