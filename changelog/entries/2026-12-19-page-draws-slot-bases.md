### The page draws each model slot on its base: a cut-out cut, glass see-through, backs drawn

A placed model's slot is drawn on the page as the Build writes it: on the control's record for `PROP_Objects` and on
the base's master for another, with the slot's own textures (DXT5 where its base reads an alpha, and the DDS says so)
and the Build's values, its program sliced from the base's compiled shaders with them. A cut-out is cut by its
program's mask, glass is see-through by its program's opacity (one tint, the game's fixed 0.1), and a slot's backs are
triangles of the page's mesh. Where a base can't be read or its program sliced, the slot is drawn plainly (a cut-out
still cut by its colour's alpha where its base cuts by that, glass a fixed see-through) and the record's
`approximation` names the slot, its base and why.

- [`asset_page.py`](../../tools/viewer/asset_page.py): `plan_of`, each slot's plan and values in the page's file
  (`PAGE_VERSION` 3, the bases' table in its code), `slot_material` by base, `plain_material` by kind,
  `control_material(library, base, values)`, `_base_program`; the record's slots name their base, kind and backs.
- [`viewer.py`](../../tools/viewer/viewer.py): the page's reader of a slot's base takes the base and values.
- [`shared_fixtures.py`](../../tools/tests/shared_fixtures.py): `bases_model` stands its panels upright.

Checked: [`test_asset_page.py`](../../tools/viewer/tests/test_asset_page.py)'s new test (each slot's base, kind and
backs; the cut-out's DXT5 colour and kept cut; glass translucent on its one tint; the lamp's glow; the backs' triangles;
a base that can't be read drawn plainly with the approximation naming it); `run_tests.py bake viewer -k model_bases -k
asset_page -k model_light -k asset_view -k asset_writes`. A headless look on a test server (port 8796, scratch folders,
every base switched on by `XMW_TRY_BASES`) at the generated model of five slots over URB_Bar, in both looks from the
front and from behind: the grille cut, the pane see-through, the sheet drawn from both sides, the lamp glowing; no page
error.

How a user and an agent see it: the asset view and a placement draw it; the page record (`GET
/assets/models/<id>.json`) gives each slot's `base`, `draws` and `backs`, and `approximation` where a slot is drawn
plainly.

Known gaps: while a base is not offered its slot is built, and drawn, opaque on the control's base.
