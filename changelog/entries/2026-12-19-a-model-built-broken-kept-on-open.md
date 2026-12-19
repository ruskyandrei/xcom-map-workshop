### A placed model built broken keeps its state when a project, a paste or a prefab opens it

The page now keeps a placed model's `state: 'destroyed'` when it opens a project, a paste or a prefab
([scene_pieces.js](../../tools/viewer/web/scene_pieces.js) `addedObject`, which kept a state on no made piece). Before,
a model set to start broken by `mapmaker` or saved from the page opened drawn whole, and a save from the page dropped
its state. The marked editor shots of EXP-202's trial (stage B3, built, not run) found it.

The compile's notes of a wreck's tiles read plainly now: "after it breaks, its wreck: it fills ..." and "built broken as
its wreck: it fills ..." ([model_breaking.py](../../tools/editor/model_breaking.py),
[model_edits.py](../../tools/editor/model_edits.py)), where they said "its wreck it fills".

Contracts 27h and F-767 say so. Checked with the browser run `breaking` (`check_built_broken` pastes a model built
broken and finds the paste drawn as its wreck, in the map view and the prefab builder), the editor suite's
`-k model_breaks`, and the trial's shots retaken (the wreck drawn at b1, an outline at b2). For agents nothing changes:
`mapmaker` wrote and read the state already; an agent sees it kept by `mapmaker check project`'s built-broken count
after a save from the page.
