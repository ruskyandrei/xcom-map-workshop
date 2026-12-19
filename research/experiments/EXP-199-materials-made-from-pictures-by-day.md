# EXP-199 · Materials made from pictures: a kit of five on walls, ground, a room, a model and a prefab, by day

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving ·
[F-810](../findings-register.md) to [F-818](../findings-register.md)

The game run of stage L4a (built offline in F-800 to F-806). A user can make a material from their own pictures (a
colour picture and a DirectX normal map) and name it on a made wall's face, its band and its trim, a floor's or roof's
top, a ground shape's top and a model's slot; the Build writes the textures and an instance of `PROP_Objects` for it.
[EXP-196](EXP-196-cut-outs-glass-and-recipes-in-the-game.md) drew one such material through a private hook; this run
plays the real path with a real kit of five (a limewash, a blue dado band fitted once up a wall's foot, a sandstone, a
dune sand and a dry wash) and asks how close the game's look is to the kit's own preview pictures.

## What was built

- **The map**: URB_TruckStop_EWI, lit by day, its grid corner (-3840, -2304, 0), in the strip north of the truck stop
  (tile rows 32 to 34, tiles 25 to 61), each case beside an untouched **twin**, nothing of the map deleted. The map's sun
  travels along (-0.525, 0.560, -0.640): it comes from +x and -y, about 40 degrees up, so a wall's face 2 (south, -y)
  is sunlit and face 1 in shade.

  | Case | Piece | Named |
  | --- | --- | --- |
  | W1, W1-twin | the CROWN wall look, 3 tiles, to 390 | W1: both faces' surfaces limewash, both bands the blue dado fitted once |
  | W2, W2-twin | a low CROWN wall, to 96 | W2: both faces sandstone |
  | W3, W3-twin | the CROWN wall, to 390 | W3: the crown and strips (trim) limewash |
  | G1, G2, G0 | a ground patch 3 by 1 on the asphalt look | G1's top dune sand, G2's dry wash, G0 the look's own |
  | M1, M0 | one test crate model | M1's slot bound to sandstone, M0 its file's own |
  | R1 | a 4 by 3 room of research outpost walls, a raised floor and a roof, both breaking, no light inside | the floor's and the roof's tops sandstone |
  | P1, P2 | a prefab placed twice: a CROWN wall 2 tiles and a step 2 by 1 | the wall's faces limewash, face 2's band the dado, the step's top dry wash |

