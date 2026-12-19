### The Wreck view's wreck asks for the sun's shadow too (F-870)

F-870's fix (the asset view asks for the sun's shadow map when the model under the sun changes) compared the model's
group, its pose and the turn. Stage B2, merged since, draws a model's wreck in the Wreck view: the wreck shown, the
whole model hidden or faint, and the wreck's offset moved by the view's gizmo. Those changed what casts the shadow
without changing that comparison, so the view drew the old shadow for up to a second again.

[The asset view](../../tools/viewer/web/asset_view.js) now compares what casts the shadow as drawn: each visible mesh
under the stage's turn that casts one, the poses of the model's and the wreck's groups, and the turn, after the
Breaking section's frame has placed the wreck. [The stage light](../../tools/viewer/web/asset_stage_light.js)'s ask
marks the renderer as well as the sun, so the frame in which the change is seen draws the new shadow.

Checked: the `breaking`, `assets` and `asset-light` browser runs pass on the branch with B2 merged; `node --check`
and `web_names.py` on the two files (one older finding left: `asset_view.js` imports `./asset_api.js` twice, since
stage L3b). For agents: `mapmaker shots asset <id> --wreck` waits for `info().stage.shadows` as every other picture
but the Source look's does.
