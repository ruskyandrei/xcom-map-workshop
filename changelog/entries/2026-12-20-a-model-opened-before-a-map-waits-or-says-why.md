### A model opened before a map has opened waits for it, or says why it can't open

Fixes KB-193. On a page that started on a map the server lacks (Choose a base map), opening a model from its card on
the Open window's Assets side closed the window and stopped on the page's missing tables (an undefined `meshes`),
leaving the user with no view and no word. A model is drawn from the open map's or prefab's tables, so:

- with none open and none opening, the card's Open keeps the Assets side open, its note saying "A model opens over a
  map or a prefab, and none is open: choose a base map on the Maps side (or start a new prefab), then open the model."
  ([asset_library.js](../../tools/viewer/web/asset_library.js) `opensWhy`, from
  [asset_view.js](../../tools/viewer/web/asset_view.js) `opensWhy` through [map_menu.js](../../tools/viewer/web/map_menu.js)
  and [app.js](../../tools/viewer/web/app.js)'s assets);
- with a map or a prefab still opening, the open waits for it, the hint line saying "Opening the model once <map> has
  opened…", and the model opens then ([asset_view.js](../../tools/viewer/web/asset_view.js) `open`).

**Checked:** the `assets` browser run (headless, on test servers of their own), with a new step: a page on a map the
server lacks, the Assets side chosen from the Maps side's switch, the model's card double-clicked: before the fix the
page threw "Cannot read properties of undefined (reading 'meshes')"; now the window stays with its note and the page
has no error. Then a page on the Bar with its layout held back by the browser: the open says it waits, and once the
layout is let through and the map has opened, the asset view opens on the model.

**For agents:** no agent behaviour changes: `mapmaker shots asset` opens the asset view on a page with a map open (its
`viewer` hooks come with the map), and would now wait for one still opening rather than fail.
