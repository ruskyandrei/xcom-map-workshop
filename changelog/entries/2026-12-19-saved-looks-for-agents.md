### The map maker keeps, gives, passes on and offers saved looks

An agent can now do with saved looks what the editor's user does (asset library stage M6, item 6).

- `mapmaker asset new look <id> --from <key> --piece added:<id>` keeps a made wall's look.
  - It takes the wall from a map's saved project, or from a prefab with `--prefab`.
  - It says each line of what it keeps and what it leaves; `--preview` writes nothing.
- `mapmaker asset show <id> --type look` says the look in words, with each material it names. A material from
  pictures the workspace lacks is warned of. `asset list --type look`, `asset check --type look` and
  `asset delete --type look` read and move it as any asset.
- A generator gives it with `d.wall(ctx.assets.look(<id>), ...)`, and `p.wall` takes one too:
  - the wall is made in the look's base look and keeps its own size, place, gaps and break pattern;
  - `sides=` and `materials=` beside it go over the look's;
  - what does not fit is a warning of `mapmaker generate`.
- A change list's `apply-look` operation gives a look to made walls. A wall whose base look changes takes the new base
  look's donor.
- `mapmaker asset export <id> --type look` writes its bundle, and `mapmaker asset import <bundle.zip>` takes one.
- `mapmaker asset import <id> --editor --type look --proposal` offers it to the user's own library. It writes there
  only with `--proposal <reference> --apply`, on the user's yes.
  - The offer carries the look's record alone.
  - A material from pictures it names that the user's library lacks is warned of, with the offer that brings it.
  - The editor's side is `GET /assets/looks/<id>/files.json`, `POST /assets/looks/<id>/offer` and the library's
    `looks` for agents.
- The code is:
  - [`look_commands.py`](../../tools/mapmaking/look_commands.py);
  - `asset new look` in [`material_commands.py`](../../tools/mapmaking/material_commands.py);
  - [`asset_commands.py`](../../tools/mapmaking/asset_commands.py) (show, check, import's `--type`);
  - the generator: [`map_doc.py`](../../tools/mapmaking/map_doc.py) and
    [`prefab_doc.py`](../../tools/mapmaking/prefab_doc.py) `wall`,
    [`model_assets.py`](../../tools/mapmaking/model_assets.py) `look`,
    [`map_generator.py`](../../tools/mapmaking/map_generator.py) (its warnings),
    [`generator_api.py`](../../tools/mapmaking/generator_api.py);
  - the change list: [`change_lists.py`](../../tools/mapmaking/change_lists.py) and
    [`change_things.py`](../../tools/mapmaking/change_things.py) `op_apply_look`;
  - passing on: [`asset_bundle_commands.py`](../../tools/mapmaking/asset_bundle_commands.py),
    [`asset_transfers.py`](../../tools/mapmaking/asset_transfers.py) and
    [`asset_offers.py`](../../tools/viewer/asset_offers.py).
- The skill has a new reference, [saved looks](../../tools/mapmaking/skill/references/saved-looks.md), linked from its
  step 3. Its answers are in [research/editor-contracts.md section 27j](../../research/editor-contracts.md).

**Checked:**

- [`test_look_commands.py`](../../tools/mapmaking/tests/test_look_commands.py) works in a fresh workspace with a
  fetched project. It checks:
  - a wall dressed by a change list, its look kept after a preview that writes nothing;
  - the look shown in words, checked and listed;
  - the look given to a new wall and the first wall in one list, each keeping its size, the new wall taking the base
    look's donor;
  - exported, and imported by a second workspace;
  - deleted, the walls keeping theirs;
  - a look kept from a prefab's made wall (`--prefab`);
  - a crate, a missing `--from` and a look not there refused;
  - a generator's `d.wall` taking a saved look, with a thin face said in `doc.notes`, and the same in the generator's
    own process as `mapmaker generate` runs it, the note in its output.
- [`test_look_transfers.py`](../../tools/mapmaking/tests/test_look_transfers.py) uses two real editor servers. It
  checks:
  - the preview's proposal and its material warning, nothing written;
  - a wrong proposal refused;
  - the offer written on `--apply`, the same digest there, and listed for agents;
  - offered again: the same, nothing written.
- `test_skill_texts.py` holds the new reference's commands and samples to the real ones.

**How a user and an agent find it:**

- An agent finds it in `mapmaker asset new --help`, `mapmaker asset show --help`, `mapmaker patch apply --help`
  (`apply-look`), `mapmaker api` (`ctx.assets`) and the skill's saved looks reference.
- The user sees what an agent offers on the Open window's Assets side (Looks).

**Known gaps:**

- `mapmaker asset recover` does not list a look's offer. It is one request, read back when its answer is lost, so it
  leaves nothing to settle.
