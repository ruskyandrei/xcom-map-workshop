### The presets of a model that breaks moved into a module of their own

The effect and blast presets a breaking model plays (the game's effects, sounds and parameter sets, the blasts by size
and the car's fire) and their expansion into events moved out of the Build's writer of breaking models into
[break_presets.py](../../tools/bake/break_presets.py), unchanged, so the table the next changes grow (what is offered,
where each effect comes from, its version) has one home apart from the writer,
[model_breaks.py](../../tools/bake/model_breaks.py).

- **Checked:** `moved_code.py` finds `_effect`, `expand` and `assets_of` the same; the bake suite's
  `test_model_breaks` passes (11 tests), its references to the presets named through the new module.
- **Agent use:** none: a move, with no behaviour or interface changed.
