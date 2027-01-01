### Identify the correct copy in floor, lighting and size reports

[Quick and baked builds](../../tools/editor/build.py) now record the
[actor paths](../../research/editor-contracts.md) of native copies. The
[floor checks](../../tools/mapmaking/build_checks.py) and
[light and size reports](../../tools/mapmaking/weight_checks.py) use those
paths, including moved originals and split pieces. If an older build has
several possible matches the floor check identifies the actor and mesh.
Removed KB-230 from [known bugs](../../KNOWN-BUGS.md). The floor lists
and cutaway rules are unchanged.

Use `mapmaker check build --help` and the
[building guidance](../../tools/mapmaking/skill/references/buildings.md).
The [command test](../../tools/mapmaking/tests/test_build_checks.py) checks
all 13 labels with coincident pieces, reversed records and an older manifest.
In the actual Museum Square Destroyer report eight names were wrong.
A fresh Quick Build and the archived bake agreed on all 13 actor-to-copy
pairs, with the same floor findings. The Quick Build still offered no
baked lighting preview.

Targeted editor, viewer and mapmaking checks passed, including
[manifest output](../../tools/editor/tests/test_build.py),
[lighting and size](../../tools/mapmaking/tests/test_weight_checks.py),
prefab labels, cover and skill text. The [recording check](../../tools/editor/tests/build_outputs.py)
now checks both modes. Updated the [field order test](../../tools/editor/tests/test_record_tools.py)
for linked effects and mission cues already in the native edit.
No editor controls changed or battle
was needed. Rebuild an older map to recover missing copy paths.
