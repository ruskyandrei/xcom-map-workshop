### A piece from another map draws its painted colours again; the test server's dry Play starts

Two faults found while making the browser checks' `--all` run every check (four of its runs failed on them on main):

- **A piece brought from another map** (the Add panel's other maps, a prefab, a copy carried between maps) asked for
  its painted vertex colours (export 43's `paint` file) in the open map's cache folder, where there is none: a 404
  in the console for each such piece, and the piece drawn as if it had no painted colours. The file is in the piece
  record's own folder, beside its meshes. [library_templates.js](../../tools/viewer/web/library_templates.js) now
  serves a template's `paint` from its record's folder, as it serves its meshes and textures. It is the page's
  drawing alone; nothing a Build makes changes.
- **A test server's `--dry-play`** stood in for the game's start with a function of two arguments; Play in game has
  passed three since it learned to start beside another copy's game (23 November), so a dry Play answered 500.
  [viewer.py](../../tools/viewer/viewer.py)'s stand-in takes the third. Only test servers use it.
- **Checked:** the browser checks `walls` (on the Police Station: no 404 left), `builder` and `prefab-test`, and
  `play` (a test server on a scratch game folder) pass on test servers; before, each failed.
