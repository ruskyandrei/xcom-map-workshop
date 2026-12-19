### A save in the asset view puts off the Bake preview's look for a kept preview (F-871)

- **What was wrong.** An edit in the asset view looks for a kept Bake preview of its inputs a quarter of a second
  later ([`asset_bake.js`](../../tools/viewer/web/asset_bake.js) `changed`, since stage L3b). A save within that time
  (the `breaking` check moves the wreck's offset and presses Ctrl+S at once) let the look go out while the model was
  being saved and read again, naming the revision the save replaced: the server answered `POST /assets/bakes` 409
  `asset-changed`. The page caught it and nothing showed, but the console logged the failed request, and the
  `breaking` browser run (stage B2) failed on the merged branch three times of three, the asset library's own tip too.
- **The fix.** [The asset view](../../tools/viewer/web/asset_view.js)'s save tells the Bake preview it is saving
  (`bake.saving()`): a look waiting is put off and one in flight let go; the model read again after the save looks
  for its own, as it did.
- **Checked.** A probe logging every answer of 400 and above through the `breaking` check: one 409 before, none after.
  The `breaking` run passes twice, `assets` and `asset-light` pass. [The findings
  register](../../research/findings-register.md): F-871. For agents: no command, text or answer changes (`mapmaker`
  saves through the server, not the page's timers).
