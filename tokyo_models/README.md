# Tokyo building models (Blender)

Blender scenes built from **PLATEAU** (Japan MLIT open 3D city models, 2025 edition, LOD2 with textures).

| File | Contents |
|---|---|
| `kabukicho_tower.blend` | Tokyu Kabukicho Tower (collection `Buildings`) + neighbours within 220 m (collection `Context`) |
| `tokyo_midtown_hibiya.blend` | Tokyo Midtown Hibiya + neighbours within 220 m |
| `shibuya_scramble_area.blend` | 421 buildings within 300 m of Shibuya Scramble Crossing (Scramble Square, Hikarie, Stream, Mark City, ...) |

- Units are metres, Z up; every building is a separate object standing on Z = 0 (terrain is flattened).
- Textures are packed into the `.blend` files. Materials use the aerial-photo texture for colour, roughness and bump, plus a Cycles bevel node for soft edges. Render engine: Cycles.
- Custom properties on each object: `plateau_id`, `height_m`, `storeys`.

## Minecraft Bedrock packs (1 block = 1 m)

One pack, `mc/tokyo_towers.mcpack`, holds both buildings:

| Building | Size (x, y, z) | Build command |
|---|---|---|
| Tokyo Midtown Hibiya | 120 x 189 x 111 | `/function build_hibiya` |
| Tokyu Kabukicho Tower | 61 x 232 x 73 | `/function build_kabukicho` |
| both, side by side | 197 x 232 x 111 | `/function build_tokyo` (needs the whole area within loaded chunks) |

1. Open the `.mcpack` to import it, then add it under the world's behavior packs (cheats on).
2. Stand where the north-west bottom corner should be, at y = 85 or lower, and run the command. The building grows towards +x / +z.

Only blocks of the building are placed; existing terrain inside it is not cleared. Block names and states are checked
against Bedrock 1.21.70 data, but the pack has not been loaded in the game yet.

The facades are three thin layers with a bay of one upright and two panes everywhere (counted in blocks).

- **Hibiya**: pale oak fences as uprights; between the storeys a two-block gap is left open with a grille of iron bars at
  its back; undulating screen in front of a flat roof deck; curved recess with one slim column; four planted terraces.
- **Kabukicho**: heavy posts that end at staggered heights and continue as thin grey bars; horizontal lines spaced as measured
  on reference pictures (single rows of mirrored upside-down stairs mixed with thin lines, paired lines near the top);
  white-to-teal crown on the roof and at the setback; stone base with arches.

See `mc/facade.py`; pictures in `previews/` are offline renders, not game screenshots.

## Rebuilding

```
python tools/extract.py <out_dir> <base_url_of_gml_folder> <lat> <lon> <radius_m | id:gml_id> <file.gml ...>
python tools/build_scene.py <out_dir> scene.blend preview.png [context_dir] [--detail kabukicho]
python mc/voxelize.py <out_dir> <prefix>                         # building volume -> <prefix>_grid.npy
python mc/facade.py hibiya|kabukicho <prefix>_grid.npy <out>     # -> <out>_blocks.npy
python mc/facade.py pack tokyo_towers.mcpack hibiya=<out1>_blocks.npy kabukicho=<out2>_blocks.npy
python mc/preview.py <out>_blocks.npy preview.png 222
```
Needs `bpy`, `lxml`, `numpy`, `scipy`, `scikit-image`, `pillow`, `pynbt`, `mapbox_earcut`.

## Source and licence

3D city model data: Project PLATEAU, Ministry of Land, Infrastructure, Transport and Tourism of Japan
(https://www.mlit.go.jp/plateau/), used under the PLATEAU site policy (CC BY 4.0 compatible). Credit the source when you publish derived work.
