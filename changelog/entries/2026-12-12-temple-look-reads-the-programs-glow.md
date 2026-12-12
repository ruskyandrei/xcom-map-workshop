### The TempleShip check reads an alien material's glow from its program

The browser check `temple-look` ([browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) `check_temple_look`)
counted the TempleShip pieces whose alien material has an emissive map, and found none. Since the game-likeness
plan's A5 to A8 (99f100eb, 27 November) a material drawn by its program glows by the program's glow output, which
reads the texture the export names as the material's emissive, and the guessed emissive map is taken off it
([scene_pieces.js](../../tools/viewer/web/scene_pieces.js) withProgram); all of TempleShip's alien materials have a
program with a glow output, so the check counted nothing. The editor is right.

Now a piece counts as glowing when its material is drawn by its program, that program has a glow output, its
textures are loaded and one of them is the emissive texture the export names (a channel of it, `<key>-G`, by its
key), or, drawn without a program, when it has its emissive map. The energy and the masks are asked as before.

Checked on a test server with a scratch cache exported today: 1652 of TempleShip's 1658 alien parts are drawn by a
program with a glow output that reads their emissive texture, none has an emissive map; `temple-interior` and
`temple-look` pass.
