### The small blast is counted from the model's sides, and the effects not offered are made as the game's props

Stage B1b read the install offline for what EXP-198 left (findings F-729 to F-736 in the
[register](../../research/findings-register.md)) and built what the reading explains.

- **The small blast's reach** ([break_presets.py](../../tools/bake/break_presets.py) `placed_blasts`, `reach`,
  `beyond`, `words`): the game sizes each blast to its prop, about half a tile to a tile past its sides (203 blasting
  props of 12 maps, F-729), so the small blast's 96 belongs to a one-tile generator. It is now one blast at the middle
  of the whole model's collision box at the placement's scale, at its foot, of radius 48 plus the box's larger half
  (`edge` 48); the compiler ([model_breaking.py](../../tools/editor/model_breaking.py)) puts that box in the Build's
  request (`footprint`, [model_breaks.py](../../tools/bake/model_breaks.py) `footprint`). The car's and the large
  blasts keep their places. It stays not offered.
- **Every blast's warning says its true reach**: the compile's and `mapmaker asset check`'s `model-blast` give how far
  it reaches past the model's sides (`beyond`, [asset_break_commands.py](../../tools/mapmaking/asset_break_commands.py)),
  and `mapmaker check`'s `model-blast-near` takes the small one from the model's middle
  ([model_break_checks.py](../../tools/mapmaking/model_break_checks.py)); the preset's words say it reaches half a
  tile past the model's farthest side.
- **The effects not offered are made as their reference props'**: splinters, glass and sparks write Size_Z as the
  model's whole height, as the game's sets give their props' (963 debris actions, F-732), and an effect's action names
  the impact definition its reference prop's names (splinters `Med`, the sparks' machine debris `Med_NoFloor`: an
  explosion then adds burning sparks and small fires, F-733). A test holds each preset's to URB_Bar's props. Dust and
  metal stay as EXP-198 played them, with that make-up under `rebuilt`, which a trial builds with `XMW_TRY_BREAKS`
  `rebuilt/<name>`; the compiler says `rebuilt` in the request, so the Build makes the same.
- **The impact definitions are brought where a map lacks them**: the blank base new maps are made on holds none, and
  TempleShip lacks one; [transplant.py](../../tools/bake/transplant.py)'s `BREAK_ASSET_CLASSES` takes them as it takes
  effects and sounds, from URB_Bar (`DONORS`, their cost in `BRING_BYTES` and `BRING_DISK`).
- **What the reading explains and leaves for the game run** (F-730, F-731, F-734): the sparks and the dust's few puffs
  are born after the blast's frame and gone in about a second, so EXP-198's pictures (that frame and one 5.5 s later)
  could not show them; the wood's and the glass' waves mostly end before the 2.7 s at which EXP-198 listened. Nothing
  was missing from the map.
- **KB-136 is the game's own** (F-735): a load replays every destructible's started actions, the game's cars' fire
  and blast too, so a model that burned and blew relights as a car does. [KNOWN-BUGS.md](../../KNOWN-BUGS.md) says so;
  it stays. **KB-137** is new: right after a save in the asset view, the Bake preview's look can be refused once
  (409) with the record from before the save; the browser run `breaking` fails on it now that an effect is offered.
- The documents: contracts 24a, 26.7 and 27h ([editor-contracts.md](../../research/editor-contracts.md)), the skill's
  [models page](../../tools/mapmaking/skill/references/models.md).

For agents: `mapmaker asset check <id>` gives a blast's `reach` and `beyond` on the model at its own size, the compile's
`model-blast` the same at each placement's scale, and `mapmaker check project <key>` the small blast's reach from the
model's middle (`model-blast-near`). The Build's record (`generatedWalls[].breaks.presets`) says `rebuilt` and
`footprint`; `model_breaks.describe` reads an effect's `WeaponImpactDefinitions` back by name.

Checked with the bake suite's `test_model_breaks` (the small blast on a generator's, EXP-198's and an off-pivot
footprint, a sedan's 86 to 88 past its body, the make-ups and their impact definitions against URB_Bar's props, a
build on URB_Bar with splinters and a rebuilt metal read back, an impact definition brought into the blank base) and
`test_transplant`, the editor suite's `test_compiler_model_breaks`, the mapmaking suite's `test_breaking_models` and
the viewer suite's `test_asset_breaks`. The browser run `breaking` fails on KB-137 (twice; not a change of this
stage's code, which never touches the page). Not seen in the game: the trial EXP-201 plays it.
