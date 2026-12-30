// ═══════════════════════════════════════════════════════════════════════
// 아직 새 몸이 없는 보스들 (땅에 선 28종): 옛 표의 기술은 그대로 두고, 그 사이를 근접 연계로 채운다.
//   예전엔 기술 하나 → 쉬기 → 기술 하나였다. 이제는 다가와 때리고, 박자를 늦추고, 기술로 잇는다. 넷 중 하나의 성미가 있고, 저마다 통하는 답이 하나 있다
//     mage  주술: 물러나며 구슬을 쏜다        답 = 구슬을 받아치면 쏜 자에게 돌아가 비틀거린다
//     beast 짐승: 길게 들이받는다             답 = 옆으로 비키면 헛디디고, 벽에 박으면 뻗는다
//     bulk  거체: 앞이 단단하고 돌아서기 느리다   답 = 등 뒤. 자세 피해가 두 배를 넘는다
//     duel  검객: 한 묶음을 끝까지 몰아친다      답 = 한 묶음에서 세 번 받아치면 자세가 크게 무너진다
// ═══════════════════════════════════════════════════════════════════════
import { ground, toward, yawOf, dist2, later, valid, sound, shake, combatants } from "./bosses.js";
import { defineBoss2, posture, glide, dirOf, strike } from "./boss2.js";
import { now } from "./boss2_kit.js";
import { put, fwd, gap, aim, swing, slam, spin, swish, boom, alive, fromBehind } from "./boss2_fx.js";

