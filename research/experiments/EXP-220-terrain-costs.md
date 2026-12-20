# EXP-220 · What dense ground costs on 63 and 128 tile squares

20 December 2026 · LWR 3.00.01 · [F-1013 and F-1014](../findings-register.md)

## Same placement count, different detail

Use the [EXP-215](EXP-215-native-ground-track.md) private Quick Build and its ground material.
Cover a square New map nine levels high with adjacent 8 × 8 patches beginning at (−2112, −1344).
The last row and column on 63 are seven tiles wide. Bare leaves every patch plain. Full gives
every patch the winding red field from EXP-215, alternating sign by row. This is a deliberately
repeated stress case. Each placement got a separate mesh export. There is no brush replay here.

| Map | SHA-256 prefix | Patches | Vertices | Triangles | Compressed map bytes | Median Build s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Trace63BareQ | b7bc6439b3f4 | 64 | 1,280 | 640 | 6,114,513 | 9.134 |
| Trace63FullQ | 11be04f5b1d4 | 64 | 197,632 | 66,048 | 8,725,559 | 19.303 |
| Trace128BareQ | 3e77438c270e | 256 | 5,120 | 2,560 | 6,982,025 | 14.011 |
| Trace128FullQ | 5139d46757c3 | 256 | 790,528 | 264,192 | 17,466,734 | 48.155 |

Times are three further wall-clock runs per map, alternating order with a shared source cache.
The first series overlapped browser work. Ranges in table order were 9.014–17.694, 17.207–34.652,
14.008–17.037 and 48.047–102.623 seconds. The trial regenerated each dense top in Python.
Within each pair, world data, cover, stored and predicted movement matched. The smaller pair had
31,000 links and 3,969 stops, the larger 129,540 and 16,384. Two-way walking from deployment
reached all stops on both graphs. The entire footprint here has made ground.

## Reopening the compressed maps

Re-export all four packages as version 66 scenes. No export diagnostics. Use a temporary viewer
with fresh headless browser contexts, viewport 1280 × 720 and drawing buffer 1280 × 674.
Alternate the pairs in two sets of three trials and reopen immediately in each. Use Neutral and
Game. Pan 96 units either side of centre, field of view 45. Take 40 frames after eight warmups
at both an overview (height 1.32 × width) and a tactical view (960 up and 960 back). The second
set adds a low view over 90 frames. Use decimal MB here.

| Map | Patch GLB bytes | First / reopen ms | Geometry buffers MB | Backing store MB | Overview draws, Neutral / Game |
| --- | ---: | ---: | ---: | ---: | ---: |
| 63 Bare | 186,112 | 1,621 / 568 | 2.10 | 26.42 | 146 / 153 |
| 63 Full | 15,111,168 | 1,702.5 / 641.5 | 25.66 | 64.90 | 146 / 153 |
| 128 Bare | 744,448 | 1,911.5 / 857.5 | 2.75 | 27.37 | 515 / 522 |
| 128 Full | 60,444,672 | 2,295 / 1,323.5 | 97.00 | 181.30 | 515 / 522 |

Open times are medians of six trials. Count distinct world geometry buffers after Game.
Measure browser backing storage after two collections. These overlap and neither measures GPU
residency. Median callback intervals were 10 ms. Overview and tactical p95 values ranged from
10.2 to 10.7 ms. In separate synchronized draws, refresh shadows and call `gl.finish` for 24 frames
after four warmups. Median of three mean Game times went from 1.87 to 2.21 ms on 63 and from
5.34 to 5.35 ms on 128. Neutral picking went from 0.118 to 0.160 ms and 0.154 to 0.193 ms.
No browser errors. Frame callbacks alone obscure the extra memory and transfer cost.

## Compact output with the same triangles

In a scratch native round trip, index only equal positions, tangents, normals, UV pairs and
colours within one section. Remap draw and collision indices. Check expanded triangles, bounds
and bodies. One dense piece went from 3,088 to 561 vertices. Native mesh bytes summed over
all placements went from 7,366,976 to 2,191,680 on 63 and 29,467,904 to 8,766,720 on 128.
These are raw mesh sizes. The game trials used the original output.

