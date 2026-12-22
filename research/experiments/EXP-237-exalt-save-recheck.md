# EXP-237 · Cleared EXALT HQ with saving disabled

22 December 2026, LWR 3.00.01. Retest the endless-save report in KB-36 before 1.0.
The reported project and launch log were unavailable. Reconstruct the Abduction from
[EXP-102](EXP-102-clear-talk-and-exalt-abduction.md) and keep the launch path the same.

## Setup

Clear EXALT HQ, retaining the rooftop landing and nearby floor. Use the current Quick
build and the editor's Abduction play file with six soldiers, four Sectoid pods, Meld
enabled and **Enable saving** off. The record has mission type 2 and streams only the
copied fast-rope intro. The private test copy used a fresh save directory. Do not
manually request a save in this mode. Watch for a spontaneous save or an AI reset
through the opening and two alien turns.

## Result

The intro finished at 11.95 seconds and turn one began at 13.71. End the turn and
let the enemies activate. The game logged an alien reveal stall at 81.55 seconds
and returned control at 84.69. On turn two a soldier walked from (5328, 2832)
to the tile around (5616, 2832). The extraction prompt held the next turn until
Continue Mission was selected. The second alien turn began at 230.46, another
reveal stall appeared at 257.79 and the squad regained control at 260.96.
The HUD showed a selected soldier with actions available on turn three.

No save began, no AI reset appeared and the test directory held only the profile.
The game quit normally and the original test files were restored. **KB-36 did not
reproduce.** An eight-second pod reveal diagnostic on each alien turn cleared on
its own. Neither was the save-based recovery described in [F-247](../findings-register.md).
The report remains open because a genuinely hung AI turn and the original map edits
were not reproduced. No map-specific change to the saving option is warranted.
