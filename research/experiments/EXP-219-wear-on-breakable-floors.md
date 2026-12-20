# EXP-219 · Brush wear on breakable floors

20 December 2026 · LWR 3.00.01 · [F-1011 and F-1012](../findings-register.md)

## Raised controls

EXP219Floor was an independent 27 × 36 × 6 daylight map. Four breakable free slabs at height
208 each covered 8 × 8 tiles, with a 2 × 2 hole at local X 288–480 and Y 384–576. Each had
its own two-storey cursor volume, seed 1 and eight-unit thickness. The ground continued below.
The controls started at X −1728 and the painted slabs at −768. Wood started at Y 96 and tile
at 1056. The donors were URB_CommercialRestaurant XComFracLevelActor_12 (Balcony Low) and
URB_PierA XComFracLevelActor_180 (Pier AWH Floor Sub).

The scratch build changed red on upward top vertices after [the mesh and component cleanup](../../tools/bake/frac_walls.py)
in both arrays. For `d = abs(x − 192 − y/2)`, apply full weight through 96, fading by smoothstep
to zero at 192. Move red toward 0 on the wooden boards and 255 on tile. Leave the material
slots and their destroyed counterparts alone. This selects an existing char or clean layer.
It does not simulate fire or add damage.

| Slab | Fragments | Vertices | Triangles | Top vertices | Changed mesh reds | Changed override reds | Lightmap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Wood | 35 | 492 | 324 | 180 | 69 | 69 | 160 × 348 |
| Tile | 37 | 494 | 316 | 181 | 34 | 65 | 164 × 356 |

Read back the Quick and baked maps (`1ea3d4566d13` and `15ca76b0c586`).
The component on wood started at red 255 throughout. On tile it started at 0 or 125.
Each slab kept four collision boxes, 81 columns, 60 upper floor tiles and 408 local movement
links. All 972 starter tiles remained. In a second Quick build with identical placement and
mesh names but paint off (`2aaa3b53e9a7`), four of 1,552 exports differed. Restoring the
237 changed red bytes restored those four exports byte for byte. World data, other channels,
non-top colours and columns matched. This same-position comparison accounts for neighbouring
actors that differ between the two sites.

## Battle, damage and reload

Play the baked map with the default squad and no aliens. On floor 1 both left-hand slabs in the
overhead view showed a diagonal stripe. Wood had a dark charred band and tile had a bright clean
one. Their twins were plain boards and mottled white tile. The stripe stopped at the hole.
A view without lighting distinguished clean tile from the dirty surround.

Use `ExplodeIt 144 0 1000` at the cursor on floor 1. The four confirmed hits were at X −433
and −1393, first with Y 335, then 1295, all with cursor Z 272. Each blast queued 88 tiles.
The holes opened to the near edge with the same visible outline on each pair. Remaining boards
and tiles retained their bands above the cut. The ground seen through the holes in the unlit
view had no stripe. Lit ground remained dark under the removed pieces. The pictures establish
matching visible breaks, without a runtime list of individual fragment IDs.

Quicksave after all four blasts and load that save. The game logged the same map with
`LoadingSave`. Floor 0 showed only the lower surface. Selecting floor 1 again showed all four
broken outlines and both surviving bands. A ground-only picture after load would give the wrong
verdict. No test of repair, other material families or plain EW.

## Split edges and prior damage, offline

A 20 × 8 Balcony Low slab at local corner (36.25, −59.75) split across X 1536.
[slab_cells.origin](../../tools/bake/slab_cells.py) put both pieces in the same coordinates.
Eight shared top positions agreed. Only the right side had a vertex at Y 96 between Y 0 and
192. A full-strength soft dab of radius 96 centred there gave red 0 on the right and 255
interpolated on the left. Splitting one left triangle at the missing point, interpolating UVs and
protected bytes, then sampling red gave nine matching points after native write and read.
The left mesh went from 1,150 vertices and 708 triangles to 1,151 and 709. The right stayed
at 428 and 252. Bounds, collision tree and fragment records matched the controls.

Eleven offline cases also recovered the original native mesh bytes after restoring the baseline.
These included the equal-count 6 × 6 Balcony High from F-991, slot 1 on TS Floor Deck, Roof384 Deck
and a roof with real interior faces. On an 8 × 8 Balcony Low without a stairwell, a prior blast
removed the same five fragments in held and breakable variants. Both showed 280 triangles.
The held mesh stored 280 and the breakable one stored 320 with visibility data. The split and
held examples still need separate package and battle checks.
