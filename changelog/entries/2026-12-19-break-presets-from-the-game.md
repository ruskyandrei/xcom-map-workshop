### The break presets are the game's own sets, the fire is the car's and lasts, and each waits for its game run

A model that breaks now plays its presets as the game's props play theirs, and the Build takes them by name:

- **The game's whole parameter sets.** Each effect preset writes its reference prop's parameter set row for row
  (dust: URB_Bar's parking block, metal: its kitchen counter, splinters: its wooden diner table, glass: its long double
  window, sparks: its shop television's two sets), each colour with the vector beside it, every brightness and size,
  and the sparks' frequency; the proof wrote a third of them (F-714), a likely reason EXP-194 saw none of the debris it
  heard. [break_presets.py](../../tools/bake/break_presets.py) holds them.
- **The fire is the car's own and lasts** (KB-121, taken out of [KNOWN-BUGS.md](../../KNOWN-BUGS.md) by this change):
  `P_Fire_DamagedVehicle` and its crackle on the destroyed event, the actor saving `TimeBeforeDeath` -1, as the game's
  six props with lasting sparks save it (F-713), so it never goes on to the state in which a load plays its loop again
  and nothing stops it (F-712).
- **A gone model's baked shadow is the game's own** (KB-120, taken out): 21,935 of the 22,175 props the game hides on a
  break are shadow casters of the bake and leave their shadow too (F-710), so a breaking model casts as they do.
- **What is offered waits for its run.** `OFFERED`, the one table the game runs fill in (as `material_bases.OFFERED`
  is for bases): the car's blast is played (EXP-194); the small and large blasts and every effect are built and wait
  for EXP-198. A trial builds them with `XMW_TRY_BREAKS` (`effect/*`, `blast/small`, `light/even`).
- **The Build's request names presets.** [model_breaks.py](../../tools/bake/model_breaks.py) takes version 2:
  `{health, invincible?, wreck?: {asset, digest, offset?, slots?}, light?, presets, effect?, blast?, burnsFirst?}`, the
  events expanded from the table at the Build, `presets` its `VERSION` (a request of another table is refused: compile
  again). Hit points run to 2^31 - 1, as a piece's durability does.
- **A wreck's offset.** [model_wrecks.py](../../tools/bake/model_wrecks.py): a model's own move, turn and size of its
  wreck, pivot on pivot, applied to the wreck's geometry (its collision made again in that frame) before the
  placement's signed scale; a wreck with an offset is a mesh variant of its own.
- **The audit behind it.** [audit_breaking.py](../../tools/upk/audit_breaking.py) gained a light and sound pass:
  shadow casters by what a prop leaves, swap records' light, looping sounds by state, `TimeBeforeDeath`; written up in
  [asset-library-b1-breaking-props-2026-12-19.md](../../research/evidence/asset-library-b1-breaking-props-2026-12-19.md),
  findings F-710 to F-717 in the [register](../../research/findings-register.md). The wreck's light stays unbaked
  (F-711): no record names it, so a later Build bakes it without a change to any asset.

Checked with the bake suite's `test_model_breaks` (15 tests: the request's checks, the presets, the fire's lasting
state, what is offered, each effect held row for row to its reference prop of URB_Bar, a real build on URB_Bar read
back with a turned, halved and moved wreck, a plain model's same bytes, a sound brought from AlienBase01).

Agent use: none yet through `mapmaker`; the record that names presets, and `mapmaker asset set --effect/--blast`,
come with the next changes of this stage. A known gap: every effect waits for EXP-198 before it is offered.
