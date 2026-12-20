### Materials named Draft or Reading are saved, renamed and deleted

Fixes KB-192. A material whose id is `draft` or `reading` (a name Draft or Reading gives it, made in the editor or by
an agent) opened, but its save, rename and delete answered 404: the route parser kept both ids for the draft's page
record and the reading of pictures under every method, though those two routes are a POST's alone.

- [material_writes.py](../../tools/viewer/material_writes.py) `material_part`: any id is the material's for a PUT or
  a DELETE; `answer` still takes a POST of `reading.json` and `draft.json` for their own routes first, so neither is
  ever saved by them. A material already made with either id is edited and deleted as any other. The contracts'
  section 27i says so ([editor-contracts.md](../../research/editor-contracts.md)).

Checked with the viewer suite's `test_material_writes` `test_materials_named_as_the_routes_are_edited_and_deleted` on
a real server (a material made as Draft from the page and one saved as `reading` beside it: each opened, renamed, its
fields saved and deleted; the reading and the draft's page record still answering their POSTs with nothing saved),
whose saves and deletes failed with 404 before the fix, and the rest of that file.

Known gap: saved looks have the same fault for the ids `draft` and `applied`, where it stops a read too; it lies in
another module, left as it is and recorded as KB-203 in [Known bugs](../../KNOWN-BUGS.md).

Agent use: `mapmaker asset new material draft ...` makes such a material in a workspace's library; it is now edited and
deleted from the editor like any other. No `mapmaker` command sends these routes, so its commands, help and skill are
unchanged.
