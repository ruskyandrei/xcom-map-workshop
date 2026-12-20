### Join a separate wall cap to its support

Removes KB-161 from [Known bugs](../../KNOWN-BUGS.md). [The cap](../../tools/bake/wall_cap.py)
shares its supporting [wall](../../tools/bake/frac_wall.py)'s top fragments. It adds collision and
keeps the outer extensions when a [large wall is split](../../tools/bake/made_split.py). The
[page](../../tools/viewer/web/made_free.js) includes the cap in the mesh request and bounds.

Pick two aligned made walls in the [Wall section](../../tools/viewer/web/index.html) and choose **Join cap**.
The [panel](../../tools/viewer/web/made_panel.js) and [editor](../../tools/viewer/web/app.js) turn the top wall
into an integral cap on the lower wall in one undo step. The [join](../../tools/viewer/web/wall_cap_join.js)
preserves the lower wall's pose, original top and openings. A single material named on both faces and trim of
the upper wall replaces the supporting wall's trim too. The tooltip and preview flag that change. Grouped,
linked, damaged or misaligned pieces stay separate. The [compiler](../../tools/editor/made_edits.py) checks
cap dimensions and [includes the overhang and height in the solid's box](../../tools/editor/compiler_tables.py).

Agents can find [`join-cap`](../../tools/mapmaking/wall_cap_join.py) in [mapmaker](../../tools/mapmaking/mapmaker.py)
help and the [pieces reference](../../tools/mapmaking/skill/references/pieces.md). Preview with
`mapmaker join-cap <key> <lower> <upper> --dry-run` or add `--prefab` for a workspace prefab. Review the
surviving actor, dimensions and trim, then omit `--dry-run` to save the workspace change. Compile the map or
check the prefab again. A generator can supply `cap` directly to its wall method.

Checked [bounds and invalid caps](../../tools/editor/tests/test_compiler_wall_cap.py),
[map and prefab edits](../../tools/mapmaking/tests/test_wall_cap_join.py), [shared cases](../../tools/viewer/tests/wall_cap_join_cases.json)
in [Node](../../tools/viewer/tests/wall_cap_join_test.mjs) and Python, plus [grouping and undo](../../tools/viewer/tests/browser_walls.py)
in the browser. On temporary copies of eight authored pairs, both the command and the Wall button preserved
the intended extensions and trim choices. Four prefab cases that initially lacked an export passed
when rerun with the blank stage in a scratch cache.
The join covers simple, level caps up to 24 units high with equal overhangs across the two faces.
[EXP-212](../../research/experiments/EXP-212-wall-caps-debris-and-shaded-cuts.md) checks the integrated shape in battle.
