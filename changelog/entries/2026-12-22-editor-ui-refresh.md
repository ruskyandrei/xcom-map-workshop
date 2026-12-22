### Streamline the editor and show project size before Build and Play

- Updated the [workspace and dialogs](../../tools/viewer/web/index.html) and [shared styling](../../tools/viewer/web/style.css).
  Kept the primary task visible, grouped related controls and kept short readouts inline. Used a second pane for work
  such as checking batch choices against a project list. The [panel controls](../../tools/viewer/web/panel_layout.js)
  switch between Add and the selection in narrow windows without clearing either. [Add and Open](../../tools/viewer/web/library_controls.js)
  share file actions, filter summaries and favourites. Updated the [guide](../../tools/release/guide/guide.html),
  [first steps](../../tools/release/GETTING-STARTED.md) and [module index](../../ARCHITECTURE.md).
- Kept axis colours and editable values in the [piece panel](../../tools/viewer/web/selection.js). Added
  [light, brush and sound diagrams](../../tools/viewer/web/panel_graphics.js), wall face swatches, a Skyranger
  locator and clearer patch totals. Switching [wall faces](../../tools/viewer/web/zone_rows_wiring.js) follows
  a picked material target. Gave each [starter ground](../../tools/viewer/web/starter_ground.js) undo step its
  explicit existing caption so the log name check can verify it.
- The [project manager](../../tools/viewer/web/manager.js) keeps matching folder selections, visible rows and
  whole folders distinct, counts hidden and ineligible entries and retains publish options between tasks.
  [Build and Play](../../tools/viewer/web/build_play.js) share [size charts](../../tools/viewer/web/weight_box.js)
  with the measured revision, estimated custom content on disk and in memory, and an asset breakdown.
  The [map catalogue](../../tools/viewer/catalogue.py) supplies the original map's package size where known.
- A separate reviewer inspected all 88 design references against the implementation. The review covered
  59 live paths and 29 using fixtures, with additional visual inspection for states outside those paths.
  Checked widths of 1280, 1024 and 800 pixels, short windows, pointer and keyboard. Rechecked fixes for
  focus and Escape in Draw and the header menus, inspector scroll position, filtered folders, labels and
  hint overlap, EXALT rows, damage and shared model actions, lightmap dimensions and missing install details.
  Screenshots and review notes stay private.
- Targeted checks included the [graphics](../../tools/viewer/tests/panel_graphics_test.mjs),
  [size](../../tools/viewer/tests/build_summary_test.mjs) and [folder rules](../../tools/viewer/tests/project_folders_test.mjs),
  JavaScript names, viewer, guide, release and repository checks. Browser runs covered selection, transforms,
  views, painting, undo, materials, model reimport, prefab editing, a scratch quick build, new maps, project
  and pack workflows and dry Play with a disposable game folder. Progress and exceptional states used
  intercepted responses. No live game, campaign installation or lighting bake was tested. Some guide
  screenshots still show the earlier controls.
- This changes presentation and navigation. Map edits, permissions, build formats and agent commands stay the
  same. The installed [map-making skill](../../tools/mapmaking/skill/SKILL.md) points to
  `mapmaker check size <key>` for measured sizes and `mapmaker check size <key> --forecast` for estimates.
  The mapmaking tests for reading the manifest and forecasting a model placement passed.
