# EXP-228 · Editor recovery, cached results and repeated work

21 December 2026 · Code at `5922d131` · [F-1023 through F-1030](../findings-register.md#toolchain)
and [KB-213 through KB-220](../../KNOWN-BUGS.md)

These offline checks used synthetic records, controlled completion order and stand-ins for the
filesystem, child processes or browser. They establish the behaviour of the functions below.
They do not measure the frequency of failures, time a complete Build or establish memory use in a
live browser. No project, installed map, server queue or game session was needed for the probes.

## Recovery and listing

### F-1023 · Saving the last state of a build

Use [BuildQueue](../../tools/viewer/buildqueue.py) with a stand-in runner, no active handle and a
matching context. Set it available. Start with `empty()`, a queue id, state `running` and one row
with a project, name, item id, state `building` and an attempt id. Use separate valid ids.

1. Have the first call of `_save` raise `OSError` and the next succeed. Call `_ended` for that item
   and attempt with state `failed`. This models the point after the handle is cleared.
2. The transition returned false and recorded a storage fault. The restored row still said
   `building`. Send Stop with the current queue id and revision and a fresh request id.
3. Stop returned 202. The view said `stopping`, cleared the fault and offered no action. Resume with
   a fresh envelope reported that the queue was still stopping. There was no worker to settle it.

The existing [storage failure test](../../tools/viewer/tests/test_buildqueue.py) exercises an
earlier phase. A failed attempt was simulated here. Completion with a published package and
cancellation need their own cases.

### F-1024 · Reading a damaged queue

Change one field at a time in the same record. Each passed `buildqueue.valid`. Without `context`
or `queueId`, reading the view raised `KeyError`. With an attempt set to text or diagnostics for
the item set to `[1]`, `_prune_attempts` raised `AttributeError` when the attempts directory existed.
The directory was simulated and empty. These faults occur after validation has accepted the file.

### F-1025 · Project Manager and file reads

Use [ProjectStore](../../tools/viewer/projects.py) with 25 current-schema projects with distinct
ids and names, a map and digest, and revision 1. Supply the paths from a simulated scan, stable
file stamps and JSON text. Count calls of `_read` and `_drafts`, returning no drafts. Use a cold
cache for each pair and repeat without changing files.

| Operation | JSON reads | Draft queries |
| --- | ---: | ---: |
| First `listing()` | 50 | 75 |
| Repeated `listing()` | 25 | 50 |
| First `list()` | 25 | 50 |
| Repeated `list()` | 0 | 25 |

The scan reads changed files through `_look`. The manager's `listing` reads each selected file again.
Both `summary` and `live` ask about drafts. The [existing read-count case](../../tools/viewer/tests/test_projects.py)
calls `list` before `listing`.

In a fresh scan, give one file an `output` of `"bad"`, then try `{"shipAs":[1]}`. Both got past
the read checks. [manager.listing](../../tools/viewer/manager.py) with no player and no active builds
raised `AttributeError` on the first and `TypeError` on the second, losing the entire listing response.
These inputs emulate damaged files. The ordinary save path has a separate validator.

### F-1026 · Source changed during preparation

Give [ExportRunner](../../tools/viewer/exports.py) a single map, a successful stand-in child with
the usual indented JSON folder result, and a valid map generation for digest A. Have the package
digest service return a different digest B and a stamp. Disable pruning. Run `_follow` and call
`recheck` twice. The old generation was marked ready with a null stamp. There was one digest call
in total and no stamp query on either refresh. Replacing the package on disk was unnecessary.

## Page checks

In Node, evaluate the viewer factories in isolation with stubbed imports, controlled promises,
empty scene roots unless stated, and event targets standing in for canvases. No GPU drawing was
involved.

- **F-1027.** Start [readModels](../../tools/viewer/web/model_wiring.js) for one id and then
  `refreshAsset` for that id. Resolve the refresh with revision 2, then the first request with
  revision 1. `recordOf` went from 2 to 1. In a hidden [Assets window](../../tools/viewer/web/asset_library.js)
  start two refreshes, with empty material, look and deleted lists. Answer the second with two models
  and the first with one. The exposed count went from 2 to 1.
- **F-1028.** Call `pictureOf` once. On the cached canvas, set `dataset.drawn` and dispatch the final
  `drawn` event. Request 100 more canvases for the same row and side. Count the cached canvas's
  listeners with Node's `getEventListeners`. There were 101 for [materials](../../tools/viewer/web/material_cards.js)
  and 100 for [saved looks](../../tools/viewer/web/saved_look_wiring.js). Each callback closes over its
  destination canvas. This isolates subscriptions after completion from the image and render steps.
- **F-1029.** Prime three distinct keys in `zoneAnswers`, then pass the corresponding generated records
  to [loadZoneMaterials](../../tools/viewer/web/made_zone_wiring.js). A stub for the zones endpoint
  returned empty slots and recorded requests for keys two and three. The expected warm count was zero.

For a separate work count, assign 1,000 synthetic live roots across 100 visible model cards.
Count root visits for [chipCounts and shownAssets](../../tools/viewer/web/asset_words.js) and
one placement count per visible card. All required 200,000 visits. In this map required 300,000.
The counts exclude DOM work, selected-card actions, materials and saved looks.

## F-1030 · Order of package checks

Replace the output allocator in [decomp](../../tools/upk/decomp.py) with a recorder that
immediately stops the call. Give `_decode` empty input and one synthetic table row with
logical offset and length 32 each. The first call requested 64 bytes before reading the absent
chunk header. The allocation size follows the logical end in the table. This probe exercised
only the ordering. It did not attempt a large allocation.

## Timings of isolated functions

Five single calls after a warm call, median milliseconds, Python 3.12. Inputs constructed outside
the timer. Use the same inputs again on the checkout under test. These are local baselines.

| Copies | 500 | 1,000 | 2,000 | 4,000 | 8,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [native_split](../../tools/editor/native_edit.py) | 1.44 | 4.84 | 17.09 | 64.81 | 243.41 |

Use one `copy` object with all sources `XComLevelActor_1`, class `XComLevelActor`, zero locations
and rotations, distinct labels, six-number boxes and no ladders. The warm call returned all copies
in order to the native side and an empty patch object list. The function builds a default ladder
list for each copy and tests membership in a list for every index.

For [build_checks.nearest](../../tools/mapmaking/build_checks.py), generate reached tiles
`(x,y,0)` with x from 0 to n−1 and y from 0 to 9, and targets `(x,15,0)` for the same x range.
At n = 100 the median was 22.07 ms and at n = 200 it was 88.77 ms. Both implementations, including
[play_checks_map.nearest](../../tools/mapmaking/play_checks_map.py), returned `((0,9,0),6)`.
This diagnostic runs for missed destinations. Its contribution to typical checks remains unmeasured.
