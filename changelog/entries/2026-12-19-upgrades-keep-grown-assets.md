### An upgrade keeps the assets later stages grew schema 1 by, and builds them the same

The upgrade tests ([test_asset_upgrades.py](../../tools/viewer/tests/test_asset_upgrades.py)) now hold a library that
an older editor wrote with the fields stages C1, B3 and M3b added to asset schema 1 in place: a kiosk whose collision
is boxes of its own and whose slot is bound to the library's material from pictures, a cart and its wreck as a pair's
import writes them, and a saved look whose faces' trims are set (one face none, the other another look's side) and
whose fragments are smaller. They are kept as records of their own
([asset_fixtures/schema-1-grown](../../tools/viewer/tests/asset_fixtures/schema-1-grown)) beside the first schema-1
library, which is unchanged, their models' bytes made by a frozen maker
([viewer_fixtures.py](../../tools/viewer/tests/viewer_fixtures.py) `grown_glb`, `schema1_grown_library`).

In each way an upgrade happens without Setup (a portable copy unpacked over the old one; beside it, the library in
Documents, named by the settings, or moved in from beside an old copy's projects) the newer editor now also places
each model and builds it: a project placing the crate, the kiosk and the cart and a wall given the grown look is
compiled from the library's capture, the kiosk's own boxes, the cart's wreck, the bound material, the wall's trims and
fragments carried into the Build's requests, and every mesh and texture made by the Build's own generators. Every way
builds the same bytes as a library made afresh, the library's files stay byte for byte, and the cache the older code
made (each model's geometry and the material's mips, of another writer's version) is made again. Then the
uninstaller's rules (the installer script's `[UninstallDelete]`, applied to the copy's folder) leave the library where
it was, listed and built the same.

Two helpers more than one suite's tests need are in
[shared_fixtures.py](../../tools/tests/shared_fixtures.py): `built_offline` (what a Build makes of a compiled
document's made pieces and models, as SHA-256s of its meshes, mips and slot bindings) and a compile's small scene and
document (`compile_scene`, `compile_document`, `placed_model`, `made_piece`).

Checked with the viewer suite's `-k Upgrades` and `-k OtherEditors`. Nothing an agent does changes: `mapmaker` reads
the same store (asset_store.py) and the same compile, which these tests hold.
