### A bundle's import judges models and looks by their materials' pictures and relies on nothing it may change

Two defects of a bundle's import ([asset_exchange.py](../../tools/viewer/asset_exchange.py) `plan`):

- **KB-164.** A model whose slots named a material from pictures, or a saved look naming one, was judged by the
  reference's text. A library whose `sand` revision 1 held other pictures judged the incoming model or look `same` (or
  reused one of its own), so after Keep both the incoming `sand-2` was left unreferenced and the design came in drawn
  with the receiving library's pictures. Now every model, the library's and the bundle's alike, is judged with each
  slot's material read as that material's content (the bundle's where it carries it, else the library's) and its
  wreck's reference as the wreck's own judged content; a look is judged with the materials it names read the same way
  (`_model_judged`, `_look_judged`). Such a model or look is a conflict (or added, where its id is free), and Keep
  both or Replace points its slots, its wreck and the look's zones at what came in.
- **KB-165.** The plan took a reuse target from the library as it was, so a bundle bringing `first` and `second`, whose
  `first` matched the library's `second`, reused `second` for `first` and then let Replace overwrite `second`: both
  placements showed the incoming second model. An import now never relies (`same` or `reuse`) on a library asset it
  may change (`_risky`): one whose id comes in with other content, one naming a material from pictures that may be
  replaced so, and one leaving such a model as its wreck. The incoming asset is then added under its own id (a
  duplicate of content is harmless) or is a conflict of its own.

The library's models and looks are judged once per plan, from one read of its materials.
[editor-contracts.md](../../research/editor-contracts.md) section 27e says how content is judged and what an import
relies on.

Checked with the new [test_bundle_dependencies.py](../../tools/viewer/tests/test_bundle_dependencies.py), which failed
before the change for each outcome the review saw (a model `same` and a look `same` over other pictures, a model reused
over other pictures, a wreck `same` over other pictures, a reuse target replaced, a `same` model whose material was
replaced): six cases, each judged by the content digest of the material that the incoming design ends up drawn with.
The viewer suite's exchange, look bundle, pair, break and two-library tests pass unchanged.

Agent use: `mapmaker asset import <bundle.zip> --preview` reads the same plan (`data.plan`), so an agent sees these
models and looks as conflicts, and `--keep-both` or `--replace` writes them as the editor does. No command or help
changed.
