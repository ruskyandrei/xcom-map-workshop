### The asset view's My boxes: a model's own collision boxes added, moved, turned and sized in the Collision view

The asset library's stage C1, item 3. The asset view's Collision fold offers My boxes beside In the file, Boxes, Hulls
and None. In it the fold says the boxes in a line and has Add box (a box a tile across at the model's middle, picked,
the Collision view shown), Start from… (the filled boxes of the cell chosen, or the file's `UCX_`/`UBX_` helpers, as
boxes of the user's own in place of these, one undo step) and the picked box's middle, sides and turn, typed under the
Snap rule, with Duplicate and Delete. In the Collision view (Shift+O) the boxes are drawn over the faint model, the
picked one in the accent colour; they take the same controls as every thing in a view (UI-GUIDELINES.md, section 2):
a click picks one (Ctrl+wheel steps through those under the cursor), a click on nothing or Esc lets go; G the view's
gizmo moves it, R its ring turns it about the up axis (any angle with Snap off, the Snap step with it on), H puts white
handles on its six faces (a face dragged sizes it along its own axis, the opposite face staying), V neither, `[` `]` a
quarter turn, Shift+drag on an arrow a copy, Ctrl+C, Ctrl+X, Ctrl+V (a copy beside the one copied), Delete, Alt+X and
Alt+Y (a turned box turned the other way). Each change is one undo step of the asset's edit, saved with its Save. The
tiles and cover forecast and the fold's notes follow the boxes before any save, from the server's draft of them.

- The page: [asset_boxes.js](../../tools/viewer/web/asset_boxes.js) (new), what is pure about it
  [asset_boxes_rules.js](../../tools/viewer/web/asset_boxes_rules.js) (new); small hooks in
  [asset_view.js](../../tools/viewer/web/asset_view.js), the words in
  [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js), [asset_words.js](../../tools/viewer/web/asset_words.js)
  and [made_models.js](../../tools/viewer/web/made_models.js), the hint line in [hints.js](../../tools/viewer/web/hints.js)
  ([editor_state.js](../../tools/viewer/web/editor_state.js) `assetBoxes`), the fields' style in
  [style.css](../../tools/viewer/web/style.css).
- The server: `POST /assets/models/<id>/collision.json` in [asset_collision_page.py](../../tools/viewer/asset_collision_page.py)
  (new; the draft of the edit's boxes and Start from…, read only), routed in [viewer.py](../../tools/viewer/viewer.py);
  the page record's `collision.boxes`, `helpers` and `most` and a mode own read on a model of another mode in
  [asset_page.py](../../tools/viewer/asset_page.py) (`own_mode`, `tiles_of`).
- Contracts section 27, the [architecture](../../ARCHITECTURE.md) row, [UI-GUIDELINES.md](../../UI-GUIDELINES.md)'s
  list under the controls' table.
- Found in passing and left (not this stage's files): the asset view hides each frame what its parts put in the
  world, so the Wreck view's size handle is not drawn and the stage's sun rings can stay over the map after Close;
  KB-160, F-819. The own boxes' handles and gizmo are kept.

Checked by [asset_boxes_rules_test.mjs](../../tools/viewer/tests/asset_boxes_rules_test.mjs) (a box on the stage at
another size and pivot, a move, a turn, a face's size with the opposite face staying, typed numbers, nothing rounded),
[test_asset_collision_page.py](../../tools/viewer/tests/test_asset_collision_page.py) (the draft's solids, notes and
tiles the same as the saved model's, a refused box said, Start from the filled boxes and the file's helpers at another
size and pivot, one too many said, mode own on a model of another mode) and the browser check
[browser_asset_boxes.py](../../tools/viewer/tests/browser_asset_boxes.py) (`browser_smoke.py --only asset-boxes`, in
`--all`'s models run): a box added, moved Snap off (as dragged) and Snap on (its steps), undone and redone, turned by
the ring Snap off and on and by `]`, sized by a face's handle with the opposite face staying, typed, copied with Shift,
Ctrl+C and Ctrl+V, deleted and undone, picked by a click and let go; the forecast following; saved, reopened, Start
from…; where an install is set, placed on the Bar, built quick and its mesh's body setup read back (two hulls for two
turned boxes).

For agents: the boxes are the record's (`mapmaker asset show` lists them, item 4 adds the command that sets them);
the test hooks `viewer.assetView.boxes` (`info`, `pick`, `boxPoint`, `handlePoint`, `gizmoPoint`, `ringPoint`) and
`viewer.assetView.info().boxes`.
