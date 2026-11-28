# EXP-102: what a clear silences, and an abduction on EXALT HQ, in the game

Date: 28 November 2026. Status: **played: every check passed** ([F-245](../findings-register.md),
[F-246](../findings-register.md), [F-165](../findings-register.md) verified). Played unattended in the LWR v3 lab copy
(LW Rebalance 3.00.00 beta 19) by the game-test skill; the user's own LWR v3 copy, the folder Steam ran, had its game
open throughout and was never touched.

## The questions

The fixes batch plan's game runs 2 and 3 (its part C):

1. Does an abduction added on a cleared EXALT HQ play without the EXALT raid's voice lines (C1)?
2. Do the copies of a kept mission's level with its talk taken load, and does the mission still run: a council
   assault, and a bomb whose sight point starts the mission (C2)?
3. Does a cleared alien base, won, say no closing line, with the event off across a save (C3)?

## The maps

Four projects, built quick by the new code and staged by Play in game (a test server with `--dry-play` into the lab
copy), each played as its mission from the staged commands file:

- **ExaltHQ_C1Check**: EWI_ExaltHQAssault with every part cleared but the landing zones (the map's floor kept within
  ten tiles of the landing), one added Abduction. The new record streams the landing intro alone
  (`config.leftOutStreams: EWI_ExaltHQAssault_Stream`). For contrast the same project built by the code before the
  change, whose record streams the raid's level.
- **IndOffice_C2Check**: URB_IndustrialOffice, the Triggers and scripts part cleared, its council assault kept. The
  copy of its mission level lost 3 events and 1 sight point (the "objective spotted" line) and kept its four pods.
- **Slaughter_C2Check**: URB_SlaughterhouseA, the same part cleared, its bomb kept. The copy lost 18 events and the
  bomb tutorial's 15 touch volumes; it kept the sight point that finds the bomb, whose event the mission hears.
- **AlienBase_C3Check**: AlienBase01, the same part cleared. The own level's victory narration event switched off.

Narration was read from the log's `XComNarrative` lines matched with the narration packages loading at the same
moments, and the engine's list of playing sounds (`ListWaves`) after each moment; the comm-link portrait shows in
the shots.

## Runs

0. **Contrast, the code before the change.** The abduction streams `EWI_ExaltHQAssault_Stream`; after the fast-rope
   intro the game's general opening line plays, then the raid's own ("Our objective for this operation is
   simple..."). The report's case, reproduced.
1. **C1.** No `EWI_ExaltHQAssault_Stream` anywhere in the log; the variant's landing intro streams, plays and ends,
   turn 1 is given, the squad stands on the kept floor. After the intro only the general opening line plays, the
   raid's line package never loads; through the first alien turn the only line is the game's own first sight of a
   Sectoid, no robot voice. Passed.
2. **C2, council assault.** The copy of the level streams in place of the original; Long War's pods are in it (11
   aliens). A soldier walked to a tile beside the taken sight point revealed three pods and no line followed. A
   quicksave loaded, the copy streamed again, the soldier in place. Passed.
3. **C2, bomb.** The copy streams; the game's bomb opening line plays and the bomb's objectives and counter show.
   Long War moved the bomb and its sight point together. Walking through a taken tutorial volume to beside two power
   nodes played no line. A soldier walking into the bomb's room set off the bomb-found line at once, "Find the bomb"
   ticked and "Approach and defuse the bomb" appeared (two earlier tries ended on tiles that do not see into the room:
   a walled platform, then a roof). A quicksave loaded with the objectives as they were. Passed.
4. **C3, alien base.** The base's entrance intro, then the battle with the base's opening line; a quicksave loaded.
   `killaliens` won the mission (`killaliens 1` left a dormant pod's alien). From the win to the log's end no
   narration line and no narration package; the summary screen with no portrait or subtitle. Passed.

## What it settles

- F-245: an added kind's record no longer streams a level of its template that only talks; an abduction on EXALT HQ
  plays without the raid's voice.
- F-246: the copies of the kept missions' levels load and their missions run, the bomb's found event included; what
  only speaks is silent.
- F-165: the alien base's closing narration is gone, across a save too.
- Not played: the save that never ends on a cleared EXALT HQ (KB-36): no start-up hung here, with saving off.
