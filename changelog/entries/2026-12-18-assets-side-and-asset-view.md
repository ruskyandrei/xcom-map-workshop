### The Assets side, Import a model and the asset view, with what the user's assets add to a map

The editor can now do everything a user does with the library itself (asset library plan, stage L2a, its second part;
the designs chosen from the mock designs: 1A, 2A with two things of 2C, and 4B):

- **The Open window's Assets side** ([asset_library.js](../../tools/viewer/web/asset_library.js), made by
  [map_menu.js](../../tools/viewer/web/map_menu.js)): a third side beside Maps and Prefabs, the Map menu's third button
  **An asset…**. Cards like the Prefabs side's, each with its picture drawn by the page, its size, triangles, what it
  adds to a map (on disk, and about how much memory in the game) and how many placements the open map has; the find
  box and the chips (All, Models, Materials, Favourites, In this map, Deleted); Rename, Duplicate and Delete under the
  cards (Delete says how many placements of the open map it leaves as boxes), Restore for a deleted one; Import… and a
  drop zone over the side while a file is dragged. The Add panel's Models scope has **All assets…**, and its stars are
  the library's favourites now ([models_tab.js](../../tools/viewer/web/models_tab.js)). A missing model's panel offers
  **Restore** where the library keeps its deleted copy, and **Import…** ([model_panel.js](../../tools/viewer/web/model_panel.js)).
- **Import a model** ([asset_import.js](../../tools/viewer/web/asset_import.js)): the chosen or dropped `.glb` uploaded
  with its progress and Cancel, checked, and what was found listed (size, triangles, materials, collision, light,
  what was left out) with name and tags to edit; or the refusal, its place in the file and its remedy, with **How to
  export from Blender** and **Choose another file…**. Cancel or a refusal leaves nothing behind.
- **The asset view** ([asset_view.js](../../tools/viewer/web/asset_view.js), its pure rules
  [asset_view_rules.js](../../tools/viewer/web/asset_view_rules.js)): a model opens as a document over the map or
  prefab, the header reading **Model · <name>**; the map comes back on Close with its selection, camera and unsaved
  work. The model stands alone on a floor of tiles with a soldier's outline; **Size** (H) puts white handles on it
  (one factor, 0.01 to 100, about its pivot) and **Move** (G) drags the model on its pivot with the view gizmo, both
  under Snap (Snap off: continuous); the panel's commands put the pivot on the ground, at the box's corner, the middle of
  its foot or front edge, or the file's origin. The **Collision** view (Shift+O, a row of the Views list) draws its
  collision solids; the mode choice lists the modes the server says the Build makes. The panel's folds: size and
  pivot, materials (each texture's pictures and what each size costs in memory), collision, flags, light, weight and
  notes. The header's Model menu: Save (Ctrl+S), Save as new…, Close (asking about unsaved changes); **Place** goes
  back and puts the model on the pointer. A model saved elsewhere since answers Save with **Overwrite it with this** or
  **Open the saved one**; a newer editor's opens read only and says why. Its undo steps are its own.
- **What the user's assets add to a map** ([weight_box.js](../../tools/viewer/web/weight_box.js)): the Build options
  window shows the forecast for a project or prefab that places models (both figures, the bar of pictures, meshes and
  light, the three heaviest and All N…), and the Build window the measured box of the built map (its share of the map,
  the change since the last build, every asset). Past the provisional limit the box names the heaviest asset, its
  cheapest remedy and a button that opens it. It never blocks a Build.
- The server adds to a model's page record the roles a placement takes before the asset's own flags (`roleDefaults`)
  and to one asset's weight its disk by kind (`disks`): [asset_page.py](../../tools/viewer/asset_page.py),
  [asset_weight.py](../../tools/viewer/asset_weight.py), [contracts](../../research/editor-contracts.md) sections 27
  and 27b. The guide's lines naming the Open window's sides name the third
  ([guide.html](../../tools/release/guide/guide.html)); its sections with pictures come with the guide's next update.

**Finding and checking it.** A user finds it under the Map menu's **An asset…**, the Add panel's Models **All
assets…**, and the Build options window. An agent drives it through the test hooks `viewer.assetView` (`open(id)`,
`info()`, `handlePoint(key)`, `gizmoPoint()`, `save()`, `undo(back)`) and `viewer.assetWindow`, and reads the same
records through the routes of contracts sections 27a and 27b (`mapmaker asset ... --editor` is a later stage). Checked
by `asset_view_test.mjs` and `asset_words_test.mjs` (the pure rules and words), `test_asset_page.py` and
`test_asset_weight.py`, and on a test server in a headless browser: a generated model imported through the window,
opened, sized by a handle with Snap off (a factor of 1.36285 kept), saved as revision 2, placed twice in the Bar from
Place, the project saved, its Build options showing the forecast and a quick Build showing the measured box.

**Known gaps.** The Collision view draws the model's solids over it without making the model faint. The measured
box's bar is of memory, so it has no segment for the game's own map (whose size is said in words). Light per placement
is known only after a baked Build. Bake preview, the Source look, reimport, export and materials from pictures are
later stages.
