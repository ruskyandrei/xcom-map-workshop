### Shift+Mirror makes copies of per-tile things and leaves the originals

Review finding 6 of the size tool review: with a landing zone, a spawn point or diagonal cover marks picked,
Shift+Alt+X did what Alt+X does. It mirrored the original (a zone facing north turned south) and made no copy, because
the dispatcher that hands Mirror to those views dropped the copy flag.

- [app.js](../../tools/viewer/web/app.js): the per-tile dispatch keeps the copy flag and passes it to the views.
- [diagonal_wiring.js](../../tools/viewer/web/diagonal_wiring.js) `mirrorPicked`: with Shift, the picked marks' copies
  go to their mirrored tiles with mirrored corners and are picked, in one undo step, through the view's own
  `placeMarks`. The copies are refused whole, with the originals left as they were, where a copy would land on a tile
  that has a mark (a picked mark too: a tile has one mark).
- [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `mirrorZone`: with Shift, a copy of the zone made as
  Ctrl+D makes one stands on the zone's own place, facing the mirrored way. It is picked, in one undo step, and the
  hint says to drag it off. Where the mirror doesn't change the zone's facing, no copy is made, since it would be the
  zone again; a Shift+drag that doesn't move makes none either. The hint says so.
- [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) `mirrorSpawn`: with Shift, no copy is made and the
  point stays as it was. The hint gives the reason. Drop-in points are moved, not copied. Every other kind has no
  facing, so mirrored on its own tile its copy would stand on it as it stands.
- The guide's Mirror table ([guide.html](../../tools/release/guide/guide.html)) says what Shift makes of each.
- Checked with the `mirror-tiles` browser check ([browser_size.py](../../tools/viewer/tests/browser_size.py)
  `check_mirror_tiles`) on the Bar:
  - Shift+Alt+X on two marks side by side is refused, with no change and no undo step.
  - On two marks in rows of their own it makes the two copies on the free tiles, picked, with the originals kept, in
    one undo step.
  - On a north- or south-facing zone it makes a copy on the zone facing the other way, picked, with the zone kept, in
    one undo step. Shift+Alt+Y makes none and says why.
  - On a pod it makes none and says why.
- With the dispatch dropping the flag as before, the check failed: the marks were mirrored and not copied. It passes
  after.
- Known gap: the Bar has no drop-in point of its own, so the check reads the drop-in point's hint only on maps that
  have one.
