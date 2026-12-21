# EXP-231 · Reopening painted ground without resending the pictures

21 December 2026 · [F-1036](../findings-register.md#toolchain)

[EXP-229](EXP-229-editor-performance.md) recorded a painted project that received 136.47 MB
of JSON on every open. Ten requests covered 95 pages. Each page had a diffuse picture,
a normal and a packed material map. The largest reply alone exceeded the server's 64 MiB
encoded picture budget.

## Check

Use the [opening probe](../../tools/viewer/perf_probe.py) with an exact copy of the saved
file, isolated project and asset folders, a prepared scratch export and the same game sources.
Keep the same browser context and origin when measuring reuse. In a separate fresh context,
repeat once with a damaged picture in that context's preview cache.

```text
python -B tools/viewer/perf_probe.py --map <map> --project <copy> --cache <cache> --repeat --port 8796
```

In the project results, `frame` ends at the first draw. The `paint` fields measure the first
request, last response and transfer bytes of the manifests and their PNGs. Additions read
directly from browser storage have no network request. Keep the saved digest, revision,
state, ordered placements, root counts and dirty state exact. The live camera and target
are sampled two animation ticks after that draw with an absolute tolerance of 1e-9 per coordinate.
The largest observed difference was 2.28e-13 game units.

For the comparison, instrument the previous and current compositors in a disposable server.
Group the three PNG SHA-256 digests by slot within each manifest, then compare the sets of
manifests including duplicates. Decode the old data URLs before hashing. Count calls to
`createImageBitmap` and WebGL bitmap uploads. Record the browser heap estimate and renderer
texture count at the restored scene. For the damaged entry, replace one cached response with
unrelated bytes and keep its name. No project, game or build output is changed by the probe.

## Results

Headless browser, Neutral view, 1,600 by 1,000 window, 1,195 roots, 1,187 visible.
All 285 PNG digests and their slots matched on every complete open. There were 191 distinct
PNGs. All 95 packed maps were identical. The viewer had also loaded the same diffuse picture
twice through equivalent sampling settings.

| Open | Paint requests | Paint bytes | First draw, s | First paint request to draw, s | Heap sample, MB | Textures |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior, first paint | 10 | 136,475,030 | 61.50 | 21.34 | 610 | 727 |
| Prior, repeat | 10 | 136,475,030 | 55.83 | 17.50 | 610 | 727 |
| Binary, HTTP cache alone, repeat | 201 | 101,732,152 | 45.50 | 6.41 | 357 | 538 |
| Binary with browser picture storage, first | 201 | 101,732,152 | 64.70 | 23.21 | 347 | 538 |
| Repeat | 10 | 126,331 | 46.60 | 8.73 | 440 | 538 |
| One damaged entry | 11 | 703,356 | 44.17 | 6.16 | 439 | 538 |

Alternate the two delivery paths on the same server for the HTTP-only trial. The browser
refetched every PNG even on consecutive binary opens. Then start a fresh disposable server
and browser for the bounded store trial. These are individual timings amid other work.
About 38 to 41 seconds elapsed before the first paint request. **The first open was 3.2 s
slower** in the comparison above. The repeat saved 9.2 s and transferred 99.9% fewer paint
bytes. These samples do not predict cold startup elsewhere.

A separate check with ordinary server startup and just the shipped probe reproduced
101,732,152 then 126,331 bytes. The two draws finished at 83.87 and 82.84 s under
concurrent work. Time before paint requests rose from 45.09 to 72.42 s between opens.
The byte reduction was consistent even when total startup time barely changed.

The prior repeat redrew 66 pages and spent 16.02 s inside the serialised compositor.
The stored repeat redrew none and took 0.19 s inside it. The sum of ten request waits
fell from 29.47 to 0.17 s. Requests overlap, so the sum is not elapsed opening time.
Reading and parsing the ten JSON responses took a combined 189 and 3 ms, respectively.
Bitmap decodes and uploads each fell from 380 to 191. The upload calls took a combined
115 and 71 ms on the CPU. The first centre pick took 0.7 and 1.0 ms. Heap and renderer
counts are samples at the restored scene. Peak GPU bytes and hardware frame rate were
not measured.

## Boundaries

The [server](../../tools/viewer/baked_preview.py) keeps up to 64 temporary batches of
rendered PNGs within 640 MiB. Only an immutable PNG can be reused by its byte digest.
Page identities for live brush sharing include the server session, recipe, geometry,
local strokes and source versions. A new process regenerates its manifests. The
[browser store](../../tools/viewer/web/storage.js) keeps up to 256 individual images
of at most 1 MiB per image and rechecks their digests on read. If blocked or full the
viewer can still use HTTP. A missed image can require a new manifest. No paint pages
or caches enter the authored project or published map.

A separate two-open control with 448 generated additions made 371 mesh POSTs on each
open. The [observer](../../tools/viewer/tests/perf_watch.js) counted 371 distinct path
and body pairs both times. Sharing replies by URL alone would have selected wrong meshes.
