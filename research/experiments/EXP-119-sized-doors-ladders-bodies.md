# EXP-119: doors, ladders and physics assets sized (the size tool plan's stage Z3)

Date: 4 December 2026. Status: **played: passed after a fix** ([F-322](../findings-register.md),
[F-323](../findings-register.md)). Played unattended in the LWR 2.x lab copy by the game-test skill, named with
`--game lab`, aliens on. Out folders: `<lab>\hidden-runs\size-d` (run 1) and `<lab>\hidden-runs\size-d2` (run 2).

## The question

The game's maps never size a door, a ladder or a physics asset. The Size tool sizes them all (decision S2), and the
plan asked for one run of each family:
- a door: its hinge, its frame's place, its swing;
- a ladder: both ends of its climb;
- a body: does it rest, and what does a blast do to it?

There was also a question about ladders. The compiler's ladder check counts a sized ladder's climb points 76 along
its unscaled facing and its scaled height plus 8 up. The bake's link predictor put the same offsets through the
scaled matrix. The two give different climbs for some sizes, so the run would tell which the game does.

## The map

A project written by a script in a scratch folder (not committed), with overrides of `sizeBy` alone, built baked:

| Piece | Size | What the compiler said |
| --- | --- | --- |
| `XComLadder_3`, the west wall's ladder, facing +X | run 1: 0.8 as tall; run 2: 1.15 as tall | run 2: `ladder-climb` (its top over the roof's level) |
| `XComLadder_4`, the north wall's ladder, facing -Y | 0.5 as deep along its facing | climbs |
| `XComInteractiveLevelActor_4`, the bar's west door | 0.85 as tall | `off-grid` (sized) |
| `XComInteractiveLevelActor_26`, a north door | 1.2 as wide | `off-grid` (sized) |
| `KAsset_0`, a body in the street | 1.5 each way | nothing |
| `KAsset_1`, a body in the street | half as high | nothing |

The ladders' LWR helper ladders in patch_bar were hidden with them, so they were the only ladders near the bar.

The two ladder sizes of run 1 were picked so the two readings part:
- 0.8 tall climbs by the compiler's reading and not by the bake's;
- half as deep climbs by the compiler's reading and not with the 76 scaled.

## Run 1 (map URB_Bar_DSized)

The game read the doors and bodies at their built sizes, but both ladders at DrawScale3D (1, 1, 1.001).

1. **The 0.8 ladder climbed to the roof.** Its top ended at the parapet's foot, as the unsized ladder's does.
2. **The half-deep ladder climbed to the roof.** It stood against the wall, as the unsized ladder does.
3. **The shorter door:**
   - Walked through: passed. A soldier walked straight in from outside, 3 tiles.
   - Open: the leaf lay flat along the inside of the wall beside the doorway.
   - A gap above the leaf: not judged, since the game cut the wall down around the door in every view.
4. **The wider door:**
   - Closed: passed. Seen from the alley with the wall full height, the leaf sat flush in its opening, overlapping
     nothing at its sides.
   - Sight: a Sectoid dropped inside was not seen by the soldier outside the closed door. It was offered only by
     squadsight, through another soldier, at 100% to hit. Whether the door would stop that shot was not tried.
   - Walked through: passed. A soldier walked straight in, 2 tiles.
   - Open: the leaf lay flat along the wall, like the shorter door's.
5. **The bodies:**
   - Both were drawn at their sizes and rested on the ground: passed.
   - A grenade between them moved neither: their places and turns were the same to the last digit 4 and 12 seconds
     after.
6. **Control: the map's unsized door `_6`** also lay flat along its wall when open. So the sized doors' open pose is
   the game's own (the EXP-118 run's report had read its open door as standing square to the wall: wrongly).

The ladders' readback explained checks 1 and 2. patch_bar's script sets every ladder of the map's kinds to
DrawScale3D (1, 1, 1.001) when the level loads (EXP-03), copies included. The two climbs were those of unsized
ladders and said nothing about the readings (F-322).

## The fix, and run 2 (map URB_Bar_DSized2)

The Build now puts a ladder's size on its mesh component's Scale3D, which the script leaves alone; the actor's
DrawScale3D stays the donor's. The west ladder was sized 1.15 as tall instead, so that a size kept would show in
the picture and in the climb.

- `getall XComLadder DrawScale3D`: both clones (1, 1, 1.001) again: the script still ran.
- **L1, the 1.15 ladder: passed, its size kept.**
  - With the wall shown full height, it rose clearly above the parapet and cornice, its top standing free over the
    roof's edge.
  - Ordered from beside its foot to the roof tile beyond it, the soldier went to the ground-floor tile under that
    tile and not up. That is the no-climb the compiler warned of.
- **L2, the half-deep ladder: passed.**
  - It climbed to the roof.
  - Whether it stood about 15 units further from the wall could not be settled: two close views along the wall
    disagreed.

## What came of it

- **Doors and bodies keep their sizes in the battle and behave as the game's own** (F-323): no warning beyond the
  off-grid one a sized door already gets.
- **Ladders are sized on their mesh component** (F-322). In Long War too, a sized ladder is drawn at its size and
  climbs from its foot to the floor its top reaches.
  - Its points are 76 along its facing and its scaled height plus 8 up, as the compiler counted them. A ladder made
    taller or shorter needs a floor at its new top; the compiler warns when there is none.
  - The bake's link predictor and the page's end marks now count the same way.
- Decision S2 holds for these three families: they are sized, and the Build warns of what is known to go wrong.
