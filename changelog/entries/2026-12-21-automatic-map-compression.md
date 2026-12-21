### Apply lossless compression automatically to Quick and full maps

The [builder](../../tools/editor/build.py) and [project runner](../../tools/viewer/builds.py)
use compact lossless compression on new Quick maps as well as full and queued builds. Quick
keeps 512 px paint and full builds keep their 256 px default. The runner passes both choices
explicitly for each job, preserving private previews and existing queue entries. Old explicit
compression arguments still work for replay and diagnostics. Removed leftover compression
control bindings from [Build and play](../../tools/viewer/web/build_play.js).

The [guide](../../tools/release/guide/guide.html) and [API contract](../../research/editor-contracts.md)
describe the defaults. Agents can verify `packageOptions` through the project status or
`mapmaker check size <key> --json`. The [end-to-end check](../../tools/mapmaking/tests/test_placed_models.py)
built a Quick map, verified compact compression and matched both reports to the published files.
Checked the editor, viewer, queue, Node and guide tests. A browser check on a copied project
confirmed the paint choice, matching baked size and a labelled fallback for older compression.
No existing map was republished.
