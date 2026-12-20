### Warn when a model can burn again after loading a save

The [Breaking panel](../../tools/viewer/web/asset_breaks_rules.js) warns about returning fire, looping
sound and replayed blast damage while Burns first is on. The [compiler](../../tools/editor/model_breaking.py)
checks each placement's health and skips indestructible placements. The game retains its own behaviour
([KB-136](../../KNOWN-BUGS.md)). The Car and Large defaults and all saved values stay unchanged.

Use `mapmaker asset show <id>` and `mapmaker asset check <id>` to see the warning.
The [models guide](../../tools/mapmaking/skill/references/models.md) and [command help](../../tools/mapmaking/asset_commands.py)
explain `--burns-first off`. The [command test](../../tools/mapmaking/tests/test_breaking_models.py)
covers both defaults and explicit choices. The compiler, viewer, bake, skill text and Node checks passed.
The game behaviour was verified in EXP-201. This change only adds diagnostics.
