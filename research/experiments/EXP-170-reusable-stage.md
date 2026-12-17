# EXP-170 · A reusable blank stage, a stock recipe and a campaign clear

17 December 2026 · [F-416](../findings-register.md) · Offline only · Export 61

Can a small local base support editing and later builds without carrying the multiplayer
layout forward? [EXP-169](EXP-169-new-map-foundation.md) found that deleting scenery alone
left the stock multiplayer spawns and pod. This trial removes another 19 live actors, imports
the result into an isolated library and starts a project there.

## Reproduce

Use [the comparison script](../evidence/new-map-comparison.py) from a checkout with a configured
game, the viewer dependencies and the mapmaker browser driver. The game input here was LWR.
Use `--game <game>` to select a different compatible install. The plain EW case is untested.
Everything generated lives in temporary workspaces. No game files, settings or existing projects
are changed. The script writes the measurements to standard output. Only the browser cases
need the temporary server, which stops on exit.

```text
python -B research/evidence/new-map-comparison.py --control --pairs 5 --port 8796
python -B research/evidence/new-map-comparison.py --grid 45 54
```

* **B, recipe over stock.** Export `CB2_MP_Blank` into a fresh cache. Use an ordinary project
  with the five [stage prop deletions](../../tools/editor/prefab_stage.py) and the spare plane far
  outside the grid removed. Ask for 54 × 54 × 12, ground and one Abduction mission. Run
  [Quick Build](../../tools/editor/build.py) with pinned folders and normal compression.
  [Shell](../../tools/bake/shell.py) supplies the missing soldier starts, cursor volumes
  and rebuild template from `URB_Bar` before the next step.
* **A, reusable derived package.** B positions the squad while the original team points still
  exist. In the equipped result, unlink the twelve multiplayer team points, four
  prefab instances (two spawn groups and two vehicles), two vehicle markers and the lone pod
  from the level's actor list. Run [Kismet cleanup and readback](../../tools/bake/kismet_cut.py).
  Compress and [import](../../tools/viewer/map_import.py) with one explicit Abduction line,
  separate source name and family, no intro and no rotation. This is a test record for the
  source. Campaign identity on a new output remains a separate requirement.
