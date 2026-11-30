### A made wall's Faces row shows pictures of the wall's two faces, not material names

The Faces row's choices were named after each side's material, which a 300-pixel panel cut to "Pub Base…" and
"Rest Inte…". Of four mock designs (pictures, a list, a line for each face, swatches in the view) the pictures were
chosen: each choice is now the wall seen end on, a chip for each of its two faces, each chip the swatches of the
face's materials stacked as its storeys are (hatched where a side has only trims). The tooltips are short: "Two-sided",
"Both faces: Pub Base INTA Full / Brick Dark Red Dark Grey", and on a choice the wall is too thin for, "Needs the wall
45.1 thick (it is 33.5)". The hint after a click repeats the tooltip's first line.

- [tools/viewer/web/walls.js](../../tools/viewer/web/walls.js): `faceChoices` gives each choice the side each face
  shows, the sides' face slots and its short title.
- [tools/viewer/web/made_panel.js](../../tools/viewer/web/made_panel.js): `facesRow` draws the chips from the
  piece's own materials (`faceChip`, `swatchUrl`), again only when they change; the Room section the same.
- [tools/viewer/viewer.py](../../tools/viewer/viewer.py) and [texture.py](../../tools/viewer/texture.py): a texture
  the export wrote (DDS or PNG) is served as a 64-pixel swatch at `<its file>.swatch.png` (`swatch_png`), made when
  first asked for and kept beside it.
- [style.css](../../tools/viewer/web/style.css): the chips (`.facepair`, `.facechip`), in place of the names' rules.
- [guide.html](../../tools/release/guide/guide.html): the legend's item 9 and the Faces paragraph say what the
  pictures are; [made-walls.webp](../../tools/release/guide/shots/made-walls.webp) and
  [texture-mapping.webp](../../tools/release/guide/shots/texture-mapping.webp) retaken.
- Tests: [walls_test.mjs](../../tools/viewer/tests/walls_test.mjs),
  [test_texture_dds.py](../../tools/viewer/tests/test_texture_dds.py) (a swatch of a DDS and of a PNG), the browser
  check `wall-faces` ([browser_walls.py](../../tools/viewer/tests/browser_walls.py): the ice cream shop's wall given
  its look, its chips' swatches, one fetched as a PNG; the UFO wall's hatched chips and short titles).
- Checked: the `node`, `viewer`, `repo` and `release` suites; the browser check `wall-faces` on a test server; the
  row looked at on the three EXP-109 walls.
