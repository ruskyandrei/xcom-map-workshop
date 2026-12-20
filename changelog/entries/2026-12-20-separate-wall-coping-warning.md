### Warn when a separate coping can survive its supporting wall

[The compiler's made wall checks](../../tools/editor/made_edits.py) now give one `wall-coping` warning per
thin cap resting along a breakable made wall (KB-161, [F-906](../../research/findings-register.md)). They
recommend Join cap or the supporting wall's own trims. The warning changes no placement, geometry or damage behaviour.
The game can still leave an independently drawn cap in the air.

The check considers a separate wall up to 24 units high and requires aligned axes, contact at the top, at least
half the narrower width in common and more than 24 units of continuous bearing along the wall. It skips openings,
joint posts on the support and indestructible supports. The ordinary note on taller stacked walls remains.

Agents see the warning with `mapmaker compile <key>` or `mapmaker prefab check <prefab>` as described in the
[pieces reference](../../tools/mapmaking/skill/references/pieces.md). Checked the
[compiler and prefab cases](../../tools/editor/tests/test_wall_coping.py), including a split cap, reversed and
oblique walls, gaps and near misses, and [the saved project command](../../tools/mapmaking/tests/test_wall_coping_command.py)
with a byte comparison of the project. The selected editor and mapmaking suites passed, including a rerun
of the four real prefab cases with a fresh scratch export. No game behaviour changed for the warning.
