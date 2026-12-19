### mapmaker gives a model collision boxes of its own from a solids file, and shows them back

The asset library's stage C1, item 4. `mapmaker asset set <id> --solids <file.json>` and `mapmaker asset import <file>
--solids <file.json>` give a model boxes of its own (collision mode `own`): a JSON list of `{"box": [min X, max X, min Y,
max Y, min Z, max Z]}` in game units from the model's pivot at size 1, with `"turn"` in degrees for a box turned about
the up axis, or an object holding `solids`, or a kit's file keyed by its models' names, read by the model's name, id
or file's name (any case, spaces and dashes passed over) or by `--solids-for <name>`. The record keeps each box in the
model's own frame, so the boxes stay on the mesh when its size or pivot changes. `mapmaker asset show` gives them back
as the file gave them (`data.solids`, and a note), with the collision and the tile forecast as for every mode; `asset
set`, `asset import` and `asset check` warn of a space the boxes fill that the drawing leaves open
(`collision-own-closed`). A mode change keeps the boxes (`--collision hulls`, then `--collision own` takes them back),
as the asset view keeps them; `--collision own` on a model with none, an empty file, a malformed box, a turn past 360
degrees, an unknown key and `--cell` without `--collision boxes` are refused with nothing written. The import's
`--collision`, `--cell` and `--solids` are set after the import as `asset set` sets them, the model's second revision.

- [asset_solids.py](../../tools/mapmaking/asset_solids.py) (new); its calls and the help of `asset set`, `asset
  import`, `asset show` and `asset check` in [asset_commands.py](../../tools/mapmaking/asset_commands.py), whose
  collision words now name the own boxes and keep them across a mode change.
- The shipped skill's [models.md](../../tools/mapmaking/skill/references/models.md) (its collision modes and the
  commands); the [architecture](../../ARCHITECTURE.md) row.

Checked by [test_asset_solids.py](../../tools/mapmaking/tests/test_asset_solids.py) (a list file through `asset set`, its
record and `asset show`'s round trip, the boxes staying on the mesh after a pivot change, a kit's file through the
import by the model's name and through `asset set` by `--solids-for`, a wide box warned of, a mode change keeping the
boxes, each refusal with nothing written, the help), the `mapmaking` suite's asset tests and
[test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py).

For agents: found from `mapmaker asset set --help`, `mapmaker asset import --help` and the skill's models page.
