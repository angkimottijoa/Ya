# Tokyo building models (Blender)

Blender scenes built from **PLATEAU** (Japan MLIT open 3D city models, 2025 edition, LOD2 with textures).

| File | Contents |
|---|---|
| `kabukicho_tower.blend` | Tokyu Kabukicho Tower (collection `Buildings`) + neighbours within 220 m (collection `Context`) |
| `tokyo_midtown_hibiya.blend` | Tokyo Midtown Hibiya + neighbours within 220 m |
| `shibuya_scramble_area.blend` | 421 buildings within 300 m of Shibuya Scramble Crossing (Scramble Square, Hikarie, Stream, Mark City, ...) |
| `tokyo_midtown_nihonbashi.blend` | Tokyo Midtown Nihonbashi (block C, 284 m) + riverside blocks A and B + PLATEAU neighbours within 230 m. PLATEAU does not have the new buildings yet, so they are built by `nihonbashi/` (see below) |

- Units are metres, Z up; every building is a separate object standing on Z = 0 (terrain is flattened).
- Textures are packed into the `.blend` files. Materials use the aerial-photo texture for colour, roughness and bump, plus a Cycles bevel node for soft edges. Render engine: Cycles.
- Custom properties on each object: `plateau_id`, `height_m`, `storeys`.

## Minecraft Bedrock pack (1 block = 1 m, Nihonbashi 252 blocks high)

One pack, `mc/tokyo_towers.mcpack`, holds all six buildings:

| Building | Size (x, y, z) | Build command |
|---|---|---|
| Tokyo Midtown Hibiya | 120 x 189 x 111 | `/function build_hibiya` |
| Tokyu Kabukicho Tower | 61 x 231 x 73 | `/function build_kabukicho` |
| Shibuya: streets, footbridges, urban motorway and bare building masses for finishing by hand, with Hikarie, Scramble Square and Stream in place | 550 x 238 x 384 | `/function build_shibuya` |
| Shibuya Stream | 122 x 183 x 62 | `/function build_stream` |
| Takanawa Gateway City: THE LINKPILLAR 1 North and South, Gateway Park | 382 x 162 x 130 | `/function build_takanawa` |
| MoN Takanawa: The Museum of Narratives (1.5 blocks = 1 m) | 240 x 79 x 178 | `/function build_mon` |
| The Hive, NTU Singapore (1.5 blocks = 1 m) | 106 x 55 x 100 | `/function build_hive` |
| LASALLE College of the Arts, Singapore (1.2 blocks = 1 m) | 131 x 51 x 131 | `/function build_lasalle` |
| Suzhou Museum of Contemporary Art (1.5 blocks = 1 m) | 420 x 38 x 340 | `/function build_suzhou` |
| Ng Teng Fong General Hospital, Singapore (1.5 blocks = 1 m) | 304 x 121 x 228 | `/function build_ntfgh` |
| Medical hall after the Yokohama Port Opening Memorial Hall (1.5 blocks = 1 m) | 93 x 58 x 78 | `/function build_medhall` |
| NTU Singapore, southern campus round The Hive, with ground, roads and planting (1.5 blocks = 1 m) | 993 x 99 x 699 | `/function build_ntu` (or `build_ntu_1` to `build_ntu_12`, one after the other) |
| Keio University, Mita campus, Tokyo, with the hill, roads and planting (1.5 blocks = 1 m) | 480 x 100 x 396 | `/function build_keio` (or `build_keio_1` to `build_keio_4`) |
| Korea University, natural sciences and engineering campus, Seoul, without the Gothic halls (1.5 blocks = 1 m) | 636 x 81 x 699 | `/function build_ku` (or `build_ku_1` to `build_ku_9`) |
| Humanities campus: Keio, Korea University and its College of Medicine as one site | 1212 x 107 x 699 | `/function build_humanities` (or `build_humanities_1` to `_15`); `clear_humanities` |
| Jewel Changi Airport and the control tower (Singapore), without the Skytrain | 261 x 83 x 252 | `/function build_jewel`; `clear_jewel` |
| Nippon Television Tower (Shiodome, Tokyo) | 118 x 256 x 160 | `/function build_ntv`; `clear_ntv` |
| Umeda Sky Building (Osaka) | 124 x 173 x 64 | `/function build_umeda` |
| Tokyo Midtown Nihonbashi | 148 x 252 x 99 | `/function build_nihonbashi` |
| Shibuya Scramble Square (east tower) | 65 x 231 x 80 | `/function build_scramble` |
| Mode Gakuen Cocoon Tower | 56 x 206 x 63 | `/function build_modetower` |
| Nagoya Station: JR Central Towers, JR Gate Tower, JP Tower | 416 x 245 x 146 | `/function build_nagoya` |
| Shibuya: scramble crossing, streets and buildings, with Hikarie and Scramble Square in place | 550 x 233 x 290 | `/function build_shibuya` |
| all, side by side | 665 x 252 x 181 | `/function build_tokyo` (needs the whole area within loaded chunks) |

