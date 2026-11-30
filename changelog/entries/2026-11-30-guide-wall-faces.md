### The guide's wall section says what the Faces row does; the row fits the panel (wall sides, stage A)

- [guide.html](../../tools/release/guide/guide.html): the wall's picture's legend has an item for the Faces row
  (the items after it renumbered, 10 to 13), a new paragraph under it says what the row does and when a choice is
  greyed out (`#wall-faces`), and the room's section says its Faces row sets all its walls.
- [shots/made-walls.webp](../../tools/release/guide/shots/made-walls.webp) and
  [shots/texture-mapping.webp](../../tools/release/guide/shots/texture-mapping.webp) retaken: their Wall section now
  has the Faces row. The look picker's picture is kept. [take_shots.py](../../tools/release/guide/take_shots.py)
  marks the row (9) in the wall's picture.
- The row in the panel, found while taking the pictures:
  [made_mapping_wiring.js](../../tools/viewer/web/made_mapping_wiring.js) puts the Texture mapping fold after the
  Faces row (it went after the Look row, above it), and [style.css](../../tools/viewer/web/style.css) keeps the row
  on one line with its choices sharing it and cut short, so its names never widen the panel (they had pushed every
  row of the Wall section past its edge).
- Checked: the `viewer` suite's guide tests; the page photographed where it changed (`guide_tools.py look`); the
  browser checks `wall-faces` and `texture-mapping` again. The last release's zip still has the earlier guide.
