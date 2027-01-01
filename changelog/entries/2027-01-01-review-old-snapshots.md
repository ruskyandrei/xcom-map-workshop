### Compare pictures with an older project after upgrading

[Review](../../tools/mapmaking/visual_review.py) opens a readable older
snapshot as a disposable workspace file. The server still refuses saves
from an outdated page. Current projects use the normal save path.
The baseline, comparison evidence and working copy retain their identities.
Removed KB-237 from [known bugs](../../KNOWN-BUGS.md).

See [review help](../../tools/mapmaking/project_edits.py) and
[editing a project](../../tools/mapmaking/skill/references/editing-a-project.md).
The [real command check](../../tools/mapmaking/tests/test_project_edit_missions.py)
requires a comparison sheet from a schema 22 baseline. The
[snapshot tests](../../tools/mapmaking/tests/test_visual_review.py) also
check failure cleanup and refusal of future schemas. Independent review
of the overview and detail pictures found the expected marker. The
diff and warnings matched `mapmaker review <key> --no-pictures`, with
unchanged project files. No editor control or game behaviour changed.
