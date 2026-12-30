"""The small map on the screen, drawn from the great map's own tiles (tools/maptiles.py) wherever the world is painted.
Before: the ground round every player was read block by block, kept, and sent as a page of coloured letters (12 KB, up to three times a second). Now the pictures lie in the resource pack; a title of 1-2 KB says which four tiles, and how far they are pushed.
In caves, in other dimensions, turned round with the player or drawn nearer than one block a dot, the old way still stands.
  PAINT: patches for the scripts (build_arcania.py);  screen(rp): the pictures' places on the screen (lineage_ui.py)"""
import json, os, re
MM = "scripts/minimap/main.js"
CW, CH = 1.15, 1.0785                                      # one block of the map on the screen (as wide as the letters that stand for dots and ways)
ROOM, FAR, TP = 700, 224, 192                              # the sheet that is pushed; a push of 0 leaves the tiles this many blocks left of the middle; blocks (dots) to a tile
HEAD, FIELDS = 1077, 46                                    # the title: its head as before, then: the four tiles' names (7 each), tenths of a block right and down (1 each), whole blocks right (A-H) and down (I-P), each power of two a letter or "-"; then heads, pins, dots, the way
PAINT = [
    (MM, "    const state = getState(player);\n    const cfg = state.cfg;\n    if (state.layer && !state.world", "    if (globalThis.__rpgCovered?.(player.id)) return;      // (a window lies over it: nothing of it is seen, and each time it was drawn the window waited)\n    const state = getState(player);\n    const cfg = state.cfg;\n    if (state.layer && !state.world", 1),
    (MM, 'import { HEAD_GLYPHS,', 'import { TILES as PAINTED, BARE as PAINTED_BARE } from "../worldmap_data.js";\nimport { HEAD_GLYPHS,', 1),
    (MM, "function slideDigit(part) {", """// ───────── 그림 지도 (tools/minimap_paint.py) ─────────
const PAINT_O = -3840, two = (n) => (n < 10 ? `0${n}` : `${n}`);
const paintsOver = (state, layer) => !state.world && layer === surfaceLayers[0] && !state.cfg.rotate && state.cfg.zoom <= 1 && PANEL_THEMES[state.cfg.themes[state.cfg.themed && state.underwater ? 3 : 0]] === "w";
function paintTile(lv, x, z) { const k = `${two(x)}_${two(z)}`; return x < 0 || z < 0 || !PAINTED[lv].has(k) ? "9_00_00" : `${PAINTED_BARE[lv].has(k) ? 6 + lv : lv}_${k}`; }
/** which tiles, and how far they are pushed: tenths by a figure, whole blocks by letters that are there or not */
function paintFields(zoom, originX, originZ, slideX, slideY) {
    const lv = zoom < 1 ? 1 : 2, B = 192 / zoom, left = originX - 32 / zoom, top = originZ - 32 / zoom;
    const tx = Math.floor((left - PAINT_O) / B), tz = Math.floor((top - PAINT_O) / B);
    const px = Math.round((PAINT_O + tx * B - left) * zoom * 10) + 1920 + slideX, pz = Math.round((PAINT_O + tz * B - top) * zoom * 10) + 1920 + slideY;
    let s = `${paintTile(lv, tx, tz)}${paintTile(lv, tx + 1, tz)}${paintTile(lv, tx, tz + 1)}${paintTile(lv, tx + 1, tz + 1)}${px % 10}${pz % 10}`;
    for (const [v, w] of [[Math.floor(px / 10), "ABCDEFGH"], [Math.floor(pz / 10), "IJKLMNOP"]]) for (let k = 0; k < 8; k++) s += v >> k & 1 ? w[k] : "-";
    return s;
}
/** dots and the way, put where the heads and pins leave room (one letter a block) */
function paintOver(state, rows, size, originX, originZ) {
    const zoom = state.cfg.zoom, half = (size - 1) / 2, grid = getGrid(size), cells = [], dots = state.dots; grid.fill(0);
    const path = state.navPath, goal = state.goal;
    if (!drawNavPath(grid, size, size, path, (x, z) => [half + (x - originX) * zoom, half + (z - originZ) * zoom], 3, true) && goal && goal.d === state.goalDim)
        drawRoute(grid, size, size, half - 0.5, half - 0.5, half + (goal.x + 0.5 - originX) * zoom, half + (goal.z + 0.5 - originZ) * zoom, routeCode(goal), 3, true);
    for (let i = 0; i < dots.length; i += 3) {
        const col = Math.round(half + (dots[i] - originX) * zoom), row = Math.round(half + (dots[i + 1] - originZ) * zoom);
        for (let dr = 0; dr < 2; dr++) for (let dc = 0; dc < 2; dc++) if (row + dr >= 0 && row + dr < size && col + dc >= 0 && col + dc < size) grid[(row + dr) * size + col + dc] = dots[i + 2];
    }
    const mask = state.cfg.round ? roundMask(state.cfg.detail, size) : null;
    for (let r = 0; r < size; r++) {
        let line = rows.get(r); const had = line ? line.slice() : null;
        for (let c = 0; c < size; c++) {
            const code = grid[r * size + c]; if (!code || (mask && mask[r * size + c])) continue;
            if (had && had.some((o) => c < o.col + o.width && o.col < c + 1)) continue;
            if (!line) rows.set(r, line = []); line.push({ col: c, width: 1, text: String.fromCharCode(code) });
        }
    }
}

function slideDigit(part) {""", 1),
    # the ground is read no more where it is painted
    (MM, "    const layer = state.layer;\n    if (!layer) return null;\n", "    const layer = state.layer;\n    if (!layer || state.painted) return null;\n", 1),
    (MM, "    if (!layer || speed < AHEAD_MIN_SPEED) return null;", "    if (!layer || state.painted || speed < AHEAD_MIN_SPEED) return null;", 1),
    (MM, "            if (!layer || layer.cave || layer.dim === undefined) continue;\n            const reach", "            if (!layer || state.painted || layer.cave || layer.dim === undefined) continue;\n            const reach", 1),
    # a roof is a cave only if there is a good deal of ground over it: a house or a castle's hall is not
    (MM, "        roofed = !!top && top.y > location.y + 2;", "        roofed = !!top && top.y > location.y + (player.dimension.id === \"minecraft:overworld\" ? 14 : 2);", 1),
    (MM, "    layer.lastUsed = tick;\n\n    const location", "    layer.lastUsed = tick;\n    const painted = paintsOver(state, layer);\n    if (painted !== state.painted) { state.painted = painted; state.renderSig = \"\"; state.lastPaint = \"\"; state.lastKey = null; state.lastFull = -100; nextScanTick = 0; }\n    if (painted && cfg.detail !== 2) { state.cfg = { ...cfg, detail: 2 }; try { return updateHere(player, players, state, layer); } finally { state.cfg = cfg; } }\n    return updateHere(player, players, state, layer);\n}\nfunction updateHere(player, players, state, layer) {\n    const cfg = state.cfg;\n    const location", 1),
    (MM, "Math.max(MIN_RENDER_TICKS, Math.round(20 / cfg.fps)", "Math.max(state.painted ? 3 : MIN_RENDER_TICKS, Math.round(20 / cfg.fps)", 2),
    (MM, "        if (dueE && (", "        if (!state.painted && dueE && (", 1),
    (MM, "    if (heads.length === 0 && pins.length === 0) return blankFaceText(size);", "    if (!state.painted && heads.length === 0 && pins.length === 0) return blankFaceText(size);", 1),
    (MM, "    if (edgeMarks.length > 0) state.edge = edgeText(edgeMarks, round);\n", "    if (edgeMarks.length > 0) state.edge = edgeText(edgeMarks, round);\n    if (state.painted) paintOver(state, rows, size, originX, originZ);\n", 1),
    (MM, "        lines[r] = text + SPACER_CHAR.repeat(size - at);\n", "        lines[r] = state.painted && r && r < size - 1 ? text : text + SPACER_CHAR.repeat(size - at);\n", 1),
    (MM, "${direction}${DETAIL_LETTER[cfg.detail]}", "${direction}${state.painted ? \"p\" : DETAIL_LETTER[cfg.detail]}", 1),
    (MM, "    const key = `${layer.id}|${cellKey}|${viewYaw}|${zoom}|${cfg.detail}|${cfg.graphics}|${cfg.chunks}|${shape}|", """    if (state.painted) {
        const text = LIGHT_KEY + header.slice(MAP_KEY.length) + paintFields(zoom, originX, originZ, slideX, slideY) + headText;
        if (text === state.lastPaint && tick - state.lastSend < 40) return;
        state.lastPaint = text; state.lastSend = tick;
        if (!state.subtitleCleared) { state.subtitleCleared = true; player.onScreenDisplay.updateSubtitle(""); }
        player.onScreenDisplay.setTitle(text); return;
    }
    const key = `${layer.id}|${cellKey}|${viewYaw}|${zoom}|${cfg.detail}|${cfg.graphics}|${cfg.chunks}|${shape}|""", 1),
]
view = lambda src, to, of="mm_data": {"binding_type": "view", "source_property_name": src, "target_property_name": to, "source_control_name": of}
own = lambda src, to: {"binding_type": "view", "source_property_name": src, "target_property_name": to}
part = lambda a, b: f"(('%.{b}s' * #mm_text) - ('%.{a}s' * #mm_text))"
# A picture cannot be cut round. So the round map is five strips laid one over the other, their corners all under its rim (outer edge 38.0, inner 32.6): (half height, from the middle; half width)
R0, R1 = 32.6, 38.0
SEA = [.262, .352, .383]
STRIPS = [("m", 0, 19.3, 32.6), ("u", -23.3, 4.0, 26.2), ("d", 23.3, 4.0, 26.2), ("t", -29.95, 2.65, 17.8), ("b", 29.95, 2.65, 17.8)]
def strip(shape, dy, h, w):
    # (no multiplying by a fraction written out: v6.59 did that, and on a tablet the tiles were not where they belonged. Whole blocks are empty rooms that are there or not; what is less than a block goes the way the letters' own sheet does, by a $step)
    at = lambda a, b=None: {"anchor_from": a, "anchor_to": b or a}; sea = {"type": "image", "size": ["100%", "100%"], "layer": 128, "texture": "textures/ui/White", "color": SEA, "keep_ratio": False}
    read = lambda a, b, to: view(part(HEAD + a, HEAD + b), to); room = lambda i, ch, size: {"type": "panel", "size": [round(v, 3) for v in size], "bindings": [view(f"({part(HEAD + 30 + i, HEAD + 31 + i)} = '{ch}')", "#visible")]}
    def tile(k):
        return {"type": "image", "size": [round(TP * CW + .25, 2), round(TP * CH + .25, 2)], **at("top_left"), "offset": [round((k & 1) * TP * CW, 2), round((k >> 1) * TP * CH, 2)], "layer": 130, "keep_ratio": False, "texture": "#texture", "allow_debug_missing_texture": False, "bindings": [read(7 * k, 7 * k + 7, "#tile"), own("('textures/bwm/' + #tile)", "#texture")]}
    sheet = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%"], **at("top_left"), "controls": [*[{f"y{k}": room(8 + k, ch, (1, CH * (1 << k)))} for k, ch in enumerate("IJKLMNOP")], {"row": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%", round(2 * TP * CH, 2)], "controls": [*[{f"x{k}": room(k, ch, (CW * (1 << k), 1))} for k, ch in enumerate("ABCDEFGH")], {"tiles": {"type": "panel", "size": [round(2 * TP * CW, 2), round(2 * TP * CH, 2)], "controls": [{f"t{k}": tile(k)} for k in range(4)]}}]}}]}
    push = {"type": "panel", "size": ["100%", "100%"], **at("top_left"), "$step_x": round(CW / 10 / ROOM, 8), "$step_y": round(CH / 10 / ROOM, 8), "use_anchored_offset": True, "property_bag": {"#anchored_offset_value_x": 0.0, "#anchored_offset_value_y": 0.0, "#size_binding_x": 1.0, "#size_binding_y": 1.0},
            "bindings": [read(28, 29, "#slide_x"), read(29, 30, "#slide_y"), own("(#slide_x * $step_x)", "#anchored_offset_value_x"), own("(#slide_y * $step_y)", "#anchored_offset_value_y")], "controls": [{"sheet": sheet}]}
    return {"type": "panel", "size": [w * 2, h * 2], "offset": [0, dy], "clips_children": True, "bindings": [view(f"(({part(6, 7)} + {part(14, 15)}) = 'p{shape}')", "#visible")],
            "controls": [{"sea": sea}, {"room": {"type": "panel", "size": [ROOM, ROOM], **at("center", "top_left"), "offset": [round(-FAR * CW, 2), round(-FAR * CH - dy, 2)], "controls": [{"push": push}]}}]}
def screen(rp):
    f = os.path.join(rp, "ui/mm_ui/block.json"); d = json.loads(re.sub(r"(?m)^\s*//.*$", "", open(f, encoding="utf-8").read())); m = d["block_meshes"]["controls"]; b = next(v for c in m for k, v in c.items() if k.startswith("scroll_b")); light = next(v for c in b["controls"] for k, v in c.items() if k.startswith("faces_light"))
    over = json.loads(json.dumps(light)); over["$faces_key"] = ",p"; assert over["bindings"][0]["source_property_name"] == f"(#mm_text - ('%.{HEAD}s' * #mm_text))"; over["bindings"][0]["source_property_name"] = f"(#mm_text - ('%.{HEAD + FIELDS}s' * #mm_text))"
    d["painted"] = {"type": "panel", "size": ["100%", "100%"], "controls": [*[{f"r{n}": strip("r", *v)} for n, *v in STRIPS], {"s": strip("s", 0, 33, 35.2)}]}
    m[:0] = [{"painted@mm::block.painted": {}}]; m.append({"scroll_p@mm::block.scroller": {"$mesh_detail": "p", "$step_x": b["$step_x"], "$step_y": b["$step_y"], "controls": [{"over@mm::block.block_mesh": over}]}})
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
