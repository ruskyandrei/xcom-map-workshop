### The asset view draws the sun's shadow from where the sun is now (F-870)

- **What was wrong.** The asset view never asked for the sun's shadow map, which the page draws only when asked (an
  edit of the map asks, and the draw loop asks once a second besides). After the stage's sun was turned (its gizmo,
  the test hooks, `mapmaker shots asset`), its mode changed, another model opened, or the model was sized, moved on
  its pivot or turned, the view drew the model in the old sun's shadow for up to a second. The `asset-light` browser
  check met it now and then: a sun-facing face of its plain box read 0 in the Game look. Since stage L3b (the stage's
  light, 19 December); main has no asset view.
- **The fix.** [The stage light](../../tools/viewer/web/asset_stage_light.js) asks for the sun's shadow when it is set,
  when a model opens, when the model's box changes and whenever the sun or its shadow's frame moves, frame by frame
  (a drag of the sun's rings included); [the asset view](../../tools/viewer/web/asset_view.js) asks when the model it
  draws, its size, its pivot's move or its turn changes. The sun's own shadow mark is cleared by three once it has
  drawn that light's shadow: `viewer.assetView.info().stage.shadows` reads `asked` until then, `drawn` after, `none`
  where the sun casts no shadow.
- **What waits for it.** The check's face reads
  ([`browser_assets.py`](../../tools/viewer/tests/browser_assets.py) `check_live_light`) wait for the Game look's
  shaders and for `shadows` to be no longer `asked`, in place of six frames. The check first puts the sun on the far
  side in the Game look, its shadow drawn, then turns it behind the camera: `shadows` must read `asked` at once, and the
  faces must be lit when read. [`mapmaker shots asset`](../../tools/mapmaking/asset_pictures.py) waits for it before
  each picture but a Source look's.
- **For agents.** `mapmaker shots asset <id>` gives pictures whose shadow is the stage's sun's as set, with no command
  or text changed; an agent driving the page itself reads `viewer.assetView.info().stage.shadows`.
- **Checked.** A probe on a test server: the sun turned from heading 319 to 139 and the frame read six frames later,
  the box's `+x` and `-y` faces read 0 in five runs of five before the fix, 201.1 and 192.0 in every run after it. The
  `asset-light` run three times in a row on the fixed page, all passing; against the unfixed page the changed check
  fails. [The findings register](../../research/findings-register.md): F-870; the
  [contracts](../../research/editor-contracts.md)' asset view test hooks name `shadows`.
- **Known gaps.** No game run (the game draws its own shadows; this is the editor's view only).
