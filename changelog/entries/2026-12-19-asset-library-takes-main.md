### The asset library branch takes main's nine commits

Main's work since the branch was cut (Tactical Preview's cover shields and diagonal sight, sprite axis locks and
skeletal origins, whole trees and scorch masks in the view, the ramp and roof sight checks and their notes) is merged
into the asset library branch. Where both had raised the same number, it is raised past both:

- [export.py](../../tools/viewer/export.py): `EXPORT_VERSION` 66 (64 the material programs' own normal, 65 the sprite
  axis locks, 66 whole trees and translucent mesh programs).
- [library_assets.py](../../tools/viewer/library_assets.py): `PIECE_VERSION` 17, and
  [piece_fingerprints.json](../../tools/viewer/tests/piece_fingerprints.json) written again.
- [build_light.py](../../tools/viewer/build_light.py): the light export's `FORMAT` 3 (2 a placed model's parts, 3 whole
  trees' light). An export of any older format is made again, as main has it; the branch's test of a format-1 export
  served as it was is changed to say so ([test_build_light.py](../../tools/viewer/tests/test_build_light.py)).
- [scene_pieces.js](../../tools/viewer/web/scene_pieces.js) keeps main's tree and skeletal helpers and the branch's
  models and zones.

Two known-bug ids were taken on both sides. Main keeps KB-105 and KB-106; the branch's own are renumbered in
[KNOWN-BUGS.md](../../KNOWN-BUGS.md), the findings register and two ledger entries: the editor drawing a placed model
as its hint piece (fixed long since) is KB-143, and a build queue saved by an older editor stopping at its first
build is KB-124.

- **Checked:** the full suites and every browser run on the merged tree.
- **For agents:** nothing new; caches are made again once by the raised versions.
