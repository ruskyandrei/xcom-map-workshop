### Converted Enemy Unknown maps lend their pieces

A map of Enemy Unknown's format in the library of imported maps lends its pieces as a map of Enemy Within's does, once
it was converted for Enemy Within; one the import found unconverted lends nothing.

- Which maps lend ([library.py](../../tools/viewer/library.py) `lends`): Enemy Within's format, or Enemy Unknown's
  (licensee 59) unless the import found it unconverted. The import now keeps its check in the map's `map.json`
  (`unconverted`), and its note says such a map lends no pieces ([map_import.py](../../tools/viewer/map_import.py),
  [map_sources.py](../../tools/viewer/map_sources.py) `UNCONVERTED_NOTE`, which a map imported before reads by).
- Reading one ([transplant.py](../../tools/bake/transplant.py) `donor_schema`, `base_cooked`): a donor of Enemy
  Unknown's cook is walked with the base game's script packages (beside Enemy Within's folder), at the scan
  ([library.py](../../tools/viewer/library.py) `scan_donor`, each library map read with its cook's scripts) as at the
  Build's staging; a breaking piece's fractured mesh comes in Enemy Within's form, each fragment's last index added as
  -1 (`refragmented`).
- What Enemy Within's classes lack ([transplant.py](../../tools/bake/transplant.py) `undeclared`): a piece whose
  objects save a property or a class Enemy Within's scripts don't have is listed as one that can't be placed, with
  the reason. The floor component's old list of meshes, which every converted map saves and Enemy Within's loader
  skips, is let through (`SKIPPED_AT_LOAD`; findings register F-360).

Checked: [test_library_imported.py](../../tools/viewer/tests/test_library_imported.py) (which maps lend; each map read
with its cook's scripts; the reason for what Enemy Within lacks),
[test_map_import.py](../../tools/viewer/tests/test_map_import.py) (the unconverted check kept and its note),
[test_transplant.py](../../tools/bake/tests/test_transplant.py) (Enemy Unknown's own Gas Station, copied into a
scratch library, lends its diner counter to the bar: walked with the base game's scripts, its mesh in Enemy Within's
form, nothing lacking but the floor component's list, and the scan lists it); the `viewer`, `editor`, `bake`, `upk`,
`node` and `repo` suites. Offline, on a test server with a scratch library: the three converted maps merged into the
index list 280 pieces no game map places, 277 of them placeable (the unconverted Demolition lends none); a project on the Bar placing from the
converted Gas Station a car (scenery) and an island pillar (a fracturing piece), a made fracturing wall of an imported
built map, and a prefab of the Gas Station's diner counter and cake case built quick and full; both packages read back
whole with Enemy Within's schema (no export failed; the floor components' list untyped, as in the converted maps), and
both fractured meshes read to their ends with each fragment's index.

Known gaps: the lent pieces are not played in the game yet. What lies inside a struct is not compared with Enemy
Within's classes.
