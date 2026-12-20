### Verify the branch fixes on the trial map and in the editor

Merged [EXP-207](../../research/experiments/EXP-207-the-trial-map-in-the-game.md) after comparing the
game pictures with the cursor, floor and mesh flags in the log. The checks used the R8 baked package.
A distant aim gave a different floor on one deck. Nearby picks and the climb succeeded.
See [F-984 through F-989](../../research/findings-register.md#the-trial-map-in-the-game-exp-207).
Removed an empty trailing section from the [viewer test fixtures](../../tools/viewer/tests/viewer_fixtures.py).

On the combined branch, 405 focused bake tests, 17 Node files and the optional mission edit test
passed. Browser checks passed for models, collision boxes, the asset light and the nine checks on the
police station, including cutaway listings and flags. A separate saved-look run timed out applying a
material and passed in isolation without the second library. The timing needs a separate check.
No installed API changed. Agents can inspect the floor listings with `mapmaker check build <key> --only floors`.
