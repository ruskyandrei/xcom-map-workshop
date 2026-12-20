### An offered or copied revision writes only the files approved

**KB-185.** An agent's offer of a model's next revision (`POST /assets/models/<id>/offer`) went through the ordinary
save, which carries over the current revision's files the new one does not give anew. A model made from a `.gltf` and
its files, offered as a self-contained `.glb`, kept its six obsolete `source/` files at revision 2, so its content
digest was not the one approved and the transfer failed its check after the write. A map maker's copy of one of the
user's revisions (`AssetStore.adopt`, `mapmaker asset fetch`) carried them the same way. Now
[asset_offers.py](../../tools/viewer/asset_offers.py) `offer` and [asset_store.py](../../tools/viewer/asset_store.py)
`adopt` write the revision of the files the record names alone (`keep=()`, as a reimport and a bundle's replace do):
the bundle (or the copy) holds every one of them, so nothing of the revision before is needed. A material's offer is
written the same way.

Checked with the new [test_asset_offers.py](../../tools/viewer/tests/test_asset_offers.py): a user's model made from a
`.gltf`, offered and copied as the workspace's self-contained `.glb`, is at revision 2 with `model.glb` alone and the
workspace's content digest (both failed before the change: the digest differed and the source files stayed). The
map maker's transfer tests (models, materials, looks; offers, fetches, recovery) pass.

Agent use: `mapmaker asset import <id> --editor --proposal <ref> --apply` and `mapmaker asset fetch <id>` now verify
after such an update; nothing an agent types changed.
