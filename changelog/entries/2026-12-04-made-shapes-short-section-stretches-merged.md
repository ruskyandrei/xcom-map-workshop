### Made shapes: a piece's section drops stretches under a unit, so a carried sweep has no slivers

A game piece's section can hold a stretch a fraction of a unit long: the small scout's dome (SSRoof) has one of 0.27
units at its lip. `fit.carry_on` swept that stretch along the whole path, so every quad along it was a sliver (a
corner under half a degree), which the shape checks list as must be none (G8): 64 of them on the made bow's cap band.

- [make.from_piece](../../tools/shapes/make.py) takes `least` (1 unit unless given): a stretch of the cut shorter than
  that is merged into its neighbour of the same material, the point between them left out and a note said. The
  merged stretch's band runs from the one's far end to the other's, so the texture across keeps the piece's v at its
  ends. The first and last points stay; a short stretch between two materials is kept.
- [fit.carry_on](../../tools/shapes/fit.py) passes its own `least` on (0 keeps every stretch).
- Checked: `test_fit.CarryOn` sweeps a sheet with a 0.25 stretch along 400 units: with `least` 0 it has slivers,
  with the default its profile has a point fewer, no stretch under a unit, no sliver, and its bands still end at the
  piece's v; the shapes suite.
- Found making the made shells plan's stage S8 bow, whose cap band is the dome's section carried along the rims.
