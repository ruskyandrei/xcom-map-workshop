### A ladder's height counts from its place, as the game's does

The editor took a ladder's height as `2 × (its mesh's bounds extent z + 1)`, the height of a box standing from the
actor's place up. The game's `GetHeight` runs from the place to the top of the mesh's box grown by 1 (and down to its
bottom when that is under the place): for a mesh whose box starts above its origin, `SupplyShipLadder_448`, the old
height was 417.4 against the game's 450.1, so its top tile could be a level low. The 22 November ledger's known gap
("the editor's ladder height formula ... noted for later") is this.

- **Changed:** [ladders.py](../../tools/viewer/ladders.py) `height(bounds)` =
  `max(oz + ez + 1, 0) − min(oz − ez − 1, 0)` from the bounds' origin and extent in z, `points` and `ends` taking the
  height and `extent_z` become `height_of`; the twin [ladders.js](../../tools/viewer/web/ladders.js) `ladderHeight`,
  read by [selection.js](../../tools/viewer/web/selection.js)'s ladder chip; the compiler's callers in
  [floor_edits.py](../../tools/editor/floor_edits.py). Ordinary ladders (a box about their origin) keep their numbers
  to the last bit; no export, schema or piece version changes. A built output changes only for a project that moves
  or copies a ladder whose mesh's box stands off its origin (its top tile, so where the Build rebuilds first and the
  `ladder-climb` verdict).
- **Checked:** the shared [ladder_cases.json](../../tools/viewer/tests/ladder_cases.json): the cases' `extentZ` became
  `height` (the same climbs), and a list of bounds and the heights both sides give (about the origin, straddling it,
  33.7 over it as the supply ship's, well over it, wholly under it): `viewer -k ladders -k twin`, `node -k ladders`,
  `node -k twin`; `editor -k ladder` with a test of a ladder whose box stands 64 over its place reaching a level
  higher. The findings register's F-154 and research/native/neighbour-links.md say it.
- **Known gaps:** up to 0.13 short still: the game unites the collision's box with the mesh's, and the export has no
  field for it (it would need the export and the library's piece version raised).
