### A model's backs are judged on the detail level it builds

Fixes KB-173. The model writer ([model_writer.py](../../tools/bake/model_writer.py) `Models.mesh`) refused a model
whose slots asked for backs when its geometry had none, as a sign that the compile and the geometry had read two
tables of bases ("compile it again"). It compared whether any slot asked with whether any back was made, so a slot that
asked for backs and is drawn only by another detail level (the compiler plans every slot of the record; the level
built draws none of that slot's triangles, so there is nothing to turn round) failed every Build, and compiling again
changed nothing. It now compares slot by slot (`backs_of`): the slots planned with backs that the geometry draws, the
slots whose backs it has, each slot's triangles taken as `asset_model.with_backs` takes them. A disagreement on a slot
the level draws is still refused. Nothing written changes: a model that built before builds the same bytes.

Checked by tests that failed before: [test_model_review_cases.py](../../tools/bake/tests/test_model_review_cases.py)
`BacksOnTheLevelBuilt` (a crate at two levels, Wood for level 0 and Sheet for level 1, backs on Sheet, level 0 built:
its mesh is made; backs on Wood: made with its twelve backs, and a plan that drops them still refused) and
[test_compiler_model_review.py](../../tools/editor/tests/test_compiler_model_review.py) (the same model compiled, its
request planning backs on Sheet alone, then built offline by `shared_fixtures.built_offline`). The bake selection of
the model tests (the install's URB_Bar builds among them) and the editor's compiler model tests pass.

**Agent use.** No command changes: an agent builds such a model with `mapmaker build` (and the editor's Build) as any,
and the levels and the backs asked for stay what `mapmaker asset show` reports (`data.detail`, `data.materials`).
