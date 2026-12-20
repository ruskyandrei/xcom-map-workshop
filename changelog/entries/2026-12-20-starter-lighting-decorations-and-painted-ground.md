### Light moving units on resized starters, keep decoration out of movement and reuse painted ground

A full [bake](../../tools/bake/relight.py) now fills missing sky light on the flat New map
starter from the authored sky and sun. [Starter lighting](../../tools/bake/starter_lighting.py)
fits the empty character lighting volume to the playing grid, samples visible sky and
reflected light, and [writes and checks the same number of samples](../../tools/upk/lighting_records.py).
Stock edits and preview lighting keep their existing paths. On sculpted walking surfaces
with a dirt physical material, [ground meshes](../../tools/bake/ground.py) share normals
along gentle ridges without changing the hull. Sharp folds stay sharp.

The [compiler](../../tools/editor/flag_edits.py) preserves a request to switch all five flags
off on a standalone static mesh copy. The [package writer](../../tools/bake/native_copy.py)
then disables actor step-up and physical collision on the copy and checks both actor and
component properties. Floor alone retains its existing meaning. The [cover guide](../../tools/mapmaking/skill/references/cover-audit.md)
explains how to spot an extra block that prevents a concrete barrier from being vaulted.

[Texture painting](../../tools/bake/paint_reuse.py) on a non-glowing Workshop picture base
can reuse its original tiling where no brush weight remains. Small patches can use a finer
page grid at the same sample density. [Compression](../../tools/bake/baked_mips.py) fits
neighbouring mip edges together, including identical normals on differently coloured pages.
The [material writer](../../tools/bake/baked_writer.py) shares matching outputs and shrinks
constant channels. The [editor](../../tools/viewer/web/weight_box.js) and
[agent estimate](../../tools/mapmaking/weight_checks.py) describe the grid before reuse.

Agents can use the existing [flags API](../../tools/mapmaking/skill/references/pieces.md),
[time controls](../../tools/mapmaking/skill/references/light-weather.md) and
[paint and size checks](../../tools/mapmaking/skill/references/ground.md). Verified with
targeted editor, bake, package, viewer, mapmaking and browser module tests and the repository
checks. An isolated `mapmaker build` of a resized starter read back all 31 decorative bushes,
81 sculpted surfaces and 594 light samples covering all tile centres. Checked both landings,
`mapmaker check play`, `mapmaker cover why`, predicted tactical routes across five barriers
in both directions, and `mapmaker check size` against a previous bake. Painted surfaces used
about 0.7 MB less memory on this densely brushed example. Savings depend on the strokes.
Soldier stance, vault animation, in-game exposure and fog of war still require a battle check.
