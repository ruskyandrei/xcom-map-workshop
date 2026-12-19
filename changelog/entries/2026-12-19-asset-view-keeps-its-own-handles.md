### The asset view draws the Wreck view's size handle, and the stage's sun goes with the model it lit

In the asset view, Size (H) in the Wreck view said to drag a white handle that was never drawn, and the stage's sun
picked when a model was closed left its two rings over the map (KB-160, F-819). Each frame the view put aside every
thing in the world but a short list of its own, which left out the wreck's handle and the stage light's markers and
gizmos.

- [asset_view.js](../../tools/viewer/web/asset_view.js): what the view keeps is everything it and its parts add to the
  world as they are made, so each part shows and hides its own; the map's things are put aside round them as before.
- Test hooks: [asset_wreck_view.js](../../tools/viewer/web/asset_wreck_view.js)'s `info().handleShown` and
  [asset_stage_light.js](../../tools/viewer/web/asset_stage_light.js)'s `shown()` (its markers, rings and arrows).
- The browser runs [browser_breaking.py](../../tools/viewer/tests/browser_breaking.py) (the handle drawn while
  sizing) and [browser_assets.py](../../tools/viewer/tests/browser_assets.py) (the sun's marker and rings drawn when
  picked; nothing of it left when the model is closed with the sun picked).

KB-160 is fixed and taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md); F-819 in the
[findings register](../../research/findings-register.md).

Checked with the `asset-light` and `breaking` browser runs, both failing before the fix and passing after it.

Agent use: none changes; `mapmaker shots asset <id> --wreck` hides the handles for its pictures as before.
