# Bladework Combat (Minecraft Bedrock add-on)

An original melee-combat system for Minecraft Bedrock: weapon stances, combo chains, dash and aerial attacks, weapon
arts, directional dodges, guard / parry, stuns with a chest-thrust finisher, mob combat motions, slash effects, a
dynamic camera and recorded sound. All code, art and animation here is original; the sounds are CC0 recordings.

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

## Weapons

| Weapon | Chain | Trait | Art (sneak + attack, full gauge) |
| --- | --- | --- | --- |
| **Steel Blade** (4 iron + stick) | 5: right cut, left cut, spin, thrust, finisher | Balance - the blow after a parry hits 1.5x | Tempest Wheel: two spins and a cleave |
| **Steel Spear** (1 iron + 2 sticks, diagonal) | 4: thrust, high thrust, wide sweep, lunging thrust | Reach - long, wide thrusts (5.4 blocks) that throw foes back; hits near the tip (3.4+ blocks) deal 1.3x; a struck foe cannot attack for 1.7 s, when a move connects you surge forward after it, and foes parry it only 40% as often | Skewer Rush: a piercing charge |
| **Steel Dagger** (1 iron + stick, diagonal) | 6 fast cuts | Speed - very short reach (about 1.9 blocks) and low damage, but hits from behind deal 1.6x and dodges recover sooner | Hundred Fangs: six stabs and a thrust |
| **Shield** (vanilla, off hand, with any of the above) | - | Guard covers the flanks, parry is easier to time | Shield Bash (40 gauge): little damage, heavy stagger |
| **Bow** (vanilla) | no melee | Arrows fill the gauge and stagger; a shot after a just dodge hits harder | Arrow Storm (sneak + full draw, 60 gauge): four more arrows |

Every melee weapon has its own stance, walk / run / guard poses, dash and aerial attacks, chest thrust and flurry.
Vanilla swords and axes are left alone (`ALL_WEAPONS` in `BP/scripts/weapons.js`).

## Controls (holding one of the weapons)

| Action | Input |
| --- | --- |
| Chain | Attack repeatedly |
| Dash attack / aerial attack | Attack while sprinting / while falling |
| Guard | Hold sneak: hits from the front are stopped |
| Parry | Start guarding just before a hit lands: staggers the attacker, fills the gauge |
| Dodge | Double-tap **jump**: roll forward, step left/right, or hop back (invulnerable briefly) |
| Weapon art | Sneak + attack when the gauge is full |
| Settings | Use the **Combat Codex** (given on first join; book + flint) |

There is no stamina. Hits that land kick the camera and freeze the target for an instant.

## Combat rules

- **Knockback follows the blade**: side cuts throw targets sideways, the thrust straight back, the finisher down.
- **Aim assist**: lunges bend slightly towards the nearest foe ahead (`AIM_ASSIST` in `config.js`).
- **Dodge cancel**: a dodge interrupts any move.
- **Just dodge** (option in the Codex): evading a hit right as the dodge starts slows nearby foes and
  boosts the next move.
- **Hit lock**: a player who was just hit cannot attack for 0.5 s, and their move is interrupted.
- **Stun**: every blow fills a stagger meter (more for blows that take a bigger share of health; it drains when the blows stop). When it is full the target is stunned for 3 s - red screen, a red light in the chest,
  a notice, no attacking, dodging or guarding. Attacking a stunned target performs a chest thrust; if it
  lands the stun lasts 1 s longer and blows on that target have no recovery until it ends. A stun cannot
  follow a stun (5 s immunity). Sturdy mobs (30+ health) can be stunned the same way.

## Slash effects

Chosen in the Codex: **picture** (a painted pixel-art stroke that is drawn and wiped frame by frame), **particles**
(the game's dust puffs shed along the blade's path by a travelling emitter), or **both** (default).

## Camera and screen overlays

- **Camera with a weapon** (Codex): as usual, the game's plain third person, or a **dynamic third person** - orbit
  camera presets turned by the game itself with your look input (so there is no script lag), with the player left of
  centre; the script only eases between a normal, a far (sprinting) and a near (guarding, stunned) framing.
