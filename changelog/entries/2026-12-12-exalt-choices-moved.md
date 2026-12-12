### Move: the EXALT cleanup's choices into a pure module, unchanged

The rule that says which tags the EXALT cleanup changes on the placed actors' rows (`choices`, with `KEPT`, `VAPOUR`,
`REACH`, `PIECES` and `DRESSING`) moved from the Build's [exalt_cleanup.py](../../tools/bake/exalt_cleanup.py), which
imports the copy tool, to [exalt_choices.py](../../tools/bake/exalt_choices.py), which imports only `math`, so that the
compiler can ask it too without loading the Build. exalt_cleanup.py imports the names it uses from there; the page's
twin ([exalt_cleanup.js](../../tools/viewer/web/exalt_cleanup.js)) and [ARCHITECTURE.md](../../ARCHITECTURE.md)'s row
for the EXALT cleanup name the new module.

Checked: `tools/repo/moved_code.py HEAD tools/bake/exalt_cleanup.py tools/bake/exalt_choices.py --names choices`
(the same), bake `test_exalt_cleanup` with `XCOM_COOKED` at the LWR v3 lab copy, node `exalt_cleanup_test.mjs` and the
repo suite.
