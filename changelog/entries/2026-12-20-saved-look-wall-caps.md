### Keep each wall's joined cap when applying a saved look

A [saved look](../../tools/viewer/saved_looks.py) could give another wall its cap or remove a cap already
there. A wall now keeps its own cap dimensions while the look can change the trim material on it.
Older looks that contain cap dimensions still open. The editor ignores those dimensions when applying
the look and [matching walls in the asset library](../../tools/viewer/web/look_words.js).
The [record format](../../research/editor-contracts.md) is unchanged.

The Save as look window and [mapmaker](../../tools/mapmaking/look_commands.py) list cap dimensions among
the fields left to each wall. Run `mapmaker asset show <id> --type look` and see the
[saved looks reference](../../tools/mapmaking/skill/references/saved-looks.md) for `apply-look` and
generator examples.

Regressions reproduced the issue in the [shared rule](../../tools/viewer/tests/test_saved_looks.py),
[generator](../../tools/mapmaking/tests/test_look_commands.py) and
[page comparison](../../tools/viewer/tests/look_words_test.mjs). All three passed after the fix,
along with the change list, bundle and skill text tests. The
[browser check](../../tools/viewer/tests/browser_saved_looks.py) now applies a capped wall's finish
to walls with and without their own caps, including a shared undo and redo.
