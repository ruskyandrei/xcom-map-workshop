### The EXALT view's list: what the mission needs, its waves, and a place mode for each part

The EXALT stages plan's page part (Part B, `private/plans/todo/exalt-stages-plan.md`), on the exalt-missions branch.

**The list.** The EXALT row's flyout in the Views list is now a list, drawn by
[exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) from [exalt_list.js](../../tools/viewer/web/exalt_list.js)
(new, pure). The Views list widens to 368 pixels while it is open.
- **The head:** the header's mission, with "n to place" (the warning) or "Ready".
- **Needed:** the landing (an added mission), the hold areas, the operative's start and the radar arrays, each with a
  tick or the warning, its colour, its state ("placed", "not placed", "deleted", "2 of 3") and its button. Place starts
  that part's place mode, Add places a radar array, Restore brings back a deleted part. A placed part's row picks it.
- **Reinforcements:** each wave set as a stage, with its colour, when its waves come, its units, a bar filling toward
  the usual count, "n · usually M" or "needs 1", and a + that places points of that stage until Esc. A row's click
  picks its points; Shift+click adds them.

**Stage names.** A covert extraction's sets are its waves, Wave 1 to Wave 5. They are numbered by when each first
comes under Long War's clock (F-340), and the list puts Wave 1 at the top. The level lists its sets as by turns, then
arrays 1 to 4, and the clock runs that order backwards, so Wave 1 is array 4's set (turn 6 on Normal) and Wave 5 is the
by-turns set (turn 18).
- Each row says the turn is Normal's ("from turn 6 on Normal, every 3rd turn"). Its tip gives the rule for the other
  difficulties and plain Enemy Within's own trigger ("when the operative nears or hacks array 4").
- An array's panel names the wave it calls, with both rules, and its Array list says "4: calls wave 1".
- A data recovery keeps its stage names ("While EXALT hacks hold area 1", "After EXALT takes hold area 1").
- `stageWave`, `stageOrder` and `stagePlain` are in [missions.js](../../tools/viewer/web/missions.js). The Python twin
  `stage_wave`/`stage_words` in [missions.py](../../tools/viewer/missions.py) names a stage the same way in the Build's
  `mission-exalt-needs` error ([stream_edits.py](../../tools/editor/stream_edits.py)). The shared cases are in
  [wave_set_cases.json](../../tools/viewer/tests/wave_set_cases.json) (`waves`).

**Placing.**
- A hold area is placed by a click on the floor at its donor's size (Police Station's 7 by 6 and 4 by 6 tiles), 256 up,
  stepped by Snap.
- The operative's start is placed where the click falls.
- A stage's point is copied from one of that stage's own points, keeping its height above the floor.
- Each placement is one undo step ("Place hold area", "Place operative start", "Place reinforcement point").
- Radar arrays added one after another each take a number of their own.
- An added mission's donor parts that are not placed are not drawn ([spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js)
  `exaltHidden`). The wave set list and Points onto the map are gone.

**Points.**
- A reinforcement point of an EXALT level is drawn in its stage's colour, with a ring of the second colour where two
  stages share it ([spawns_view.js](../../tools/viewer/web/spawns_view.js)).
- Its panel says its stage, when its waves come and what they bring, with no wave or group numbers. An added point has
  a Stage list that moves it to another stage.
- A level's points can be deleted, and a point picked with an array is copied with it (Ctrl+D), as a point of its
  stage ([stream_records.js](../../tools/viewer/web/stream_records.js) `addedPoint`, `addedRecord`;
  [document_state.js](../../tools/viewer/web/document_state.js) loads such records).
- A picked stage rings its own points, not its walk-in units' origins, as the list counts them.
- The Missions window's chip for an added EXALT kind says "n to place" or "Placed"
  ([clear_map.js](../../tools/viewer/web/clear_map.js)).

**Checked:**
- [exalt_list_test.mjs](../../tools/viewer/tests/exalt_list_test.mjs) (new), missions_test and stream_records_test;
- test_wave_sets;
- the node, viewer, editor and repo suites;
- [browser_exalt.py](../../tools/viewer/tests/browser_exalt.py) through `browser_smoke.py --projects --only exalt` on a
  test server. On the Liquor Store it checks the five waves in order and a stage's pick and rings. On Bar it checks a
  covert extraction added and placed through the list ("8 to place" to "Placed", stage colours, distinct array
  numbers, the Stage list) and a data recovery's hold areas at 7 by 6 and 4 by 6 tiles, 256 up.

Not yet seen in the game: EXP-128 is to play both kinds added to a map. The guide's EXALT section and pictures are not
brought up to date yet.
