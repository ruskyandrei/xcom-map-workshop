### The asset library's windows after a look at them beside their mock designs

- The Assets side keeps the keys after a card's action (Delete, Restore, Duplicate, Rename): the chosen card takes the
  focus again, so Esc still closes the window ([asset_library.js](../../tools/viewer/web/asset_library.js)).
- The asset view's Collision section says the first of its notes (a space a coarse cell closes, a leak) and counts the
  rest, all of them in its tip, rather than a list as long as the panel
  ([asset_view.js](../../tools/viewer/web/asset_view.js)).
- Import a model's found rows wrap, as design 1A's do, so a collision note is read whole
  ([style.css](../../tools/viewer/web/style.css)).

**Checked** on a test server in a headless browser at 1280, 1024 and 800 pixels wide (the Assets side, Import a
model with a real exported model, the asset view's Collision section with boxes of 24), and by the browser runs
`assets`, `models`, `controls`, `builder` and `durability` (all passed on a scratch cache with the game's library
scanned). An agent sees the same through `viewer.assetWindow` and `viewer.assetView.info()`.
