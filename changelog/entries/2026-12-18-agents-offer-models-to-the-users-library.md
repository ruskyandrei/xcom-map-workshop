### An agent reads the user's asset library and offers a model to it on the user's yes

A map an agent makes with a model of its own can now reach the user's editor (the asset library plan, 22.2 and
22.4): the agent reads the user's library, copies a model from it whole, offers one of the workspace's to it, and
`publish`, `put` and `prefab import` succeed once the library holds every model the map places. Nothing is written
there without the user's yes.

- The editor's routes for an agent, [asset_offers.py](../../tools/viewer/asset_offers.py) (contracts section 27c):
  `GET /assets/library.json` (each model's id, name, tags, revision, content digest, size in tiles, triangles and one
  placement's weight; the conditions a write may require), `GET /assets/models/<id>/files.json` and `.../file` (a
  model as saved, each file by its SHA-256), `GET /assets/offers/<upload>.json` and `POST /assets/models/<id>/offer`:
  the model and its kept `source/` files sent as one zip of stored files through the existing upload route
  (`?bundle=1`, [asset_writes.py](../../tools/viewer/asset_writes.py)), every file held to the record, then saved by
  the store with its own checks, `expectedRevision` and `require` (revision, no drafts) in its lock. The log's `asset`
  line says `do: offer, by: agent` and the proposal. [viewer.py](../../tools/viewer/viewer.py) routes them first.
- [asset_store.py](../../tools/viewer/asset_store.py) `AssetStore.adopt`: a revision kept as another library holds
  it (its revision, dates and origin), so a fetched model's content digest is the user's.
- The map maker, [asset_transfers.py](../../tools/mapmaking/asset_transfers.py): `mapmaker asset list --editor`,
  `mapmaker asset fetch <id> --editor [--as <id>]`, `mapmaker asset import <id> --editor [--as <id>] --proposal`
  (the preview writes a proposal: new model or a new revision over the user's revision N, what differs, the weight)
  and `--proposal <reference> --apply` (written only while the user's library is as reviewed), and
  `mapmaker asset recover [<id>] [--editor] [--apply]` (an offer or fetch cut short: recorded, closed with its waiting
  upload let go, or stopped; never sent again). A model of that id that is another model, or one the user saved since,
  is never written over: the refusal names `--as <new id>`. The tie between a workspace model and the user's is kept in
  `.mapmaker/asset-links`.
- [project_patch.py](../../tools/mapmaking/project_patch.py) `assets_held`: `publish`, `put` and `prefab import` hold a
  document's models to the user's library by content digest (`asset_transfers.library_check`) and name
  `mapmaker asset import <id> --editor --proposal` for each it lacks (`assets-not-in-library`) or holds older
  (`assets-older-in-library`); `new_assets` and `assets_refusal` are gone. [project_needs.py](../../tools/mapmaking/project_needs.py)
  `judge_asset` and [editor_reads.py](../../tools/mapmaking/editor_reads.py) `needs`: `needs --editor`, `fetch` and
  `prefab fetch` name `mapmaker asset fetch <id> --editor` for a model the workspace lacks, and the offer for one the
  user's library lacks (`need-offer`).
- The skill ([SKILL.md](../../tools/mapmaking/skill/SKILL.md)'s list of what reaches the editor and step 10,
  [models.md](../../tools/mapmaking/skill/references/models.md)'s "The user's models" and "Giving a model to the user's
  library", [published-projects.md](../../tools/mapmaking/skill/references/published-projects.md),
  [prefabs.md](../../tools/mapmaking/skill/references/prefabs.md)), the workspace's
  [AGENTS.md](../../tools/mapmaking/templates/AGENTS.md), [INSTALLED-AGENTS.md](../../tools/release/INSTALLED-AGENTS.md)
  step 4, contracts sections 18, 23, 24 and 27c, and [ARCHITECTURE.md](../../ARCHITECTURE.md)'s row.

Checked: [test_asset_transfers.py](../../tools/mapmaking/tests/test_asset_transfers.py) against two real editor
servers on scratch folders (test ports 8790 to 8793) and a proxy losing what a test names: the listing and a whole
fetch, a fetch refused over the workspace's own model and `--as`, a `.gltf` model's sources both ways, publish refused
then made after the offer (the preview writing nothing, `--apply` without or with another reference refused, the log
line), a newer revision offered over the user's, another model of the id and one saved since never written over, a
stale review, an older editor, `needs --editor`, `prefab import`, an offer cut short settled by recover with its
upload let go, a lost answer read back as made, a fetch cut short, and a bundle holding a file the record does not
name; `AcceptedOffer` (pre-release) on the real install: import, a generator on a New map, compile, check, quick
build, publish refused, the offer previewed and applied, publish made, the user's server serving the model's page
record and mesh. The older refusal tests in [test_placed_models.py](../../tools/mapmaking/tests/test_placed_models.py)
now hold the new words. `run_tests.py mapmaking -k test_asset_transfers -k test_placed_models -k test_project_patch
-k test_prefab_transfers -k test_editor_reads -k test_project_needs -k test_asset_commands -k test_skill_texts`.

Known gaps: an offer's bundle is at most twice the model's file limit; an offer under `--as` leaves the map's
placements to be pointed at the new id by the agent; a material or a saved look is not offered yet (L4).

Agent use: `mapmaker asset --help`, `mapmaker asset import --help` and `mapmaker asset fetch --help`; the skill's
models page says the order of steps; a refusal of `publish`, `put` or `prefab import` names the exact
`mapmaker asset import <id> --editor --proposal` line, and the preview's next step names the `--apply` line.
