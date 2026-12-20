### The asset view's save waits for the Bake preview's looks, and asks none until it has ended

The `material-view` browser run failed now and then on a refused `POST /assets/bakes` (409 "The model was saved again
since the page read it"). The asset view asks the server for a kept Bake preview of a model (a look) as it opens it;
opened and renamed at once, that look of revision 1 could still be in flight when the rename was sent, and reached the
server after revision 2 was saved. The server's refusal is right and the page looked again, but the browser logs every
refused request. The save's guard stopped only the looks not yet asked (F-971 in the
[findings register](../../research/findings-register.md)).

- [asset_bake.js](../../tools/viewer/web/asset_bake.js): it keeps the looks in flight; `saving()` answers once they are
  answered and holds back every look until `saved()`, which asks the one held back of the model as the view has it
  then; the dock's Bake preview pressed during a save starts once it has ended, of the revision it gave.
- [asset_view.js](../../tools/viewer/web/asset_view.js) `save` sends the model only after `bake.saving()` has answered,
  and ends it with `bake.saved()` whether it saved or not.
- The contracts' Bake preview section says so ([editor-contracts.md](../../research/editor-contracts.md)); the
  server's refusal is unchanged.

Checked with the new [asset_bake_test.mjs](../../tools/viewer/tests/asset_bake_test.mjs) on the real module (a look
held in flight: the save is not sent until it is answered; an edit's look and a Bake preview pressed during the save
wait, then go of revision 2; a save that fails lets looks be asked again), which failed without the change; and the
`material-view` browser run's `check_model_typed`, which now holds the look asked as the model opens until the
rename's save has been answered (or 3 s), so the old order is met every time: without the change its looks answered
409 and 200, with it 200 and 200. Of five runs of it alone with the change none met a 409; one failed earlier, on a
fold of the model's panel drawn shut by a redraw (F-972, fixed in the next change).

Agent use: none changes. `mapmaker shots asset <id> --baked` opens a model in a page and presses its Bake preview,
and that page saves nothing, so it never waits for a save.
