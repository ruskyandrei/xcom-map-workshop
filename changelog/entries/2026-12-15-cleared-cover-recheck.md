### Recheck old cover on surviving floors after a clear

The [Build](../../tools/bake/native_copy.py) records the bounds of deleted colliding actors even when
they share the clear volume. [Startup tiles](../../tools/bake/start_tiles.py) also include cover
already in reach. Removed KB-97 from the [register](../../KNOWN-BUGS.md).

Rebuild and run mapmaker check cover as described in the [cover audit](../../tools/mapmaking/skill/references/cover-audit.md).
Checked the [startup regressions](../../tools/bake/tests/test_start_tiles.py), ground and clear tests,
skill examples and repository suite. [EXP-163](../../research/experiments/EXP-163-map-checks.md) records
the original discrepancy and zero remaining in the final quick build. No battle was run.