1. Open the `.mcpack` to import it, then add it under the world's behavior packs (cheats on). Needs game version 1.26.70 or later (calcite walls).
2. Stand where the north-west bottom corner should be, at y = 85 or lower (Nihonbashi: y = 68 or lower, the world ends at 320; `/function build_nihonbashi_y68` sets that height by itself), and run the command. The building grows towards +x / +z.
3. To replace an older version, stand on the same spot and run `/function clear_hibiya`, `clear_kabukicho`, `clear_hikarie`, `clear_umeda`, `clear_nihonbashi`, `clear_scramble`, `clear_modetower`, `clear_nagoya`, `clear_shibuya`, `clear_stream`, `clear_takanawa`, `clear_mon`, `clear_hive`, `clear_lasalle`, `clear_suzhou`, `clear_ntfgh`, `clear_medhall` or `clear_tokyo` first. LASALLE became smaller in 1.20.0: clear an older one with the older pack, before the update.
   It empties the whole box, terrain included.

Every pack that is handed out gets a higher `VERSION` in `mc/facade.py`; the game only replaces an installed pack by a higher one.

- **Hibiya**: pale oak fences as uprights; between the storeys two open rows between iron trapdoor lines, plain glass at the back;
  undulating screen in front of a flat roof deck; curved recess with one slim column; four planted terraces.
- **Kabukicho**: white calcite-wall posts that end at staggered heights and continue as thin poplar fences; horizontal lines spaced as measured
  on reference pictures (single rows of mirrored upside-down stairs mixed with iron trapdoor lines, paired lines near the top);
  opaque white-to-green crown on the roof and at the setback, its front one flat plane and only the top edge jagged;
  glass shaft at the south end; stone base with one wide, three slim and one medium arch, louvred arches on the other sides.
- **Umeda** (`mc/umeda.py`): from the refined SketchUp model. Four panes of stained glass and an empty inside, nothing solid behind the glass; a grid
  of iron chains hangs one block in front (3 wide, 4 high). Lift shafts, escalator tubes and the bridge are built by hand from stairs and wall posts.
- **Hikarie** (`mc/hikarie.py`): station front faces south. The stacked boxes are drawn from photographs, because the survey model only
  knows the outline. Windows are black glass with cyan and green glass behind it, over real storeys. The tower's floor bands are gray
  concrete powder resting on iron trapdoors; it falls if you break the block below. Iron trapdoors behind the glass draw the thin
  horizontal lines; uprights are glass panes.
