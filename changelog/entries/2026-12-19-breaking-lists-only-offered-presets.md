### The Breaking section lists only the presets the editor offers

The asset view's Breaking section ([asset_breaking.js](../../tools/viewer/web/asset_breaking.js), rules in
[asset_breaks_rules.js](../../tools/viewer/web/asset_breaks_rules.js)) named the effect and blast presets it does not
offer on lines of their own, as waiting on a game run or failed in one. What the editor ships is usable, and what it
does not offer is simply not there, so those lines are gone:

- The Effect and Blast choices list only the presets `break_presets.offered` gives, and a kind none of whose presets is
  offered has no row at all (`presetLists`, `presetRowShown`). The table alone decides: a preset switched on there is
  listed with no other change, as the shared cases `presets` in [break_cases.json](../../tools/viewer/tests/break_cases.json)
  hold on both sides.
- A record that already names a preset this editor does not offer (made by a newer editor, or by the map maker's trial
  switch) shows that name in its own row, greyed, with what the Build does with it ("the Build leaves it out, and the
  model breaks without it": `leftOutWords`), and can be changed to an offered one or None there. That row is the only
  place such a name appears: the section's head, a placement's Model section ([model_wreck.js](../../tools/viewer/web/model_wreck.js),
  `placedWords`), its ring and Play leave it out, as the Build does.
- The editor's own words of a break ([asset_breaks.py](../../tools/viewer/asset_breaks.py) `describe(..., page=True)`,
  the page records' `breaksWords` from [asset_page.py](../../tools/viewer/asset_page.py) and the draft's `words` from
  [asset_break_page.py](../../tools/viewer/asset_break_page.py)) say what the Build makes and leave such a preset out;
  the Durability row's note reads them. `mapmaker asset show` and its help still say which presets exist and which are
  offered. The route's preset rows no longer carry `status` and `statusWords`, which only those lines read.
- With materials made from pictures in the library, the wreck's pop-over still lists models alone: a material is never
  a wreck, and a record naming one meets the store's own word for a wreck the library lacks.
- Contracts section 27h ([editor-contracts.md](../../research/editor-contracts.md)) says so.

Checked: the node suite's [asset_breaks_rules_test.mjs](../../tools/viewer/tests/asset_breaks_rules_test.mjs) (the
shared preset cases, the left-out words, the head and a placement's words leaving such a preset out), the viewer
suite's [test_asset_break_page.py](../../tools/viewer/tests/test_asset_break_page.py) (the same cases through the
route's rows, no status in a row, a material never a wreck, the draft's words) and
[test_asset_breaks.py](../../tools/viewer/tests/test_asset_breaks.py) (the page's words beside `mapmaker asset show`'s),
and the browser check [browser_breaking.py](../../tools/viewer/tests/browser_breaking.py): only the offered presets
listed, nothing else named or said to wait, no Effect row while no effect is offered, a record naming one not offered
shown in its row alone and changed to None, the pop-over's cards the library's models only.

Agent use: none changes; an agent reads which presets exist and which are offered with `mapmaker asset show` as
before, and the page's hooks (`viewer.assetView.info().breaking.choices`) give each row's `offered`.
