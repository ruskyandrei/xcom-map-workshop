### The assets browser check covers reimport, the Tiles view and a bundle passed to a second library

The `assets` check of [`browser_smoke.py`](../../tools/viewer/tests/browser_smoke.py) goes on past the first import
(asset library stage L2b, item 8). [`browser_assets.py`](../../tools/viewer/tests/browser_assets.py) gains:

- `check_reimport`: a generated model of two slots is reimported from its card with one. The preview says "Wood" kept
  and "Metal" gone, and nothing is saved before Reimport; then revision 2 has one slot.
- `check_tiles`: the Tiles view (Shift+I) is drawn, drawn again for Hulls and for a quarter turn (R, the model turned
  with it), and goes with Shift+N.
- `check_exchange`:
  - The model is exported from its card. The download is a bundle.
  - A second test server starts with an empty scratch library (`second_server`) and imports the bundle through Import…
    (the Import a bundle window: "A new model").
  - The second library then changes the model and takes the bundle again. The conflict's row starts on Keep both, and
    Import leaves both models there.
- `--second-port` names a free test port for the second server, and `--all` gives each run the other port of its
  list. Without it the exchange part is skipped, saying why. The second server is stopped by its port.

**Checked:**

- `python -B tools/viewer/tests/browser_smoke.py --all --runs assets --ports 8792,8793 --scratch <scratch>
  --cache <a scratch cache>` passes, with nothing skipped and no server left running.

**How a user and an agent find it:**

- The check's line in `browser_smoke.py --help` and its table name what it covers.

**Known gaps:**

- The check uses generated models only.
