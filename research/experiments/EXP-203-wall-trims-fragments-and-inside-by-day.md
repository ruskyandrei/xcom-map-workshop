# EXP-203 · A made wall's trims, fragments and inside, and a band's end returns, by day

19 December 2026 · LWR 3.00.01, the LWR v3 lab copy (`--game lab3`) · one hidden run with saving ·
[F-852](../findings-register.md#a-walls-trims-body-and-fragments-the-asset-library-plan-stage-m3b) to
[F-862](../findings-register.md#a-walls-trims-body-and-fragments-the-asset-library-plan-stage-m3b); KB-154

The game run of the asset library's stage M3b (built offline: a made wall's faces take their trims apart from what the
face shows, another look's or none; a choice of smaller or larger fragments; a material on the faces a break shows in
a mapping of its own). It stands on [EXP-195](EXP-195-game-materials-on-zones-by-day.md)'s and
[EXP-200](EXP-200-breaks-and-rooms-lit-by-day.md)'s map and strip, so their pictures compare, and it looks at two
things left over: the fitted band's end returns that stage L4b fixed (F-803, F-811) and whether a made wall throws the
brick chunks a map's own brick wall does (F-851).

## What was built

- **The map**: URB_TruckStop_EWI by day (grid corner (-3840, -2304, 0)), two lines of made walls north of the truck
  stop's store: line S on y 768 (faces B south toward the sun and the store, faces A north), line N on y 960 with a
  corner at its east end. Every wall is URB_Bar's crown look (`Wall_ExtCROWN_384A`), two storeys, each case beside a
  twin with nothing of stage M3b written.

  | Case | What it is |
  | --- | --- |
  | S-none, S-door | face B with no trims (S-door with a doorway in its middle tile) |
  | S-other, S-window | face B with the Fast Food dining wall's trims (S-window with a window) |
  | S-both | face A the Bar's inside wall with no trims, face B the Fast Food trims |
  | S-mirror | S-other mirrored across its thickness by the page's Mirror: the Fast Food trims on the north face |
  | S-crown, S-coping | the trims in dark cream stucco: the whole crown (the look's shared trim slot), or face B's Fast Food cornice alone |
  | S-band | a checker material from pictures fitted once up face A's band, both ends free |
  | N-look, N-smaller, N-larger | fragments as the look, Smaller, Larger (24, 50 and 10 by the Build's readback) |
  | N-inside-picture, N-inside-grass | the inside zone in the checker (repeat 96) and in `Grass_GreenYellow` (repeat 192), each in its own mapping |
  | N-join | two walls mitred at a corner, the Fast Food trims on both inside faces |

  The map's own reference: the store's north wall `TS_WallStoreEast` (`XComDecoFracLevelActor_26`), a brick wall with
  its chunks and debris piles.
- **The build**: the editor's own Build, baked (`URB_TruckStop_M3bTrial`), from a schema 24 project; not rebuilt for the
  run.
- **Staged** into lab3's test slot with `lab_install.py install <package> --game lab3` (it replaced the slot's last
  trial). lab3's `LWRMapPacks\Billys_Fix_Pack_V2` was moved aside (a rename on the same drive) before the start and put
  back after the run: 50 files and the same total size, both checked with a listing.
- **The run**: `hidden_game.py --game lab3 --map URB_TruckStop_M3bTrial --saving --squad
  tools/viewer/tests/squad_default_lwr.txt --out <out> --timeout 7000 --step "waitlog 240 m_bTacticalIntroDone" --step
  "wait 50" --step "key 0x91" --serve 1800`, about 3,270 s, ended by `send <out> quit`; `ToggleFOW` at the start and
  again after the load. Blasts `aim <x> <y> --floor 0 "console ExplodeIt 192 1 35"`. On this map `SetCameraYaw` 295
  looked along +y (west on the picture's right), 115 along -y, 250 north-east, 160 south-east, 85 south-west.
- **Aliens**: two pods were woken by teleports (a Sectoid pod south of the store, a pair south of line S's east end)
  and killed with `ExplodeIt 150 50 0` on their tiles (world damage 0); six Sectoids were left, none active. No turn
  was ended.

## What the game did

| Check | Result | Evidence |
| --- | --- | --- |
| 1. Loads clean | passed | Turn 1 by day. No line about a missing material or mesh; only every lab3 run's lines and each made wall's collision cooked at load (`FracWall_192/288_...`, the 26 made walls). |
| 2. Trims None | passed | S-none's south face brick runs flat to the cap and its panelling to the ground, no crown, no skirting ledge, no gap or light strip; the twin's dark crown and foot ledge beside it. Its north face keeps CROWN's crown. Lit alike. S-both's north face (the Bar's inside wall) rises straight to the cap where its twin's has the overhang and the foot ledge. |
| 3. Another look's trims | passed | S-other's and S-both's south faces: brick under the yellow slatted Fast Food cornice with its red rail, the red Fast Food skirting at the foot; their north faces their own (CROWN's on S-other, the Bar's inside wall bare on S-both). |
| 4. The mirrored wall | passed | From the north S-mirror carries the Fast Food cornice, S-mirror-twin CROWN's crown beside it; from the south its face is CROWN's. It stands on its tiles (actor at (-2016, 768), yaw 180; its cap from above in line on x -2016 to -1824). |
| 5. Doorway and window | passed | S-door's south face flat to the cap, the doorway's head and jambs whole, the far side's panelling seen through it. S-window's opening cut cleanly through the panelling under the Fast Food cornice, the Fast Food skirting unbroken below it. A soldier walked through S-door's doorway and back (F-852). |
| 6. Crown and coping in another material | passed | S-crown's whole crown pale cream on both faces, its twin's dark brown; S-coping's deep south cornice flat cream stucco with its lip, its north crown CROWN's dark brown. S-crown's skirtings were hidden (line N in front of the north side, a van on the south). |
| 7. The band's end returns | passed | Both ends of S-band: the checker goes on round the corner at the face's heights, the square boundaries level across the corner, the east end's arrow wrapped round the edge, the green foot bar continuing; the next column starts about two thirds of a square in. |
| 8. Fragments | passed | `obj dump` of each wall lists one `ChunkHealth` per fragment: 24, 50 and 10, as the Build's readback. One blast each from the north side: 8 of 24, 6 of 50 and 4 of 10 fragments broken. N-look lost two medium pieces of its lower storey, N-smaller a narrow ragged notch of small pieces, N-larger one long broad slab; nothing left in the air. |
| 9. The inside zone | passed, jambs not seen | The checker wall's up-facing cut faces show the checker as itself: red and cream squares of one size all along, blue arrow heads in the cream squares, the green bar along one edge. The grass wall's cut face is an even olive and brown mottle with fine dark specks, not EXP-200's smooth streaks. The twin's cut faces the look's brown wood grain. An upright jamb of the checker wall was never close enough to read an arrow's direction on it. |
| 10. The mitred join | passed | From inside the corner the two Fast Food cornices meet at the same height along one diagonal, the caps mitred with them; no gap, no light through, no cornice past the other. The skirtings were hidden by a wall in front. |
| 11. Chunks (F-851) | answered in part | The store's wall leaves heaps of loose brick chunks and piles along its break; a made wall breaks clean, nothing on the ground at its foot. After four made walls had broken, the level still held only its 30 built chunk components (`XComFracDecoComponent`), each parented to one of the map's own walls, none to a made wall: the game makes no chunks for a made wall at run time (F-859, KB-154). Slowed pictures (`TimeDilation 0.05`) of blasts that broke the store wall with made walls showed grey rubble and small brown bits in the air, but no slowed picture had a made wall's own break in frame (F-862). |
| 12. Cover and walking | passed | A soldier beside S-none's bare south face and one beside its twin's: both `m_bInCover` True, cover value 50, flags 257. Through S-door's doorway: north 1 tile and back, the path drawn straight across the wall line at the doorway. |
| 13. Quicksave and load | passed | `key F10` (a checkpoint of 855,702 bytes), Load Game on the run's tab (`key Q` off an old ironman game's): the walls, both kinds of trims, the inside's checker and every break as before; the same views differ by a mean of 0.03 to 6 grey levels, the rest the fog, which a load brings back (`ToggleFOW` again made the view as before). |

Seen in passing:

- From the south, a `ViewLocation` on line S's wall line between two walls left the wall just west of the look-at
  undrawn: S-both in one picture, S-mirror in two (with the look-at moved 192 north as well); a wider picture and a
  picture from above showed both present and in place (F-861).
- In slowed time a `ViewLocation` in the blast's own line glides at the slowed speed, so the pictures show the camera
  half way; `aim`'s own camera keeps the blast's tile at the picture's corner (F-862).
- At yaw 115 the camera stayed steep whatever pitch was asked (F-818's trap again).

## What it means

- **Per-face trims can be offered as built**: another look's cornice and skirting draw on the named face only, in that
  look's trim material, cut cleanly at openings, mirrored onto the other face by Mirror, mitred at a corner.
- **Trims None can be offered as built**: a flat face to the cap, no gap or step, the look's cover and walking kept.
- **The Fragments presets can be offered as built**: the game breaks the same blast into visibly smaller and larger
  pieces, and holds the counts the Build wrote.
- **The inside zone's own mapping can be offered as built**: a named material reads as itself on the faces a break
  shows (the checker's squares even with its arrows, grass a mottle), where EXP-200's stretched mapping made a smear.
  KB-153's fix is seen in the game.
- **The band's end returns are fixed in the game** (F-803, F-811; KB-149's fix seen).
- **A made wall has no chunks**: the map's brick walls leave heaps of loose bricks round a break, a made wall none. That
  is F-851's second case: the game does not make them at run time. KB-154 until the Build writes chunks for made walls.

## Left open

- An upright jamb of the checker inside, close, to read the arrow's direction on it.
- Whether a made wall throws any loose bits in the air in its first second (a slowed picture with a made wall's break
  in frame and a fixed camera).
- S-crown's skirtings and the join's skirtings (hidden in every picture).
- Why a made wall next to a look-at on its wall line was left undrawn (F-861).
- The quick build and plain Enemy Within were not played.

The run's pictures, log and report stay in the lab folder; none is kept in the repository.
