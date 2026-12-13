# EXP-150 · The quarry's missing floors and battle start

13 December 2026 · [F-393 and F-394](../findings-register.md) · KB-75 and KB-76

The test map is a cleared `CSmallScout_Badlands` with three drops of 192 units, two roads with bends between
the slopes, service stairs and twelve ladders. These were development builds. The mission was opened directly
in Long War Rebalance with six soldiers. There was no campaign save.

## A flat surface at a tile boundary

The grid's level volume starts at Z 192. An upper ledge is a made plate of the ground role. Its only drawn
face is the top. Its solid extends down through the storey. At Z 832 the compiler found a floor under all
six starts, yet the package had no floor record for any of them.

At (82,38,10) the stored flags were `0x20001`. A floor trace against the package hit the top at 832 with
an upward normal. At (77,40,10) the same piece gave the same trace and the stored flags were `0x4a2821`.
The wider rebuild volume reached both tiles. The difference was the initial tile selection.

The upper plate's box in the compiler report was `[-5088,576,-3168,6720,832,832]`. Passing that box alone
to [changed_tiles](../../tools/viewer/scene_metadata.py) with the package's grid selected zero tiles.
The first Z index is 10 and the last is 9. The [initial tile pass](../../tools/bake/start_tiles.py) also
visits tiles near other changes and old floors. That explains how pieces standing on the plate can mask the
problem on part of it. The large empty regions also occurred across the northern rim.

Raising the same box half a unit selected all six starts. In the next build the ground, faces and roads
shared that offset. That build also included dressing changes. The stored movement graph connected all
six starts to 6,757 destinations on foot, excluding the Scout roof. The test below reached those starts
in battle. The missing-floor version was checked offline only.

## Same layout with three fewer unused height levels

| Grid | Mission | What happened |
|---|---|---|
| 86 × 80 × 21 | Landed Scout | Two launches stopped before soldier control. Both reported an out-of-virtual-memory error. |
| 86 × 80 × 21 | Crashed Scout | One launch stopped at the same stage with a fatal error. This version also had a site office. |
| 86 × 80 × 18 | Landed Scout | The intro ended at 14.84 seconds. Input returned at 22.23 seconds. |

Both failed landed launches found the starts and completed the spawn searches. Different sound banks loaded
immediately before the errors. The sampled peak process commit on the second launch was about 944 MiB. The
log line alone does not establish a shortage of host memory or a faulty sound bank.

For the second landed build only the grid height changed in the authored layout. The three drops, the
landing and the pieces stayed in place. Both builds wrote 52,241 movement links. The extracted floor
coordinates, flags, cover directions and movement lists compared equal. The 18-level build passed the
earlier failure point with all six soldiers present at Z 899.66 to 899.68. A nine-tile order took one
soldier from (79,40) to (70,40) on the first bend.

The 18-level grid is a verified workaround on this site. Whether height alone, total grid size or a
combination with this map's contents triggers the failure is still open.
