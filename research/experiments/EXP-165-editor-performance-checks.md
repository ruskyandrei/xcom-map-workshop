# EXP-165 · The editor performance branch

15 December 2026. Compared local main at 12f411ea with the performance branch.
[EXP-164](EXP-164-editor-performance.md) gives the original reproductions.
No game launch. No edits to live projects or prefabs.

## Method

Use [perf_probe.py](../../tools/viewer/perf_probe.py) on a prepared version 59 export, a free test
port, a fresh browser context and the default opening camera. Each server has temporary projects,
builds, prefabs and logs. The viewport is 1600 × 1000, the usual canvas 1600 × 954 at scale 1.
Use the same probe on both revisions. Keep reports and pictures private.

```text
python -B tools/viewer/perf_probe.py --map URB_Bar --pieces 500 --frames 30 --port 8796 --report <scratch>/open.json
```

Repeat with CLrgScout_TheBarrens and URB_SlaughterhouseA. The ordinary series alternated which
revision went first across three pairs per map. The archived baseline ran from another folder
with the same vendor files. Other tests overlapped some pairs. Do not attribute differences in
server start to the renderer. The server was unchanged. Live callback gaps come from delivered
frames. Direct renders include a synchronization wait and do not measure interaction latency.

| Map | DDS requests | Median open (s) | Direct baked Game draw (ms) | Median before draw with selection (ms) |
|---|---|---|---|---|
| Bar | 453 → 366 | 5.36 → 4.55 | 10.3 → 8.0 | 1.6 → 0.9 |
| Barrens | 183 → 152 | 3.20 → 3.56 | 9.1 → 8.1 | 2.5 → 1.9 |
| Slaughterhouse | 534 → 436 | 5.75 → 5.11 | 10.0 → 8.1 | 1.6 → 0.7 |

Every candidate read each supported path once. No page errors in the 18 opens. Game drew with
one full world traversal instead of three. The direct Game draw was cheaper in each pair, but
its spread was large. Open and first picture times were inconclusive. A separate Bar run with
`--flag texfallback=all` on scratch had all 1,095 roots, no DDS reads and no page errors.

## Session

Add `--session --prefab <scratch prefab.json>` on Bar. The [session](../../tools/viewer/tests/perf_session.js)
includes an Add search, scrolling, six mixed pastes with undo across both looks, an edited light,
a floor change, save, reload and a five-second prefab pan followed by a transform and undo.
Both revisions wrote one draft and reopened revision two with an identical key to the one saved.
The prefab contained 177 records including 125 pieces. The Problems chip reported the same four
warnings and the normalized records matched after undo.

| One matched session | Starting revision | Candidate |
|---|---:|---:|
| Actual clicks to next drawn frame, same two IDs (ms) | 51.4, 17.1 | 34.8, 13.1 |
| Callbacks sampled | 566 | 655 |
| Frame gap median / p95 (ms) | 11.4 / 40.4 | 10.1 / 26.0 |
| Longest task (ms) | 607 | 590 |
| This map canvases, 256 buttons | 256 | 12–14 |
| First Game undo → last Neutral undo, geometries | 2,307 → 3,867 | 1,900 → 1,900 |
| Same, textures | 612 → 724 | 544 → 544 |
| Highest sampled JS heap / backing storage before reload (MiB) | 118.9 / 454.7 | 106.5 / 372.0 |
| Collected JS heap / backing storage after reload (MiB) | 44.2 / 281.9 | 44.5 / 214.8 |

These memory observations are separate and are not a sum or a driver reading. The sampled maxima
are not continuous high-water marks. Timing in one session is descriptive only. First useful preview
took 713 and 575 ms respectively. Another pair reversed that order. Filtering took about 1–2 ms.

## Decisions and checks

- **P0–P1** (6d60783a, 774ab211, 6bf20ceb, 1938f8a4, c50871af). The separate `--check-copies`
  run held 100 weakly observed roots after each collection instead of climbing to 800. Sixty
  alternating light picks added no geometries instead of 180. All three guide heights followed
  their dropped supports and returned on undo. In `--check-skins`, 250 requested IDs made 269
  copies including 28 private skeletons. Each had a live bone texture before undo. All 28 stayed
  allocated previously. Now all are released and redo recreates them. Five batches held at 544
  renderer textures. No history was shortened.
- **P2** (69323a2d). Share the compressed source for live samplers. Retain material fallback reads
  for recovery and cut-out shadows. No additional saving attributed to removing those reads.
- **P3–P4** (b0fe2d7b through b085adfe, a2b0768c, 26e836c7, bb604c41, f44462c1).
  With 535 added pieces, `--check-picks` recorded zero key serializations per normal pick instead
  of four, zero light rebuilds across the check instead of eleven, two shadow frames during eight
  picks instead of 129, one draft during picking instead of zero and zero repeated PUTs instead
  of three. At `--cpu 4` the corresponding pick medians were 59.2 and 19.3 ms, with concurrent
  load. CPU emulation says nothing about integrated graphics. Keep empty expansion cheap. Avoid
  persistent link or floor membership caches without stronger evidence. Direct overlay queries
  must check actual transforms even if the UI has not sent an edit.
- **P5–P6** (9f76fc67, 4d73dff6, d64d857c, 535d29bb). `--verify-game` checks interruption and
  same-callback controls. Wide helper-free draws matched on all maps. Bar had small variations
  with helpers on both revisions, up to four levels in a channel. A close camera showed variation
  of one level including between repeated controls. No systematic change was isolated. The
  loading message overlays a visible scene, so do not suppress those draws. `--idle` with
  likenesses disabled counted 200 → 20 draws in two seconds and input woke the view. Keep the
  animation loop active. `--check-display` at scales 0.8, 1, 1.25 and 2 restored the original
  dimensions and document. At 2× the optional cap saved an estimated 266.4 MiB of Game targets.
  After 30 seconds in Neutral the target estimate reached zero and a later Game draw recreated them.
- **P7–P8** (4e9065ce, f216ed41). Bound preview memory and preserve keyboard order. Keep the
  existing mesh request overlap, assembly order, donor loading, catalogue, cache headers and
  look picker. First-use timings did not establish a general speedup. Do not enable global
  single-pass transparency given the changed pixels in EXP-164. No instancing, reduced shadow
  quality, new picking index or other speculative renderer path was shipped.
- **P9**. Viewer, Node, mapmaking, release and repository suites passed. Seven optional checks
  skipped. The selected browser runs included controls, lighting, effects, project recovery,
  prefab editing, pictures, imports, library browsing and API names. The grouped runner was
  supplied its missing find-defaults assignment in scratch. Repeated preview caching needed a
  fresh cache. One streamed-edit and one imported-only tag case lacked a suitable piece.
  The documents run reached the existing short-window failure KB-101. The full page name check
  still reports seven existing findings in unrelated files. Changed page modules passed.
  The staged editor inspected 1,444 entries and produced five Neutral top pictures, four Game
  sides and five prefab pictures at 1600 × 954 and pixel ratio 1. Prefab check passed. No
  physical low-end display, monitor hot-plug or integrated GPU was tested.
