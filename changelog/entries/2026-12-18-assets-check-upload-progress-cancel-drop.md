### The assets browser check sends a large file, cancels it and drops one

The `assets` browser check ([browser_assets.py](../../tools/viewer/tests/browser_assets.py)) now covers the Import a
model window's upload as a user meets it (the asset library plan, L2a part 3, item 11):

- **A large file**: a generated 64 MiB `.glb` container sent with the browser's upload held back (the DevTools
  protocol's network conditions, 8 MiB a second), its progress line shown and moving (two readings between 1% and
  99%, the second larger), then **Cancel** in the progress line: the window closes, and nothing of the file is left in
  the server's uploads (read in its assets folder, which the agents' listing `GET /assets/library.json` names) or in
  its library.
- **A dropped file**: the generated model dropped on the Open window's Assets side (drag events with a `DataTransfer`
  holding it): the drop zone shows while it is over the window and goes, the Import a model window opens with the
  file's name and what was found, and its Cancel leaves the uploads and the library as they were.

Checked: `python -B tools/viewer/tests/browser_smoke.py --all --runs assets --ports 8790 --scratch <scratch> --cache
<scratch cache>` passes, headless, on a test server with scratch folders.

Known gaps: none.

Agent use: none changes; a check of the editor's own page (an agent's import goes through `mapmaker asset import`).
