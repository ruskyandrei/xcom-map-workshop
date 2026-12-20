### The checks' advice names the call that made the piece, and is held to the generator's interface

Fixes F-982. For a placed model that collides with nothing and stands on an upper floor not asked to hide, `mapmaker
check build` warned `flat-not-listed` and advised "in a generator: extra={'hidesWithFloor': True}". `d.model` and
`p.model` take `hides=True` and no `extra=`, so a generator that followed the advice as written stopped on an
unexpected argument.

Now the advice names the call that made the piece
([build_checks.py](../../tools/mapmaking/build_checks.py) `hide_advice`). A model gets `d.model(..., hides=True)`,
or `p.model(..., hides=True)` in a prefab. A copy gets `d.piece(..., extra={'hidesWithFloor': True})`, the same extra
on `d.like` or `d.at_tile`, or `p.copy(..., hides=True)`. A made shape gets `p.shell(..., hides=True)`, since a map's
`d.shell` takes neither. The rest get the record's field, and a piece of the map's own gets an override, as before.

The one other advice that named an argument for a model was `check cover`'s `side-no-cover`: "flags={'cover':
False} on d.piece, d.like or d.at_tile", said of a model too. It now names `d.model(..., flags={'cover': False})`
for a model ([cover_checks.py](../../tools/mapmaking/cover_checks.py) `no_cover_call`). The compiler's warnings name
no generator call.

So that advice cannot part from the interface again, every generator call the map maker's own modules name in their
words is held to it, as the skill's code samples are
([test_skill_texts.py](../../tools/mapmaking/tests/test_skill_texts.py) `AdviceTexts`). The holding covers a
check's advice, a docstring, a next step: each call's keywords must be ones the call takes. This finding's `extra=`,
written as a call to `d.model`, failed it. The old advice named no call, so the holding could not have caught it.

Beside it, the compile now warns `building-floor` of a model that collides with nothing and stands in a floor of a
building the project itself adds. It warned only for one in a building of the map, while the Build lists colliding
pieces in both alike ([compiler.py](../../tools/editor/compiler.py) `model_floors`,
[floor_edits.py](../../tools/editor/floor_edits.py) `own_floor_at`).

Checked: [test_build_checks.py](../../tools/mapmaking/tests/test_build_checks.py) `FloorLists`, its mark taken off,
covers a model, a copy, a made shape and a piece of the map's.
[test_cover_checks.py](../../tools/mapmaking/tests/test_cover_checks.py)
`test_the_advice_names_the_call_that_made_the_piece` and
[test_compiler_model.py](../../tools/editor/tests/test_compiler_model.py)
`InTheCutaway.test_one_in_a_building_the_project_adds_is_warned_of_too` cover the rest. Each failed before the fix;
`AdviceTexts` passes on the code before it too (no advice there named a call).

Agent use: the same commands, `mapmaker check build <key>` and `mapmaker check cover <key>`, now give advice an agent
can paste into its generator. `mapmaker compile <key>` (or `generate`) warns of an unlisted flat model in the
project's own building before any build. The shipped skill's models page already says `hides=True`.
