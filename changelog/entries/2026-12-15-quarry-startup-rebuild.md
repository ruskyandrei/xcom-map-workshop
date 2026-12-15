### Shortened the wait after landing on Red Cut Quarry

[The Build](../../tools/bake/native_copy.py) now [keeps stored tiles](../../tools/bake/rebuild_ground.py)
inside solid ground on eligible cleared maps. It [fits the rebuild volumes](../../tools/bake/rebuild_fit.py)
around them and verifies the remaining coverage. The [architecture notes](../../ARCHITECTURE.md)
describe the pass. Removed KB-91 from [known bugs](../../KNOWN-BUGS.md) and updated
[F-400](../../research/findings-register.md). In [EXP-159](../../research/experiments/EXP-159-quarry-rebuild.md)
both variants returned control about four seconds sooner. The remaining rebuild still takes time.

Rebuild older maps with `mapmaker build <key>`. The [build check](../../tools/mapmaking/build_checks.py)
reports startup tiles in its summary and in `coverage.tiles.rebuildQueued`. Its help and
[the shipped checklist](../../tools/mapmaking/skill/references/checklist.md) explain the count.
Checked the [command](../../tools/mapmaking/tests/test_build_checks.py), [fit](../../tools/bake/tests/test_rebuild_fit.py)
and [written package](../../tools/bake/tests/test_rebuild_ground.py). Ran targeted bake tests and the
mapmaking, release and repo suites. Both rebuilt maps reached the first turn and the landed map
resumed from a new save. Older saves and later turns are untested.
