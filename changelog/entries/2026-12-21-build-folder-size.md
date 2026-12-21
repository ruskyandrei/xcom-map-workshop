### Show the complete build folder and the files installed in the game

The [Build panel](../../tools/viewer/web/build_play.js) and [queue](../../tools/viewer/web/build_queue.js)
report measured folder and install sizes. The [size readout](../../tools/viewer/web/weight_box.js)
shows the last result for matching settings before building, labels a fallback, and separates the
main map, other packages and build records after publication. Hover for exact bytes. A first
build still needs to finish before its total is known. Per-asset forecasts remain separate.

[Measurement](../../tools/viewer/build_sizes.py) reads the [installer's file list](../../tools/viewer/installs.py)
plus the manifest and README. Work folders and ZIPs are separate. [Build](../../tools/editor/build.py)
retains one earlier measurement per combination of lighting, compression and paint settings.
See the [contract](../../research/editor-contracts.md) and [guide](../../tools/release/guide/guide.html).
Agents can follow the [checklist](../../tools/mapmaking/skill/references/checklist.md) and compare
[mapmaker build](../../tools/mapmaking/map_runs.py) with [mapmaker check size](../../tools/mapmaking/weight_checks.py)
in JSON using `folderBytes` and `packageBytes`. The forecast reports prior measurements under `lastBuild`.

Checked with focused editor, viewer, Node, mapmaking and guide tests, including a real build and
size check in an isolated workspace. In the browser a copied painted project retained its baked
measurement across a Quick build. Both totals matched the files. The new baked defaults reproduced
the previously game-tested package digests, with 55,138,763 bytes in the folder and 53,162,603
to install. No game launch was needed for the readout.
