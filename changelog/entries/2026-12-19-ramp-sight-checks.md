### Check sight in both directions along stairs and ramps

Find `mapmaker tactical ramps` in [tactical help](../../tools/mapmaking/tactical_commands.py)
or the installed [map-making skill](../../tools/mapmaking/skill/SKILL.md). The
[scan](../../tools/mapmaking/tactical_ramps.py) reads the current build or prefab stage,
follows straight and diagonal walking links through marked slopes, and reports one-way,
blocked and unresolved pairs. It lists untested tiles and gives a pair command to inspect.
The [completion checklist](../../tools/mapmaking/skill/references/checklist.md) and
[cover audit](../../tools/mapmaking/skill/references/cover-audit.md) include separate checks
beside the steps and under a landing. A blocked shot may be intentional.

Two grown maps exposed an inherited floor flag with no height, which prevented their
checks from running. The [grid writer](../../tools/upk/world_grid.py) now clears it on new air
tiles. Rebuild an older affected project, then use `mapmaker check play` and the ramp scan.
Both fresh variants passed. [EXP-181](../../research/experiments/EXP-181-ramp-sight.md)
records the isolated stair trial, offline survey and grown grid checks
([F-428 and F-429](../../research/findings-register.md#tiles-cover-and-placement)).

Checked with [tactical command tests](../../tools/mapmaking/tests/test_tactical_ramps.py),
[grid tests](../../tools/upk/tests/test_world_grid.py), targeted bake, skill and release
tests and the repository checks. Only the industrial stair trial was tested in a battle.
