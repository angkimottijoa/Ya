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

## Rebuilding

```
python tools/extract.py <out_dir> <base_url_of_gml_folder> <lat> <lon> <radius_m | id:gml_id> <file.gml ...>
python tools/build_scene.py <out_dir> scene.blend preview.png [context_dir]
```
Needs `bpy`, `lxml`, `numpy`, `mapbox_earcut`.

## Source and licence

3D city model data: Project PLATEAU, Ministry of Land, Infrastructure, Transport and Tourism of Japan
(https://www.mlit.go.jp/plateau/), used under the PLATEAU site policy (CC BY 4.0 compatible). Credit the source when you publish derived work.
