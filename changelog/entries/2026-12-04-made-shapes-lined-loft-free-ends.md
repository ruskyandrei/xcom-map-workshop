### Made shapes: a lined loft keeps its thickness at a free section and no longer folds

A loft's free section placed each point of the surface made there by its (u, v): its own point where it is one, else
the place along its nearest stretch (for a point an opening adds). A lining's points are neither, so the lining was
laid back on the surface at every free section. A lined loft from one hull to another (free sections at both ends, a
planar one between) ran its lining from 12 behind at the planar section out to the surface at each end, and folded
through it: lined in place of two-sided, the UFO mock C's two spans folded in 279 pairs of faces (G8). Its shell
collision had the same fault in another form: the corners behind a free section stood on the plane through the
section's middle, not behind its own points.

- A free section sets each lining point off the place of the line's point it lies behind (the lining's twin), as far
  as it stands in (u, v), on the section's plane, so the lining keeps its thickness inside the surface there as at a
  planar section ([made_shell_loft.py](../../tools/bake/made_shell_loft.py): `_free_placer`, given the twins by the
  loft). Its shell collision sets its corners behind off the section's own points the same way. Planar sections are
  made as before, byte for byte.
- Checked: `test_made_shell_parts.FreeSections.test_lined_with_free_ends_it_keeps_its_thickness_and_does_not_fold`: a
  lined loft with free sections at both ends and a planar one between is closed, no two of its faces cross, its
  lining stands 12 behind the surface at all three sections, and its collision's corners behind the free sections'
  points stand 12 from them (it fails with the change taken out: three pairs of faces cross); mock C's spans lined
  fold in no pair of faces (the pairs of its two walls meeting are as they were drawn two-sided); the bake suite.
- Found making the made shells mocks (the crescent UFO plan's stage U0).
