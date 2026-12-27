# EXP-250 · Painted holes on Portent's roofs

27 December 2026 · LWR 3.00.02 · [F-1063](../findings-register.md#rendering)

## Original map

Opened `DLC2_1_Portent` with no project edits. The shop roof around the large
air conditioner had gaps through which the wooden floor and furniture showed.
A click near (−1488, 1392) picked the room floor. With Snap off, a pasted air
conditioner landed at Z 18. The warehouse roof near the skylights also had gaps.

Compared the [saved floor positions](../../tools/viewer/scene_metadata.py) of
each roof with the triangles of that actor's exported GLB, transformed to world
coordinates. At each saved XY, required a triangle at the recorded Z within
0.01 game units. Each actor below has `bPreventChunkRemoval` set. The numbers
are the suffixes of `XComFracLevelActor` in the original level.

| Actor | Painted out | Triangles in export 66 → 67 | Floor positions missed in 66 → 67 |
|---|---:|---:|---:|
| Shop roof 3 | 37 of 120 | 1,034 → 1,364 | 53 → 0 of 187 |
| Warehouse roof 8 | 5 of 98 | 1,034 → 1,088 | 6 → 0 of 131 |
| Warehouse beams 10 | 3 of 60 | 1,332 → 1,440 | No floor records |

The other 1,216 components retained identical mesh files. The shop's damaged
walls 9, 40, 42, 44 and 45 of class `XComDecoFracLevelActor` allow fragment
removal. The saved decoration flags agree with the broken edges on those walls.
The editor keeps their openings.

## Battle comparison

One hidden direct Abduction run loaded the original package. LWR added its
normal streams, including `patch_portent`. That patch supplied no replacement
roof mesh. The separate map-pack variant did not load. With fog off, overhead
views showed continuous roofing beside the shop's air conditioners and around
the warehouse skylights. The upper-floor cursor gave the following readings,
64 units above the recorded surfaces.

| Tile | World XY | Floor Z | Cursor Z |
|---|---|---:|---:|
| (26, 15, 5) | (−1393, 1391) | 274 | 338 |
| (48, 19, 8) | (719, 1775) | 450 | 514 |

The warehouse roof obscured the beam undersides. Their export follows the
same flag. The game exited normally and the lab's configuration, saves,
packages, map-pack listing and temporary files matched the initial snapshot.
Plain Enemy Within and edited builds were not played in this check.

## Editor and build checks

The same shop click and paste now land at 274. A warehouse paste lands at 450.
Break opened a hole to the room, Repair closed it, and undo and redo followed
both states. A prefab copy of the shop roof caught Drop to Surface at the
same height. The [workspace check](../../tools/mapmaking/tests/test_page_steps.py)
uses the roof and one floating unit without the rubble that could catch a drop.

In a [scratch build](../../tools/bake/tests/test_native_durability.py), one
blast at fragment 91 cut only that fragment out of the protected shop roof.
A copy given custom health started intact. A second copy given the same health
and blast lost only fragment 91.

An offline scan of 96 stock maps and 135 streamed packages found the same
combination of protection and hidden fragments on seven more pieces across
`URB_Bar_Terror`, `URB_CommercialAlley_Terror`, `URB_CommercialRestaurant`,
`URB_CommercialStreet_Terror` and `URB_PoliceStation`. Those five maps were
not tested in battle here.
