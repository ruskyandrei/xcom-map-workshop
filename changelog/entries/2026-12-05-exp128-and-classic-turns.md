### EXP-128 played: an added EXALT mission's own points take its waves; the list's turns are Classic's

[EXP-128](../../research/experiments/EXP-128-exalt-stages.md) was made by
[exp128_project.py](../../tools/editor/examples/exp128_project.py) (new). It adds a data recovery and a covert
extraction to EXP-127's generated map, with only the parts the EXALT list asks for placed, each as its place mode
places it:
- hold areas at their donor's size, 256 up;
- the operative's start;
- three added arrays numbered 1, 2 and 4;
- added points for every stage.

It is built quick into the scratch store and played by hidden runs on the LWR v3 lab copy.
- **The covert extraction passed.** Its added arrays were switched on, and one was hacked. Wave 1's two units landed
  on its two points at the end of turn 6, and Wave 2's one on its point at turn 9. Nothing came anywhere else.
- **The data recovery passed but for its second stage.**
  - Its first stage's waves came on turns 2, 4 and 6, two units each, on its two points.
  - Hold area 1 at its default size was taken.
  - No wave of the second stage came after the capture. Long War's own wave count read every wave done from turn 5
    on, and the copy keeps the script chain that starts the stage. A run of the stock level is to tell whether LWR v3
    ever sends it.

**The difficulty was Classic**, LWR v3's name for difficulty 1. Its difficulties are Easy, Classic, Brutal, Impossible
and Pain, 0 to 4. EXP-126's turns were Classic's too.
- The list's covert turns now say "on Classic" ([missions.js](../../tools/viewer/web/missions.js) `stageWhen`).
- Its tip says a turn later on Easy and a turn sooner for each difficulty above Classic
  ([exalt_wiring.js](../../tools/viewer/web/exalt_wiring.js)).
- [F-340](../../research/findings-register.md) is corrected, with the exact turn from the log. "Set Activated: 4" with
  "CurrTurn: 6" and "Difficulty: 1" means a set comes in EXALT's turn 19 - 3i - difficulty.
- Also corrected: the guide's EXALT section and its `exalt-arrays` picture, and the game-test skill's line.

Checked:
- the two hidden sessions' reports against their logs (the activation lines, the units' places);
- the build's stream copy reports (each stage's waves given only the clones);
- missions_test and exalt_list_test;
- the repo suite.