- The chest thrust is always shown from over the attacker's shoulder.
- **Overlays** are real HUD images (`RP/ui/hud_screen.json`): flickering white focus lines while a stunned target is
  hammered, and a see-through red veil with a notice while you are stunned. They are switched by keyword titles, so
  ordinary `/title` text is not drawn while this pack is active.

## Mobs

Humanoid mobs (zombie family, skeleton family, piglins, wither skeleton, vindicator, enderman) attack with motions: their
instant melee hit is replaced by a visible wind-up and a strike about half a second later, which misses if you have
left their reach or got behind them, and which can be dodged, guarded and parried. They flinch or stagger when hit
(a light hit breaks off a normal wind-up, not a heavy one) and slump while stunned. `MOB_MOVES` in `config.js` turns it off.

## Elemental weapons

Four weapons that use an ordinary move set but have their own colours, add something to every hit, and add a spectacle
of their own to the weapon art (`BP/scripts/elements.js`). Each player receives one of each on joining.

| Weapon | Recipe | Moves | Every hit | Weapon art |
|---|---|---|---|---|
| **Tide Spear** (8) | spear shape with prismarine shards | spear | soaks: slows the foe, puts out fire | *Dragon Tide* - the currents its cuts leave behind gather into a dragon that charges at the wielder's side |
| **Ember Dagger** (5) | dagger shape with blaze powder | dagger | sets the foe alight | *Blazing Fangs* - the last stab bursts into flame all around |
| **Storm Blade** (9) | blade shape with copper ingots | sword | a spark jumps on to two nearby foes (35% damage each) | *Thunder Wheel* - lightning strikes up to six foes in reach |
| **Frost Greatsword** (10) | `MMM / M / S` with packed ice | greatsword (two slow, heavy blows) | chills; the third hit in a row freezes solid | *Glacier Verdict* - freezes everything in a wide ring |

A greatsword is too heavy to turn aside easily: foes (bosses and players alike) parry it only half as often.

Each has a **combo of its own** (new animations; dash, air and finishing moves come from the base class, whose
traits, stance and parry rate it keeps):

- Tide Spear: low sweep - rising cut that lifts - two quick thrusts - leaping overhead crash.
- Ember Dagger: stab - high stab - cut - backhand - spinning upward rip.
- Storm Blade: lunging thrust - rising cut - chop - two full turns - flashing dash thrust.
- Frost Greatsword: wide cut - backswing - leaping overhead.

Their effects are sprites of their own, painted by `tools/elemfx.py` (see `element_sprites_preview.png`): banded
pixel art with a dark outline and a white-hot core, several frames each - a flame and a pillar of fire, a curling wave
and a geyser, a bolt and a great bolt, an ice spike and a glacier that rise out of the ground, plus spray, bubbles,
sparks, static, snow and chips of ice. Every art has three beats: the element gathers round the wielder during the
wind-up, the climax as the last blow lands, and an aftermath - geysers where the wave breaks, ground that burns on,
a second echoing strike of lightning, ice that shatters all at once.

The cut itself has a **different shape for each element** (see `element_strokes_preview.png`) rather than one arc in
four colours: a woodblock wave - striped streams crossing each other, with curls of white foam along them
and breaking at the head; a crescent of fire torn into many narrow tongues that trail back; two jagged lines of lightning
forking outwards; and a thin, hard blade of ice with crystals standing out of its edge.

Every cut and thrust of an elemental weapon also leaves its element along the blade's real path, on top of that
stroke: a ribbon of spray and small crests (tide), a row of flames that stands for a moment (ember), a broken, jagged
arc of short bolts and threads of light (storm), rime, snow and chips of ice (frost). The greatsword - and with it
the Frost Greatsword - now has the chest thrust on a stunned foe and the flurry after it, like the other weapons.

Lightning does not stop when the blade does: for half a second after every Storm Blade cut, thin wires of it keep
crawling and snapping over the place it passed. And a lunge with any elemental weapon marks the ground it crosses -
the storm's most of all, with wires of lightning racing along the floor on both sides for the whole dash, a white
line of speed, dust kicked up and a crack of static at both ends.

The storm's cut is two pictures laid together: a moderately thick crescent of light whose inner side is a long row of
sharp teeth all leaning back towards the tail, and the jagged lines riding on it. The water's cut is drawn like a woodblock wave: a broad stream of many hard-edged stripes (deep blue, blue, sky blue, white) fraying into streaks at its tail, a slimmer stream crossing it, curls of white foam riding its edges and breaking at the head, and droplets flung off.

