### A breaking model can cast no baked shadow

A model that breaks leaves its baked shadow on the ground when it goes, as the game's own props do (F-710): plain to see
under a large model that leaves nothing. Its asset now says whether it casts one: `breaks.bakedShadow` `none`, or
absent (`kept`, the default and what every record written before says). With none the Build writes
`bCastStaticShadow` false on every cut's component, as 356 of the game's props save it, and the relight, which already
leaves such a component out (`shadows.is_caster`), neither shadows the ground with it nor relights anything for it;
the model is still lit itself (F-850). Asset schema stays 1, grown in place: a record without the field reads,
digests and builds the same bytes.

- The record's rule and words: [asset_breaks.py](../../tools/viewer/asset_breaks.py) (`BAKED_SHADOWS`,
  `baked_shadow`, `SHADOW_WORDS`; `check` refuses another value; `describe` says none).
- The compiler: [model_breaking.py](../../tools/editor/model_breaking.py) asks `shadow: 'none'` of every cut, says it
  in the placement's note, and the report's row carries `bakedShadow`.
- The Build: [model_breaks.py](../../tools/bake/model_breaks.py) (`SHADOWS`; `check` takes `shadow`; `make` writes
  the flag; its record and `describe` say it). The relight is unchanged: the smallest change there is none.
- The map maker: `mapmaker asset set <id> --baked-shadow kept|none` ([asset_break_commands.py](../../tools/mapmaking/asset_break_commands.py)),
  `asset show`'s `data.bakedShadow` and its line; the skill's [models page](../../tools/mapmaking/skill/references/models.md).
- Contracts sections 24a and 26.7 ([editor-contracts.md](../../research/editor-contracts.md)); the
  [findings register](../../research/findings-register.md) F-850.

Checked: the bake suite's `test_model_breaks` (`BakedShadow`: the crate built baked twice at one place on URB_Bar's
outdoor ground; kept, six pieces round it relit, the ground darker by up to 0.27 of its flat light and shadow map;
none, the crate alone relit and the ground's lightmap and shadow-map texels under it as the map's bake; `BreakingModels`:
its component saving the flag, the others not; the request's check), the editor suite's `test_compiler_model_breaks`
(every cut of a model of four asks it), the viewer suite's `test_asset_breaks` and the map maker's
`test_breaking_models` (set, shown, kept again, refused on a model that stays whole and for another word). Not seen in
the game.

Agent use: `mapmaker asset set <id> --baked-shadow none` (in `mapmaker asset set --help`), read back with
`mapmaker asset show <id>` (`data.bakedShadow`) and the compile's note on each placement; the asset view's Breaking
fold offers the same choice in a following change of this stage.
