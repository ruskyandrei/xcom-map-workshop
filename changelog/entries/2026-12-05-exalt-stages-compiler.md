### An EXALT mission's minimum refuses the Build, and reinforcement points can be added to its stages

The EXALT stages plan's export and compiler parts (Parts A and C), on the exalt-missions branch.

**Export 56.** Each wave group of a mission level now carries its units (`NumAliens`) and how they come: drop-in from
`dropHeight` (768 by the class's default, 192 for two of Police Station's second-stage groups) or walk-in from its
origins. This is read by `spawn_method` in [mission_metadata.py](../../tools/viewer/mission_metadata.py), version in
[export.py](../../tools/viewer/export.py). The game spawns a group only when it has units and at least one point.

**Stages in words.** A wave set is a stage of the mission's reinforcements:
- a data recovery's stages are "While EXALT hacks hold area 1" and "After EXALT takes hold area 1";
- a covert extraction's are "By turns" and "Array N's".

The words, kind, colour, usual point count (from the twenty EXALT levels: 18, 12, 12 and 6), when the waves come and
how many units they bring are in [missions.js](../../tools/viewer/web/missions.js). Under Long War, a covert
extraction's stages follow the clock from F-340: from turn 18 − 3 × the set's index on Normal, then every third turn.
[missions.py](../../tools/viewer/missions.py) `stage_words` is the twin, and both pass the cases in
[wave_set_cases.json](../../tools/viewer/tests/wave_set_cases.json).

**Added reinforcement points.** Project schema 17 adds a new kind of `added` record: kind `dropIn`, copying one of the
level's drop-in points, with the wave set it serves (`stage: {system, set}`). It is read by `stream_add` in
[stream_edits.py](../../tools/editor/stream_edits.py), cloned by the Build through `streamAdds`.

**The minimum is an error.** `exalt_needs` checks every data recovery and covert extraction the variant keeps or adds.
Each part short of the minimum is one `mission-exalt-needs` error, and the Build refuses. This is the one exception to
"warn, don't block", for these missions only. The parts:
- for an added mission: its landing placed, both hold areas of a data recovery placed, and the operative's start placed;
- for a kept mission: none of those deleted;
- for a covert extraction: at least three radar arrays (Long War switches three on, plain Enemy Within two; one Build
  plays under both). This replaces the old `mission-arrays` warning, which asked for two;
- for each wave set: at least one point.

A kept mission is held to it only where the project takes something away.

**Unplaced parts and wave lists.** An added mission's donor arrays and reinforcement points that are not placed now go
out of its copy of the level (`mission-exalt-unplaced`, a note). The stages whose points the project changes get the
new `streamWaves` lane: {stream: [{system, set, points}]}. That is every stage of an added mission, and a kept
mission's stage when a point is added to it or deleted from it. A kept point's delete no longer warns: its stages are
written anew without it.

**Warnings now gone.** These no longer fire for an added EXALT mission's parts:
- `mission-donor-place` (they are placed, or the Build refuses);
- the reinforcement-point half of `mission-donor-points`, which now counts only the donor's pods.

The changes are in [compiler.py](../../tools/editor/compiler.py) (dispatch, order, schema),
[mission_edits.py](../../tools/editor/mission_edits.py), [native_edit.py](../../tools/editor/native_edit.py) (the lane)
and [projects.py](../../tools/viewer/projects.py) / [project.js](../../tools/viewer/web/project.js) (schema 17).

**Checked** with:
- the editor and viewer suites;
- new stream-family tests in [test_stream_edits.py](../../tools/editor/tests/test_stream_edits.py) (KeptStages, and
  AddedExalt reworked): the minimum's parts, points added to a stage, a stage left with none, hold areas and the
  operative deleted, unplaced donor parts hidden, and the lists;
- export 56 read from Police Station's and Liquor Store's levels in
  [test_spawn_metadata.py](../../tools/viewer/tests/test_spawn_metadata.py);
- the twin cases.

**Known gaps:**
- The page (the EXALT view's list, placing, stage colours) is the next part.
- The Build's list writer is its own change.
- Nothing has been played in the game yet.
