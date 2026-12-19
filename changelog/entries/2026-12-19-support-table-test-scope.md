### The material index's support-table test reads only its own table

The support table's document gained a second table (the Build's bases for a model's slot, with its own columns:
base, kind, route). [`test_material_index.py`](../../tools/viewer/tests/test_material_index.py)'s `SupportTable` read
every six-column row of the document and took the new table's played row (`PROP_Objects`, opaque, copy) for a run the
index lacked; it now reads only the table whose header is base, permutation and mesh. No editor behaviour changes.

How an agent finds it: the test's `rows`; the second table is held to `material_bases.OFFERED` by
`test_model_bases.py`.

Checked: `run_tests.py viewer -k SupportTable -k material_index`.
