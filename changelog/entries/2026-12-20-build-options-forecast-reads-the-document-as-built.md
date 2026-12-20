### The Build options forecast weighs the document as the Build reads it

Fixes KB-194. The Build options window's forecast of what the user's assets add was asked of a document of the drawn
models alone, under their scene ids: a project whose only assets were materials from pictures on made pieces got no
forecast, a placement built broken was counted whole, the map was not named, and no placement's light was found in the
last build, whose rows go by the records' own ids. And even given a placement built broken, the forecast counted the
materials of its whole model's slots and not those of its wreck's.

- The page sends the document on screen as the Build reads it
  ([weight_request.js](../../tools/viewer/web/weight_request.js), new and pure: `weightDocument`, `weighs`): every
  model placement and made piece of the project, those it carries for a map the install lacks too, each with its
  record's own id and its state, and the map; a prefab's pieces in the builder. It asks only where the document places
  a model or a made piece names a material from pictures
  ([build_play.js](../../tools/viewer/web/build_play.js) `weightForecast`; [app.js](../../tools/viewer/web/app.js)
  `weightRecords` in place of `modelDocument`).
- The forecast counts the materials from pictures of the models the Build makes: its whole placements', their breaks'
  wrecks' and the wrecks' of those built broken, never a model built broken alone
  ([asset_weight.py](../../tools/viewer/asset_weight.py) `forecast_box`,
  [material_weight.py](../../tools/viewer/material_weight.py) `named`'s `models`).
- [The contracts](../../research/editor-contracts.md) section 27b and [ARCHITECTURE.md](../../ARCHITECTURE.md)'s table.

**Checked:** `viewer -k weight` (new: a placement built broken of a model whose slot is bound to one material and whose
wreck's to another counts the wreck's alone, through `forecast_box` and the route `POST /assets/weight`; it counted the
whole model's before), `weight_request_test.mjs` (new: the records' own ids and states, the map, a document with only a
material from pictures on a made wall weighed), and the `assets` browser run (headless, its own test servers, an
install set): after a quick Build, Build options asked again sends the placement's own record id and the map, and the
forecast takes its light from that build (`light.known` 1, `left` 0); before the fix it sent the scene id
`added:<uuid>` and no map.

**For agents:** `mapmaker check size` does not share this code: it reads the built package's measured `assetWeight`
from its manifest and never forecasts, so its figures are unchanged. `mapmaker asset show <id>` forecasts one placement
(`asset_weight.forecast`), which this does not change. An agent asking the editor's `POST /assets/weight` gets the
corrected materials for a document holding a placement built broken.
