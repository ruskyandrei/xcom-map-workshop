### Check roofs and cutaways within each building

The [shape reader](../../tools/shapes/geometry.py) keeps each building's floor lists together,
including buildings with the same name. [P1 and P5](../../tools/shapes/play_checks.py) use
that building's ground, ceiling and top floor. A piece shared across buildings stays in the
review list. A roof also listed downstairs in its own building still fails. The
[diagnostic cameras](../../tools/shapes/check.py) and [picture sheets](../../tools/shapes/sheets.py)
cut away only the upper floors of the selected building.

Agents can find the checks through [`mapmaker shapes check --help`](../../tools/mapmaking/shape_commands.py)
and the [shipped guidance](../../tools/mapmaking/skill/references/shapes.md).
The [command test](../../tools/mapmaking/tests/test_shape_commands.py) exercises `--only P1 P5`.
[Floor](../../tools/shapes/tests/test_play_checks.py) and [camera](../../tools/shapes/tests/test_sheets.py)
tests cover both building orders, duplicate names, a genuine roof conflict and independent cuts.
[EXP-263](../../research/experiments/EXP-263-shared-building-floors.md) records the offline comparison
on a baked map. The repository checks also passed. The change affects offline reports only.
Shared pieces still need a battle check for actual cutaway behaviour.
