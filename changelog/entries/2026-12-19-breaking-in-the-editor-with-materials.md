### Models that break, in the editor, brought up to date with materials from pictures

The editor's side of models that break (stage B2) was brought up to date with the asset library's work since it
started: the Game look's normal fix, materials made from the user's pictures (a new kind of asset, a wreck's slots
bound to one) and the light inside a made wall's break. Both sides' behaviour is kept.

- The server's routes for assets ([viewer.py](../../tools/viewer/viewer.py)) answer both the Breaking section's
  (`/assets/models/<id>/breaks.json`, `/assets/presets.json`) and a material's (`/assets/materials.json` and its
  record and sample), the breaking ones asked first, as each claims only its own addresses.
- The compiler's tests of breaking models ([test_compiler_model_breaks.py](../../tools/editor/tests/test_compiler_model_breaks.py))
  hold both new tests: a model that casts no baked shadow, and a breaking model and its wreck bound to a material.
- The contracts' section on the editor's side of models that break is now 27h
  ([editor-contracts.md](../../research/editor-contracts.md)), 27g being materials made from pictures; its references
  in the [architecture](../../ARCHITECTURE.md) table, the page modules' notes and the stage's ledger entry follow.

Checked: the editor suite's `test_compiler_model_breaks` (both tests), and the suites and browser runs listed with the
change that follows it on this branch (the Breaking section listing only the presets this editor offers).

Agent use: no command or route changes; the contracts' section number is the only thing an agent reading them finds
moved.
