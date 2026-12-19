### The Open window's line under the chips is each chip's own, and the asset view's charts line is short

Words the asset library's closing review found:

- **The Open window's Assets side** said how a model is placed and imported under every chip, the Materials and Looks
  chips among them. The line under the chips is now each chip's own: how what it shows is used and how one is made
  (`placeWords`, [asset_words.js](../../tools/viewer/web/asset_words.js), set by
  [asset_library.js](../../tools/viewer/web/asset_library.js) through [map_menu.js](../../tools/viewer/web/map_menu.js)).
- **The asset view's Light section** gave the light charts in one long sentence that said again what the Notes say.
  It is now one short line ("Light charts: the Build's (its own passed over)"), the reason whole in its tip and in the
  light chip's (`chartsLine` and `chartsTip`, [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js)).
- **The look picker's count line** ("687 of 685 faces of looks", Yours counted in) was not seen again in this tree:
  the line counts Yours apart from the game's looks or faces ([look_picker.js](../../tools/viewer/web/look_picker.js)
  `progress`). The `looks` browser run now reads it in both pickers, the Look row's and a face's Choose…, and holds
  Yours to the saved cards and the game's to the rest ([browser_saved_looks.py](../../tools/viewer/tests/browser_saved_looks.py)).

Checked with the node tests `asset_words_test.mjs` (each chip's line, no model's words under Materials or Looks) and
`asset_view_test.mjs` (the short lines under 64 characters, the tips whole), and the `looks` browser run (the Looks
chip's line on the page; the count lines in both pickers).

Agent use: none changes: the words are the page's; `mapmaker asset show <id>` says the light charts and why in its
notes as before.
