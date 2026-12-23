"""The Line Age add-on's dungeons, doing all they did with a fraction of the work (measured offline: tools/sim/load/dungeon.mjs). Nothing is left out: the same mobs, as many,
as soon, in as good places. What is saved is asking the game over and over what is already known. (Patches for tools/build_arcania.py: file, old, new, how often it stands there.)"""
M = "scripts/mobs.js"
LIGHT = [
    # 1. Which dungeons still wait to be set up is known; it was worked out anew, for more than a hundred of them, every two seconds, for ever.
    (M, "function setDef(k, v) { const s = defLoad();", "let PEND = null;      // 렉: 아직 안 깔린 던전만 기억 (바뀔 때만 다시 셈)\nfunction setDef(k, v) { PEND = null; const s = defLoad();", 1),
    (M, "  let moved = 0; const todo = [];\n  for (const key of DEF_KEYS) {\n    let st = getDef(key);\n",
        "  let moved = 0; const todo = [], at = [];\n"
        "  if (PEND && !PEND.length) return;\n"
        "  for (const p of players) { try { if (p.dimension.id === dim.id) at.push(p.location); } catch {} }      // 렉: 플레이어 자리는 한 번만 물음\n"
        "  const fresh = !PEND, wait = [];\n"
        "  for (const key of PEND ?? DEF_KEYS) {\n    let st = getDef(key);\n", 1),
    (M, "    if (st.startsWith(\"placed\") || st === \"removed\" || !dgOn(key)) continue;\n    if (st.startsWith(\"fail:\") && system.currentTick < Number(st.slice(5))) continue;   // 실패한 곳은 10분 뒤 다시\n    const a = WORLD_ANCHORS[key];\n    let best = Infinity;\n"
        "    for (const p of players) { try { if (p.dimension.id === dim.id) best = Math.min(best, Math.hypot(p.location.x - a.x, p.location.z - a.z)); } catch {} }\n    if (best <= 96) todo.push([key, best]);\n  }\n",
        "    if (st.startsWith(\"placed\") || st === \"removed\") continue;\n    wait.push(key);\n    const a = WORLD_ANCHORS[key];\n    let best = Infinity;\n"
        "    for (const l of at) { const dx = l.x - a.x, dz = l.z - a.z; if (dx < 96 && dx > -96 && dz < 96 && dz > -96) best = Math.min(best, Math.hypot(dx, dz)); }\n"
        "    if (best > 96 || !dgOn(key) || (st.startsWith(\"fail:\") && system.currentTick < Number(st.slice(5)))) continue;   // 실패한 곳은 10분 뒤 다시\n    todo.push([key, best]);\n  }\n"
        "  if (fresh && moved < 2) PEND = wait;\n", 1),
    # 2. The ground for a spawner is looked for down a column of up to 67 blocks: in short steps, spread over the ticks by the game's own job queue.
    (M, "function groundAt(dim, x, z, yHint, up = 24) {", "function* groundAt(dim, x, z, yHint, up = 24) {", 1),
    (M, "    if (y !== top) { a2 = a1; a1 = b; }\n    try { b = dim.getBlock({ x, y, z }); } catch { return undefined; }\n", "    if (y !== top) { a2 = a1; a1 = b; if ((top - y) % 12 === 0) yield; }\n    try { b = dim.getBlock({ x, y, z }); } catch { return undefined; }\n", 1),
    (M, "const gy = groundAt(dim, x, z, a.y, a.cave ? 3 : 24);", "const gy = yield* groundAt(dim, x, z, a.y, a.cave ? 3 : 24);", 1),
    # 3. Every spawner of the world was looked at once a second. Those with nobody near and nothing standing have nothing to do, and which they are is plain arithmetic.
    (M, "if (spPos >= spOrder.length) { spOrder = [...spCache.keys()]; spPos = 0; } }", "if (spPos >= spOrder.length) { spOrder = spDue(); spPos = 0; } }", 1),
    (M, "function drainSpawns(t0) {\n", """// 렉: 누가 가까이 있거나 켜져 있는 생성기만 (나머지는 할 일이 없음 — 거리 계산만으로 알 수 있음). 1초 안에 걸어 들어올 거리(+24칸)까지 넣음
function spDue() {
  const out = [], ps = playersNow();
  for (const [id, r] of spCache) {
    if (r.active) { out.push(id); continue; }
    const R = r.radius * r.far + 24;
    for (const q of ps) { const dx = q.loc.x - r.x, dz = q.loc.z - r.z; if (dx < R && dx > -R && dz < R && dz > -R && q.dim === dimIdOf(r)) { out.push(id); break; } }
  }
  return out;
}
const dimIdOf = (r) => (r.dim.includes(":") ? r.dim : `minecraft:${r.dim}`);
function drainSpawns(t0) {
""", 1),
    # ...and where the players stand is asked four times less often: nobody walks a block in that time
    (M, "const t = system.currentTick; if (t === plTick) return plList;", "const t = system.currentTick; if (plTick >= 0 && t - plTick < 4) return plList;", 1),
    # 4. A place that was good to stand on is good again. A dungeon learns its own floor: each place found is kept, and a mob that comes back takes one of them (its blocks looked at again, four or five of them,
    #    and nobody standing there), in place of falling down two dozen columns of blocks at random, up to 400 blocks a tick.
    (M, "/** 겹치지 않는 자리 찾기 + 예약", """const FLOOR = new Map(), PEAK = new WeakSet(), FLOOR_MAX = 40;      // 렉: 던전마다 '서 있을 수 있는 자리'를 익혀 둠 (키 → 자리 목록)
const CROWD = new Map();                                                    // 렉: 던전 하나의 몹 자리는 10틱에 한 번만 물음 (그 사이 새로 정한 자리는 RECENT 로 앎)
function crowdOf(r, dim, extra) {
  let far = r.radius ?? 6; const c = center(r); for (const q of r.pts ?? []) far = Math.max(far, Math.hypot(q[0] - r.x, q[1] - r.y, q[2] - r.z) + (q[3] ?? 6));
  const R = far + extra, k = `${r.id}|${extra}`, t = system.currentTick; let h = CROWD.get(k);
  if (!h || t - h.t >= 10) { if (CROWD.size > 60) CROWD.clear(); CROWD.set(k, h = { t, l: crowdNear(dim, c, R).filter((o) => o.id) }); }
  const out = h.l.slice(); for (const o of RECENT) if (o.d === dim.id && t - o.t <= RECENT_T && Math.abs(o.x - c.x) <= R && Math.abs(o.z - c.z) <= R) out.push(o);
  return out;
}
/** 겹치지 않는 자리 찾기 + 예약""", 1),
    (M, "  const avoid = crowdNear(dim, c, (R ?? at?.rad ?? sp?.rad ?? r.radius ?? 6) + (maxLv > 1 ? 18 : 5));\n  const q = findSpot(r, dim, i, at, noFb, sz, maxLv, { avoid, flat: true });\n  if (!q) return q;\n",
        """  const own = r.id && !at && R === undefined;
  const avoid = own ? crowdOf(r, dim, maxLv > 1 ? 18 : 5) : crowdNear(dim, c, (R ?? at?.rad ?? sp?.rad ?? r.radius ?? 6) + (maxLv > 1 ? 18 : 5));
  let q = null, known = null;
  if (r.id) {
    const k = `${r.id}|${at ? `${Math.floor(at.x)},${Math.floor(at.y)},${Math.floor(at.z)},${at.rad ?? 3}` : i !== undefined && r.pts?.length ? i % r.pts.length : "*"}|${Math.ceil((sz?.h ?? 1.8) - 0.05)}|${Math.max(1, sz?.w ?? 0.6)}|${r.x},${r.y},${r.z},${r.radius}`;
    known = FLOOR.get(k); if (!known) { if (FLOOR.size > 300) FLOOR.clear(); FLOOR.set(k, known = []); }
    // (많이 알수록 아는 자리에서, 아직 적으면 새 자리도 찾아 가며 — 늘 같은 자리에 서지 않게)
    if (known.length && Math.random() < known.length / 10) for (let n = 0; n < 6 && known.length && FS_BUDGET > 6; n++) {
      const j = Math.floor(Math.random() * known.length), o = known[j]; if (crowdedAt(avoid, o.x, o.y, o.z, sz?.w ?? 0.6, sz?.h ?? 1.8)) continue;
      FS_BUDGET -= 5; if (quickOk(dim, o, sz)) { q = { x: o.x, y: o.y, z: o.z }; break; } known.splice(j, 1);
    }
  }
  if (!q) {
    q = findSpot(r, dim, i, at, noFb, sz, maxLv, { avoid, flat: true });
    if (q && known && !PEAK.has(q) && !known.some((o) => o.x === q.x && o.y === q.y && o.z === q.z)) { if (known.length >= FLOOR_MAX) known.splice(Math.floor(Math.random() * known.length), 1); known.push({ x: q.x, y: q.y, z: q.z }); }
  }
  if (!q) return q;
""", 1),
    (M, "    if (n > fbScore) { fbScore = n; fb = { x: x + 0.5, y, z: z + 0.5 }; }\n", "    if (n > fbScore) { fbScore = n; fb = { x: x + 0.5, y, z: z + 0.5 }; PEAK.add(fb); }\n", 1),
    # ...so what may still be read for it in one tick can be less than half; it goes on in the next
    (M, "  FS_BUDGET = 400;                                                          // 블록 읽기 400칸/틱 (게임에서 약 5ms)", "  FS_BUDGET = spBudget(t0);                                                 // 블록 읽기 150칸/틱 (전 400) · 서버가 밀리는 동안은 60칸", 1),
    (M, "if ((j.lt = (j.lt ?? 0) + 1) >= 3)", "if ((j.lt = (j.lt ?? 0) + 1) >= 8)", 1),
    (M, "let spOrder = [], spPos = 0,", "let spLast = 0, spGap = 50;\nfunction spBudget(t0) { const g = t0 - spLast; spLast = t0; if (g > 0 && g < 1500) spGap += (Math.min(g, 250) - spGap) * 0.08; return spGap > 62 ? 60 : 150; }\nlet spOrder = [], spPos = 0,", 1),
    # 5. Which slot a mob belongs to never changes; it was read back from each of them every second. And the spawner's own block is looked at every five seconds, not every one.
    (M, "    let s; try { s = e.getDynamicProperty(\"rpg:slot\"); } catch {}\n    if (s === undefined || s >= slotLen(r)", "    if (LEAVING.has(e.id)) continue;\n    let s = SLOT_ID.get(e.id); if (s === undefined) { try { s = e.getDynamicProperty(\"rpg:slot\"); } catch {} if (s !== undefined) { if (SLOT_ID.size > 3000) SLOT_ID.clear(); SLOT_ID.set(e.id, s); } }\n    if (s === undefined || s >= slotLen(r)", 1),
    (M, "  let blk; try { blk = dim.getBlock({ x: r.x, y: r.y, z: r.z }); } catch {}\n  if (!blk) return;                                                         // 청크 로드 전\n  if (!blk.typeId.startsWith(\"rpg:spawner_\"))",
        "  const seenB = BLK_OK.get(r.id) ?? -1e9; let blk = null;\n  if (system.currentTick - seenB >= 100 || !r.active) { try { blk = dim.getBlock({ x: r.x, y: r.y, z: r.z }); } catch {}\n  if (!blk) return; BLK_OK.set(r.id, system.currentTick); }                 // 청크 로드 전\n  if (blk && !blk.typeId.startsWith(\"rpg:spawner_\"))", 1),
    # 6. When the last player leaves, all of its mobs were taken away in one tick: now two a tick.
    (M, "function despawnAll(r) { for (const e of tagged(r)) try { e.remove(); } catch {} }\n",
        "function despawnAll(r) { for (const e of tagged(r)) try { e.remove(); } catch {} }\n"
        "const SLOT_ID = new Map(), BLK_OK = new Map(), LEAVING = new Map();         // 렉: 몹 → 칸 번호 · 생성기 블록을 마지막으로 본 때 · 치우는 중인 몹\n"
        "function despawnSoft(r) { for (const e of tagged(r)) { try { LEAVING.set(e.id, e); } catch {} } }\n"
        "system.runInterval(() => { if (!LEAVING.size) return; let n = 0; for (const [id, e] of LEAVING) { LEAVING.delete(id); SLOT_ID.delete(id); try { e.remove(); } catch {} if (++n >= 2) break; } }, 1);\n", 1),
    (M, "{ if (r.active) { despawnAll(r); despawnExtras(r); r.active = false; markDirty(r); } return; }", "{ if (r.active) { despawnSoft(r); despawnExtras(r); r.active = false; markDirty(r); } return; }", 1),
]