// key: [성미, 땅의 종류, 몸 반지름, 몸 클립 { 약타 · 강타 · 돌진 · 돌기: [이름, 판정까지 틱] }, 연계(1 · 2 · 3페이즈)]   J 약타 · L 반대손 · H 늦은 강타 · S 돌기 · D 돌진 · B 구슬 · G 막을 수 없는 한 방 · K 표 기술. 숫자는 그 앞에 더 끄는 틱
const DB = { J: ["strike", 12], H: ["slam", 16], D: ["slam", 14], S: ["slam", 14], C: ["cast", 14] };
const ROWS = {
  db_out_east: ["beast", "lava", 1.0, DB, ["J L", "J K"], ["J L H", "D J", "K L"], ["J L J5 H", "D S", "K D"]],
  db_out_coast: ["duel", "road", 1.2, DB, ["J L H", "J6 L"], ["J L J8 H", "K J L"], ["J L J J9 H", "S L H", "K S"]],
  db_x_ice_43: ["mage", "frost", 1.0, DB, ["B", "J B"], ["B B6", "J S B", "K B"], ["B B4 B8", "J L S K", "K B B"]],
  db_cathedral: ["mage", "vow", 1.3, DB, ["B", "J H"], ["B7 B", "J L K", "S B"], ["B B9 B", "H B", "K S B"]],
  db_pyramid: ["mage", "clay", 1.3, DB, ["B", "H"], ["B B5", "H6 J", "K B"], ["B5 B5 B5", "S K", "H B B"]],
  db_deep_cave: ["bulk", "tide", 1.9, DB, ["H", "J L"], ["J H8", "S H", "K J"], ["H4 S H9", "J L K", "G K"]],
  db_ruins: ["mage", "root", 1.5, DB, ["J B", "L J"], ["B B", "S J L", "K B"], ["B B7 B", "J L S B", "K D"]],
  db_rift: ["mage", "night", 1.3, DB, ["B", "J L"], ["B9 B", "J L B", "K J"], ["B B10 B", "J S K", "G B"]],
  db_dragon_nest: ["beast", "thorn", 2.0, DB, ["J L", "D"], ["J H7", "D L", "K S"], ["D D6", "J L S", "K D H"]],
  db_abyss: ["mage", "chaos", 1.4, DB, ["B B", "J H"], ["B B8 B", "S K", "J L G"], ["B B4 B12 B", "K S B", "J L H8 K"]],
  db_spare_storm: ["mage", "works", 1.3, DB, ["B", "S"], ["B B3", "S B", "K J"], ["B B3 B9", "J L S K", "K K"]],
  db_spare_thunderbird: ["beast", "mail", 1.8, DB, ["J L", "D"], ["D J", "J L H", "K D"], ["D D8 S", "J L J K", "K D"]],
  db_spare_gatekeeper: ["bulk", "fury", 1.7, DB, ["J H", "L H8"], ["J L H6", "G J", "K H"], ["J L H H10", "S G", "K J H"]],
  spider_queen: ["beast", "root", 1.6, { ...DB, J: ["strike", 10] }, ["J L J", "D"], ["J L J6 L", "D J", "K J"], ["J L J L", "D D5", "K D J"]],
  swamp_witch: ["mage", "mere", 0.9, DB, ["B", "J B"], ["B B7", "J S B", "K B"], ["B B8 B", "K S B", "J L B"]],
  kraken: ["bulk", "tide", 1.9, DB, ["J L", "H"], ["J L H7", "S K", "K J"], ["J J4 L H8", "S G", "K S"]],
  lich_king: ["mage", "marrow", 0.9, DB, ["B", "J H"], ["B B9", "J L B", "K B"], ["B B4 B10", "S K B", "J L H B"]],
  demon_lord: ["duel", "fury", 1.1, DB, ["J L H", "J6 J"], ["J L J H9", "D L H", "K J L"], ["J L J7 L H", "D S H8", "G J L K"]],
  storm_griffon: ["beast", "mail", 1.6, DB, ["J L", "D"], ["D L", "J L S", "K D"], ["D D7 J", "J L J H", "K S D"]],
  skeleton_lord: ["mage", "crystal", 1.1, { J: ["spell_knockback", 10], H: ["bone_spear", 15], D: ["bone_spear", 15], S: ["spell_knockback", 12], C: ["bone_spear", 15] }, ["B", "J B"], ["B B6", "J S B", "K B"], ["B B8 B", "J H B", "K S K"]],
  dochul: ["beast", "marrow", 1.7, { J: ["horn_charge", 12], H: ["ground_pound", 24], D: ["horn_charge", 12], S: ["ground_pound", 24], C: ["regurgitate", 16] }, ["J H", "D"], ["D J", "J L H", "K D"], ["D D8", "J L S K", "G D H"]],
  gumiho: ["mage", "fired", 1.0, { J: ["fox_bite", 10], H: ["tail_lash", 16], D: ["fox_bite", 10], S: ["tail_lash", 16], C: ["foxfire", 20] }, ["J L", "B"], ["J L S", "B B6", "K J"], ["J L D S", "B B9 B", "K D J"]],
  imugi: ["beast", "mere", 1.7, { J: ["strike", 14], H: ["tail_slam", 18], D: ["strike", 14], S: ["tail_slam", 18], C: ["venom", 16] }, ["J L", "D"], ["J L H", "D S", "K J"], ["D D7 S", "J L J H6", "K D"]],
  hundun: ["duel", "chaos", 1.4, { J: ["tendril", 18], H: ["pulse", 14], D: ["tendril", 18], S: ["pulse", 14], C: ["tendril", 18] }, ["J H", "L6 J"], ["J L J9 S", "D L", "K H"], ["J J3 L11 S", "D S K", "G J L"]],
  dokkaebi: ["duel", "wood", 1.1, { J: ["club_slam", 18], H: ["club_slam", 18], D: ["grab", 14], S: ["gold_tap", 20], C: ["foxfire", 16] }, ["J L", "H7"], ["J L H9", "D J", "K J"], ["J L J10 H", "D S", "G J L"]],
  gangcheol: ["beast", "lava", 1.7, { J: ["tail_sweep", 14], H: ["tail_sweep", 14], D: ["charge", 14], S: ["tail_sweep", 14], C: ["heat_breath", 16] }, ["J L", "D"], ["D S", "J L H", "K D"], ["D D6", "J L S K", "K D S"]],
  baekho: ["beast", "frost", 1.1, { J: ["claw_combo", 12], H: ["pounce", 24], D: ["pounce", 18], S: ["roar", 20], C: ["claw_combo", 12] }, ["J L", "D"], ["J L J", "D L", "K J L"], ["J L J6 L", "D D5 L", "K D J"]],
  hyeonmu: ["bulk", "tide", 3.4, { J: ["snake_strike", 15], H: ["shell_slam", 26], D: ["shell_slam", 26], S: ["shell_slam", 26], C: ["snake_strike", 15] }, ["J L", "H"], ["J L H", "J8 S", "K J"], ["J J3 L H", "G S", "K J H"]],
};
const ANSWER = { mage: "구슬은 받아치면 쏜 자에게 돌아갑니다", beast: "들이받을 때 옆으로 비키면 헛디딥니다", bulk: "등 뒤가 무릅니다", duel: "한 묶음에서 세 번 받아치면 무너집니다" };
export const TEMPER = Object.fromEntries(Object.entries(ROWS).map(([k, r]) => [k, r[0]]));

