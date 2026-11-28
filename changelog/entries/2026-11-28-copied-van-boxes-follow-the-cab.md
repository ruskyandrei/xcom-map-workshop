### A copied van's grey boxes follow its cab

Merging main into the broken props and car parts branch met two changes to a van's building: main drew a copied
van's boxes where the Build clones its building by the half rule (a copy of more than half of what the building
lists), and S22 made the Build's building follow the van's cab. The page now asks what the Build asks: a copy brings
its van's building when it copies the cab and its glass, whatever else it copies.

- [floors.js](../../tools/viewer/web/floors.js) `vanCopies(core, copies)`: the groups of copies sharing one move that
  hold the van's whole core (its cab and its glass), as native_copy.py `van_buildings` gives a copy its building.
- [buildings_wiring.js](../../tools/viewer/web/buildings_wiring.js): `vanCore` finds a building's van and its core
  for both the map's van buildings and their copies.

Checked: `node` (map_buildings_test.mjs: a cab and glass with one wall copied, the glass and the walls without the
cab, a cab without its glass, two copies, one move to a fraction, another piece's copies); the browser's
`map-buildings` check on URB_Bar (its copy of the big moving van, made from its cab, brings the building).
