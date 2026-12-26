"""The blocks in the windows as the game's own bag shows them: standing, seen from a corner. Drawn from the game's own block pictures (the sample pack Mojang gives to makers of add-ons).
python3 tools/blockicons.py <samples: resource_pack> <texmap.js of Line Age>  -> arcania/add/rp/textures/bwb/*.png + arcania/add/bp/scripts/blockicons.js"""
import hashlib, io, json, os, re, shutil, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); N = 64
def boxes(n):                                             # x0 y0 z0 x1 y1 z1, sixteenths of a block; None: the game itself shows it flat
    if re.search(r"(_door|_pane|sapling|torch|ladder|rail$|vine|lichen|_bars|^chain|_chain|lantern|_sign|bed$|banner|candle|_coral$|coral_fan|coral_wall|web$|fern|grass_plant|dry_grass|short_grass|tall_grass|deadbush|dead_bush|flower|tulip|orchid|allium|bluet|daisy|poppy|dandelion|lily|rose$|rose_bush|peony|lilac|cornflower|mushroom$|roots$|sprouts|fungus|seagrass|kelp$|sugar_cane|reeds|bamboo$|_crop|wheat|carrots|potatoes|beetroot|stem$|nether_wart$|cocoa|lever|tripwire|redstone_wire|repeater|comparator|cauldron|brewing_stand|hopper|bell$|_head$|_skull|cake|campfire|cluster|_bud$|frame$|pointed_dripstone|propagule|blossom|leaf_litter|petals|wildflowers|bush$|eyeblossom|torchflower|pitcher|decorated_pot|conduit|sculk_vein|turtle_egg|sniffer_egg|frogspawn|resin_clump|glow_frame|hanging|dragon_egg|lightning_rod|end_rod|scaffolding|sea_pickle|lectern|bookshelf_|grindstone|stonecutter|composter$|dripleaf|azalea$|chorus|heavy_core|creaking_heart_|^water|^lava|^fire|soul_fire|portal$|^air|light_block|barrier|structure_void|moving_block|piston_arm|border|allow|deny|element|unknown|reserved|info_update|copper_golem|shelf$|shrine)", n) and not re.search(r"(_block$|end_portal_frame|mushroom_block|mushroom_stem|crimson_stem|warped_stem|melon|warped_wart|stripped)", n): return None
    if "double" in n: return [(0, 0, 0, 16, 16, 16)]
    if n.endswith("slab"): return [(0, 0, 0, 16, 8, 16)]
    if n.endswith("stairs"): return [(0, 0, 0, 16, 8, 16), (0, 8, 0, 8, 16, 16)]
    if n.endswith("carpet"): return [(0, 0, 0, 16, 1, 16)]
    if n == "snow_layer": return [(0, 0, 0, 16, 2, 16)]
    if n.endswith("fence_gate"): return [(7, 1, 0, 9, 14, 2), (7, 1, 14, 9, 14, 16), (7, 3, 2, 9, 6, 14), (7, 9, 2, 9, 12, 14)]
    if n.endswith("fence"): return [(6, 0, 0, 10, 16, 4), (6, 0, 12, 10, 16, 16), (7, 12, 4, 9, 15, 12), (7, 5, 4, 9, 8, 12)]
    if n.endswith("_wall"): return [(4, 0, 4, 12, 16, 12), (5, 0, 0, 11, 13, 4), (5, 0, 12, 11, 13, 16)]
    if n.endswith("button"): return [(6, 6, 5, 10, 10, 11)]
    if n.endswith("pressure_plate"): return [(1, 0, 1, 15, 1, 15)]
    if n.endswith("trapdoor"): return [(0, 0, 0, 16, 3, 16)]
    if re.search("chest$", n): return [(1, 0, 1, 15, 14, 15)]
    if n == "cactus": return [(1, 0, 1, 15, 16, 15)]
    if n.endswith("anvil"): return [(2, 0, 2, 14, 4, 14), (4, 4, 3, 12, 5, 13), (6, 5, 4, 10, 10, 12), (3, 10, 0, 13, 16, 16)]
    if n == "enchanting_table": return [(0, 0, 0, 16, 12, 16)]
    if n.startswith("daylight"): return [(0, 0, 0, 16, 6, 16)]
    if n == "end_portal_frame": return [(0, 0, 0, 16, 13, 16)]
    if n in ("farmland", "grass_path", "dirt_path"): return [(0, 0, 0, 16, 15, 16)]
    if n == "honey_block": return [(1, 0, 1, 15, 15, 15)]
    return [(0, 0, 0, 16, 16, 16)]