- **Cocoon Tower** (`mc/modetower.py`): shape and storeys from a plain structure supplied by the user; a lattice of open iron trapdoors on the glass, dense with plus-shaped gaps
- **Shibuya** (`mc/shibuya.py`): the pack holds the streets with their markings and every building as a hollow white box with its surveyed outline and roof heights; Hikarie, Scramble Square and Stream stand finished in their places (`BLOCKS=<folder with their _blocks.npy>`; without it they are boxes too). `FULL=1` generates the version with fronts, signs (`shibuya_city.py`, `shibuya_land.py`, `shibuya_art.py`), trees and the detailed Hikarie and Scramble Square instead. Sources: outlines and heights of streets, pavements, railway viaduct and buildings from PLATEAU Shibuya-ku 2025; crossings, trees, bus stops and Mark City's outline from OpenStreetMap (via Overture Maps). Hikarie, Scramble Square and Stream are fitted to their surveyed outlines and turned as in reality. Motorway, footbridges and the course of the Shibuya River are from PLATEAU too; the river's depth, the lane lines and the trees beside it are not. The buildings round the crossing were drawn from photographs, the other fronts and all posters are made up; widths of the crossings, lane lines and Mark City's heights are estimates. Data preparation: `tools/shibuya_load_*.py`, `shibuya_streets.py`. Sign lettering: Fusion Pixel font (SIL OFL), `tools/shibuya_signs.py`
- **Shibuya Stream** (`mc/stream.py`, `mc/stream_survey.json`): outline, heights, storey lines and the position of the white panels on the tower fronts were read from the textured model of PLATEAU Shibuya-ku 2025 (MLIT Japan, CC BY 4.0) with `tools/stream_*.py`. The fronts of the base are drawn after the parts that its neighbours leave visible
- **Takanawa Gateway City** (`mc/takanawa.py`): THE LINKPILLAR 1 North (161 m) and South (159 m) with podium and Gateway Park; the station is left out. Outlines and storey heights were measured on the published city planning drawings (site plan 1:5000 and long section, 2018 and 2021), which are not part of this repository. The open survey (PLATEAU Minato-ku 2025, MLIT Japan, CC BY 4.0) shows the towers half built and was only used to check the position. Glass, sloping sheets, terraces and park follow planning perspectives and photographs; the rear, the roof plant and the interiors are estimated.
- **MoN Takanawa** (`mc/mon.py`): height 45 m, 1.5 blocks = 1 m. The boards are half blocks that climb in half steps, mixed with full planks, stairs and trapdoors. Length, heights and tilt of the board belts were read off a frontal photograph from the railway side; depth, plan curves, the western side and the interior are estimated. The photographs are not part of this repository.
- **The Hive** (`mc/hive.py`): 1.5 blocks = 1 m, unlike the others. Outlines of the 12 towers, their growth from floor to floor, stair cores, atrium edge and columns were measured on the three published floor plans; storey height, roof and planting on photographs, so the model is 36.7 m high against a published 38.3 m. Curves are cut finer than a block with walls and upright trapdoors. The real site slopes, this one is level.
- **LASALLE** (`mc/lasalle.py`): 1.2 blocks = 1 m. Site outline, lengths of the six black walls and widths of the openings: Overture Maps / OpenStreetMap footprint (© OpenStreetMap contributors, ODbL). Height (38 m), facets of the glass, bridges, membrane and rooms are estimated from photographs. The black lines are fence posts (4/16), chains (3/16) and half slabs in front of cyan panes with a green layer behind; invisible light blocks brighten the rooms.
- **Suzhou** (`mc/suzhou.py`): 1.5 blocks = 1 m. Place and size of the roofs and covered walks were measured on one published vertical aerial photograph (scale from the length of cars); heights and the sweep of the roofs are estimated, and the raised corners are exaggerated by 28 % so that half-block steps still read as a curve. Interiors are simplified. The Ferris wheel is left out.
- **Ng Teng Fong General Hospital** (`mc/ntfgh.py`): 1.5 blocks = 1 m. Outlines and storey counts (podium 4, west wards 10, ward tower 16): Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL). Heights are estimated from photographs (a ward storey is 6 blocks). Facade panels follow the pattern of the real ones, not their exact order; rooms, streets and the end of the footbridge are simplified. The clinic tower and Jurong Community Hospital next door are not built.
- **Medical hall** (`mc/medhall.py`): a brick hall after the Yokohama Port Opening Memorial Hall (1917). Outline of walls, piers, octagon and tower: Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL); the rhythm of the windows, heights and roofs are read off pictures and estimated, the rear walls are simplified. The rooms (lecture theatre, laboratories) are invented.
- **NTU campus** (`mc/ntu.py`, `mc/ntu_land.py`, data cut by `mc/ntu_extract.py`): the southern half of the real campus, turned by 45 degrees so that the South Spine follows the block grid. Outlines, storeys, roads, paths, water: Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL). Ground heights: Terrain Tiles on AWS (Mapzen; SRTM and other sources), smoothed. Facades of The Hive, Gaia, the School of Humanities and the South Spine blocks after photographs; every other facade, all rooms and most trees are estimated. The Chinese Heritage Centre, the garden pavilions and the memorial are left out: lawn stands in their place.
- **Humanities campus** (`mc/ku.py`, `mc/mid.py`, `mc/med.py`, `mc/sports.py`, `mc/urban.py`, data cut by `mc/ku_extract.py`): Keio and Korea University stand next to each other, which is invented; NTU is a separate campus. Outlines, roads and paths of Korea University: Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL); ground heights: Terrain Tiles on AWS, relief lowered to 40 % so that the hill meets Keio's, map turned by 30 degrees. The fronts, storeys, rooms and rears of the science and engineering buildings are estimated, and the two next to Keio have brick fronts to match it. The five medical buildings (hospital tower and podium, first medical hall, main building, Moonsook Hall) follow photographs for their fronts; their sizes are counted from storeys, the rest is estimated and their places are invented. Stadium, courts, car parks, squares and most planting are invented.
- **Jewel Changi Airport** (`mc/jewel.py`), 1 block = 1 m: outline, position of the oculus, floor heights and the curve of the glass roof are measured on the published level 5 plan and section of Safdie Architects (measured only, not included); place and height of the control tower come from Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL). The roof lattice is wider than the real one, because a line cannot be thinner than one block. Basement floors and the Skytrain are left out; the Rain Vortex ends in the pool on level 1. Shops, planting, stairs and the surroundings are estimated.
- **Nippon Television Tower** (`mc/ntv.py`), 1 m = 1.25 blocks along the ground and 1.2 blocks up (a window is 2 blocks, a storey 5): outline, heights, window grid, node levels of the corner trusses, roof plant, dishes and masts are measured on the PLATEAU 3D city model of Minato ward 2025 (MLIT Japan, CC BY 4.0) and its facade images; colours are compared with photographs that are not included. The giant clock is a free simplification, the sunken plaza is built at street level, and the inside is plain floors with stairs.
- **Keio University, Mita** (`mc/keio.py`, `mc/keio_library.py`, `mc/keio_halls.py`, ground by `mc/ntu_land.py`, data cut by `mc/keio_extract.py`): outlines, roads and paths: Overture Maps / OpenStreetMap (© OpenStreetMap contributors, ODbL); ground heights: PLATEAU, Minato ward (MLIT, CC BY 4.0). The map is turned by 5.3 degrees. The fronts of the Old Library and the East Hall are measured on photographs; Jukukan-kyoku, South, West and Graduate School buildings follow photographs more freely. The Enzetsukan, First School Building, New Library, research building, North and South Halls are estimated, as are all rear sides, rooms and most trees. Buildings that do not belong to the university are left out.
- **Campus plan** (`mc/campus.py`, `campus_view.py`, `campus_sheets.py`): a 1400 x 1100 site plan that takes in MoN Takanawa, The Hive, LASALLE, the Suzhou museum, Ng Teng Fong hospital and the medical hall unchanged, with 51 empty plots that say which building could go where; drawings `previews/campus_plan.jpg` and `campus_bird.jpg`. A plan only: the grounds are not in the pack. The uses are invented; the lettering is Pretendard (SIL OFL), not part of this repository.
- **Nagoya Station** (`mc/nagoya.py`): outlines from OpenStreetMap (via Overture Maps), heights and storey heights from published figures; the glass boxes of the 15th floor stand at an angle to the storeys below
  on the straight west front, and large hexagons laid out along the wall itself on the two slanted fronts; floor bands and slim bars on the lens windows, and dark glass behind the outer glass are added by rule.
