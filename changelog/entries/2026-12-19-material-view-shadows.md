### The material view asks for the sun's shadow over its samples, and its check builds where its server has an install

After the asset view's sweep (the stage asks for the sun's shadow map when what is under it changes, F-870), the
material view does the same when its samples are drawn in a material
([material_view.js](../../tools/viewer/web/material_view.js)), and its `info()` gives `shadows` (`asked` until a
frame has drawn it); `mapmaker shots asset <material id>` waits for it as well as for the samples
([material_shots.py](../../tools/mapmaking/material_shots.py)). The `material-view` browser check
([browser_material_view.py](../../tools/viewer/tests/browser_material_view.py)) now asks its server whether it has a
game install before its quick Build (the check's own process may read a scratch settings file under `--all`), as the
models check does. [asset_view.js](../../tools/viewer/web/asset_view.js)'s two imports of `asset_api.js` are one.

Checked: the `material-view` run of `browser_smoke.py --all` on a fresh test server (its quick Build read back), the
node and repo suites, the mapmaking suite's `test_asset_pictures`.

Agent use: `mapmaker shots asset <material id>`'s pictures wait for the sun's shadow; nothing else changed.
