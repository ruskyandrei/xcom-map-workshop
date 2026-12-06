### The Skyranger branch's Codex review fixed: shared flight places, the intro landing where the Skyranger is drawn, old landing zones kept valid, every grounded Skyranger taken out

A Codex review (gpt-6.2-astra) of the Skyranger place plan's branch; each finding checked against the code, and the
real ones fixed with tests.

- **A flight place two groups share** (F-353): CSmallScout_Roadhouse sends groups 1 and 2 to one Set Location and
  CLrgScout_TheBarrens groups 0 and 2 to another; since stage 1 the place took the first output's group, so a move of
  Roadhouse's landing 1 found no flight place. A place's group is now the lowest any output sends there
  ([kismet_links.py](../../tools/upk/kismet_links.py) `intro_anchors`).
- **Export 58** ([export.py](../../tools/viewer/export.py)): the intro's places read so, and every grounded Skyranger
  of the map (`skyrangers`, [scene_metadata.py](../../tools/viewer/scene_metadata.py) `skyranger_metadata`), those by
  no landing too (F-354: DLC1_1_LowFriends, DEMO_SonOfFacemelt), which a hidden Skyranger now takes out: the compiler
  ([skyranger_edits.py](../../tools/editor/skyranger_edits.py)), the Build's dust
  ([native_spawns.py](../../tools/bake/native_spawns.py) `unheld_actors`) and the page
  ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js) `hiddenActors`). A map opened again is exported
  anew.
- **The intro lands where the editor draws the Skyranger:** with no place set by hand the Build kept each group's own
  flight place, which on LSmallScout_River stands 830 units from the grounded Skyranger the editor draws (F-287). The
  lane's `intro` now gives the Skyranger's place for the first group's flight (the one Long War plays, F-97) always,
  and for every group's where it is set by hand or kept (one ship, D1); the intro copy's new `--first-place` writes the
  first group's alone after the moves ([intro_copy.py](../../tools/bake/intro_copy.py) `place_all`, `make`;
  [build.py](../../tools/editor/build.py)).
- **Landing zones saved before schema 18** stay valid: one of kind noEvac, alternate or default with a mission level is
  read as the tick on a zone of the kind that lays it out the same (inside or normal), so saving it again no longer
  makes it a zone both sides refuse ([spawns.py](../../tools/viewer/spawns.py) `ticked`, its twin
  [project.js](../../tools/viewer/web/project.js) `tidyLandingZone`, the shared cases' `legacy` in
  [zone_cases.json](../../tools/viewer/tests/zone_cases.json)); the page reads such zones so as a project opens, so a
  Plain EW tick on one no longer makes it vanish ([document_state.js](../../tools/viewer/web/document_state.js)). A
  zone with an alternate place takes no mission tick ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js)).
- **The intro copy:** a variant's name ending in a number too large for the engine's name count (a date) is no longer
  split, which stopped the Build (`split_name`); a yaw any number of turns round is written as its turn (`turn_of`,
  and native_spawns' `skyranger_move`).
- **The Skyranger's panel and gizmo** ([skyranger_wiring.js](../../tools/viewer/web/skyranger_wiring.js),
  [view_gizmo.js](../../tools/viewer/web/view_gizmo.js)): Mirror X and Y mirror the ship along its own axis (its nose
  is its -y); a turn or a move keeps the place and yaw to the record's precision, rounded to no unit; a record of
  another shape is read as none, so a click no longer throws; on a map whose landings play different flights (the
  Farm's 02, 06, 08) the Flight list has "Each landing's own" and keeps any flight picked, landing 1's too; the flight's
  path is drawn as one line a shot, not across a cut of the cameras.
- **The compiler's notes:** the added EXALT mission's eight-tile note measures a landing where its level has it too
  ([stream_edits.py](../../tools/editor/stream_edits.py) `intro_apart`); the Skyranger over reachable floor is a
  warning only where a grounded Skyranger is kept (a note for the intro's ship, in no tile), and counts floor the
  project adds; the flight's path through pieces skips a cut.
- **A kept Skyranger's dust** joins each group's list with it, so it shows at whichever landing the squad lands
  ([native_spawns.py](../../tools/bake/native_spawns.py) `share_skyranger`; the Barrens).
- **The Effects view** draws the Skyranger's emitter, sound and dust where the Build puts them: gone where it takes
  them out, carried to the place set by hand with the one kept
  ([effects_wiring.js](../../tools/viewer/web/effects_wiring.js), skyranger_wiring.js `actorShifts`).
- The guide's "Where a mission lands" says a few kept missions use the map's own landing; the bake tests clean up the
  intro copies they write.

Checked: bake (Skyranger, intro, Barrens and Farm tests, then the full suite), editor, viewer, upk, release, node and
repo suites; browser checks skyranger, exalt, clear-map, effects, spawns and api-names on a test server, with the
Bar, Police Station, Liquor Store, CB2_MP_Blank and TempleShip exported at 58. Two checks had not run since stage 1
made the Skyranger leave after the landing by default and are brought up to it
([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)): clear-map's landing hides the Skyranger's actors,
and the effects check counts and picks only what the Build keeps; the effects box check reads the box bar's words
as they have been since the EXALT stages plan ("22 inside: 13 pieces, ..."). Not a bug: a map pack of an
older build now unloads its intro (F-344's fix reaching the pack; no older build keeps its ship). Left: KB-60 (F-355),
a kept Skyranger's engine sound in a plain EW battle at a map's second or third landing.