Independently compact the six vertex streams of each preview GLB, use 32-bit indices and verify
every expanded triangle corner byte for byte. The 63 Full patch files fell to 3,465,472 bytes,
then 324,888 with six distinct files. On 128 Full they fell to 13,861,888, then 108,296 with
two distinct files. In the low view compare three runs each of the original, compact files with
shared URLs and the same files with shared mesh keys. Draw calls and triangles stayed the same.

| Map | First ms | Reopen ms | Geometry buffers MB |
| --- | ---: | ---: | ---: |
| 63 Full | 1,700 / 1,319 / 1,318 | 641 / 314 / 300 | 25.66 / 6.90 / 3.84 |
| 128 Full | 2,309 / 1,435 / 1,364 | 1,321 / 372 / 333 | 97.00 / 21.96 / 8.55 |

The shared key was a proxy for an immutable geometry cache. Keep editable placement identities
separate. Even a shared URL could leave duplicate decoded geometry. Distinct paint, mapping,
section or lighting data may prevent reuse.

## Direct battles

Use the same default squad and no aliens on each map. Disable fog and interface. Set yaw 300
and look at (912, 1680, 5) on 63 or (4032, 4800, 5) on 128. Take two `stat unit` pictures near
the ground (field of view 65, distance 1,500, pitch −57) and two overhead (85, distance 6,100
or 12,000, pitch −89). One launch per build. Measure the interval from LoadMap to Bringing World
in the game log. Sample process private bytes and working set about every 1.7 s. Take medians
from seconds 75–103 and the largest observed private sample over the run. Units below are MiB.

Both 128 × 128 × 9 packages failed after finding three spawn locations, before the tactical intro
completed. LoadMap to Bringing World took 1.04 / 1.20 s. At 6.42 / 6.49 s both reported a virtual
memory error and closed with code 3. The plain control failed too. Repeat both with only one
unused level removed, keeping the 256 placements, materials and camera positions.

At eight levels the plain and dense maps had SHA-256 prefixes `8dd751a5d1f7` and `625b3d1d9288`.
Their corresponding intro hashes matched the nine-level versions. Cover, link digests, reach
and ground vertex and triangle totals matched the corresponding taller maps. Both reached battle.

| Tiles and levels | Ground | Load s | Private median / peak | Working set median | Near draw / GPU ms | Overhead draw / GPU ms |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 63 × 63 × 9 | Bare | 0.31 | 1,070.5 / 1,129.3 | 873.9 | 0.44 / 0.73, 0.44 / 0.29 | 0.70 / 0.20, 0.77 / 1.38 |
| 63 × 63 × 9 | Full | 0.40 | 1,093.9 / 1,152.6 | 898.3 | 0.41 / 0.53, 0.38 / 0.51 | 0.75 / 0.67, 0.80 / 0.66 |
| 128 × 128 × 8 | Bare | 0.99 | 1,085.0 / 1,139.5 | 890.9 | 0.40 / 0.16, 0.36 / 0.15 | 1.17 / 0.58, 1.20 / 0.59 |
| 128 × 128 × 8 | Full | 1.17 | 1,149.7 / 1,234.0 | 954.0 | 0.40 / 0.18, 0.41 / 0.19 | 1.28 / 1.53, 1.22 / 0.55 |

Frame readings were 16.13–16.14 ms. Both near views on 128 were dark. The overhead views
distinguished the repeated tracks from plain grass. The dense case added 23.4 and 64.7 MiB
to median private memory on the two playable pairs. Sparse observations on otherwise empty maps
cannot establish frame percentiles, a safe amount of paint or a general limit on grid volume.
See [KB-76](../../KNOWN-BUGS.md) and [EXP-160](EXP-160-startup-grid.md) for another footprint.
Use the smaller height for the 128 battle comparison. Repeat with real brush input, unique
geometry, a sparse road, a detailed map and full lighting before setting production budgets.
