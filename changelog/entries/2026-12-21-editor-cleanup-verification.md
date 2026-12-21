### Update the architecture guide and verify the cleanup across the editor

The [architecture guide](../../ARCHITECTURE.md) now records which modules own generator
geometry, tile and route rules, intro and package readers, install snapshots, Build records
and shared dialogs. Its size tables match the [structure report](../../tools/repo/tests/test_structure.py)
for 21 files and 28 shipped functions above the guidelines. Keep the current pass order
in the large writers. The largest copy batch in the recorded inputs was 17, too small to
justify changing how repeated actor ids are paired.

- The [compiler comparison](../../tools/editor/tests/compile_record.py) matched all 2,424 calls
  across 848 tests with the same test inputs. Four skipped blank-map subcases passed
  separately with a prepared blank export and piece library. The [Build comparison](../../tools/editor/tests/build_outputs.py)
  matched 16 named projects in quick and recorded-relight modes, including 110 files and
  78 decoded packages. The recorder substitutes the relight pass. Break assets, the two
  Council landing paths, durability and starter ground have separate checks outside those inputs.
- The [browser runner](../../tools/viewer/tests/browser_smoke.py) exercised 51 check
  invocations across 11 selected groups, including API names, keyboard control, documents,
  assets and imports. The [typing regression](../../tools/viewer/tests/browser_asset_boxes.py)
  passed after fixing the inspector, as did the repeat of the model and material view groups.
  The first index had no unique imported donor in its scratch store.
  A second scratch index with two donors exercised the imported tag and removal question.
- Passed 186 viewer and 119 map-making checks for recovery, export, project and transfer
  operations, plus 60 import and export checks. The [pre-release yard](../../tools/mapmaking/tests/test_play_checks_map.py)
  built in a temporary workspace and identified a deliberately broken route.
- All 53 repository and 39 selected release checks passed. Staged the [release tools and templates](../../tools/release/make_release.py)
  with the local Python runtime. The 415 Python modules, command help, both managed skill
  copies and unchanged `mapmaker api --json` output were checked. `mapmaker init` protected
  a nonempty folder. `mapmaker new` and `mapmaker compile` succeeded on a scratch Bar
  project. Repeating the creation was refused and preserved both project and base bytes.

This guide update changes no installed command or permission. The checks used targeted
suites and scratch workspaces. No installer build or game run.
