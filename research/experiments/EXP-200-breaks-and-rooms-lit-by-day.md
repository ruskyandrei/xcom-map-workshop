# EXP-200 · A made wall's break lit as the game's, a wall's inside material, and made rooms with a light inside

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving ·
[F-836](../findings-register.md#rendering) to [F-844](../findings-register.md#rendering)

The game run of stage M3a (built offline in [F-834](../findings-register.md#rendering)).
[EXP-195](EXP-195-game-materials-on-zones-by-day.md) found two defects of made pieces by day: the faces inside a hole
blasted in a made wall drew flat black, in full sun too (F-781), and a raised made floor under a made roof drew black
from above (F-783). The first was the Build's light bake, which traced the sun to those buried faces through their own
wall (F-831, fixed); the second the game's own rule, a closed room with no light inside is dark (F-832), so the trial's
rooms now have a light in each storey. A wall's `inside` zone is offered with the fix. This run plays the same walls at
the same places, so EXP-195's pictures are the "before", and asks whether the breaks now light as the game's own walls'
do, what a material named on the inside looks like, and whether the rooms' floors draw lit.

## What was built

- **The map**: URB_TruckStop_EWI, lit by day, its grid corner (-3840, -2304, 0), in the strip north of the truck stop
  (tile rows 32 to 34), laid out as EXP-195's with the same seed. The sun comes from +x and -y, about 40 degrees up.

  | Case | Piece | Named |
  | --- | --- | --- |
  | T1-twin, T1, T1F | the crown wall look, 4 tiles, two storeys, same seed | T1: faces `Brick_LightGrey-Dirty_BLEND`, inside (slot 5) `Grass_GreenYellow` in the look's own mapping; T1F: the faces only; the twin nothing |
  | R1, R0 | EXP-195's 4 by 3 rooms of research outpost walls with a doorway, a raised floor and a roof (both breaking), **a point light in each storey** (brightness 0.35, radius 512) | R1: the floor's top `MINST_DirtTile`, the roof's top `Brick_Brown`, the south wall's ground storey grass outside and `DrainPipeA` inside; R0 none |

  The game's own pieces for reference: the store's north wall (in shade), the garage's east wall (toward the sun), the
  store's floor and the garage's raised deck.
- **The build**: the editor's own Build, baked (`URB_TruckStop_M3aTrial`, 23.8 MB), from a schema 24 project, no
  trial-only switch.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (it replaced EXP-199's trial).
  lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the start and put back
  after the run, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_TruckStop_M3aTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone"
  --step "wait 50" --step "key 0x91" --serve 1800`, then `ToggleFOW`. Blasts as EXP-195's:
  `aim <x> <y> --floor <n> "console ExplodeIt 192 1 35"`. Brightness was read from the run's pictures as Rec.601 luma
  (0 to 255) over the same pixel boxes in this run's and EXP-195's pictures taken with the same cameras, by a few lines
  of Python kept with the run.
- **Aliens**: a teleport south of R1 revealed two pods far from the trial ("4 active aliens"); no turn was ended, so
  none acted.

## What the game did

1. **Loads clean: passed.** Turn 1 reached; the log names no trial material and no `bUsedWithStaticLighting`,
   `DefaultMaterial`, shader-map or `Incorrect destruction materials` line, at the start or after the reload.
2. **The three walls after one blast each: passed.** The same three holes as EXP-195's, the same shapes. Close up with
   EXP-195's cameras (22 degree lens) from the south and from the north:
   - the sills (facing up) and the east-facing jambs, in the sun, draw lit and textured, a brown streaked face, on all
     three walls; the west-facing jambs (turned from the sun) stay dark;
   - in the same pixel boxes, sunlit sills read 36 to 56 (EXP-195: 22 to 27), the east-facing jamb 45 to 48 (22), the
     west-facing jamb 22 (28 to 33); the brick face beside them 124.6 in both runs, so the faces are unchanged.
3. **Against the game's own walls: passed.** The notes' tile for the garage wall falls in its open doorway (one frac
   actor took 17, no hole); a second blast on the doorway's north piece blew its upper half off. Its cut top, facing up
   in the sun, draws a lit brown wood-grain face of the same hue as ours, 35 to 46 (ours 36 to 56); its end jamb toward
   the doorway 27. The store's north wall broke to the ground; its cut jambs in shade draw near-black, 21 (our jamb
   turned from the sun 22). A made wall's break is now lit as the game's walls' breaks are.
4. **T1's grass on the inside: drawn, but not as grass.** From above with a 10 degree lens, T1's sills are an olive-brown
   face with smooth smeared streaks along them (RGB 62, 47, 28), where T1F's, the look's own, are a darker brown wood
   grain with dark flecks (48, 36, 23). So the named material reaches the faces (EXP-195 showed nothing), but the grass
   reads as a dirty earthy smear, not as grass, and from the south at the play camera's distance it can hardly be told
   from T1F's or the twin's. It would pass for a wall's broken inside; a user who named grass, or any patterned
   material, would not recognise it.
5. **The rooms with a light inside.**
   - **Floor tops from above: passed.** With the cursor on storey 1 both rooms' roofs and upper walls are cut away; R0's
     floor top shows its dark grey square tiles, R1's its mottled dirt, evenly lit, neither black nor washed white, the
     inner wall faces lit pale (median luma R0 56, R1 48; EXP-195's the same floors 18 and 17, flat black). The game's
     store floor (white checker tiles) reads 153, its garage deck 29 and 38: ours sit between them, nearer the deck.
   - **The ground storeys**: lit, their walls pale, nothing black.
   - **R1's inside sheet: passed.** From the north with the cursor on the ground storey, R1's south wall shows on the room
     side the drain pipe's sheet both sides of the doorway, brown panels with pipe fittings and round plates, lit; R0's
     the look's pale wallpaper. EXP-195 never saw it.
   - **A floor broken from above: unclear (not seen).** One blast on each room's floor (storey 1) took the whole floor at
     once, the roof and most of the upper walls with it; no floor was left round a hole, so the named top round a break
     was not seen and no blast from below could follow. The upper walls' broken tops (the research outpost look's own
     inside faces) drew a lit brown wood-grain face.
6. **Nothing else changed: passed, the roofs not seen.** The walls' faces before the blasts are EXP-195's to the pixel
   box (124.6 against 124.6); R0's red brick and R1's olive grass on their south faces as before. The roofs were not seen
   whole: the cutaway hid them while the cursor was low, and the floor blasts took them.
7. **Save and reload: passed.** A quicksave after the breaks and Load Game (the list opened on an old Ironman game's tab;
   `key Q` to the run's): the walls' picture after the load differs from the one before by a mean of 0.02 per pixel, the
   rooms' by 0.75; every hole and every lit inside face as before, the soldier where he stood.

Seen in passing: the notes' garage wall tile lies in the garage's open doorway; a `ViewLocation` on a building's wall
line cut that building's walls away at any lens (the store's and garage's close pictures showed their insides), and a
look-at a few tiles outside it showed the wall whole; the `key ESCAPE` of the post-load cure opened Long War's pause
menu when the console already worked, and a second one closed it (both in the game-test skill now).

## What it means

- **A made wall's break is lit as the game's walls' are** (F-831 verified in the game): the faces inside the hole that
  are turned to the sun are lit and textured, as bright as the game's garage wall's cut faces, and those turned away are
  as dark as the game's. KB-146 stays out.
- **A wall's `inside` zone draws what is named, in the look's own mapping**: the material is stretched over each long,
  thin inside face, so a patterned material reads as a smear of its colours. It is harmless as built (it reads as a
  broken inside), but it does not show the named material as a user would expect: it needs a mapping of its own
  (world-scaled, as the faces' are) before it is offered as a way to show a material. KB-153.
- **A made room with a light inside draws its floor's top and its inside walls lit**, as the game's own roofed floors
  are (F-832 verified in the game); a material named on the room side of a wall is seen.
- What a raised floor's named top looks like round a hole is still not seen: a 192 blast leaves nothing of a 4 by 3
  room's floor.

## Left open

- A floor's named top round a hole (a larger room, or a smaller blast).
- The roofs whole in this build (they were EXP-195's and unchanged by the fix; not looked at).
- The quick build (its inside faces take the wall's one texel, F-834) and plain Enemy Within were not played.

The run's pictures, log and measuring scripts stay in the lab folder; none is kept in the repository.
