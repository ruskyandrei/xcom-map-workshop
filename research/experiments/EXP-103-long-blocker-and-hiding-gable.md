# EXP-103: a cover blocker 64 tiles long, and a gable that hides with its floor, in the game

Date: 28 November 2026. Status: **played: every check passed** ([F-148](../findings-register.md) verified; one
observation open as [F-251](../findings-register.md)). Played unattended in the LWR v3 lab copy (LW Rebalance 3.00.00
beta 19) by the game-test skill, named with `--game lab3` (the folder Steam ran was the user's own LWR v3 copy, never
touched). The fixes batch plan's game run 4.

## The questions

1. **D2** (cover blocks past 16 tiles): a block past the old bound has one rebuild volume that reaches a long way, so
   the battle works out many of the map's tiles again as it starts. Does a 64-tile blocker load, wall off what it
   crosses along its whole length, leave the tiles either side as they were, and start without a visible wait?
2. **F2** (Hides with its building's floor): does a piece with no collision, ticked to hide with its building's floor,
   hide in the game with the floor it stands in? It is the first time the Build lists such a piece.

## The maps

Built quick by the merged branch against the lab copy and staged by Play in game (a test server with `--dry-play`):

- **D2LongBlockerOnTheBar**: URB_Bar as it is with one blocker (no cover) filling tile column x 40 (world x 1056 to
  1152) from y -3072 to 3072, 96 units high: across the whole map, the street included.
- **D2LongBlockerOnTheCleare**: URB_Bar with Clear map's Pieces part, one made asphalt ground over the whole grid, and
  the same blocker.
- **URB_TrainSt_F2Stat_f2f1**: URB_TrainStation with the far gable (`XComLevelActor_201`, a wall with no collision)
  ticked; the build lists it on the station building's floor 2 beside the near gable, which the map lists itself.

## Runs

1. **F2.** With a soldier in the hall on the ground floor and the cursor's storey changed (it is the 3D cursor's
   storey inside the station that decides what hides, not the active soldier's), wide shots of each end of the hall
   from outside and inside: with the cursor on the ground floor the far end shows only its lower storey, the upper
   band with its two arched windows and railing gone, no lone wall standing where the upper floor was; with the cursor
   on floor 2 the band is drawn. The near gable, which the map lists, hides and shows the same way. Passed.
2. **D2 on the Bar as it is.** Map load to the battle's start 18.9 s, against 19.3 s for the same Bar with small cover
   blocks on the same copy that morning (EXP-101). The squad landed east of the blocker. Moves across it at rows 4,
   20 and 35 from either side: every one refused or ended on the near side, every soldier at ground height (none
   climbed onto it); moves along the same side worked. The quicksave's tiles (`save_tiles.py`): column 40 no floor
   and occupied on every row read, columns 39 and 41 with their floor. Passed.
3. **D2 on the cleared Bar.** Start 18.6 s. The same moves across refused or stopped on column 39; the same soldier
   then stood on column 41 from the east side. Tiles: columns 37, 38, 42 and 43 open floor, 39 floor, 40 no floor and
   occupied, 41 floor. Passed.

Seen on both D2 maps and not asked: every tile of column 41, the block's +X side, carries the occupied bit with its
floor (the build's own tiles have it too), while column 39 does not; a soldier still walked onto column 41. Recorded
as F-251, open.

## What it settles

- A cover blocker 64 tiles long builds, loads without a visible wait and walls off its whole length; the rebuild
  volume's reach costs no start time that shows.
- F-148: a piece with no collision ticked to hide with its building's floor hides with it in the game.
