# EXP-164 · Editor performance on large scenes and during long sessions

15 December 2026, b30bcdea. Sharing compressed textures saved up to 82.5 MiB in a browser trial.
Discarded copies also accumulated after Game loaded. Even selecting an unchanged object paid for
document comparisons, lighting and shadows. A ray pick itself was cheap.

## Baseline

Used [perf_probe.py](../../tools/viewer/perf_probe.py) on prepared version 59 exports with a fresh headless
Edge session per map. The viewport was 1600 × 1000, the drawing buffer 1600 × 954 at pixel ratio 1.
Projects, prefabs, builds and logs used temporary stores, with dry play. No battle or build was timed.

```text
python -B tools/viewer/perf_probe.py --map URB_Bar --port 8796 --pieces 500 --frames 30
```

Repeat with the other two map IDs below. Times in milliseconds except open. Default camera, 30 renders
per mean. Game includes the post-processing chain and baked light, with no live shadow update.
The texture column estimates storage from material references and mip levels. It excludes render
targets and some uniforms, and shared sources can be counted twice. It is not a driver memory reading.

| Map | Open (s) | Roots | Neutral draws | Neutral | With shadows | Game | Texture estimate (MiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| URB_Bar | 4.6 | 1,095 | 1,556 | 6.4 | 7.8 | 8.3 | 437.9 |
| CLrgScout_TheBarrens | 3.0 | 1,352 | 1,902 | 5.4 | 7.0 | 8.2 | 127.5 |
| URB_SlaughterhouseA | 5.5 | 1,199 | 1,451 | 6.6 | 8.1 | 8.4 | 571.7 |

| Map | Pick | Select 500 | Refresh selection | Paste | Undo |
|---|---:|---:|---:|---:|---:|
| URB_Bar | 0.24 | 27.7 | 10.7 | 62.0 | 26.3 |
| CLrgScout_TheBarrens | 0.70 | 29.4 | 10.1 | 48.2 | 28.0 |
| URB_SlaughterhouseA | 0.22 | 27.8 | 11.1 | 54.4 | 26.6 |

The probe asks for 500 IDs. Linked pieces can expand the selection. Its “edit event” reselects with
`keep` set. It does not move geometry. The probe calls `render` and `gl.finish()` in a loop. It misses
the rest of the animation callback and does not measure input to display latency. Timings are local
samples, unsuitable as test thresholds or predictions for a particular graphics chip.

## Memory across edits

### Discarded copies after using Game (F-408, KB-98)

On URB_Bar, use [the browser hooks](../../tools/viewer/web/test_api.js) to paste 250 picked IDs, draw,
undo, clear history, deselect and allow frames to settle. Collect garbage through the browser between
rounds. The map returned to 1,095 roots and zero additions every time. Over six rounds, renderer
geometry count rose from 2,552 to 4,892, textures from 591 to 759, JS heap used from 56.6 to 74.1 MiB
and backing storage from 368.0 to 439.4 MiB. This mixed selection included several kinds of resources.

To isolate static meshes, start fresh. Turn linked selection off and take the first 100 visible,
non-hidden, non-environment roots that have one non-skinned part and select alone. Keep one snapshot
of those originals. Translate each paste by (200, 0, 200) in view coordinates. Keep only weak references
to its returned roots. Let the paste draw for 350 ms, call `gizmo.undo()`, `gizmo.clearHistory()` and
`select(null)`, wait another 350 ms, collect garbage and count surviving references. The history reset
isolates retention outside undo. A normal new edit also invalidates redo.

| Four cycles per phase in the same tab | Live copies after each collection | Renderer geometries before → after |
|---|---|---|
| Neutral, Game never opened | 100, 100, 100, 100 | 761 → 777 |
| Game, after `post.ready()` | 100, 200, 300, 400 | 1,887 → 2,287 |
| Return to Neutral | 500, 600, 700, 800 | 2,287 → 2,687 |

[The baked light](../../tools/viewer/web/baked_light.js) keeps every added part in `touched` from
`use` until `unload`. Each part reaches its root through its parent. `liveGeometry` adds 11 floats
per vertex, 694,232 bytes for this batch. [Removing roots](../../tools/viewer/web/scene_pieces.js)
detaches them for undo. [History](../../tools/viewer/web/gizmo.js) drops commands without notifying
the lighting owner. A switch to Neutral keeps the loaded lighting. The static control isolates this
retention. The extra textures in the mixed case still need separate attribution.

### Light guides (F-409, KB-99 and F-410, KB-100)

In Lights, alternate between URB_Bar point lights `light:6779` and `light:6780`, waiting one animation
frame per selection. Deselect after each batch. After warming up, the renderer reported 2,714, 2,774,
2,834 and 2,894 geometries at 0, 20, 40 and 60 selections. Sixty ordinary piece selections held at
2,894. The light shape group was empty after deselection. [refreshLightShapes](../../tools/viewer/web/lights_wiring.js)
removes the previous group without disposing the [new lines and materials](../../tools/viewer/web/lights_view.js)
it allocated. Renderer counters show missing disposal. They do not tell how many bytes the driver retains.

Separately, select a light, then lower the single base piece under it by 96 using `gizmo.transform`.
Reselect the light. Compare the dashed line's lower vertex with a fresh downward ray against visible
non-environment pickables, using the same filter as `floorBelow`. Undo restored the project key each time.

| Light | Piece | Floor before | New hit | Guide after move |
|---|---|---:|---:|---:|
| 6779 | 13889:10285 | 18 | 0 | 18 |
| 6781 | 13764:10160 | 16 | 0 | 16 |
| 6782 | 13873:10269 | 0 | −96 | 0 |

The floor cache key contains only the rounded light location. It survives edits under that light.
The guide is stale. No change to the saved light or its in-game behaviour was established.

## Texture reads

[scene_pieces.js](../../tools/viewer/web/scene_pieces.js) caches textures by ID, colour request and
sampling. Each distinct key can fetch and parse the same DDS again. In a browser-only comparison,
intercept this module for both runs and, in the trial, memoize the compressed loader's promise by
resolved URL. Clone its result for each sampling key before setting the colour space, UV channel,
repeat and wrapping. Keep PNG handling unchanged. Read the Resource Timing entries with a large
enough buffer and the browser's backing storage after collection. No source edit was deployed.

| Map | DDS requests, original → trial | Backing storage, MiB | Renderer textures |
|---|---:|---:|---:|
| URB_Bar | 453 → 366 | 281.9 → 214.8 | 544 → 532 |
| CLrgScout_TheBarrens | 183 → 152 | 155.4 → 131.4 | 182 → 176 |
| URB_SlaughterhouseA | 534 → 436 | 351.1 → 268.6 | 636 → 625 |

All three retained the same root, visible piece and texture table counts, with no reported display
errors. Sharing saved 24.0–82.5 MiB of browser backing storage. The renderer texture count fell less
than the request count. The trial did not verify image equivalence, retry, cache eviction, foreign
materials or compressed-format fallback. Some fallback maps loaded by `material` are replaced by
`withProgram`. Their possible savings overlap with this trial.

A separate unmodified Bar open recorded 1,158 resource entries including 287 GLBs and 453 DDS reads.
A second navigation in that context still reported 453 DDS reads and 248,436,916 transfer bytes for
them. The [server](../../tools/viewer/viewer.py) sets `no-cache`, which permits revalidation.
Measure actual responses before changing cache headers. A map URL can point to a new export.

## Time between inputs

In a separate run, time the full page animation callback around the three.js loop and use
`renderer.info.reset` at the start of [drawFrame](../../tools/viewer/web/app.js) as the split.
Sample after settling for 450 ms, over about 1.6 s. The headless page was visible and delivered
animation frames. Emulation at 4× CPU slowdown stresses the browser main thread only. It does not
model weak graphics, a slow disk, limited RAM or a particular computer.

| Bar in Neutral | Frames sampled | Median callback (ms) | 95th percentile (ms) | Median before draw (ms) |
|---|---:|---:|---:|---:|
| Idle | 161 | 8.1 | 8.7 | 0.9 |
| 500 IDs, 535 selected, grid on | 161 | 8.9 | 9.3 | 1.5 |
| Same selection, grid off | 161 | 8.2 | 8.6 | 0.9 |
| Idle, 4× | 37 | 42.4 | 52.1 | 4.2 |
| Selection, grid on, 4× | 35 | 45.0 | 53.3 | 6.9 |
| Selection, grid off, 4× | 38 | 42.1 | 50.7 | 4.0 |

In the unthrottled CPU profile, 1,437 of 1,635 animation callback samples included `drawFrame`.
[The tile grid](../../tools/viewer/web/cutaway.js) updates world matrices and formats 16 numbers per
target before it can tell that the cached overlay still fits. Warm `viewer.tileGrid()` medians were
below timer resolution, 0.1, 0.5 and 0.9 ms at 1, 100, 535 and 904 targets, and 2.2 ms at 535 under
4× slowdown. This is avoidable even when the scene must animate.

### What a click triggers

Save a new scratch project and use the probe's paste of 500 IDs. With 535 added records, 18 selections
of single IDs took a median 5.5 ms, up from 2.1 ms before paste. At 4× the median was 25.1 ms and
the slowest was 31 ms. Timing a single-root translation and undo separately over 20 pairs gave
6.9 and 6.7 ms at normal speed. The project key matched at the end.

* Of 1,219 samples inside [select](../../tools/viewer/web/selection.js) across 220 selections, 432
  included `dirty` and 296 included [regroup](../../tools/viewer/web/gizmo.js). These are inclusive
  sample counts. The profiler is separate from the latency run.
* The edit memo reuses [editState](../../tools/viewer/web/document_state.js). Counting calls to
  [stateKey](../../tools/viewer/web/project.js) still found four serializations of the same 535
  additions for one click. Two came from [the status chip](../../tools/viewer/web/piece_status.js),
  one from [the Play tooltip](../../tools/viewer/web/build_play.js) and one from
  [the project header](../../tools/viewer/web/document_session.js).
* Eight selections spaced 280 ms apart in Game triggered eight `lighting.setLights` calls, each
  0.7–0.9 ms before repacking and drawing. Three further selections 1.3 s apart on that dirty
  project produced three more recovery requests. The content had not changed. The
  [store](../../tools/viewer/projects.py) writes each accepted draft with a fresh timestamp.
* In Neutral, count frames over 2,100 calls before and after selecting one piece, 60 frames each.
  Every map went from zero or one such frame to 32. The Bar peaked at 2,598 draws, the Barrens
  at 3,399. `editChanged` asks for shadows for 330 ms even for selection. The once-per-second
  fallback is independent. The number of frames inside that interval varies with frame rate.

## Rendering trials

* **World transforms.** A Bar Game frame with soft particles traversed a 5,062-object world three
  times. Instrumenting `Object3D.updateMatrixWorld` counted 15,238 calls including other scenes.
  [The chain](../../tools/viewer/web/post_chain.js) hides children separately for pieces, effects
  and helpers. Hidden children still take matrix updates. In memory, update the world once and
  disable its automatic world update only during the draw, restoring it immediately. With shadows
  held still, repeated 18-frame means on the Bar fell from about 8.2 to 7.2 ms. At 4×, 10-frame
  means fell from 40.9–41.2 to 36.0–37.3 ms. Neutral had little change. Repeated Game readbacks
  matched for the Barrens and Slaughterhouse. Bar readbacks varied slightly even between control
  frames. Equivalence during movement, shadow updates, picking and captures remains unproven.
* **Transparent surfaces.** The profile showed substantial time preparing material parameters.
  On a warmed Bar frame, 350 of 354 observed material program key requests were for double-sided
  transparent materials. These requests do not imply shader compilations. On the DDS trial page,
  set `forceSinglePass` only on transparent double-sided materials on map pieces. Compare the
  original, trial, trial and original, with 28 frames per mean. Neutral fell from 1,556 to 1,432
  calls and about 6.9 to 4.8 ms on the Bar, from 1,447 to 1,309 and 6.7 to 4.4 ms on
  Slaughterhouse, and from 1,901 to 1,880 and 5.7 to 5.3 ms on the Barrens. In **every** Neutral
  pair the two original readbacks matched and the trial differed (79, 177 and 151 colour channel
  bytes respectively). A blanket switch changes the output. A separate sprite-only trial found
  no qualifying sprite materials on these views.
* **Resolution.** The chain estimates 88.8 MiB at pixel ratio 1 and 355.2 MiB at 2 on this viewport.
  Its four-sample colour and depth target, resolved copies and bloom buffers scale with pixel count.
  [The page](../../tools/viewer/web/app.js) caps the ratio at 2. Returning to Neutral kept the
  88.8 MiB target allocated. This measures a memory opportunity. The unthrottled callback medians
  of 9.7 and 9.6 ms at the two ratios did not establish a speedup on this system.
* **Batching potential.** Before loading Game on the Bar, 1,000 visible-root parts with visible,
  opaque, non-skinned materials fell into 468 geometry/material pairs. This is an upper bound on
  repeated work, before culling and eligibility checks. Per-piece lighting, painting, negative
  scales, clips, breakage, picking and editing constrain which parts can share a draw.

## Opening, browsing and prefab work

* A fresh process calling [load_catalogue](../../tools/viewer/catalogue.py) over 61 manifests
  (60 maps) took 2.62 s, then 12 ms twice with its existing memo. The initial pass parses the
  full scene for a small summary. This separate measurement is outside the probe's open time.
* On an unmodified Bar navigation, long tasks included 581 and 504 ms before the loading overlay
  closed at 4,238 ms, then 166 ms beginning at 4,329 ms. The probe's observer reads the busy state
  and step when **delivered**. Its “idle” label cannot reliably locate a stall. Correlate task
  start and end with the overlay and [opening steps](../../tools/viewer/web/editor_log.js).
* [This map](../../tools/viewer/web/pieces.js) created 256, 158 and 278 canvases respectively
  on Bar, Barrens and Slaughterhouse. Only 11 started above the list's lower edge. Without
  scrolling, 120, 158 and 278 had been painted after 1.8 s. [All maps](../../tools/viewer/web/library.js)
  already windows its rows, though it keeps visited rows and images in maps.
* A scratch copy of a prefab with 177 records opened with 125 piece roots. Over 24 calls,
  median single selection, [builderRecords](../../tools/viewer/web/builder_session.js) and dirty
  comparison took 1.7, 0.8 and 0.5 ms, or 7.3, 3.5 and 2.2 ms at 4×. The draw loop calls
  `refreshBuilder` when the target changes tile (at most four times per second) and every two
  seconds anyway. It builds records and checks grid alignment before checking the ground key.
  This sample does not establish the cost for the largest prefabs.

## Small window check (F-411, KB-101)

[check_pack_notes](../../tools/viewer/tests/browser_documents.py) supplied 60 projects and a simulated
pack response with 59 notes and one skipped project. At 1280 × 800 and 1024 × 768 the geometry checks
passed. At 800 × 600 expanding the notes left only the top edge of Export map pack visible. The
[side column](../../tools/viewer/web/style.css) scrolled 375 px of content in 356 px. Its bottom was
at y=429, the button ended at 448 and the message started at 439. The result was the same 800 ms
later. Closing the details restored all 422 px of available column height and the whole button.
The list and notes themselves scrolled, with no horizontal overflow. Repeated separately and
checked visually. No pack was written.

## Code review checks

* The [name check](../../tools/viewer/tests/web_names.py) found unused imports `CLEAR_PARTS` in
  [clear_map.js](../../tools/viewer/web/clear_map.js), `ownMesh` in
  [made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js) and `missionPickValue` in
  [zones_wiring.js](../../tools/viewer/web/zones_wiring.js). Its other four diagnostics refer to
  `screen` twice, `innerWidth` and `innerHeight` in [pageLine](../../tools/viewer/web/editor_log.js).
  The [configuration](../../tools/viewer/tests/web_names.config.mjs) deliberately excludes these
  bare names. The browser provides them through `window`.
* An additional ESLint scan of the page with unused locals enabled, ignoring parameters, catch
  variables and rest siblings, reported 13 names including those three imports. Six are unused
  factory results in [app.js](../../tools/viewer/web/app.js) (lines 762–763, 849, 969).
  The other four are `lwrInstall` in clear_map, `tiles` in
  [prefab_place.js](../../tools/viewer/web/prefab_place.js), the unused first element of the
  loop binding in [answer](../../tools/viewer/web/baked_light.js) and a directional light loop
  variable in [lighting.js](../../tools/viewer/web/lighting.js). Both loops do work. There was one
  duplicate import source in [test_api.js](../../tools/viewer/web/test_api.js). The same scan found
  no duplicate keys, unreachable statements, duplicate else-if conditions or switch fallthroughs.
* [The structure report](../../tools/repo/tests/test_structure.py) with `--sizes` listed 21 files
  above 1,500 lines and 23 shipped functions above 150. Among the page's wiring, `applyState`
  had 202 lines and `select` 153. The browser runner reached 7,968 lines. The guidelines are a
  way to locate responsibilities to review. They do not measure speed.

## Checks and limits

* `python -B tools/run_tests.py viewer node --times` passed (1,011 viewer tests including two
  install-wide skips, 75 Node files).
* On the unmodified page, [browser smoke](../../tools/viewer/tests/browser_smoke.py) passed
  `api-names,map-lights,typed-pose,groups,copy-drag,box-select,library,floor-tiles,lights,effects,projects`.
  The documents check failed at pack notes above. Two windows and Replace ran before it. Waiting
  save, build binding and warm first open passed separately. The recovery HTTP 500 in the
  two-window check was the test's simulated full disk.
* [web_names.py](../../tools/viewer/tests/web_names.py) reported seven findings across 156 modules.
  Three unused imports and four unqualified browser globals in the logger. Its configuration
  excludes those names. The logger ran in the browser.
* The trials changed only temporary browser sessions. The timing runs and the acceptance checks
  used separate sessions. No trial is a shipped fix. Weak integrated graphics, unsupported texture
  extensions, long editing sessions on other browsers and end-to-end build times remain unmeasured.
