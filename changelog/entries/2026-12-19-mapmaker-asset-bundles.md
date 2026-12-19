### The map maker exports and imports bundles of models and prefabs

An agent can now pass a workspace's models and prefabs on as bundles, and take one in (asset library stage L2b,
item 7).

- **`mapmaker asset export <id> [--out <file>]`** writes a model as a bundle: one `.zip` with its record, its file and
  its kept source files, a manifest and a README. The same content makes the same bytes. The default is
  `<workspace>/bundles/<name>.zip`.
- **`mapmaker prefab export <prefab> [--with-assets] [--out <file>]`**: a new command.
  - With `--with-assets` it writes a bundle with every model the prefab places.
  - Without it, it writes the prefab's `.json` alone and names each model it leaves out.
- **`mapmaker asset import <bundle.zip>`** imports a bundle, `--preview` first.
  - It goes through the editor's own check and judgement ([`asset_bundles.py`](../../tools/viewer/asset_bundles.py),
    [`asset_exchange.py`](../../tools/viewer/asset_exchange.py)).
  - All of it is written together or none (`AssetStore.commit_many`).
  - A conflict stops it with `bundle-conflict`, naming `--keep-both` and `--replace`; each flag then answers every
    conflict.
  - A refused bundle gives its code (`bundle-zip`, `bundle-digest`, ...) and what to do.
- The code is in [`asset_bundle_commands.py`](../../tools/mapmaking/asset_bundle_commands.py). The `.zip` is routed
  from [`asset_commands.py`](../../tools/mapmaking/asset_commands.py) `run_import`, and the family is in
  [`mapmaker.py`](../../tools/mapmaking/mapmaker.py).
- The texts:
  - [the skill's models.md](../../tools/mapmaking/skill/references/models.md) has a new section, "Bundles: a model or a
    prefab to pass on as one file";
  - [prefabs.md](../../tools/mapmaking/skill/references/prefabs.md) says how a prefab travels as a file;
  - [INSTALLED-AGENTS.md](../../tools/release/INSTALLED-AGENTS.md) names both commands.
- An offer of a whole bundle to the user's library is not added. It would need a route in the editor that takes a
  bundle as a proposal, reviewed and applied on the user's yes as an offer of one model is (`asset_offers.py` with
  `commit_many`). Until then an agent offers each model and the prefab by the existing commands, and the skill says so.

**Checked:**

- [`test_asset_bundles.py`](../../tools/mapmaking/tests/test_asset_bundles.py), with two fresh workspaces:
  - the first imports a model, places it in a prefab and exports both, the same bytes twice;
  - the second, empty, previews the bundle (nothing written), imports it, shows and checks the model, and builds its
    mesh to the same bytes as the first;
  - taken again, the bundle writes nothing;
  - a conflict is named, then kept both and replaced;
  - a prefab exported alone names its model as left out;
  - a cut bundle is refused whole.
- `test_skill_texts.py` holds every new `mapmaker` line.
- The asset and help tests of the `mapmaking` suite pass.

**How a user and an agent find it:**

- An agent finds both commands in `mapmaker asset --help` and `mapmaker prefab --help`, the skill's models.md and
  INSTALLED-AGENTS.md.
- A user imports the bundle on the Open window.
