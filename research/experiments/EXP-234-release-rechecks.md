# EXP-234 · Recheck ten open release bugs on current main

22 December 2026 · `06dac1dd` · [F-1039](../findings-register.md#toolchain) ·
[Bug register](../../KNOWN-BUGS.md)

These are offline rechecks. They cover compiler and page calculations, scratch packages
and predictions from stored records. No new game session or campaign was used. No trial
change below was saved to a project or installed in the game.

## Startup checks and lighting

**KB-76.** Preview a fresh LWR blank with `mapmaker blank Trial --size 128 128 9 --preview`.
Repeat at the sizes below. Compare with a compiler fixture starting at 52 × 39 × 8, requesting
those dimensions, and with each size already set in the export. Both an omitted stage and
a stage repeating the current dimensions were checked.

| Grid | Preview warns | Valid resize warns | Unchanged grid warns |
| --- | --- | --- | --- |
| 86 × 80 × 20 | No | No | No |
| 86 × 80 × 21 | Yes | Yes | No |
| 128 × 128 × 8 | No | No | No |
| 128 × 128 × 9 | No | No | No |
| 54 × 54 × 12 | No | No | No |

[EXP-160](EXP-160-startup-grid.md) and [EXP-220](EXP-220-terrain-costs.md) recorded failures
at 86 × 80 × 21 and 128 × 128 × 9. The checks above measure the warning gap only.

**KB-209.** Create unedited LWR maps in a disposable workspace. Compile, build, then run
`mapmaker check build <key> --only start`. Repeat the full-size case after
`mapmaker settings time <key> 13:00 --sky follow` and a full build. Read the floor records
with [tile_links.Map](../../tools/bake/tile_links.py).

| Grid | Build | Stored links | Reached on load | Predicted after rebuild |
| --- | --- | ---: | ---: | ---: |
| 45 × 54 × 12 | Quick, full and midday full | 18,556 | 2,412 | 2,430 |
| 37 × 41 × 8 | Quick | 11,378 | 1,499 | 1,517 |

All four had no incoming or outgoing links at the same 18 ground stops. At Y 12 and 13
they covered X 16–20, and at Y 24 and 25 they covered X 16–19. All were within rebuild
reach. [start_tiles.apply](../../tools/bake/start_tiles.py) with an empty change list and
`new_map=True` returned no edits. Adding only outbound links left reciprocal reach unchanged.
Recomputing those stops and their immediate neighbours changed 52 rows and added 232 steps.
On the midday copy, keep only predicted ordinary missing steps touching the 18 stops.
Re-encode and decode the container in memory. This added 214 steps, removed none, left
all non-floor stores unchanged and reached 2,430 stops by reciprocal steps from the centre.
The ground comparison with assigned and unassigned earlier packages gave the same counts.
No deployment failure was demonstrated.

**KB-208.** On the same four builds, repeat the bilinear lightmap sampling from
[EXP-216](EXP-216-starter-ground-colours.md). At X 480 and Y 64 or −930, the two
texture means were 169.20 / 161.55 on one side and 248.22 / 237.00 on the other, on
a 0–255 scale. Using [starter_draw.geometry](../../tools/bake/starter_draw.py) in memory
with the same lighting and its inset chart gave 248.22 / 237.00 on both sides.
At (660, −480) and (290, 384) the original means already differed by less than 0.3.
This tests the sampling explanation. It does not measure a new shadow cast across the join.

## Cover and objectives

**KB-1.** In the [compiler fixture](../../tools/editor/tests/editor_fixtures.py) use a
384-unit drawn wall with no openings and a high block beside it. Turn on Break together
without adding a prop. The compiler linked wall and block to group 1 with no warning.
A low block and a Blocker gave the same result. An invisible floor remained unlinked.
Disabling Break together removed the link. Separately, write the compiled high block to
a disposable URB_Bar package with [link_children](../../tools/bake/native_copy.py)
given wall group 1. On reopening, the block was hidden and invincible with no parent
link. Adding `XComDestructibleActor_223` as the group’s prop linked it to the block.
The wall damage result itself comes from [EXP-88](EXP-88-review-fixes-in-game.md).

**KB-55 and KB-59.** Repeat [F-314](../findings-register.md) with export 66’s URB_Bar
`StaticMeshActor_30` on tile (40, 10), with the Data Recovery hold from Z 512 to 704.
An empty area and a high block gave `mission-capture`. A real invisible floor cleared
it, as did the non-colliding bush alone, even with Floor off. Two copies at Z 512 and 594
gave a headroom warning across nine tiles. A bush above the invisible floor blocked one
tile in the estimate. In the [EXALT view calculations](../../tools/viewer/web/exalt_wiring.js)
with synthetic scene roots, the panel and highlight counted the original floor and
dropped it on deletion. An added invisible floor gave zero tiles and no highlight where
the ladder estimate counted one. Turning a base floor off could retain its original row.
These were direct calls to the page logic with test inputs, without a live browser.

## Ladders

**KB-105.** Rebuild the [Wildfire roof case](EXP-180-wildfire-roof-sight.md) with a fresh
export 66 and compare the original against three Quick builds. The sight edits disable
sight blocking on `XComLevelActor_621`, `_624` and `_625`. The blocks are the 22-piece
assembly over the east roof. Check all 19 ladders with the [build checks](../../tools/mapmaking/build_checks.py).

| Inputs | Predicted lost descents, by ladder suffix |
| --- | --- |
| Original | None |
| Sight edits only | 10, 25 |
| Blocks only | 10, 11, 25 |
| Both | 10, 25 |

With only the sight edits, ladders 10 and 25 still had both links stored.
Their feet came before their tops at queue positions 3,504 / 3,519 and 4,960 / 4,966.
On a disposable copy of the earlier combined package, insert two single-tile top volumes
ahead of the rebuild volumes. All 19 climbs then passed the prediction. The same 13,370
tiles were queued, the world container was byte-identical and two incomplete stored
ladder records remained. This separate ordering test did not measure actual descent in battle.

## Building lists

Use fresh native builds without relighting or tile rewriting, reopen the packages with
[buildings.survey](../../tools/bake/buildings.py), and compare actual memberships.
Volume numbers below are the suffixes of `XComBuildingVolume` actors.

- **KB-52.** Copy URB_Bar’s `XComDestructibleActor_0` to (1104, −912, 390) in a new
  building from (816, −1200, 384) to (1392, −624, 576). The compiler said the piece was
  in no building. The copy appeared on volume 9 floor 0. At Y −1536 or without the new
  building the message agreed with the package.
- **KB-63.** Make 96 × 96 × 64 ground blocks in URB_CommercialStreet. At (256, 256, 32)
  a block from non-colliding `XComLevelActor_129` was omitted from volume 3 floor 0.
  At (448, 256, 32) the control from `XComLevelActor_28` was listed. Both generated
  actors had collision. Reprocessing volume 3 with the same boxes retained the omission.
  Forcing the first donor’s copy at (640, −960, 32) included it in the unchanged volume
  despite its distance. On URB_MilitaryAmmo the same missing listing occurred on volume
  3 floor 1 with a retyped `StaticMeshActor_2` at (−1536, −576, 220). The control from
  `XComLevelActor_12` at (−1152, −576, 220) listed correctly.
- **KB-65.** Compare [listingsNow](../../tools/viewer/web/floor_listings.js) on Bar
  with the saved lists using exported rows, generated boxes and native box calculations
  supplied to the page logic. The one-storey wall from `XComDecoFracLevelActor_17`
  at (−1152, 864, 16) showed floor 0 with cutdown 2 but stored cutdown 1. The two-storey
  control agreed at 2. Ground from `XComLevelActor_131` at (−1000, 600, 220) showed
  no entry but stored floor 1 with cutdown 0. A 384 × 288 slab from `XComFracLevelActor_3`
  at (1300, 1270, 240) showed volume 8 floor 0 where the package had no entry. At Z 252
  both gave floor 1 with cutdown 0.
