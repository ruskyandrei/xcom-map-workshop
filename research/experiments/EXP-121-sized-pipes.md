# EXP-121: drain pipes sized taller, climbed with their new loops (F-325)

Date: 5 December 2026. Status: **passed, played by hand**; the unattended hidden runs never got past the battle's
intro ([T-53](../findings-register.md)). Hidden runs by the game-test skill, out folders `<lab>\hidden-runs\exp121-*`.

## The question

A user's video showed a soldier climbing a drain pipe sized 2.11 as tall only as far as the unsized pipe reaches,
then standing on the roof ([F-325](../findings-register.md)). The Build now writes a sized ladder's
`LoopAnimations` for its new height. The run was to show the climb played to the roof.

## The map

The user's project (a generated snow map, `Frostbite_cove`, on EWI_ChryssalidHive), built quick with the fix and
staged in the test slot. Its three sized pipes, read back from the built map:

| Copy | Donor | Size (Z) | Climb (storeys, the compiler's ends) | Loops: donor, written |
| --- | --- | --- | --- | --- |
| `XComLadder_19` | `ARC_DrainPipeA_192` | 2.11 | 6 (floors 195 to 594) | 0, 3 |
| `XComLadder_20` | `ARC_DrainPipeA_192` | 2.11 | 6 (floors 195 to 594) | 0, 3 |
| `XComLadder_21` | `ARC_DrainPipeA_256` | 2.13 | 8 (floors 195 to 706) | 1, 5 |

The plan for each pipe was to put a soldier at its foot and order him to the roof tile, with `console slomo 0.2`. Each console
reading takes about 2 s, so the slow motion lets several land inside one climb. Then read his height through the
climb and on the roof: passed if the highest reading before he stands is within a storey of where he stands.

## The starts

1. **LWR v3 lab copy:** the game stopped while loading. An older copy of the map in the copy's
   `LWRMapPacks\LWRExtended` made its name ambiguous, and the game would have used that one. It was moved out of
   the game's folders.
2. **LWR v3 lab copy, twice, and once to probe it live:** the intro never ended. The test slot's display name
   (Commercial Alley Redux) has a line in the Billys_Fix_Pack_V2 map pack, and that line won, so the pack's
   Commercial Alley intro and patch levels were streamed onto the map.
3. **LWR 2.x lab copy** (no map packs), the map's own intro streamed: the intro never ended.
4. **LWR 2.x lab copy, the user's own build of the project from 01:09, without the fix:** the same.
5. **LWR v3 lab copy with Billy's pack moved aside for the run**, the map's own intro streamed: the same. The pack
   was put back after.

In every hung start the map loaded, the squad was placed and the tile rebuild finished. Then Long War's
`why=PostLevelLoaded` line repeated about 600 times, `m_bTacticalIntroDone` was never set, and no shot or console
command reached the game. The project's builds of 29 November ended the intro in 10 to 13 s on the LWR 2.x copy. The
user's own build got through the intro in the user's own game. Every one of these builds logs the box collision of
the three pipes as not scalable (F-319).

## Played by hand

The project was built with the fix and played by hand in the user's own LWR v3 copy the same night. All three pipes
played the climb to the top, and the map played through.

## What came of it

- F-325's fix is verified. The built map holds 3, 3 and 5 loops on the three pipes. The game's climb reads the
  ladder's own `LoopAnimations` (`XGAction_ClimbLadder.SimulatedInit`). Played by hand, each climb went to the top.
- T-53, open: hidden runs of this project's builds of 5 December never end the intro. The loops are not the cause:
  the build without them hung the same way.