const idle = (n) => ({ tell: "none", chain: true, anim: "idle", wu: 1, act: n, rec: 10, link: 1 });
/** 구슬: 한 틱에 1.1블록. 판정이 날아가는 동안 보스는 다음을 한다. 받아치면(b.vars.orb) 그대로 되돌아간다 */
function orb(c, b, m, dmg, turn = 0, hit = new Set()) {
  const p = c.target; if (!p || !valid(p)) return;
  const from = { ...c.boss.location }, yaw = yawOf(toward(from, p.location)) + turn, d = dirOf(yaw), n = 18;
  put(c, "hv_shot", fwd(from, d, 1), yaw, 1.3); swish(c, from, 1.6); sound(c.dim, from, "mob.shulker.shoot", 0.8, 1.2, 40);
  for (let k = 1; k <= n; k++) later(k, () => {
    if (!valid(c.boss) || b.mode === "groggy" || hit.size) return;
    const at = fwd(from, d, k * 1.1 + 0.5);
    for (const q of combatants(c.dim, at, 4)) if (!hit.has(q.id) && dist2(q.location, at) < 1.3 && Math.abs(q.location.y - at.y) < 3) { hit.add(q.id); b.vars.orb = { t: now(), p: q }; strike(c, b, q, dmg, { tell: "white", kb: 0.7, from }); put(c, `hv_burst_${m}`, ground(c.dim, at), yaw, 0.5); }
  });
}
function reel(c, b, id, cost) { posture(c, b, cost); if (b.mode === "groggy" || b.mode === "phase") return; b.cur = null; b.fixed = null; b.mode = "idle"; b.next = now() + 1; b.q = [{ m: id }]; b.immuneUntil = Math.max(b.immuneUntil, now() + 60); }

