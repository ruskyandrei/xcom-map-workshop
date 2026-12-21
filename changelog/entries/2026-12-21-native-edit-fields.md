### Keep the native edit’s field rules in one place

The [compiler split](../../tools/editor/native_edit.py) transfers top-level fields in their
existing order. The [native tool](../../tools/bake/native_copy.py) now reads its arguments
directly into the build state. These changes remove 88 production lines net. The
[coverage recorder](../../tools/editor/tests/build_outputs.py) checks the ordered field list
as well as the writer’s other inputs.

[Record checks](../../tools/editor/tests/test_record_tools.py) cover order, empty landing
zones, boolean and copied-list exceptions and unspecified fields. Targeted compiler, native
command and repository tests passed. Compared ordered JSON and build state against the
previous functions on 1,260 seeded and boundary cases and the state of six captured real
edits. This preserves the format used by mapmaker compile and build, with no new commands
or changes to discovery. No in-game check was needed for the unchanged records.
