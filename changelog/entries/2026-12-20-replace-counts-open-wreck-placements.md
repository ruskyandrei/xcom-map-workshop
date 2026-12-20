### Replace in the Import window counts what is open that uses a model as its wreck

Fixes KB-195, taken out of [Known bugs](../../KNOWN-BUGS.md). In the Import window, Replace on a bundle's model in
conflict with one of the library counted "placements in what is open" by the model's own placements alone: an open,
unsaved map or prefab placing a model that leaves the conflicting one as its wreck was not counted, so the note could
say nothing open places it.

- [model_wiring.js](../../tools/viewer/web/model_wiring.js) `usesHere`: the placements in what is open that use a
  model, placing it or placing a model whose record leaves it as its wreck. It reads what the page already holds, the
  page records of the placed models (each read as its placement is drawn, and read again when the asset view saves
  it), so the window asks the server nothing more. `placements` stays the model's own placements, which the Models
  tab, a card's "here" and a delete's words count.
- The rule is [asset_breaks_rules.js](../../tools/viewer/web/asset_breaks_rules.js) `usesOf`, and the server's count of
  saved work is now the pure [asset_exchange.py](../../tools/viewer/asset_exchange.py) `users_among` over the library's
  records; both are held to the new `uses` cases of [break_cases.json](../../tools/viewer/tests/break_cases.json).
- [map_menu.js](../../tools/viewer/web/map_menu.js) gives the Import window `usesHere`
  ([app.js](../../tools/viewer/web/app.js) passes it through); the window's notes say so
  ([asset_import.js](../../tools/viewer/web/asset_import.js)). [ARCHITECTURE.md](../../ARCHITECTURE.md) and the
  contracts ([editor-contracts.md](../../research/editor-contracts.md), a bundle's model conflict) say where it lives.

Checked with the new [model_wiring_test.mjs](../../tools/viewer/tests/model_wiring_test.mjs) on the real wiring (two
placed carts leaving a wreck placed nowhere of its own: the wreck used twice, placed never; a placement whose record is
not read yet counted once it is), which failed before the fix with no count through wrecks; the cases in
`asset_breaks_rules_test.mjs` and `test_bundle_replace_uses.py`; and the browser run `assets`
([browser_assets.py](../../tools/viewer/tests/browser_assets.py) `check_wreck_placed`): in a second library a cart set to
leave the conflicting crate as its wreck is placed on the Bar and not saved, and the crate's Replace note says
"Replacing it changes 1 placement in what is open", where with the window's old count it said "Nothing open or saved
places it" (run both ways).

Known gap: a material's Replace shows no note at all, of saved work or of what is open; recorded as KB-207 in
[Known bugs](../../KNOWN-BUGS.md).

Agent use: an agent imports bundles with `mapmaker asset import <bundle.zip> --preview`, whose `data.plan` gives each
conflict's `uses` for saved work (counted through wrecks since KB-180's fix); what is open in the editor is the user's
page alone, which no `mapmaker` command reads, so its commands, help and skill are unchanged.
