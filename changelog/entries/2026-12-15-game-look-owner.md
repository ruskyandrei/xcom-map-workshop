### Give the Game look one rendering lifecycle

[Game look](../../tools/viewer/web/game_look.js) now owns warm-up, the post chain, baked light,
atmosphere, capture and the existing post hooks. [The page](../../tools/viewer/web/app.js) creates
it between the grid and Clear map. The draw loop still updates fog before stepping the sun.

Against 4cb8943b the move checker matched gameLook, refreshBaked, hasExtension, warmLook,
viewAtmosphere, postNow, drawFrame and grabView. The only substitution reads the later effects
layer through a getter. Checked startup and hub order separately. Node, repo, page names, API
names, map lights and the interrupted Game pass probe passed. Installed pictures use the same
draw and capture paths. No command or option changed.
