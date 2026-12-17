# EXP-169 · An empty layout from the game's blank map

17 December 2026 · [F-416](../findings-register.md) · Offline only · Baseline `0a8b5543`

Can the current builder prepare an empty starting layout, and how much does it actually remove?
[EXP-43](EXP-43-blank-map-stage.md) established that an equipped, enlarged stage could play a
direct battle. This check deals with the package, mission records and what the editor reads back.

## Method

Use the configured LWR install as a read-only source. Use a separate temporary project, output
and fresh cache per build. No installation, editor store changes or game launches.

1. Export `CB2_MP_Blank.upk` with [export_map](../../tools/viewer/export.py), scope `map`,
   exporter 61. Record its source SHA and exporter version in a schema 20 edit project with fresh
   IDs and output names, no additions, groups or buildings. Read the original mission from the
   pristine map records. The stage is 36 × 36 × 12.
2. As a separate check, run [shell.equip](../../tools/bake/shell.py) at 54 × 54 × 12 with
   ground and building templates requested. Read back the package. All five checks in
   `shell.needs(building=True)` pass. The five prop actors are still live. Equipping the map
   alone leaves its layout in place.
3. For **A** set `stage.grid` to `[54,54,12]`, ground true and use the five deletion overrides
   returned by [stock_overrides](../../tools/editor/prefab_stage.py). Leave missions absent.
   For **B** use the same layout with just `"missions":[{"kind":"Abduction"}]`.
   For **C** keep that mission, use ground false and `"cleared":{"pieces":{}}`, and explicitly
   delete all 22 original object actors other than the level volume. None of these projects
   requests prefab test mode, stage sky, ambient lighting or hidden ground.
4. Run [Quick Build](../../tools/editor/build.py) separately for each document with the normal
   compression step. Use the arguments below. Open the final UPK with the install's caches.
   Count unique nonzero entries of [level_actors](../../tools/bake/native_copy.py), check deleted
   targets against those entries and the package name index, and read the grid, soldier points,
   cursor volumes and landing metadata. Export the output again into another empty cache with
   the game's resources and the manifest's `config.maps`. Count scene objects and lights separately.

```text
python -B tools/editor/build.py <project.json> --pinned --game <game> --cache <cache> --output <output> --quick
python -B tools/run_tests.py bake -k test_shell
```

## Observed

| Package | Bytes on disk | Exports | Live actors | Scene objects | Live deletion targets | Stored deletion targets |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | 5,803,905 | 1,187 | 45 | 23 | 5 of 5 props | 5 |
| A · Ground, inherited mission | 5,928,646 | 1,272 | 76 | 38 | 0 of 5 | 5 |
| B · Ground, Abduction | 5,928,646 | 1,272 | 76 | 38 | 0 of 5 | 5 |
| C · Empty, Abduction | 5,767,059 | 1,224 | 35 | 1 | 0 of 22 | 22 |

* A and B each export 37 level actors and one level volume. C exports just the level volume.
  Each scene also has one light. The level actor list and mesh scene describe different sets.
  The 22 deleted actors in C still resolve in the package. Its compressed file is only 36,846
  bytes smaller than stock despite having no scenery. The grid and support data changed too.
* Stock has 12 spawn points, none recognised as ordinary soldier starts, and no cursor volumes.
  Each build has six recognised soldier starts and four cursor volumes. Each still contains
  18 live spawn points in total, both multiplayer spawn prefab descriptions, an alien pod
  and no Skyranger found by [the metadata reader](../../tools/viewer/scene_metadata.py).
  The builds requested no buildings, so the building and floor volume templates were absent.
* A inherits the multiplayer deathmatch record. B and C each produce a single Abduction line
  with `recordMissions=[["Abduction"]]`. Both re-export as Abduction without streams.
  All three keep `MapFamily="CB2_MP_Blank"` and stay out of rotation. An explicit mission fixes
  the type alone. It does not establish a new campaign identity or supply a landing.
* All three builds and fresh exports succeeded. The 50 targeted shell tests passed.
  The temporary files were discarded.

## Implications

A blank editor layout is feasible using existing operations. Physical removal of package data
needs separate dependency checks. Measure actual open and build costs before pursuing that work.
For playable maps, test a floor with real collision, removal of residual multiplayer objects,
single-player deployment, lighting, mission selection and save/reload. The empty case has no
authored walking surface. No gameplay, campaign compatibility, baked lighting, repeat build from
a generated base or loading speed was verified here.
