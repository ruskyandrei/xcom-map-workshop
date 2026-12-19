### A breaking model keeps the flags its copy was given when the Build retypes it

The Build of a model that breaks failed where the compiler gave it a donor whose archetype saves a flag the copy
was given otherwise (F-894): on URB_Bar a donor with the fog pod's archetype, which saves `bCanStepUpOn` off, under
the Floor a breaking model now has (F-776). The flags are written on the copy's clone first; the retype into a
destructible prop then added what the old archetypes saved after them, and the game reads the later one.

- [model_breaks.py](../../tools/bake/model_breaks.py) `make`: an old archetype's property is added only where the
  copy does not save it already.
- F-894 in the [findings register](../../research/findings-register.md).

Checked with the editor suite's `test_compiler_model_breaks` (a breaking model built on that donor: its actor saves
`bPathColliding` and `bCanStepUpOn` on, its Floor on; the Build failed before the fix), the bake suite's breaking and
flags tests, and the `breaking` browser run, whose Build failed before it.

Agent use: none changes: `mapmaker build` and `mapmaker check` report a Build that fails its flags check as before;
it no longer fails here.
