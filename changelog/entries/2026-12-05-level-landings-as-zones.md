### A mission level's own landing as a landing zone, and the evac following the landing used

The EXALT missions plan's Part B, the compiler and the Build (the page's Landing zones view comes with the page work):

- A landing zone may carry `mission: <level>`: it stands for the own landing that mission level brings (export 54's
  `streams[<level>].landings`, the ten levels of F-328), writes no LWR line and holds none of the map's landings.
  [spawns.py](../../tools/viewer/spawns.py) `valid_zone` and [project.js](../../tools/viewer/web/project.js)
  `validLandingZone` take it (cases in [zone_cases.json](../../tools/viewer/tests/zone_cases.json)); `own_slots` and
  its twin in [spawns.js](../../tools/viewer/web/spawns.js) skip it.
- The moves of a landing for a zone (`landing_move`, with `unmoved` and `norm`) moved from
  [native_spawns.py](../../tools/bake/native_spawns.py) into spawns.py, so the compiler reads them too; `follow` turns a
  thing about a landing's frame as the frame turns.
- [stream_edits.py](../../tools/editor/stream_edits.py): `mission_zones` turns such a zone into stream moves of the
  landing's ten actors in the level's copy (a hand move of one of them gives way: `landing-mission`), checked by
  `check_zones` in the level's words; a zone naming a level the variant doesn't stream, or one with no landing, is left
  out. `evac_follow` moves each kept level's evac group by the move of the landing the mission uses (the level's own,
  else the map's landing the first zone marked Plain EW holds), noted `mission-evac`. `landing_check` is G9: a
  warning `landing-exalt` for a data recovery or covert extraction whose level brings no landing when no zone holds
  the map's (Long War's lines are not used on these kinds, A-R7), a note while a level's own landing has no zone.
- The spec's `levelLandings` ([native_edit.py](../../tools/editor/native_edit.py)): the Build's copy of
  CIN_FastropeIntros follows the level's landing on those ten maps, never the map's own landings
  ([build.py](../../tools/editor/build.py) `intro_copy`; [intro_copy.py](../../tools/bake/intro_copy.py) moves a
  `level` move's place as it is, with no grounded Skyranger). An evac trigger volume a clear of the triggers takes out
  is not moved.
- A donor stream's export entry passes its landings and wave sets to the compiler (`stream_info`), for Part E.
- [editor-contracts.md](../../research/editor-contracts.md) describes the zone's `mission`.

Checked: [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) `LevelLanding` (a level's landing
moved and the evac with it, left in place, zones left out, G9 and the evac following the map's landing),
[test_intro_copy.py](../../tools/bake/tests/test_intro_copy.py) `LevelLanding` on Police Station's fast-rope place
(`XCOM_FASTROPE_UPK`, listed in [run_tests.py](../../tools/run_tests.py)); the editor suite, the bake suite's landing
and intro tests, the zone cases (viewer, node), the repo suite. Not yet seen in the game (run R4).
