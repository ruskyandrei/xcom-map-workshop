### Explain why Break is unavailable when a prop disappears

The [Damage section](../../tools/viewer/web/made_breaking.js) stays visible when destruction leaves
no broken version to place. [The controls](../../tools/viewer/web/prop_breaking.js) explain Delete,
how to separate a linked part and how to wreck the whole vehicle. The [source tooltip](../../tools/viewer/web/pieces.js)
says when the piece disappears. [Selection buttons](../../tools/viewer/web/index.html) explain what
Delete removes and keep Save as prefab as an icon in the [narrow inspector](../../tools/viewer/web/style.css).
The B shortcut, project records and Build rules are unchanged.

The [patch help](../../tools/mapmaking/change_lists.py) and [shipped guidance](../../tools/mapmaking/skill/references/features.md)
explain how to check a base prop with `mapmaker inspect <key> --target <target> --json`. A standalone
piece whose look is `gone` can be left out with `delete`. Change lists still delete assemblies whole.
The [command test](../../tools/mapmaking/tests/test_project_edits.py) checks inspection, deletion and readback.

Checked the [prop rules](../../tools/viewer/tests/prop_breaking_test.mjs), [browser selection and shortcuts](../../tools/viewer/tests/browser_editing_tools.py),
the viewer and compiler destruction tests, skill text, page names and repository checks. In a scratch
editor, checked the moving van on URB_HighwayBridge and PayPhone_B on URB_IndustrialOffice down to
800 pixels wide. No game run. Pieces without exported damage states still have no prop Damage row.
