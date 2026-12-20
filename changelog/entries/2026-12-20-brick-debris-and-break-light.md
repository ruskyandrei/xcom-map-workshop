### Add loose bricks to broken masonry and a little light to shaded cuts

Removed KB-154 and KB-158 from [Known bugs](../../KNOWN-BUGS.md). A breakable made masonry wall
with a brick look now gets [native decoration components](../../tools/bake/wall_debris.py).
The [wall writer](../../tools/bake/frac_walls.py) preserves the level's destruction tables and adds
chunks by fragment and rubble piles by gameplay column. The writer accounts for a resized volume
and keeps each rotated chunk below the cap and between the intact ends. The [transplanter](../../tools/bake/transplant.py)
brings the decoration materials to a map that lacks them.

In baked builds [the lighting pass](../../tools/bake/relight.py) uses exterior light from the same
made wall to lift only its dark interior faces, up to 0.12 linear. A wall in darkness stays dark.
There is no change to map fog, stock walls or exterior lighting. In the game the low walls showed
texture without fog. Very deep shade, particularly behind a brick, can still be difficult to read.
The game can leave a surviving upper section in the air and a baked shadow on the ground.

Run `mapmaker build <key>`. The [build manifest](../../tools/editor/build.py) gives each decorated actor's
available chunk and pile counts under `wallDebris` in quick and baked builds. Piles appear during
destruction. See [pieces](../../tools/mapmaking/skill/references/pieces.md) and
[lighting](../../tools/mapmaking/skill/references/light-weather.md).

Checked [volume transforms and mesh limits](../../tools/bake/tests/test_wall_debris.py),
[the native tables](../../tools/bake/tests/test_frac_walls.py), [new materials on a map with no brick
walls](../../tools/bake/tests/test_transplant.py), [lighting and unchanged exteriors](../../tools/bake/tests/test_inside_light.py)
and [the build's module hashes](../../tools/editor/tests/test_build.py). The last check now includes
the existing prefab staging dependency and the new wall modules. The focused bake selection passed
118 tests. [EXP-211](../../research/experiments/EXP-211-masonry-and-cut-faces.md) exposed misplaced
chunks and [EXP-212](../../research/experiments/EXP-212-wall-caps-debris-and-shaded-cuts.md) exposed
hidden piles. [EXP-213](../../research/experiments/EXP-213-wall-rubble-and-light.md) confirmed piles
at three breaks. The repeated blasts left the caps and outer ends clear. Package readback checked all
12,796 chunk vertices across five walls. Eight focused release checks covered the staged tools,
page, guide and command families. The editor's separate preview of stock wall debris is outside this
build change.
