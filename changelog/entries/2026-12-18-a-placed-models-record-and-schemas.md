### A placed model's record, and project schema 23 and prefab schema 11

The asset library's stage L1b starts with the record a model of the user's assets is placed with: a made piece of kind
`model`, `generated: {kind: "model", version: 1, model: {asset, revision}, scale?}`, beside the usual pose and flags.

- **One check on every side.** [asset_refs.py](../../tools/viewer/asset_refs.py) `model_problem` and its page twin
  [asset_refs.js](../../tools/viewer/web/asset_refs.js) `modelProblem` say what such a request may hold: its version
  (1), its asset by id and revision, and a placement's scale of three signed factors, each 0.01 to 100 in size. Any
  other field (a cut, a file, a digest, a package index, a size of a copy's kind, blasts) is refused, so a client can
  never hand the Build a resolved path or the compiler's cut. Both are held to one case file,
  [model_record_cases.json](../../tools/viewer/tests/model_record_cases.json), which the compiler's, the prefabs' and
  the Build's checks read too as they come in this stage.
- **The schemas.** Projects are schema 23 and prefabs schema 11 ([projects.py](../../tools/viewer/projects.py),
  [project.js](../../tools/viewer/web/project.js), [compiler.py](../../tools/editor/compiler.py),
  [prefabs.py](../../tools/viewer/prefabs.py), [prefabs.js](../../tools/viewer/web/prefabs.js)). Every older version
  is read as before and nothing is rewritten on open; a fresh save writes the new numbers.
  [map_identity.py](../../tools/viewer/map_identity.py) took only 21 and 22 for a map's identity and now takes 21 and
  later, so a schema 23 project with an identity or a New map recipe still builds.
- **What a model refuses.** The page's `validAdded` and the prefabs' `check_made` refuse a model's request the check
  refuses (the page carries such a record unchanged, as any malformed one). Per-piece `durability` on a model is
  refused with its reason: a model has no hit points, it is a plain piece that does not break (plan 6.6).
- **Contracts.** [research/editor-contracts.md](../../research/editor-contracts.md) section 4's current schema and a
  new section 26 for the record.

Checked: `run_tests.py viewer -k test_asset_refs -k test_projects -k test_prefabs -k test_map_identity -k
test_twin_constants`, `editor -k test_compiler_effects`, the `node` suite (the shared cases in
`shared_cases_test.mjs`).

Agent use: none yet. The compiler and the Build take the kind later in this stage, and `mapmaker`'s `Doc.model` comes
with the next one; an agent can already hold a request to the same rule through `asset_refs.model_problem`.
