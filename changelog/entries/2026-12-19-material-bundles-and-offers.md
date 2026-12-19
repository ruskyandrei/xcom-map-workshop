### Materials made from pictures travel in bundles and in an agent's offers

A material made from the user's pictures now travels as a model does.

- **Bundles** ([asset_bundles.py](../../tools/viewer/asset_bundles.py)): the kinds are `model`, `material` and
  `prefab`, a material's files `materials/<id>/material.json` and its pictures. A model's bundle carries the materials
  its slots are bound to, a prefab's those its zones and its models' slots name, each once; one left out is named.
  Reading one back checks the record by the store's validator and every picture through the one reader.
- **Imports** ([asset_exchange.py](../../tools/viewer/asset_exchange.py)): each material is judged by content digest
  (add, same, reuse, conflict), written first, and the bundle's models' slots and prefab's zones are pointed at where it
  ended: its new id on keep both, its next revision on replace. The Import window's rows and the import's `seen` take
  them ([asset_exchange_words.js](../../tools/viewer/web/asset_exchange_words.js) `judgedRows`,
  [asset_import.js](../../tools/viewer/web/asset_import.js)).
- **Export alone**: `GET /assets/bundles/material/<id>.zip`, and `mapmaker asset export <id> [--type material]`
  ([asset_bundle_commands.py](../../tools/mapmaking/asset_bundle_commands.py)).
- **An agent's offer** ([asset_offers.py](../../tools/viewer/asset_offers.py),
  [asset_transfers.py](../../tools/mapmaking/asset_transfers.py)): the library lists `materials`; a material has a
  model's `files.json`, `file` and `offer` routes; `mapmaker asset import <id> --editor [--type material] --proposal`
  previews and `--apply` writes one, with its links and transfers kept by kind and `asset recover` settling one cut
  short. `publish`, `put` and `prefab import` hold the materials a map's zones name to the user's library
  (`assets-not-in-library` with the offer as the next step); one that neither library holds is a note, since its zones
  then keep their look's own. `needs` gives the user's library's row for each.
- The manifest's `namedMaterials` lists materials from pictures as `pictured` (by id, with their zones) instead of
  failing the Build ([build_materials.py](../../tools/editor/build_materials.py)); a build's result notes them
  ([map_runs.py](../../tools/mapmaking/map_runs.py)).

**How it was checked**: `viewer -k test_asset_exchange` (27, four new: a material alone, a model and a prefab carrying
theirs, keep both and replace pointing the slot and the zone, a picture the reader refuses);
`mapmaking -k test_material_transfers` (2, new, on two real editor servers on ports 8796 and 8797: publish waits, the
preview writes nothing, the offer writes the same content, a bound model follows, the second offer is the same; a bound
model whose material the user lacks is refused by name); `editor -k build_materials` (8); `mapmaking -k
test_asset_bundles`, `-k needs`, `-k test_skill_texts`; `node` (91 files).

**Agents**: `mapmaker asset import --help` and `asset export --help` name `--type material`; contracts section 27f
gives the routes and the bundle form. **Known gaps**: `asset fetch` does not copy one of the user's materials into a
workspace yet; a bundle's material conflict on the page uses the model's row words.
