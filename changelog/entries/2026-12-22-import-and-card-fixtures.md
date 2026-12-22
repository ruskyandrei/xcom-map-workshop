### Exercise prepared imports and model pictures with current test fixtures

The [mapmaker library check](../../tools/mapmaking/tests/test_editor_reads.py) now uses the
[exporter's receipt](../../tools/viewer/catalogue.py) for an imported map. It verifies that
`mapmaker needs` still requests preparation without the receipt and that a matching export is
recognized on fetch. The [model picture check](../../tools/viewer/tests/card_pictures_test.mjs)
provides the details element the Models tab queries and retains the checks for picture reuse
and refresh after material changes.

The full pre-merge run exposed both incomplete fixtures. All 43 editor-read and scene tests
and all 132 Node test files passed on rerun. These changes only affect tests. The shipped
commands, agent discovery, editor interface and user files are unchanged.
