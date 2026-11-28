### A copied van shows the grey boxes of its own building

The Build gives a copy of a van a building of its own: a clone of its van's, carried from the van to the copy
(native_copy.py: each assembly of copies whose originals are more than half of what the van's building lists). The
Buildings view drew none for it (the gap left by the 28 November fix of Discord B15). It now draws the copy's boxes
where the Build puts them, follows the copy when it moves, and takes them away when the copy is deleted; a picked box
reads that a copy of a van gets a building of its own, made from its van's.

- [floors.js](../../tools/viewer/web/floors.js) `vanCopies(listed, copies)`: the copies grouped by their move from
  their originals (to a thousandth in the turn, half a unit in the place), as compiler.py groups copies into
  assemblies, each group that copies more than half of what the building lists (the half rule `vanBuildingFate` and
  piece_flags.py `van_building` hold).
- [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js) `fixedBuildings`: a copy's building as an entry of
  its own (`copyOf` the map's, carried by the copy's move), drawn with the others; the floors code (`allBuildings`)
  reads only the map's own, as before.
- [test_api.js](../../tools/viewer/web/test_api.js): `viewer.ownBoxes()` says which boxes are a copy's.

Checked: `node` (map_buildings_test.mjs: three of five parts copied, two, two copies, one move to a fraction, another
piece's copies); the browser's `map-buildings` check on URB_Bar copies the big moving van with Ctrl+C and Ctrl+V (the
copy's boxes stand where the copy's move carries the van's), deletes the copy (they go) and undoes both; `box-select`,
`floor-boxes` and `paste-buildings` pass as before.
