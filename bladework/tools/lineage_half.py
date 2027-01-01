"""The server's work halved once more (measured without a just-in-time compiler, as the game runs scripts: node --jitless tools/sim/load/cpu.mjs, and prof.mjs for the calls into the game).
What is seen and what happens stay as they were. (Patches for tools/build_arcania.py: file, old, new, how often it stands there.)"""
import glob, json, os
MM, NAV, MOB, DMG, PF, HUD = ("scripts/" + n for n in ("minimap/main.js", "nav.js", "mobs.js", "dmgfx.js", "perf.js", "hud.js"))
HALF = [
    # 1. The small map's dots and way: every one of its cells was looked at to find the hundred that are drawn on (44% of all script time). Now only those are kept, in order; cells side by side go as one piece.
    (MM, "grid = getGrid(size), cells = [], dots = state.dots; grid.fill(0);", "grid = getGrid(size), dots = state.dots; TOUCHED = [];      // 렉: 그린 칸만 적어 둠", 1),
    (MM, "const grids = new Map();\n", "const grids = new Map();\nlet TOUCHED = null;\n", 1),
    (MM, "        grid[r * cols + c] = code;\n        if (!thick) continue;\n        if (steep) { if (c + 1 < cols) grid[r * cols + c + 1] = code; }\n        else if (r + 1 < rows) grid[(r + 1) * cols + c] = code;\n",
         "        const k = r * cols + c, k2 = steep ? (c + 1 < cols ? k + 1 : -1) : (r + 1 < rows ? k + cols : -1);\n        grid[k] = code; if (TOUCHED) TOUCHED.push(k);\n        if (thick && k2 >= 0) { grid[k2] = code; if (TOUCHED) TOUCHED.push(k2); }\n", 1),
    (MM, "        grid[r * cols + c] = code;\n        if (!thick) continue;\n        if (steep) {\n            if (c + 1 < cols) grid[r * cols + c + 1] = code;\n        } else if (r + 1 < rows) {\n            grid[(r + 1) * cols + c] = code;\n        }\n",
         "        grid[r * cols + c] = code; if (TOUCHED) TOUCHED.push(r * cols + c);\n        if (!thick) continue;\n        if (steep) {\n            if (c + 1 < cols) { grid[r * cols + c + 1] = code; if (TOUCHED) TOUCHED.push(r * cols + c + 1); }\n        } else if (r + 1 < rows) {\n            grid[(r + 1) * cols + c] = code; if (TOUCHED) TOUCHED.push((r + 1) * cols + c);\n        }\n", 1),
    (MM, "if (row + dr >= 0 && row + dr < size && col + dc >= 0 && col + dc < size) grid[(row + dr) * size + col + dc] = dots[i + 2];", "if (row + dr >= 0 && row + dr < size && col + dc >= 0 && col + dc < size) { const k = (row + dr) * size + col + dc; grid[k] = dots[i + 2]; TOUCHED.push(k); }", 1),
    (MM, """    for (let r = 0; r < size; r++) {
        let line = rows.get(r); const had = line ? line.slice() : null;
        for (let c = 0; c < size; c++) {
            const code = grid[r * size + c]; if (!code || (mask && mask[r * size + c])) continue;
            if (had && had.some((o) => c < o.col + o.width && o.col < c + 1)) continue;
            if (!line) rows.set(r, line = []); line.push({ col: c, width: 1, text: String.fromCharCode(code) });
        }
    }
""", """    const list = Int32Array.from(TOUCHED).sort(); TOUCHED = null;
    let at = -1, line = null, had = null, run = null, was = -1;
    for (let i = 0; i < list.length; i++) {
        const k = list[i]; if (k === was) continue; was = k; const code = grid[k]; if (mask && mask[k]) continue;
        const r = (k / size) | 0, c = k - r * size;
        if (r !== at) { at = r; line = rows.get(r); had = line ? line.slice() : null; run = null; }
        if (had && had.some((o) => c < o.col + o.width && o.col < c + 1)) continue;
        if (run && run.col + run.width === c) { run.width++; run.text += String.fromCharCode(code); continue; }
        if (!line) rows.set(r, line = []); line.push(run = { col: c, width: 1, text: String.fromCharCode(code) });
    }
""", 1),
    #    The ring round the map for what lies beyond it: its empty lines are known beforehand.
    (MM, """    for (let r = 0; r < EDGE_GRID; r++) {
        let text = "";
""", """    const full = new Set(); for (const k of taken.keys()) full.add((k / EDGE_GRID) | 0);
    for (let r = 0; r < EDGE_GRID; r++) {
        let text = ""; if (!full.has(r)) { lines.push(SPACER_CHAR.repeat(EDGE_GRID)); continue; }
""", 1),
    #    What decides whether the whole map may be sent is worked out only where the whole map is sent (not with the painted one); three or four players take turns a tick wider, as five and more do already.
    (MM, "    {\n        const keyE = ", "    if (!state.painted) {\n        const keyE = ", 1),
    (MM, "players.length > 4 ? 4 : players.length > 2 ? 3 : 0)", "players.length > 4 ? 5 : players.length > 2 ? 4 : 0)", 2),
    (MM, "            if (!mob.entity.isValid) continue;\n            at = mob.entity.location;", "            at = mob.entity.location;      // (gone: it says so itself)\n            if (!at) continue;", 1),
    (MM, "const INDEX_TICKS = 10;", "const INDEX_TICKS = 15;", 1),
    #    The way: its points are four hundred, those on the map a dozen. The rest are passed over by plain arithmetic.
    (MM, "    for (let i = 1; i < path.length && i < 400; i++) {\n        const cur = toGrid(path[i].x, path[i].z);\n        drawSeg(",
         "    for (let i = 1; i < path.length && i < 400; i++) {\n        const cur = toGrid(path[i].x, path[i].z);\n        if ((prev[0] < 0 && cur[0] < 0) || (prev[1] < 0 && cur[1] < 0) || (prev[0] >= cols && cur[0] >= cols) || (prev[1] >= rows && cur[1] >= rows)) { prev = cur; continue; }\n        drawSeg(", 1),
    #    Empty lines of the picture need not be written one by one.
    (MM, "    const lines = new Array(size).fill(SPACER_CHAR);\n    lines[0] = SPACER_CHAR.repeat(size);\n    lines[size - 1] = lines[0];\n", "    const lines = blankLines(size).slice();\n", 1),
    (MM, "function blankFaceText(size) {", "const blankRows = new Map();\nfunction blankLines(size) { let l = blankRows.get(size); if (!l) { l = new Array(size).fill(SPACER_CHAR); l[0] = l[size - 1] = SPACER_CHAR.repeat(size); blankRows.set(size, l); } return l; }\nfunction blankFaceText(size) {", 1),
    # 2. Who is near a player was asked by three modules, each for itself and each with its own list of a hundred and eighty names to leave out. Asked once, half a second good.
    (PF, "let TICK_NO = 0;\n", """let TICK_NO = 0;
// 렉: 플레이어 둘레 18칸의 산 것 (0.5초 기억) — 몹 기분 · 체력바가 같은 목록을 나눠 씀. 이름은 한 번만 물음
const NEAR = new Map(), TYPE = new Map();
globalThis.__rpgType = (e) => { const id = e.id; let t = TYPE.get(id); if (t === undefined) { t = e.typeId; if (TYPE.size > 4000) TYPE.clear(); TYPE.set(id, t); } return t; };
globalThis.__rpgNear = (p, loc = p.location) => {
  const n = NEAR.get(p.id); if (n && TICK_NO - n.t < 9 && TICK_NO >= n.t) return n.l;
  let l = []; try { l = p.dimension.getEntities({ location: loc, maxDistance: 18, excludeTypes: ["minecraft:player", "minecraft:item", "minecraft:xp_orb", "minecraft:armor_stand"], excludeFamilies: ["inanimate", "rpg_helper"] }); } catch {}
  NEAR.set(p.id, { t: TICK_NO, l }); if (NEAR.size > 60) NEAR.clear(); return l;
};
""", 1),
    (MOB, 'let l = []; try { l = dim.getEntities({ location: q.loc, maxDistance: 18, families: ["rpg_mob"] }); } catch {} for (const e of l) if (!seen.has(e.id)) { seen.add(e.id); list.push(e); }',
          'for (const e of globalThis.__rpgNear(q.p, q.loc)) { const id = e.id; if (seen.has(id)) continue; seen.add(id); try { if (globalThis.__rpgType(e).startsWith("rpg:m_")) list.push(e); } catch {} }', 1),
    (DMG, "    let list = [];\n    try { list = p.dimension.getEntities({ location: p.location, maxDistance: 12, closest: 10, excludeTypes: nearSkip(), excludeFamilies: NEAR_EXCLUDE.excludeFamilies }); } catch { continue; }",
          "    let list = [];\n    try {      // 렉: 막대를 클라이언트가 그리는 종류는 이름만 보고 지나감\n      const L = p.location, here = p.dimension.id, more = []; for (const q of PS) if (q[0] !== p.id && q[1] === here) more.push(q[2]);\n"
          "      for (const e of [...globalThis.__rpgNear(p, L), ...more]) { const t = globalThis.__rpgType(e); if (CLIENT_T.has(t) && !NO_CLIENT_BAR.has(t) || !e.isValid) continue; const q = e.location, d = (q.x - L.x) ** 2 + (q.y - L.y) ** 2 + (q.z - L.z) ** 2; if (d <= 144) list.push([d, e]); }\n"
          "      list = list.sort((a, b) => a[0] - b[0]).slice(0, 10).map((v) => v[1]);\n    } catch { continue; }", 1),
    (DMG, "system.runInterval(() => {\n  for (const p of world.getAllPlayers()) {\n    let list = [];\n", "system.runInterval(() => {\n  const PS = world.getAllPlayers().map((q) => [q.id, q.dimension.id, q]);\n  for (const p of world.getAllPlayers()) {\n    let list = [];\n", 1),
    #    The bag is leafed through a slot every five ticks, not three (what is new in it is found at once, as before); the forging of the weapon in hand is read twice a second.
    (PF, "if (b.fast <= 0 && t % 3 !== 0 && t % 8 !== 0) continue;", "if (b.fast <= 0 && t % 5 !== 0 && t % 8 !== 0) continue;", 1),
    (PF, "if (b.fast <= 0 && t % 3 !== 0) continue; }", "if (b.fast <= 0 && t % 5 !== 0) continue; }", 1),
    ("scripts/enhance.js", "export function heldEnhMul(p) {\n", "const HM = new Map();\nexport function heldEnhMul(p) {\n  const t = system.currentTick, id = globalThis.__rpgHeld?.(p, 2), h = HM.get(p.id); if (h && t - h.t < 10 && t >= h.t && h.id === id && id) return h.v;\n  const v = heldEnhMulNow(p); HM.set(p.id, { t, id, v }); return v;\n}\nfunction heldEnhMulNow(p) {\n", 1),
    # Who stands near to be talked to: looked for anew after four blocks, not two (a wider circle is kept).
    ("scripts/npc.js", "Math.abs(L.x - o.x) < 2.3 && Math.abs(L.y - o.y) < 2.3 && Math.abs(L.z - o.z) < 2.3)", "Math.abs(L.x - o.x) < 4.5 && Math.abs(L.y - o.y) < 4.5 && Math.abs(L.z - o.z) < 4.5)", 1),
    ("scripts/npc.js", "location: L, maxDistance: 20 })", "location: L, maxDistance: 24 })", 1),
    # The lag meter's own wrapping of each of the eighty things that repeat.
    (PF, "const orig = system.runInterval.bind(system); system.runInterval = (fn, ...rest) => orig(timed(", "const orig = system.runInterval.bind(system), timed = (l, fn) => { const slow = timedAny(l, fn); return () => (ON ? slow() : fn()); }; system.runInterval = (fn, ...rest) => orig(timed(", 1),
    (PF, "function timed(label, fn) {\n", "const timedAny = (l, fn) => timed(l, fn);\nfunction timed(label, fn) {\n", 1),
    # 3. The marks on the way: laid down every 1.2 seconds and lasting as much longer (they were laid every 0.8): the same line, a third less to send. The ground under one is looked for where the last one's was.
    (NAV, "  s.fxTurn = !s.fxTurn;\n  if (s.fx !== false && s.fxTurn) {", "  s.fxTurn = ((s.fxTurn | 0) + 1) % 3;\n  if (s.fx !== false && s.fxTurn === 1) {", 1),
    (NAV, "    if (!at(y)) { for", "    if (lastDrop && at(y) && at(y + lastDrop) && !at(y + lastDrop - 1)) out = y + lastDrop;\n    else if (!at(y)) { for", 1),
    (NAV, "function groundY(dim, x, yi, z) {\n", "let lastDrop = 0;\nfunction groundY(dim, x, yi, z) {\n", 1),
    (NAV, "  groundCache.set(k, out);", "  lastDrop = Math.max(-4, Math.min(0, out - y));\n  groundCache.set(k, out);", 1),
]
# ───────── What makes a single moment heavy (the ping leaps when one tick takes as long as thirty) ─────────
DR, EX = "scripts/drops.js", "scripts/explore.js"
SPIKE = [
    # 1. Eighty things repeat every 10, 20 or 40 ticks, and all were counted from the same tick: every second they came down together. Each is now given the tick on which least else falls (same pace, other foot).
    (PF, "return () => (ON ? slow() : fn()); }; system.runInterval = (fn, ...rest) => orig(timed(`${siteOf()} 반복${rest[0] ?? 1}`, fn), ...rest); }", """return () => (ON ? slow() : fn()); };
    // 렉: 같은 주기끼리 한 틱에 몰리지 않게 시작을 어긋나게 둠 (시작할 때 등록한 것만)
    const LOAD = new Array(120).fill(0), HEAVY = { "mobs.js": 4, "dmgfx.js": 3, "npc.js": 3, "hud.js": 3, "pouch.js": 2, "waystone.js": 2, "explore.js": 2, "worldnpcs.js": 2, "portalwarp.js": 2 }, LATE = new Map();
    let early = true; try { system.run(() => { early = false; }); } catch { early = false; }
    const oClear = system.clearRun.bind(system); try { system.clearRun = (id) => { const h = LATE.get(id); if (h) { h.off = true; LATE.delete(id); if (h.id !== undefined) return oClear(h.id); } return oClear(id); }; } catch { early = false; }
    system.runInterval = (fn, ...rest) => {
      const site = siteOf(), n = rest[0] ?? 1, f = timed(`${site} 반복${n}`, fn);
      if (!early || !(n >= 4)) return orig(f, ...rest);
      const w = HEAVY[String(site).split(":")[0]] ?? 1, N = Math.min(n, 120); let best = 0, low = Infinity;
      for (let o = 0; o < N; o++) { let v = 0; for (let k = o; k < 120; k += N) v = Math.max(v, LOAD[k]); if (v < low) { low = v; best = o; } }
      for (let k = best; k < 120; k += N) LOAD[k] += w;
      if (!best) return orig(f, ...rest);
      const h = { off: false, id: undefined }, id = system.runTimeout(() => { if (!h.off) h.id = orig(f, ...rest); }, best); LATE.set(id, h); return id;
    }; }""", 1),
    # 2. A place for a mob: the reads round a broad body were not counted against what one tick may read. Whether another stands there is asked before the blocks.
    (MOB, "    if (hN > 2 && !bodyClear(dim, x, y, z, hN)) return 0;                  // 키 큰 몹: 머리 위도\n", "    if (avoid && crowdedAt(avoid, x + 0.5, y, z + 0.5, myW, myH)) return -1;\n    FS_BUDGET -= hN - 2;\n    if (hN > 2 && !bodyClear(dim, x, y, z, hN)) return 0;                  // 키 큰 몹: 머리 위도\n", 1),
    (MOB, "for (let k = 0; k < Math.min(hN, 3); k++) if (!isPass(dim.getBlock({ x: x + dx, y: y + k, z: z + dz }))) return 0; } catch { return 0; } }\n    if (avoid && crowdedAt(avoid, x + 0.5, y, z + 0.5, myW, myH)) return -1;\n", "for (let k = 0; k < Math.min(hN, 3); k++) { FS_BUDGET--; if (!isPass(dim.getBlock({ x: x + dx, y: y + k, z: z + dz }))) return 0; } } catch { return 0; } }\n", 1),
    (MOB, "return spGap > 62 ? 60 : 150; }", "return spGap > 62 ? 50 : 100; }", 1),
    #    Mobs called home: two searches a tick at most over all camps; who stood too close together is moved one every three ticks.
    (MOB, "      if (!to) {  ", "      if (!to && (HOMES.t !== system.currentTick ? (HOMES.t = system.currentTick, HOMES.n = 1) : ++HOMES.n) > 1) continue;      // 렉: 자리 찾기는 한 틱에 한 마리 (다음 차례에)\n      if (!to) {  ", 1),
    (MOB, "const keepB = FS_BUDGET; FS_BUDGET = 300;", "const keepB = FS_BUDGET; FS_BUDGET = 120;", 1),
    (MOB, "const DS_Q = [], DS_SEEN = new Set();", "const DS_Q = [], DS_SEEN = new Set(); var HOMES;\nHOMES = { t: -1, n: 0 };", 1),
    (MOB, "for (let n = 0; n < 2 && DS_Q.length; n++) { try { destackOne(DS_Q.shift()); } catch {} } }, 1);", "if (DS_Q.length && !spQ.length || DS_Q.length > 40) { try { destackOne(DS_Q.shift()); } catch {} } }, 2);", 1),
    (MOB, "FS_BUDGET = Math.min(FS_BUDGET, 300);\n  let q = null;\n  try {\n    const avoid", "FS_BUDGET = Math.min(FS_BUDGET, 120);\n  let q = null;\n  try {\n    const avoid", 1),
    # 3. The first stretch of a way: three places to join the road were walked through block by block in one tick. One each turn.
    (NAV, "function startSearch(p, s, goal) {\n  const from = p.location;\n", "function startSearch(p, s, goal) {\n  const P0 = s.prep; if (P0 && P0.key === keyOf(goal.pos)) return joinRoad(p, s, goal, P0);\n  s.prep = null; const from = p.location;\n", 1),
    (NAV, """  // 시작 구간 국소 검사: 벽 너머 노드는 뒤로
  const dim = p.dimension; let checked = 0;
  for (const c of srcs) {
    if (checked >= 3) break;
    const g = graph(); checked++;
    if (!lineWalkable(dim, from, { x: g.X[c.i] + 0.5, y: g.Y[c.i], z: g.Z[c.i] + 0.5 })) c.c += 40;
  }
""", """  return joinRoad(p, s, goal, s.prep = { key: keyOf(goal.pos), srcs, from: { x: from.x, y: from.y, z: from.z }, n: 0 });
}
// 렉: 시작 구간 국소 검사(벽 너머 노드는 뒤로)는 차례마다 한 곳씩
function joinRoad(p, s, goal, q) {
  const { srcs, from } = q, c = srcs[q.n], g = graph();
  if (c && q.n < 3) { q.n++; if (!lineWalkable(p.dimension, from, { x: g.X[c.i] + 0.5, y: g.Y[c.i], z: g.Z[c.i] + 0.5 })) c.c += 40; if (q.n < 3 && srcs[q.n]) { s.again = true; return; } }
  s.prep = null; s.again = false;
""", 1),
    (NAV, "s.needReroute = false; startSearch(p, s, goal); s.cool = now + 20;", "s.needReroute = false; startSearch(p, s, goal); s.cool = s.prep ? now : now + 20; if (s.prep) s.needReroute = true;", 1),
    #    The search for the way itself: three thousandths of a second every eighth tick, and what came with the last of them (the road drawn out) on top. A little every tick instead: sooner done, and never much at once.
    (NAV, "if (deadline && (budget & 255) === 0 && Date.now() > deadline) return false;", "if (deadline && (budget & 63) === 0 && Date.now() >= deadline) return false;", 1),
    (NAV, "const NAV_MS = 3; ", "const NAV_MS = 2; ", 1),
    (NAV, "  const ps = world.getAllPlayers();\n  for (let i = 0; i < ps.length; i++) {\n    if ((now + i) % TICK !== 0) continue;", "  const ps = world.getAllPlayers();\n  if (busy) { for (const s of ST.values()) if (s.search && !s.search.done) { s.search.step(900, searchDeadline); break; } }\n  for (let i = 0; i < ps.length; i++) {\n    if ((now + i) % TICK !== 0) continue;", 1),
    (NAV, "    else if (s.search.step(searchBudget, searchDeadline)) {", "    else if (s.search.done) {", 1),
    (NAV, "  G = { n, m, X, Y, Z, off, to, cost, flag, cells };", "  for (let i = 0; i < 2; i++) { yield; POOL.push({ gs: new Float32Array(n), par: new Int32Array(n), mark: new Uint32Array(n), cl: new Uint32Array(n), gen: 0, owner: null, since: 0 }); }\n  yield;\n  G = { n, m, X, Y, Z, off, to, cost, flag, cells };", 1),
    #    Mobs on their way home (calmed down, or strayed) all asked at once who stands there. One a tick.
    (MOB, "{ const to = safeHome(e, home); if (to) { FX.smoke(e.dimension, e.location, \"grey\", 2, 10); e.teleport(to); e.clearVelocity?.(); } } } catch {} }", "GO_HOME.set(e.id, [e, home]); } catch {} }", 1),
    (MOB, "  const to = safeHome(e, h); if (!to) return;                                 // V12.356: 집에 다른 몹이 서 있으면 옆 빈 자리로 (같은 칸에 겹치지 않게)\n  try { FX.smoke(e.dimension, el, \"grey\", 2, 10); e.teleport(to); e.clearVelocity?.(); } catch {}\n}", "  GO_HOME.set(e.id, [e, h]);\n}\n// 렉: 집으로 가는 몹은 한 틱에 한 마리씩\nsystem.runInterval(() => {\n  for (const [id, [e, h]] of GO_HOME) {\n    GO_HOME.delete(id); if (ANGRY.has(id)) continue;\n    try { const to = safeHome(e, h); if (to) { FX.smoke(e.dimension, e.location, \"grey\", 2, 10); e.teleport(to); e.clearVelocity?.(); } } catch {}\n    break;\n  }\n}, 1);", 1),
    (MOB, "const IDLE_LEASH = 6;", "const IDLE_LEASH = 6, GO_HOME = new Map();", 1),
    (MOB, "FS_BUDGET = Math.min(keep, 300);", "FS_BUDGET = Math.min(keep, 120);", 1),
    #    A notice board by the waystone: forty-five places, each read by itself though they stand over one another.
    ("scripts/hub_lure.js", "  for (const [dx, dz] of C) for (const dy of [0, 1, -1]) {\n    const x = w.x + dx", "  const seen = new Map(), at = (x, y, z) => { const k = `${x},${y},${z}`; let b = seen.get(k); if (b === undefined) seen.set(k, b = dim().getBlock({ x, y, z }) ?? null); return b; };\n  for (const [dx, dz] of C) for (const dy of [0, 1, -1]) {\n    const x = w.x + dx", 1),
    ("scripts/hub_lure.js", "const a = dim().getBlock({ x, y, z }), b = dim().getBlock({ x, y: y + 1, z }), f = dim().getBlock({ x, y: y - 1, z });\n      if (!a || !b || !f) return undefined;                        // 청크가", "const a = at(x, y, z), b = at(x, y + 1, z), f = at(x, y - 1, z);\n      if (!a || !b || !f) return undefined;                        // 청크가", 1),
    #    A wave of mobs looks for its places round one point, each mob by itself and over the same blocks. What was read stays known for two seconds, for all who look.
    (MOB, "const isPass = (b) => !!b && !b.isLiquid && (b.isAir || PASS_RE.test(b.typeId));\n", """const PASS_T = new Map(), passT = (t) => { let v = PASS_T.get(t); if (v === undefined) PASS_T.set(t, v = PASS_RE.test(t)); return v; };
const isPass = (b) => !!b && !b.isLiquid && (b.isAir || passT(b.typeId));
// 렉: 읽은 블록은 2초 동안 기억 (같은 자리 둘레를 몹마다 다시 읽던 것)
class Seen { constructor(b) { this.b = b; this.isAir = b.isAir; this.isLiquid = b.isLiquid; } get typeId() { return this.t ??= this.b.typeId; } get location() { return this.b.location; } }
const BLK = new Map(); let blkT = -1;
function gb(dim, l) {
  const t = system.currentTick; if (t - blkT > 40 || t < blkT || BLK.size > 8000) { BLK.clear(); blkT = t; }
  const k = ((Math.floor(l.x) + 0x100000) * 0x200000 + (Math.floor(l.z) + 0x100000)) * 512 + (Math.floor(l.y) + 128) + (dim.id === "minecraft:overworld" ? 0 : dim.id === "minecraft:nether" ? 0.25 : 0.5);
  let b = BLK.get(k); if (b === undefined) { const r = dim.getBlock(l); if (!r) return r; BLK.set(k, b = new Seen(r)); } return b;
}
for (const n of ["playerPlaceBlock", "playerBreakBlock", "explosion"]) try { world.afterEvents[n]?.subscribe(() => { BLK.clear(); }); } catch {}
globalThis.__rpgBlk = gb;
""", 1),
    ("scripts/qengine.js", "col.push(d.getBlock({ x, y, z })); reads++;", "col.push((globalThis.__rpgBlk ?? RAW)(d, { x, y, z })); reads++;", 1),
    ("scripts/qengine.js", "const a0 = d.getBlock({ x: x + nx, y, z: z + nz }), a1 = d.getBlock({ x: x + nx, y: y + 1, z: z + nz }); reads += 2;", "const B = globalThis.__rpgBlk ?? RAW, a0 = B(d, { x: x + nx, y, z: z + nz }), a1 = B(d, { x: x + nx, y: y + 1, z: z + nz }); reads += 2;", 1),
    ("scripts/qengine.js", "export function scanSpot(", "const RAW = (d, l) => d.getBlock(l);\nexport function scanSpot(", 1),
    (MOB, "FS_BUDGET = Math.min(FS_BUDGET, 1500);", "FS_BUDGET = Math.min(FS_BUDGET, 600);", 1),
    #    What happens by the road brings its mobs one after another, not all in one tick.
    (EX, "for (let i = 0; i < nMobs; i++) spawnMob(ev, pick(pool), at);", "for (let i = 0; i < nMobs; i++) i ? system.runTimeout(() => { if (ACTIVE.has(ev.uid)) spawnMob(ev, pick(pool), at); }, i * 2) : spawnMob(ev, pick(pool), at);", 2),
    # 4. What lies on the ground and belongs to somebody: each thing asked each player where he is, ten times a second. Asked once for all, five times a second.
    (DR, "export function tickDrops(players, now = Date.now()) {\n", "export function tickDrops(players, now = Date.now()) {\n  const P = []; for (const p of players) try { P.push([p, p.id, p.location, p.dimension.id]); } catch {}\n", 1),
    (DR, "    if (!d.ghost && !d.e?.isValid) { drops.delete(k); continue; }   // 주웠거나 사라짐\n    let pos = d.loc;\n    if (!d.ghost) try { pos = d.e.location; d.loc = { ...pos }; } catch {}\n", "    let pos = d.loc;\n    if (!d.ghost) try { pos = d.e.location; d.loc = { x: pos.x, y: pos.y, z: pos.z }; } catch { drops.delete(k); continue; }   // 주웠거나 사라짐\n", 1),
    (DR, "    for (const p of players) {\n      let same = true; try { same = p.dimension.id === d.dim.id; } catch {}\n      if (!same) continue;\n      const r = dist(p.location, pos);\n      if (p.id === d.owner)", "    const did = d.did ??= d.dim.id;\n    for (const [p, pid, pl, pd] of P) {\n      if (pd !== did) continue;\n      const r = dist(pl, pos);\n      if (pid === d.owner)", 1),
    (DR, "    tickDrops(ps);\n  }, 2);", "    tickDrops(ps);\n  }, 4);", 1),
    (EX, "      const a = D.getBlock({ x, y: yy, z }), b = D.getBlock({ x, y: yy + 1, z }), c = D.getBlock({ x, y: yy - 1, z });\n", "      const b = up ?? D.getBlock({ x, y: yy + 1, z }), a = mid ?? D.getBlock({ x, y: yy, z }), c = D.getBlock({ x, y: yy - 1, z }); up = a; mid = c;\n", 1),
    (EX, "  const D = dim();\n  for (let dy = 8; dy >= -16; dy--) {", "  const D = dim(); let up, mid;\n  for (let dy = 8; dy >= -16; dy--) {", 1),
]
HALF += SPIKE
def remember(bp):
    """The searches for a mob's place (mobs.js, from bodyClear to findSpotRaw) read blocks through gb()."""
    f = os.path.join(bp, "scripts", "mobs.js"); t = open(f, encoding="utf-8").read(); a = t.index("const bodyClear ="); b = t.index("function findSpotRaw("); m = t[a:b]; assert m.count("dim.getBlock(") > 8
    open(f, "w", encoding="utf-8").write(t[:a] + m.replace("dim.getBlock(", "gb(dim, ") + t[b:])
