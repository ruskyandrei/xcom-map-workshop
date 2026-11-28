### Clear map's Triggers and scripts part silences what only speaks in the missions' levels too (export 51)

A clear of the map's triggers took its touch triggers, water volumes and sight points out of the map's own level, and
nothing from the levels the missions it keeps stream, which hold most of the game's voice lines: a cleared map that
kept its council assault or its bomb kept every line of the mission (findings register F-246). The fixes batch plan's
stage C2. The window has no new choice: the part does more.

- **What is taken**, by the talk rule ([kismet_talk.py](../../tools/viewer/kismet_talk.py), F-245): in each mission's
  level the variant streams, an event whose chain reaches nothing but talk and flow is switched off, a sight point
  goes when what it starts only speaks, and a touch trigger goes when its touch only speaks. A line inside a chain that
  also runs the mission stays, and so does everything else of the mission's script. Over the install's 47 missions'
  levels: 274 events off (217 lines), 9 sight points and 65 touch triggers out, 385 lines left in the missions'
  scripts.
- **The export** ([export.py](../../tools/viewer/export.py) `talk_counts`, version 51; the contract in
  [editor-contracts.md](../../research/editor-contracts.md) section 8): `triggerCounts.talk` (the voice lines the map's
  own script plays at a moment of the battle that the clear switches off), each streamed level's `talk` and
  `talkOnly`, and the bomb donor's `talk`. Every map exports again.
- **The compiler** ([mission_edits.py](../../tools/editor/mission_edits.py) `talk_check`): with the triggers cleared,
  `streamClears` lists the missions' levels the variant streams (its kept records', an added kind's template's, the
  added bomb's donor) in which the clear takes something ([native_edit.py](../../tools/editor/native_edit.py) carries
  the lane); notes (not warnings) say what goes in each and how many lines stay in the mission's script, and the
  added kinds' note of C1 (`talk-cleared`: a level left out holds only a mission's voice lines, or, the Temple Ship's,
  nothing the battle needs).
- **The Build** ([build.py](../../tools/editor/build.py) `talk_clears`, `stream_copies`): each listed level the talk
  rule takes something from is copied under the variant's name by
  [stream_copy.py](../../tools/bake/stream_copy.py) `--clear-talk` (the events off by `native_copy.switch_off`, split
  from `switch_off_events` as the one writer of an event's `bEnabled`; the sight points and touch triggers out of the
  level's list; read back), and the mission's records stream the copy; the name preflight and the manifest's
  `streamCopies[].cleared` count them. No copy is made of a level the rule takes nothing from.
- **The page:** the Triggers and scripts row counts the map's own voice lines too ("44 touch triggers, 8 sight points
  and 1 voice line"; [clear_parts.js](../../tools/viewer/web/clear_parts.js) `triggerCount`, `triggerWords`), its
  tooltip ([index.html](../../tools/viewer/web/index.html)) says the missions' levels lose what only speaks and keep
  their scripts, and the Missions panel's note says what an added kind on a map without an abduction is made from
  ([clear_map.js](../../tools/viewer/web/clear_map.js)).
- **Checked:** `bake`: [test_stream_copy.py](../../tools/bake/tests/test_stream_copy.py) (URB_IndustrialOffice_Stream
  and URB_Slaughterhouse_Stream copied without their talk: the events off, the sight point and touch triggers out,
  every other event byte for byte as it was, the four pods and the sight point that finds the bomb kept; with
  `--install`, each of the 47 levels the rule takes something from, copied and read back). `editor`:
  [test_compiler.py](../../tools/editor/tests/test_compiler.py) (`TalkTests`: the notes, the levels listed for a kept
  mission, an added bomb and a kept raid, none from an export before 51),
  [test_build.py](../../tools/editor/tests/test_build.py) (a level copied with what to take, its record and manifest;
  a level the rule takes nothing from not copied). `viewer`:
  [test_kismet_talk.py](../../tools/viewer/tests/test_kismet_talk.py) (the export's counts on EXALT HQ). `node`:
  [clear_parts_test.mjs](../../tools/viewer/tests/clear_parts_test.mjs) (the row's words and count). The browser's
  `clear-map` check ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)) reads the voice lines in the row:
  passed on AlienBase01 ("1 voice line"), exported at version 51 into a scratch cache, on a test server.
- **Known gaps:** not seen in the game yet (a hidden run with a council assault and a bomb kept is prepared).
  [build_outputs.py](../../tools/editor/tests/build_outputs.py) names the new lane; its records were not made again.