- **Scramble Square** (`mc/scramble.py`): storey lines, black slots, slanted corners, screen, sign and planted wall measured on the PLATEAU
  model. Slim light gray panes every third metre in front of cyan glass, iron trapdoors behind it as thin floor lines, cyan glass, an empty metre and blue glass, then floor slabs; the black slots are mullions that turn black. The slanted corners are bounded by one smooth curve, with stairs that halve its steps. White glass louvres sweep down beside it, three metres apart everywhere, on black and grey glass. Darker strips, chains and a second set of bars sit between the panes, and white stripes on the south-east corner thin out upwards. The curves are bowed clearly more than on the real building so that they still read as curves in blocks. Estimates: part of the slots on the east and
  west fronts and the depth of the louvred corners. The west wall below 51 m is the plain wall where the central building will be joined on.
  The station, the Ginza line roof and the bridges are left out.
- **Nihonbashi** (`mc/nihonbashi.py`): from the outlines in `nihonbashi/shape.py`, scaled from 284 m to 252 blocks. Cyan, light blue and gray
  glass over an empty inside, no lamps; white glass panes as fins every second block; at every storey a gap two blocks high with an iron
  trapdoor line and light gray glass behind. The expressway and the low buildings on the river side are left out;
  the south side and the roof plant are estimates.
  Since v1.5.2: floor slabs level with the upper row of the gap; an opaque crown (posts, dark screen, unbroken rim) that also shows from far away; the rear is plain grey stone panels with a service core higher than the wing.
  Since v1.5.4: at the two setbacks on the west side the glass at the foot of the upper part turns inwards towards the north (level upper edge, up to six blocks deep), so the dark there is shadow, not black blocks; the four lines under the crown are dark glass.
- Each glass layer has one colour. Lighter windows are pale blocks behind the glass, lit rooms are froglights.

