### Made ground: a lined-up top keeps every tile middle off its face, crest to past its foot

[land.py](../../tools/shapes/land.py)'s `plateau(align='tiles')` moves a top's outline so that no tile middle lies on
its face. Two faults showed on S8's piece of high ground, a two-level top on a curved outline:

- The old evening of each point's least move left 16 middles on the face of a two-level top, whose band (crest to
  8 past the foot) is over half a tile across. `_align` now first looks for the least moves that clear every point's
  band, neighbours' moves no more than a share of their distance apart (`_even_moves`: a way round the closed ring by
  dynamic programming, the gentlest of `ALIGN_SLOPES` that clears every middle without folding the face). The old
  evening stays as the fallback. A point may move up to `ALIGN_MOST` (three quarters of a tile; S8's high top needed
  58).
- The band starts at the crest itself. A middle on the lip, once the lip drops under the top's level line, reads a
  floor a level lower than the top. Where the lip is sloped, that floor is a ramp tile, and the game joins a ramp tile
  plainly to the tile a level under it beside the face (tile_links' plain step). In S8's first build a soldier walked
  from the ground onto the two-level top that way, which P9 found with the ramp taken out.
- `ALIGN_COLLISION` (4): a lined-up shape is to be recorded with its land collision at this tolerance or less.
  At the default 12 the collision's simplified crest and foot met seven middles that the drawn ones kept off. P9 read
  those tiles as faces at 61 degrees.

Checked by [test_land.py](../../tools/shapes/tests/test_land.py): a curved two-level outline lined up has no middle
off its crest and no fold; a middle on the lip is on the face; one inside the crest is on the top. S8's high top
(moved 58 at most, 20 on average) and its terrace are clear, and P9 finds no way up but the ramp in the rebuilt map.
Shapes suite run.

Known gaps:
- Whether a two-level face can be cleared still depends on its band's width against the lattice. A face running 20
  from 10 to 90 per cent of its drop, with a lip of 6, left 9 middles on S8's outline; 16 with a lip of 4 left none.
- The collision's crest still strays up to its tolerance inside the drawn one. Three of S8's top tiles, 1 to 2
  inside the drawn crest, stand on the collision's simplified lip: floors at 127 to 128 sloped 28 degrees, on the
  top's level (no way up), with no cover (P11). A band from 4 inside the crest would keep them off, but on S8's high
  top it was too wide to clear (8 to 15 middles left).
