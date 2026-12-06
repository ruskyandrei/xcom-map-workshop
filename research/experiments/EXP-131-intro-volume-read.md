# EXP-131: the landing intro reading Long War's evac volume (the Skyranger place plan, stage 2 again)

Date: 6 December 2026. Status: **played** on the LWR v3 lab copy (beta 22), runs a to d. Plan:
`private/plans/done/skyranger-place-plan.md`, stage 2 (F4's "the chain reads the squad's place another way").
Findings: F-356 (the read works, by hand and as the Build writes it; the intro's group number is the map's play
count's, not Long War's line).

## The question

EXP-130 found the squad's pawns already in the dropship's cabin when the landing intro's event fires (F-350), so the
intro could not tell where Long War had landed the squad. Long War's LZ mutator destroys the map's dropship volume and
spawns one where the line it picked lays it out, and XCOM has a Kismet action, Get Extraction Volume, that finds the
first `XComBuildingVolume` with `IsDropShip` at run time. Does that action, run at the intro's event, read the volume
at the zone Long War picked, and does a flight chosen by it land there?

## What was built

**The probe (runs a and b).** EXP-130's T1 build of the atrium mall project (`<lab>\scratch\skyranger-s2`: zone 1
off Long War's list, zone 2 inside the mall at (-1393, -2161, 64) facing north, the only Long War line, so Long War
always lands there) with its intro copy made again as stage 1 has it (the Skyranger place (-517, 3815) set by hand,
flight 07, the ship leaving), then a chain written by hand in front of the variant's case: Get Extraction Volume into
an object variable, Get Location and Rotation of it, Get Vector Components, a log node (the X, Y, the volume and
`GroupNumber`, its comment printed), four Compare Floats against a box of 192 each way round zone 2's volume place
(-1393, -2208), and then either a log node, a clone of the case's Set Location at flight 02's place behind zone 2
(-2591, -3977) and the remote event `CIN_PlayDS_02`, or a log node and the case's own Set Location. The node is
XComGame's, imported anew; its one variable link as `Default__SeqAct_GetExtractionVolume` has it (`ExtractionVolume`,
written). Installed with `lab_install.py ... --game lab3` after the old deploy was taken out (EXP-130's staging trap);
Billy's Fix Pack V2 moved aside for the runs and put back.

**The Build's chain (runs c and d).** The same project built in full by the editor's Build with stage 2 as it is now
(`builds-t3b`): the Long War line written half a unit higher (`StartLoc=(X=-1393,Y=-2161,Z=64.5)`), the chain of one
zone (zone 2's box -1441 to -1345, -2256 to -2160, 96.25 to 96.75, to flight 02 at (-2591.4, -3976.7) yaw -6748) and,
the Skyranger kept, the end's Set Location of the ship to the Skyranger place (-517, 3815). No log nodes. Run d's
package (`builds-t3c`) is the same with the intro copy made again without the end (`intro_copy.py` with the Build's
own arguments but `--end`), so the kept ship stays where the flight landed.

## The runs

Each: `hidden_game.py --game lab3 --map Atrium_mall --squad tools/viewer/tests/squad_default_lwr.txt`.

- **a**: the log's Kismet lines, at 9.95 s: `-1393.000 -2208.000 XComBuildingVolume_0 0` with `EXP131 read`, then the
  same with `EXP131 zone 2`; no `EXP131 no zone`. Long War's own lines: one line for the map, `#0`, `Spawn Point 1
  Location: -1201.00,-1777.00,48.00`, and its log named the map's own volume `XComBuildingVolume_2`, gone after the
  intro (destroyed). The intro ended at 19.0 s and its level unloaded. After it the only drop ship volume was
  `XComBuildingVolume_0` at (-1393, -2208, 96). Five soldiers stood on zone 2's points; the fifth, whose point holds a
  trash can (F-352), was left at (-2378.9, -3698.6, 190.3): beside flight 02's place, as in EXP-130's run H, where
  the Skyranger place itself stood there; in EXP-130's runs that fell through it was left on the street at the
  Skyranger place. **The read gives the zone, and the flight landed behind it.**
- **b** (pictures taken earlier and more often in the intro): the same two lines at 8.51 s. The frames show the
  ship coming down with its gear out by a red-brick and a cream building, then on the ground with its ramp down and a
  soldier walking off beside a lamp post and a planter with a Meld canister: not the street of the Skyranger place,
  though nothing in them names the spot. A console readback typed during the intro printed nothing (the console does
  not answer while the cinematic plays), and the game wrote no picture after it.
- **c** (the Build's chain with the end): Long War's `Spawn Point 1 Location: -1201.00,-1777.00,48.50` (the lifted
  line); the level's one drop ship volume `XComBuildingVolume_0` at (-1393, -2208, 96.5). After the intro the intro's
  level was still in, its rig (`SkeletalMeshActor_6`) exactly at the Skyranger place (-517, 3815, -4.604) and the ship
  beside it: the picture there shows the Skyranger on the street by the brick shop front, none at flight 02's place.
  The soldier of point 5 stood at (-867.1, 3817.0, 190.3): the same place about the rig as in run a (350 units off its
  side, the offset (2, 350) in the rig's frame both times), so he rides with the rig, and this run could not tell where
  the flight had landed. **The end moved the kept ship to the Skyranger place (F3).**
- **d** (the same chain without the end): the same line and volume; the rig exactly at flight 02's place
  (-2591.43, -3976.71, -4.604), the ship (`SkeletalMeshActor_2`) beside it, every other actor of the intro's level
  round it, the soldier of point 5 at (-2378.9, -3698.6, 190.3) as in run a. The picture at flight 02's place shows the
  Skyranger parked on the street by a lamp post; at the Skyranger place no ship, only the shadow the Build baked there
  for the kept ship (run d's package alone leaves it so). **The Build's chain read zone 2's volume and the flight
  landed behind zone 2.**

## What it gives the plan

- Stage 2 is built on the read (F-356): every zone Long War lands at by a line with an evac gets an entry, its box
  round where that line's volume stands; zone 1's lands at the Skyranger place, another behind the zone.
- The intro's `GroupNumber` printed 0: a test play's. It is the map's play count's (`GetSpawnGroup`), so in a
  campaign a map of several landings can play another group's flight wherever Long War lands; zone 1 gets an entry
  on such maps for that reason.
- Plain EW keeps every landing's own volume, and which is first in the actor list varies by map: the Build writes
  the lines half a unit higher and the boxes are a quarter of a unit up and down, so only a volume Long War spawned
  matches (F-356). Long War reads the lifted line as it is (its points at 48.5) and the squad stands on the zone's
  points as before (runs c and d).
- A soldier left where the ship landed (F-352) moves with the rig: with a kept ship and the end he ends at the
  Skyranger place, in the air, as the `landing-blocked` warning says.

## Pictures

In the runs' out folders under `<lab>\hidden-runs\exp131` (not committed): `intro1`, `intro2` (run a: the ship's hull
close up; black), `rig_place` (a wide street with a raised pavement and lamps, the one soldier on it, no ship),
`zone2` (the mall's tiled floor, five soldiers by a glass-fronted cafe), `t1`, `t2` (run b, above); `sky_place` and
`flight02_place` in `c` and `d` (above).
