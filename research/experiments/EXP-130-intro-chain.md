# EXP-130: the landing intro reading where the squad landed (the Skyranger place plan, stage 2)

Date: 6 December 2026. Status: **played** on the LWR v3 lab copy (beta 22), eight hidden runs (A to H). Plan:
`private/plans/done/skyranger-place-plan.md`, stage 2's run (F4). Findings: F-350 (the read finds the cabin, not
the zone; corrects F-346), F-351 (a place west of the origin stopped the Build), F-352 (a soldier left in the air).

## The question

Stage 2 put Kismet nodes in front of the variant's case in its intro copy: read where the squad's first soldier
stands when the intro's event fires (Get Location and Rotation of the named slot variables, Get Vector Components),
compare it with each landing zone's box (Compare Float), and play the zone's own flight at the zone; a squad in no box
falls through to the Skyranger place and its flight, as in stage 1. With the Skyranger kept, the ship then moves to
the Skyranger place at the intro's end. Does the read find the zone, and does the flight land there?

## What was built

The user's atrium mall project (a cleared URB_OfficePaper_EWI) copied into `<lab>\scratch\skyranger-s2`, with its
first zone left off Long War's list and a second zone placed for the experiment inside the mall at (-1393, -2161),
facing north, flight 02 behind it at (-2591, -3977); the Skyranger set by hand at (-517, 3815), yaw 16384, flight 07,
kept on the map. Builds, each installed in the lab copy's test slot with `lab_install.py ... --game lab3`:
- **T1**: a full build with the chain and the end move.
- **T1b**: T1 with the chain and no end move. **T1c**: kept, no chain. **T1d**: T1b with three log nodes cloned from
  the intro's own `SeqAct_Log_1` (the slots, the X and Y read, the zone's branch).
- **T1h**: T1 with the intro copy made again without the kept ship, so its level unloads at the end as with the
  Skyranger hidden. **T1i**: T1h with the Skyranger place moved to flight 02's place right behind zone 2.
- **T2**: a full build with the Skyranger hidden and the squad landing at the first zone.
- Run F played EXP-129's build A (the intro copy as before this plan).

T1b, T1c, T1d, T1h and T1i keep T1's map package and change only the intro copy, so their map carries T1's light bake
of the kept ship: run G's picture shows a Skyranger-shaped shadow on the street at the Skyranger place with no ship;
run C's real hidden build shows none there.

## The runs

Each: `hidden_game.py --game lab3 --map Atrium_mall --squad tools/viewer/tests/squad_default_lwr.txt`, a wait for
`m_bTacticalIntroDone`, then console readbacks (`getall XGUnit Location`, `getall XComUnitPawn Base`,
`getall SkeletalMeshActor Location`, `getall LevelStreaming PackageName`) and shots with the fog off.

- **A (T1b)**: the squad at zone 2 (the log's `Spawn Point 1 Location: -1201.00,-1777.00,48.00`), five soldiers on
  their points, one in the cabin over the street at the Skyranger place. The ship and its rig at (-517, 3815) after
  the intro, nothing at flight 02's place. The intro's frames show the street at the Skyranger place, not the mall.
  **The chain fell through.**
- **B (T1)**: the same, and the end move had nothing to move. Its flight previews (below).
- **C (T2, hidden, zone 1)**: all six on zone 1's points; the intro lands at the Skyranger place (flight 07's low
  street landing); at the end `ActivateLevel CIN_DropshipIntros_Atrium_mall 0 0 1`, no ship and no shadow left.
  **Passed.**
- **D (T1d)**: the log nodes printed (values only, no comment): at 8.62 s, 0.75 s after the stream line, the eight
  slots (Soldier1 to Soldier3, Soldier5, Soldier6 and Mec1 held soldiers' pawns, Soldier4 and Mec2 none) and the read
  `-0.001 339.215`: the dropship's cabin at the rig's place in the intro's level. The zone's branch never printed.
  The pawn read stood at (-1393, -1681) after the intro. **The read cannot give the zone (F-350).**
- **E (T1c, no chain)**: the same soldier in the cabin as in A, B and D: not the chain's doing.
- **F (build A, zone 1)**: all six on zone 1's points, none in the air.
- **G (T1h, the ship leaves)**: zone 2, the copy's level unloaded at the end, the same soldier left in the air over
  the empty street.
- **H (T1i, the flight behind zone 2)**: the same soldier left in the air beside flight 02's place, at
  (-2379, -3699), z 190. Readbacks during the intro (10.6 s and 13.2 s) found all six riding the ship in.

The soldier left behind is always the fifth unit (`XGUnit_6`, pawn `XComFemaleLevelIIMedium_1`), its `Base` None, at
cabin height; the units go to the points in order, and zone 2's point 5 (-1585, -1777) holds a trash can the project
copied there. The T1 build's compile notes had warned of it (`landing-blocked`: the trash can stands on soldier point
5). F-352.

**Flight previews at the Skyranger place** (run B, `ce DS1` to `ce DS8`, a shot 5 s after each): DS2, DS3, DS4, DS6
and DS7 showed the ship coming down at the street place or the stand-ins on its ramp; DS5 a high camera on the
street's buildings; DS1 and DS8 still the tactical camera at 5 s (both events ran to their end lines). The real
soldiers did not move.

## What went wrong on the way

- **The first install kept old landing lines.** `lab_install.py install` over an older deploy of the same variant
  writes no landing-zone line when the variant has lines already (`installs.plan_variant_lz`), so the first start
  landed at the old deploy's zone. Uninstalling the old record first fixed it; every later install went that way.
- The first start of run A died on an intro shot typed during the level's blocking load (the game wrote no picture in
  20 s); started again.
- The first full build stopped at the intro copy on the Skyranger place west of the origin (F-351, fixed).
- Billy's Fix Pack V2 was moved aside under `LWRMapPacks` for the runs (its line for the test slot's name replaces the
  slot's record, as in EXP-121 and EXP-129) and put back after.

## Pictures

In the run's out folder under `<lab>\hidden-runs\exp130` (not committed), three kept in `private/shots/exp130/`:
`a2_fow_-517_3815` (run A: the Skyranger parked on the street at its place, a unit's bar over its back),
`c3_fow_-517_3815` (run C: the same street empty, only a street lamp's shadow), `g2_fow_-856_3815` (run G: a
soldier standing in mid-air over the street inside the baked ship's shadow, no ship).

## What it gives the plan

- Stage 2 stops at stage 1 (F4): the intro's level can't tell where the squad landed, so every landing plays the
  Skyranger place's flight, as stage 1 does. The chain, its nodes and its reads are kept on the branch
  `skyranger-place-chain`, not merged. Not tried: reading the place in the map's own Kismet and handing it to the
  intro by remote events.
- Stage 1's place, flight, kept ship and hidden ship behave as built (runs A to E for the kept ship, C, G and H for the
  hidden one).
- A piece on a soldier point leaves that soldier in the air at the intro's Skyranger: the existing warning now says
  so (F-352).
