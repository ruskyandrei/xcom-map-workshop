### A browser check of the asset library, and the fixes it found

[browser_assets.py](../../tools/viewer/tests/browser_assets.py), registered in
[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) as the check `assets` and the `--all` run of the same name
(its server's scratch assets folder starts empty), walks the library's first use on the Bar: the Assets side empty, a
generated `.glb` imported through Import… with what was found listed, the card opened in the asset view, its size
changed by a white handle and its pivot by the view gizmo with Snap off (the drag hint saying so), one undo step each,
the Collision view on and off, Save as revision 2 (the saved size and pivot read back), Place and a click into the
map; where an install is set, the project saved, the Build options window's forecast and a quick Build's measured
box; a rigged file refused with its remedy and the library unchanged; the model deleted from its card and restored.

What it and the look at the work found, fixed here:

- A deleted card's Restore did not show: the Assets side's row for a deleted model lacked its mark
  ([asset_library.js](../../tools/viewer/web/asset_library.js) `rowOf`).
- The Assets side kept the Import card chosen after its models were read; the first model is chosen now, as the mock
  design has it.
- The Build window's measured box named a model by its id: the manifest keeps ids, so the server names its rows from
  the library as it is ([asset_weight.py](../../tools/viewer/asset_weight.py) `names_of`, `measured_box`;
  [builds.py](../../tools/viewer/builds.py) `asset_weight_of`; contracts section 27b).
- A damaged model's banner says the way back (import its file again, or restore an older copy from Deleted), and the
  pivot commands keep a thousandth ([asset_view.js](../../tools/viewer/web/asset_view.js),
  [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js)).
- The asset view's picture sizes stay inside the panel ([style.css](../../tools/viewer/web/style.css)).

**Checked** by `python -B tools/viewer/tests/browser_smoke.py --all --runs assets,models --ports <two test ports>
--scratch <scratch> --cache <cache>` (both passed, the assets run with its quick Build), `test_asset_weight.py`, and the
node tests. An agent runs the same check to verify the library end to end.
