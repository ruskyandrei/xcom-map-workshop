# EXP-243 · Radar clearance in a Data Recovery battle

23 December 2026 · LWR 3 lab copy · Baked builds · F-1056 · KB-226

## Above

On a shared map, place a radar under an intact steel deck one storey higher.
Start Data Recovery via the marked lab copy with the capture and radar resources.
Compare the turn-one [saved tiles](../../tools/lab/save_tiles.py) with the
matching base package. Inspect the same site on both levels.

The array had four usable adjacent destinations. Its rotating antenna projected
through the deck 192 units above it. In the nine tiles around that point on
the upper deck, ten directed diagonal links were missing and two cover words
differed. All four straight neighbours of the central tile remained.

Move the array into open air and a second one off a two-lane passage. Read the
same comparisons on a fresh save. The upper deck matched its base grid for
all movement links and cover. The matching view now showed clear decking.
All four immediate neighbours of each of four arrays and two capture devices
were connected both ways to the operative and squad. Both rows of the passage
remained open. The operative took full cover next to the shifted array and a
click started a hack. The test stopped short of completing the hack.

## Below

In a further build without the extra particles from [EXP-242](EXP-242-pod-effects-on-upper-floors.md),
look one storey below the passage. With fog disabled, requested floor 0 and
`LastShownFloor` 1, the upper deck cut away. The active radar above it
was still visible along with objective graphics and a unit silhouette.
The lower deck had no corresponding obstacle. The first-turn Data Recovery
grid agreed with the base outside the changed objective and pod sites.

The four `XComRadarArrayActor` records belong to the mission stream.
They have skeletal mesh components and no saved floor component in this build.
The base map hosts the shared building. The
[streamed actor pass](../native/building-cutaway.md) has its own conditions.
This evidence does not establish whether the active radar can follow the
deck's hiding rule or how it appears with normal fog. No script or visibility
flags were changed for the experiment. All runs restored the isolated copy.
