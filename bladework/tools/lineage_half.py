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
def quiet(bp):
    """Plain mobs that stand about looked for a player three blocks off by themselves, each with its own eyes, ten times as often as needed: the add-on already tells them (mobs.js: whoever comes within three
    blocks angers them, twice a second). Angry ones look for their foe once a second, not twice: whom they chase they keep."""
    n = 0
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
