# EXP-137: Long War's patch levels edited by the editor's own Build: a change cut, a fork, a script and a level off

Date: 11 December 2026. Status: **played** on the LWR v3 lab copy (beta 27): three variants in hidden sessions, and
one control start of the game's own map. Plan: `private/plans/todo/patch-levels-plan.md`, section 10 (the closing
run). Findings: F-375 (verified; it verifies F-374), F-376, F-377, F-378, T-57, and a line added to T-56.

## The question

[EXP-136](EXP-136-patch-level-edits.md) played copies of a patch level that were partly written by hand, before
the editor could make them. Since then the editor makes every such edit itself: the project's `patches` and its
overrides of a patch level's parts (schema 19), the compiler's `patch_edits.py`, the copy tool's `--areas` and
`--script` ([kismet_skip.py](../../tools/bake/kismet_skip.py)), the records' `dropStreams`. Does the game play
what the editor's own Build makes as the editor says, for what EXP-136 did not show?

1. A change of a script switched off in the project: is it cut, the rest of the script running?
2. A part deleted that a change names (rule 1): is the change cut with it, with no script warning, and what does
   the game do with the other part that change names?
3. A change whose last op forks, switched off (the cut adds links): do all the ops after it still run?
4. A whole script off, and a level off: is nothing of them run, or loaded?
5. An area sized by the project: does the battle rework the cube the editor draws?
6. A hidden cover block deleted that the view says adds cover of its own: is that cover gone?

## What was built (offline)

[exp137_project.py](../../tools/editor/examples/exp137_project.py) saves three projects that hold only what the
editor saves, compiles them and makes quick Builds from the lab copy named on its command line (`--game`), into
`<lab>\scratch\patch-levels\partF`. Nothing is written into a copy by the script; it reads each Build back.

**Variant a (`Patch137a`, URB_Bar, abduction):**

