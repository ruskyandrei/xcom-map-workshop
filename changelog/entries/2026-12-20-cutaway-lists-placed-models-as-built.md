### The cutaway lists a placed model with its building's floor as the Build does

Fixes KB-202, taken out of [Known bugs](../../KNOWN-BUGS.md) (F-970 in the
[findings register](../../research/findings-register.md)). The editor's cutaway could show a placed model hiding with
another floor than the one the Build lists it on, two ways:

- In one of the map's buildings that the project changes, it carried the saved listing of the record's `from`, a hint,
  to the model. On URB_Bar a model standing on floor 1 of the bar alone, its `from` the deck that the map saves on
  floor 2, was shown on floor 2 once the bar was changed. [floor_listings.js](../../tools/viewer/web/floor_listings.js)
  `projectListings` now carries nothing of the hint to a placed model: the rule's answer by its own box and collision
  is its listing, as the Build's `buildings.edit` gives a placed model (KB-170's fix).
- A model's copy keeps its donor's component and so its cutout flag, by which the Build lists a model spanning floors
  on its lowest, cut down to its highest. The page's template of a model had no cutout flag;
  [model_wiring.js](../../tools/viewer/web/model_wiring.js) `modelSource` now gives it its donor's (the donor the page
  chooses by the Build's own rule), so the listing and the cutaway's cut follow it.

Made shapes are left as they are: the Build lists a made shape in a changed map building by its donor's saved listing
(KB-201, which stays), and the page still lists it so, agreeing with the Build. The contracts' placed model section
says how a model is listed ([editor-contracts.md](../../research/editor-contracts.md)).

Checked headless on URB_Bar's export with the `models` browser run's new `check_cutaway`
([browser_models.py](../../tools/viewer/tests/browser_models.py)): a model saved at -1000, 600, 220 with `from` the deck
XComLevelActor_4 is listed on the bar's floor 1 with the bar as the map has it, and on floor 1 again while the project
changes the bar, where before the fix it was listed on floor 2 (the same check run on a test server before and after);
the whole `models` run passes. [model_wiring_test.mjs](../../tools/viewer/tests/model_wiring_test.mjs) holds the
template's cutout flag to its donor's (it failed before the change). Not seen in the game: the game's cutaway of a
model, and a model on a donor with a cutout flag.

Agent use: none changes. The cutaway is the editor's own drawing of what the Build lists; an agent reads the Build's
lists with `mapmaker check build <key> --only floors`, which were right already (KB-170's fix).
