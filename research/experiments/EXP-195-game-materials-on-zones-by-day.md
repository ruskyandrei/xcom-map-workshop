# EXP-195 · Game materials named on zones, built by the project format, played by day

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run ·
[F-780](../findings-register.md#rendering) to [F-789](../findings-register.md#rendering)

The game run of stage M2's second half (built offline in [F-654](../findings-register.md#rendering)). A made wall,
floor, roof or ground shape now names a game material on a zone in the project itself, and the editor's own Build
writes it (F-653). [EXP-193](EXP-193-game-materials-by-name-on-made-pieces.md) played named materials at night through a
private hook; this run plays the real path by day and asks what that one left: what a wall's inside faces show at a
break (F-601), a raised floor broken from below and above (F-603), a roof, a building's wall that cuts down (F-602),
and a prefab's named pieces.

## What was built

- **The map**: URB_TruckStop_EWI, lit by day, its grid corner (-3840, -2304, 0), tiles 96, flat ground at z 0.
  27 made pieces in a strip north of the truck stop's buildings (tile rows 32 to 34, tiles 25 to 61), nothing of the
  map deleted, each case beside an untouched **twin**:

  | Case | Piece | Named |
  | --- | --- | --- |
  | T1-twin, T1, T1F | the crown wall look (`Wall_ExtCROWN_384A_FRACTURED`), 4 tiles, two storeys, same seed | T1: faces (slots 0 to 3) `Brick_LightGrey-Dirty_BLEND`, inside faces (slot 5) `Grass_GreenYellow` by a trial-only switch; T1F: the faces only |
  | R1, R0 | a 4 by 3 room of research outpost walls with a doorway, a made floor at 200 to 208 and a roof at 392 to 400, both breaking, a building volume round it | R1: the floor's top `MINST_DirtTile`, the roof's top `Brick_Brown`, the south wall's ground storey grass outside and `DrainPipeA` inside; R0 none |
  | P, P0 | a crown wall 2 tiles long and a 2 by 1 ground block, 32 tall, south of it | P (a prefab placed as a group): the wall's faces `BrickWall_C_MINST`, its crown `Stucco_DarkCream`, the block's top `WallBrickD_Tan`; P0 none |

- **The build**: the editor's Build, baked (`URB_TruckStop_M2bTrial`, 23.3 MB), 11 materials (4 twins) from 7 maps.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (the slot held another trial
  map, which it replaced). lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before
  the start and put back after the last check, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_TruckStop_M2bTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone"
  --step "wait 50" --step "key 0x91" --serve 1800`, then `ToggleFOW`. On this map `SetCameraYaw 295` (the default)
  looks north with west on the right of the picture, 115 south.
- **Aliens out of the way**: the first teleport into R1 revealed a pod 10 tiles south ("8 active aliens"); its three
  Sectoids scampered towards the rooms and were killed with `ExplodeIt 100 50 0` at their tiles (world damage 0, the
  log's frac lines read 0); a hidden pair east of P0 the same later. Five active Sectoids far south were left.
- **Blasts**: `aim <x> <y> --floor <n> "console ExplodeIt 192 1 35"`; each logged `FracLevelActor Damage Amount:35`.

## What the game did

1. **Loads clean: passed.** Turn 1 reached; the log names no trial material, no `bUsedWithStaticLighting`,
   `DefaultMaterial`, shader-map or `Incorrect destruction materials` line, at the start or after the reload. The rest
   is every lab3 log's, plus the convex cooking note of each made piece and one `PathBlockingVolume_0 has a NULL
   collision component`.
2. **Every named zone drew and lit as its twin, by day: passed.**
   - T1 and T1F: a light grey-cream brick from foot to crown on both faces, the dark crown kept, the pub base gone (the
     band is the face's first slot); the twin red brick over its panelling. North faces in shade alike.
   - R1's roof brown brick in even courses, R0's gravel asphalt; R1's south face, ground storey, an olive green-brown
     mottled grass under the beige band both rooms have, the upper storey the look's red brick.
   - P: rough stone-brick courses over the whole wall with a cream crown on top; its block's top a pale tan in large
     rectangular blocks; P0 red brick and panelling, an asphalt block.
   None black, glowing, checkered, stretched or seamed.
3. **The walls' breaks.** One blast south of each wall's middle broke a hole through each.
   - T1's and T1F's faces kept the grey brick round the hole, the twin its red brick and panelling; a second blast on T1
     made the hole larger, the grey brick still round it (**passed**).
   - **The inside faces (jambs and sills): flat near-black bands, untextured, on all three walls alike**, close up with a
     22 degree lens from two sides: T1's (grass named) as T1F's and the twin's (the look's own). Sills facing up in full
     sun as black as jambs in shade. No green anywhere on T1's cut faces (**answered: the named slot shows nothing**).
4. **The rooms.**
   - **Cut-down: passed.** With a soldier inside R1 and the cursor on the ground storey, both rooms cut down alike, R1's
     grass wall as R0's brick one; with a narrow lens the south wall of each is hidden whole. No grey or checker on a cut
     edge in either.
   - **The floors' tops drew black from above**, R0's dark-brown tile and R1's dirt alike, under the hidden roof and
     still after the roof broke; a soldier teleported onto R1's floor stood on it (z 278). The dirt was never seen.
   - **From below**: one blast on the ground storey under each floor. The soldier standing on R1's floor dropped to the
     ground ("Debugged invalid location"). Probing with `aim --floor 1` (a cursor that falls to z 80 means the tile is
     open): R1 kept one corner tile of floor, R0 none at that corner; the pictures showed a piece at that corner in both
     and the same sunlit pattern on both ground storeys.
   - **The roofs**: one blast on each from above broke both, a strip kept along the north side of each, R1's brown brick
     and R0's gravel; no grey or checker at the cut (**passed**).
   - **From above**: a blast on R1's last floor tile (on the floor, z 272) and on R0's same corner (the cursor fell to the
     ground there, as the tile was open) left both rooms down to their corner posts at storey 1 (**passed** for
     breaking; the material round a floor hole was not seen).
   - R0's brown floor debris lay on its ground; no debris was seen in R1.
5. **The prefab: passed.** One blast beside each wall: holes through both, P's stone brick kept round its hole on both
   faces and its cream crown kept; P0 its brick and panelling. The cut faces dark as on T1.
6. **Cover and walking: passed.** A soldier walked one tile by `goto` to the tile south of R1's grass wall: "stands on",
   `m_bInCover` True, cover 50; beside R0's, cover 50 too.
7. **Save and reload: passed.** A quicksave after the breaks, Load Game (the list opened on the old Ironman game's tab;
   `key Q` to the run's), `key 0x91` and `ToggleFOW` again: every hole where it was and every material as before, the
   soldier at cover 50.
8. **Second takes.**
   - R1's south wall from the room side (the drain pipe's sheet), from the north with a narrow lens after the roof
     broke: flat black on both sides of the doorway, in shade: **not seen**.
   - After the breaks R0's ground storey south wall was gone (only its corner posts drawn) while R1's stood. A soldier
     on R0's inside south-west tile read cover 0, on R1's cover 50: R0's is broken, not cut away. But R0's last blast
     went off on its ground at the north-west corner (its floor tile there was already open) where R1's went off on its
     floor: the blasts differed, and which one took R0's wall is not known (**unclear**).

Seen in passing: the combat log calls the battle's time 8:00 PM on this day-lit map; the test slot streams
`patch_truckstop`; a camera change among `aim`'s own steps sent the view far from the cursor; R1's floor kept a black
strip along its south wall to the end.

## What it means

- **A wall face's surface, a wall's crown trim, a roof's top and a ground shape's top** draw, light and keep their named
  look round a hole by day as their twins: they can be offered as built.
- **A building's wall** with ground and prop materials cuts down as its twin room's, keeps full cover and walking: it can
  be offered as built.
- **A prefab's named wall, crown and block** draw and break as the same pieces placed bare.
- **A wall's inside faces**: naming them shows nothing by day either; every made wall's break draws its inside faces
  flat black, the look's own included. The likely cause is light, not material: the inside faces are hidden when the
  map is baked and get no light of their own. Keep the zone off the offer (KB-146).
- **A raised floor's top in a made room**: it breaks from below and above where its twin does and drops a soldier on it,
  but by day its top draws black from above, the look's own too, so a named top cannot be judged there. The room's
  bake under the roof is the likely cause (KB-145).
- Named materials and broken pieces survive a save and a reload.

## Left open

- What a raised floor's named top looks like round a hole, in a room whose floor is lit (a light inside, or no roof).
- What the drain pipe's sheet looks like on the room side of a wall.
- Whether R1's grass wall broke less than R0's under the same blasts (the blasts were not the same).
- The quick build and plain Enemy Within were not played.

The run's pictures and log stay in the lab folder; none is kept in the repository.
