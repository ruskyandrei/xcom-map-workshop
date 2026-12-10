### A project with made shapes says what its opening waits for, and opens at once after a restart

A project of twelve made shapes (three of them ground of about 50,000 faces) stood at "making 816 of 1283 pieces"
for two minutes as it opened, with nothing said: the server was making every shape again, because a change to the
generator's code since they were last made had renamed every entry of the disk store, and the count of pieces
stands still while a shape's mesh is waited for.

- **The wait is said.** The page's loader counts the made shapes asked for and not yet come
  ([made_shells.js](../../tools/viewer/web/made_shells.js) `postedMeshes`' `waiting`, `waitingWords`), and the
  loading overlay says it on its detail line, with the seconds, until the last has come
  ([loading.js](../../tools/viewer/web/loading.js) `loadingWait`, wired in
  [app.js](../../tools/viewer/web/app.js)): "Waiting for the editor to make 3 of 12 made shapes from their numbers ·
  41 s · a shape is made once, then kept".
- **The mesh file is kept on disk.** The store kept a shape's faces, and the server still built its meshes and wrote
  its file from them at each start (twelve shapes: 12 s one after another). It now keeps the file too
  ([made_store.py](../../tools/bake/made_store.py) kind `page`;
  [generated.py](../../tools/viewer/generated.py) `Meshes.shell`, `page_key`: the entry's name takes the digest of
  generated.py and the mesh writer beside the generator's, so a change to either never serves an old file).
- **One shape is made at a time.** The page asks for every shape at once, each request on its own thread, and pure
  Python made together takes turns at every step (`Meshes.shell_turn`).

Checked: `test_generated.py` (the file read by a new `Meshes` with nothing built, not served under other code,
nothing kept with no store folder), `made_shells_test.mjs` (the count at each shape asked for and come, a failed one
too; the words); the viewer's Shells, the bake's made store, the node and the repo suites' tests pass. On a test
server with the project: the line showed and counted down through a full remake; a server started again gave all
twelve shapes in 0.26 s (22 s before the file was kept, with the faces kept) and the project opened with no wait.

Gaps: a shape whose code or numbers changed is still made from nothing, once. The twelve shapes took 88 s made one
after another in a script and 200 s made together through the server; one at a time through the server was not
timed. Making them in several processes would shorten it further and is not built. Editing made_store.py renamed
the store's entries once more: each shape is made again at its next asking.
