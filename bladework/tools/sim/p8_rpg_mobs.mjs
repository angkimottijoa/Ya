// Arcania field monsters fight in Bladework's grammar (tools/mob_moves.py, mobs.js rpgString / tickRpgMobs). Set-up as p0_bridge.mjs: node p8_rpg_mobs.mjs
import { world, system, Entity, Player, ItemStack, tick, log } from "@minecraft/server";
globalThis.__items = ["rpg:training_sword", "rpg:jt_warrior"];
await import("./scripts/main.js");
const { RIGS, CLIP_TICKS, LINKS, STRINGS, MOVE, THEMES } = await import("./scripts/rpg_rigs.js");
let fails = 0; const ok = (c, m) => { console.log((c ? "ok   " : "FAIL ") + m); if (!c) fails++; };
const p = new Player(0, 0);
p.hp = p.max = 1e6;
world.afterEvents.playerSpawn.fire({ player: p, initialSpawn: true }); tick(3);
const anims = id => log.filter(l => l.startsWith(`mobanim #${id} `)).map(l => l.split(" ")[2].replace("animation.bw.", ""));
const hitBy = (mob, dmg = 6) => { const ev = { hurtEntity: p, damage: dmg, damageSource: { cause: "entityAttack", damagingEntity: mob }, cancel: false };
  world.beforeEvents.entityHurt.fire(ev); return ev.cancel; };

// 0. the rig table covers the field monsters, and every clip the server asks for exists
ok(Object.keys(RIGS).length >= 170, `${Object.keys(RIGS).length} Arcania monsters have a rig`);
const need = ["ready", "flinch", "flinch_l", "flinch_r", "taunt", "stagger", "stun", "stuck", "parry", "dodge_back", "dodge_left", "dodge_right", "circle_l", "circle_r"];
const rigs = new Set(Object.values(RIGS).map(r => r[0]));
ok([...rigs].every(r => need.every(n => CLIP_TICKS[`${r}.${n}`])), "every rig has its reaction and circling clips: " + [...rigs].join(" "));
{ // every string of every rig: wind-up, blow and link clips exist, and the link comes after the blow has landed
  const bad = [];
  for (const [rig, set] of new Set(Object.values(RIGS).map(r => JSON.stringify(r))).values().map(x => JSON.parse(x))) for (const str of STRINGS[set]) str.forEach((m, i) => {
    if (!CLIP_TICKS[`${rig}.${m}_a`] || !CLIP_TICKS[`${rig}.${m}_b`]) bad.push(`${rig}.${m}`);
    if (i && !CLIP_TICKS[`${rig}.${m}_a_${str[i - 1]}`]) bad.push(`${rig}.${m}_a_${str[i - 1]}`);
    if (i + 1 < str.length && !(LINKS[`${rig}.${m}`] > MOVE[m].hit)) bad.push(`link ${rig}.${m}`);
    if (MOVE[m].theme && !THEMES[MOVE[m].theme]) bad.push("theme " + m);
  });
  ok(!bad.length, "every string has its clips and links " + bad.join(" "));
}

// 1. an orc's instant hit becomes a wind-up then a blow; the hit lands on its tick, not at once
const rnd = Math.random; Math.random = () => 0.01;                      // (first string: cut_r, cut_l)
const orc = new Entity("rpg:m_orc_warrior", 0, -2.2, 400); orc.max = 400;
log.length = 0;
ok(hitBy(orc) === true, "the orc's plain hit is cancelled");
tick(1);
const a1 = anims(orc.id);
ok(a1[0] === "rm.biped.cut_r_a", "it winds up first: " + a1.join(","));
ok(!log.some(l => l.startsWith("dmg minecraft:player")), "nothing lands during the wind-up");
tick(CLIP_TICKS["biped.cut_r_a"] + 8);
ok(anims(orc.id).includes("rm.biped.cut_r_b"), "then the blow clip plays");
ok(log.some(l => l.startsWith("dmg minecraft:player")), "and the blow lands on the player standing in front");
tick(6);
ok(anims(orc.id).includes("rm.biped.cut_l_a_cut_r"), "the next wind-up comes straight out of the first blow: " + anims(orc.id).join(","));
tick(40);
ok(anims(orc.id).includes("rm.biped.cut_l_b"), "the string goes on: the backhand follows: " + anims(orc.id).join(","));
Math.random = rnd;

// 2. struck, it flinches in its own rig
st0: {
  const { mobHit } = await import("./scripts/mobs.js");
  tick(60); log.length = 0;
  const side = x => { log.length = 0; const f = { x, y: 0, z: orc.location.z }; mobHit(orc, false, 0, { location: f }); tick(1); return anims(orc.id).join(","); };
  const l = side(-3), r2 = side(3);
  ok(l !== r2 && /flinch_[lr]/.test(l) && /flinch_[lr]/.test(r2), `struck from either side it recoils differently: ${l} / ${r2}`);
  tick(20); log.length = 0;
  mobHit(orc, false); mobHit(orc, true, 0); tick(1);
  ok(anims(orc.id).includes("rm.biped.flinch") || anims(orc.id).includes("rm.biped.stagger"), "a hit orc flinches or staggers: " + anims(orc.id).join(","));
}

// 3. a wolf bites with the quad rig, a spider with the spider rig
for (const [id, rig] of [["rpg:m_frost_wolf", "quad"], ["rpg:m_venom_spider", "spider"], ["rpg:m_green_slime", "slime"], ["rpg:m_bamboo_viper", "serpent"]]) {
  const m = new Entity(id, 0, -2.0, 300); m.max = 300; log.length = 0;
  hitBy(m); tick(30);
  const a = anims(m.id).filter(x => x !== "none");
  ok(a.length && a.every(x => x.startsWith(`rm.${rig}.`)), `${id} moves with the ${rig} clips: ${a.join(",")}`);
  m.remove?.(); m.isValid = false;
}

// 4. bosses keep their own engine
const boss = new Entity("rpg:m_orc_warrior", 0, -2.0, 300); boss.addTag("rpg_b2"); log.length = 0;
ok(hitBy(boss) === true && !anims(boss.id).length, "an engine boss's contact hit is cancelled and plays no field-monster clip");
boss.isValid = false;

// 5. squaring up from a few blocks off, a monster may circle its prey
orc.location = { x: 0, y: 0, z: -4 }; log.length = 0; Math.random = () => 0.3;
tick(200);
const circ = anims(orc.id).filter(a => a.startsWith("rm.biped.circle_"));
ok(circ.length > 0, "the orc circles the player between attacks: " + circ.join(","));
ok(log.some(l => l.startsWith(`kb #${orc.id} `)), "and is carried sideways while it does");
log.length = 0; Math.random = () => 0.1; tick(200);
ok(anims(orc.id).some(a => a.startsWith("rm.biped.taunt")), "or stops and threatens it");
Math.random = rnd;

console.log(fails ? `${fails} FAILED` : "all passed"); process.exit(fails ? 1 : 0);