def draw(bs, top, left, right):
    S = 2; W = N * S; k = W / 16 * .625 * .995; c = .70711; out = np.zeros((W, W, 4)); deep = np.full((W, W), -1e9)
    Y, X = np.mgrid[0:W, 0:W] + .5; u = (X - W / 2) / k; v = (W / 2 - Y) / k      # u = (x - z) c ; v = (y - 8) cos30 - (x + z - 16) c sin30, looking from +x +y +z
    for b in bs:
        x0, y0, z0, x1, y1, z1 = b
        for face, pic, light in (("t", top, 1.0), ("l", left, .82), ("r", right, .62)):
            if face == "t": y = np.full_like(u, y1); s = (((y - 8) * .866 - v) / (.5 * c)) + 16; d = u / c; x, z = (s + d) / 2, (s - d) / 2; tx, ty = x, z
            elif face == "l": z = np.full_like(u, z1); x = u / c + z; y = (v + (x + z - 16) * c * .5) / .866 + 8; tx, ty = x, 16 - y
            else: x = np.full_like(u, x1); z = x - u / c; y = (v + (x + z - 16) * c * .5) / .866 + 8; tx, ty = 16 - z, 16 - y
            e = 1e-6; ok = (x >= x0 - e) & (x <= x1 + e) & (y >= y0 - e) & (y <= y1 + e) & (z >= z0 - e) & (z <= z1 + e); q = x + z + y * 1.2247
            n = pic.shape[0]; col = pic[np.clip((ty * n / 16).astype(int), 0, n - 1), np.clip((tx * n / 16).astype(int), 0, n - 1)]
            hit = ok & (q > deep) & (col[..., 3] > .05); out[hit] = np.concatenate([col[hit][:, :3] * light, col[hit][:, 3:]], 1); deep[hit] = q[hit]
    a = out[..., 3:]; m = np.concatenate([out[..., :3] * a, a], 2).reshape(N, S, N, S, 4).mean((1, 3)); a = m[..., 3:]; m[..., :3] = np.where(a > 0, m[..., :3] / np.maximum(a, 1e-6), 0)
    return Image.fromarray((np.clip(m, 0, 1) * 255 + .5).astype(np.uint8), "RGBA")
def main(rp, texmap):
    load = lambda f: json.loads(re.sub(r"(?m)^\s*//.*$", "", open(os.path.join(rp, f), encoding="utf-8").read())); B = load("blocks.json"); T = load("textures/terrain_texture.json")["texture_data"]
    names = json.loads(re.search(r"export const BLOCK_TEX\s*=\s*(\{.*?\});?\s*$", open(texmap, encoding="utf-8").read(), re.M)[1]); OLD = {"grass_block": "grass", "sea_lantern": "seaLantern", "dirt_path": "grass_path"}
    store = {}; cache = {}; made = {}; lost = []
    def pic(key):
        t = T.get(key); t = t and t["textures"]; t = t[0] if isinstance(t, list) else t; tint = None
        if isinstance(t, dict): tint = t.get("tint_color") or t.get("overlay_color"); t = t.get("path") or t.get("variations", [{}])[0].get("path")
        if not t: return None
        if t not in cache:
            f = next((rp + "/" + t + e for e in (".png", ".tga") if os.path.exists(rp + "/" + t + e)), None)
            if not f: cache[t] = None
            else: a = np.asarray(Image.open(f).convert("RGBA"), float) / 255; cache[t] = a[:a.shape[1]].copy(); cache[t][..., 3] = np.where("grass_side" in t, 1, cache[t][..., 3])      # (there the clear part only says where the green goes)
        return cache[t]
    out = os.path.join(HERE, "arcania/add/rp/textures/bwb"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    for n in sorted(set(names) | set(B) | set(OLD)):
        e = B.get(n) or B.get(OLD.get(n, ""), None); bs = boxes(n)
        if not e or not bs or not isinstance(e, dict): continue
        t = e.get("carried_textures") or e.get("textures")
        if not t: continue
        g = lambda *k: t if isinstance(t, str) else next((t[x] for x in k if x in t), None)
        f = [pic(x) if x else None for x in (g("up", "side"), g("south", "side"), g("east", "side"))]
        if any(x is None for x in f): lost.append(n); continue
        im = draw(bs, *f).quantize(48, method=Image.Quantize.FASTOCTREE); b = io.BytesIO(); im.save(b, "PNG", optimize=True); b = b.getvalue(); h = hashlib.sha1(b).hexdigest()
        if h not in store: store[h] = n; open(f"{out}/{n}.png", "wb").write(b)
        made[n] = store[h]
    own = [n for n in made if made[n] == n]; same = {n: m for n, m in made.items() if m != n}
    open(os.path.join(HERE, "arcania/add/bp/scripts/blockicons.js"), "w").write("// made by tools/blockicons.py: the blocks that have a standing picture (textures/bwb/)\nconst OWN = new Set(" + json.dumps(" ".join(own)) + ".split(\" \")), SAME = " + json.dumps(same, separators=(",", ":")) + ";\nexport const blockIcon = (n) => OWN.has(n) ? `textures/bwb/${n}` : SAME[n] ? `textures/bwb/${SAME[n]}` : null;\n")
    print(len(made), "blocks,", len(own), "pictures,", sum(os.path.getsize(f"{out}/{f}") for f in os.listdir(out)) // 1024, "KB; without a picture:", lost[:12], "flat:", sum(boxes(n) is None for n in names), [n for n in names if n not in made and boxes(n)][:40])
if __name__ == "__main__": main(*sys.argv[1:])
