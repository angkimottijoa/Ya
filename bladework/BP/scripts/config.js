// Tunable numbers for the whole combat system. Times are in game ticks (20 = 1 second).
export const CFG = {
  STAMINA_MAX: 20,
  STAMINA_REGEN: 0.14,        // per tick, once resting
  STAMINA_REGEN_DELAY: 24,    // ticks after last use before regen starts
  DODGE_COST: 4,
  DODGE_IFRAMES: 10,          // ticks of invulnerability to blows at the start of a dodge
  EVADE_TICKS: 15,            // for this long after a dodge starts, the kind of dodge still makes blows harder to land
  DODGE_BUFFER: 5,            // a dodge pressed this close to the end of its cooldown is queued, not lost
  DODGE_REFUND: 5,            // after a blow is actually evaded, the next dodge is ready this soon
  AIR_DODGE: 0.82,            // share of the dodge force when the feet are off the ground (so its length stays the same)
  DODGE_LOCK: 11,
  DODGE_COOLDOWN: 16,         // ticks before another dodge is possible
  DODGE_FORCE: 1.7,
  BACKSTEP_FORCE: 1.25,
  DOUBLE_TAP: 8,              // max ticks between the two presses of a dodge input
  ART_TAP: 16,                // max ticks (0.8 s) between the two sneaks that call the Azure Dragon Spear's art
  SIDESTEP_FORCE: 1.5,
  BLOCK_COST: 0.5,            // stamina per point of damage stopped by a guard
  KEY_GUARD: 14,              // the parry button: how long one press holds the guard up
  KEY_VOLLEY: 60,             // ... and how long it arms the bow's volley
  PARRY_WINDOW: 6,            // ticks after guard start that count as a parry (PARRY_TICKS: less for the light blades)
  PERFECT: 3,                 // ...and so soon before the blow, a perfect one
  COUNTER: 32,                // ticks after a parry in which the next blow is the counter
  COUNTER_BOOST: 1.5, PERFECT_BOOST: 2,
  REFUND: { parry: 30, perfect: 60, just: 40 },      // ticks the arts come back sooner for answering a blow in time
  GUARD_RESIST: 3,            // resistance amplifier while guarding (3 = 80% reduction)
  GUARD_FACTOR: 0.2,          // share of damage that still gets through that amplifier
  GUARD_COST: 0.8,            // stamina per point of blocked damage
  GUARD_COST_FLAT: 1,
  GUARD_BREAK_TICKS: 50,
  COMBO_WINDOW: 14,           // ticks after a move ends in which the chain continues
  INPUT_BUFFER: 8,            // an attack pressed this close to the end of a move is queued
  AIM_ASSIST: 0.3,            // how far lunges bend towards the nearest foe ahead (0 = none, 1 = fully)
  JUST_DODGE_WINDOW: 5,       // ticks after a dodge starts in which an evaded hit counts as a "just dodge"
  PARRY_SPAM: 12,             // a guard raised again this soon after the last one only parries for 2 ticks
  STUCK_TICKS: 36,            // how long a dodged heavy blow leaves the weapon in the ground
  STUCK_JUST: 46,             // the same after a just dodge
  JUST_DODGE_BOOST: 1.5,      // damage multiplier of the next move after a just dodge
  JUST_DODGE_SLOW: 24,        // ticks nearby foes are slowed
  FRENZY_TICKS: 3,            // gap between blows while hammering a pierced, stunned target
  DUELIST_PARRY: 0.35,        // chance the Duelist turns a blow aside (when free, facing it, off cooldown)
  DUELIST_DODGE: 0.3,         // chance it slips away when a player starts a move in front of it
  MASTER_PARRY: 0.5,          // the Blademaster defends far more often, and answers a parry with a thrust
  MASTER_DODGE: 0.45,
  BEAST_PARRY: 0.25,          // the Ravener swats a blow aside with its forearms now and then, or springs back
  BEAST_DODGE: 0.25,
  HIT_SCALE: 0.9,             // every mob blow's reach, lane width and cone are this share of their nominal size
  PLAYER_HIT_SCALE: 0.95,     // the same for the players' own blows
  FX_SCALE: 0.78,             // bosses' sword-light and claw marks are drawn at this share of their old size
  EVADE_BACK: 0.7,            // while backstepping, blows reach only this share of their range
  EVADE_SIDE: 0.45,           // while sidestepping, thrust lanes are this narrow and cones much tighter
  MOB_WINDUP: 5,              // ticks of visible preparation before every mob move (heavy moves get 2 more)
  MOB_HIT_LOCK: 30,           // a mob that was just hit cannot start an attack for 1.5 s
  BOSS_HIT_LOCK: 26,          // a boss: 1.3 s without attacking (it can still parry and dodge)
  BOSS_LOCK_GAP: 20,          // ...but a boss cannot be locked again for this long afterwards, or a combo would hold it forever
  BOSS_WINDUP: 4,             // bosses prepare this much longer still (half of it on the timed steps inside their strings)
  AIM_LOCK: 3,                // ticks before a blow lands at which its direction is fixed: a late sidestep makes it miss
  BOSS_ULT: true,             // the Blademaster and the Ravener charge up an ultimate below 70% health
  COIL_CAMERA: true,         // the Azure Spear's coil is staged with its own camera, shot by shot (false: the player's own view throughout)
  DRAGON_COIL: 1,            // which way the water dragon winds round its wielder (1 or -1): flip it if the dragon's body curls away from the player instead of round them
  ULT_COOLDOWN: 600,
  WEAR: false,                // weapons do not lose durability in combat (true: one point per move that hits)
  MOB_MOVES: true,            // humanoid mobs attack with wind-up animations instead of instant hits
  HUD_INTERVAL: 2,
};

