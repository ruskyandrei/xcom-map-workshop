### A landing zone that a mission lands at is drawn in violet with EXALT beside its number

A zone ticked for a mission ("Data recovery lands here") kept its own colour, blue or orange, with only a small violet
M beside its number, easy to miss, more so where zones overlap. Now the whole zone (its footprint, soldier points,
arrow and box) is drawn in the missions' violet, and an EXALT pill as tall as the number's badge stands beside the
number ([zones_wiring.js](../../tools/viewer/web/zones_wiring.js) `missionMark`, `zoneLabel`, `drawZone`). A kept
mission's level landing that no zone ticks has the same pill in place of a number. The mark is M for a mission that
is not EXALT's, which no level with a landing of its own is today.

- `viewer.zoneMarks()` ([test_api.js](../../tools/viewer/web/test_api.js)): each zone drawn, its colour and mark.
- The guide's "Where a mission lands" and the picture `exalt-landing` (retaken), and UI-GUIDELINES' line on a
  mission's landing, say it so; take_shots' box round the badge reads the pill's end
  ([take_shots.py](../../tools/release/guide/take_shots.py), [guide.html](../../tools/release/guide/guide.html),
  [UI-GUIDELINES.md](../../UI-GUIDELINES.md)).

Checked: browser checks exalt (the level's landing violet with EXALT; the zone ticked violet with EXALT, the zone it
left in its own colour with no mark), clear-map, skyranger and spawns on a test server; viewer, node and repo suites;
a project of two zones ticked on top of landing 1 looked at on a test server.
