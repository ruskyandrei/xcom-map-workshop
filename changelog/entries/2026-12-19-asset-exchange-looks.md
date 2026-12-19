### Looked at: the reimport preview, the bundle window, a prefab's export and the Tiles view at three widths

Screenshots were taken at 1280, 1024 and 800 pixels wide of everything stage L2b adds (asset library stage L2b, item
9), on test servers with scratch libraries and a real specimen model imported into a scratch store. They were looked at
beside the built Assets side and asset view. The pictures are not in the repository. The shots:

- the reimport preview of a model whose slots are kept, renamed (by place) and gone with their glow;
- the Model menu with Reimport… and Export;
- the bundle window: clean, into an empty library; then with two conflicts on Keep both, and on Replace yours with what
  it changes;
- a prefab's Export with and without its model;
- the Tiles view for boxes and hulls at 0° and 90°;
- the bug report window offering the model's original file.

What was fixed:

- A prefab's export row wrapped onto three lines at 800 wide. Its label is now "Export" (the prefab's name in its tip),
  and its tick does not wrap: [`prefab_browser.js`](../../tools/viewer/web/prefab_browser.js),
  [`style.css`](../../tools/viewer/web/style.css).
- A prefab of one model said "its 1 model" and "those models". The words now say "its model" and "that model":
  [`asset_exchange_words.js`](../../tools/viewer/web/asset_exchange_words.js) `referencesWords`, held by
  [`asset_exchange_words_test.mjs`](../../tools/viewer/tests/asset_exchange_words_test.mjs).

**Checked:**

- The `node` test of the words passes, and the export row was looked at again at all three widths.

**How a user and an agent find it:** nothing new to find.

**Known gaps:**

- Escape on the Prefabs side does nothing when no control has the focus, as before this stage. A test that blurs the
  focus first has to close the window another way.
