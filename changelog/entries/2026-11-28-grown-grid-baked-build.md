### A baked Build of a project that only grows the map's grid is made (KB-2 fixed)

A project whose only change is a larger grid (Map grid), built with Bake the lighting on, no longer stops with
`relight.py: error: --receivers-near needs an edit` (KB-2, T-37). Its light stage took the relight's road with no edit
for it. A grown grid changes no baked light: the Build now makes the grown map the variant with the map's own
lightmaps, as its quick build does, and the light stage says baked, lighting unchanged, with no texture cache. The
same holds for a grid grown together with a mission's objects moved in their stream, which reached the copy tool's
relight with no edit the same way.

- **A guard for the roads left**: two other edits could start the relight with nothing it models, a clear of the
  lights that takes no baked light and a landing moved with no piece that has a mesh (DEMO_SonOfFacemelt's landing,
  which has no drop zone frame and no grounded Skyranger, stopped this way when moved). The copy tool now starts no
  relight for a command with no edit (`relight.edit_given`) and writes the edited map as the variant with its own
  lighting and the relight's record saying so (`relight.nothing_to_relight`).
- Where: [build.py](../../tools/editor/build.py) (`Build.light`'s first route, its comment and the module's light
  stage), [native_copy.py](../../tools/bake/native_copy.py) (`build`), [relight.py](../../tools/bake/relight.py);
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md) (KB-2 taken out) and
  [findings-register.md](../../research/findings-register.md) (T-37 fixed, with the two other roads).
- Checked: [test_build.py](../../tools/editor/tests/test_build.py): a grown grid alone runs neither the relight nor
  the copy tool and its light stage and manifest say baked, lighting unchanged, no cache (both failed before); the
  same with a mission's object moved, where the copy tool runs without baking; a quick Build of it is a quick
  Build's. [test_native_copy.py](../../tools/bake/tests/test_native_copy.py): a baked copy of DEMO_SonOfFacemelt with
  its landing moved starts no relight and writes the variant and both records with the lighting unchanged; which
  arguments give the relight an edit. A confirming run first: the same build without the guard started the relight,
  which refused.
- Known gaps: the clear of the lights that takes no baked light is read from the code, not run; the guard covers it
  the same way.
