### Check the built world against the workspace’s game

The [build check](../../tools/mapmaking/build_checks.py) and [play map checks](../../tools/mapmaking/play_checks_map.py)
pass their workspace to the [cover reader](../../tools/mapmaking/cover_checks.py) so portable installs
read game scripts from the configured game. Existing commands and help are unchanged.

Verified with [cover reader tests](../../tools/mapmaking/tests/test_cover_checks.py) and
`mapmaker check build` on painted and unpainted copies in the isolated
[installed run](../../research/experiments/EXP-224-painted-surfaces.md). Both had 2,491 destinations
and the same 18 original tiles flagged under KB-209.
