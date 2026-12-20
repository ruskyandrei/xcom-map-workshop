### Leaving the page with a model's edit not saved asks first

Fixes KB-190. A model changed in the asset view over a map or a prefab with no changes of its own was lost without a
question on a reload or a tab closed: the page's unload check read the map's and the prefab's changes, the material
view asked for its own, and the asset view asked only when the model was closed inside the editor. The unload check in
[app.js](../../tools/viewer/web/app.js) now asks too while the model open has edits not saved
([asset_view.js](../../tools/viewer/web/asset_view.js) `unsaved`; a model shown read only never asks), as it does for a
map or a material.

**Checked:** the `assets` browser run (headless, on a test server of its own): with the model's size and pivot changed
over the Bar with no changes, the page's unload event is now held (the browser asks), and after Save it is not. It
failed before the fix.

**For agents:** no agent behaviour changes: the question is the browser's own, before a page is left, and an agent's
`mapmaker` commands do not drive the asset view's unsaved edits.
