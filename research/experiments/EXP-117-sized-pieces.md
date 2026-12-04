# EXP-117: pieces sized and mirrored (the size tool plan's stage Z0)

Date: 4 December 2026. Status: **played** ([F-318](../findings-register.md), [F-319](../findings-register.md)).
Played unattended in the LWR 2.x lab copy by the game-test skill, named with `--game lab`, aliens on; out folder
`<lab>\hidden-runs\size-z0`.

## The question

A project's `sizeBy` multiplies a piece's own scale on its own axes, and the Build writes it into the copy's
DrawScale3D. Read back from the built map, every copy stands at its size, with a negative determinant where mirrored.
What only the game can say:
- is each piece drawn at its size, and lit the right way out when mirrored;
- does the game make collision for it at a scale its mesh was never placed at (EXP-14 saw it cook a spawned copy's);
- does that collision block a walk and a shot, give cover by the new height, and break to the destroyed look at its
  size?

## The map

A hand-written project on URB_Bar (the generator kept in a scratch folder, not committed), built baked, map
`URB_Bar_Z0Sizes`. Two meshes the map places only at scale 1, each at four sizes, each size on an original sized where
it stands and on an added copy:
- FogPod (`FogPod.Meshes.FogPod`, a level piece; a simple box collision; about 117 by 117 by 124);
- Dumpster_A (`Dumpster_A.Meshes.Dumpster_A`, a destructible; convex collision; about 197 by 132 by 132, high cover;
  its destroyed look `Dumpster_A_Destro` has a box).

The sizes: 1.5 each way, 2 by 1 by 0.5 on its own axes (uneven), 0.6, and a mirror (FogPod across its own X, the
dumpster across its own Y). The copies stand in a row on the pavement before the bar (FogPods, y -144) and in the car
park (dumpsters, y -1296). Read back offline, every copy's DrawScale3D equals its size, and the four mirrored ones have
a determinant of -1.

## Run 1 (4 December 2026)

1. **Seen at its size: passed.** All fifteen pieces looked at (the small FogPod original stands off the grid, so it
   was only looked at) are drawn at their size and shape and lit normally. The mirrored dumpster has its lid's slope
   and front on the other side from the untouched one beside it. Props between the camera and its focus fade as the
   game fades any prop; the unmirrored ones fade the same way.
2. **Cover: passed for six of eight copies.**
   - Low cover (30) beside the small FogPod and beside the uneven and small dumpsters; high (50) beside both mirrored
     ones. No cover beside the uneven FogPod (62 high, flat).
   - The two 1.5 copies gave **none on any side**. The tile next to the box could not be stood on: the teleport was
     refused there, and the cursor would not land. A soldier on the tile beyond, visibly against the piece, read 0.
     This held on two sides of each. One aim put a soldier on top of the 198-high dumpster: the game has a floor
     there. See F-318.
3. **Blocks a walk: passed.** The cursor would not sit on a tile inside the uneven dumpster or the mirrored FogPod; it
   slid to the tile beside, so no move into them could be ordered.
4. **Blocks a shot: passed.** A Sectoid behind the 1.5 dumpster was hidden ("No targets available"). One behind the
   mirrored dumpster showed high cover (50) and could be targeted only by squadsight.
5. **Breaks at its size: passed.** An HE grenade broke the uneven dumpster copy into its destroyed look: an open,
   lidless tray of the same four-tile length and low height. Nothing was floating.

The game's log:
- At load the game cooked the dumpsters' convex collision at each new scale ("Cooking Convex For Actor ... Please go
  and set PreCachedPhysScale on the mesh"): 1.5, 2/1/0.5, 0.6 and 1/-1/1, once per scale.
- For the uneven FogPod original it said "Cannot 3D-Scale rigid-body primitives (sphere, box, sphyl)" and "Could not
  create new Shape". The same lines came when the uneven dumpster's destroyed look was swapped in. See F-319.

## Run 2 (4 December 2026): the uneven pod's collision

A new session on the same staged map (out folder `<lab>\hidden-runs\size-z0\c6`).

6. **An unevenly sized pod: no collision.**
   - `goto` onto the uneven FogPod copy's tile: the soldier stood in the middle of the flat pod, at pavement height,
     his legs inside it. The same happened on the uneven original in the street.
   - A Sectoid behind the copy was targetable with no cover (0), 100% to hit.
   - The 1.5 pod, with a Sectoid placed behind it the same way, blocked the shot: that Sectoid was never offered as a
     target. One placement put the Sectoid on top of the 1.5 pod, whose top is a floor.
   See F-319.

## What came of it

- The Build warns of a sized piece whose face ends 28 to 56 units into a tile (F-318, compiler `cover-gap`).
- The Build warns of a copy sized unevenly whose mesh's collision is a box, sphere or capsule (F-319, the writer's
  `collisionLost`, said in the Build's log).
- Sized and mirrored props and destructibles otherwise draw, block, cover, take shots and break as the game's own.

