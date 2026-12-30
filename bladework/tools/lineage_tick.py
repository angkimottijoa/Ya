"""The Line Age add-on's every-tick work, done with a fraction of the effort (measured offline: tools/sim/load/cpu.mjs and prof.mjs). No feature is taken away and nothing is
drawn smaller, later in any way one could see, or coarser: the same answer is reached by a shorter way - what is known is kept, what has not changed is not made again.
(Patches for tools/build_arcania.py: file, old, new, how often it stands there.)"""
P, MM, NAV, PIN = "scripts/perf.js", "scripts/minimap/main.js", "scripts/nav.js", "scripts/minimap/pins.js"
TICK = [
    # ---- perf.js: the lag meter weighed on everything it measures, also when switched off. Its counters are now put in place when it is switched on and taken out again after.
    (P, "  return function (...a) {\n    if (!ON) return fn.apply(this, a);\n    const t0 = now();\n    try { return fn.apply(this, a); }\n    finally { note(mod, label, now() - t0); }\n  };",
        "  return function (a, b) {\n    if (!ON) return b === undefined ? fn.call(this, a) : fn.apply(this, arguments);\n    const t0 = now();\n    try { return fn.apply(this, arguments); }\n    finally { note(mod, label, now() - t0); }\n  };", 1),
    (P, "    const orig = system[k].bind(system);\n    system[k] = (fn, ...rest) => orig(ON ? timed(siteOf(true) + (k === \"run\" ? \" 다음틱\" : \" 예약\"), fn) : fn, ...rest);",
        "    onlyWhenOn(system, k, (o) => (fn, ...rest) => o.call(system, timed(siteOf(true) + (k === \"run\" ? \" 다음틱\" : \" 예약\"), fn), ...rest));", 1),
    (P, "// ───────── 예약 작업 · 이벤트 감싸기 ─────────\n",
        "// 렉: 세는 덧씌우개는 측정을 켤 때만 끼우고, 끄면 원래 함수로 되돌림 (꺼져 있을 때 드는 값 0)\n"
        "const HOOKS = [];\nfunction onlyWhenOn(obj, name, wrap) { if (typeof obj?.[name] === \"function\") HOOKS.push({ obj, name, wrap, was: null, mine: null }); }\n"
        "function hooksOn(on) { for (const h of HOOKS) try { if (on) { if (h.mine) continue; h.was = h.obj[h.name]; h.obj[h.name] = h.mine = h.wrap(h.was); } else if (h.mine) { if (h.obj[h.name] === h.mine) h.obj[h.name] = h.was; h.mine = null; } } catch {} }\n"
        "// ───────── 예약 작업 · 이벤트 감싸기 ─────────\n", 1),
    (P, "  try { const o = proto?.[name]; if (typeof o !== \"function\") return; proto[name] = function (...a) { bump(label); return o.apply(this, a); }; } catch {}",
        "  onlyWhenOn(proto, name, (o) => function (...a) { bump(label); return o.apply(this, a); });", 1),
    (P, "export function perfSet(on) { if (on && !ON) perfReset(); ON = !!on; }", "export function perfSet(on) { if (on && !ON) perfReset(); ON = !!on; hooksOn(ON); }", 1),
    # What many modules ask for on their own, each a little later than the other, is asked once: who is here, what is in the bag, what is in the hand.
    (P, "let TICK_NO = 0;\n", """let TICK_NO = 0;
// ───────── 렉: 여러 모듈이 따로 묻던 것을 한 번만 물음 ─────────
//  ① 플레이어 목록: 같은 틱 안에서는 한 번 (들어오고 나가면 바로 다시)
try {
  const ga = world.getAllPlayers.bind(world); let L = null, T = -1; const drop = () => { L = null; };
  world.getAllPlayers = () => { if (!L || T !== TICK_NO) { L = ga(); T = TICK_NO; } return L.slice(); };
  for (const [root, n] of [[world.beforeEvents, "playerLeave"], [world.afterEvents, "playerLeave"], [world.afterEvents, "playerJoin"], [world.afterEvents, "playerSpawn"]]) try { root[n]?.subscribe(drop); } catch {}
} catch {}
//  ② 손에 든 것: held(p, age) = age 틱 안에 본 적 있으면 그것 (칸을 바꾸면 바로 다시 — main.js 가 매 틱 알려 줌)
const HELD = new Map();
globalThis.__rpgHeld = (p, age = 0) => {
  const h = HELD.get(p.id); if (h && TICK_NO - h.t <= age) return h.id;
  let id; try { id = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex)?.typeId; } catch { return undefined; }
  if (h) { h.t = TICK_NO; h.id = id; } else HELD.set(p.id, { t: TICK_NO, id, slot: -1 });
  return id;
};
globalThis.__rpgSlotNow = (pid, slot) => { const h = HELD.get(pid); if (h && h.slot !== slot) { h.slot = slot; h.t = -1e9; } };
//  · 플레이어가 있는 차원 (0.5초 기억): 아무도 없는 차원의 몹은 불러와져 있지 않으니 찾지 않음
let DIMS = new Set(), DIMT = -99;
globalThis.__rpgDims = () => { if (TICK_NO - DIMT >= 10) { DIMT = TICK_NO; DIMS = new Set(); for (const p of world.getAllPlayers()) try { DIMS.add(p.dimension.id.replace("minecraft:", "")); } catch {} } return DIMS; };
//  ③ 가방: 재료 주머니 · 설명줄 · 귀속 무기 · 옛 아이템 · 유물이 저마다 36칸을 훑던 것 → 한 칸씩 한 번만 읽어 이름을 적어 두고, 저마다 볼 것이 있는 칸만 봄
const BAG = new Map(), BAG_ON = [];
//     새 물건이 들어오면 빈 칸 수가 줄어듦 → 그때 0.5초 안에 한 바퀴 훑고, 평소에는 천천히 돎
globalThis.__rpgBag = {
  /** 칸마다의 아이템 이름 (한 바퀴 돌기 전에는 null → 부르는 쪽이 예전처럼 다 훑음) */
  ids: (p) => { const b = BAG.get(p.id); return b?.full ? b.ids : null; },
  /** 칸을 읽을 때 test(이름) 이면 fn(p, 아이템, 칸, 가방, 바퀴) */
  on: (test, fn) => { BAG_ON.push([test, fn]); },
};
try {
  system.runInterval(() => {
    for (const p of world.getAllPlayers()) {
      let b = BAG.get(p.id); if (!b) BAG.set(p.id, (b = { i: 0, n: 0, ids: [], full: false, off: BAG.size * 5, fast: 36, empty: -1, c: null, at: 0 }));
      const t = TICK_NO + b.off;
      if (b.fast <= 0 && t % 3 !== 0 && t % 8 !== 0) continue;
      try {
        if (!b.c || TICK_NO - b.at >= 40) { b.c = p.getComponent("minecraft:inventory").container; b.at = TICK_NO; b.size ??= b.c.size; }
        if (t % 8 === 0) { const e = b.c.emptySlotsCount; if (typeof e !== "number") b.fast = 1; else if (e !== b.empty) { b.empty = e; b.fast = b.size; } if (b.fast <= 0 && t % 3 !== 0) continue; }
        const c = b.c; for (let k = b.fast > 0 ? 4 : 1; k > 0; k--) {
          const i = b.i, it = c.getItem(i), id = it ? it.typeId : undefined; b.ids[i] = id; b.fast--;
          const h = HELD.get(p.id); if (h && h.slot === i && h.id !== id) h.t = -1e9;
          if (id !== undefined) for (const [test, fn] of BAG_ON) try { if (test(id)) fn(p, it, i, c, b.n); } catch {}
          if (++b.i >= b.size) { b.i = 0; b.n++; b.full = true; }
        }
      } catch { b.c = null; }
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe(({ playerId }) => { BAG.delete(playerId); HELD.delete(playerId); });
} catch {}
""", 1),

    # ---- the bag
    ("scripts/pouch.js", "if (system?.runInterval) system.runInterval(() => { let ps = []; try { ps = world.getPlayers(); } catch {} for (const p of ps) try { absorb(p); } catch {} }, 20);",
        "if (globalThis.__rpgBag) globalThis.__rpgBag.on((id) => SET.has(id), (p, it) => { const r = rec(p); if (r.auto && !r.hold[it.typeId]) absorb(p); });   // 렉: 재료가 있는 칸을 읽었을 때만 (0.9초에 한 바퀴)\n"
        "else if (system?.runInterval) system.runInterval(() => { let ps = []; try { ps = world.getPlayers(); } catch {} for (const p of ps) try { absorb(p); } catch {} }, 20);", 1),
    ("scripts/itemlore.js", "  if (c) for (let i = 0; i < c.size; i++) { const it = c.getItem(i); if (it && applyLore(it, lv)) try { c.setItem(i, it); } catch {} }\n",
        "  const ids = globalThis.__rpgBag?.ids?.(p);                   // 렉: 설명줄이 붙는 아이템이 든 칸만\n"
        "  if (c) for (let i = 0; i < c.size; i++) { if (ids && !(ids[i] && (ids[i].startsWith(\"rpg:\") || GEAR_RE.test(ids[i])))) continue; const it = c.getItem(i); if (it && applyLore(it, lv)) try { c.setItem(i, it); } catch {} }\n", 1),
    ("scripts/itemlore.js", "/^minecraft:(\\w+_(helmet|chestplate|leggings|boots|sword|axe)|bow|crossbow|trident|mace|shield)$/.test(id)", "GEAR_RE.test(id)", 1),
    ("scripts/itemlore.js", "let NARROW = false;\n", "let NARROW = false;\nconst GEAR_RE = /^minecraft:(\\w+_(helmet|chestplate|leggings|boots|sword|axe)|bow|crossbow|trident|mace|shield)$/;\n", 1),
    ("scripts/hidden_weapons.js", "    const it = c.getItem(i); const key = it && BY_ITEM[it.typeId]; if (!key) continue;\n    const o = ownerOf(key);",
        "    if (ids && !BY_ITEM[ids[i]]) continue;\n    const it = c.getItem(i); const key = it && BY_ITEM[it.typeId]; if (!key) continue;\n    const o = ownerOf(key);", 1),
    ("scripts/hidden_weapons.js", "function scan(p) {\n", "function scan(p) {\n  const ids = globalThis.__rpgBag?.ids?.(p);\n", 1),
    ("scripts/rex.js", "  const c = inv(p); if (!c) return; const has = new Set();\n  for (let i = 0; i < c.size; i++) {\n",
        "  const c = inv(p); if (!c) return; const has = new Set(), ids = globalThis.__rpgBag?.ids?.(p), carried = CARRY.has(p.id);\n  for (let i = 0; i < c.size; i++) {\n    if (ids && !carried && !BY_ITEM.has(ids[i])) continue;       // 렉: 지닌 적 없는 사람은 이름이 맞는 칸만\n", 1),
    ("scripts/migrate.js", "export function convertContainer(c, mk = (id, n) => new ItemStack(id, n)) {", "export function convertContainer(c, mk = (id, n) => new ItemStack(id, n), ids = null) {", 1),
    ("scripts/migrate.js", "    let it; try { it = c.getItem(i); } catch { continue; }\n", "    if (ids && !MAP[ids[i]]) continue;\n    let it; try { it = c.getItem(i); } catch { continue; }\n", 1),
    ("scripts/migrate.js", "  const r = convertContainer(c);\n", "  const r = convertContainer(c, undefined, globalThis.__rpgBag?.ids?.(p) ?? null);\n", 1),
    ("scripts/artifact.js", "    for (const p of ps) { const n = countItem(p, STAR_ITEM);",
        "    for (const p of ps) { const ids = globalThis.__rpgBag?.ids?.(p); if (ids && !ids.includes(STAR_ITEM) && !(pouchN(p, STAR_ITEM) > 0)) continue; const n = countItem(p, STAR_ITEM);", 1),

    # ---- the hand
    ("scripts/main.js", "    const current = p.selectedSlotIndex;\n", "    const current = p.selectedSlotIndex; globalThis.__rpgSlotNow?.(p.id, current);\n", 1),
    ("scripts/main.js", "system.runInterval(() => {\n  for (const p of world.getAllPlayers()) {\n    if (system.currentTick % 20 === 0)", "system.runInterval(() => {\n  if (globalThis.__bwBridge && system.currentTick % 20 !== 0) return;\n  for (const p of world.getAllPlayers()) {\n    if (system.currentTick % 20 === 0)", 1),
    ("scripts/fiends.js", "    if (heldId(p) !== \"rpg:taowu_hammer\") continue;", "    if (globalThis.__rpgHeld(p, 10) !== \"rpg:taowu_hammer\") continue;", 1),
    ("scripts/fiends.js", "    if (heldId(p) !== \"rpg:taotie_maw\") continue;", "    if (globalThis.__rpgHeld(p, 10) !== \"rpg:taotie_maw\") continue;", 1),
    ("scripts/hidden_jobs.js", "    if (!isShepherd(p)) continue;\n    let d; try { d = data(p); } catch { continue; }\n    if (d.adv3 !== \"spirit_shepherd\") continue;\n",
        "    let d; try { d = data(p); } catch { continue; }\n    if (d.adv3 !== \"spirit_shepherd\") continue;           // 렉: 아는 것(직업)부터 보고, 맞을 때만 손을 봄\n    if (!isShepherd(p)) continue;\n", 1),
    ("scripts/jujak.js", "    try { held = p.getComponent(\"minecraft:inventory\").container.getItem(p.selectedSlotIndex)?.typeId === BOW_ID; } catch {}\n    if (!held) continue;\n    if (system.currentTick -",
        "    try { held = globalThis.__rpgHeld(p, 10) === BOW_ID; } catch {}\n    if (!held) continue;\n    if (system.currentTick -", 1),

    # ---- damage numbers and health bars: kinds whose bar the client draws need not be fetched, looked at and dropped again twice a second
    ("scripts/dmgfx.js", "    if (b.client) { try { b.orig = cleanName(e.nameTag); } catch {}\n", "    if (b.client) {\n", 1),
    ("scripts/dmgfx.js", "    try { list = p.dimension.getEntities({ location: p.location, maxDistance: 12, closest: 10, ...NEAR_EXCLUDE }); } catch { continue; }",
        "    try { list = p.dimension.getEntities({ location: p.location, maxDistance: 12, closest: 10, excludeTypes: nearSkip(), excludeFamilies: NEAR_EXCLUDE.excludeFamilies }); } catch { continue; }", 1),
    ("scripts/dmgfx.js", "    for (const e of list) { if (e.id === p.id || clientBar(e) || !hpOf(e)) continue; showBar(e, 20); }",
        "    for (const e of list) { if (e.id === p.id) continue; if (clientBar(e)) { const id = e.typeId; if (!CLIENT_T.has(id)) { CLIENT_T.add(id); skipL = null; } continue; } if (!hpOf(e)) continue; showBar(e, 20); }", 1),
    ("scripts/dmgfx.js", "const NEAR_EXCLUDE = {", "const CLIENT_T = new Set(); let skipL = null, skipN = -1;      // 렉: 막대를 클라이언트가 그리는 종류는 아예 찾지 않음 (못 그리는 종류로 밝혀지면 다시 찾음)\n"
        "const nearSkip = () => { if (!skipL || skipN !== NO_CLIENT_BAR.size) { skipN = NO_CLIENT_BAR.size; skipL = [...NEAR_EXCLUDE.excludeTypes, ...[...CLIENT_T].filter((t) => !NO_CLIENT_BAR.has(t))]; } return skipL; };\nconst NEAR_EXCLUDE = {", 1),

    # ---- places: where the players are is asked once, not once for every gate, stone and other player
    ("scripts/portalwarp.js", "  const dim = world.getDimension(\"overworld\");\n  for (const P of portals()) {\n", "  const dim = world.getDimension(\"overworld\"), here = [];\n  for (const p of players) try { if (p.dimension.id === \"minecraft:overworld\") here.push([p, p.location]); } catch {}\n  for (const P of portals()) {\n", 1),
    ("scripts/portalwarp.js", "    for (const p of players) {\n      let L; try { if (p.dimension.id !== \"minecraft:overworld\") continue; L = p.location; } catch { continue; }\n", "    for (const [p, L] of here) {\n", 1),
    ("scripts/waystone.js", "    const seen = new Set();\n    for (const p of players) {\n      const gx = Math.floor(p.location.x / GRID), gz = Math.floor(p.location.z / GRID);\n",
        "    const seen = new Set(), at = players.map((q) => q.location);      // 렉: 자리는 한 번만 물음\n    for (let pi = 0; pi < players.length; pi++) {\n      const gx = Math.floor(at[pi].x / GRID), gz = Math.floor(at[pi].z / GRID);\n", 1),
    ("scripts/waystone.js", "          const d = Math.hypot(p.location.x - rec.f[0], p.location.z - rec.f[2]);\n          let md = Infinity; for (const q of players) { const e = Math.hypot(q.location.x - rec.f[0], q.location.z - rec.f[2]); if (e < md) md = e; }",
        "          let md = Infinity; for (const q of at) { const e = Math.hypot(q.x - rec.f[0], q.z - rec.f[2]); if (e < md) md = e; }", 1),
    ("scripts/waystone.js", "          for (const q of players) {\n            if (pending.has(q.id)) continue;\n            const e = Math.hypot(q.location.x - rec.f[0] - 0.5, q.location.z - rec.f[2] - 0.5);\n            if (e > 4 || Math.abs(q.location.y - rec.f[1]) >= 4) continue;",
        "          for (let qi = 0; qi < players.length; qi++) {\n            const q = players[qi], l = at[qi];\n            const e = Math.hypot(l.x - rec.f[0] - 0.5, l.z - rec.f[2] - 0.5);\n            if (e > 4 || Math.abs(l.y - rec.f[1]) >= 4 || pending.has(q.id)) continue;", 1),
    ("scripts/hub_lure.js", "const dim = () => world.getDimension(OVER);\n", "let DIM0 = null; const dim = () => (DIM0 ??= world.getDimension(OVER)), NOSPOT = new Map();\n", 1),
    ("scripts/hub_lure.js", "  const at = freeSpot(w); if (!at) return;\n", "  if (system.currentTick < (NOSPOT.get(w.id) ?? 0)) return;           // 렉: 둘레에 놓을 자리가 없던 비석은 1분 뒤에 다시\n  const at = freeSpot(w); if (at === null) NOSPOT.set(w.id, system.currentTick + 1200); if (!at) return;\n", 1),

    # ---- the view: after a scene or a talk it is handed back to the game's own (first person); Bladework, in its own pack, is told, and sets the third person the player chose again
    # (never cleared here where Bladework runs: a clear shows as a flip through first person)
    ("scripts/cinema.js", "function clearRaw(p) { try {", "function clearRaw(p) { if (globalThis.__bwBridge) { system.run(() => { try { p.runCommand(\"scriptevent bw:view 1\"); } catch {} }); return; } try {", 1),
    ("scripts/cinema.js", "release(p, null, \"clear\"); return; } return rawClear.call(this); };", "release(p, null, \"clear\"); return; } if (p) return clearRaw(p); return rawClear.call(this); };", 1),

    # ---- the way (nav.js)
    # A place's way in is looked up once a place, not at every question.
    (NAV, "export function accessFor(pos) {\n", "const ACC = new Map();\nexport function accessFor(pos) {      // 렉: 같은 자리는 한 번만 셈\n  const k = `${pos.x},${pos.y},${pos.z}`; let a = ACC.get(k); if (a === undefined) { a = accessOf(pos); if (ACC.size > 2000) ACC.clear(); ACC.set(k, a); } return a;\n}\nfunction accessOf(pos) {\n", 1),
    # Someone who strays from the way needs the way back to it, not a new search across the whole land: the old way knows what is left from each of its points. The search goes on
    # a good way past the first point it meets, so that it joins at the best one (60 random ways, tools/sim/load/nav.mjs: the same length as a full search, a sixteenth of its work).
    (NAV, "  constructor(srcs, dsts, hmul = HMUL) {\n    this.hm = hmul;\n", "  constructor(srcs, dsts, hmul = HMUL, tail = null) {\n    this.hm = hmul; this.tail = tail; this.join = -1;       // tail: 옛 길 { at: Map(점 → 차례), nodes, gc, total } — 옛 길의 한 점에 닿으면 거기서부터 남은 값을 앎\n", 1),
    (NAV, "off = g.off, to = g.to, cost = g.cost;\n    while", "off = g.off, to = g.to, cost = g.cost, X = g.X, Z = g.Z, { tx, tz, rad, hm, tail } = this;\n    while", 1),
    (NAV, "      if (dc !== undefined && gu + dc < this.best) { this.best = gu + dc; this.bestEnd = u; }\n",
        "      if (dc !== undefined && gu + dc < this.best) { this.best = gu + dc; this.bestEnd = u; this.join = -1; }\n"
        "      if (tail) { const i = tail.at.get(u); if (i !== undefined) { const c = gu + tail.total - tail.gc[i]; if (c < this.best) { this.best = c; this.bestEnd = u; this.join = i; } this.till ??= this.expanded * 3 + 600; }\n"
        "        if (this.till !== undefined && this.expanded > this.till) { this.finish(); return true; } }\n", 1),
    (NAV, "mark[v] = st; gs[v] = nv; par[v] = u; H.push(nv + this.hh(v), v);", "mark[v] = st; gs[v] = nv; par[v] = u;\n        const hx = X[v] - tx, hz = Z[v] - tz, hd = Math.sqrt(hx * hx + hz * hz) - rad; H.push(hd > 0 ? nv + hd * hm : nv, v);", 1),
    (NAV, "      p.reverse(); this.path = p; this.cost = this.best;\n",
        "      p.reverse(); const gs = this.slot.gs, gc = p.map((u) => gs[u]);\n"
        "      if (this.join >= 0) { const T = this.tail, g0 = gc[gc.length - 1] - T.gc[this.join]; for (let i = this.join + 1; i < T.nodes.length; i++) { p.push(T.nodes[i]); gc.push(g0 + T.gc[i]); } }\n"
        "      this.path = p; this.gc = gc; this.cost = this.best;\n", 1),
    (NAV, "  s.search = new Search(srcs, endCands(goal.pos));\n",
        "  const old = s.route && s.routeKey === keyOf(goal.pos) && s.route.gc && s.route.nodes.length ? s.route : null;\n"
        "  s.search = new Search(srcs, endCands(goal.pos), HMUL, old && { at: new Map(old.nodes.map((n, i) => [n, i])), nodes: old.nodes, gc: old.gc, total: old.total });\n", 1),
    (NAV, "s.route = buildRoute(sr.path, s.searchFrom, goal.pos); s.routeKey", "s.route = buildRoute(sr.path, s.searchFrom, goal.pos); s.route.gc = sr.gc; s.route.total = sr.cost; s.routeKey", 1),

    # ---- the small map: pins
    (PIN, "        const player = players[i];\n        try {\n            if (!player.isValid) continue;\n            const wants = options(player);\n",
        "        const player = players[i];\n        if ((tick + i * 7) % 80 !== 0 && (tick + i * 3) % 10 !== 0 && tick % 20 !== 0) continue;      // 렉: 이번 틱에 할 일이 있을 때만\n        try {\n            if (!player.isValid) continue;\n            const wants = options(player);\n", 1),

    # ---- the small map: reading the land
    # The game's top block is water where there is water: once that has been seen, nothing liquid can stand above a top block that is not, and it need not be asked for each column.
    (MM, "function scanSurfaceColumn(dimension, layer, chunk, x, z) {\n", "let topLiquid = false;      // 렉: getTopmostBlock 이 물을 돌려주는 판인가 (물을 한 번 보면 앎) → 그 뒤로는 '위에 물이 있나' 를 기둥마다 묻지 않음\nfunction scanSurfaceColumn(dimension, layer, chunk, x, z) {\n", 1),
    (MM, "    if (isWaterId(id)) {\n        chunk.water[i] = 1;\n        if (level >= 1) {\n            chunk.h[i] = y;", "    if (isWaterId(id)) {\n        topLiquid = true;\n        chunk.water[i] = 1;\n        if (level >= 1) {\n            chunk.h[i] = y;", 1),
    (MM, "    const above = block.above();\n    if (above) {\n        const aboveId", "    const above = topLiquid ? null : block.above();\n    if (above) {\n        const aboveId", 1),
    (MM, "Math.min(layer.cave ? 3 : MAX_SCAN_RADIUS, wanted)", "Math.min(layer.cave ? (size > 90 || cfg.zoom < 1 ? 4 : 3) : MAX_SCAN_RADIUS, wanted)", 1),      # (a big map in a cave: its corners too, which used to stay empty or not by chance)
    (MM, "        if (square & 1) { colN += 2; yield; }", "        if (square & 1) { colN += 1; yield; }       // (거친 첫 그림은 예전 속도로)", 1),
    (MM, "    fullGap = players.length > 4 ? 10 : FULL_MIN_GAP;\n", "    fullGap = players.length > 4 ? 10 : FULL_MIN_GAP;\n    let moving = false; for (const st of states.values()) if (Math.hypot(st.speedX ?? 0, st.speedZ ?? 0) > 0.05) moving = true;\n    COLS_PER_TICK = moving ? Math.min(64, 24 + 10 * players.length) : 64;        // (뛰는 한 사람이 새로 보는 땅은 한 틱에 약 30기둥 · 막 도착해 서 있으면 예전 속도로 마저 그림)\n", 1),
    # Land kept from an earlier visit is already drawn in full; it was read again from end to end. It is looked over quietly, a chunk near a player now and then, and at once where a block changes.
    (MM, "            if (!full && offset.d2 <= fine) full = { layer, cx: tx, cz: tz };\n", "            if (chunk.restored && !chunk.redo) { if (!rest && offset.d2 <= 4) rest = { layer, cx: tx, cz: tz }; continue; }\n            if (!full && offset.d2 <= fine) full = { layer, cx: tx, cz: tz };\n", 1),
    (MM, "    let full = null;\n    let oldestStamp", "    let full = null, rest = null;\n    let oldestStamp", 1),
    (MM, "    return full ?? oldest;\n", "    if (!full && !oldest && rest && tick >= nextRest) { nextRest = tick + 200; return rest; }      // 렉: 저장해 둔 땅은 이미 다 그려져 있음 → 10초에 한 청크씩 조용히 확인\n    return full ?? oldest;\n", 1),
    (MM, "function pickChunk(state) {\n", "let nextRest = 0;\nfunction pickChunk(state) {\n", 1),
    (MM, "            if (!chunk || !chunk.scanned) continue;\n            try {\n", "            if (chunk?.restored) chunk.redo = true;                    // 저장해 둔 땅에서 블록이 바뀜 → 바로 다시 읽음\n            if (!chunk || !chunk.scanned) continue;\n            try {\n", 1),
    (MM, "        chunk.restored = false;\n        chunk.codes = [null, null, null];\n", "        chunk.restored = false; chunk.redo = false;\n        chunk.fresh = true;                 // (새로 칠할 때까지 옛 그림을 둠 — 잠깐 비어 보이지 않게)\n", 1),
    (MM, "    if (chunk.restored) return false;\n    let changed = false;\n", "    if (chunk.restored) return false;\n    if (chunk.fresh) { chunk.fresh = false; chunk.codes = [null, null, null]; }\n    let changed = false;\n", 1),
    (MM, "                if (code[i] !== next) {\n                    code[i] = next;\n                    changed = true;\n                }\n            }\n        }\n    }\n    return changed;\n",
        "                if (code[i] !== next) {\n                    code[i] = next;\n                    changed = true;\n                }\n            }\n        }\n    }\n    if (changed) chunk.ver = ++landVer;\n    return changed;\n", 1),
    (MM, "let mapVersion = 0;\n", "let mapVersion = 0;\nlet landVer = 0;            // 렉: 청크마다 '마지막으로 바뀐 차례' (chunk.ver) → 지도는 바뀐 청크만 다시 칠함\n", 1),
    (MM, "            chunk.restored = true;\n            added = true;\n", "            chunk.restored = true;\n            chunk.ver = ++landVer;\n            added = true;\n", 1),

    # ---- the small map: drawing it
    # A step moves the whole picture one cell: what is already drawn is slid over, and only the new edge and the chunks that changed are drawn.
    (MM, "function renderMap(state, originX, originZ, yawDegrees) {\n", """// 렉: 지형 칸을 매번 4천 칸 모두 다시 셈하던 것 → 한 칸 걸으면 그림을 한 칸 밀고 새 가장자리와 바뀐 청크만 칠함 (결과는 같음)
function slideTerrain(state, layer, size, zoom, step, originX, originZ, variant, tKey) {
    const total = size * size, half = (size - 1) / 2;
    let g = state.terrainGrid, whole = false, dc = 0, dr = 0;
    if (!g || g.length !== total) { g = state.terrainGrid = new Uint16Array(total); whole = true; }
    if (state.terrainKey !== tKey) whole = true;
    else {
        dc = Math.round((originX - state.terrainX) * zoom);
        dr = Math.round((originZ - state.terrainZ) * zoom);
        if (dc === 0 && dr === 0 && state.terrainVer === landVer) return g;
        if (Math.abs(dc) >= size || Math.abs(dr) >= size) whole = true;
    }
    const seen = state.terrainVer;
    state.terrainKey = tKey; state.terrainX = originX; state.terrainZ = originZ; state.terrainVer = landVer;
    const runs = (origin) => {                         // 칸이 어느 청크에 드는지: [청크, 첫 칸, 끝 칸] 과 청크 안 자리
        const list = [], at = new Uint8Array(size), first = origin - half * step + 1e-6;
        let last = null;
        for (let c = 0; c < size; c++) {
            const b = Math.floor(first + c * step), k = b >> 4;
            at[c] = b & 15;
            if (!last || last[0] !== k) list.push(last = [k, c, c + 1]); else last[2] = c + 1;
        }
        return { list, at };
    };
    const cols = runs(originX), rows = runs(originZ), inX = cols.at, inZ = rows.at;
    const paint = (chunk, r0, r1, c0, c1) => {
        const codes = chunk ? chunk.codes[variant] : null;
        for (let r = r0; r < r1; r++) {
            const o = r * size;
            if (!codes) { g.fill(VOID_CODE, o + c0, o + c1); continue; }
            const line = inZ[r] << 4;
            for (let c = c0; c < c1; c++) g[o + c] = codes[line | inX[c]] || VOID_CODE;
        }
    };
    let newC0 = 0, newC1 = 0, newR0 = 0, newR1 = 0;     // 새로 드러난 세로 줄 · 가로 줄
    if (!whole) {
        const off = dr * size + dc;
        if (off > 0) g.copyWithin(0, off, total); else if (off < 0) g.copyWithin(-off, 0, total + off);
        if (dc > 0) { newC0 = size - dc; newC1 = size; } else if (dc < 0) newC1 = -dc;
        if (dr > 0) { newR0 = size - dr; newR1 = size; } else if (dr < 0) newR1 = -dr;
    }
    for (const [cz, r0, r1] of rows.list) for (const [cx, c0, c1] of cols.list) {
        const inC = newC1 > newC0 && c0 < newC1 && c1 > newC0, inR = newR1 > newR0 && r0 < newR1 && r1 > newR0;
        const chunk = layer.chunks.get(chunkKey(cx, cz));
        if (whole || (chunk && chunk.ver > seen)) { paint(chunk, r0, r1, c0, c1); continue; }
        if (inC) paint(chunk, r0, r1, Math.max(c0, newC0), Math.min(c1, newC1));
        if (inR) paint(chunk, Math.max(r0, newR0), Math.min(r1, newR1), c0, c1);
    }
    return g;
}

// 둥근 지도: 가려지는 칸은 줄마다 양 끝뿐 → 줄마다 [보이는 첫 칸, 끝 칸] 만 기억하고 빈 글자는 한 번에 붙임
const roundSpans = new Map();
function spansOf(detail, size) {
    let s = roundSpans.get(detail);
    if (s) return s;
    const mask = roundMask(detail, size), blank = String.fromCharCode(HEAD_SPACER);
    s = [];
    for (let r = 0; r < size; r++) {
        let a = 0, b = size;
        while (a < size && mask[r * size + a]) a++;
        while (b > a && mask[r * size + b - 1]) b--;
        s.push([a, b, blank.repeat(a), blank.repeat(size - b)]);
    }
    roundSpans.set(detail, s);
    return s;
}

function renderMap(state, originX, originZ, yawDegrees) {
""", 1),
    (MM, "    if (reuse) grid.set(state.terrainGrid);\n    else for (let r = 0; r < size; r++) {\n",
        "    const plain = !cfg.rotate && !overlay;\n"
        "    if (plain) grid.set(slideTerrain(state, layer, size, zoom, step, originX, originZ, variant, `${layer.id}|${zoom}|${cfg.detail}|${variant}`));\n"
        "    else if (reuse) grid.set(state.terrainGrid);\n    else for (let r = 0; r < size; r++) {\n", 1),
    (MM, "    if (!reuse) { if (!state.terrainGrid", "    if (!plain && !reuse) { if (!state.terrainGrid", 1),
    (MM, "    if (cfg.round) {\n        const mask = roundMask(cfg.detail, size);\n        for (let i = 0; i < mask.length; i++) {\n            if (mask[i]) grid[i] = HEAD_SPACER;\n        }\n    }\n\n    const rows = new Array(size);\n",
        "    const rows = new Array(size);\n    if (cfg.round) {\n        const spans = spansOf(cfg.detail, size);\n        for (let r = 0; r < size; r++) {\n            const [a, b, left, right] = spans[r];\n"
        "            rows[r] = b > a ? left + String.fromCharCode.apply(null, grid.subarray(r * size + a, r * size + b)) + right : left + right;\n        }\n        return rows.join(\"\\n\");\n    }\n", 1),
    # What is drawn every few ticks was also worked out in the ticks between.
    (MM, "    const state = getState(player);\n    const cfg = state.cfg;\n    if (cfg.cave === \"auto\") updateRoof(state, player);\n",
        "    const state = getState(player);\n    const cfg = state.cfg;\n"
        "    if (state.layer && !state.world && tick - state.lastRender < Math.max(MIN_RENDER_TICKS, Math.round(20 / cfg.fps), players.length > 4 ? 4 : players.length > 2 ? 3 : 0)) return;   // 렉: 그릴 차례가 아니면 아무것도 묻지 않음\n"
        "    if (cfg.cave === \"auto\") updateRoof(state, player);\n", 1),
    (MM, "    if (tick % 5 !== 0) return;\n    let roofed = false;\n", "    const since = tick - (state.roofAt ?? tick - 5);\n    if (since < 5 && state.roofAt !== undefined) return;\n    const bx = Math.floor(state.x ?? 0), bz = Math.floor(state.z ?? 0);\n    if (state.roofX === bx && state.roofZ === bz && state.roofTicks === 0 && since < 20) return;      // 렉: 제자리면 1초에 한 번\n    state.roofX = bx; state.roofZ = bz;\n    state.roofAt = tick;\n    let roofed = false;\n", 1),
    (MM, "    state.roofTicks += 5;\n", "    state.roofTicks += since;\n", 1),
    (MM, "    if (state.x !== undefined) {\n        const stepX = location.x - state.x;\n        const stepZ = location.z - state.z;\n        if (Math.abs(stepX) > 8 || Math.abs(stepZ) > 8) {\n",
        "    if (state.x !== undefined) {\n        const gone = Math.max(1, tick - (state.movedAt ?? tick - 1));\n        const stepX = (location.x - state.x) / gone;\n        const stepZ = (location.z - state.z) / gone;\n        const keep = gone === 1 ? 0.85 : Math.pow(0.85, gone);\n        if (Math.abs(stepX) > 8 || Math.abs(stepZ) > 8) {\n", 1),
    (MM, "            state.speedX = (state.speedX ?? 0) * 0.85 + stepX * 0.15;\n            state.speedZ = (state.speedZ ?? 0) * 0.85 + stepZ * 0.15;\n        }\n    }\n",
        "            state.speedX = (state.speedX ?? 0) * keep + stepX * (1 - keep);\n            state.speedZ = (state.speedZ ?? 0) * keep + stepZ * (1 - keep);\n        }\n    }\n    state.movedAt = tick;\n", 1),
    (MM, "    let dotKey = \"\";\n    const dots = state.dots;\n    for (let i = 0; i < dots.length; i += 3) {\n        dotKey += `${Math.round(dots[i] * zoom)},${Math.round(dots[i + 1] * zoom)},${dots[i + 2]};`;\n    }\n",
        "    const dots = state.dots;\n    if (state.dotFrom !== dots || state.dotZoom !== zoom) {            // 렉: 점들이 바뀌었을 때만 다시 적음\n        let k = \"\";\n        for (let i = 0; i < dots.length; i += 3) k += `${Math.round(dots[i] * zoom)},${Math.round(dots[i + 1] * zoom)},${dots[i + 2]};`;\n"
        "        state.dotFrom = dots; state.dotZoom = zoom; state.dotKey = k;\n    }\n    const dotKey = state.dotKey;\n", 1),
    (MM, "function clockText() {\n    const time = world.getTimeOfDay();\n", "let clockAt = -99, clockWas = \"\";\nfunction clockText() {\n    if (tick - clockAt < 8) return clockWas;            // 렉: 시계의 1분은 16틱\n    clockAt = tick;\n    const time = world.getTimeOfDay();\n", 1),
    (MM, "    return `${String(hours).padStart(2, \"0\")}:${String(minutes).padStart(2, \"0\")}`;\n", "    return clockWas = `${String(hours).padStart(2, \"0\")}:${String(minutes).padStart(2, \"0\")}`;\n", 1),
    # ---- the hand, the health, the neighbours: asked once
    ("scripts/fiends.js", "const heldId = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId; } catch { return undefined; } };",
        "const heldId = (p) => globalThis.__rpgHeld(p);", 1),
    ("scripts/heukryong.js", "const heldId = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId; } catch { return undefined; } };",
        "const heldId = (p) => globalThis.__rpgHeld(p);", 1),
    ("scripts/hidden_jobs.js", "const heldId = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId; } catch { return undefined; } };",
        "const heldId = (p) => globalThis.__rpgHeld(p);", 1),
    ("scripts/warrior.js", "const heldId = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId; } catch { return undefined; } };",
        "const heldId = (p) => globalThis.__rpgHeld(p);", 1),
    ("scripts/hud.js", "const heldBow = (p) => { try { return p.getComponent(\"minecraft:inventory\").container.getItem(p.selectedSlotIndex)?.typeId === BOW_ID; } catch { return false; } };",
        "const heldBow = (p) => globalThis.__rpgHeld(p) === BOW_ID;", 1),
    ("scripts/hyeonmu.js", "export const heldShield = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId === SHIELD_ID; } catch { return false; } };",
        "export const heldShield = (p) => globalThis.__rpgHeld(p) === SHIELD_ID;", 1),
    ("scripts/reaper.js", "export const heldScythe = (p) => { try { return p.getComponent(\"minecraft:inventory\")?.container?.getItem(p.selectedSlotIndex)?.typeId === \"rpg:jt_soul_reaper\"; } catch { return false; } };",
        "export const heldScythe = (p) => globalThis.__rpgHeld(p) === \"rpg:jt_soul_reaper\";", 1),
    ("scripts/skills.js", "export const heldPath = (p) => J.pathOfTool(heldStack(p)?.typeId);",
        "export const heldPath = (p) => J.pathOfTool(globalThis.__rpgHeld(p));", 1),
    ("scripts/skills.js", "export const heldWeaponSkills = (p) => WEAPON_SKILLS[heldStack(p)?.typeId] ?? null;",
        "export const heldWeaponSkills = (p) => WEAPON_SKILLS[globalThis.__rpgHeld(p)] ?? null;", 1),
    ("scripts/skills.js", "  return heldStack(p)?.typeId === J.toolId(s.path);",
        "  return globalThis.__rpgHeld(p) === J.toolId(s.path);", 1),
    ("scripts/hud.js", "export function hpValue(p) {\n",
        "const HPN = new Map();\n/** 렉: 체력은 한 틱에 한 번만 물음 (숫자 · 막대가 같이 씀) */\nfunction hpNow(p) { const t = system.currentTick; let r = HPN.get(p.id); if (r && r.t === t) return r; const c = p.getComponent(\"minecraft:health\"); r = { t, cur: c?.currentValue, max: c?.effectiveMax }; HPN.set(p.id, r); return r; }\nexport function hpValue(p) {\n", 1),
    ("scripts/hud.js", "  const c = p.getComponent(\"minecraft:health\");\n  const hp = Math.max(0, Math.ceil(c?.currentValue ?? 0)), max = Math.round(c?.effectiveMax ?? 20);",
        "  const c = hpNow(p);\n  const hp = Math.max(0, Math.ceil(c.cur ?? 0)), max = Math.round(c.max ?? 20);", 1),
    ("scripts/hud.js", "  const hpc = p.getComponent(\"minecraft:health\");\n  const hp = Math.max(0, hpc?.currentValue ?? 0), hpMax = Math.max(1, hpc?.effectiveMax ?? 20);",
        "  const hpc = hpNow(p);\n  const hp = Math.max(0, hpc.cur ?? 0), hpMax = Math.max(1, hpc.max ?? 20);", 1),
    ("scripts/dmgfx.js", "  for (const d of [\"overworld\", \"nether\", \"the_end\"]) {\n    let list",
        "  for (const d of globalThis.__rpgDims()) {\n    let list", 1),
    ("scripts/jujak.js", "  for (const dn of [\"overworld\", \"nether\", \"the_end\"]) {\n    try { for (const e of world.getDimension(dn).getEntities({ type: \"rpg:jj_decoy\" }))",
        "  for (const dn of globalThis.__rpgDims()) {\n    try { for (const e of world.getDimension(dn).getEntities({ type: \"rpg:jj_decoy\" }))", 1),
    ("scripts/bosses.js", "  for (const dimName of [\"overworld\", \"nether\", \"the_end\"]) {\n    let dim; try { dim = world.getDimension(dimName); } catch { continue; }\n    let all;",
        "  for (const dimName of bossIdle === 0 && bossWas ? [\"overworld\", \"nether\", \"the_end\"] : globalThis.__rpgDims()) {      // (보스가 있는 동안은 예전처럼 모두)\n    let dim; try { dim = world.getDimension(dimName); } catch { continue; }\n    let all;", 1),
    ("scripts/bosses.js", "let bossIdle = 0;\n",
        "let bossIdle = 0, bossWas = false;\n", 1),
    ("scripts/prism_boss.js", "const active = new Map();\n", "const active = new Map();\nlet prismIdle = 0;\n", 1),
    ("scripts/prism_boss.js", "  const tick = system.currentTick;\n  for (const dimName of [\"overworld\", \"nether\", \"the_end\"]) {\n",
        "  const tick = system.currentTick;\n  if (!active.size && prismIdle-- > 0) return;            // 렉: 프리즘 드래곤이 없으면 1초에 한 번만 찾음 (나타나면 바로)\n  prismIdle = 1;\n  for (const dimName of active.size ? [\"overworld\", \"nether\", \"the_end\"] : globalThis.__rpgDims()) {\n", 1),
    ("scripts/npc.js", "    let list = []; try { list = p.dimension.getEntities({ type: \"rpg:npc\", location: p.location, maxDistance: 16 }); } catch {}\n",
        "    // 렉: 가까운 NPC 는 4칸 넘게 움직였거나 3초가 지났을 때만 다시 찾음 (4칸 넓게 찾아 두니 16칸 안은 빠지지 않음)\n    let list = []; try {\n      const L = p.location, d = p.dimension.id, o = NPCS.get(p.id);\n      if (o && o.d === d && system.currentTick - o.t < 60 && Math.abs(L.x - o.x) < 2.3 && Math.abs(L.y - o.y) < 2.3 && Math.abs(L.z - o.z) < 2.3) list = o.list.filter((e) => e.isValid);\n      else { list = p.dimension.getEntities({ type: \"rpg:npc\", location: L, maxDistance: 20 }); NPCS.set(p.id, { d, t: system.currentTick, x: L.x, y: L.y, z: L.z, list }); if (NPCS.size > 60) NPCS.clear(); }\n    } catch {}\n", 1),
    ("scripts/npc.js", "const AP = new Map();   // npc id",
        "const NPCS = new Map();\nconst AP = new Map();   // npc id", 1),
    (MM, "    const hostileIds = new Set();\n    for (const entity of dimension.getEntities({ location, maxDistance: radius, families: [\"monster\"] })) {\n        hostileIds.add(entity.id);\n    }\n    for (const entity of dimension.getEntities({ location, maxDistance: radius, excludeTypes: RADAR_EXCLUDED_TYPES, excludeFamilies: [\"rpg_helper\"] })) {\n        const typeId = entity.typeId;\n",
        "    // 렉: 적인지는 처음 보는 몹이 있을 때만 엔진에 물음 (10초 기억)\n    const around = dimension.getEntities({ location, maxDistance: radius, excludeTypes: RADAR_EXCLUDED_TYPES, excludeFamilies: [\"rpg_helper\"] });\n    if (tick - foesAt >= 200) { foesAt = tick; foeOf.clear(); }\n    const idsNow = around.map(entity => entity.id);\n    if (idsNow.some(id => !foeOf.has(id))) {\n        const foes = new Set(dimension.getEntities({ location, maxDistance: radius, families: [\"monster\"] }).map(entity => entity.id));\n        for (const entity of around) if (!foeOf.has(entity.id)) foeOf.set(entity.id, { hostile: foes.has(entity.id), typeId: entity.typeId });\n    }\n    for (let n = 0; n < around.length; n++) {\n        const entity = around[n], known = foeOf.get(idsNow[n]);\n        const typeId = known.typeId;\n", 1),
    (MM, "        const hostile = hostileIds.has(entity.id);\n",
        "        const hostile = known.hostile;\n", 1),
    (MM, "function indexMobs(state, player, radius) {\n",
        "const foeOf = new Map();\nlet foesAt = 0;\nfunction indexMobs(state, player, radius) {\n", 1),
    (NAV, "const groundCache = new Map();\n",
        "const groundCache = new Map();\n// 렉: '이 칸을 지나갈 수 있나' 를 칸마다 기억 (길 확인이 같은 칸을 거듭 읽던 것) — 블록을 놓거나 캐면 그 둘레는 잊음\nconst passAtC = new Map();\nconst passKey = (x, y, z) => ((x + 0x100000) * 0x200000 + (z + 0x100000)) * 512 + (y + 128);\nfunction passAt(dim, x, y, z) {\n  const k = passKey(x, y, z), c = passAtC.get(k); if (c !== undefined) return c;\n  const b = dim.getBlock({ x, y, z }); if (!b) return true;\n  const v = passable(b.typeId); if (passAtC.size > 30000) passAtC.clear(); passAtC.set(k, v); return v;\n}\nfor (const n of [\"playerPlaceBlock\", \"playerBreakBlock\", \"explosion\"]) try { world.afterEvents[n]?.subscribe(() => { passAtC.clear(); groundCache.clear(); }); } catch {}\nsystem.runInterval(() => { passAtC.clear(); }, 2400);\n", 1),
    (NAV, "const at = (yy) => { const b = dim.getBlock({ x: bx, y: yy, z: bz }); return b ? passable(b.typeId) : true; };",
        "const at = (yy) => passAt(dim, bx, yy, bz);", 1),
    (NAV, "      const head = dim.getBlock({ x: Math.floor(x), y: Math.floor(ny) + 1, z: Math.floor(z) });\n      if (head && !passable(head.typeId)) return false;\n",
        "      if (!passAt(dim, Math.floor(x), Math.floor(ny) + 1, Math.floor(z))) return false;\n", 1),
    # ---- painting the land: only what a new chunk can change
    (MM, "function shadeChunk(layer, chunk) {\n    if (chunk.restored) return false;\n",
        "/** x1 · z1: 서쪽 x1 줄 · 북쪽 z1 줄만 (옆 청크의 높이가 닿는 곳은 거기뿐) */\nfunction shadeChunk(layer, chunk, x1 = 16, z1 = 16) {\n    if (chunk.restored) return false;\n", 1),
    (MM, "        for (let z = 0; z < 16; z++) {\n            for (let x = 0; x < 16; x++) {\n                const i = (z << 4) | x;\n                let col = rgb[i];",
        "        for (let z = 0; z < z1; z++) {\n            for (let x = 0; x < x1; x++) {\n                const i = (z << 4) | x;\n                let col = rgb[i];", 1),
    (MM, "    if (changed) chunk.ver = ++landVer;\n    return changed;\n",
        "    if (x1 === 16 && z1 === 16) chunk.baked = activeVariants;\n    if (changed) chunk.ver = ++landVer;\n    return changed;\n", 1),
    (MM, "    for (const chunk of list) refreshHeights(chunk);\n    let changed = false;\n    for (const chunk of list) { colN += 8; yield; if (shadeChunk(layer, chunk)) changed = true; }\n",
        "    // 렉: 한 청크를 읽을 때마다 둘레 9청크를 통째로 칠하던 것 → 그늘은 북쪽 · 서쪽 이웃의 높이로만 달라지므로 동쪽 이웃의 첫 세로줄 · 남쪽 이웃의 첫 가로줄만\n    const whole = leafOut; leafOut = false;                                                  // (나뭇잎이 이웃 청크로 넘어갔으면 예전처럼 모두)\n    for (const chunk of list) if (whole || (chunk.cx === cx && chunk.cz === cz) || chunk.baked !== activeVariants) refreshHeights(chunk);\n    let changed = false;\n    for (const chunk of list) {\n        const dx = chunk.cx - cx, dz = chunk.cz - cz;\n        if (whole || (dx === 0 && dz === 0) || chunk.baked !== activeVariants || chunk.fresh) { colN += 8; yield; if (shadeChunk(layer, chunk)) changed = true; }\n        else if (dx === 1 && dz === 0) { if (shadeChunk(layer, chunk, 1, 16)) changed = true; }\n        else if (dx === 0 && dz === 1) { if (shadeChunk(layer, chunk, 16, 1)) changed = true; }\n    }\n", 1),
    (MM, "function setLeaf(layer, x, y, z, rgb) {\n",
        "let leafOut = false, scanCx = 0, scanCz = 0;\nfunction setLeaf(layer, x, y, z, rgb) {\n    if (x >> 4 !== scanCx || z >> 4 !== scanCz) leafOut = true;\n", 1),
    (MM, "function scanColumn(dimension, layer, chunk, x, z) {\n",
        "function scanColumn(dimension, layer, chunk, x, z) {\n    scanCx = chunk.cx; scanCz = chunk.cz;\n", 1),
]
