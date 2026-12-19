### mapmaker says a model's light charts too thin to light, and a kept forecast follows the charts' rule

The asset library's stage C1, for agents.

- `mapmaker asset show <id>` notes `light-charts-thin` where the Build keeps a file's own second unwrap in pieces too
  thin to light at its light density (its texture's islands as thin), beside `light-charts-tried` where it passed
  them over; the weight record's mesh counts carry the note's words (`thin`)
  ([asset_commands.py](../../tools/mapmaking/asset_commands.py), [asset_weight.py](../../tools/viewer/asset_weight.py)).
- A kept forecast and weight record is made anew when the light charts' code changes: `model_charts.py` is among the
  writers its key counts. Before, one kept from an earlier rule went on giving its method and charts. Contracts section 27b
  says both.
- The shipped skill's models reference says the rule and what to do: export the second unwrap in larger pieces, or
  raise the density ([models.md](../../tools/mapmaking/skill/references/models.md)).

Checked by [test_asset_light_charts.py](../../tools/mapmaking/tests/test_asset_light_charts.py) (a model made in the
test, imported and shown through mapmaker: its own unwrap passed over and why, served at density 4; kept and said
where its texture is in the same pieces), the skill texts test, the mapmaking asset tests and the viewer's weight tests.
