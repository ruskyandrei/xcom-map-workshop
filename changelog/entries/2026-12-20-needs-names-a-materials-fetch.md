### Needs names a material's fetch from the user's library, and `asset fetch --type material` copies it (KB-186)

After a material from pictures that the workspace had offered was saved again in the user's library,
`mapmaker needs <key> --editor` stopped with `KeyError('fetch')`: the newer-revision path took every asset to have a
fetch line, and only models had one. A material the workspace lacked and the user's library held was answered with
"make it again from the user's pictures". `mapmaker asset fetch <id> --editor --type material` now copies a material
from pictures whole, as a model is copied (its record and pictures, each read by its SHA-256 and the material read
again after, its revision, dates and content digest the user's, its link under `.mapmaker/asset-links`, a fetch cut
short settled by `mapmaker asset recover`), through the editor's existing material routes. `needs --editor` names
that line for a material a map names that the workspace lacks or holds an unchanged older copy of, and never assumes
a fetch line where none is given. [asset_transfers.py](../../tools/mapmaking/asset_transfers.py) (`run_fetch`,
`fetch_line`, `recover_fetch`, `needs_rows`), [project_needs.py](../../tools/mapmaking/project_needs.py)
(`judge_asset`).

- **Checked:** the `mapmaking` suite `-k test_offer_fidelity` (new: a material offered, its surface changed in the
  user's library, needs then naming the fetch, the fetch copying it and needs settled; one the workspace lacks fetched,
  a fetch of it cut short recorded by recover, one of the workspace's own of that id never written over). The first
  stopped with `KeyError('fetch')` before the fix, the second named `asset new material`. `-k needs`, `-k fetch`,
  `-k transfers` and `-k skill_texts` passed.
- **For agents:** `mapmaker asset fetch --help` lists `--type`; `mapmaker needs <key> --editor` names the line in its
  row's `next` and the answer's `next`; the skill's
  [materials-from-pictures.md](../../tools/mapmaking/skill/references/materials-from-pictures.md) says when to run it,
  and [the contracts](../../research/editor-contracts.md) (section 27c) give the routes and records.
