### The EXALT runs' results: the hold order no longer offered, a cleared trigger no longer named moved

The three combined runs of the EXALT missions plan were played on the LWR v3 lab copy:
[EXP-125](../../research/experiments/EXP-125-data-recovery-combined.md),
[EXP-126](../../research/experiments/EXP-126-covert-extraction-combined.md) and
[EXP-127](../../research/experiments/EXP-127-exalt-kinds-added.md). Each passed, except that EXP-125's swapped hold order
lost the mission. These changes follow from them:

- **The hold order** (F-339). With the two hold areas' order swapped, the mission was lost when EXALT took the area
  opened first: the script ties its events to each area, not to the order.
  - The EXALT view's hold area panel loses its Order buttons and only says which area the mission opens first
    ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js); `holdOrder` is gone from
    [stream_records.js](../../tools/viewer/web/stream_records.js), `setHoldOrder` from the test API).
  - A project that sets the order (one saved before) gets the warning `mission-hold-order`, and the Build still writes
    what it says ([stream_edits.py](../../tools/editor/stream_edits.py) `values_of`).
  - The guide's EXALT legend and limits say so, and its `exalt` picture is retaken without the row
    ([guide.html](../../tools/release/guide/guide.html), [take_shots.py](../../tools/release/guide/take_shots.py)).
    The `exalt-arrays` picture is retaken for the array's title without a count.
- **The manifest's moved list** leaves out an actor that a clear of the triggers takes out rather than moves
  ([build.py](../../tools/editor/build.py)). The stream copy already left it unmoved; the manifest still listed
  EXP-126's reminder volume `TriggerVolume_2` among the moved.
- **The mission kinds' notes** name the runs ([missions.py](../../tools/viewer/missions.py) `KINDS`); both kinds stay
  "works".

Findings: F-339 is new; F-330 is now verified in the game; F-334 and F-328 have lines on what was seen
([findings-register.md](../../research/findings-register.md)). Two of the checklists expected no grounded Skyranger.
The game shows one as it always does: in EXP-126 the map's own, moved with the landing, its ramp at the evac; in
EXP-127 the drop-ship intro's own, at the map's landing (F-287).

How it was checked:
- the build test `test_a_trigger_volume_the_clear_takes_is_neither_moved_nor_named_moved` (it fails without the
  fix);
- the stream edits test of a hold area's values, which now checks the warning;
- the node, repo, release and viewer guide tests;
- the headless EXALT check (`browser_exalt.py`, which now finds no Order buttons) and the API names check, on a test
  server;
- the two pictures, looked at.
