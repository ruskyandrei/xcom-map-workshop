# EXP-215 · A winding track in a native ground material

20 December 2026 · LWR 3.00.01 · [F-1006](../findings-register.md)

[EXP-214](EXP-214-ground-paint-control.md) established that two mesh writers preserve a field
of red bytes. This trial followed that field through the actual Build, compression and battle.
The trials in EXP-215 to EXP-220 used private fixtures based on `ecd1f4dd`. They changed no
installed editor code. All game checks used a separate LWR lab copy, independent maps, the
default squad, no aliens and 1280 × 720 pictures.

## Fixture

Export CLrgScout_Stonewall. XComLevelActor_57 binds
`GroundForest.Materials.GroundForest_Dirt` on `grassPlanes.grassPlaneFlat`. The exported
shader match was exact, root `VP_Terrain_Sharp`, base `22393f6b4d2c8e2352070cae0fd5f419`,
no static switches. It sampled the dirt, grass and leaves diffuse textures, and the bottom and
top normals. The grass control is red. Green brings in leaves through a sharp alpha threshold.

Build five 8 × 8 free ground patches on a 63 × 63 × 9 New map. Each runs from Z −2 to 4,
with a 256-unit world-aligned repeat. The track starts at X 480 and Y −192, 576 and 1344
on successive pieces. The two flanking controls start at X −288 and 1248 on the first row.

For the trial only, insert [zero-depth refinement](../../tools/bake/made_shell_rough.py)
before [ground mesh assembly](../../tools/bake/ground.py). Use flat shading and grain 96.
On the three central tops take the distance in X from the curve
`384 ± 144 sin(2πy/768)` in piece-local units, starting with the minus sign and alternating.
Red is 0 through distance 44 and 255 from 104, with smoothstep between. Keep green, blue and
alpha at 0. On the right control vary only green from 0 to 255 and back around Y 384 over a
half-width of 260. Keep the left control in the original grass. The matched plain builds use
the same five pieces without subdivision or the colour field.

## Readback

| Map | SHA-256 prefix | Compressed map bytes | Top and side triangles |
| --- | --- | ---: | ---: |
| Trace63PlainQ | 2cc861d3e541 | 6,095,662 | 50 |
| Trace63RoadQ | 7dcd56aa158d | 6,265,204 | 4,138 |
| Trace63PlainB | c9f61396c4d5 | 6,117,233 | 50 |
| Trace63RoadB | 316c4f4e0361 | 6,283,088 | 4,138 |

All five placements survived both builds. For each of the four refined patches the mesh had
3,088 vertices and 1,032 triangles. There were 20 red levels on each track piece and 12 green
levels on the leaf control. Side colours stayed `0000ff00`. No component supplied a superseding
array. All 17 points at each of the two joins matched in position, colour and UV0 phase after
native readback. The baked build wrote five lightmaps.

The entire world data container matched its unpainted twin within each build mode. Both modes
had 3,969 stops. Following directed stored links from deployment reached 3,957. Requiring a
return link as in [the Build check](../../tools/mapmaking/build_checks.py) reached 3,955.
All 14 missing stops lacked outgoing links. Predicted traversal reached all 3,969. Both plain
controls gave the same results. Cover and both link tables matched between twins.
[EXP-216](EXP-216-starter-ground-colours.md) isolates the stock layout.
[EXP-220](EXP-220-terrain-costs.md) measures heavier layouts.

## Battle

In the baked battle the active soldier moved from (1104, −336) to (911, 719), on the second
patch beyond the join at Y 576. The cursor read Z 68. The log counted eleven tiles and the
soldier ended at Z 71 with no cover. The grass control stayed plain and the green-channel
control showed a band of leaves. The dirt continued across the patch edge in the overview
and at the closer camera centred on the join. There is a kink where the chosen sine changes
direction. The control field itself has that kink. Future stroke sampling should use distance
to the path to keep width independent of slope in plan.

On Trace63RoadQ the same grass, winding dirt and leaf band were visible in a separate battle
at (864, 384, 4), yaw 210, pitch −89, distance 1,750 and field of view 80. Only the baked
battle included a movement test. Both trials supplied the samples directly to the mesh writer.
The proposed editor, saved strokes and replay still need an end-to-end comparison.
