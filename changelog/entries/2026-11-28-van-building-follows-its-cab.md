### A van's building follows its cab: a van without some walls keeps it, and lets go of what was taken out

A van's own building (its cargo floor's cutaway and the roof it cuts away) went with its van when more than half of
what the building lists was hidden, and a copy of a van found its building by the same rule. With a van's parts
deleted one by one, that took the building from a van whose cab still stood, and a van copied without some walls came
without one; a moving van's building lists neither its cab nor its glass, so the parts present could not say whose it
was. Now whose a building is comes from all the van's parts, and what becomes of it follows the van's cab. The broken
props and car parts plan, S22, stage P2 (findings register F-257).

- **The rule:** [piece_flags.py](../../tools/viewer/piece_flags.py) `van_building` (whose: more than half of what it
  lists among all the van's parts) and the new `van_building_fate` (gone with the cab, moved with a copy holding the
  cab and its glass, kept while the cab stands), shared with the page through
  [van_building_cases.json](../../tools/viewer/tests/van_building_cases.json), now `{own, fate}`.
- **The Build:** [native_copy.py](../../tools/bake/native_copy.py) `level_cars` (each cab's glass and the pieces of the
  prefab instance that placed it), `van_buildings` (the hides' rule, and with `copied` the clone path's, which counts a
  staged van's copied pieces as its parts), `own_vans`. A van whose cab stands keeps its building, which lets go of the
  parts taken out: `tidy_van_buildings` drops them from its floors' cached actors, its roof's mesh group and its floor
  volumes' lists (the manifest's `vanBuildingsTidied`), and `write_and_verify` reads back that no van's building still
  in the level lists a piece taken out (`verify_van_lists`). A copy made without a part drops it from the copy's
  building's mesh groups (`edit_van_building`'s `outside`) and floor volumes' lists (`edit_van_volume`). A building's
  references cut when a van of another map was staged without some parts name no resident (`building_lists`).
- **Another map's van:** [transplant.py](../../tools/bake/transplant.py) `van_volumes` stages a van's building with
  its cab and glass, so a van of another map copied without some walls brings it (before, the staging refused it).
- **The page:** [floors.js](../../tools/viewer/web/floors.js) `vanOwnBuilding` and `vanBuildingFate(core, deleted,
  moved)`; [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) `fixedBuildings` finds a van's building's
  van among the families' assemblies, and draws its grey boxes as the Build will have them: gone with its cab, carried
  by the cab's move, kept while the cab stands.
- **Whole vans as before:** over the install's 535 cars and vans the rule gives each the building the half rule gave it
  when it is deleted or copied whole (49 vans have one), and its cab alone gives the same.
- **Checked:** `bake`: the new [test_car_parts.py](../../tools/bake/tests/test_car_parts.py) (the whole vans of URB_Bar,
  URB_PoliceStation and CSmallScout_Roadhouse get the buildings they got, its cab alone too, its other parts none, the
  Roadhouse's two cars parked in its building none; one build of the bar: the moving van without the eight pieces its
  building lists keeps the building, whose lists and glass's columns name none of them; the sedan moved without its
  deleted driver's door is one car whose body and glass name only its own copies, the door in no piece's links and no
  column; the delivery van copied without its roof takes its building, which lists only the copy's parts),
  [test_transplant.py](../../tools/bake/tests/test_transplant.py) `StagedVanWithoutParts` (URB_ResearchOutpost_EWI's
  moving van copied without four of the pieces its building lists brings its building), and the whole bake suite.
  `viewer`: [test_piece_flags.py](../../tools/viewer/tests/test_piece_flags.py); `node`:
  [map_buildings_test.mjs](../../tools/viewer/tests/map_buildings_test.mjs) (the same cases); the browser check
  `map-buildings` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py), headless on a test server: a van's
  grey boxes go with its van deleted, follow it moved).
- **Known gaps:** a van whose cab and glass are moved alone takes its building with them, and the walls left behind
  stand without its cutaway; the other buildings of a map still keep a deleted piece in their floors' lists, dormant
  (F-58).
