### The break presets EXP-198 played are offered: fire, metal, dust shown as Rubble, and the large blast

A model that breaks can now play the presets the second game run of models that break showed, and its wreck's light
is none wherever a default is taken.

- **Offered.** [break_presets.py](../../tools/bake/break_presets.py)'s `OFFERED` gives the effects `fire` (the car's
  fire on the wreck over turns and a load, F-725), `metal` and `dust` (a few chunks in the blast's frame, and their
  sounds, F-724) and the `large` blast (F-726) as played, beside the car's blast (EXP-194). The small blast, sparks,
  splinters and glass stay not offered: a record naming one is kept and built without it, said
  (`break-preset-waits`). The table's `VERSION` is 3, so a build compiled under the old table is stale.
- **Dust is shown as Rubble.** EXP-198 saw chunks and no dust cloud, so the preset is shown by the label Rubble, with
  words that say chunks of rubble and the sound of falling stone; the stored name stays `dust`, which records name.
  `break_presets.label`, `name_of` and `listing` give the label, a preset by its name or label, and the table as rows.
  [asset_breaks.py](../../tools/viewer/asset_breaks.py)'s `describe` says each effect by its label.
- **A wreck's light is none by default.** `model_breaks.WRECK_LIGHT` 'none' is what a request that names no light is
  built with ([model_breaks.py](../../tools/bake/model_breaks.py)); by day one texel of light read as none (F-723),
  and the map maker's help for `--breaks wreck=<id>` says a wreck is built with no baked light of its own.
- **For agents.** `mapmaker asset set --help` lists the offered presets first, each by its name with its label where
  it differs (`dust (Rubble), metal, fire; not offered yet: splinters, glass, sparks`; `car, large; not offered yet:
  small`); `--effect` and `--blast` take a label too (`--effect rubble` keeps `dust`). `mapmaker asset show <id>`
  gives `data.breakPresets` (each preset's name, label, whether it is offered, its words) and says the record's
  presets in their labels' words; `mapmaker asset check <id>` and the compile say `break-preset-waits` only for one
  not offered. An agent verifies a build with `mapmaker check project <key>` (`model-blast-near` for the large blast
  near the squad's start) and the compile's `generated-model` note ("plays fire effect"). The skill's
  [models page](../../tools/mapmaking/skill/references/models.md) says the same.
- **The page.** Stage B2's Breaking section lists exactly what `OFFERED` offers through its preset rows; those rows
  should take `break_presets.label` for the label (today they capitalise the name, which would show Dust).

Checked with the bake suite's `test_model_breaks` (what is offered, labels, a request with no light built as none),
the editor suite's `test_compiler_model_breaks` (the four played presets built with their assets in `breakAssets`, the
others left out with a note), the viewer suite's `test_asset_breaks` (the words by label) and the mapmaking suite's
`test_breaking_models` (`--effect Rubble` stores `dust`, `data.breakPresets`, the help's lists) and
`test_skill_texts`.
