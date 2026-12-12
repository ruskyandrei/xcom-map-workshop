# EXP-141. A patch level's change left running with one of the parts it names deleted

12 December 2026 · LWR v3 lab copy (release v3.00.00) · one hidden session · F-376

## The question

`patch_bar`'s dumpster change (`SeqAct_AddDestructibleActorEvent_2`) gives each of the Bar's two dumpsters a destroy
action for its hidden cover block (`XComLevelActor_1` on `XComDestructibleActor_61`, `XComLevelActor_3` on `_62`).
Rule 1 as first built cut the whole change when a project deleted one of the blocks, so the other block outlived its
dumpster ([EXP-137](EXP-137-patch-levels-editor-builds.md), variant a). Kept instead, the change's op names a block
the copy of the level no longer places. Does the kept dumpster's action still run, and does the other dumpster's
action, with its block deleted, crash, hang or log more than `Accessed None` lines?

## What was built (offline)

A project on URB_Bar with one edit, `patch_bar`'s `XComLevelActor_3` deleted, compiled with rule 1 as it now stands
(the change keeps running for the block kept: [patch_edits.py](../../tools/editor/patch_edits.py) `needs`) and
quick-built from the lab copy as `Patch141`. The compile: a note `patch-needs-kept` ("keeps running for
XComLevelActor_1 ... For XComLevelActor_3, which the project deletes, it does nothing"), no warning; the native edit
has `streamHides` `patch_bar: [XComLevelActor_3]` and no `streamScripts`. The copy `patch_bar_Patch141` has
`XComLevelActor_3` out of its level (33 slots) and its script as shipped.

## The run

Staged into the lab copy's test slot by `lab_install.py install ... --game lab3`, the lab copy's map pack whose line
shares the slot's display name moved aside for the run and put back after (EXP-132's trap).
`hidden_game.py --game lab3 --map Patch141`, the default LWR squad, `--saving --no-aliens`, the console's key after
the intro. Two soldiers put north of the dumpsters by `TeleportToCursor`: (1, 7, 0) at (-2641, -1201) north of
`_61`, and (4, 7, 0) at (-2353, -1201) north of `_62`. Each dumpster destroyed by `ExplodeIt 96 1 1000` aimed at it.

| Check | What was read | Result |
| --- | --- | --- |
| The copy streamed, the change in it ran | The log streams `patch_bar_Patch141`; two destroy actions exist: `_62`'s naming the copy's `XComLevelActor_3` (kept by the copy as an object, placed in no level) and `_61`'s naming `XComLevelActor_1` | Passed |
| Before: cover beside the dumpsters | After a round, both soldiers in high cover toward the dumpsters (flags 514 and 8194, value 50), as in EXP-137 | As expected |
| The kept block goes with its dumpster | `_61` destroyed: its action's target reads None; after a round the soldier north of it reads no cover (flags 0, value 0), and a move onto the dumpster's tile (1, 6, 0) went | Passed |
| The deleted block's dumpster destroyed | `_62` destroyed: its action's target reads None too; no script warning of the action or of the script; the game answered and played on for a further turn | Passed |
| The log | The script warnings after load are the blast's own, `Accessed None 'EventInstigator'` and an unnamed one in `XComDestructibleActor.ApplyDamageToMe` (a blast with no instigator), for each piece it damaged; none names a sequence op, the destroy action or the copy | Passed |

The game's pictures are in `private/shots/exp141`: `blast61` (the first dumpster's rubble and both soldiers),
`blast62` (the soldier north of the second dumpster, no cover after its blast) and `onto61` (the soldier standing
on the first dumpster's place). Marked editor shots were not made: the places are EXP-137's.

## What it means

- Rule 1 can keep a change running for the parts it still has: the kept block went with its dumpster, as Long War
  made it, where cutting the change left an unseen high block in its place.
- An action naming a block the copy no longer places did nothing a player can see and logged nothing (EXP-132's
  reverse case, a dumpster gone and its block kept, logged `Accessed None`).
- Built: rule 1 keeps such a change running (F-376); the compile notes it and the Patches view says it.

## Not shown

- A change of another kind with one of its parts deleted (one that hides parts, or attaches them): only the destroy
  action was played.
- A save and load with the change in this state.
