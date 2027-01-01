# EXP-276 · Seven open bugs before the next minor release

1 January 2027 · `95d7092f` · [F-1090](../findings-register.md#toolchain) ·
[Open bugs](../../KNOWN-BUGS.md)

Offline checks only. The package experiments used temporary output and read the
originals without replacing them. None of these probes changes a shipping path.

## KB-224 · Recreating an older New map source

[Generation](../../tools/viewer/blank_source.py) runs a Quick Build before removing
the multiplayer objects and adding the landing. The stored recipe identifies the
grid and game inputs. It does not distinguish changes to that internal build.
[Preparation](../../tools/viewer/new_map.py) correctly refuses a different package
even if the recipe matches.

Check each original version 2 LWR package against its source record and the two
installed inputs against the recipe. Call `blank_source.generate` in an empty
temporary folder. On the two cases below the ordinary generator produced these
results in bytes.

| Grid | Original | Current | Additional exports |
| --- | ---: | ---: | --- |
| 72 × 72 × 14 | 6,154,435 | 5,913,654 | 151 rebuild volumes and 151 brush components |
| 84 × 80 × 14 | 5,989,334 | 6,015,504 | 209 rebuild volumes and 209 brush components |

On 72 × 72 × 14, an archived 1.0.1 generator and current main produced identical
bytes. Each had 157 rebuild volumes. The original had six. Applying the
[boundary volume calculation](../../tools/bake/border_volumes.py) to the originals
accounted for both increases. The [boundary repair](EXP-245-keep-playable-boundary.md)
entered the build in `0ed02894`. Quick Builds had also started using compact
compression by default in `b0b36276`.

For a controlled trial, omit only `Build.playable_border` in the scratch process
that creates the starter. Keep all verification, trimming and landing steps.
With compact compression the 84 × 80 × 14 package matched its original SHA-256.
For 72 × 72 × 14 the export paths and every export payload matched, but the
compressed file was 5,893,810 bytes and failed the digest check. Repeat this
trial with the internal Quick Build's `--no-compact` option. The original digest
matched. Five further starters also matched with this combination.

| Internal build without the boundary pass | Grids matching the original digest |
| --- | --- |
| Compact | 84 × 80 × 14 |
| Standard | 72 × 72 × 14, 63 × 63 × 12, 26 × 34 × 8, 44 × 44 × 15, 54 × 54 × 12, 63 × 63 × 9 |

These are successful combinations, not a full matrix of attempts. Grid dimensions
do not identify the encoding. Only an exact match to the saved digest establishes
the source. The experiment did not exercise automated recovery, version 1 starters,
plain EW or an occupied destination. Ordinary playable maps still need the boundary
repair.

## KB-237 · Reading and saving an older comparison

Use a [test project](../../tools/mapmaking/tests/edit_fixtures.py) at schema 22
and a working copy at 26. [Visual review](../../tools/mapmaking/visual_review.py)
sent the older side to the real project store first. A simulated client and page
recorded a 409 stale-schema response before the page opened. Both the old read
and the current save passed validation separately.

In a temporary store, give a copy its own ID, name and output, omit its picture
and place it as an existing file. The store read it at 22. Removing that scratch
copy kept the original bytes. Rendering the pair this way remains to be tested.
See [F-1088](../findings-register.md#map-making).

## KB-232 and KB-230 · Incorrect diagnostics

- In the [spawn fixture](../../tools/editor/tests/editor_fixtures.py), put a
  generated box model over the first pod and the hard Meld point. With the
  model absent there were no spawn warnings. With box collision and again with
  collision None the compiler counted two of three pod points and warned about
  the Meld group. In a separate trial, two generated shell plates with
  `collidesAfter=False` also produced `mission-object`, `mission-spawns` and
  `landing-blocked` at the affected mission and landing points. The solid plates
  gave the same messages. These are compiler estimates. Actual Meld placement
  remains untested. See [EXP-260](EXP-260-alien-base-variants.md).
- Give [record_names](../../tools/mapmaking/build_checks.py) two project records
  and two simulated built actors with the same position and yaw. Both took the
  first record's label. Reversing the records changed both labels. The writer
  already records the correspondence in the native copy records. Only a relit
  build currently includes `builtActors` in its final manifest. See F-1070.

## KB-231, KB-41 and KB-64 · Preview and build comparisons

- At density 0.325 and height 1100, [the preview](../../tools/viewer/web/atmosphere_shader.js)
  gave 17.8% haze for both 0 and 0.001 falloff at the deck view from
  [EXP-259](EXP-259-harbor-height-fog.md). It gave 20.5% for 0.5. The compiler
  passed enabled zero to the native edit with no warning. The earlier battle
  showed clear ground at zero. The reported opaque view remains unexplained.
- On LAbductor_FarmOutskirts, sample [even_light](../../tools/bake/frac_walls.py)
  near a railing. Excluding the selected actor changed the sample from
  `XComFracLevelActor_0` to `XComLevelActor_2`. Excluding all actors returned
  no sample. That path retains the donor's lightmap. This checks the sampler,
  separate from the original patch and railing in F-267.
- Use a generated 192 × 96 × 64 ground block at the origin with no rotation.
  Set the source actor scale to (2, 3, 4), component translation to (7, 11, 13)
  and component scale to (3, 2, 1.5). The compiler returned bounds
  (7–583, 11–203, 13–109). The writer's placement matrix and
  [prefab bounds](../../tools/viewer/prefab_bounds.py) gave
  (7–199, 11–107, 13–77). Removing scale after composing the drawing matrix
  retains an origin of (14, 33, 52). This is a synthetic case. None of 411
  matched catalogue rows across 46 prepared donor maps exhibited the combination.
