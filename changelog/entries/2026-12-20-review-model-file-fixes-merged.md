### The review's model file defects are fixed and out of the known bugs

Stage R3's fixes are merged, and [Known bugs](../../KNOWN-BUGS.md) no longer lists KB-163 (a large collision box could
exhaust memory in a tile forecast), KB-169 (a mesh split into materials could lose its collision hull), KB-173 (an
unused detail level could fail the check for back faces), KB-174 (a cutout with a zero threshold imported but could not
build) and KB-175 (a cutout lost vertex transparency and a normal map's strength was ignored). Each fix has its own
entry beside this one, with the tests that failed before it.

**Checks.** On the merged tree: the `repo` suite, the bake and editor model tests, the map maker's asset and skill
text tests and the viewer's asset route tests. Not seen in the game: a cutout cut by vertex transparency and a scaled
normal map. An agent meets the forecast's bound as the `limit-forecast-tiles` finding of `mapmaker asset show` and
`mapmaker asset check`, and the skill's models page says the rest.
