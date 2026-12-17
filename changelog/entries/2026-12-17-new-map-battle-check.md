### Check both New map intros in LWR and cover the starter lighting integration

[EXP-173](../../research/experiments/EXP-173-new-map-battle.md) records direct battles on a
63 × 63 flat map. Both intros reached turn two. The second landing, movement, enemy activity,
the corrected sky and the ground shadows were checked in the game. The
[findings register](../../research/findings-register.md) updates F-416 and records F-418.
Campaign selection, mission completion, evacuation, saving and plain Enemy Within remain open.

The [older-project snapshot test](../../tools/editor/tests/test_build.py) now stubs the lighting
reader for its byte marker and checks that Build hands it a private copy. Real rectangles are
checked in [the shell tests](../../tools/bake/tests/test_shell.py) and the battle. The
[release check](../../tools/release/tests/test_release.py) requires the starter lighting module.
Checked focused viewer, editor, mapmaker, JavaScript, release and repository tests.
No new agent action is needed. Use the shipped New map and intro commands to author the project,
then use the editor to test the requested landing. Starting the game remains the user's choice.
