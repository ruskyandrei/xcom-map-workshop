# EXP-151 · The map maker's worked example in the game

14 December 2026 · the LWR v3 lab copy, hidden runs · the example is
[tools/mapmaking/examples/freight-yard](../../tools/mapmaking/examples/freight-yard/README.md)

The freight yard is the first map made only with the `mapmaker` command and its skill: a cleared train yard cut to
30 by 30 tiles, a workshop and a boxcar pasted as prefabs, made ground, the base's pods and Meld moved by the
generator, dusk. Its baked build came from a workspace's own test server (the walk-through's last build, revision 6,
29.3 MB). Nothing made this way had been loaded in the game. The build's package folder was staged into the lab copy
with `lab_install.py install` and started by `hidden_game.py --map FreightYard` with the default Long War test squad.
Two runs; the pictures are kept privately, and what they showed is said here.

## What was asked, and what was seen

| Check | Result |
|---|---|
| The map loads to the first turn; the squad stands on the project's landing | Passed. Ready at 56.8 s, no hang. The six soldiers' places read back within a unit of the six places of the project's zone (tiles 22 to 26 by 23 to 26), in both runs. |
| Aliens stand at the pods the generator moved | Not testable on Long War: its pod mutator replaced every pod of the map (`XComPodSpawnMutator: NumPods = 4`), as it does on the game's own maps ([EXP-72](EXP-72-spawns.md)). Ten Sectoids stood by the mutator's four pods. The moved pods are in the built package; where plain Enemy Within puts its aliens was not run. |
| A soldier walks from the landing in at the workshop's front door | Passed. The first move ended on the door's inside tile (18, 18), cut short by an alien coming into sight; the second ended on tile (18, 16) inside. |
| A soldier climbs the ladder to the workshop's roof | Passed. The build's ladder stands with its foot at tile (19, 9); a move of three tiles ended on the roof tile (19, 10) at height 328. |
| The game's picture against the editor's | Passed for the place and the hour: the workshop with its roof cut away, the boxcar and the wagons on the sidings, the forklift and crates, the fog pod's green glow, the floodlight posts past the edges, the fence and containers, ground everywhere, warm low light. The lit patch on the ground before the workshop's front wall reads as in the editor's eye-level picture. The wall lamps' own fittings were not seen: the game cuts the walls off below them at the zooms tried. |

## The first run's stray pieces were the lab copy's, not the map's

In the first run three thin black rods stood by the workshop's door and a Skyranger stood on the ground by the squad;
neither is in the project. The log showed why: the battle streamed a fast-rope intro and Commercial Alley's patch
levels, and not the map's own dropship intro. The lab copy holds a map pack with a record of the test slot's display
name, and Long War looks a map's streamed levels up by that name (the staging trap noted with T-53 in the
[register](../findings-register.md)). With the pack's folder moved out of the copy's map-pack folder for the second
run, the log listed `CIN_DropshipIntros_FreightYard` and none of the other levels, and the rods and the grounded
Skyranger were gone. The pack was put back after the run.

## What this does not show

- The moved pods and Meld on plain Enemy Within, or on Long War with its spawn mutators off.
- The two declared routes walked end to end, the apron's ladder, the boxcar, cover in a fight: the offline checks
  (the build's floors and links, the cover audit, the play check's rooms, doors, routes and sight lines) passed on
  this build, and only the door and the roof ladder were walked in the game.
- The two maps the trial agents made (a harbour customs yard and a diner car park) were not loaded.
