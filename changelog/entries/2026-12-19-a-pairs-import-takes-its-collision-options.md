### A pair's import takes its collision options

Two stages met in `mapmaker asset import`: a file holding a wreck beside its model is imported as a pair, and an
import takes `--collision`, `--cell` and `--solids`. The pair's path returned before the options were read, so they
were dropped without a word. They are now set on the whole model, as for a single model (its second revision), and a
note says the wreck keeps its own collision and how to change it
([asset_commands.py](../../tools/mapmaking/asset_commands.py)).

- **Checked:** `python -B tools/run_tests.py mapmaking -k breaking_models`
  ([test_breaking_models.py](../../tools/mapmaking/tests/test_breaking_models.py), a pair imported with
  `--collision none`).
- **For agents:** the result's `pair-collision` note and its revision 2 say what was set; `mapmaker asset show <id>`
  shows each half's collision.
