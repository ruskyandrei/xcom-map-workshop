### A building mirrored whole played in the game, sized fracturing walls kept, and the cover gap's band corrected

The size tool plan's stage M run ([EXP-118](../../research/experiments/EXP-118-mirrored-bar.md)): URB_Bar's bar,
picked whole by its floor boxes, was mirrored across a tile middle by the boxes' panel's Mirror X, and two copies of
its low fracturing wall were sized in the car park. In the game:
- the bar stood whole;
- a soldier walked in through a mirrored door and the storeys cut away;
- the mirrored ladder was climbed to the roof;
- a mirrored fracturing wall broke where a grenade hit;
- low cover held beside a mirrored wall, and the physics assets rested at their places.

The two faults found while making the run's project, fixed before it, are now registered:
- [F-320](../../research/findings-register.md): a ladder kept its facing;
- [F-321](../../research/findings-register.md): the pose rule called mirrored fracturing pieces off the grid.

Decision S5: sizing a fracturing wall or floor is kept. Sized ones draw at their size, give cover as their height
does and break in a blast with clean stubs. They still build with the off-grid warning.

The run also corrected the cover gap's band ([F-318](../../research/findings-register.md)):
- A wall 30 units into its tile left the tile standing, with high cover.
- An 80-thick wall across a tile line, 42 and 38 units into the tiles either side, gave none.

So the band runs from 32 units (a piece reaching 4 units into a tile's middle 40 fills it) to 56, on every face down
to 4 units thick, not only on pieces longer than a tile. Changed:
- [compiler.py](../../tools/editor/compiler.py): `COVER_GAP` and `cover_gaps`, and the warning's wording;
- the guide's Size section;
- section 19 of [research/editor-contracts.md](../../research/editor-contracts.md);
- the cover-gap warning's entry of the same day, corrected in place since neither has been released.

Checked: [test_compiler_sizes.py](../../tools/editor/tests/test_compiler_sizes.py) `CoverGap` with the run's two walls
and a piece too thin. On the Z0 project's boxes the rule still names only the two copies the game left without cover.
Editor and repo suites.

Gaps: two of the bar's signs stood just outside its floor boxes and were not picked with it. The decals under the
moved physics assets stay at the old places (KB-3).
