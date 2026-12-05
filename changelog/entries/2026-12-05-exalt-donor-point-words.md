### An added EXALT mission's unplaced parts no longer say Long War moves them

The panel of an added data recovery's or covert extraction's part that is still where its donor level has it said
"Long War moves it when it finds places, else it plays there". That holds only for the council bomb's objects, which
Long War's bomb mutator places. Nothing in the game moves an EXALT donor's parts, and least of all a wave's
reinforcement points, which Long War leaves alone (F-85, F-340). Now:
- the bomb's objects keep those words;
- the EXALT donors' parts say nothing in the game moves them, so the user should put them where they belong.

The change is in [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js).

Checked with the headless EXALT check ([browser_exalt.py](../../tools/viewer/tests/browser_exalt.py), which now reads
the panel of an unplaced point of a covert extraction added to Bar) on a test server.
