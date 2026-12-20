### A replaced or added material picture is saved with its own bytes

Fixes KB-168. A picture dropped on an open material (on the view, or on one picture's slot) or chosen with Replace…
or Add… was put in the edit as the saved picture kept: the reading's row names its upload `key`, and the edit took a
picture with no `upload` for the saved one. Save then kept the old file under the new file name, and a role the
material had no picture of failed with nothing saved to keep.

- [material_view_rules.js](../../tools/viewer/web/material_view_rules.js): a picture put on a slot is always the one
  sent (its row's `key` or `upload`); a row naming no upload is a fault, never the saved picture kept, and a picture
  neither sent nor kept is sent as neither, which the server refuses.
- [material_writes.py](../../tools/viewer/material_writes.py): a `{kept: true}` with nothing saved to keep (a new
  material, a draft with no source, a role the saved one has no picture of) is a 400 `material-kept`, where a draft
  used to leave it out quietly; an upload no longer waiting is a 404 `missing` naming its role, with the remedy to drop
  it on its slot again, on the draft route and both saves. The contracts' section 27i says so
  ([editor-contracts.md](../../research/editor-contracts.md)).

Checked with `material_view_test.mjs` (a reading's row on a saved material's colour slot and on a role it lacks: the
picture sent in the edit and in what Save sends; a row with no upload refused), which failed before the fix, and the
viewer suite's `test_material_writes` `test_a_picture_replaced_or_added_is_saved_with_its_bytes` on a real server (a
64-pixel colour picture replacing a 128-pixel one saved with its bytes, a normal map added, the three kept-with-nothing
cases refused, a gone upload named), whose refusals failed before. The `material-view` browser check now drops a
smaller colour picture and a first shine picture on a saved material's slots and reads the saved record back. The
findings register's F-950 records the server's quiet half.

Agent use: no `mapmaker` command sends these routes (an agent makes a material from pictures with `mapmaker asset new
material`, which goes through `material_assets` directly), so no agent behaviour changes; the routes' refusals are in
the contracts for any client.
