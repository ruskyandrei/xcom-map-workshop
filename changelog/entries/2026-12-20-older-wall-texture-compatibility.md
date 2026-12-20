### Check the texture alignment fix when opening older projects and prefabs

Four [older document cases](../../tools/editor/tests/test_older_documents.py) expected the wall mesh from
before [the scaled material fix](2026-12-20-made-material-fixes.md). The same older wall built on main and
on this branch gives identical corrected bytes. The new test checks the corrected mesh and recreates the
historical bytes by replacing only the first texture coordinates in the affected material slot. The other
record, collision and geometry checks remain in place.

The four failing cases and the new test passed. The older project and prefab schemas still open without
writing, and saving leaves their build unchanged. This changes only the compatibility tests. The editor
and mapmaker still use the same document readers and wall generator.