for (const [key, [temper, mat, half, A, one, two, three]] of Object.entries(ROWS)) {
  const R = half + 3.2, wu = (a, n) => Math.max(a[1], n);
  const moves = {
    J: { name: "휘두르기", tell: "white", melee: true, anim: A.J[0], lead: A.J[1], wu: wu(A.J, 14), act: 4, link: 5, rec: 13, hits: swing(mat, "r", R, 7.5) },
    L: { name: "되받아 휘두르기", tell: "white", melee: true, chain: true, anim: A.J[0], lead: A.J[1], wu: wu(A.J, 12), act: 4, link: 5, rec: 13, hits: swing(mat, "l", R, 7.5) },
    H: { name: "늦은 내려찍기", tell: "white", strong: true, melee: true, anim: A.H[0], lead: A.H[1], wu: wu(A.H, 22), act: 5, link: 12, rec: 28, hits: slam(mat, 13, half + 6.5, 3.2 + half * 0.6) },
    S: { name: "휘돌기", tell: "white", melee: true, anim: A.S[0], lead: A.S[1], wu: wu(A.S, 16), act: 6, link: 8, rec: 20, hits: spin(mat, R + 0.6, 9) },
    G: { name: "움켜쥐기", tell: "red", strong: true, melee: true, anim: A.H[0], lead: A.H[1], wu: wu(A.H, 24), act: 4, link: 12, rec: 26, hits: swing(mat, "r", R + 1, 15, { strong: true, kb: 1.6, up: 0.5 }) },
    D: { name: "들이받기", tell: "white", strong: true, anim: A.D[0], lead: A.D[1], wu: wu(A.D, 18), act: 12, link: 8, rec: 16,
      hits: [{ t: 1, len: 10, follow: true, shape: ["circle", half + 1.5], dmg: 12, kb: 1.6, up: 0.4, onHit: (c, b) => { b.vars.rammed = b.cur?.n; } }],
      onAct(c, b, cur) {
        const far = Math.min(18, gap(c) + 5), to = fwd(cur.at, cur.dir, far); swish(c, cur.at, 0.4);
        const g = glide(c, b, to, 9, 0, () => { put(c, `hv_burst_${mat}`, ground(c.dim, c.boss.location), b.yaw, 0.7); });
        cur.ctx.short = dist2(g.end, to) > 2;                                          // 벽이 막았다
      },
      onRec(c, b, cur) {
        if (temper !== "beast" && !cur.ctx.short) return;
        if (cur.ctx.short) { boom(c, c.boss.location, 0.5, 1.8); shake(c.dim, c.boss.location, 0.7, 0.5, 32); reel(c, b, "STUN", 55); }
        else if (b.vars.rammed !== cur.n && c.target && gap(c) < 9) reel(c, b, "TRIP", 14);
      } },
    B: { name: "구슬", tell: "white", anim: A.C[0], lead: A.C[1], wu: wu(A.C, 16), act: 3, link: 5, rec: 14, noTurn: false, onAct(c, b, cur) { aim(c, b); const hit = new Set(); orb(c, b, mat, 9, 0, hit); if (b.phase === 3 && (c.def.lv ?? 0) >= 60) { orb(c, b, mat, 9, 24, hit); orb(c, b, mat, 9, -24, hit); } } },
    BACK: { name: "물러서기", ...idle(8), onAct(c, b, cur) { glide(c, b, fwd(cur.at, cur.dir, -5), 8, 0.6); } },
    NEAR: { name: "다가서기", ...idle(12), onAct(c, b, cur) { const k = Math.min(9, gap(c) - R + 0.8); if (k > 0.5 && c.target) glide(c, b, fwd(cur.at, toward(cur.at, c.target.location), k), 12); } },
    TRIP: { name: "헛디딤", ...idle(34) }, STUN: { name: "뻗음", ...idle(62) }, REEL: { name: "비틀거림", ...idle(36) },
    K: { name: "", tell: "white", wu: 3, act: 40, rec: 16, link: 6 },
    U: { name: "", tell: "red", strong: true, title: true, wu: 20, act: 80, rec: 46 },
  };
  // 치기 직전 반 걸음 파고든다: 끝에 걸친 거리에서 헛치지 않게
  const step = (c, b, cur) => later(Math.max(1, cur.wuEnd - now() - 5), () => { if (!alive(c, b, cur) || b.mode !== "wu" || !c.target || !valid(c.target)) return; const k = Math.min(2.8, gap(c) - (R - 1.2)); if (k > 0.3) glide(c, b, fwd(c.boss.location, toward(c.boss.location, c.target.location), k), 4); });
  for (const id of "JLHSG") moves[id].onWu = step;
  /** 표의 기술 하나 (거리 · 페이즈 · 재사용이 맞는 것) */
  const pick = (c, b) => {
    const o = b.old, d = gap(c), t = now(); if (!o) return null;
    const ok = (k) => !k.locked && (k.phase ?? 1) <= (b.phase > 1 ? 2 : 1) && (o.st.cds?.[k.id] ?? 0) <= t && d >= (k.min ?? 0) && d <= (k.max ?? 999);
    let L = (c.def.skills ?? []).filter((k) => ok(k) && k.id !== b.vars.lastK); if (!L.length) L = (c.def.skills ?? []).filter(ok);
    let r = Math.random() * L.reduce((a, k) => a + (k.weight ?? 1), 0); for (const k of L) if ((r -= k.weight ?? 1) <= 0) return k;
    return L[L.length - 1] ?? null;
  };
  moves.K.onWu = (c, b, cur) => { const k = (cur.ctx.k = pick(c, b)); cur.m = { ...moves.K, name: k?.name ?? "", anim: k?.anim ?? "idle", act: k?.dur ?? 1, rec: k ? 16 : 10 }; try { c.boss.setProperty("rpg:attack_state", cur.m.anim); } catch {} };
  moves.K.onAct = (c, b, cur) => {
    const k = cur.ctx.k, o = b.old; if (!k || !o || !c.target) return; b.vars.lastK = k.id; b.vars.tK = now();
    (o.st.cds ??= {})[k.id] = now() + Math.round(k.cd * (b.phase > 1 ? 0.7 : 1)); o.st.lastId = k.id;
    k.run({ ...o, target: c.target });
  };
  moves.U.onWu = (c, b) => { try { c.def.onUlt?.({ ...b.old, target: c.target }); } catch {} };
  moves.U.onAct = (c, b) => { try { c.def.ult?.run({ ...b.old, target: c.target }); } catch (e) { console.warn(`[boss2] ${key} ult: ${e}`); } };

  const seq = (s) => s.split(" ").map((x) => ({ m: x[0], ...(x.length > 1 ? { d: +x.slice(1) } : {}) }));
  const near = R + 1.6, own = (list, p) => list.map((s, i) => ({ seq: seq(s), max: s[0] === "B" || s[0] === "K" || s[0] === "D" ? 22 : near, w: 3 - i * 0.5, ...(s[0] === "B" ? { min: p > 1 ? 0 : 3 } : {}), ...(s[0] === "D" ? { min: 3 } : {}) }));
  const rows = (list, p) => {
    const L = [...own(list, p), { seq: ["K"], w: 3, when: (c, b) => !!pick(c, b) }, { seq: ["K"], w: 40, when: (c, b) => now() - (b.vars.tK ?? 0) > 260 && !!pick(c, b) }, { seq: ["NEAR", ...seq(list.find((s) => "JH".includes(s[0])) ?? "J")], min: near, w: 2 }];
    if (temper === "mage") L.push({ seq: ["BACK", "B"], max: 4.5, w: 2 }); else L.push({ seq: ["D"], min: near + 1, w: 2 });
    return L;
  };
  const spec = {
    radius: half, height: Math.max(3, half * 2 + 1.5), rest: temper === "bulk" ? [18, 14, 12] : [15, 11, 9], phaseLen: { 2: 44, 3: 34 }, turn: temper === "bulk" ? 0.3 : 1, moves,
    hints: { B: ANSWER.mage, D: ANSWER.beast },
    combos: { 1: rows(one, 1), 2: rows(two, 2), 3: rows(three, 3) },
    reactions: {
      guard: { after: 40, cd: 220, seq: ["G"] }, behind: { after: temper === "bulk" ? 46 : 26, cd: temper === "bulk" ? 150 : 90, seq: ["S"] },
      flee: { after: 16, cd: 130, seq: temper === "mage" ? ["B", { m: "B", d: 5 }] : ["D", "J"] }, far: { after: 70, cd: 170, seq: temper === "mage" ? ["K", "B"] : ["NEAR", "J", "H"] },
    },
    tick(c, b) {
      const o = b.old, u = c.def.ult; if (!o) return;
      if (u && moves.U.name !== u.name) Object.assign(moves.U, { name: u.name, tip: u.tip, act: u.dur, anim: u.anim ?? "enrage" });
      if (b.phase === 1 && o.st.enraged) o.st.enraged = false;
      if (now() % 2 === 0) try { c.def.onTick?.(o); } catch {}
    },
    onPhase(c, b, to) { const o = b.old; b.vars.par = 0; if (to !== 2 || !o) return; o.st.enraged = true; try { c.def.onEnrage?.({ ...o, target: c.target }); } catch {} try { c.boss.addEffect("speed", 12000, { amplifier: 0, showParticles: false }); } catch {} },
    onParry(c, b) {
      const v = b.vars, t = now();
      if (v.orb && t - v.orb.t <= 2) {                                                    // 되돌려 보낸 구슬
        const p = v.orb.p; v.orb = null; if (!valid(p)) return true;
        const from = { ...p.location }, d = toward(from, c.boss.location), n = Math.max(3, Math.ceil(dist2(from, c.boss.location) / 1.6));
        put(c, "hv_shot", { ...from, y: from.y }, yawOf(d), 1.6); sound(c.dim, from, "random.anvil_land", 1.6, 1.4, 40);
        later(n, () => { if (!valid(c.boss) || b.mode === "groggy" || b.mode === "phase") return; put(c, `hv_burst_${mat}`, ground(c.dim, c.boss.location), 0, 0.8); boom(c, c.boss.location, 1.2, 1); reel(c, b, "REEL", temper === "mage" ? 34 : 18); });
        return true;
      }
      if (temper === "duel") { if (v.parAt === undefined || t - v.parAt > 60) v.par = 0; v.parAt = t; v.par++; if (v.par >= 3) { v.par = 0; reel(c, b, "REEL", 48); return true; } const cur = b.cur; if (cur && !cur.m.strong) { posture(c, b, 12); return true; } }      // (받아쳐도 묶음은 이어진다)
    },
    onHurt(c, b, by, dmg, lvl) {
      const open = b.cur && ["TRIP", "STUN", "REEL"].includes(b.cur.id) ? 1.5 : 1;
      if (temper === "bulk") return fromBehind(c, b, by) ? 2.2 : 0.6;
      return open * (temper === "mage" && b.cur?.id === "K" ? 1.5 : 1);
    },
  };
  defineBoss2(key, spec);
}
