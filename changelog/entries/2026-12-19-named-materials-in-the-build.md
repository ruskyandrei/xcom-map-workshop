### The Build brings the game materials a made piece names on its zones, records them and weighs them

The asset library's stage M2, second half, items 2 and 3: what the record names (the entry before this one) reaches
the built map.

- **Sources and staging** ([build_materials.py](../../tools/editor/build_materials.py), [build.py](../../tools/editor/build.py)):
  the Build captures the materials a project names once as the attempt starts (`material_source.capture`, which the
  compile judges them by), then gives each named slot's material and destroyed twin its source in the map being built
  (`material_source.choose_named`: the map's own, an always-loaded package's, the lightest holder; a twin from its
  intact's map) and runs the staging step whenever one is to be brought. A material none is had for is taken off its
  slots (the pieces keep their look's own there) and a twin none is had for left out (the named material is kept
  when broken), each said in the log. The copier writes the rows
  ([frac_walls.named_slots](../../tools/bake/frac_walls.py), as the first half's trial did).
- **The manifest's `namedMaterials`**: each material once (its source, the map's file and SHA-256, its class, the
  objects and bytes its copy adds, the pieces and zones that use it, the twin it is), each map brought from, the
  totals and what was left off. A build is stale when a map a material came from changed since
  ([asset_pins.material_changes](../../tools/viewer/asset_pins.py), through `build_changes`, which the Build window,
  Play, installs, a build's light and the map maker's proof of a build already ask).
- **What they add**: the Build's log has one line (`named materials: N (M the map's own), brought from K maps: objects,
  KB`); the Build window says it under the assets' box ([builds.py](../../tools/viewer/builds.py) `named_weight_of`,
  [build_play.js](../../tools/viewer/web/build_play.js)); `mapmaker check size` lists each material once with where
  it came from and what it brought ([weight_checks.py](../../tools/mapmaking/weight_checks.py) `named_part`).
- **Mapping by zone in the mesh** ([frac_wall.py](../../tools/bake/frac_wall.py) `mapped_faces`, `zone_heights`): a
  wall face's zone mapped by its slots fits across its own height, so a band's picture fits the band once with its
  foot at the wall's foot and repeats along.

Checked: `run_tests.py editor -k test_build -k test_compiler -k test_native -k test_build_materials`, `bake -k
test_made_zones -k test_frac_wall -k test_free_form -k test_uv_mapping -k test_material_source`, `viewer -k
test_builds -k test_asset_pins -k test_installs -k test_made_materials`, `repo`. A private build of a project on
URB_Bar (a wall naming a face's surface, the other face's surface and band apart and its trim; a wall naming a material
the rule refuses; a floor's top; a ground shape's top), quick and baked: read back, each named slot holds its
material, its `DestroyedMaterials` the material's twin where the maps give one and empty where not, the underside, the
inside faces and the refused wall keep their look's own; seven materials brought from six maps, 88 objects, 158.5 KB.

Known gaps: the page does not draw the named materials yet (the next entry); no game run yet (EXP-195 is made from
the trial).

Agent use: an agent sees what a build brought in `mapmaker check size <key>` (its "Game materials named on made
pieces" lines) and in the build's manifest (`namedMaterials`); a material left off is a compile warning in `mapmaker
check project` and a line of the build's log.
