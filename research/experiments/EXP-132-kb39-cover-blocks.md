# EXP-132: Long War's hidden cover blocks go with the pieces they stand in (KB-39)

Date: 6 December 2026. Status: **played** on the LWR v3 lab copy (beta 22), one hidden run (a second start after a
staging trap). Plan: `private/plans/done/bug-todo-b23-kb39-plan.md`, Part 2, K5. Finding: F-265 (verified).

## The question

The Build now takes a patch level's hidden cover block out of the variant's copy of the level when every map piece it
stands in is deleted or moved (tools/viewer/cover_helpers.py, the compiler's `streamHides`). On the Bar, with one
dumpster and one moving van deleted and the other dumpster kept: are the deleted pieces' tiles free of the blocks'
cover, walking and sight, and does the kept dumpster keep its block's high cover?

## What was built

A project on URB_Bar (`<lab>\scratch\kb39\projects\kb39_cover.json`, variant `Kb39_cover`): the dumpster
`XComDestructibleActor_61` deleted, and the first moving van deleted whole (its 14 parts: the cab
`XComDestructibleActor_101`, the base `XComLevelActor_1` and the rest); the other dumpster, `XComDestructibleActor_62`,
kept. The compiler's `streamHides`: `patch_bar: XComLevelActor_1, _25, _26, _40, _44, _46` (the dumpster's 2 by 2
block and the van's five), with two `cover-helper` notes. A quick Build (no relight) made `Kb39_cover.upk` and
`patch_bar_Kb39_cover.upk` (those six slots emptied), installed in the lab copy's test slot with
`lab_install.py install ... --game lab3`. The marked editor shot is `EXP-132-shots.json` (private/shots/kb39): the
deleted dumpster's place (1) and the tile north of it (2), the van's place (3), the kept dumpster (4) and the tile
north of it (5).

## The run

`hidden_game.py --game lab3 --map Kb39_cover --squad tools/viewer/tests/squad_default_lwr.txt --saving --no-aliens`.

- **First start: no patch level of the Bar at all.** The test slot's record uses Commercial Alley's display name
  (`installs.FIRST_MISSIONS[0]`), and Billy's Fix Pack V2 in the lab copy's LWRMapPacks has a line of the same display
  name: its intro and Commercial Alley's patch levels were streamed (`patch_commercialalley_ewi`,
  `patch_commercialalley_carflank`), neither `patch_bar` nor its copy (T-53's second trap, as in EXP-131). Nothing
  could be told there; the pack was moved aside for the second start and put back after.
- **Check 0, the copy streamed: passed.** The log streams `CIN_DropshipIntros_Kb39_cover`, `patch_bar_Kb39_cover` and
  `patch_hide_randomized_objects`; no line names plain `patch_bar`. At 8 s the copy's
  `SeqAct_AddDestructibleActorEvent_1` logs script warnings (Accessed None `Action`, `Target`): the action that
  destroys a dumpster's block with its dumpster finds nothing to act on; nothing else came of it.
- **Check 1, the deleted dumpster's tile walked: passed.** A soldier walked onto (-2640, -1296), inside where the
  block stood, and stood there with no cover (`m_bInCover` false, cover flags 0, cover value 0); the picture shows him
  on the dumpster's rubbish, no box on his tile.
- **Check 2, beside it: passed.** A soldier on (-2640, -1200), north of the block's place: no cover (false, 0, 0).
  With the block he would have had high cover to the south. The cursor stood at ground height on the deleted block's
  tile (-2736, -1392), and at 197 (on top of an obstacle) on the kept block's tile (-2352, -1392).
- **Check 3, the deleted van's tiles walked: passed.** Soldiers stood on (-2064, -1200), open car park, no cover, and
  on (-2160, -1296), with cover 50 whose side is the kept dumpster's block directly west of him, not the van's place.
- **Check 4, the kept dumpster (the control): passed.** A soldier on (-2352, -1200), north of the kept block: in
  cover, value 50, the full-cover icon by his health bar, against the dumpster's north side. Ordered into the block's
  tile (-2352, -1296), he did not move (the cursor on top of it at 197).
- **Check 5, sight across the deleted dumpster: passed.** A sectoid dropped at (-2609, -1585) south of the deleted
  place, a soldier at (-2641, -1105) north of it: in the shot view a standard shot, 100% to hit, 5 tiles, seen through
  the chain-link fence's railings, the line over the deleted dumpster's place.
- **Check 6, the tiles in a save.** A quicksave after the checks, read with `save_tiles.py` over x -2784 to -2208,
  y -1440 to -1152, the ground level: the kept block's four tiles occupied and with no floor; the deleted block's four
  with a floor, the one inside the fence's corner not occupied, the three along the fence occupied as in the map's
  baked tiles (the fence's). The column west of the van's place (x -2160) reads occupied after the battle's rework
  though a soldier stood on it: the kept block's east face touches that column; not decoded further.

## What it showed

The Build's copy of `patch_bar` without the deleted pieces' blocks plays as meant: the deleted dumpster's and van's
tiles are walked, give no cover and let sight through, and the kept dumpster keeps Long War's high cover. KB-39 is
fixed for a deleted piece; a moved piece (its block taken out too) was not played.
