### A placed model shows its Build's baked light on the page, part by part, or says why it is live

Stage L3a's third step. In the Game look, after a baked Build, each placed model that is as the Build made it is lit by
that Build's lightmaps, each of its meshes by its own (a model the Build cut into several meshes stays one piece to pick
and move). Anything else draws it in live light, and the piece panel's Model section says "Live light:" and why in one
short line: the Game look off, no baked Build, a quick build, placed, moved, turned, sized or mirrored since, its asset
changed since, a light changed since that reaches it, its light layout still coming or not readable, or a part's light
missing. A baked one says "Baked light: the last Build's" (", in n parts" for a cut one). Moving or turning a placement
after the Build lights it live at once, as any added piece; Undo brings the Build's light back. Before this, a placed
model was always live (other made pieces still are).

- [model_light.js](../../tools/viewer/web/model_light.js) (new): `createModelLight`. `decide` is called by
  [build_light.js](../../tools/viewer/web/build_light.js)'s plan for each placement after each edit, undo, redo and
  Build; it asks for a placement's light layout (once a variant, kept by what was asked, so a late answer lights only a
  placement still of that content and scale) only where everything before it matches; `publish` puts each baked
  placement's bind (the Build, the layout's key, its parts' components in cut order) in the plan's map; `words` and
  `hook` give the Model section's line and the test hook.
- [model_light_rules.js](../../tools/viewer/web/model_light_rules.js): `modelLightState` (the match rule, its reasons in
  order), `changeOf`, `lightWords`, `modelBakedArrays` (each vertex lit by its own cut's record, or live).
- [baked_light.js](../../tools/viewer/web/baked_light.js): `modelRoot` and `modelGeometry` draw a bind (each part a
  wrapper of its own over its source geometry; a placement's parts that share their vertices share their arrays);
  `wrapperOf` is the one way a wrapper is made; `hasRecord`; `state().build.models`.
- [build_light.js](../../tools/viewer/web/build_light.js): the plan hands the placed models to the wiring rather than
  leaving every added made piece live; [game_look.js](../../tools/viewer/web/game_look.js), [app.js](../../tools/viewer/web/app.js)
  wire it; [model_panel.js](../../tools/viewer/web/model_panel.js) one line, [index.html](../../tools/viewer/web/index.html)
  `#modelLight`; [test_api.js](../../tools/viewer/web/test_api.js) `viewer.modelLight(id)` (named in
  [viewer_api_names.json](../../tools/viewer/tests/viewer_api_names.json)).
- [one_home_test.mjs](../../tools/viewer/tests/one_home_test.mjs) and [ARCHITECTURE.md](../../ARCHITECTURE.md) name the
  layout file's plain `fetch`; ARCHITECTURE.md's section 2 row for the page's binding and section 3's rendering
  resources row for a model's baked light; contracts [section 11](../../research/editor-contracts.md) and
  [26.6](../../research/editor-contracts.md#266-a-placed-models-baked-light-part-by-part-asset-library-stage-l3a) (the
  match rule, the page's part).

Checked: `node` in full, among it `model_light_rules_test.mjs` (every reason in its order, the words, the arrays, a
part the page could not place) and the new `model_light_test.mjs` (a layout asked once for two placements of a variant,
a late answer of an earlier scale lighting nothing, an answer of other content saying the asset changed, a failed one
not asked again, each placement binding its own parts, the panel filled again only when the picked one's words change,
moved and deleted placements); `viewer -k model_light -k build_light -k api_names`; `repo`. On a test server over three
private baked builds of the Bar (two placements, one mirrored and sized; one cut into two meshes), the page drew each
placement baked (mark 6, both parts of the cut one), and the same views with the layouts refused drew them live, each
saying why; the `models` browser check (next entry) covers it without a game install.

Known gaps: the prefab builder draws live light (as for every piece there); a prefab placed in a map is a placement of
that map's project, lit as any other. The page's light for models is a Build's only: a quick build stays live (KB-41).

Agent use: what the page draws is the page's; an agent reads a Build's model light from the build's own files
(`manifest.json`'s `modelLight`, `build-light.json`'s `models`, previous entries) and, on a test server, the test hook
`viewer.modelLight(id)`. Nothing in the map maker changes, since an agent never draws the page's light.
