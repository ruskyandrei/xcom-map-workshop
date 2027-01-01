### Place drawn geometry at the component offset used by the build

The [compiler](../../tools/editor/compiler.py) and [prefab measurement](../../tools/viewer/prefab_bounds.py)
now [remove the donor's scales](../../tools/viewer/export_math.py) before composing
the component offset. The [same rule](../../tools/viewer/web/gizmo.js) aligns
[placed pieces](../../tools/viewer/web/scene_pieces.js), [drawing previews](../../tools/viewer/web/made_drawing.js)
and [paste previews](../../tools/viewer/web/clipboard.js). Existing project poses
and the writer are unchanged. Narrowed [KB-64](../../KNOWN-BUGS.md)
to mirrored components. A component matrix alone cannot distinguish every
mirrored component scale from a rotation.

The [shared cases](../../tools/viewer/tests/generated_pose_cases.json) cover
offsets, rotations, signed actor scales, cancelling scales and older exports.
The [page](../../tools/viewer/tests/generated_pose_test.mjs) and
[compiler](../../tools/editor/tests/test_compiler_generated.py) regressions failed
before the fix and now agree with the writer and prefab calculation. The
[command test](../../tools/mapmaking/tests/test_map_runs.py) reads the corrected
`newBox` through `mapmaker compile <key> --json`, as described in the
[installed skill](../../tools/mapmaking/skill/references/prefabs.md).

Independent review compared both editors before and after, then exercised
selection, numeric movement with Snap off and on, undo and the paste preview.
The two offset test blocks now meet flush. On Temple Ship, a Quick Build using
a component scaled to 0.1 on X gave a block 192 × 96 × 64 in both the report
and the reopened package. Targeted editor, viewer, Node and mapmaking checks
passed. One pre-release integration test was skipped. No battle was run.
