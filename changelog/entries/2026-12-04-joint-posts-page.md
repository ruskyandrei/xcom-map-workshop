### Posts at made walls' joints in the editor (the holding floors plan, Part D, P7)

The editor now draws made walls cut at their posts as the Build makes them, outlines a picked wall's posts, and gives
each wall a tick to turn its own off.

- **Drawn as built** ([made_handles.js](../../tools/viewer/web/made_handles.js) `refreshJoins`, `madeMesh`,
  `madeWallMesh`; [walls.js](../../tools/viewer/web/walls.js) `madeWallNumbers`;
  [made_free.js](../../tools/viewer/web/made_free.js) `freeNumbers`, `freeMesh`): where made walls meet, the page
  works out each wall's posts after every change with the joins (`madeWallPosts`, as its solid holds them,
  `heldStrips`) and sends them in its mesh's numbers, as it sends its ends; a wall whose posts change is drawn anew.
- **Outlined while picked** (`updatePostOutlines`): a made wall picked on its own shows each post as a thin box in the
  selection's colour; nothing shows otherwise.
- **Posts at joints** ([index.html](../../tools/viewer/web/index.html) `wallPostsRow`,
  [made_breaking.js](../../tools/viewer/web/made_breaking.js) `breakRow`): a tick in the Wall section under the Break
  row, on by default; unticked writes `generated.posts: false` (D9), one undo step. A look chosen keeps it
  ([made_looks_wiring.js](../../tools/viewer/web/made_looks_wiring.js)).
- **Prefabs** ([prefabs.py](../../tools/viewer/prefabs.py) `check_made`): a made wall's `posts` false is kept, in
  schema 8 with no new version; any other value is refused.
- **Guide** ([guide.html](../../tools/release/guide/guide.html)): Posts at joints in the corners part of the drawn walls
  section, and the Damage part says a broken wall keeps them.
- **Checked:** the viewer suite's `test_prefabs` (posts false kept, true and a list refused) and `test_generated`;
  the node suite; the browser checks `walls` (the L corner's walls each with a post in their meshes, the picked one's
  outlined and none with nothing picked, the tick unticked taking its own away with the other's kept, undo; then saved
  and built), `made-break`, `made-openings`, `room-buttons`, `free-handles`, `texture-mapping` and `wall-faces` on a
  test server; the release suite's guide test.
- **Known gaps:** the outline is the strip as the compiler gives it; the Build also grows a strip within a leaning
  end's reach to the end, which the outline does not show. Not seen in the game yet.
