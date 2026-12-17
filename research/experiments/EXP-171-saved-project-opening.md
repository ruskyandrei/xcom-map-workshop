# EXP-171 · Opening saved projects with deleted originals

17 December 2026 · [F-417](../findings-register.md) · Editor only

A saved map stores its current changes against a source package. The previous page built and
drew the original layout, then requested the project. That incurred work for deleted originals
and left less opportunity to overlap the current pieces' requests.

## Method

Use [the opening probe](../../tools/viewer/perf_probe.py) on a prepared export 61 with matching
source digest and prepared donor caches. Use this probe on both sets of page files. For example,
with the map the saved document names, on a free test port, run

```text
python -B tools/viewer/perf_probe.py --map <map> --project <saved.json> --repeat --cache <scratch cache> --port 8791 --report <scratch>/open.json
```

The paired runs used the probe's [observer](../../tools/viewer/tests/perf_watch.js) and
[project sample](../../tools/viewer/tests/perf_project.js) with isolated test servers, the old
page at `a95dd9b1` and the updated page under development. Use identical vendor files, game,
viewport (1600 × 1000, scale 1), camera and lighting. Start a new browser context for each
first open and navigate again for its repeat. Alternate which page runs first across five pairs
per case. Measure navigation to editor readiness. Also record a drawn frame, a centre pick, file
requests and memory estimates. Test on copies of original project bytes without migrating them.
The Bar clear was saved in the earlier page, the others are pre-existing documents.

Check the revision, schema, source digest, project file digest, canonical edits, visible actor
and component names and matrices, part counts, camera and clip range, notices count, undo state,
carried counts and dirty state. Check one project request and no recovery writes during each open.
Keep projects and raw reports private. No game launch or deployment was part of this measurement.

## Results

Neutral look. Each pair of times is the median in seconds before → after. The asset column counts
the probe's mesh, paint and image resource entries on first open. The first three rows tested the
early project read and deferred graphics. The last also tested requesting generated shapes ahead
of the assembly batch that first needs them.

| Saved layout | Deferred components | First open | Repeat | Asset entries |
| --- | ---: | ---: | ---: | ---: |
| Schema 14, partial clear with 1,354 additions | 932 | 5.329 → 4.262 | 4.246 → 3.104 | 1,668 → 1,526 |
| Bar clear, 745 deleted components and no added scenery | 548 | 2.825 → 1.999 | 1.801 → 0.974 | 888 → 558 |
| Schema 18, 17 overrides and 55 additions | 0 | 5.011 → 4.023 | 3.823 → 3.081 | 793 → 784 |
| Office Paper, partial clear with 2,052 additions | 560 | 10.559 → 8.170 | 8.257 → 7.499 | 2,034 → 1,653 |

* Each of the five first and repeat pairs in these four series favoured the updated page.
  The saved and visible state comparisons agreed. The older partial clear's median first observed
  frame went from 5.285 to 4.220 s. The cleared Bar picked in 3.0 ms versus 1.6 ms before.
  The Office Paper repeat picked in 4.1 ms versus 2.5 ms. A centre pick times the raycast,
  with no guarantee that a selectable piece sits at the centre.
* In a separate five-pair Office Paper series without shape prefetch, the same deletion work
  saved roughly 100 MB of initial asset transfers but the median changed little, 9.687 → 9.561 s.
  The project contains 130 generated pieces. Starting up to four independent mesh reads ahead of
  demand gave the last row above. The two series had different baselines. Some other tests ran
  during sampling. Office Paper first opens ranged from 9.253 to 30.561 s on the earlier page and
  7.020 to 20.874 s on the candidate. Do not attribute a fixed saving to a particular optimisation.
* A separate Game-start comparison on Office Paper matched the original light calibration, edit
  state and camera after loading the original lightmaps before applying moves. The timing table
  does not estimate Game performance. First-ever export and donor preparation are separate costs.
  In one preliminary Office Paper run a fresh donor cache took the old page to 84.11 s versus
  11.08 s on its next navigation. That pair compares cache conditions, not loader versions.

## What still loads

Shared mesh geometry supplies exact bounds, floors and placement. Neutral can defer private
clones, paint, materials, textures and picking for eligible deletions. The original entries
remain searchable. Their previews request the materials as needed. The first reset, draft
restoration or switch to Game can still need the full original graphics. Game's lighting samples
the original parts. It is unsafe to discard deleted objects just because they are invisible.

[The browser checks](../../tools/viewer/tests/browser_projects.py) compare Add entries and
dimensions, place a copy of a deleted original, exercise a failed texture read and retry,
check Reset all, undo, redo, draft restoration and the Game switch. The agent's
[page session](../../tools/mapmaking/page_runner.py) reopened the saved clear with all
841 overrides, 745 deleted components and 220 visible ones. Its document stayed unchanged.
The original reported project was unavailable. No speed estimate applies to all maps, machines
or game loads.
