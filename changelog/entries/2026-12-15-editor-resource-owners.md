### Document rendering ownership and test concurrent texture retries

[Architecture](../../ARCHITECTURE.md) records the owners of guides, shared geometry, wrappers,
samplers, previews, targets and undoable roots. Clarified the lifetime of paint and uniforms in
[scene pieces](../../tools/viewer/web/scene_pieces.js) and the history boundary in
[the gizmo](../../tools/viewer/web/gizmo.js). [Two failed texture borrowers](../../tools/viewer/tests/texture_file_test.mjs)
now have to release their claims before a successful retry.

Node and repo passed. The Bar copy, skin, Game pass and pick probes passed. Counts plateaued across
discarded batches. No disposal rules or installed agent operations changed.
