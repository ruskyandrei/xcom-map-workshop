# EXP-149 · A relight with no bounce samples near the edit

13 December 2026 · [F-359](../findings-register.md) · KB-67 · offline

## Which pieces failed

At the time of the check, 35 queue logs had a relight summary. Three reported a zero-size maximum,
all on the same piece of the atrium mall (revisions 39, 40 and 42). The 22 saved relight records in
`<builds>` had the same three failures. The older per-stage logs also show it on the mall on 2 December.
Some logs cover the same Build. Check `failed` in the relight record before counting a skip as a failure.

On revisions 40 and 42 the log says 730 skipped. The edit removed 647 components. All 82 entries
with “no LOD-0 texture lightmap” were components of interactive actors with no assigned static mesh
and no LOD record in the input package. The remaining entry had `failed: true`. Other maps also
leave out components hidden by default, with every texel buried, or moved in place with their bake.

The lab records added three more mall runs and three Fast Food runs with the same exception.
Only two distinct receivers failed. Both use `RoadPaint.Materials.MINST_RoadPaint`.

| Map | Component under `TheWorld.PersistentLevel` | Mesh |
| --- | --- | --- |
| Atrium mall on URB_OfficePaper_EWI | `XComMergedLevelActor_21.StaticMeshComponent_381` | `StaticMesh_0` |
| URB_FastFood and its import | `StaticMeshActor_134.StaticMeshComponent_607` | `RoadPaint.Meshes.RoadPaintDashedWhite_1536` |

## Reproduce on the original Fast Food

Copy the package and texture caches to scratch. Use an empty output folder outside the input folder.
Run [relight.py](../../tools/bake/relight.py) from the repository root.

```text
python -B tools/bake/relight.py <input>/URB_FastFood.upk <out> Paint --cache Lighting_7351 --component TheWorld.PersistentLevel.StaticMeshActor_134.StaticMeshComponent_607 --remove-caster XComLevelActor_337 --no-shadow-maps --jobs 1
```

The 8 December edit removed two casters, the original of the moved building and the grounded
Skyranger. Removing just the ship as above reproduced the error. Substituting `StaticMeshActor_0`
for the ship left the paint outside the quick reach test. With one failed receiver and nothing
written the relight stopped. The full Builds wrote other pieces and continued.

## Where the samples went

Call `prepare_component`, `compute_component` and `assemble_component` with the worker's scenes and
reach test to see the traceback before the worker turns it into a skip. The stride of two selects
even rows and columns of the lightmap. The reached strip missed that grid. The other strips had
samples, all farther away in world space than the smoothing margin of three filter widths.

| Input | Unburied texels | In reach | Samples before filtering | Margin | Nearest sample |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mall 40 and 42 | 2,796 | 1 | 679 | 35.73 | 315.56 |
| Fast Food and import | 12 | 6 | 3 | 192.09 | 640.00 |

Both lost every sample. [bounce.smooth](../../tools/bake/bounce.py) passed `k=0` to
`cKDTree.query`, where NumPy raised “zero-size array to reduction operation maximum which has
no identity”. Keeping distant samples would borrow another strip's light. The fix applies the
existing rule for a sampling grid that misses a piece to the part in reach. Gather there at
each reached texel in both scenes. An edit reaching no texel still does no work.

## Checks after the fix

Replay from copies of the pre-relight packages, argument files and light edits, with one worker
and no piece cache. The relight's usual write threshold is 0.043.

- **Mall** · Keep the original scenes and restrict the work to the failing component, with shadow
  maps off. Each of revisions 39, 40 and 42 gathered at one texel, measured zero change and returned
  an unchanged package. No other part of these Builds was rerun.
- **Fast Food** · Run the complete lighting stage for the original, its import and the EXALT cleanup
  check, including shadow maps. All three gathered at six texels and measured a maximum change of
  0.00185 on the paint. It went from failed to unchanged. Each output package and lighting cache
  matched its previous SHA-256. The original and import each had 23 relit, 95 unchanged, 13 outside
  the quick test and two removed. All six replays had zero failed receivers.
- **Positive control** · On the original Fast Food input, supply a synthetic `--light-edits` record
  moving `GeneratedMeshAreaLight_204` over the strip as a white point source at (4272, −2071, 65),
  radius 200, brightness 1, source radius 1 and falloff exponent 2. The old code failed. The new
  code measured a maximum change of 2.314 and wrote all six reached texels. Decoding the package
  showed all six brighter. Rescaling and compression also changed the other six on that piece by
  less than 0.009 in summed flat light. The writer reported no changes to other pieces.

These checks cover the worker failure and what the baker writes. They do not establish a visible
lighting difference in the recorded maps. No battle was played.
