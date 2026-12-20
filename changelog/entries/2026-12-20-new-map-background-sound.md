### Choose a background sound on a New map

Fixes KB-156. A New map starts silent. Select a sound in
[Map settings](../../tools/viewer/web/map_settings.js) or run
`mapmaker settings sound <key> Forest --volume 60`. Use `--none` to return to silence.
The [settings command](../../tools/mapmaking/map_settings.py), [New map instructions](../../tools/mapmaking/skill/references/base-map.md),
[sound guidance](../../tools/mapmaking/skill/references/missions.md) and [guide](../../tools/release/guide/guide.html)
describe the choice. Check it with `mapmaker settings show <key>` and in the build manifest.

For a selected cue on a verified starter the [compiler](../../tools/editor/effect_edits.py)
requests a load event and sound action. [Staging](../../tools/bake/transplant.py) copies only that pair
from the Bar package pinned by the starter recipe, into the build's empty main sequence.
The [script reader](../../tools/viewer/background_sound.py) and [sound writer](../../tools/bake/native_sounds.py)
check the connection, cue and volume. The game takes the cue from the action and clears the action's
sound field. On New maps with a custom volume the build therefore scales a private copy of the cue.
Other uses keep the original volume and both cues share the sound nodes and waves.
Existing game maps still need their own sound action.

The [workspace test](../../tools/mapmaking/tests/test_blank_workspace.py) built a New map with Forest at 60%,
then built it again after selecting None. Both packages read back correctly and the source was unchanged.
Focused tests covered [existing scripts and changed donors](../../tools/bake/tests/test_transplant.py),
[source binding](../../tools/viewer/tests/test_new_map.py), [editor choices](../../tools/viewer/tests/background_sound_rules_test.mjs),
the compiler, settings, skill texts and guide. The [browser check](../../tools/viewer/tests/browser_new_map.py)
selected Forest on a New map and switched back to None.

In [EXP-210](../../research/experiments/EXP-210-new-map-background-sound.md) the game played Forest
near and far from the landing and after loading a quicksave.
At 20% the active cue's gain read back as 0.35 before and after the load while the original stayed at 1.75.
The game's wave list still reported 0.60 in both runs. The muted test could verify playback and the active cue
settings, but could not measure audible loudness.
