### The Build can write a placed model that breaks, leaving nothing or a wreck, with effects, sounds and a blast

The second part of stage B0 of the asset library plan (models that break): the writer, as the smallest extension of
the model's. Nothing asks for it yet: the compiler, the asset's record and the page come in stage B1, after the game
run EXP-194 judges what this writes.

- **The writer.** [model_breaks.py](../../tools/bake/model_breaks.py): a model whose request's `build` carries `breaks`
  is made as the game's own props are (findings F-610 to F-615): its copy retyped to `XComDestructibleActor` with no
  archetype, keeping what its old archetypes gave it; a toughness of its own with its hit points, or invincible;
  `bDestroysSurroundingArea` off; on being destroyed a `Hide`, or a `SwapStaticMesh` to a wreck (a second model of the
  library, made as any model's at the placement's signed scale, with its own collision and materials after the
  model's), then any effects (a particle system, with a parameter set sized to the model for the game's debris
  templates), sounds and blasts (`RadialDamage`); and on being damaged a car's fire, its sound and a damage over time
  that blows it up a turn later. The wreck's destroyed record has no lightmap (the state the game ships on 310 of its
  props) or, asked, one texel of the nearest lit piece and its shadow map. Presets of the game's own effects and
  blasts (`EFFECTS`: dust, metal, splinters, glass, sparks, fire; `BLASTS`: small, car, large) expand to events.
- **The hooks**, small and additive: [frac_walls.py](../../tools/bake/frac_walls.py) `add_walls` makes the wreck's mesh
  with the models', its materials with theirs, and calls the writer after a breaking model's component; its record
  carries `breaks`. [model_writer.py](../../tools/bake/model_writer.py) `check` takes the optional `breaks`.
  [transplant.py](../../tools/bake/transplant.py) `stage_edit` brings the effects and sounds a map lacks (the native
  edit's `breakAssets`), and [build.py](../../tools/editor/build.py) stages for them.
- **Several cuts** of one model break as one through the Build's break groups (AffectedChildren both ways).
- **The contract**: [editor-contracts.md](../../research/editor-contracts.md) section 26.6.
- **Checked** with [test_model_breaks.py](../../tools/bake/tests/test_model_breaks.py) on the install's URB_Bar: each
  case read back with a fresh reader (the class, no archetype, the toughness, the events, actions and their
  properties, the wreck's mesh, slots, collision and materials, the destroyed record, the group's links); a sound
  brought from another map and played; a missing one refused by name; a model without `breaks` built with a stand-in
  module that refuses every use, its map the same bytes. A plain build of two models made the same bytes before and
  after the change (its SHA-256 compared).
- **Known gaps:** nothing is in the game yet (EXP-194). The wreck is not baked where it stands; the record names it
  with no lightmap. A wreck must be one mesh. The copy keeps its `XComLevelActor_<n>` name.
- **Agent use:** nothing an agent uses changed: no command, page or compiler path asks for a breaking model before
  stage B1, which brings the `mapmaker` and skill texts with it.