Pictures in `previews/` are offline renders with the game's textures and face shading, checked against a player's screenshot.

## Rebuilding

```
python tools/extract.py <out_dir> <base_url_of_gml_folder> <lat> <lon> <radius_m | id:gml_id> <file.gml ...>
python tools/build_scene.py <out_dir> scene.blend preview.png [context_dir] [--detail kabukicho]
python mc/voxelize.py <out_dir> <prefix>                         # building volume -> <prefix>_grid.npy
python mc/facade.py hibiya|kabukicho|hikarie <prefix>_grid.npy <out>     # -> <out>_blocks.npy
python mc/facade.py pack tokyo_towers.mcpack hibiya=<out1>_blocks.npy kabukicho=<out2>_blocks.npy hikarie=<out3>_blocks.npy umeda=<out4>_blocks.npy nihonbashi=<out5>_blocks.npy scramble=<out6>_blocks.npy modetower=<out7>_blocks.npy nagoya=<out8>_blocks.npy shibuya=<out9>_blocks.npy stream=<out10>_blocks.npy takanawa=<out11>_blocks.npy mon=<out12>_blocks.npy hive=<out13>_blocks.npy lasalle=<out14>_blocks.npy suzhou=<out15>_blocks.npy ntfgh=<out16>_blocks.npy medhall=<out17>_blocks.npy ntu=<out18>_blocks.npy keio=<out19>_blocks.npy ku=<out20>_blocks.npy mid=<out21>_blocks.npy
python mc/facade.py umeda <out>/mesh.npz <out4>      # mesh.npz is written by umeda/build.py
python mc/facade.py nihonbashi - <out5>
python mc/facade.py scramble - <out6>
python mc/facade.py modetower <base.npz> <out7>      # the plain base structure is not part of the repository
python mc/facade.py nagoya - <out8>
BLOCKS=<folder with scramble_blocks.npy and hikarie_blocks.npy> python mc/facade.py shibuya - <out9>
python mc/facade.py stream - <out10>
python mc/facade.py takanawa - <out11>
python mc/facade.py mon - <out12>
python mc/facade.py hive - <out13>
python mc/facade.py lasalle - <out14>
python mc/facade.py suzhou - <out15>
python mc/facade.py ntfgh - <out16>
python mc/facade.py medhall - <out17>
python mc/facade.py ntu - <out18>
python mc/facade.py keio - <out19>
python mc/facade.py ku - <out20>
python mc/facade.py mid <folder with keio_blocks.npy and ku_blocks.npy> <out21>
python mc/fetch_textures.py <texture_dir>                       # vanilla textures from Mojang/bedrock-samples, not in this repository
TEX=<texture_dir> python mc/preview.py <out>_blocks.npy preview.png 222
```
Needs `bpy`, `lxml`, `numpy`, `scipy`, `scikit-image`, `pillow`, `pynbt`, `mapbox_earcut`.

## Tokyo Midtown Nihonbashi

`nihonbashi/shape.py` holds outlines and heights, `nihonbashi/build.py <extract dir> <out.blend>` builds the scene, `nihonbashi/render.py` renders it.

- Published: 284 m, 52 storeys, use of the storeys, site plan (Mitsui Fudosan release, 2021-12-07). Position and scale: OpenStreetMap outlines via Overture Maps, residual 0.5 m.
- Solved from photographs matched to the plan, about 2 m accurate: setbacks at 201 m and 244 m, foot of the crown 256.5 m, wing 106 m, podium 30 m, crown falling to 274 m (north east) and 267 m (south east).
- Estimated: south service core, roof plant, storey spacing of the glass grid, blocks A and B in detail. The Shuto expressway is not modelled.

## Source and licence

3D city model data: Project PLATEAU, Ministry of Land, Infrastructure, Transport and Tourism of Japan
(https://www.mlit.go.jp/plateau/), used under the PLATEAU site policy (CC BY 4.0 compatible). Credit the source when you publish derived work.

## Umeda Sky Building (Osaka), Blender

`umeda/build.py <file.skp> <out>` refines a SketchUp model of the building: arcs drawn with a few straight edges become real curves, corners get
a small round, and the low resolution pictures are redrawn as sharp glass, panel and truss materials. `umeda/skp.py` reads the .skp directly, no
SketchUp needed. The source model is not part of this repository, and the Google Earth terrain and picture inside it are left out.

Outlines of Tokyo Midtown Nihonbashi: © OpenStreetMap contributors (ODbL), via Overture Maps Foundation.