Thrusts have pictures of their own as well, in place of the ordinary streaks and rings: the water's is the striped
stream of its cut driven straight - a wave on its side with foam breaking at the point; the ice's is a spear of ice
with crystals on its flanks that shoots out, stands a moment and breaks up; the fire's is a lance of flame.

Everything of the water's is drawn in that one style: the breaking wave, the geyser (a striped stream on end, with a
crown of foam), the droplets (white, dark-lined) and the bubbles (little curls of foam).

**The Tide Spear's art, Dragon Tide.** Every cut of the Tide Spear leaves its water behind: a *current*, a flat stroke
of water stored up unseen (six at most are kept, for twelve seconds after the last cut; nothing is drawn while the spear is merely held). The art gathers
them. (1) The currents level out, tighten, sink into one band and thicken, closing up into a single rope of water
turning round the wielder - still flat strokes. (2) At the head of that rope a dragon comes out - a model in the round,
`bw:water_dragon` - and its body swells out along the rope, segment after segment, while it runs once round the
wielder, wound in a ring about them; the rope ahead of its growing tail is still water, running into it. (3) The ring opens and the
wielder leaps up out of it; for three seconds wielder and dragon charge side by side through the air, the dragon
weaving and riding up and down, striking and carrying along whatever its jaws meet, with cuts of water leaping beside
it and waves thrown up at its flanks, and at the end they dive down together. (4) At the end of the run it breaks over whatever is ahead and is gone into spray (about four seconds from the cut to the spray). It
never climbs: it stays at the wielder's side. The more currents were stored, the larger (0.5 to 0.85 of full size) and
stronger the dragon.