* **C, campaign control.** Export `URB_Bar`. Use [mapmaker's Clear map](../../tools/mapmaking/page_steps.py)
  on the test server with the same size and the usual keep-outside option. Keep its one
  Abduction mission. Add one generated asphalt patch using its own actor 131 across the grid
  to replace the cleared ground. Run the same Quick Build and re-export.
* Read each base UPK directly and count unique nonzero level slots. Read spawn types from
  effective properties, including inherited values. On a copy of the decoded grid, check
  [floor owner, volume, links and interaction references](../../tools/upk/world_grid.py) against
  unlisted direct children of the level. Report mission streams separately. Fail on omitted
  edits, wrong mission, an unexpected actor set or a changed digest after regeneration.

## Package results

| 54 × 54 × 12 | A · New source | B · Stock recipe built | C · Campaign clear built |
| --- | ---: | ---: | ---: |
| Compressed bytes | 5,929,113 | 5,928,640 | 16,862,269 |
| Exports | 1,272 | 1,272 | 14,078 |
| Live actors | 56 | 75 | 361 |
| Floor tiles | 2,916 | 2,916 | 2,916 |
| Ground pieces named by tiles | 36 | 36 | 1 |
| Ordinary soldier starts | 6 | 6 | 6 |
| Multiplayer team points | 0 | 12 | 12 |
| Cursor volumes | 4 | 4 | 4 |
| Landing prefab records | 0 | 2 multiplayer | 1 |
| Grounded Skyrangers found | 0 | 0 | 0 |

The resident actors in A were 36 floor pieces, six soldier starts, six rebuild volumes, four
cursor volumes and one each of level volume, player start, world info and directional light.
Soldier coordinates were unchanged by trimming. All six removed scenery exports still resolved
outside the level's live list. No checked tile reference or Kismet reference to a removed actor
survived. This covers the readers' known fields. It does not establish that arbitrary package
table entries can be deleted. A grew by 473 bytes over B.

C kept its landing and a copied dropship intro, 899 overrides and outside scenery. Its built
package exported 291 scene objects and 15 lights. The campaign control also kept both sets of
multiplayer points, so their presence alone cannot establish a play failure. A has no landing,
pod, intro, sky light or enemy placement policy proven for a campaign.

## Reuse and the first edit

Regenerate A and B in a second empty workspace. Compare full SHA-256 values from the files.
Rebuild A with just its one explicitly selected mission. On both routes then copy a ground
plane 192 units higher and give the existing ground and the raised platform a two-floor building.
Do this with no prefabricated building templates in the starting package.

* Both starts reproduced byte for byte. Rebuilding A without a geometry change also reproduced
  A's exact bytes. Both edited variants could add the building and floor templates later.
* Each edit exported one building, two floors and 38 objects. Both had the same memberships and
  2,997 floor cells (81 new). There was no new soldier group, cursor set or stale tile reference.
  This demonstrates that the derived source can receive further edits.
* At 45 × 54 × 12 both starts were also reproducible, with 2,430 floor cells before and 2,511
  after the platform edit. The derived source had 50 live actors. These two sizes were chosen
  to fit whole planes. They give no guarantee at arbitrary edges or heights.

## Opening and build costs

The trial used the same web files (`a95dd9b1`) in both routes. Five pairs alternated
A first and B first. Each route opened in a fresh headless [mapmaker page session](../../tools/mapmaking/page_runner.py)
and then again in the same session. Both use prepared exports. The probe waited for the requested
project and loading overlay to clear, then tried a grid of viewport positions until a ray hit.
The hit time includes navigation. Requests are routed by Playwright, so the second open is a
repeat session measurement with browser HTTP caching disabled. The saved documents still
matched afterwards.

| Median of five | A · Derived | B · Recipe |
| --- | ---: | ---: |
| First hit, fresh session | 1,841 ms | 1,898 ms |
| First hit, repeat | 507 ms | 724 ms |
| Completed resource entries at first hit | 198 | 219 |
| Encoded response bodies at first hit | 13.69 MB | 31.23 MB |
| Visible level actor roots | 36 | 16 |

The difference in roots matters. A opened all 36 floor pieces in the built layout. B opened
the original 16, with the other 20 supplied during Build. A recipe exposed as a New map would
need to represent those extra planes in the editor as well. These are different workloads,
so the timing difference cannot establish an editor speedup for existing projects.

Single-run costs under other local activity varied. Initial stock export took 6.30 s and
occupied 28.34 MB. A also needed the 4.17 s stock build, 0.36 s trim and import, and 0.92 s
to export its new source (7.70 MB). Counting both exports and the derived package takes
about 42 MB before clearing temporary files. Rebuilding the derived source took 1.86 s.
Adding the first building took 6.24 s on A and 7.17 s on B. The larger campaign control needed
26.14 s for its 247.61 MB source export, 9.33 s to open, clear and save, and 12.50 s to
build. Its kept scenery, separate intro and generated floor also differ from the blank routes.

## Decision for the next trial

Try A with a real deployment setup first. The reproducible source holds the complete ground plane layout,
accepts later buildings and has little live content to audit. Keep the original game inputs,
recipe version and sidecar digest together. Regeneration needs a check on other installations
and after tool changes. Existing map projects do not need a derived source.

Use C as the landing reference and fallback. Compare explicit intro and evacuation support,
reachable starts, enemy and Meld placement, lighting and a campaign save/reload. Defer physical
export deletion. An unlisted object can still supply a template and the known reference checks
do not cover every native field. No game was started. Neither campaign support nor a safe
minimum set of exports follows from these checks. Baked builds, dense authored scenes, memory
peaks, placement and undo in a dedicated New map interface remain unmeasured.
