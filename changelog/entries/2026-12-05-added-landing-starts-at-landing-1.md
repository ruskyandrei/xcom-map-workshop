### An added kind's landing starts at the map's own landing 1

An added data recovery's or covert extraction's donor landing, drawn as a zone in the Landing zones view, starts at
the map's own landing 1 as the project's zones have it (the zone that holds it, else the landing's own place) rather
than at the donor map's coordinates: every record of a variant shares one intro copy, whose dropship flies to that
landing. Its first change writes the zone `{mission: <donor level>}` from there, and the EXALT view's landing row
places it there in one undo step and picks it. Its panel says whether it is placed, and notes when it stands more than
eight tiles from where the intro's dropship lands (the compiler's `landing-exalt-intro`, stream_edits.py
`intro_apart`). A kept record's own level landing still starts where its level has it.

Where: [zones_wiring.js](../../tools/viewer/web/zones_wiring.js) (`startZone`, `introApart`, `placeLevelZone`),
[exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js) (the landing row); the guide's Landing zones and EXALT view
sections.

Checked: the headless `exalt` check's added kind part ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py):
the landing at Bar's landing 1 unplaced, placed there by its row in one undo step, moved twelve tiles off and noted);
the node, viewer and repo suites.
