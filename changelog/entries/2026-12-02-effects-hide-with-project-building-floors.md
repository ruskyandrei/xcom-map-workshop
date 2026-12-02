### Effects hide with the floors of the project's own buildings

The Floor picker hid an effect's likeness only by the map's own buildings: an effect copied or added into a building
the project draws (a generated map's mall, its fog pods on the upper floors) kept showing whatever floor was picked.
Two causes, both fixed:

- The floors an effect is listed on were worked out against the export's buildings alone. They now come from the
  buildings the floors code reads (`allBuildings`: the map's unchanged ones, the project's drawn ones and the map's
  changed in place), as the cutaway hides pieces and as the Build lists a moved or added effect
  (`native_effects.floor_lists`, its `made` and `buildingEdits`). An effect left where the map has it keeps its saved
  listings on the buildings still there: under a changed building's new id, none on one the project deletes or the
  floors code leaves out. [effects_rules.js](../../tools/viewer/web/effects_rules.js) `effectFloors`,
  [effects_wiring.js](../../tools/viewer/web/effects_wiring.js) `likenessFloors`,
  [app.js](../../tools/viewer/web/app.js).
- A copy was read as an effect left where it stands, because the record drawn is its source map's effect as edited
  (no `added`): it took the listings of the effect it was copied from, building ids of that map. It is now known by
  its root's source.

Checked: [effects_rules_test.mjs](../../tools/viewer/tests/effects_rules_test.mjs) (a drawn building's upper floor
lists an added effect; listings kept, renamed or dropped); the likeness check of
[browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) (`likeness_project_floor`: a copy pasted, a building
of two floors drawn round it, Floor 1 hides it and names the project's building, 2 and All show it, both undone) on
URB_Bar, which fails with either cause put back; and a copy of the reported project on a test server, where Floor 1
draws only the effects on the mall's ground floor, 2 adds those of its second, 3 its third. Node and viewer suites,
repo suite.

Known gaps: the Effects view's markers still show on every floor (only the likenesses hide, as before).
