### Release discarded copies’ bone textures

The mixed Bar batch from [EXP-164](../../research/experiments/EXP-164-editor-performance.md)
expanded 250 IDs into 269 copies. All 28 extra textures per batch belonged to privately cloned
skeletons. [Scene removal and look replacement](../../tools/viewer/web/scene_pieces.js) now dispose
those textures while leaving the skeleton's pose, shared assets and history intact.

[The probe](../../tools/viewer/perf_probe.py) with `--check-skins` confirmed that redo recreated the
28 textures, then five batches returned to 544 renderer textures instead of climbing to 684.
Browser skins, copy-drag, destruction and look-undo passed. The change is confined to discarded
drawings. Installed picture commands and authored data stay unchanged.
