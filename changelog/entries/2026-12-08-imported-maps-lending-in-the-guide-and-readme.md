### Imported maps lending their pieces, in the guide and the README

- The guide ([GETTING-STARTED.md](../../tools/release/GETTING-STARTED.md)): an imported map's pieces join All maps,
  tagged Imported; the known limit "an imported map lends no pieces" is replaced by what Remove does to the projects
  and prefabs that use a map's pieces, and by the unconverted Enemy Unknown map that lends nothing.
- The README ([tools/viewer/README.md](../../tools/viewer/README.md)): Remove…'s question and the uses route, and a
  paragraph on imported maps lending their pieces (which maps lend, the base game's scripts for Enemy Unknown's
  format, the exemplar rule, the merge and the drop, what a Build does with a piece of a removed map).
- All maps' foot says the game's maps or the imported maps changed since they were read
  ([library.js](../../tools/viewer/web/library.js)).
- [KNOWN-BUGS.md](../../KNOWN-BUGS.md): KB-68, a map imported while All maps reads the maps lends nothing until they
  are read again.

Checked: the `repo` and `release` suites, and the `node` suite for the page's words.

Known gaps: the guide's pictures show no Imported tag yet.
