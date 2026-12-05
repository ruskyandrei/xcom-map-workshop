### The EXALT plan's runs R2 and R3 prepared

- [exp55_project.py](../../tools/editor/examples/exp55_project.py) writes EXP-55's project at today's schema (the store
  refused the schema 1 it wrote on 15 November) and takes `--projects` and `--builds` for a scratch store, which a
  test server's Play in game reads for a hidden run. EXP-55's
  [notes](../../research/experiments/EXP-55-moved-capture-point.md) have a status and a "What to look at" for a
  hidden run: its first status (not playable under LWR, played by hand with `--try-mission-lines`) was out of date
  since plays of EXALT kinds have saving on.
- [exp124_project.py](../../tools/editor/examples/exp124_project.py) (new) makes run R3's project: Liquor Store's
  covert extraction with radar array 2 moved five tiles and the covert operative's point moved from its roof to the
  ground, each to the nearest place whose block of tiles has floor and no piece filling it.

Checked: both projects compile with no warning and quick-build (the capture point's tiles rebuilt; the array's move
seeds no tiles, see below). Known gap, for R3 to show: the radar array's meshes come from its class's defaults in the
game's own script package, not from the level, so the Build reads no mesh on it and rebuilds no tile under its old or
new place, while the base map has the array's tile column (two levels) saved as filled.
