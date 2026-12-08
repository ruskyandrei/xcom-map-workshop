### A Floor that closes its tile is a state of its own, so Floor off on it is saved and built (F-363, KB-70 out)

A piece saved with `bCanStepUpOn` off and `bPathColliding` on (the pier maps' mooring hooks, the no-walk rocks: 6,373
pieces in 100 of the listed maps) is no floor and takes the floor from the tile whose middle is under it. The Flags
group showed its Floor as off, and a Floor off asked of it was dropped as the state it had already, so a copy with
every flag off still closed a tile where it lay over one's middle.

- **The rule:** [piece_flags.py](../../tools/viewer/piece_flags.py) `roles` gives the Floor the state `closed` for it
  (its value still false), so `normalize` keeps a Floor off and `plan` writes `bPathColliding` off; the limit
  `stops-floor` says what the piece does to its tile and what Floor off does. Its twin
  [piece_flags.js](../../tools/viewer/web/piece_flags.js), with the parity cases written again
  ([piece_flag_cases.json](../../tools/viewer/tests/piece_flag_cases.json)). `describe` keeps `off` for it in the
  exports' summary of roles, so no export or library piece is made again.
- **The page:** [flags_panel.js](../../tools/viewer/web/flags_panel.js) shows the row as "off, closes its tile" with
  a dash; a click on it asks Floor off (the next one Floor on), and the chip counts it.
  [selection.js](../../tools/viewer/web/selection.js) reads it as no floor for a ladder's ends.
- **The compiler:** [flag_edits.py](../../tools/editor/flag_edits.py) warns `flags-closes-tile` of a piece with Blocks
  walking off that still closes a tile (a tile's middle under its box, `middles_under`), and counts such a copy as no
  floor.
- **The guide** ([guide.html](../../tools/release/guide/guide.html)) and
  [piece-flags.md](../../research/native/piece-flags.md) say it; F-363 is verified and KB-70 is out of
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md).
- **Checked:** the viewer, editor, node, repo and release suites and the Build's flag tests
  ([test_piece_flags.py](../../tools/viewer/tests/test_piece_flags.py),
  [test_compiler_flags.py](../../tools/editor/tests/test_compiler_flags.py)); the browser check `flags-closes-tile`
  ([browser_editing.py](../../tools/viewer/tests/browser_editing.py)) on the Bar with its neighbours; and one hidden
  run, [EXP-134](../../research/experiments/EXP-134-floor-that-closes-its-tile.md)
  ([exp134_project.py](../../tools/editor/examples/exp134_project.py)): the tile under a copy with no Floor request
  was closed, the one under a copy with Floor off was walked onto, a copy on a tile line closed none.
- **Known gap:** with Floor off the tile is open, but a unit there stands on top of a low piece (42 units up on the
  hook): the piece still collides. A piece meant to be passed at ground level stands on a tile line. The warning's
  count is by the piece's box, so it can name more tiles than a turned piece covers.