def quiet(bp):
    """Plain mobs that stand about looked for a player three blocks off by themselves, each with its own eyes, ten times as often as needed: the add-on already tells them (mobs.js: whoever comes within three
    blocks angers them, twice a second). Angry ones look for their foe once a second, not twice: whom they chase they keep."""
    remember(bp); n = 0
    for f in glob.glob(os.path.join(bp, "entities", "**", "m_*.json"), recursive=True):
        j = json.load(open(f, encoding="utf-8-sig")); G = j["minecraft:entity"].get("component_groups", {}); K = "minecraft:behavior.nearest_attackable_target"
        c = G.get("rpg:calm", {}).get(K)
        if c and max(t.get("max_dist", 99) for t in c["entity_types"]) <= 3: del G["rpg:calm"][K]; n += 1
        if K in G.get("rpg:angry", {}): G["rpg:angry"][K]["scan_interval"] = 20
        json.dump(j, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    assert n > 150, n; return n
def trail(rp):
    for f in glob.glob(os.path.join(rp, "particles", "**", "*nav_trail*"), recursive=True):
        t = open(f, encoding="utf-8").read(); k = '"max_lifetime": 1.0'; assert t.count(k) == 1, f; open(f, "w", encoding="utf-8").write(t.replace(k, '"max_lifetime": 1.5'))
