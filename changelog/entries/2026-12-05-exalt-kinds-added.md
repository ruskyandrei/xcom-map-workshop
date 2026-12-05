### Data recovery and covert extraction added to any map

The EXALT missions plan's Part E, the tables, the export, the compiler and the Build (the page's Missions panel and
Clear map's list take the kinds from the table; the placing state and D-4's command come with the page work):

- [missions.py](../../tools/viewer/missions.py) `ADDED_KINDS` (and its twin in
  [missions.js](../../tools/viewer/web/missions.js)) has `CaptureAndHold` and `CovertOpsExtraction`, in rotation, each
  streaming its donor (D1): Police Station's data recovery level `URB_PoliceStation_CNH` and Research Outpost's covert
  extraction level `URB_ResearchOutpost_CovExt`, levels that bring their own landing. `donor_streams()` names every
  kind's donor once, for the export and the Build.
- [mission_metadata.py](../../tools/viewer/mission_metadata.py) `donor_objects` reads any kind's donor with its wave
  sets and landings; [export.py](../../tools/viewer/export.py) writes `donors` for every kind of the table (export 54)
  and reads every donor's talk; the Build's talk plan reads every donor ([build.py](../../tools/editor/build.py)).
- [stream_edits.py](../../tools/editor/stream_edits.py) `donors`: the donor level's rebuild volumes out of its copy
  (E3), the map's own landings and grounded Skyrangers tagged `deleteme` in the variant (the spec's `retag`, a note
  `mission-donor-landing`), a warning `mission-donor-landing` for a kept EXALT mission whose level brings no landing
  (it would have none), and `mission-donor-place` while no zone stands for the donor's landing.
- [mission_edits.py](../../tools/editor/mission_edits.py): a donor's objectives and the operative's point standing off
  the grid, over no floor or inside a piece are warned of (`mission-donor-place`, as the bomb's), its reinforcement
  points and pods so are counted in a note (`mission-donor-points`, naming D-4's command); a donor's hold area where
  its map has it is left to its actor's warning.
- The native edit's `retag` lane ([native_edit.py](../../tools/editor/native_edit.py),
  [native_copy.py](../../tools/bake/native_copy.py), [native_spawns.py](../../tools/bake/native_spawns.py) `retag`):
  each named actor's Tag set in place; a settings edit, no relight.
- [editor-contracts.md](../../research/editor-contracts.md) describes the two kinds.

Checked: [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) `AddedExalt`,
[test_spawn_metadata.py](../../tools/viewer/tests/test_spawn_metadata.py) `test_the_exalt_donors` (both donors read
from the install), [test_native_spawns.py](../../tools/bake/tests/test_native_spawns.py) `BarRetagged` (URB_Bar's
landing tagged and read back), missions_test.mjs (the twin table); the editor, viewer and node suites. Not yet built
on a map or played (runs R6). Known gap: an added kind streams its template record's landing intro, whose flight goes
to the map's own landing's place, not the donor's (cosmetic).
