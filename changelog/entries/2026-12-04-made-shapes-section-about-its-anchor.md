### Made shapes: a section carried on stands about the point given, so the made part lies on the piece

`make.from_piece` cut a game piece and laid its section about the point of the cut nearest the anchor it was given,
though its notes said the profile's origin stands at the anchor. Where the anchor lies off the cut, as a ridge point
given beside a roof edge's rounded top does (the abductor's roof edge has no point at its ridge: its top runs from
(-0.8, 165.9) to (-7.0, 169.9)), a sweep along a path through the anchor laid the whole made part that far off the
piece. Under 4 units nothing said so. The first made Claw bow's vault stood 2.8 over the game's eaves and 2.6 in
from them; the second pair of eyes saw a bright line between its roof and the walls in three pictures.

- [make.from_piece](../../tools/shapes/make.py) lays the profile about the anchor itself (its place in the plane),
  wherever it lies on or off the cut; the cut's chain nearest it is still the one taken, and `anchor` in the result is
  still that chain's point. A section given no anchor is laid as before. [fit.carry_on](../../tools/shapes/fit.py)
  takes it through `from_piece`, so a path through the edge point given carries the piece on exactly.
- Checked: `test_fit.CarryOn.test_an_edge_point_off_the_section_keeps_the_made_part_on_the_piece`: a point 3 over a
  vault's crown, a path through it, and the made part lies on the vault's circle (it fails with the change turned
  off, the part 3 over it); the shapes suite.
- Found making the made shells plan's stage S8 bow a second time.
