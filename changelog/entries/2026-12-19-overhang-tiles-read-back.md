### Tiles under a placed model's low overhang: built closed, as the game reads them (KB-115 taken out)

KB-115 said the Build stores open the tiles under a placed model's low part, which the game closes (EXP-192's gun
barrel). Read back, every build of that placement stores the two tiles with no floor and the level over them full,
exactly as the game behaved (no path, no teleport); the "free" came from the trial's own summary script, which never
read a tile's floor bit. The Build's standing-room step is the game's (a floor goes when its tile or the one over it
is full), and the forecast agrees with the build on 87 of the placement's 89 tiles (the other two are filled by the
map's own pieces).

- [Known bugs](../../KNOWN-BUGS.md): KB-115 taken out, being no bug.
- [Findings register](../../research/findings-register.md): F-696; F-579 and F-488 corrected.
- [`test_model_collision.py`](../../tools/bake/tests/test_model_collision.py): a box held over a tile at six heights,
  covering all of it, 40 units or 20, holds which close the tile, including the two played cases.

Checked: `tactical_grid` read of the install's URB_Bar, EXP-191's baked and quick builds and EXP-192's package B at
those tiles; the forecast against package B tile by tile; `run_tests.py bake -k low_overhang`.

Agent use: no change; `mapmaker tactical tile` and `mapmaker asset check` already report those tiles as the build
stores them.

Known gaps: none in the Build; a trial's summaries should read the floor bit (tactical_grid's status does).
