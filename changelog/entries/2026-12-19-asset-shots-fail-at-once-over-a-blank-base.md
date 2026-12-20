### `mapmaker shots asset` in a workspace begun with `mapmaker blank` says what to prepare at once

In a fresh workspace whose only prepared map was `mapmaker blank`'s new map, `mapmaker shots asset <id>` chose that
map's blank base to open beneath the asset; the editor opens a blank base only with its project, so the page showed
its Open window ("No map called NMap_… is listed. Choose one.") and the command waited up to its 15-minute open
limit. Reproduced in a `mapmaker init` workspace on a scratch cache: `mapmaker blank`, `mapmaker asset import`, then
`shots asset` hung until stopped.

- [asset_pictures.py](../../tools/mapmaking/asset_pictures.py) `chosen_map`: a blank base is never chosen; with none
  else prepared it stops at once ("no map is prepared in this workspace but a new map's blank base…", next
  `mapmaker prepare CB2_MP_Blank`), and one asked for with `--map` is refused with why (`blank-base`).
- [page_runner.py](../../tools/mapmaking/page_runner.py) `READY`: a page that asks for another map instead of
  opening the one named (its Open window over the loading screen with a warning) ends the wait at once, with the
  page's words, for every command that opens a page; a first open that prepares the map is still waited for.
- The skill's [models.md](../../tools/mapmaking/skill/references/models.md) says to prepare the blank stage first in
  such a workspace.

Checked with the mapmaking suite's `test_asset_pictures` (the chooser and `READY` run in node on a page asking for a
map; both failing before the fix) and in that workspace: the command now stops in a second with the remedy, and with
the old chooser and the new `READY` in under four seconds with the page's words; after `mapmaker prepare
CB2_MP_Blank`, a model's and a material's pictures are taken.

Agent use: `mapmaker shots asset <id>` answers `not-prepared` or `blank-base` with its next command, and any command
that opens a page answers `map-asked` where the page asks for a map.
