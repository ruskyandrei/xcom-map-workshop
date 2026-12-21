# EXP-229 · Editor latency, map preparation and repeat builds

21 December 2026 · Reviewed `444e1e72` · [F-1031 to F-1033](../findings-register.md#toolchain)

All runs used disposable copies of documents, caches and output folders. The editor ran
on test ports with dry play. Nothing was installed or played. The trials used test
processes, browser overrides and separate tool copies. This note records a baseline and
possible changes. The checkout still runs the original code.

## Reusing an imported scene · F-1031, KB-221

Use [the viewer fixtures](../../tools/viewer/tests/viewer_fixtures.py) to create a test
install with `game_folder` and a package from `made_up_map()[0]`. Write an adjacent
`DefaultMaps.ini` with one `library_record` for that name, no streams and mission
`eMission_Abduction`.

1. Use [import_map](../../tools/viewer/map_import.py) and [export_map](../../tools/viewer/export.py)
   with the imported package, game, records and path to the imported `map.json`.
   The resulting scene has an Abduction mission.
2. Call `viewer.install_catalogue` on a freshly loaded catalogue. Use `Imports.remove`,
   change only the adjacent mission to `eMission_TerrorSite`, and use `Imports.start`
   to import the same bytes by the same name.
3. Call `ExportRunner.recheck`. The row is ready and lists Terror. The selected
   `scene.json` still has Abduction. Recreating the catalogue and runner from disk
   gave the same mismatch. This models a restart with the import present.
4. Export again with the current records. A fresh catalogue now selects Terror.
   As a control, removing the import, rebuilding the catalogue while it was absent
   and importing again lost the ready flag even when matching data existed on disk.

The existing [freshness checks](../../tools/viewer/tests/test_export_freshness.py)
change the records *during* export. Here the first export finished before the change.
[Catalogue selection](../../tools/viewer/catalogue.py) uses the package digest.
That cannot distinguish two sets of mission records from the same package. Bind the
generation to the actual ordered records and check them when choosing a candidate,
including in the compiler and the map maker.

To force a fresh generation from the source checkout, the command corresponding to
step 4 is below. Restart the editor after an external export. The control exercised
the export function and catalogue reload directly.

```text
python -B tools/viewer/viewer.py export "<imported>/<Map>/<Map>.upk" --records "<imported>/<Map>/map.json" --game "<game>" --cache "<cache>"
```

## Keeping a decoded image · F-1032, KB-222

Use [compressible_package](../../tools/tests/shared_fixtures.py) with seeds 7 and 11.
Apply `package_edit.compressed_layout` to both. Both packages occupied 563,527 bytes.
The two decoded images had equal lengths and different contents.

- Disable the two disk caches for the control decodes and clear the process memo.
  In a temporary folder, wrap [decomp.decompress_pkg](../../tools/upk/decomp.py)
  for one call of `keep`. After decoding A, atomically replace the input with B
  before returning A's result to `keep`.
- The file named with B's SHA-256 contained decoded A. Clear the process memo and
  point the kept-image reader at the temporary folder. An ordinary read of B hit
  disk once and returned A. A pristine decode of B returned B.

The [Build](../../tools/editor/build.py) checks its base before calling `keep`.
For an installed base the path can still change. The experiment deliberately forced
that timing and did not establish how often it occurs. A single immutable read can
supply both decode and digest. A cache-format transition must account for old hints.

## Interactive work

Start from a version 66 export and use [perf_probe](../../tools/viewer/perf_probe.py)
on a free test port, with `XCOM_MAP_WORKSHOP_SETTINGS` pointing at scratch settings.
The initial Bar run requested 500 pieces. Selection expanded to 535 roots. It took
18.9 ms synchronously and 422.4 ms through the next completed draw.

```text
python -B tools/viewer/perf_probe.py --map URB_Bar --cache "<scratch cache>" --pieces 500 --frames 60 --repeat --port 8796 --report "<scratch>/bar.json"
```

For attribution, use the same visible IDs in a 1600 × 1000 headless browser at
scale 1. Clear the selection between trials. Alternate order, discard the first pair
and take the median of seven pairs. Use the [frame observer](../../tools/viewer/tests/perf_watch.js)
to measure from selection start to the end of the next drawn frame. This includes
work deferred to the animation callback. It does not measure physical presentation.

| Map | Requested → selected | Current footprint | Trial footprint | Current → trial through draw |
|---|---:|---:|---:|---:|
| Bar | 1 → 1 | 0.1 ms | 0.1 ms | 30.5 → 30.5 ms |
| Bar | 100 → 100 | 67.6 ms | 0.6 ms | 112.6 → 43.5 ms |
| Bar | 500 → 535 | 366.8 ms | 4.5 ms | 423.7 → 62.8 ms |
| Slaughterhouse | 1 → 1 | 0.1 ms | <0.1 ms | 30.5 → 30.8 ms |
| Slaughterhouse | 100 → 100 | 61.8 ms | 0.7 ms | 103.8 → 42.3 ms |
| Slaughterhouse | 500 → 532 | 309.6 ms | 4.4 ms | 369.2 → 63.8 ms |

The trial retained [footprintOf](../../tools/viewer/web/view_layout.js)'s transformed
outlines, overall range guard and intersection tests. It visited only tiles under each
outline's bounds. A covered tile wins over a touched edge. A final traversal in the
original order produced the two sets. Per map, all 233 comparisons agreed on ordered
tiles, edges, outlines, height, level and range or null. These covered 100 seeded
subsets, 130 synthetic prefab selections and the three live selections. The project
key stayed unchanged. These timings used warmed geometry.

For a separate test move one ordinary addition by 17.125 units on one axis with
`gizmo.transform`, then undo. Compare [the document writer](../../tools/viewer/web/document_state.js)
with a trial passing the already owned state from `stateOfRoot` into the record
writer without a second deep copy. Five alternating pairs after one warm-up gave
the following medians. Redo reproduced the changed key and undo restored the
original key and matrix. Changing a returned generated record left the scene alone.

| Additions | Generated | Clone calls per snapshot | Snapshot | Move through draw | Undo through draw |
|---:|---:|---:|---:|---:|---:|
| 761 | 20 | 40 → 20 | 3.9 → 3.4 ms | 27.5 → 27.1 ms | 29.0 → 26.7 ms |
| 2,882 | 448 | 896 → 448 | 237.8 → 122.0 ms | 352.0 → 233.9 ms | 352.2 → 227.0 ms |

The large map had a 6,567,717-byte state key. This covers a completed command,
not every drag frame. Projects, clipboard entries, draft recovery and prefab
records all need independent ownership checks before adopting the trial.

## A published bake with failed receivers · F-1033, KB-223

Use a project with large fractured receivers, exposed inside faces and visibility
rays. Keep the work folder from a full [Build](../../tools/editor/build.py). Search
`<work>/lit/<variant>.relight.json` for `failed` on individual skipped rows.
One completed bake had 13 failures among 958 skipped rows. Another had two among
1,023. Five further bakes had none. A skipped row by itself does not indicate a failure.

1. Replay the same input under `lit/grown` using the recorded arguments and lights.
   With [relight](../../tools/bake/relight.py) prepare the failed components with
   the same scene, affected pieces, copies and reach. Process each as one surface
   with `compute_component` and `assemble_component`. All 15 succeeded.
2. Apply the worker's split at more than twice 20,000 texels. Eleven rectangles had
   three bands and four had four. Intersect each band's sample indices with
   `open_inside`. Thirty-four intersections were empty. On each such subset the direct
   lighting calculation raised a reshape error. In the visibility path of
   [coefficients](../../tools/bake/lightmap_encode.py) one dimension is inferred
   from zero rows. The worker catches the exception. Other operations still
   suffice for a nonempty write.
3. In the replay alone, return an empty array of shape `(0, 3, 3)` for zero
   positions. Join the original bands, assemble and compare the two coefficient
   images and two masks for each piece to step 1. All 60 arrays matched byte for
   byte. No in-game comparison was performed.

In an independent copy of the tools, change only the empty-input path of
`coefficients` to return its already initialized total. Repeat both full bakes
with the original project and asset inputs. The first result gained all 13
missing names and grew from 40,046,745 to 40,705,827 installed bytes. The other
gained both names and grew from 60,284,849 to 60,359,308 bytes. The intro digests
stayed identical. Both reported zero failures. The released path still needs a
fix and a test for a nonempty write containing some failed jobs.

Add an empty-subset case to [the band parity checks](../../tools/bake/tests/test_faster_bake.py)
and a mixed success and failure case to [the receiver tests](../../tools/bake/tests/test_relight.py).
Keep ordinary exclusions valid. Surface unexpected failures before publication.

## From a dropped package to the first open

Copy Bar twice and Slaughterhouse once under three new names into a disposable
input folder with no adjacent mission files. Use a scratch server with a populated
donor index and shader cache. Select Abduction for each import. Time the HTTP
requests for inspection and registration separately. Check each saved file's
SHA-256 against the supplied bytes.

| Input in order | Inspect | Register |
|---|---:|---:|
| Bar | 0.806 s | 0.318 s |
| Same bytes, another name | 0.162 s | 0.137 s |
| Slaughterhouse | 0.768 s | 0.132 s |

All three needed preparation. The first donor merge ran for about 2.5 s. After
it finished, only the first new name was indexed. A targeted merge of the missing
two restored both. This is the existing KB-68 in [the bug register](../../KNOWN-BUGS.md).
[Registration](../../tools/viewer/map_import.py) checks whether a scan is running.
There is no queue of names to drain on completion. The trial used consecutive
requests without waiting for a user to fill in forms.

Preparing the first import with the export service took 15.94 s. Opening it in
a browser took 5.19 s and reopening took 2.78 s. The three phases are distinct.
Separately, fresh processes using the [export runner's command](../../tools/viewer/exports.py)
on six maps with the shader cache present took 9.03–18.93 s. Each wrote
568–1,414 files and 109–315 MB. These CLI runs and the paired trials below ran
under different load. Compare within each pair only.

### Export work

In three counterbalanced pairs per map, start a new process with a populated
shader cache. Time `export_map`. For the trial, stack the signed candidates in
[shader classification](../../tools/viewer/shader_slice.py) and apply the same
approximate comparison to each channel. Preserve the first matching candidate,
including sign, component order and the zero and NaN rules. Also try level 1 PNG
compression for derived RGB masks. Check file sets and SHA-256. For changed PNGs
only, compare decoded mode, dimensions and pixels.

| Map | Current → trial | Classify | PNG saves | Changed files | Added PNG bytes |
|---|---:|---:|---:|---:|---:|
| Bar | 26.39 → 22.84 s | 2.89 → 0.30 s | 2.89 → 1.64 s | 125 / 1,348 | 10,497,771 |
| Gas Station | 27.12 → 23.27 s | 2.81 → 0.27 s | 2.97 → 1.67 s | 122 / 1,350 | 11,085,471 |

These are medians under load. Only the PNG representation changed. In a separate
Bar run every one of the 117 classification results and all 1,348 file digests
matched with the classifier change alone. Repeating without the PNG change over three further pairs per map matched all files.
The viewer cache is separate
from the files in a built map.

For [texture reads](../../tools/viewer/texture.py), record flags and the SHA-256
of each compressed LZO input. Test in order on Bar, Gas Station, Slaughterhouse,
Small Scout River, Small Scout Badlands and Large Scout Creepy Forest. Of 6,903
calls, 2,259 repeated an earlier pair. Only 17 repeated within a map. Those
repeated calls took 19.72 of 52.18 s excluding the extra digest measurement.
That is a ceiling before validation, storage and I/O. An isolated store for validated payloads
of at least 16 KiB grew to 670 MB. Across six exports it gave 1,638 hits,
serving 398 MB. The paired totals were 93.51 s using the current path and 88.39 s
with the store. One map regressed under variable load. A seventh export of Bar
took 15.52 and 9.86 s respectively. All file digests matched. The figures do
not justify a new unbounded disk cache.

## What gets installed

Use [Build](../../tools/editor/build.py) with `--pinned` on copied projects and
separate output, imported, asset and cache roots. Use `--quick` for the unbaked
counterpart. Verify the frozen project digest, every listed output digest and the
sum of the listed sizes. The six projects ranged from 761 to 2,882 additions.
Nine quick runs and seven baked runs, including three quick repeats and one baked
repeat, produced identical file sets and digests within each pair. The first quick
runs took 45–225 s. The six first bakes took 117–289 s. Timing runs overlapped
other work. See the two incomplete lighting results above.

The numbers below count one standalone installed set per row. All six included
a separate intro of about 5.77 MB and one also had a separate streamed level.
There was no loose TFC in those installed sets. The diagnostic JSON, work folders
and project pictures outside the packages are excluded. [Map packs](../../tools/viewer/manager.py)
can already combine compatible intros. The final pack can also carry authoring
data, config, scripts and documentation.

### Same LZO format, different search

Use [the existing block encoder](../../tools/upk/lzo1x.py) for literal and match
instructions, end marker and 13-byte literal tail. Use the chunk layout, header
update and verification from [package_edit](../../tools/upk/package_edit.py).
Try all blocks of the existing final files, even ones previously small enough to
copy untouched. Decode each distinct payload, reusing a result only for identical
bytes and length. Retain the current block on ties and losses.

- A simple trial stores the latest position for each three- and four-byte string.
  Try each literal position, allow three-byte ordinary near matches within 2,048
  bytes, check a longer match one position later on short hits, and index the last
  eight bytes skipped over by a match. This trial summed the reduction in block
  lengths after round-trip checks. Physical descriptor sizes stay constant.
- A denser trial walks up to 32 recent candidates with the same hash at each
  position. Compare the cost of literal runs and matches. Keep paths to cheap
  prefixes, testing short lengths and selected lengths near long matches and
  length-code boundaries. Skip most of a very long run. Use a four-byte search
  and a search also admitting ordinary three-byte near matches, taking the
  smaller result per block. This search used an isolated compiled helper to
  suggest match positions. The existing Python functions still emitted the bytes.
  It is a size experiment, not a dependency of the editor.

In the denser trial, write the actual replacement packages elsewhere. Walk the
new instruction streams with [the encoder test reader](../../tools/upk/tests/test_lzo1x_compress.py).
Check the header outside the physical chunk table, every logical offset and size,
unchanged packed blocks and decoded bytes at every changed position. Independently
compare the SHA-256 of the ordered logical offsets, lengths and decoded bytes across
all blocks. The files themselves have different hashes. Compare the deflated UPK
payloads with the same default DEFLATE settings as the pack writer. These are
member sizes before ZIP headers, pack-specific edits or intro sharing.

| Additions | Quick MB | Baked MB | Simple saving MB | Denser baked MB | Baked ZIP payload → denser MB |
|---:|---:|---:|---:|---:|---:|
| 761 | 21.71 | 31.82 | 1.94 | 28.79 | 27.58 → 25.94 |
| 1,184 | 69.00 | 77.86 | 5.95 | 69.75 | 63.90 → 61.45 |
| 1,438 † | 42.82 | 60.28 | 4.65 | 53.41 | 48.28 → 44.60 |
| 1,717 † | 31.98 | 40.05 | 2.69 | 36.05 | 34.34 → 32.15 |
| 1,732 | 25.56 | 38.35 | 2.57 | 34.64 | 32.40 → 30.47 |
| 2,882 | 46.85 | 59.21 | 5.61 | 51.61 | 46.33 → 43.05 |

Rows marked † are the two incomplete bakes above. Their comparisons establish
preservation of those inputs only. Across the six rows, the denser result was
9.5–12.8% smaller on disk. The extra four-byte-only pass saved 9–30 KB per set
beyond the other dense pass. Test a single bounded search first. Scope it to
final distribution output. Regenerating a [new map](../../tools/viewer/new_map.py)
checks an exact source digest, so changing every compressor caller is risky.

### Attributing size and testing changes to the content

Intersect export, table and gap spans with the logical blocks. Count the compressed
size of blocks wholly within a group and all blocks touching it as bounds. Split
mixed block bytes by overlap to estimate each group's share. These shares locate
large inputs. They cannot predict the compressed size after a change. For instance
one map had 43.7 MB of logical gaps but only 0.16 MB in compressed blocks wholly
made of gaps. Existing zeroing of unused bytes matters.

Use two independent copies of the tools and the same projects, pinned exports,
imported records, asset inputs and donor and material indices. Discard a run if
an index is missing. Compare the whole published sets including the intro.
Check every file’s digest against the corresponding manifest.

- **Painted ground, 1,184 additions.** In [the paint writer](../../tools/bake/baked_writer.py)
  keep only the already linked mip levels up to 256 pixels per side before
  calculating texture digests. Only 180 painted textures changed size.
  The 1,620 retained levels matched the original lower levels. Checks also
  matched the 101 other paint textures, 26 custom textures, 153 generated static
  meshes and 2,810 inline lighting textures. The installed set fell from
  77.86 to 57.94 MB. With the denser compression trial the latter became
  51.75 MB. ZIP payload for the combined change went from 63.90 to 45.23 MB.
  This choice loses fine texture detail. The offline comparisons cannot approve
  the change in appearance.
- **Static shells, 2,882 additions.** In [shell assembly](../../tools/bake/made_shell.py)
  retain the first occurrence of each identical packed vertex within a section.
  Compare the position, tangent, normal, signs, both UV channels and colour.
  Update both index buffers, section ranges and counts. The trial removed
  149,827 of 901,383 vertices from 337 of 371 shells. Expand each buffer after
  [reading back](../../tools/bake/gen_mesh.py) the final packages. All 324,812
  render triangles and 324,812 collision triangles agreed in order, including
  their packed corners and slots. The 7,122 inline lighting textures matched.
  Installed bytes went from 59.21 to 58.41 MB. With denser compression it
  saved 0.86 MB compared with the denser original, while ZIP payload grew
  by 0.68 MB. Recheck vertex overrides and any other vertex-indexed streams
  before considering this for the editor.

## Project opening

Use the [project probe](../../tools/viewer/tests/perf_project.js) with a scratch
project, browser and server. Keep the same viewport and open twice. Verify
the source and project digest, revision, file, visible placements, carried
records, dirty state, read and draft counts, HTTP responses and console.

- The 1,184-addition project made ten paint requests totalling 136.47 MB each
  open. The largest response was 114.63 MB. Its first recorded frames were at
  78.61 and 23.70 s. The strict view equality check failed on this pair. The
  live camera differed by at most 2.28 × 10⁻¹³ units. Visible placement hashes,
  carried counts, serialized state and file digest agreed.
- On a separate server keep a copy of each computed page indexed by the
  [preview key](../../tools/viewer/baked_preview.py). Read a page only on a
  miss in memory, validate its digest and key, and restore the memory bound
  between requests. First open computed 95 pages. Each repeat hit 29 in memory
  and read 66 from disk. Per-request result digests matched as multisets.
  The last repeat’s longest page handler took 0.64 s, yet frames still took
  22.56 and 27.66 s on repeats. The browser still received 136.47 MB per open.
  Cache reuse alone has no demonstrated end-to-end win here.
- The 1,732-addition project once failed the strict visible-placement check.
  Nine follow-up opens across two servers agreed. Keep the strict comparison
  and capture the individual rows on any recurrence.
- On a 2,882-addition project, 371 generated GLB requests went to the same URL.
  Different POST bodies can identify different geometry. Counting URLs as
  unique pieces would substantially undercount the work.

## Where time and temporary space went in a Build

- Replay [the native writer](../../tools/bake/native_copy.py) with the same
  captured Quick arguments and a new destination. Retain the writer's live
  import lookup. Scope the fallback search for the single outermost
  `XComGame` package to the [reader](../../tools/viewer/package.py), sharing
  the result with [ground retyping](../../tools/bake/frac_walls.py). On the
  761-addition project 1,643 export scans became two. Three alternating pairs
  gave 18.63 → 12.02 s median. On the 2,882-addition project 3,117 scans became
  two, 48.28 → 45.79 s in one pair. All eight outputs matched the original UPKs.
- On the 1,184-addition project capture and restore the ten immutable layout
  and mip outputs of [paint preparation](../../tools/bake/baked_writer.py)
  during isolated replays of the same frozen inputs. The capture occupied
  33.04 MB. The native step took 79.17 s including capture and 29.59 s
  restoring. Both packages matched. This does not test invalidation. A real
  cache needs all source digests, paint rules, transforms and encoder options.
- None of the seven baseline bakes retained pieces for reuse. Each exceeded
  [the relighter's](../../tools/bake/relight.py) 64-edit-box limit. Replaying
  two lighting jobs with eight workers reproduced the original lighting files,
  including coefficient archives and the external working texture cache where
  present. Sampled aggregate private bytes were approximately half those in
  the original 16-worker build trees. The smaller pool took longer in these
  runs. The parent processes, sampling intervals and concurrent load varied.
  These are observations, not physical memory requirements.
- In the largest lighting report 2,598 component deltas each repeated the
  top-level edit. Assert equality before removing the repeated field and
  serialize with the same indentation. The JSON went from 186.36 to 13.75 MB.
  This changes no player download. Preserve compatibility with the old report
  and diagnostic readers before proposing it as a change.

## Source size

Count first-party Python, JavaScript, HTML and CSS files from the union of
`modules()`, `page_files()` and `EXTRAS` in
[make_release](../../tools/release/make_release.py), excluding vendor files.
At this revision 659 files held 249,916 physical lines. A narrow duplicate scan
found 62 pairs of matching runs of eight or more lines and no identical Python
function bodies at that threshold. It stripped whitespace, blanks and line
comments for matching runs. The Python comparison discarded leading docstrings
and retained identifiers. It cannot exclude equivalent logic written differently.

In [native_split](../../tools/editor/native_edit.py), trial an ordered list of
26 fields in place of paired removals and insertions. Preserve the existing
empty-list, boolean and copied-list exceptions, order and unknown fields.
The function went from 293 to 230 lines. Ordered JSON and input preservation
agreed for 260 per-field edge cases and 1,000 seeded mixtures. Before adopting
this, adjust the [test coverage detector](../../tools/editor/tests/build_outputs.py)
which recognizes literal source forms, then recheck the compiler records.
