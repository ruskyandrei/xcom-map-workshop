### A building's floor boxes move and stretch as the Snap setting says

With Snap off, a selection holding a building's floor boxes (a group or a placed prefab with a building, a building
picked whole, a box in the Buildings view) moved by whole tiles across and whole levels of 64 up, and a prefab with a
building was placed so. A prefab standing 56 units too high could be put down exactly only by typing its Z, which
was already taken as typed. The Build takes a floor box at any place and height (a map's own stand off the levels:
the UFO's floors of CSmallScout_Badlands start 10 under its grid and 182 over it), so the hold was the editor's own,
against the Snap rule of
[AGENTS.md](../../AGENTS.md).

- **Moves** ([gizmo.js](../../tools/viewer/web/gizmo.js)): a drag of such a selection steps as the snap setting says,
  smoothly with it off, by 24 at fine, by whole tiles and levels at tile, along the world's axes. It still turns only
  by quarter turns about the vertical, whatever the snap: a floor box is stored square to the tile grid. Align to
  grid (L) still puts a box on whole tiles.
- **Placing** ([clipboard.js](../../tools/viewer/web/clipboard.js) `dropTarget`,
  [prefab_place.js](../../tools/viewer/web/prefab_place.js)): a prefab, or a copy carried from another map, with a
  building is placed as any is. At tile snap it goes by whole tiles and levels from its pivot, as before; with snap
  off its ground goes on the point under the cursor. The clip's `gridLocked` is gone, and so is the placing hint's
  "(by whole tiles)".
- **The Buildings view's face handles** ([buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) `faceTo`):
  smoothly with Snap off, steps of 24 on the distance dragged at fine (`typedStep`), the tile lines and levels at
  tile, where a cursor floor's start near by still wins. Alt gives steps of 8 under any setting. The handle's tip
  says which. A no-spawn volume's handles keep to the tile lines and levels: they belong to a spawn point, for which
  the Snap button shows 96.
- Docs: [guide.html](../../tools/release/guide/guide.html) (the Snap section's list, groups with a building, the
  Normal view's floor boxes, the Buildings view's handles and arrows, placing a prefab) and
  [editor-contracts.md](../../research/editor-contracts.md).
- Checked: [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py) on URB_Bar on a test server. `floor-boxes`:
  a drag of a building's up arrow by 56 gives 56 with snap off, 48 at fine and 64 at tile; the top's handle dragged
  40 up with the mouse gives 40 with snap off and a level at tile. `prefabs`: the whole-tile placements at tile
  snap; with snap off, a prefab with a building is previewed at the point under the cursor, and at tile on whole
  tiles and levels from its pivot. Its part placing in another map was skipped, as the scratch cache held only the
  Bar. `map-buildings`, `paste-buildings`, `carried-copy`, `same-controls`, `prefab-test` and `made-prefab` pass
  unchanged; `builder` passed its first part, and its real-sources part was not run, as it waits for the All maps
  library, which the scratch cache did not hold. Also the node, repo and release suites.
- Known gaps: New box still draws whole tiles at a level whatever the Snap setting (KB-40, added to
  [KNOWN-BUGS.md](../../KNOWN-BUGS.md)). Turning a selection with a box still gives no hint that it turns only by
  quarter turns. The guide's pictures are as they were: none shows these steps. Not seen in the game: the Build
  writes a box at any height as before.