- **The build**: the editor's own Build, baked (`URB_TruckStop_L4aTrial`), with the workspace's assets folder; five
  instances `XMW_M_<id>_<digest>_PO`, 6.55 MB of textures (F-806). It was built before stage M3a's light for a break's
  inside faces (F-831), so its inside faces carry the old black.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (it replaced the trial staged
  there); lab3's `LWRMapPacks\Billys_Fix_Pack_V2` moved aside (a rename on the same drive) before the start and back
  after the run, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_TruckStop_L4aTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone"
  --step "wait 50" --step "key 0x91" --serve 1800`, then `ToggleFOW`. Soldiers were brought to the cases by
  `TeleportToCursor` in hops of about ten tiles. Pictures with `ViewLocation`, `SetCameraYaw 295` (looking along +y,
  +x on the picture's left) or 115, and straight down (`SetOverheadCameraParameters 16 1256 -89`) for the ground tops.
- **Measured afterwards**, with a few lines of Python in the out folder (not committed): the mean colour of sunlit
  patches in the game's pictures, the kit's previews and its colour pictures; and the dune sand's light against its
  normal map.

## What the game did

1. **Loads clean: passed.** Turn 1 reached; no `bUsedWithStaticLighting`, `DefaultMaterial`, shader-map or
   `Incorrect destruction` line and no line naming an `XMW_M_` material, at the start or after the reload. The rest is
   every lab3 log's, plus the convex cooking note of each made piece and model.
2. **Every case drew and lit beside its twin, by day: passed** (the room's floor top excepted, below).
   - W1: off-white limewash with ochre patches, a teal band at its foot; W1-twin red brick over panelling.
   - W2: warm yellow sandstone blocks in level courses of about 24 units, the look's brown cap and foot strip kept; the
     twin's panelling. W3: its crown off-white limewash with ochre patches over the look's brick; the twin's crown dark.
   - G1 rippled pale orange sand, one repeat along the patch; G2 flat pale tan hard-packed ground with small cracks; G0
     asphalt like the road round it. No stretch.
   - M1 sandstone blocks lit as a prop beside M0's cyan.
   - P1 and P2 alike: limewash faces, the dado at face 2's foot, the step's top dry wash.
   - R1's roof top sandstone in the sun, seen whole from outside. **Its floor top was seen only with the room cut
     away**, and then dark, as every closed made room's floor with no light inside (F-832): not judged.
   None black, white, magenta, checkered, glowing or stretched.
3. **The dado (W1): passed on face 2 and the ends; face 1 unclear.**
   - Face 2, close and nearly square on: from the foot, the look's own brown strip, a solid dull teal band about a fifth
     of the band's height, a thin line and a row of diamonds, plaster to the band's top, limewash above. One band, no
     repeat up the wall, continuous along the three tiles.
   - At the join (192) the mean colour is the same within 2 % above and below; with the picture's contrast tripled a
     faint straight line shows there.
   - Face 1 in shade: the camera stayed steep at yaw 115 whatever pitch was asked (four pictures); the face blue-grey
     plaster with brown patches, the band a narrow darker strip at its foot, the diamonds not made out.
   - The two 16-unit end returns show teal at their foot and a diamond a little lower than the face's row at the corner:
     the offset the build forecast (up to 11 units, F-803). KB-149.
4. **Colours against the kit's previews: measured.** Mean of a sunlit patch (game against preview, RGB):

   | Material | Game | Preview | Base colour | How the game differs | Light taken out (hue) |
   | --- | --- | --- | --- | --- | --- |
   | limewash | 181, 136, 110 | 197, 167, 139 | 213, 193, 170 | 16 % darker, pinker (hue 22 against 29) | 32 (base 33) |
   | dado teal | 73, 83, 77 | 70, 98, 95 | 87, 122, 125 | as dark, much greyer and greener (hue 147 against 175, saturation 0.06 against 0.16) | 186 (base 185) |
   | sandstone | 169, 116, 68 | 166, 119, 74 | 195, 147, 99 | within 2 % and 1 degree | 38 (base 30) |
   | dune sand | 207, 128, 74 | 225, 175, 111 | 220, 160, 92 | 22 % darker, redder (25 against 33) | 32 (base 32) |
   | dry wash | 188, 121, 80 | 208, 155, 104 | 192, 142, 93 | 19 % darker, redder (23 against 29) | 29 (base 29) |

   A trailer's sunlit white side nearby reads red 1.22 and blue 0.91 of its green: the map's afternoon light is warm.
   Divided by that, every hue comes back to its colour picture's within 2 degrees (the sandstone 8 yellower), and the
   game's brightness is 0.73 to 0.89 of the picture's. So the differences are the map's light, not the material: the
   teal suffers most, a warm light turning a cool colour grey.
5. **The normal maps: passed for the dune sand; plaster and sandstone not measured.** The straight-down picture of G1
   registered to the dune sand's colour picture (correlation 0.42 in one of the eight ways it can lie, under 0.06 in
   the others); the game's light (the picture over the colour) against the normal map's N.L with the sun: read as
   DirectX r = +0.29, read as OpenGL r = -0.23. The ripples are lit on the sun's side. The dry wash has too little relief
   to tell (r 0.0). On the walls nothing looked lit from the wrong side, by eye only.
6. **Blasts: passed.** One `ExplodeIt 192 1 35` south of each wall's middle, one `FracLevelActor Damage Amount:35`
   line each. W1 kept limewash and the dado round two holes, W2 its sandstone, W3 its limewash crown; the twins their
   own. The holes' inside faces flat black on all six (the package predates F-831). One burst on R1's ground storey
   broke its walls there and opened its floor and roof over that tile (the cursor fell to the ground at storeys 1 and
   2); the roof's sandstone top kept over the rest.
7. **Footsteps and bullet marks: not told.** A soldier walked five tiles over G1's dune sand; no log line names a
   surface or a sound. Bullet marks were not tried.
8. **Cover and walking: passed.** `goto` to the tile south of each wall's middle: W1, W1-twin, W2 and W2-twin each "stands
   on", in cover, cover value 50 (W1 and its twin CurrentCoverPointFlags 1).
9. **Save and reload: passed.** A quicksave after the blasts, Load Game (the list opened on an old Ironman game's tab;
   `key Q` to the run's), then the console on again: every hole where it was, every material as before, cover 50 at the
   twins.
10. **Glass in shade: one picture.** The convenience store's window on the street, a pane facing away from the sun:
    see-through, the floor behind it under a grey veil about a quarter darker than the floor beside it, no face of its
    own beyond that veil and its frame. The game's own glass shows little from its shaded side too (F-742).

Seen in passing: a room is drawn cut away (roof and near walls hidden, the rest dark inside) in some pictures whose
look-at point lies in or near it and whole in others; what decided it was not settled. The low wall's cap, the look's
own, took its broken twin's mossy top after the blasts. The combat log calls the battle's time 8:00 PM on this day-lit
map.

## What it means

- **A wall face's surface, a band fitted once, a wall's trim, a roof's top, a ground shape's top, a model's slot and a
  prefab's pieces** draw, light and keep their material round a hole by day as their twins: they can be offered as
  built. A dado fitted once reads as one band at the foot; its end returns sit a few units off (KB-149).
- **A floor's top in a closed made room** was not judged: the room needs a light inside to be seen (F-832).
- **The kit's colours come through**: what differs from its previews is the map's warm, dimmer light; a cool colour such
  as the teal turns grey under it. A user judging a material against its preview should expect that.
- **A DirectX normal map kept as it is** lights the right way on a ground top.

## Left open

- The dado's diamonds on a face in shade; the plaster's and sandstone's relief measured on a wall.
- A floor's top round its hole in a lit room; footsteps on PM_Dirt; bullet marks.
- The quick build and plain Enemy Within were not played.

The run's pictures and log stay in the lab folder; none is kept in the repository.
