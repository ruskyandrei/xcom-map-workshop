### A sized van's cutaway is sized with it

A van copied as one assembly takes its own building and floor volumes along: they give it its cutaway. The copy
tool carried the volumes' places by the van's move but cloned them at their old size and the right way round. So
URB_Bar's delivery van doubled about its cab kept floor volumes of 284 × 184 × 236 units instead of 568 × 368 × 472,
and the cutaway covered the wrong part of the larger van. A mirrored van's volumes kept their brushes on the old side
of their pivots, since the brushes do not centre there.

- [native_copy.py](../../tools/bake/native_copy.py) `moved_volume` carries a volume by the van's whole move, its
  size and mirror included (`carried`). The volume keeps the turn `moved_pose` gives it. Its Location and
  DrawScale3D lay its brush over the brush's carried corners (`volume_fit`, `volume_pose`'s rule in the volume's
  own turned axes), so the clone's world box is the donor's carried.
  - Under quarter turns and mirrors a box stays a box. A mirror is laid as the same box with positive scales.
  - A size that slants a box off the volume's own axes cannot be saved as a volume's place, turn and scale. That
    happens with an uneven size of a van whose volumes are turned off its parts' axes by other than a quarter turn,
    a pose the editor's pose rule already warns of. The clone then takes the box in its own axes that holds the
    slanted one.
  - A van that is not sized still gets the place and turn it got before.
- `clone_copies` writes them, and the van's record gives each sized volume's `drawScale3D`.
- Section 19 of [research/editor-contracts.md](../../research/editor-contracts.md) says what goes with a sized copy:
  a van's volumes, and the parts a copy lists in AffectedChildren (the change before this one).

Checked:
- [test_sized_copies.py](../../tools/bake/tests/test_sized_copies.py) `SizedVan` builds two copies of the
  seven-part delivery van: one doubled about its cab, and one mirrored front to back, stretched and turned a
  quarter.
  - Each copy's building and two floor volumes stand over their donors' corners carried by the van's matrix, with
    positive scales.
  - The doubled van's floor volumes are 568 × 368 × 472 and its building 600 × 400 × 968.
  - Before the fix the volumes kept their old boxes.
- `Pure.test_a_volume_is_laid_over_its_carried_corners` checks `volume_fit` with numbers: a mirror, size and turn
  laid as the same box; with no mirror, the pivot carried; a slanted box held by the fitted one.
- The bake suite's van, car-parts, sized, ladder and archetype tests.
- The full bake suite (1,113 tests) after this fix and the two before it (the sized ladder's lights, the linked
  parts).

Gaps: no van of the install stands turned off its volumes' axes, so the slanted case is checked with numbers only.
Not seen in the game.