- `patch_bar`'s fences' change (`SeqAct_SetLOSBlocking_0`) in `skip`.
- The dumpster block `XComLevelActor_3` deleted. The compiler cuts the dumpster blocks' change
  (`SeqAct_AddDestructibleActorEvent_2`, which names both dumpsters' blocks) with it. The two cut changes follow
  each other on their branch, so they are one edit: `SeqAct_GetAllActors_2`'s output 0, link 1, written None in
  place; link 0 of the same output, the ladders' change, is kept. The Build's read-back: 22 ops reached from Level
  Loaded in `patch_bar`, 7 in the copy.
- Rework area `XComRebuildWorldDataVolume_7` (the west ladder's) given a centre (-1604, 336, 244) and a radius of
  190 (350.4 as shipped); the copy's volume reads DrawScale3D 0.542264 on every axis. A diagonal cover mark on
  (9, 22, 0) lies outside it after the sizing, and the compile no longer warns that a rework area holds the mark.
- `patch_hide_randomized_objects` with `script: false`: its one Level Loaded event off in the copy (94 ops
  reached as shipped, none in the copy), its parts kept.

**Variant b (`Patch137b`, URB_Trainyard, abduction):**

- `patch_trainyard`'s `SeqAct_ClearDestructibleActorEvents_2` in `skip`: the change acts on one pallet of
  barrels, and its last op leads to three ops. The Build led the link into it (`SeqAct_GetActorsTouchingVolume_3`
  output 0, link 0) to the first of the three and added two links after the output's eight. 51 ops reached as
  shipped, 48 in the copy.
- `patch_hide_randomized_objects` off as a level: none of the variant's four records streams it.

**Variant c (`Patch137cd`, URB_PoliceStation, data recovery):** `patch_policestation`'s `XComLevelActor_2`
deleted: a low cover block (`CoverPatch.Cover2x4`, 96 tall) over a flipped sedan on tiles (31..34, 7..8). No
change of the level's script names it. The view said of it "Adds low cover on 4 of its 8 tiles; the sedan fills
the rest": the map's saved tiles fill the front columns at storeys 0 and 1 and the rear columns at storey 0
only. The Build's start-tile rebuild of the block's old box took the cover off eight road tiles round the sedan
(`coverTaken 8`: (31..34, 6), (33..34, 9), (35, 7..8), storey 0), where the map's saved tiles have low cover.

A first build of c on the map's abduction record (`Patch137c`) never ended the battle's intro under a hidden run,
twice; a start of the game's own map on that record hung the same way (T-57), so c was built again on the data
recovery record, which streams the same patch level.

## The runs

Hidden sessions on the lab copy ([hidden_game.py](../../tools/lab/hidden_game.py)), read by the console's
`getall` and the game's log; a and b staged by `lab_install.py` into the test slot (the lab copy's map pack that
shares the slot's display name moved aside for those starts and put back), c by the editor's Play in game on a
test server started with `--dry-play`. Marked editor shots of every place and the game's own pictures are in
`private/shots/exp137`.

### Variant a

| Check | What was read | Result |
| --- | --- | --- |
| The copies streamed | The log streams the three copies, no plain `patch_bar` or `patch_hide_randomized_objects`; no line names a sequence op | Passed |
| Rule 1: the block deleted, its change cut | No `XComDestructibleActor_Action_DestroyActor` exists at all (two with the change running, EXP-136 b); the copy's `XComLevelActor_3` reads not attached | Passed |
| The fences' change off | All nine metal fence pieces read `bBlockUnitVisibility=True` | Passed |
| The ladders' change still runs | The map's two ladders read DrawScale3D z 1.001, the copy's hidden ones 1; a soldier ordered from the west ladder's foot to the roof ended on the roof ("moved 4 tiles", as EXP-136's climb of the same height) | Passed |
| The area sized | The copy's area reads the centre and the scale written; a soldier on the mark read in cover, flags 65540, value 50 | Passed |
| The whole script off | All 26 of the level's SquadVisiblePoints and all 26 DynamicVolumes at their saved places, none at (0, 0, -1000); both meld containers not hidden and blocking sight | Passed |

**Rule 1's cost, as seen.** The dumpster change names both dumpsters' blocks, so with one block deleted neither
dumpster gets its block's destroy action. The other dumpster (`XComDestructibleActor_61`) was destroyed by a
blast (its Health 0). After a full round the soldier north of it still read high cover toward it (flags 8194,
value 50, as before the blast), a move onto the dumpster's tile was refused, and the kept block
`XComLevelActor_1` still stood there, hidden and attached: rubble on the ground, and an unseen high block where
the dumpster was.

### Variant b

| Check | What was read | Result |
| --- | --- | --- |
| The copy streamed, the level off | The log streams `patch_trainyard_Patch137b`; no line names `patch_hide_randomized_objects`; `getall DynamicVolume` and `getall SquadVisiblePoint` answer that the class is unknown (never loaded) | Passed |
| The change off | The barrels the change takes have one swap action, on, as the barrels beside them that no change takes | Passed |
| The first op after it runs (Set Cover) | The six electric posts in the two areas read `bBlockUnitVisibility=False`, the two posts outside them True | Passed |
| The third runs (the vehicle ladders) | The map's eleven vehicle ladders read z 1.0001, the copy's eleven hidden ones 1 | Passed |
| The box stacks' change unchanged | Exactly 48 actors have two swap actions, one off and one on | Passed |

Three boxcars the brief expected Set Cover to take still block sight; they have `bCollideActors` False, so the
step's overlap test does not find them, with or without the cut (the posts in the same area were taken).

The added links come after the output's own, so the ops after the fork start in another order within the frame
than as shipped. Their choosers write lists of their own, their actions set different members and no actor is
taken by two of them, so nothing here could show the order; all of them ran.

### Variant c

The intro ended in 12.7 s. The log streams `URB_PoliceStation_CNH`, the fastrope intro's copy and
`patch_policestation_Patch137cd_Play`, no plain `patch_policestation`. The copy's `XComLevelActor_2` is not
listed by `getall` at all (its other five blocks are, attached).

Three soldiers placed round the sedan in XCOM's first turn, read after a round:

| Soldier | Tile | Cover read | The map's saved cover there |
| --- | --- | --- | --- |
| East of the rear | (35, 7, 0) | In cover, flags 541764 (low toward -x), value 30 | 541764 |
| South of the rear | (33, 6, 0) | In cover, flags 16779417 (low toward +y and +x), value 30 | low toward +y |
| South of the front | (32, 6), on the pavement's edge | In cover, flags 135441 (low toward +y), value 30 | low toward +y |

A move onto the front (32, 7) and one onto the rear (34, 7) were both refused. **The block added nothing a
soldier beside the sedan reads:** the sedan fills its whole length in the battle, and gives its low cover on
every side read. The view's "adds low cover on 4 of its 8 tiles" counted the tiles the block alone fills in the
storey above its base; the Build's start tiles, which took the cover off eight tiles there, are wrong until the
battle's rework of the area writes them again.

### The control: the game's own URB_Bar, `patch_hide_randomized_objects` as shipped

25 of its 26 DynamicVolumes, 25 of its 26 SquadVisiblePoints and 9 of its 10 areas stood at (0, 0, -1000); one
of each stood on the map's one meld container, at (-1393, -625), and the container read hidden. Its
`bBlockUnitVisibility` read True, not False as the script's Set LOS Blocking step was read to leave it.

## What it means

- The editor's own Build of a change cut (a None link beside a link that still runs, two changes cut by one
  edit, links added before a fork), of a script off, of a level off and of an area sized plays as the editor
  says (F-375).
- Rule 1 has a cost where a change names several parts: the parts kept lose what the change did for them
  (F-376). The view and the compile now say so.
- What a low cover block adds is read at its base storey (F-377); the view's words follow.
- What `patch_hide_randomized_objects` does, and what a map looks like without it (F-378).
- URB_PoliceStation's abduction record does not start under a hidden run (T-57).

Left in the lab copy: the three test-slot deploys and c's play. No game was left running.
