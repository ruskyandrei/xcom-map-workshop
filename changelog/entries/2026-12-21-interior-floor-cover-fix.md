### Restored cover inside raised rooms

The [map writer](../../tools/bake/frac_walls.py) uses the solid thickness of an
intact fixed floor where the cover probe starts inside it. The walking surface
stays at the drawn top. Removed KB-211 and recorded the separate wall occupancy
difference as KB-212 in [known bugs](../../KNOWN-BUGS.md).

Rebuild, then use [mapmaker cover why](../../tools/mapmaking/cover_checks.py)
on the two sides as described in the [cover guide](../../tools/mapmaking/skill/references/cover-audit.md).
[Build tests](../../tools/bake/tests/test_free_build.py) check height, openings,
breakage and shared meshes. The targeted bake, cover command, skill text and
repository checks passed. In [four lab battles](../../research/experiments/EXP-226-interior-cover.md)
the original gave cover at two positions by a block and the fix on all eight adjacent
positions. A soldier walked to one of the recovered tiles and gained low cover.
Breakable and blast-cut floors retain their fragment collision.
