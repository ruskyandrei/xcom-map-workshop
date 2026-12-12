### A Long War change that names a deleted part keeps running for the parts kept (rule 1 as played)

Deleting one of the parts a patch level's change names (the Bar's dumpster blocks, in the Patches view) used to cut
the whole change, so it no longer ran for the parts the project keeps: the other dumpster's hidden block outlived its
dumpster (F-376, EXP-137). [EXP-141](../../research/experiments/EXP-141-rule-1-kept-change.md) played the change left
in: the kept block went with its dumpster, and the deleted block's dumpster destroyed did nothing visible and logged
nothing, with no crash or hang. So rule 1 now keeps a change running when every part it would act for and no longer
finds is one the project deletes and it names others the project keeps.

- [patch_edits.py](../../tools/editor/patch_edits.py) `needs`: such a change is not cut; a note `patch-needs-kept`
  says it keeps running for the kept parts, what the game then does there (`kept_words(..., running=True)`: "goes
  when the piece the change ties it to is destroyed") and that it does nothing for the deleted ones. A change with
  every part it names deleted is still cut (note `patch-needs`); one cut by a deleted area it chooses by still warns
  of the parts kept (warning `patch-needs-kept`, as before).
- The page's twin, [patch_rules.js](../../tools/viewer/web/patch_rules.js): `needs` leaves such a change out and
  `runsFor` lists it, `runsWords` says it. The Patches view ([patches_wiring.js](../../tools/viewer/web/patches_wiring.js))
  keeps its tick on with no warning, and says it in the row's title, the change's panel, the level's panel and the
  Delete hint ("the change that acts on it keeps running for XComLevelActor_1").
- [editor-contracts.md](../../research/editor-contracts.md), F-376 and the EXP-137 script's note
  ([exp137_project.py](../../tools/editor/examples/exp137_project.py): its project a now builds otherwise than
  EXP-137 played) say so.

Checked: EXP-141 (one hidden session on the LWR v3 lab copy, a quick build of the Bar with the block deleted, three of
the game's pictures kept privately); test_compiler_patches.py's rule 1 test rewritten (the change kept and noted, cut
with every part deleted, warned of when an area cuts it with or without a block deleted, a block the compiler takes
out itself); patch_rules_test.mjs (`needs`, `runsFor`, `runsWords`, the switch of a change cut whole); browser_patches.py's
block deletion part (the tick on, no warning, the hint, the row's title, both panels, undo); the editor suite's
test_compiler_patches, the node suite, `browser_smoke.py --all --runs patches`, web_names.py and the repo suite.

Known gaps: only a destroy action was played with its part deleted; a change that hides or attaches its parts is
treated the same way without a run of its own. Marked editor shots of the run were not made.