The model (`tools/dragon3d.py`) is built Minecraft-fashion from about 1,450 small cuboids, chunky and layered: a body
of 30 jointed segments (core, shingled back plates, shoulder and flank plates, a broad band of bright cyan with a line
of light down it, belly plates), a head of stacked blocks with brow ridges over lit eyes, a hinged jaw with teeth and
a glowing tongue, antlers, a mane, whiskers, crests of foam along the back shaped like breaking waves, waves rolling
off the flanks, curls of foam and drops riding beside it, four clawed legs tucked back, a fan for a tail. Its texture
is pixel art at Minecraft's own density in the colours of the pack author's picture of the dragon (azure, cyan, white
foam with ice-blue shade); each face takes a swatch whose brightness suits the way it faces, so the model carries its
own light and is drawn at full brightness. Entity properties drive it: `bw:size`, `bw:pitch`, and `bw:coil`, which
bends every joint by the same angle and so winds the body into a ring. `blockbench/` (and
`water_dragon_blockbench.zip`) hold the same model for Blockbench (File > Open Model: `water_dragon.geo.json`).
`tools/dragon_story.py` draws a storyboard of the whole art offline. If the dragon winds away from the wielder instead
of round them, set `DRAGON_COIL` to -1 in `BP/scripts/config.js`. If the entity cannot be summoned the dragon is drawn
with sprites instead (the author's own drawing of it, prepared by `tools/dragonart.py`).

Fire behaves like fire: tongues of flame stream off the edge of every Ember Dagger cut the way the blade travels, and
the cut goes on burning for most of a second - flames flaring up again along it, smaller each time, then only sparks.
A dash blows fire back off the runner and leaves a burning track on the ground.

The elements have sounds of their own too - splashes, a blade drawn through water, bubbling, a rolling wave and a
geyser; gusts of flame, a fire blast and crackling; zaps and thunder; ice forming, a cold breath and a great
shattering. They are synthesised from scratch by `tools/synth.py` (shaped noise, chirps and decaying partials; no
recordings), in two or three variants each, and are heard on every swing and hit as well as through the weapon arts.

## Dodging and hit shapes

The dodge and the blows it answers are tuned to each other:

- **Preparation.** Every mob move opens with a short, visible ready pose (`MOB_WINDUP`, 5 ticks; heavy moves 2 more;
  bosses `BOSS_WINDUP`, 4 more on top)
  before its wind-up, so there is time to read it.
- **Aim lock.** A blow's direction is fixed `AIM_LOCK` (3) ticks before it lands and it then hits a shape in that
  direction: a cone for cuts, a narrower cone for overhead blows, a lane for thrusts, a full circle for slams. Step out
  of the shape in those last ticks and it misses; dodge too early and it re-aims.
- **Size.** Every mob blow is a touch smaller than it looks (`HIT_SCALE` 0.9; players' own blows 0.95), and bosses'
  sword-light and claw marks are drawn smaller (`FX_SCALE`) and never past what they can hit.
- **Which dodge matters.** For 0.75 s from the start of a dodge (`EVADE_TICKS`) - well past its 0.5 s of invulnerability - a backstep shortens a blow's
  reach (`EVADE_BACK`), a sidestep narrows thrust lanes and cones (`EVADE_SIDE`), and a forward roll goes under
  horizontal cuts. A blow that misses only because of that counts as evaded.
- **Guard-breakers.** The red-flash blows go through a held guard, but a timed parry still turns them aside.
- **Direction.** The dodge goes exactly where the stick points, diagonals included (standing still: a hop back).
  In the air it is flattened and shortened, so the double-tap's own hop does not change its length.
- **Buffer.** A dodge pressed up to `DODGE_BUFFER` (5) ticks before the cooldown ends is queued, not lost.
- **Reward.** A blow that actually passes through the dodge gives a soft cue and hands the next dodge back early
  (`DODGE_REFUND`); a just dodge does the same on top of its slow-down and damage boost.
- **Stuck blades.** A weapon only goes into the ground when its blow was *dodged* (a just dodge, or a heavy / duelling
  blow evaded by a dodge) - never after a plain miss, and never because a skill's own invulnerability let it pass.
  It stays there for `STUCK_TICKS` (1.8 s; `STUCK_JUST`, 2.3 s, after a just dodge). A just dodge sticks only the attacker.
- **What the invulnerable frames stop.** Blows, projectiles and blasts - not falls, fire, lava or the void.
- **Parrying lunges.** A blow counts from where it was launched, so a rushing thrust or a dashing skill can be parried
  or guarded even when the attacker ends up past you; thrust lanes are swept from the launch point for the same reason.
- **Parry rate.** A correctly timed parry comes off 80% of the time with a blade, 55% with a spear and 35% with a
  dagger (`PARRY_RATE`); when it does not, the blow is still guarded (a guard-breaker lands).
- **No guard mashing.** A guard raised again within `PARRY_SPAM` ticks of the last one parries for only 2 ticks.
- **Being hit.** A player who is struck cannot attack for 1.1 s (dodging and guarding still work) - except that the
  flurry on a pierced, stunned target is never held up by it. A mob or boss that is
  struck cannot start an attack for 1.5 s (`MOB_HIT_LOCK`; bosses 1.3 s, `BOSS_HIT_LOCK` - they can still parry and dodge); a heavy move already under way is not
  stopped by light hits, and a boss cannot be locked again for 1 s afterwards (`BOSS_LOCK_GAP`). Stuns last 4 s.

## Boss patterns

The Blademaster and the Ravener fight in fixed **strings** rather than rolling dice each time: for example cut - cut,
cut - *late* cut - leap, cut - pause - thrust, or rend - cross, cross - slam. A string once begun is carried through
(unless a heavy blow breaks it, or you get far away), never repeats twice running, and ends in a **recovery** of about
a second in which the boss neither parries nor dodges - that is the opening. Their reads (guard held too long,
a player committed to a heavy move, a dodge, being flanked) still cut in between strings.

## Ultimates

Below 70% health the Blademaster, and in its second phase the Ravener, use an ultimate (`BOSS_ULT`, every
`ULT_COOLDOWN` ticks). Each begins with a **charge stance** you can see and hear - light closing in on a raised blade
(1.5 s), or the air drawn in around a deep four-armed crouch (1.8 s). A heavy blow, an art or a stun during the charge
breaks it off. Otherwise: *Severing Light* (three blinks behind you, each with a cut, then the guard-breaker) or
*Cataclysm* (the slam, with the ground tearing open in eight directions).

## The Duelist

A boss that fights the way players do (`/summon bw:duelist`, or its spawn egg): 200 health with a boss bar, a 3D blade,
and telegraphed cuts, chops and thrusts. When it is free and facing you it may **parry** a blow (you reel and cannot
strike for a moment) or **dodge** as your move starts. If its own blow misses - or you just-dodge it - the blade goes
into the ground and it has to wrench it free, which is your opening. It can be stunned and pierced like anything else.
`DUELIST_PARRY` / `DUELIST_DODGE` in `config.js` set how often it defends.

## The Blademaster

A second, much smarter boss (`/summon bw:blademaster`, or its spawn egg): 320 health, and a brain of its own
(`BP/scripts/master.js`) that reads the fight every other tick instead of swinging at random.

- **Far away** it closes the gap with a rushing thrust or a leaping chop; **at mid range** it mixes those with a spin.
- **Close** it chains cuts (right, left, sometimes a double spin to finish) and circles you between chains.
- **Hold a guard too long** and it winds up the *breaker*: a slow overhead blow announced by a red flash and ring that
  no guard stops - dodge it.
- **Commit to a heavy move or an art** in its reach and it punishes with a counter thrust; when it **parries** you it
  answers with that thrust at once. It parries and dodges more often than the Duelist (`MASTER_PARRY` / `MASTER_DODGE`).
- **Below half health** it enters a second phase: crimson effects instead of gold, shorter pauses, longer chains, and a
  *phantom step* that puts it behind you, already cutting.

Every move draws its own stroke, ring or streak, and a miss still buries its blade and leaves it open.

## The Ravener

A four-armed beast (`/summon bw:ravener`, or its spawn egg): 420 health, almost three blocks tall, with a model,
texture and animations of its own (all generated by `tools/beast.py`) and its own brain (`BP/scripts/beast.js`).
It overwhelms rather than fences - though now and then it swats a blow aside on its forearms or springs back
(`BEAST_PARRY` / `BEAST_DODGE`) - and its effects are violet claw marks rather than sword strokes.

- **Rend**: four rakes, one from each arm, each drawing three parallel claw marks.
- **Cross**: the upper pair crosses in an X and the lower pair rakes up through it.
- **Pounce**: it leaps on anyone at mid range - and on anyone who has just dodged away from it.
- **Rift**: at range it tears the ground open; four glowing gashes run ahead in a lane and hurt what they pass.
  Step out of the lane, dodge through it, or guard it.
- **Slam**: when a player is behind it, several are near, or it simply feels like it, it rears up and brings all four
  fists down: rings race outward and it hits all around. Against a guard held too long the slam cannot be blocked.
- **Below half health** it roars (you are thrown back), turns crimson, pauses far less, chains its moves, fans the rift
  out in three lanes and adds an aftershock to the slam.

It flinches, staggers and can be stunned like anything else; just-dodge a blow and its claws stick in the ground.

## Attacking at range (spear)

On touch screens a tap only swings the arm when it lands on something within the game's own reach (about 3 blocks), so
a distant foe could not be attacked at all, whatever the spear's range. With a spear in hand a plain tap / "use"
(right-click on a computer) therefore starts the attack as well.

## Known limits

- The Ravener's model and motions were only checked in the offline renderer (`python3 tools/beast.py out.png`).

- Knockback / Sweeping-style enchantment effects do not apply to scripted hits (Sharpness, Fire Aspect,
  Unbreaking are handled).
- Weapons do not wear out: the add-on's own weapons have no durability, and combat costs vanilla weapons none
  (`WEAR` in `config.js` turns wear back on for vanilla weapons).

## Rebuild and preview

```
pip install pillow numpy
python3 bladework/tools/build.py                       # regenerates data + dist/Bladework_<label>.mcaddon
python3 bladework/tools/sheets.py out/ sword. onehand. # contact sheets of animations by name prefix
```

## Sound credits

All sound effects are CC0 (public domain) recordings from OpenGameArt, trimmed, normalised and converted to mono OGG:

- swings: "Swishes Sound Pack" and "RPG Sound Pack" by artisticdude
- blade hits and clashes: "20 Sword Sound Effects (Attacks and Clashes)" by StarNinjas
- drawn steel: "RPG Sound Pack" by artisticdude
- thuds: "3 Melee sounds" (original by qubodup / Iwan Gabovitch)
