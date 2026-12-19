### EXP-197: the asset view's light against the game

One hidden run of the asset library's stage L3b trial on the LWR v3 lab copy: a baked URB_TruckStop_EWI, day-lit, with
the specimen model placed twice (once cut into two meshes) beside a copy of the map's drum pallet, set check by check
beside the asset view's pictures of the same models (its Bake preview and its live light) and the map view's, with
numbers read from the pictures. Recorded in
[EXP-197](../../research/experiments/EXP-197-the-asset-views-light-against-the-game.md).

- Passed: everything drawn in place, textured and glowing; the sun-facing sides lit, as the Bake preview draws them
  and not as the page's live light (the game's south face 65.7 luma, the preview's 25.1, live 3.2), so KB-123 is a page
  bug; the cut model lit as one; shaded sides dark grey, not black; sharp shadows north-west of each model; the model
  in the same sun as the drums.
- Failed: the scene's grade. The Bake preview and the asset view's As in map pictures are darker and warmer than the
  game (0.78 to 0.82 of its luma on faces turned to the sun, 0.38 to 0.49 on faces struck at a slant; red over blue
  1.41 to 1.46 against 1.24 to 1.29): KB-125.
- Unclear: cover. The game's cover agreed with the Build's stored tiles at three tiles south of the model, but none of
  them is one the Build gives the model's cover.
- [Findings](../../research/findings-register.md) F-640 to F-646 new; F-630 and F-631 updated with what the run
  showed, and the register's open list. [Known bugs](../../KNOWN-BUGS.md) KB-125 new; KB-123 unchanged. The
  [game-test skill](../../.claude/skills/game-test/SKILL.md) gains URB_TruckStop's camera yaws and two traps (`goto` and
  `aim` reset the yaw; `ShowHUD` hides nothing).

How a user or an agent finds it: the experiment note and F-640 to F-646 in the findings register (F-641 holds the
preview's measured limits in lines a guide can use); KB-125 in the known bugs; the game-test skill's camera notes. No
editor command, help or shipped skill text changes: this records a game run.

Checked: the run's log and pictures (kept in the lab folder, none in the repository); `run_tests.py repo`.

Known gaps: no soldier stood on a tile the model gives cover; no editor picture shows a model's shaded sides, so check
5 was judged against the preview's sunlit faces; plain Enemy Within and a quick build were not played.