// A parry is a matter of timing alone. The light blades have a shorter while for it than PARRY_WINDOW; a miss is still a guard
// (the blow is blocked, not turned aside) - except against a guard-breaker, which then lands.
export const PARRY_TICKS = { spear: 5, dagger: 4 };

// Mobs that ignore stagger and launch effects.
export const UNSTOPPABLE = new Set([
  "minecraft:ender_dragon", "minecraft:wither", "minecraft:warden", "minecraft:elder_guardian",
  "minecraft:ravager", "minecraft:iron_golem", "minecraft:creaking", "bw:thorn_king", "bw:coil_sovereign",
]);
// The giants (titan.js): never stunned, never thrown; only their own stance breaks them.
export const TITANS = new Set(["bw:thorn_king", "bw:coil_sovereign"]);
// The three knights who fight as players do (rivals.js), and the shades of one of them.
export const RIVALS = new Set(["bw:serion", "bw:mirelle", "bw:garrod"]), SHADE = "bw:mirelle_shade";
// Where a blow at a big body should be measured to (set by titan.js): (entity, from) -> a point, or null for its middle.
export const REACH = { fn: null };
// Never hit by arc sweeps (only by a direct, deliberate hit).
export const SWEEP_SAFE = new Set([
  "minecraft:villager_v2", "minecraft:villager", "minecraft:wandering_trader", "minecraft:iron_golem",
  "minecraft:snow_golem", "minecraft:allay", "minecraft:armor_stand", "minecraft:npc", "bw:water_dragon", "bw:tiger_blow", "bw:blow_night", "bw:fire_wings", "bw:blow_moon", "bw:blow_ground", "bw:wave_thrust", "bw:azure_dragon", "bw:azure_sweep", "bw:azure_sweep_l", "bw:azure_surge", "bw:azure_cast", "bw:azure_thunder", "bw:azure_upwell", "bw:sky_sea", "bw:flow_dragon", "bw:flow_again", "bw:flow_river", "bw:flow_river2", "bw:ember_brush", "bw:ember_rebirth", "bw:azure_flood", "bw:azure_coil", "bw:azure_river", "bw:azure_stream", "bw:trail_c1", "bw:white_tiger", "bw:tiger_art", "bw:azure_flight", "bw:black_dragon", "bw:black_flight", "bw:black_tear", "bw:black_mend", "bw:black_way", "bw:black_realm", "bw:black_cut", "bw:azure_break", "bw:tiger_peak", "bw:basalt_pen", "bw:red_sun", "bw:ember_quill", "bw:tiger_talons", "bw:tiger_gorge", "bw:tiger_upheaval", "bw:ember_wings", "bw:black_heaven", "bw:ember_dawn", "bw:ember_galaxy", "bw:dragon_falls", "bw:tiger_rend", "bw:ember_fan", "bw:jade_bite", "bw:black_shatter", "bw:black_rift", "bw:black_scales", "bw:serpent_flight", "bw:jujak_ghost", "bw:jujak_river", "bw:jujak_ring", "bw:great_wave", "bw:storm_bolt", "bw:hex_field", "bw:stone_eye", "bw:stone_patch", "bw:stone_crust", "bw:crust_burst", "bw:tiger_ridge", "bw:ember_sun", "bw:black_hole", "bw:galaxy", "bw:whale", "bw:lotus", "bw:clock", "bw:azure_wave", "bw:ember_plumes", "bw:ember_seal", "bw:tiger_axe", "bw:tiger_fissure", "bw:sea_crown", "bw:tiger_maw", "bw:tiger_gale", "bw:ember_crown", "bw:ember_spire", "bw:tiger_crag", "bw:ember_bloom", "bw:tiger_fangs", "bw:tiger_rift", "bw:tiger_swipe", "bw:ember_vortex", "bw:azure_arc", "bw:azure_knot", "bw:flame_plumes", "bw:flame_vortex", "bw:phoenix_chick", "bw:black_serpent", "bw:tide_crest", "bw:tide_shark", "bw:tide_trident", "bw:ice_lance", "bw:ice_prison", "bw:ice_berg", "bw:ice_bloom", "bw:star_dipper", "bw:star_meteor", "bw:night_claw", "bw:drake_sigil", "bw:tide_crown", "bw:levi_crown", "bw:star_chain", "bw:star_sphere", "bw:star_pillar", "bw:star_seal", "bw:judge_throw", "bw:judge_hammer", "bw:judge_quake", "bw:judge_bolt", "bw:night_gate", "bw:night_eye", "bw:night_wraith", "bw:night_hands", "bw:levi_jaws", "bw:leviathan", "bw:abyss_maw", "bw:drake_blade", "bw:drake_wings", "bw:drake_fall", "bw:black_tortoise", "bw:jade_spires", "bw:shell_dome", "bw:shell_shock", "bw:storm_cloud", "bw:sky_bolt", "bw:phoenix",      // (the summoned dragons are the player's own: never struck)
]);
