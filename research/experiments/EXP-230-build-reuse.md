# EXP-230 · Reusing painted layouts and measuring a whole lighting job

21 December 2026 · [F-1035](../findings-register.md#toolchain)

Follow-up to [EXP-229](EXP-229-editor-performance.md#where-time-and-temporary-space-went-in-a-build).
Use disposable project copies, cache and output roots. Keep a separate work directory per attempt.
Read the tool phase times from `<work>/logs/build-timing.json` and the elapsed build times from the
published manifests. Times below are wall seconds from single runs overlapping other work.
Sizes use decimal MB. No installs or play tests.

## Prepared paint grids

Run [Build](../../tools/editor/build.py) in Quick mode on one copied project with ten painted
ground surfaces. Retain the same cache. Check the SHA-256 digests of `native-edit.json`, the
asset pins and the staged native edit across all three runs. They matched. Compare the main UPK
under `<work>/lit` before final package compression.

| Quick options | Grids made | Grids reused | Generated meshes | Native tool | Whole build |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default | 10 | 0 | 109.20 | 117.80 | 203 |
| `--paint-256` | 10 | 0 | 68.72 | 76.95 | 120 |
| `--paint-256 --compact` | 0 | 10 | 27.07 | 35.38 | 88 |

The last two rows use the same paint quality. The native UPKs matched byte for byte at
62,250,756 bytes. Final compression differed, so the published files and whole-build times
include another change. Only the last two rows compare a miss and a hit at the same quality.
The first row also had a much slower project snapshot.

The [cache](../../tools/bake/paint_layout.py) occupied 48.83 MB per quality, 97.66 MB combined.
It keeps each complete grid before the [writer](../../tools/bake/baked_writer.py) selects the
output mip levels. One 42.47 MB entry in each set held most of the data. The grid mask includes
clean cells so the same section and material order can be recovered. A hit still resolves and
checks the active source pictures. The [tests](../../tools/bake/tests/test_paint_layout.py)
change a source, edge stroke, order, mapping, quality and encoder identity. They also cover an
unrelated edit, failed replacement, eviction, invalid lengths and corrupted data.

## Whole lighting job, exploratory only

Use two separate full builds of another project. Preserve the working products before pruning.
The attempts used ordinary and denser final compression. The
[relighter](../../tools/bake/relight.py) took 126.24 and 87.46 s with nine and ten workers.
Each wrote 1,246 components and recorded 770 shadow rows, 945 exclusions and no failures.
The grown UPKs matched at 95,751,659 bytes. The expanded argument lists and light edits matched.

1. Form a candidate key from the prelight UPK, native, staged and patch edits, pins, shell and
   staged packages, the relight command with attempt paths replaced by roles, the argument
   file, light edits, variant, stream records, build options and recorded tool digests. Hashing
   the local inputs for both took 0.25 s. The strict keys missed. The package options differed
   and three compiler and paint tool digests changed between builds.
2. Include names, folder order and contents of all TFCs beside the grown map and in its
   [linked folders](../../tools/viewer/package.py). This conservative check covers external
   lightmaps, shadows and material pictures, including files that may be unused. Four TFCs
   totalled 3,672,081,304 bytes. Two SHA-256 passes took 1.96 and 1.92 s. Copy the smallest TFC
   to scratch, flip its middle byte and restore its timestamp. Substituting that digest changed
   the key with no project, size or timestamp change.
3. Check the fixture source digest against the grown UPK, both output digests, the relight
   report's matching outputs and zero failure count and rows. Compare every product digest.
   Of 2,028 files, the UPK, TFC, NPZ and all 2,023 preview PNGs were identical. Only the
   fixture and relight JSON differed. Exclusion records and the warning about other affected
   pieces matched. Reading and checking both sets took 11.37 s. These reports still contained
   the repeated component edits described in EXP-229.
4. Model a hit on the first input by keeping **one** ZIP with an identity and per-file SHA-256
   index, at most 5,000 files and 650 MiB. Replace the archive atomically. Require the same
   key, names, limits, index and digests when restoring to a new disposable folder. Change one
   byte in each archive while retaining its size and timestamp. Both damaged archives failed.

| Working products, 560.72 MB | Archive MB | Write | Restore and hash |
| --- | ---: | ---: | ---: |
| Stored | 561.27 | 0.86 | 4.07 |
| Deflate level 1 | 258.02 | 6.14 | 5.18 |

A verified byte copy could cost much less than tracing again, but these are lower bounds for a
usable hit. Both restores left eight references to the previous work directory in the JSON.
Old timings and worker counts also belong to the prior attempt. The replay did not publish
anything. It did not prove an immutable external input snapshot or a real hit rate.

Keep the whole-job cache experimental. A future trial would need a precise dependency list,
fresh [capture](../../tools/viewer/builds.py) and attempt records, renewed source and output
checks, current warnings, read-back and atomic publication. Exercise cancellation, queue restart,
failure and [agent proof](../../tools/mapmaking/map_runs.py) before accepting any restored job.
Measure actual hit frequency and storage cost again with the current report format.
