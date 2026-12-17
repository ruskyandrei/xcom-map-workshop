### Create a reusable local source for experimental New maps

[New map](../../tools/viewer/new_map.py) previews the name, size, required files and Abduction
record before creating a project. Each starting layout uses 45, 54 or 63 tiles per side and
12 levels. Its [generator](../../tools/viewer/blank_source.py) uses the installed blank stage
and Bar, checks the ground and squad, and retires the remaining multiplayer actors. It keeps
the original package tables. Only the recipe and source binding travel with the project.

[Map sources](../../tools/viewer/map_sources.py) and [the catalogue](../../tools/viewer/catalogue.py)
recognise these managed sources. They stay out of [the donor library](../../tools/viewer/library_donors.py)
and ordinary import removal and transfer. Missing generated data can be recreated on a matching
install. Conflicting sources stay intact. [Import](../../tools/viewer/map_import.py) renames a
build's own family when its manifest explicitly records independent identity. Ordinary variant
families and unrelated records stay as they were.

Agents use the same service through `POST /projects/new-map`. Send a name, grid and
`preview: true` for a read-only check. Creation requires explicit `preview: false` and accepts
the expected output name. Verify the returned project, source digest, ready map and Build record.
Workspace command discovery and the page controls ship with the companion changes.

Checked [creation and recovery](../../tools/viewer/tests/test_new_map.py),
[import](../../tools/viewer/tests/test_map_import.py), source, catalogue and output name tests,
and the repository suite. In disposable LWR stores all nine grids passed readback. The largest
regenerated in an empty workspace and rebuilt to the same package digest. A renamed import
kept one Abduction suffix and used the new family. No game was started. The starter has no
landing intro. Plain EW, campaign deployment, encounters and saves remain unverified.
