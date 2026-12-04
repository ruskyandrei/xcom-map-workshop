### Mirror acts on what shows picked, and answers for every spawn point and mission object

Review finding 8 of the size tool review said that Mirror of pieces with per-tile things had no shared path. A nonempty
piece selection skipped the per-tile handler, per-tile picks took one handler, and a picked streamed mission object
fell through to "Pick something to mirror first".

What the page's selection holds was looked at first. It holds one thing picked at a time:
- a zone picked lets the pieces and a spawn point go;
- a spawn point picked lets the pieces and a zone go;
- a piece picked lets a zone go and leaves the Diagonal cover view, whose marks are picked only there.

The one hole was a spawn point picked before a piece was selected another way, from the Pieces list, a paste or box
select. Both then showed picked, the spawn point with its gizmo and panel, while Mirror, Copy and Delete took the piece
alone.

- [selection.js](../../tools/viewer/web/selection.js): a piece selected lets a picked spawn point or mission object go,
  as it does a zone. What shows picked is what every control acts on, Mirror's per-tile part too. The setter comes
  through [app.js](../../tools/viewer/web/app.js).
- [app.js](../../tools/viewer/web/app.js): in the Diagonal cover view, Mirror acts on the view's marks alone, as its
  clicks do. A spawn point left picked under the normal view's switch is no longer mirrored from there.
- [spawns_wiring.js](../../tools/viewer/web/spawns_wiring.js) `mirrorSpawn` answers for every picked point, with
  `unmirroredWhy` giving the reason it is left as it is:
  - a mission's object moves with its group by whole tiles and isn't turned, so it stays as the mission has it, and
    it isn't copied, being the mission's own;
  - a Long War patch's point is shown, not edited;
  - a deleted point waits for its panel's Restore;
  - this editor version may not build spawn edits;
  - any other point is one the project doesn't edit.
- The guide's Mirror table ([guide.html](../../tools/release/guide/guide.html)) has a row for a mission's object.
- Checked with the `mirror-tiles` browser check ([browser_size.py](../../tools/viewer/tests/browser_size.py)
  `check_mirror_tiles`):
  - On the Bar, a pod deleted and drawn by the Deleted points switch is left by Alt+X, the hint saying why, with no
    undo step.
  - A pod picked and then a piece selected as a list selects it: the pod is let go and its gizmo is gone.
  - On the police station, the Capture and Hold capture point picked is left by Alt+X and by Shift+Alt+X, each hint
    saying why, with no move and no undo step.
- On the code before the change, the check failed at the deleted pod ("Pick something to mirror first") with the old
  spawns wiring, and at the pod still picked with the old selection. It passes after.
- Known gap: the plan's Mirror check of a prop, made pieces, a light, a spawn point and a mark mirrored together about
  one tile plane as one undo step can't be made. The page's selection never holds a per-tile thing beside pieces.
  Making it hold one is a change to every control, not to Mirror alone: Ctrl or Shift+click adding a spawn marker,
  zone or mark to a piece selection, with move, turn, copy, delete and the panel taking it. That is a larger change by
  [UI-GUIDELINES.md](../../UI-GUIDELINES.md) section 4 and is left. Its undo step is not the obstacle, since the gizmo
  can already join steps into one (`joinLast`).
