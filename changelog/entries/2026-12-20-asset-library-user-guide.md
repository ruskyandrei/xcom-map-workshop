### Import, check and share assets from the user guide

The [guide](../../tools/release/guide/guide.html#assets) now follows a crate and its wreck, a platform
and a brick finish through the editor. It covers collision and walkable decks, the light and weight
previews, fire after loading a save, material slots, a saved wall finish, the limits of a joined cap
and which files a player or another map maker needs. The file and removal sections identify the
library in Documents and explain why to back it up. The prefab instructions distinguish JSON from
**Include assets**. The patch example now shows the change that still runs for a remaining block.

[take_shots.py](../../tools/release/guide/take_shots.py) uses the browser checks' fixtures on a
separate tab. It checks the test library before importing. The [pictures](../../tools/release/guide/shots/)
add six numbered views covering Assets, Import a model, the model stage, Wreck, Material and Save as
look. The editor menus, Add panel, wall controls and other changed panels have fresh illustrations.
Pictures whose controls did not change stay in place, including the separate agent workspace example.

Checked the guide in headless Edge on an isolated server and cache, compared screenshots and reviewed
the inlined page. The asset chapter fits widths from 360 to 1440 pixels. The guide checks cover links,
image sizes and serving the offline page. The capture also exposed a hang opening a saved project, fixed
in the editor's shader warm-up. No game was run for the guide. The last release zip and published page
still carry the earlier guide.

This changes documentation and its capture script. Agents still use the installed skill and commands.
The guide gives an example of requesting a workspace copy, checking the model and reviewing the
proposal before transferring it to the editor.
