### `mapmaker asset` says each slot's kind and base, and sets a slot's backs and base

An agent sees what each of a model's slots is built as and can ask for what a user of the asset view will get later:
`mapmaker asset show` and `check` give each slot's kind as its file reads it (opaque, a cut-out with its cutoff,
see-through) and as it is built, its base and how it is written (the control copied, or from names and values), a
double-sided slot's backs and the bases that serve it; `check` (and `set`) warn of a cut-out, glass, base or backs built
otherwise than asked for want of a played base, naming the base. `mapmaker asset set <id> --backs <slot>=on|off` and
`--base <slot>=<base>` (or `default`) write a new revision; `--reset-slot` takes both away with the glow.

- [`asset_commands.py`](../../tools/mapmaking/asset_commands.py): `report_slots` (a `slot` note a slot, its notes,
  the warnings with `warn`), `changed_record`'s `--backs` and `--base`, the commands' help.
- [`references/models.md`](../../tools/mapmaking/skill/references/models.md): the slot rows' fields, the bases, the
  options and what is not yet drawn in the game.

Checked: [`test_asset_commands.py`](../../tools/mapmaking/tests/test_asset_commands.py)'s new test (show's rows and
words for the generated model of five slots, check's warnings naming `PROP_DifOpc_Nrm` and `PROP_Glass`, set's backs
and base written and taken back, bad values refused); `run_tests.py mapmaking -k asset_commands -k skill_texts`.

How an agent finds it: `mapmaker asset show <id> --json` (`data.materials`), `mapmaker asset set --help`, the shipped
skill's model reference. A user gets the same in the asset view at a later stage.

Known gaps: the asset view has no control for backs or a base yet (a later stage, after a design choice).
