### Merge the editor code quality work and close KB-101

Merged the [editor quality changes](2026-12-15-editor-quality-verification.md) into main.
Removed KB-101 from [known bugs](../../KNOWN-BUGS.md) and marked
[F-411](../../research/findings-register.md#f-411--pack-notes-in-a-short-window) fixed.
Expanding pack notes now leaves the Export map pack button accessible in short windows.

All ten suites passed on the branch, including the pre-release workflows. The installed pack
and all-map transplant checks passed separately. All 117 browser checks passed across the
grouped and supplemental runs. One background sound request was cancelled on the first run.
The cue played and stopped correctly in isolation and the whole group passed on retry.

The merged tools match the tested branch. Checked the merge diff and ran the repository suite.
The [installed skill](../../tools/mapmaking/skill/SKILL.md), commands and permissions are unchanged.
