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

| Pack | Size (x, y, z) | Build command |
|---|---|---|
| `mc/tokyo_midtown_hibiya.mcpack` | 120 x 194 x 111 | `/function build_hibiya` |
| `mc/kabukicho_tower.mcpack` | 61 x 231 x 73 | `/function build_kabukicho` |

1. Open the `.mcpack` to import it, then add it under the world's behavior packs (cheats on).
2. Stand where the north-west bottom corner should be, at y = 85 or lower, and run the command. The building grows towards +x / +z.

Only blocks of the building are placed; existing terrain inside it is not cleared. Block names and states are checked
against Bedrock 1.21.70 data, but the packs have not been loaded in the game yet.

The facades are three thin layers: fins, floor lines and rails outside; glass in the middle, replaced by iron bars in the
gap between floors; recessed glass, inner bars and blinds behind. See `mc/facade.py`.

## Rebuilding

```
python tools/extract.py <out_dir> <base_url_of_gml_folder> <lat> <lon> <radius_m | id:gml_id> <file.gml ...>
python tools/build_scene.py <out_dir> scene.blend preview.png [context_dir] [--detail kabukicho]
python mc/voxelize.py <out_dir> <prefix>                         # building volume -> <prefix>_grid.npy
python mc/facade.py hibiya|kabukicho <prefix>_grid.npy <out>     # -> <out>.mcpack, <out>_blocks.npy
python mc/preview.py <out>_blocks.npy preview.png 222
```
Needs `bpy`, `lxml`, `numpy`, `scipy`, `scikit-image`, `pillow`, `pynbt`, `mapbox_earcut`.

## Source and licence

3D city model data: Project PLATEAU, Ministry of Land, Infrastructure, Transport and Tourism of Japan
(https://www.mlit.go.jp/plateau/), used under the PLATEAU site policy (CC BY 4.0 compatible). Credit the source when you publish derived work.
